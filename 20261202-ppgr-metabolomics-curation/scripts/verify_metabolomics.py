#!/usr/bin/env python3
"""Verify a metabolomics metadata package: 11 keys, top-level keys, source_sha256, unique studies."""
import hashlib, json, os, sys

KEYS = ["study_accession", "tissue", "treatment", "genotype", "growth_time", "platform",
        "measurement_type", "technology", "default_used", "confidence", "assay"]

def verify(pkg):
    doc = json.load(open(os.path.join(pkg, "metabolomics-metadata.json")))
    problems = []
    for k in ("schema_version", "source_sha256", "source_label", "rows"):
        if k not in doc:
            problems.append("missing top key " + k)
    src = open(os.path.join(pkg, "source", "source.tsv"), "rb").read()
    if hashlib.sha256(src).hexdigest() != doc.get("source_sha256"):
        problems.append("source_sha256 mismatch")
    seen = set()
    for r in doc["rows"]:
        if sorted(r.keys()) != sorted(KEYS):
            problems.append("row keys wrong: " + str(r.get("study_accession")))
        if not r["study_accession"]:
            problems.append("empty study_accession")
        if r["study_accession"] in seen:
            problems.append("dup study " + r["study_accession"])
        seen.add(r["study_accession"])
        if r["assay"] != "metabolomics":
            problems.append("assay wrong " + r["study_accession"])
    return problems

if __name__ == "__main__":
    pkg = sys.argv[1]
    problems = verify(pkg)
    if problems:
        print("FAIL", pkg, problems[:10])
        sys.exit(1)
    print("PASS", pkg)
