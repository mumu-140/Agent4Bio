#!/usr/bin/env python3
"""Checkpointed runner: pull evidence -> curate -> verify per species."""
import csv, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")

def run_species(slug, latin, base):
    ev_dir = os.path.join(base, slug, "evidence")
    out_dir = os.path.join(base, slug)
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "pull_metabolomics_evidence.py"), latin, ev_dir],
                       capture_output=True, text=True)
    print(r.stdout.strip(), flush=True)
    if r.returncode != 0:
        print("PULL FAILED", slug, r.stderr[-300:], flush=True)
        return "FAILED"
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "curate_metabolomics.py"), slug, ev_dir, out_dir],
                       capture_output=True, text=True)
    print(r.stdout.strip(), flush=True)
    if r.returncode != 0:
        print("CURATE FAILED", slug, r.stderr[-300:], flush=True)
        return "FAILED"
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "verify_metabolomics.py"), out_dir],
                       capture_output=True, text=True)
    print(r.stdout.strip(), flush=True)
    return "PASS" if r.returncode == 0 else "VERIFY FAIL"

if __name__ == "__main__":
    species_tsv, base = sys.argv[1], sys.argv[2]
    done_file = os.path.join(base, "done.txt")
    os.makedirs(base, exist_ok=True)
    done = set(open(done_file).read().split()) if os.path.exists(done_file) else set()
    rows = list(csv.DictReader(open(species_tsv), delimiter="\t"))
    summary = []
    for row in rows:
        slug, latin = row["slug"], row["latin"]
        if slug in done:
            continue
        status = run_species(slug, latin, base)
        if status != "FAILED":
            done.add(slug)
            open(done_file, "w").write("\n".join(sorted(done)) + "\n")
        summary.append((slug, status))
    print("BATCH DONE", summary, flush=True)
