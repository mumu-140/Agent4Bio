#!/usr/bin/env python3
"""Pull full PRIDE project records for verified accessions into evidence/.

Usage: pull_proteomics_evidence.py <slug> <accessions_file> <out_dir>
accessions_file: one PXD accession per line.
Writes <out_dir>/evidence/pride_projects.json (accession -> project record)
and <out_dir>/source/<slug>.tsv (accession, title, organism taxids).
"""
import json
import os
import sys
import time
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


def pull_via_proteomecentral(acc):
    """Fallback for partner-hosted PXD: parse GetDataset XML into a
    PRIDE-like project dict (fields absent in XML stay empty)."""
    import re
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
    def grab(pat):
        m = re.search(pat, xml, re.S)
        return m.group(1).strip() if m else ""
    title = grab(r"<DatasetSummary[^>]*title=\"([^\"]*)\"")
    desc = grab(r"<Description>(.*?)</Description>")
    hosting = grab(r"hostingRepository=\"([^\"]*)\"")
    taxids = re.findall(r"taxonomy: NCBI TaxID\" value=\"(\d+)\"", xml)
    instruments = re.findall(r"<Instrument[^>]*>\s*<cvParam[^>]*name=\"([^\"]*)\"", xml)
    return {
        "accession": acc,
        "title": title,
        "projectDescription": desc,
        "organisms": [{"accession": f"NEWT:{t}", "name": ""} for t in taxids],
        "organismParts": [],
        "sampleAttributes": [],
        "instruments": [{"name": i} for i in instruments],
        "quantificationMethods": [],
        "experimentTypes": [],
        "sampleProcessingProtocol": "",
        "dataProcessingProtocol": "",
        "_source": f"ProteomeCentral GetDataset XML (hostingRepository={hosting})",
    }


def main():
    slug, acc_file, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    accs = [ln.strip() for ln in open(acc_file) if ln.strip()]
    os.makedirs(os.path.join(out_dir, "evidence"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "source"), exist_ok=True)
    projects = {}
    src_lines = ["study_accession\ttitle\torganism_taxids"]
    for acc in accs:
        try:
            p = get_json(f"https://www.ebi.ac.uk/pride/ws/archive/v2/projects/{acc}")
            p["_source"] = "PRIDE API"
        except Exception:
            p = pull_via_proteomecentral(acc)
        projects[acc] = p
        taxids = ";".join(o.get("accession", "")[5:] for o in p.get("organisms", [])
                          if o.get("accession", "").startswith("NEWT:"))
        src_lines.append(f"{acc}\t{p.get('title', '')}\t{taxids}")
        time.sleep(0.3)
    with open(os.path.join(out_dir, "evidence", "pride_projects.json"), "w") as f:
        json.dump(projects, f, indent=1, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(out_dir, "source", f"{slug}.tsv"), "w") as f:
        f.write("\n".join(src_lines) + "\n")
    print(f"{slug}: pulled {len(projects)} projects")


if __name__ == "__main__":
    main()
