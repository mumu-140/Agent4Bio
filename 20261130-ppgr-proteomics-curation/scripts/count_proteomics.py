#!/usr/bin/env python3
"""Enumerate proteomics project candidates per species and verify organism.

Enumeration (leads only): EBI Search domain=pride by Latin name + PRIDE
/search/projects keyword. Verification: PRIDE /projects/{PXD} organisms
NEWT taxid must equal the species accepted-name taxid.

Usage: count_proteomics.py <species_tsv> <out_tsv>
species_tsv columns: slug <TAB> taxid
out_tsv columns: slug, taxid, enumerated, verified, excluded_other_organism, verified_accessions(;)
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


def get_json(url, attempts=3):
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except Exception as e:
            last = e
            if i + 1 < attempts:
                time.sleep(2 * (i + 1) ** 2)
    raise last


def latin_of(slug):
    parts = slug.split("_")
    return parts[0].capitalize() + " " + " ".join(parts[1:])


def ebi_search_accessions(latin):
    accs = []
    start = 0
    while True:
        url = "https://www.ebi.ac.uk/ebisearch/ws/rest/pride?" + urllib.parse.urlencode(
            {"query": latin, "format": "json", "size": "100", "start": str(start)})
        d = get_json(url)
        entries = d.get("entries", [])
        accs += [e["id"] for e in entries]
        if len(accs) >= d.get("hitCount", 0) or not entries:
            break
        start += 100
        time.sleep(0.4)
    return accs


def pride_keyword_accessions(latin):
    url = "https://www.ebi.ac.uk/pride/ws/archive/v2/search/projects?" + urllib.parse.urlencode(
        {"keyword": latin, "pageSize": "100", "page": "0"})
    d = get_json(url)
    out = []
    if isinstance(d, list):
        for item in d:
            if isinstance(item, str):
                out.append(item)
            elif isinstance(item, dict) and item.get("accession"):
                out.append(item["accession"])
    return out


def proxi_accessions(latin):
    """ProteomeCentral PROXI enumeration (all PX partners). Best-effort:
    API was 503 on 2026-11-30; failures are logged by caller, not fatal."""
    url = "https://proteomecentral.proteomexchange.org/api/proxi/v0.1/datasets?" + urllib.parse.urlencode(
        {"src": "PCUI", "resultType": "resultset", "species": latin})
    d = get_json(url)
    out = []
    items = d if isinstance(d, list) else d.get("datasets", d.get("results", []))
    for item in items:
        if isinstance(item, dict):
            acc = item.get("identifier") or item.get("accession") or item.get("datasetIdentifier")
            if acc:
                out.append(acc)
        elif isinstance(item, list) and item:
            # resultset rows are positional arrays; accession is first
            out.append(str(item[0]))
    return out


def project_newt_taxids(acc):
    try:
        p = get_json(f"https://www.ebi.ac.uk/pride/ws/archive/v2/projects/{acc}")
        taxids = []
        for o in p.get("organisms", []):
            a = o.get("accession", "")
            if a.startswith("NEWT:"):
                taxids.append(a[5:])
        return taxids
    except Exception:
        pass
    # Fallback: ProteomeCentral GetDataset XML (covers partner-hosted PXD)
    url = f"https://proteomecentral.proteomexchange.org/cgi/GetDataset?ID={acc}-1&outputMode=XML&test=no"
    xml = None
    last = None
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                xml = r.read().decode("utf-8", "replace")
            break
        except Exception as e:
            last = e
            if i < 2:
                time.sleep(2 * (i + 1) ** 2)
    if xml is None:
        raise last
    return re.findall(r"taxonomy: NCBI TaxID\" value=\"(\d+)\"", xml)


def main():
    species_tsv, out_tsv = sys.argv[1], sys.argv[2]
    rows = []
    for line in open(species_tsv):
        line = line.strip()
        if not line:
            continue
        slug, taxid = line.split("\t")[:2]
        latin = latin_of(slug)
        cand = set()
        try:
            cand |= set(ebi_search_accessions(latin))
        except Exception as e:
            print(f"{slug}: ebi search ERR {e}", file=sys.stderr)
        time.sleep(0.4)
        try:
            cand |= set(pride_keyword_accessions(latin))
        except Exception as e:
            print(f"{slug}: pride keyword ERR {e}", file=sys.stderr)
        time.sleep(0.4)
        try:
            cand |= set(proxi_accessions(latin))
        except Exception as e:
            print(f"{slug}: proxi ERR {e}", file=sys.stderr)
        verified, excluded = [], 0
        for acc in sorted(cand):
            try:
                taxids = project_newt_taxids(acc)
            except Exception as e:
                print(f"{slug} {acc}: project fetch ERR {e}", file=sys.stderr)
                continue
            if taxid in taxids:
                verified.append(acc)
            else:
                excluded += 1
            time.sleep(0.3)
        rows.append((slug, taxid, len(cand), len(verified), excluded, ";".join(verified)))
        print(f"{slug}: enumerated={len(cand)} verified={len(verified)} excluded={excluded}")
    with open(out_tsv, "w") as f:
        f.write("slug\ttaxid\tenumerated\tverified\texcluded_other_organism\tverified_accessions\n")
        for r in rows:
            f.write("\t".join(str(x) for x in r) + "\n")


if __name__ == "__main__":
    main()
