#!/usr/bin/env python3
"""Verify one species epigenome-metadata.json against STANDARD v1. Usage: verify_epigenome.py <slug> [--dir DIR]"""
import hashlib, json, os, sys

KEYS = ["study_accession", "experiment_accession", "run_accession", "sample_accession",
        "tissue", "treatment", "genotype", "growth_time", "target",
        "default_used", "confidence", "assay"]
ASSAYS = {"ChIP-Seq", "ATAC-seq", "Bisulfite-Seq", "DNase-Hypersensitivity", "MNase-Seq"}

def main():
    slug = sys.argv[1]
    base = sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else "."
    pkg = os.path.join(base, slug)
    doc = json.load(open(os.path.join(pkg, "epigenome-metadata.json")))
    assert set(doc.keys()) == {"schema_version", "source_sha256", "source_label", "rows"}, doc.keys()
    src = open(os.path.join(pkg, "source", "source.tsv"), "rb").read()
    assert hashlib.sha256(src).hexdigest() == doc["source_sha256"], "source_sha256 mismatch"
    rows = doc["rows"]
    seen = set()
    for i, row in enumerate(rows):
        assert list(row.keys()) == KEYS or set(row.keys()) == set(KEYS), f"row {i} keys"
        assert all(isinstance(v, str) for v in row.values()), f"row {i} non-string"
        assert row["assay"] in ASSAYS, f"row {i} assay {row['assay']}"
        assert row["confidence"] in ("H", "M", ""), f"row {i} confidence"
        assert row["run_accession"] not in seen, f"dup run {row['run_accession']}"
        seen.add(row["run_accession"])
    h = sum(1 for r in rows if r["confidence"] == "H")
    print(f"slug={slug} rows={len(rows)} H={h}")
    print("PASS")

if __name__ == "__main__":
    main()
