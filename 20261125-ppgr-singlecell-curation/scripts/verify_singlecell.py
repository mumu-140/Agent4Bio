#!/usr/bin/env python3
"""Verify a single-cell expression-metadata.json (14-key schema).

Usage: verify_singlecell.py <slug> [--dir DIR]
Default DIR is output/ (relative to the agent root). Exits 0 on PASS, 1 on FAIL.
Checks: top-level keys, exact 14 keys per row, controlled vocabularies,
assay/resolution/spatial consistency, and prints a count summary.
"""
import argparse
import json
import os
import re
import sys

KEYS = {
    "study_accession", "experiment_accession", "run_accession",
    "sample_accession", "tissue", "treatment", "genotype", "growth_time",
    "platform", "resolution", "spatial", "default_used", "confidence",
    "assay",
}
ASSAYS = {"scRNA-seq", "snRNA-seq", "spatial"}
RESOLUTIONS = {"single-cell", "subcellular", "spot"}
CONFIDENCES = {"H", "M", ""}
SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def fail(errors, msg):
    errors.append(msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug")
    ap.add_argument("--dir", default="output")
    args = ap.parse_args()
    path = os.path.join(args.dir, args.slug, "expression-metadata.json")
    errors = []
    if not os.path.exists(path):
        print("FAIL: missing %s" % path)
        return 1
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    for k in ("schema_version", "source_sha256", "source_label", "rows"):
        if k not in doc:
            fail(errors, "missing top-level key %s" % k)
    if doc.get("schema_version") != 1:
        fail(errors, "schema_version != 1")
    if not SHA_RE.match(doc.get("source_sha256") or ""):
        fail(errors, "source_sha256 is not a sha256 hex string")
    rows = doc.get("rows")
    if not isinstance(rows, list):
        print("FAIL: rows is not a list")
        return 1
    n_sc = n_spatial_sc = n_spot = 0
    platforms = {}
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            fail(errors, "row %d is not an object" % i)
            continue
        if set(row.keys()) != KEYS:
            fail(errors, "row %d keys mismatch: extra=%s missing=%s" % (
                i, sorted(set(row.keys()) - KEYS), sorted(KEYS - set(row.keys()))))
            continue
        assay = row["assay"]
        resolution = row["resolution"]
        spatial = row["spatial"]
        platform = row["platform"]
        if assay not in ASSAYS:
            fail(errors, "row %d bad assay %r" % (i, assay))
        if resolution not in RESOLUTIONS:
            fail(errors, "row %d bad resolution %r" % (i, resolution))
        if not isinstance(spatial, bool):
            fail(errors, "row %d spatial is not a JSON boolean" % i)
        if not platform:
            fail(errors, "row %d empty platform" % i)
        if row["confidence"] not in CONFIDENCES:
            fail(errors, "row %d bad confidence %r" % (i, row["confidence"]))
        # consistency: assay vs resolution vs spatial
        if resolution == "spot" and assay != "spatial":
            fail(errors, "row %d spot resolution but assay %r" % (i, assay))
        if resolution == "subcellular" and assay != "spatial":
            fail(errors, "row %d subcellular resolution but assay %r" % (i, assay))
        if resolution == "single-cell" and assay not in ("scRNA-seq", "snRNA-seq", "spatial"):
            fail(errors, "row %d single-cell resolution but assay %r" % (i, assay))
        if spatial is True and assay != "spatial":
            fail(errors, "row %d spatial=true but assay %r" % (i, assay))
        if spatial is False and assay == "spatial":
            fail(errors, "row %d spatial=false but assay spatial" % i)
        if resolution == "spot" and spatial is not True:
            fail(errors, "row %d spot resolution but spatial != true" % i)
        if assay in ("scRNA-seq", "snRNA-seq"):
            n_sc += 1
        elif assay == "spatial" and resolution in ("single-cell", "subcellular"):
            n_spatial_sc += 1
        elif assay == "spatial" and resolution == "spot":
            n_spot += 1
        platforms[platform] = platforms.get(platform, 0) + 1
    print("slug=%s rows=%d single-cell=%d spatial-single-cell=%d spot=%d" % (
        args.slug, len(rows), n_sc, n_spatial_sc, n_spot))
    print("platforms: %s" % ", ".join(
        "%s:%d" % kv for kv in sorted(platforms.items())))
    if errors:
        print("FAIL (%d errors):" % len(errors))
        for e in errors[:20]:
            print("  - " + e)
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
