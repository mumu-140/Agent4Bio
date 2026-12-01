#!/usr/bin/env python3
"""Checkpointed batch runner: count->pull->curate->verify per species. Usage: run_batch.py <agent_dir>"""
import json, os, subprocess, sys, traceback

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import pull_epigenome_evidence as pull
import curate_epigenome as curate

def main(agent_dir):
    batch_dir = os.path.join(agent_dir, "batch")
    os.makedirs(batch_dir, exist_ok=True)
    done_path = os.path.join(batch_dir, "batch_done.txt")
    summary_path = os.path.join(batch_dir, "batch_summary.tsv")
    done = set(open(done_path).read().split()) if os.path.exists(done_path) else set()
    if not os.path.exists(summary_path):
        with open(summary_path, "w") as f:
            f.write("slug\texperiments\truninfo_rows\tcurated\texcluded\tverify\n")
    species = [ln.split("\t") for ln in open(os.path.join(agent_dir, "data", "batch_species.tsv")).read().splitlines()[1:] if ln.strip()]
    for slug, taxid, _latin in species:
        if slug in done:
            continue
        pkg = os.path.join(batch_dir, slug)
        try:
            counts, n_runinfo = pull.main(slug, int(taxid), pkg)
            n_cur, n_exc = curate.curate(slug, int(taxid), pkg)
            r = subprocess.run([sys.executable, os.path.join(agent_dir, "scripts", "verify_epigenome.py"), slug, "--dir", batch_dir],
                               capture_output=True, text=True)
            ver = "PASS" if r.returncode == 0 else "FAIL"
            if ver == "FAIL":
                print(f"{slug}: VERIFY FAIL\n{r.stdout}\n{r.stderr}", flush=True)
            with open(summary_path, "a") as f:
                f.write(f"{slug}\t{sum(counts.values())}\t{n_runinfo}\t{n_cur}\t{n_exc}\t{ver}\n")
            with open(done_path, "a") as f:
                f.write(slug + "\n")
            print(f"{slug}: exp={sum(counts.values())} curated={n_cur} excluded={n_exc} {ver}", flush=True)
        except Exception:
            print(f"{slug}: FAILED\n{traceback.format_exc()}", flush=True)
            with open(os.path.join(batch_dir, "batch_failed.txt"), "a") as f:
                f.write(slug + "\n")
    print("BATCH DONE", flush=True)

if __name__ == "__main__":
    main(sys.argv[1])
