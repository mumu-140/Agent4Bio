#!/usr/bin/env python3
"""Checkpointed batch runner: count -> pull -> curate -> verify per species.

Usage: run_batch.py <species_tsv> <agent_dir>
Packages land in <agent_dir>/batch/<slug>/ (same layout as pilot/).
Progress: <agent_dir>/batch/batch_done.txt (one slug per line),
<agent_dir>/batch/batch_summary.tsv, <agent_dir>/batch/batch.log.
Re-running skips slugs already in batch_done.txt.
"""
import hashlib
import json
import os
import subprocess
import sys
import time


def log(msg):
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg}"
    print(line, flush=True)


def main():
    species_tsv, agent_dir = sys.argv[1], sys.argv[2]
    scripts = os.path.join(agent_dir, "scripts")
    batch_dir = os.path.join(agent_dir, "batch")
    os.makedirs(batch_dir, exist_ok=True)
    done_path = os.path.join(batch_dir, "batch_done.txt")
    done = set()
    if os.path.exists(done_path):
        done = {ln.strip() for ln in open(done_path) if ln.strip()}
    summary_path = os.path.join(batch_dir, "batch_summary.tsv")
    if not os.path.exists(summary_path):
        with open(summary_path, "w") as f:
            f.write("slug\ttaxid\tenumerated\tverified\texcluded\trows\tverify\n")
    species = []
    for line in open(species_tsv):
        line = line.strip()
        if line:
            species.append(line.split("\t")[:2])
    for slug, taxid in species:
        if slug in done:
            continue
        sdir = os.path.join(batch_dir, slug)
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
        enumerated, verified, excluded = int(parts[2]), int(parts[3]), int(parts[4])
        accs = parts[5].split(";") if len(parts) > 5 and parts[5] else []
        rows_n, verify = 0, "SKIP"
        if verified > 0:
            acc_file = os.path.join(sdir, "accessions.txt")
            with open(acc_file, "w") as f:
                f.write("\n".join(accs) + "\n")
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
            rows_n = len(json.load(open(dst))["rows"])
        else:
            os.makedirs(os.path.join(sdir, "source"), exist_ok=True)
            src_path = os.path.join(sdir, "source", f"{slug}.tsv")
            with open(src_path, "w") as f:
                f.write("study_accession\ttitle\torganism_taxids\n")
            doc = {"schema_version": 1,
                   "source_sha256": hashlib.sha256(open(src_path, "rb").read()).hexdigest(),
                   "source_label": "PRIDE/ProteomeXchange project records", "rows": []}
            with open(os.path.join(sdir, "proteomics-metadata.json"), "w") as f:
                json.dump(doc, f, indent=1, ensure_ascii=False)
                f.write("\n")
            with open(os.path.join(sdir, "EVIDENCE.md"), "w") as f:
                f.write(f"# {slug} proteomics evidence\n\n- No verified proteomics projects found (enumerated {enumerated}, all excluded or none).\n")
        r = subprocess.run([sys.executable, os.path.join(scripts, "verify_proteomics.py"), slug, "--dir", batch_dir],
                           capture_output=True, text=True)
        verify = "PASS" if r.returncode == 0 else "FAIL"
        if verify != "PASS":
            log(f"{slug}: VERIFY FAIL {r.stdout.strip()[-200:]}")
            continue
        with open(summary_path, "a") as f:
            f.write(f"{slug}\t{taxid}\t{enumerated}\t{verified}\t{excluded}\t{rows_n}\t{verify}\n")
        with open(done_path, "a") as f:
            f.write(slug + "\n")
        log(f"{slug}: enumerated={enumerated} verified={verified} rows={rows_n} verify=PASS")
    log("BATCH DONE")


if __name__ == "__main__":
    main()
