#!/usr/bin/env python3
"""Merge-style supplement for species where full re-verification is blocked
by flaky upstream APIs.

Old rows keep their existing on-disk evidence (never re-verified, never
dropped). Only NEW candidates (enumerated minus old accessions) are
organism-verified, pulled and curated, then merged with the old rows.

Usage: merge_supplement.py <agent_dir> <slug> <taxid>
Writes supplement/<slug>/proteomics-metadata.json (+ source/, EVIDENCE.md).
"""
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}


def load_count_module(agent_dir):
    path = os.path.join(agent_dir, "scripts", "count_proteomics.py")
    spec = importlib.util.spec_from_file_location("count_proteomics", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fetch(url, timeout=30, attempts=2):
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = e
            if i + 1 < attempts:
                time.sleep(3)
    raise last


def verify_taxids(acc):
    try:
        p = json.loads(fetch(f"https://www.ebi.ac.uk/pride/ws/archive/v2/projects/{acc}"))
        return [o["accession"][5:] for o in p.get("organisms", []) if o.get("accession", "").startswith("NEWT:")]
    except Exception:
        pass
    xml = fetch(f"https://proteomecentral.proteomexchange.org/cgi/GetDataset?ID={acc}-1&outputMode=XML&test=no")
    return re.findall(r"taxonomy: NCBI TaxID\" value=\"(\d+)\"", xml)


def main():
    agent_dir, slug, taxid = sys.argv[1], sys.argv[2], sys.argv[3]
    scripts = os.path.join(agent_dir, "scripts")
    old_pkg = None
    for sub in ("pilot", "batch"):
        p = os.path.join(agent_dir, sub, slug, "proteomics-metadata.json")
        if os.path.isfile(p):
            old_pkg = os.path.join(agent_dir, sub, slug)
            break
    old_doc = json.load(open(os.path.join(old_pkg, "proteomics-metadata.json")))
    old_rows = old_doc["rows"]
    old_accs = [r["study_accession"] for r in old_rows]
    old_src = open(os.path.join(old_pkg, "source", f"{slug}.tsv")).read().splitlines()
    print(f"{slug}: old rows={len(old_rows)}", flush=True)

    mod = load_count_module(agent_dir)
    latin = mod.latin_of(slug)
    cand = set()
    for fn, name in [(mod.ebi_search_accessions, "ebi"), (mod.pride_keyword_accessions, "pride-kw"), (mod.proxi_accessions, "proxi")]:
        try:
            got = set(fn(latin))
            cand |= got
            print(f"  {name}: {len(got)}", flush=True)
        except Exception as e:
            print(f"  {name} ERR {e}", flush=True)
        time.sleep(0.4)
    new_candidates = sorted(c for c in cand if c not in old_accs)
    print(f"  enumerated={len(cand)} new_candidates={len(new_candidates)}: {new_candidates}", flush=True)

    supp_dir = os.path.join(agent_dir, "supplement", slug)
    os.makedirs(supp_dir, exist_ok=True)
    verified_new, excluded, unverifiable = [], [], []
    for acc in new_candidates:
        try:
            taxids = verify_taxids(acc)
        except Exception as e:
            unverifiable.append((acc, str(e)[:80]))
            print(f"  {acc}: UNVERIFIABLE {str(e)[:80]}", flush=True)
            continue
        if taxid in taxids:
            verified_new.append(acc)
            print(f"  {acc}: VERIFIED", flush=True)
        else:
            excluded.append((acc, taxids))
            print(f"  {acc}: excluded taxids={taxids}", flush=True)
        time.sleep(0.3)

    new_rows, new_src_rows, pull_failed = [], [], []
    for acc in verified_new:
        one_dir = os.path.join(supp_dir, "newonly", acc)
        os.makedirs(one_dir, exist_ok=True)
        acc_file = os.path.join(one_dir, "accessions.txt")
        open(acc_file, "w").write(acc + "\n")
        r = subprocess.run([sys.executable, os.path.join(scripts, "pull_proteomics_evidence.py"), slug, acc_file, one_dir],
                           capture_output=True, text=True)
        if r.returncode != 0:
            pull_failed.append((acc, r.stderr.strip()[-120:]))
            print(f"  {acc}: PULL FAILED", flush=True)
            continue
        r = subprocess.run([sys.executable, os.path.join(scripts, "curate_proteomics.py"), slug, one_dir],
                           capture_output=True, text=True)
        if r.returncode != 0:
            pull_failed.append((acc, "curate: " + r.stderr.strip()[-120:]))
            print(f"  {acc}: CURATE FAILED", flush=True)
            continue
        doc = json.load(open(os.path.join(one_dir, "proteomics-metadata.proposed.json")))
        new_rows.extend(doc["rows"])
        src_lines = open(os.path.join(one_dir, "source", f"{slug}.tsv")).read().splitlines()[1:]
        new_src_rows.extend(src_lines)
        print(f"  {acc}: curated {len(doc['rows'])} row(s)", flush=True)

    merged_rows = list(old_rows)
    seen = set(old_accs)
    for r in new_rows:
        if r["study_accession"] not in seen:
            merged_rows.append(r)
            seen.add(r["study_accession"])
    merged_src = [old_src[0]] + old_src[1:] + [ln for ln in new_src_rows if ln.split("\t")[0] not in old_accs]
    src_dir = os.path.join(supp_dir, "source")
    os.makedirs(src_dir, exist_ok=True)
    src_path = os.path.join(src_dir, f"{slug}.tsv")
    src_bytes = ("\n".join(merged_src) + "\n").encode()
    open(src_path, "wb").write(src_bytes)
    doc = {"schema_version": 1, "source_sha256": hashlib.sha256(src_bytes).hexdigest(),
           "source_label": old_doc.get("source_label", "PRIDE/ProteomeXchange project records"), "rows": merged_rows}
    with open(os.path.join(supp_dir, "proteomics-metadata.json"), "w") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(supp_dir, "EVIDENCE.md"), "w") as f:
        f.write(f"# {slug} proteomics supplement (merge)\n\n")
        f.write(f"- Old rows kept as-is ({len(old_rows)}), evidence in original package.\n")
        f.write(f"- New candidates enumerated: {len(new_candidates)}; verified: {len(verified_new)}; curated rows added: {len(merged_rows) - len(old_rows)}.\n")
        for acc, t in excluded:
            f.write(f"- Excluded {acc}: organism taxids {t} != {taxid}.\n")
        for acc, e in unverifiable:
            f.write(f"- Unverifiable {acc}: {e}\n")
        for acc, e in pull_failed:
            f.write(f"- Verified but evidence pull failed {acc}: {e}\n")
    r = subprocess.run([sys.executable, os.path.join(scripts, "verify_proteomics.py"), slug, "--dir", os.path.join(agent_dir, "supplement")],
                       capture_output=True, text=True)
    print(r.stdout.strip(), flush=True)
    print(f"MERGE RESULT {slug}: old={len(old_rows)} new={len(merged_rows)} added={len(merged_rows) - len(old_rows)} verify_rc={r.returncode}", flush=True)


if __name__ == "__main__":
    main()
