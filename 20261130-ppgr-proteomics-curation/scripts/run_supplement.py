#!/usr/bin/env python3
"""Supplementary enumeration pass (ProteomeCentral PROXI recovery).

For each species: re-run count (EBI/PRIDE + PROXI union, organism-verified).
If the verified accession set grew vs the existing package (pilot/ or
batch/), re-pull + re-curate the full verified set into supplement/<slug>/
and verify. Existing packages are never modified.

Usage: run_supplement.py <agent_dir>
Progress: supplement/supplement_done.txt, supplement/supplement_summary.tsv
(slug, old_rows, new_rows, added), supplement/supplement.log.
"""
import json
import os
import subprocess
import sys
import time


def log(msg):
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}", flush=True)


def existing_package(agent_dir, slug):
    for sub in ("pilot", "batch"):
        p = os.path.join(agent_dir, sub, slug, "proteomics-metadata.json")
        if os.path.isfile(p):
            return p
    return None


def main():
    agent_dir = sys.argv[1]
    scripts = os.path.join(agent_dir, "scripts")
    supp_dir = os.path.join(agent_dir, "supplement")
    os.makedirs(supp_dir, exist_ok=True)
    done_path = os.path.join(supp_dir, "supplement_done.txt")
    done = set()
    if os.path.exists(done_path):
        done = {ln.strip() for ln in open(done_path) if ln.strip()}
    summary_path = os.path.join(supp_dir, "supplement_summary.tsv")
    if not os.path.exists(summary_path):
        with open(summary_path, "w") as f:
            f.write("slug\told_rows\tnew_rows\tadded\tverify\n")
    species = {}
    for fn in ("pilot_species.tsv", "batch_species.tsv"):
        path = os.path.join(agent_dir, "data", fn)
        if os.path.exists(path):
            for line in open(path):
                line = line.strip()
                if line:
                    p = line.split("\t")
                    species[p[0]] = p[1]
    for slug, taxid in sorted(species.items()):
        if slug in done:
            continue
        pkg = existing_package(agent_dir, slug)
        old_accs = []
        if pkg:
            old_accs = [r["study_accession"] for r in json.load(open(pkg))["rows"]]
        sdir = os.path.join(supp_dir, slug)
        os.makedirs(sdir, exist_ok=True)
        tmp_tsv = os.path.join(sdir, "_one_species.tsv")
        out_tsv = os.path.join(sdir, "_count.tsv")
        with open(tmp_tsv, "w") as f:
            f.write(f"{slug}\t{taxid}\n")
        r = subprocess.run([sys.executable, os.path.join(scripts, "count_proteomics.py"), tmp_tsv, out_tsv],
                           capture_output=True, text=True)
        if r.returncode != 0:
            log(f"{slug}: COUNT FAILED {r.stderr.strip()[-200:]}")
            continue
        parts = open(out_tsv).read().splitlines()[1].split("\t")
        verified_accs = parts[5].split(";") if len(parts) > 5 and parts[5] else []
        added = [a for a in verified_accs if a not in old_accs]
        new_rows, verify = len(old_accs), "UNCHANGED"
        if added:
            acc_file = os.path.join(sdir, "accessions.txt")
            with open(acc_file, "w") as f:
                f.write("\n".join(verified_accs) + "\n")
            r = subprocess.run([sys.executable, os.path.join(scripts, "pull_proteomics_evidence.py"), slug, acc_file, sdir],
                               capture_output=True, text=True)
            if r.returncode != 0:
                log(f"{slug}: PULL FAILED {r.stderr.strip()[-200:]}")
                continue
            r = subprocess.run([sys.executable, os.path.join(scripts, "curate_proteomics.py"), slug, sdir],
                               capture_output=True, text=True)
            if r.returncode != 0:
                log(f"{slug}: CURATE FAILED {r.stderr.strip()[-200:]}")
                continue
            src = os.path.join(sdir, "proteomics-metadata.proposed.json")
            dst = os.path.join(sdir, "proteomics-metadata.json")
            with open(dst, "wb") as fh:
                fh.write(open(src, "rb").read())
            new_doc = json.load(open(dst))
            new_accs = [r2["study_accession"] for r2 in new_doc["rows"]]
            missing_old = [a for a in old_accs if a not in new_accs]
            if missing_old:
                log(f"{slug}: REGRESSION old accessions lost: {missing_old}")
                continue
            new_rows = len(new_accs)
            r = subprocess.run([sys.executable, os.path.join(scripts, "verify_proteomics.py"), slug, "--dir", supp_dir],
                               capture_output=True, text=True)
            verify = "PASS" if r.returncode == 0 else "FAIL"
            if verify != "PASS":
                log(f"{slug}: VERIFY FAIL {r.stdout.strip()[-200:]}")
                continue
        with open(summary_path, "a") as f:
            f.write(f"{slug}\t{len(old_accs)}\t{new_rows}\t{len(added)}\t{verify}\n")
        with open(done_path, "a") as f:
            f.write(slug + "\n")
        log(f"{slug}: old={len(old_accs)} new={new_rows} added={len(added)} {verify}")
    log("SUPPLEMENT DONE")


if __name__ == "__main__":
    main()
