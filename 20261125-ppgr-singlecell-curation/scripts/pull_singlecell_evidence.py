#!/usr/bin/env python3
"""Pull single-cell evidence for pilot species (NCBI SRA + BioSample + ENA).

Usage: pull_singlecell_evidence.py <species.tsv> <pilot_dir>
species.tsv columns: slug <tab> taxid.
Per species writes pilot_dir/<slug>/evidence/:
  runinfo.csv          (efetch runinfo for the union of A+B experiment UIDs)
  biosample.json       (BioSample attributes keyed by accession)
  ena_experiments.tsv  (ENA read_experiment titles per BioProject)
  ena_samples.json     (ENA sample title/alias/description for SAMEA/SAMD/SAMC)
  esearch.json         (UID lists + counts for queries A and B)
  sra_experiments.json (per-experiment SRA XML: construction protocol etc.)
Query A: txid[Organism] AND single cell[All Fields]
Query B: txid[Organism] AND RNA-Seq[Strategy] AND (platform terms)[All Fields]
Count = experiments, not runs (esearch Count); runs come from runinfo.
"""
import csv
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
ENA = "https://www.ebi.ac.uk/ena/portal/api/search"
UA = {"User-Agent": "ppgr-singlecell-pull/1.0"}
PLATFORM_TERMS = ("10x[All Fields] OR Chromium[All Fields] OR Smart-seq[All Fields] "
                  "OR Drop-seq[All Fields] OR Stereo-seq[All Fields] "
                  "OR Visium[All Fields]")


def get(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def esearch(term, retmax=10000):
    url = EUTILS + "esearch.fcgi?" + urllib.parse.urlencode(
        {"db": "sra", "term": term, "retmode": "json", "retmax": retmax})
    data = json.loads(get(url))
    res = data["esearchresult"]
    return res["idlist"], int(res["count"])


def efetch_runinfo(uids):
    out = []
    for i in range(0, len(uids), 100):
        chunk = uids[i:i + 100]
        url = EUTILS + "efetch.fcgi?" + urllib.parse.urlencode(
            {"db": "sra", "id": ",".join(chunk),
             "rettype": "runinfo", "retmode": "text"})
        out.append(get(url).decode())
        time.sleep(0.4)
    rows = []
    for text in out:
        rows.extend(list(csv.DictReader(io.StringIO(text))))
    return rows


def efetch_biosample(accessions):
    """Return {accession: {attribute_name: value}} from BioSample XML."""
    result = {}
    accs = sorted(set(a for a in accessions if a))
    for i in range(0, len(accs), 100):
        chunk = accs[i:i + 100]
        url = EUTILS + "efetch.fcgi?" + urllib.parse.urlencode(
            {"db": "biosample", "id": ",".join(chunk), "retmode": "xml"})
        xml = get(url)
        time.sleep(0.4)
        root = ET.fromstring(xml)
        for sample in root.iter("BioSample"):
            acc = sample.get("accession", "")
            attrs = {}
            for attr in sample.iter("Attribute"):
                name = attr.get("attribute_name", "")
                if name:
                    attrs[name] = (attr.text or "").strip()
            # sample name / title if present
            for node in sample.iter("Title"):
                if node.text:
                    attrs["_title"] = node.text.strip()
            if acc:
                result[acc] = attrs
    return result


def efetch_sra_experiments(uids):
    """Per-experiment evidence from SRA XML (authoritative for platform).

    Returns {experiment_accession: {construction_protocol, design_description,
    study_title, study_abstract, library_strategy, library_selection,
    library_source}}. Study title/abstract are context only, never assigned
    to individual experiments as platform evidence.
    """
    result = {}
    for i in range(0, len(uids), 50):
        chunk = uids[i:i + 50]
        url = EUTILS + "efetch.fcgi?" + urllib.parse.urlencode(
            {"db": "sra", "id": ",".join(chunk),
             "rettype": "full", "retmode": "xml"})
        xml = get(url, timeout=120)
        time.sleep(0.4)
        root = ET.fromstring(xml)
        for pkg in root.iter("EXPERIMENT_PACKAGE"):
            exp = pkg.find("EXPERIMENT")
            if exp is None:
                continue
            acc = exp.get("accession", "")
            entry = {"construction_protocol": "", "design_description": "",
                     "study_title": "", "study_abstract": "",
                     "library_strategy": "", "library_selection": "",
                     "library_source": ""}
            for tag, key in (("LIBRARY_CONSTRUCTION_PROTOCOL", "construction_protocol"),
                             ("DESIGN_DESCRIPTION", "design_description"),
                             ("STUDY_TITLE", "study_title"),
                             ("STUDY_ABSTRACT", "study_abstract"),
                             ("LIBRARY_STRATEGY", "library_strategy"),
                             ("LIBRARY_SELECTION", "library_selection"),
                             ("LIBRARY_SOURCE", "library_source")):
                node = pkg.find(".//" + tag)
                if node is not None and node.text:
                    entry[key] = node.text.strip()
            if acc:
                result[acc] = entry
    return result


def ena_experiments(bioprojects):
    """Return list of dicts {experiment_accession, experiment_title, study_accession}."""
    rows = []
    for bp in sorted(set(b for b in bioprojects if b)):
        q = 'study_accession="%s"' % bp
        url = ENA + "?" + urllib.parse.urlencode(
            {"result": "read_experiment", "query": q,
             "fields": "experiment_accession,experiment_title,study_accession",
             "format": "tsv", "limit": "10000"})
        try:
            text = get(url, timeout=60).decode()
        except Exception as e:
            print("  ENA %s failed: %s" % (bp, e), flush=True)
            continue
        time.sleep(0.3)
        for r in csv.DictReader(io.StringIO(text), delimiter="\t"):
            rows.append({k: r.get(k, "") for k in (
                "experiment_accession", "experiment_title", "study_accession")})
    return rows


def ena_samples(accessions):
    """Return {sample_accession: {sample_title, sample_alias, description}}.

    ENA sample descriptions are a high-value evidence layer (genotype /
    tissue / age / platform often stated there when the SRA record is
    empty). Only SAMEA/SAMD/SAMC accessions exist in ENA; SAMN (NCBI) is
    skipped. SAMD often returns nothing -- that is expected, not an error.
    """
    result = {}
    accs = sorted(set(a for a in accessions
                      if a and a[:4] in ("SAME", "SAMD", "SAMC")))
    for acc in accs:
        q = 'sample_accession="%s"' % acc
        url = ENA + "?" + urllib.parse.urlencode(
            {"result": "sample", "query": q,
             "fields": "sample_accession,sample_title,sample_alias,description",
             "format": "json"})
        try:
            data = json.loads(get(url, timeout=60))
        except Exception as e:
            print("  ENA sample %s failed: %s" % (acc, e), flush=True)
            continue
        time.sleep(0.3)
        for r in data:
            result[r.get("sample_accession", acc)] = {
                "sample_title": r.get("sample_title", ""),
                "sample_alias": r.get("sample_alias", ""),
                "description": r.get("description", ""),
            }
    return result


def main():
    species_tsv, pilot_dir = sys.argv[1], sys.argv[2]
    species = []
    with open(species_tsv, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            slug, taxid = line.split("\t")[:2]
            species.append((slug, taxid))
    for slug, taxid in species:
        evdir = os.path.join(pilot_dir, slug, "evidence")
        os.makedirs(evdir, exist_ok=True)
        print("== %s (taxid %s)" % (slug, taxid), flush=True)
        term_a = "txid%s[Organism] AND single cell[All Fields]" % taxid
        term_b = ("txid%s[Organism] AND RNA-Seq[Strategy] AND (%s)"
                  % (taxid, PLATFORM_TERMS))
        ids_a, count_a = esearch(term_a)
        time.sleep(0.4)
        ids_b, count_b = esearch(term_b)
        time.sleep(0.4)
        uids = sorted(set(ids_a) | set(ids_b))
        print("  A=%d B=%d union_uids=%d" % (count_a, count_b, len(uids)), flush=True)
        with open(os.path.join(evdir, "esearch.json"), "w") as fh:
            json.dump({"query_a": term_a, "count_a": count_a, "ids_a": ids_a,
                       "query_b": term_b, "count_b": count_b, "ids_b": ids_b,
                       "union_uids": uids}, fh, indent=2)
        runs = efetch_runinfo(uids) if uids else []
        print("  runs=%d" % len(runs), flush=True)
        with open(os.path.join(evdir, "runinfo.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(runs[0].keys()) if runs else [])
            w.writeheader()
            w.writerows(runs)
        bios = efetch_biosample([r.get("BioSample", "") for r in runs])
        print("  biosamples=%d" % len(bios), flush=True)
        with open(os.path.join(evdir, "biosample.json"), "w") as fh:
            json.dump(bios, fh, indent=2, ensure_ascii=False)
        ena = ena_experiments([r.get("BioProject", "") for r in runs])
        print("  ena_experiments=%d" % len(ena), flush=True)
        with open(os.path.join(evdir, "ena_experiments.tsv"), "w", newline="") as fh:
            w = csv.DictWriter(
                fh, fieldnames=["experiment_accession", "experiment_title",
                                "study_accession"], delimiter="\t")
            w.writeheader()
            w.writerows(ena)
        ena_s = ena_samples([r.get("BioSample", "") for r in runs])
        print("  ena_samples=%d" % len(ena_s), flush=True)
        with open(os.path.join(evdir, "ena_samples.json"), "w") as fh:
            json.dump(ena_s, fh, indent=2, ensure_ascii=False)
        sra = efetch_sra_experiments(uids)
        print("  sra_experiments=%d" % len(sra), flush=True)
        with open(os.path.join(evdir, "sra_experiments.json"), "w") as fh:
            json.dump(sra, fh, indent=2, ensure_ascii=False)
        print("  done %s" % slug, flush=True)


if __name__ == "__main__":
    main()
