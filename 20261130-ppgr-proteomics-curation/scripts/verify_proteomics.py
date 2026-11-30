#!/usr/bin/env python3
"""Verify a proteomics-metadata.json against STANDARD v1.

Usage: verify_proteomics.py <slug> [--dir DIR]
Expects <DIR>/<slug>/proteomics-metadata.json (default DIR=pilot).
Checks: 11 keys per row, assay=proteomics, default_used canonical form,
unique study_accession, source_sha256 matches source/<slug>.tsv when present.
"""
import hashlib
import json
import os
import sys

KEYS = ["study_accession", "tissue", "treatment", "genotype", "growth_time",
        "platform", "quantification", "experiment_type", "default_used",
        "confidence", "assay"]
ORDER = ["treatment", "genotype", "tissue"]


def main():
    slug = sys.argv[1]
    base = "pilot"
    if "--dir" in sys.argv:
        base = sys.argv[sys.argv.index("--dir") + 1]
    path = os.path.join(base, slug, "proteomics-metadata.json")
    doc = json.load(open(path))
    rows = doc["rows"]
    for tk in ("schema_version", "source_sha256", "source_label", "rows"):
        if tk not in doc:
            print(f"FAIL: missing top-level key {tk}")
            sys.exit(1)
    problems = []
    seen = set()
    for r in rows:
        if sorted(r.keys()) != sorted(KEYS):
            problems.append(f"{r.get('study_accession')}: keys mismatch {sorted(r.keys())}")
        if r.get("assay") != "proteomics":
            problems.append(f"{r.get('study_accession')}: assay != proteomics")
        du = r.get("default_used", "")
        parts = du.split(";") if du else []
        if parts != [d for d in ORDER if d in parts] or any(p not in ORDER for p in parts):
            problems.append(f"{r.get('study_accession')}: default_used not canonical: {du!r}")
        acc = r.get("study_accession")
        if acc in seen:
            problems.append(f"{acc}: duplicate study_accession")
        seen.add(acc)
        if r.get("confidence") not in ("H", "M", ""):
            problems.append(f"{acc}: bad confidence {r.get('confidence')!r}")
        if r.get("confidence") == "H" and du:
            problems.append(f"{acc}: H with defaults")
    src = os.path.join(base, slug, "source", f"{slug}.tsv")
    if os.path.exists(src):
        sha = hashlib.sha256(open(src, "rb").read()).hexdigest()
        if doc.get("source_sha256") != sha:
            problems.append("source_sha256 mismatch")
    print(f"slug={slug} rows={len(rows)} H={sum(1 for r in rows if r['confidence'] == 'H')}")
    if problems:
        for p in problems:
            print("FAIL:", p)
        sys.exit(1)
    print("PASS")


if __name__ == "__main__":
    main()
