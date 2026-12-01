#!/usr/bin/env python3
"""Pull NCBI SRA runinfo + BioSample attributes for one species' epigenome experiments."""
import csv, io, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

STRATEGIES = ["ChIP-Seq", "ATAC-seq", "Bisulfite-Seq", "DNase-Hypersensitivity", "MNase-Seq"]
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"

def fetch(url, timeout=90):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1) ** 2)

def esearch_ids(term):
    q = urllib.parse.urlencode({"db": "sra", "term": term, "retmode": "json", "retmax": 10000})
    return json.loads(fetch(EUTILS + "esearch.fcgi?" + q))["esearchresult"]["idlist"]

def efetch_runinfo(ids):
    rows = []
    for i in range(0, len(ids), 200):
        batch = ids[i:i + 200]
        q = urllib.parse.urlencode({"db": "sra", "id": ",".join(batch), "rettype": "runinfo", "retmode": "text"})
        text = fetch(EUTILS + "efetch.fcgi?" + q)
        rows.extend(list(csv.DictReader(io.StringIO(text))))
        time.sleep(0.4)
    return rows

def biosample_attrs(sample_accs):
    """NCBI BioSample attributes by accession -> {acc: {attr_name: value}}."""
    out = {}
    accs = sorted(set(sample_accs))
    for i in range(0, len(accs), 100):
        batch = accs[i:i + 100]
        term = " OR ".join(f"{a}[Accession]" for a in batch)
        q = urllib.parse.urlencode({"db": "biosample", "term": term, "retmode": "json", "retmax": 10000})
        ids = json.loads(fetch(EUTILS + "esearch.fcgi?" + q))["esearchresult"]["idlist"]
        if not ids:
            continue
        q2 = urllib.parse.urlencode({"db": "biosample", "id": ",".join(ids), "retmode": "xml"})
        xml = fetch(EUTILS + "efetch.fcgi?" + q2)
        root = ET.fromstring(xml)
        for bs in root.iter("BioSample"):
            acc = bs.get("accession", "")
            attrs = {}
            for at in bs.iter("Attribute"):
                name = (at.get("harmonized_name") or at.get("attribute_name") or "").strip().lower()
                if name and at.text:
                    attrs[name] = at.text.strip()
            if acc:
                out[acc] = attrs
        time.sleep(0.4)
    return out


def ena_experiment_titles(bioprojects):
    """ENA read_experiment titles by BioProject -> {experiment_accession: title}."""
    out = {}
    projects = sorted(set(x for x in bioprojects if x))
    for i in range(0, len(projects), 15):
        batch = projects[i:i + 15]
        query = " OR ".join(f'study_accession="{x}"' for x in batch)
        q = urllib.parse.urlencode({
            "result": "read_experiment", "query": query,
            "fields": "experiment_accession,experiment_title", "format": "tsv", "limit": 0})
        text = fetch("https://www.ebi.ac.uk/ena/portal/api/search?" + q, timeout=120)
        for row in csv.DictReader(io.StringIO(text), delimiter="\t"):
            acc = row.get("experiment_accession", "")
            if acc:
                out[acc] = row.get("experiment_title", "")
        time.sleep(0.4)
    return out

def main(slug, taxid, outdir):
    os.makedirs(os.path.join(outdir, "evidence"), exist_ok=True)
    counts, all_ids = {}, []
    for strat in STRATEGIES:
        ids = esearch_ids(f'txid{taxid}[Organism] AND "{strat}"[Library Strategy]')
        counts[strat] = len(ids)
        all_ids.extend(ids)
        print(f"  {strat}: {len(ids)} experiments", flush=True)
        time.sleep(0.4)
    runinfo = efetch_runinfo(sorted(set(all_ids))) if all_ids else []
    print(f"  runinfo rows: {len(runinfo)}", flush=True)
    with open(os.path.join(outdir, "evidence", "runinfo.json"), "w") as f:
        json.dump(runinfo, f)
    attrs = biosample_attrs([r.get("BioSample", "") or r.get("Sample", "") for r in runinfo if r.get("BioSample") or r.get("Sample")])
    print(f"  biosample attrs: {len(attrs)} samples", flush=True)
    with open(os.path.join(outdir, "evidence", "biosample_attrs.json"), "w") as f:
        json.dump(attrs, f)
    titles = ena_experiment_titles([r.get("BioProject", "") for r in runinfo])
    print(f"  experiment titles: {len(titles)}", flush=True)
    with open(os.path.join(outdir, "evidence", "experiment_titles.json"), "w") as f:
        json.dump(titles, f)
    with open(os.path.join(outdir, "evidence", "counts.json"), "w") as f:
        json.dump(counts, f)
    return counts, len(runinfo)

if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), sys.argv[3])
