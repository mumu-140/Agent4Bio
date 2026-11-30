#!/usr/bin/env python3
"""Curate single-cell proposed metadata from pulled evidence (pilot, v4).

Usage: curate_singlecell.py <pilot_dir> <slug>
Reads pilot_dir/<slug>/evidence/{runinfo.csv, biosample.json,
ena_experiments.tsv, ena_samples.json, sra_experiments.json}. Writes
pilot_dir/<slug>/:
  expression-metadata.proposed.json (14-key rows, one per resolvable run)
  trace.json                         (per-row evidence source per field)
  source/<slug>.tsv                  (run-level source table, hashed)
  <slug>.unresolved.tsv              (runs with single-cell evidence but no platform)
  <slug>.excluded.tsv                (bulk / empty run / cross-archive duplicate)
  EVIDENCE.md                        (draft)
Platform/resolution/spatial/assay are detected from the SRA construction
protocol + design, then ENA experiment title, then BioSample attributes,
then the ENA sample description (STANDARD §3). Runs with no detectable
platform are NOT put in the JSON (they would fail verification); they go
to .unresolved.tsv.
Two pre-rules run before platform detection (pilot findings 2026-11-25):
  - empty runs (spots=0) are excluded, never curated;
  - cross-archive duplicates (same library registered in 2+ archives,
    identical spots/bases, hash-confirmed when hashes exist) keep only
    the registration with the most complete sample metadata.
Batch findings 2026-11-26 added:
  - non-transcriptome strategies (WGS / ATAC-seq / Hi-C) are excluded;
  - "chromium" only matches 10x outside heavy-metal contexts;
  - Smart-seq needs single-cell corroboration (low-input bulk exists);
  - LibrarySource SINGLE CELL and scRNA/snRNA abbreviations count as
    single-cell evidence for the bulk/unresolved split.
Field defaults follow the bulk rule: tissue=whole_plant, treatment=control,
genotype=WT, each traced in default_used (";"-joined, treatment first).
"""
import csv
import hashlib
import json
import os
import re
import sys

# (platform, assay, resolution, spatial) by keyword, in priority order.
# Detection order per run: SRA construction protocol + design description
# (per-experiment evidence) -> ENA experiment title -> BioSample attributes.
# Study title/abstract is context only and is NEVER used for platform.
PLATFORM_RULES = [
    ("visium", ("Visium", "spatial", "spot", True)),
    ("geomx", ("GeoMx", "spatial", "spot", True)),
    ("stereo-seq", ("Stereo-seq", "spatial", "subcellular", True)),
    ("stereo_seq", ("Stereo-seq", "spatial", "subcellular", True)),
    ("merfish", ("MERFISH", "spatial", "subcellular", True)),
    ("xenium", ("Xenium", "spatial", "subcellular", True)),
    ("cosmx", ("CosMx", "spatial", "subcellular", True)),
    ("slide-seq", ("Slide-seq", "spatial", "single-cell", True)),
    ("laser capture microdissection", ("LCM", "spatial", "spot", True)),
    ("microdissect", ("LCM", "spatial", "spot", True)),
    ("riboamp", ("LCM", "spatial", "spot", True)),
    ("mars-seq", ("MARS-seq2.0", "scRNA-seq", "single-cell", False)),
    ("chromium", ("10x Chromium", None, "single-cell", False)),
    ("10x genomics", ("10x Chromium", None, "single-cell", False)),
    ("gexscope", ("GEXSCOPE", None, "single-cell", False)),
    ("dnbelab", ("DNBelab", None, "single-cell", False)),
    ("bd rhapsody", ("BD Rhapsody", None, "single-cell", False)),
    ("bd platform", ("BD Rhapsody", None, "single-cell", False)),
    ("smart-seq", ("Smart-seq2", "scRNA-seq", "single-cell", False)),
    ("drop-seq", ("Drop-seq", "scRNA-seq", "single-cell", False)),
    ("cel-seq", ("CEL-seq2", "scRNA-seq", "single-cell", False)),
    ("sci-rna-seq", ("sci-RNA-seq", "scRNA-seq", "single-cell", False)),
    ("split-seq", ("SPLiT-seq", "scRNA-seq", "single-cell", False)),
]
NUCLEI_WORDS = ("nuclei", "nucleus", "snrna", "single-nucleus", "single nucleus")

# Attribute values that mean "no information" -- treat as missing, never as
# a real tissue/treatment/genotype value (pilot finding: cultivar
# "not applicable" would otherwise become a junk genotype).
JUNK_VALUES = {"not applicable", "not collected", "missing", "none", "n/a",
               "na", "not available", "unknown", "not determined"}


def dejunk(v):
    return "" if (v or "").strip().lower() in JUNK_VALUES else v


# "Chromium" is also the heavy metal Cr (stress/treatment studies). Strip
# metal-context phrases before matching the 10x "chromium" keyword, so a
# chromium-stress bulk experiment is not misread as 10x Chromium.
_CHROMIUM_METAL = re.compile(
    r"chromium\s+(?:stress|and\s+copper|treatment|toxicity|exposure)"
    r"|chromium\s*\(\s*cr\b")


def dechromium(text):
    return _CHROMIUM_METAL.sub(" ", text or "")


def norm(s):
    return (s or "").strip().lower()


def pick_attr(attrs, *keys):
    """Find an attribute value by key substrings (case-insensitive), in order."""
    low = {k.lower(): v for k, v in attrs.items() if not k.startswith("_")}
    for key in keys:
        if key in low:
            return low[key]
    for key in keys:
        for k, v in low.items():
            if key in k:
                return v
    return ""


def clean_tissue(v):
    v = norm(v)
    v = re.sub(r"\s+", " ", v)
    v = re.sub(r"\s*\(?\s*(replicate|rep|sample)\s*\d+\s*\)?\s*$", "", v)
    return v


def clean_genotype(v):
    """Normalize a genotype value: lowercase, 'wild type' -> 'WT'."""
    v = norm(v)
    if v in ("wild type", "wildtype", "wild-type"):
        return "WT"
    return v


def clean_treatment(v):
    """Normalize a treatment value: lowercase, strip embedded time quantities
    and replicate suffixes (they belong in growth_time / are not treatment)."""
    v = norm(v)
    v = re.sub(r"\d+(?:\.\d+)?\s*(dpi|hpi|years?|months?|weeks?|days?|hours?|hrs?|h|d)(?![a-z])", "", v)
    v = re.sub(r"\b(biorep|rep|replicate)\s*\d+\b", "", v)
    v = re.sub(r"\s+", " ", v).strip(" ;,")
    return v


# Tissue words recoverable from the experiment/sample title, used ONLY when
# the BioSample has no tissue attribute. Trace records the matched word.
TITLE_TISSUE = [
    ("xylem", "xylem"),
    ("root", "root"),
    ("stem", "stem"),
    ("leaves", "leaf"),
    ("leaf", "leaf"),
    ("fiber", "fiber"),
    ("vessel", "vessel"),
    ("flower", "flower"),
    ("fruit", "fruit"),
    ("berry", "berry"),
    ("seed", "seed"),
]


def clean_time(v):
    """Keep only a time quantity with a unit; else empty."""
    v = norm(v)
    m = re.search(r"(\d+(?:\.\d+)?)[\s-]*(dpi|hpi|years?|months?|weeks?|days?|hours?|hrs?|h|d)(?![a-z])", v)
    if not m:
        return ""
    num, unit = m.groups()
    unit = {"h": "hours", "hrs": "hours", "d": "days",
            "dpi": "days", "hpi": "hours"}.get(unit, unit)
    if unit in ("year", "month", "week", "day", "hour"):
        unit = unit + "s"
    return "%s %s" % (num, unit)


# Treatment words recoverable from the experiment/sample title, used ONLY
# when the BioSample has no treatment attribute. Study-specific mappings
# must be validated per study; the trace records the matched word.
TITLE_TREATMENT = [
    ("tension", "tension wood"),
    ("opposite", "opposite wood"),
    ("vertical", "normal wood"),
    ("powdery mildew", "powdery mildew infection"),
    ("oomycete", "oomycete infection"),
    ("infected", "infection"),
    ("mock", "mock"),
    ("drought", "drought"),
    ("salt", "salt"),
    ("heat", "heat"),
    ("cold", "cold"),
]


def main():
    pilot_dir, slug = sys.argv[1], sys.argv[2]
    evdir = os.path.join(pilot_dir, slug, "evidence")
    outdir = os.path.join(pilot_dir, slug)
    os.makedirs(os.path.join(outdir, "source"), exist_ok=True)
    with open(os.path.join(evdir, "runinfo.csv"), newline="") as fh:
        runs = list(csv.DictReader(fh))
    with open(os.path.join(evdir, "biosample.json")) as fh:
        bios = json.load(fh)
    ena_titles = {}
    with open(os.path.join(evdir, "ena_experiments.tsv"), newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            ena_titles[row["experiment_accession"]] = row.get("experiment_title", "")
    with open(os.path.join(evdir, "sra_experiments.json")) as fh:
        sra = json.load(fh)
    ena_samples = {}
    ena_s_path = os.path.join(evdir, "ena_samples.json")
    if os.path.exists(ena_s_path):
        with open(ena_s_path) as fh:
            ena_samples = json.load(fh)

    # --- Pre-rules: empty runs + cross-archive duplicates (2026-11-25) ---
    def sample_score(sam_acc, run_acc):
        attrs = bios.get(sam_acc, {})
        n_attr = sum(1 for k, v in attrs.items()
                     if not k.startswith("_") and dejunk(str(v)))
        has_desc = 1 if (ena_samples.get(sam_acc, {}).get("description")
                         or "").strip() else 0
        prio = {"ERR": 3, "SRR": 2, "DRR": 1, "CRR": 1}.get(run_acc[:3], 0)
        return (has_desc, n_attr, prio)

    empty_runs = set()
    for run in runs:
        if (run.get("spots") or "").strip() in ("0", ""):
            empty_runs.add(run.get("Run", ""))
    # Group non-empty runs by (spots, bases); split by RunHash when two
    # different non-empty hashes appear (different data, not duplicates).
    from collections import defaultdict
    groups = defaultdict(list)
    for run in runs:
        acc = run.get("Run", "")
        if acc in empty_runs:
            continue
        groups[(run.get("spots", ""), run.get("bases", ""))].append(run)
    dup_of = {}
    for key, grp in groups.items():
        if len(grp) < 2:
            continue
        if len(set(r.get("Experiment", "") for r in grp)) < 2:
            continue  # same experiment: split runs, not cross-archive dup
        hashes = set((r.get("RunHash") or "") for r in grp) - {""}
        subgroups = [grp]
        if len(hashes) > 1:
            by_hash = defaultdict(list)
            for r in grp:
                by_hash[r.get("RunHash") or ""].append(r)
            subgroups = [g for g in by_hash.values() if len(g) > 1]
        for sub in subgroups:
            if len(set(r.get("Experiment", "") for r in sub)) < 2:
                continue
            kept = max(sub, key=lambda r: sample_score(
                r.get("BioSample", ""), r.get("Run", "")))
            kept_acc = kept.get("Run", "")
            for r in sub:
                if r.get("Run", "") != kept_acc:
                    dup_of[r.get("Run", "")] = kept_acc

    rows, traces, unresolved, excluded = [], {}, [], []
    src_rows = []
    for run in runs:
        run_acc = run.get("Run", "")
        exp_acc = run.get("Experiment", "")
        sam_acc = run.get("BioSample", "")
        study_acc = run.get("BioProject", "")
        if run_acc in empty_runs:
            excluded.append({
                "run": run_acc, "experiment": exp_acc, "sample": sam_acc,
                "study": study_acc, "title": ena_titles.get(exp_acc, ""),
                "library_selection": run.get("LibrarySelection", ""),
                "reason": "empty run: spots=0, bases=0, no download path "
                          "(data not loaded; recheck later)"})
            continue
        if run_acc in dup_of:
            kept_acc = dup_of[run_acc]
            kept_study = next((r.get("BioProject", "") for r in runs
                               if r.get("Run", "") == kept_acc), "")
            excluded.append({
                "run": run_acc, "experiment": exp_acc, "sample": sam_acc,
                "study": study_acc, "title": ena_titles.get(exp_acc, ""),
                "library_selection": run.get("LibrarySelection", ""),
                "reason": "cross-archive duplicate of %s (identical "
                          "spots/bases in runinfo; same library registered "
                          "in %s and %s)" % (kept_acc, study_acc or "?",
                                              kept_study or "?")})
            continue
        attrs = bios.get(sam_acc, {})
        sra_entry = sra.get(exp_acc, {})
        # Per-experiment text first (construction protocol + design description),
        # then ENA title, then BioSample attributes. Study title is NOT used.
        exp_text = " ".join([sra_entry.get("construction_protocol", ""),
                             sra_entry.get("design_description", "")]).lower()
        ena_text = ena_titles.get(exp_acc, "").lower()
        attr_text = " ".join(str(v) for v in attrs.values()).lower()
        ena_s = ena_samples.get(sam_acc, {})
        ena_desc = (ena_s.get("description") or "")
        ena_desc_text = " ".join([ena_desc, ena_s.get("sample_alias", ""),
                                  ena_s.get("sample_title", "")]).lower()
        lib_strategy = (sra_entry.get("library_strategy")
                        or run.get("LibraryStrategy") or "").strip()
        lib_source = (sra_entry.get("library_source")
                      or run.get("LibrarySource") or "").lower()
        # Non-transcriptome strategies are out of scope (STANDARD §0):
        # WGS (incl. single-cell CNV / REPLI-g genotyping), ATAC, Hi-C.
        if lib_strategy in ("WGS", "ATAC-seq", "Hi-C"):
            excluded.append({
                "run": run_acc, "experiment": exp_acc, "sample": sam_acc,
                "study": study_acc, "title": ena_titles.get(exp_acc, ""),
                "library_selection": run.get("LibrarySelection", ""),
                "reason": "not transcriptome: %s (out of scope)" % lib_strategy})
            continue
        if ("atac-seq" in exp_text or "scatac" in exp_text
                or "atac-seq" in ena_text or "scatac" in ena_text):
            excluded.append({
                "run": run_acc, "experiment": exp_acc, "sample": sam_acc,
                "study": study_acc, "title": ena_titles.get(exp_acc, ""),
                "library_selection": run.get("LibrarySelection", ""),
                "reason": "out of scope: ATAC (not transcriptome)"})
            continue
        platform = assay = resolution = None
        spatial = False
        plat_src = ""
        for kw, (plat, ay, res, sp) in PLATFORM_RULES:
            layers = ((exp_text, "SRA construction protocol/design"),
                      (ena_text, "ENA experiment title"),
                      (attr_text, "biosample attributes"),
                      (ena_desc_text, "ENA sample description"))
            matched = False
            for layer_text, layer_name in layers:
                probe = dechromium(layer_text) if kw == "chromium" else layer_text
                if kw in probe:
                    platform, resolution, spatial = plat, res, sp
                    assay = ay
                    plat_src = "%s (%r)" % (layer_name, kw)
                    matched = True
                    break
            if matched:
                break
        if platform is None:
            study_title = (sra_entry.get("study_title", "") or "").lower()
            all_evidence = exp_text + " " + study_title
            # Single-cell evidence: text words (incl. scRNA/snRNA
            # abbreviations) OR LibrarySource stating SINGLE CELL.
            has_sc_evidence = (
                any(w in all_evidence for w in (
                    "single-cell", "single cell", "single-nucleus",
                    "single nucleus", "nuclei", "nucleus", "spatial",
                    "scrna", "snrna"))
                or "single cell" in lib_source)
            bulk_reason = ""
            if ("nebnext" in exp_text or "truseq" in exp_text) and "total rna from" in exp_text:
                bulk_reason = "bulk: bulk kit + tissue RNA input"
            elif "smarter cdna synthesis starts with picogram" in exp_text:
                bulk_reason = "bulk: generic SMARTer manual text, not experiment evidence"
            elif not has_sc_evidence:
                bulk_reason = "bulk: no single-cell evidence in record"
            if bulk_reason:
                excluded.append({
                    "run": run_acc, "experiment": exp_acc, "sample": sam_acc,
                    "study": study_acc, "title": ena_titles.get(exp_acc, ""),
                    "library_selection": run.get("LibrarySelection", ""),
                    "reason": bulk_reason})
            elif "single cell" in lib_source and not any(
                    w in (all_evidence + " " + ena_desc_text) for w in (
                        "single-cell", "single cell", "single-nucleus",
                        "single nucleus", "nuclei", "nucleus", "spatial",
                        "scrna", "snrna")):
                # v4.1 (2026-11-29 adjudication): a TRANSCRIPTOMIC SINGLE
                # CELL library_source label ALONE is not evidence -- bulk
                # studies are routinely mislabeled this way (abstracts
                # describe bulk designs). Hold for manual adjudication.
                unresolved.append({
                    "run": run_acc, "experiment": exp_acc, "sample": sam_acc,
                    "study": study_acc, "title": ena_titles.get(exp_acc, ""),
                    "library_selection": run.get("LibrarySelection", ""),
                    "reason": "library_source SINGLE CELL without "
                              "corroborating text; held for manual "
                              "adjudication"})
            else:
                # v4 (2026-11-29): platform is not a gate. Single-cell
                # text evidence without a platform name -> platform
                # "unknown", curate (confidence capped at M below).
                platform = "unknown"
                if "spatial" in all_evidence:
                    assay, resolution, spatial = "spatial", "spot", True
                else:
                    resolution, spatial = "single-cell", False
                plat_src = ("unknown (single-cell evidence, no platform "
                            "name in record)")
            if platform is None:
                continue
        # Smart-seq kits are also used for low-input BULK RNA-seq. A
        # Smart-seq keyword alone does not prove single-cell: require
        # corroboration (LibrarySource SINGLE CELL or isolation words).
        if platform == "Smart-seq2":
            iso_text = exp_text + " " + ena_text + " " + attr_text + " " + ena_desc_text
            corroborated = (
                "single cell" in lib_source
                or any(w in iso_text for w in (
                    "single cell", "single-cell", "nuclei", "nucleus",
                    "protoplast", "sorted", "facs", "cell suspension")))
            if not corroborated:
                excluded.append({
                    "run": run_acc, "experiment": exp_acc, "sample": sam_acc,
                    "study": study_acc, "title": ena_titles.get(exp_acc, ""),
                    "library_selection": run.get("LibrarySelection", ""),
                    "reason": "bulk: Smart-seq low-input kit without "
                              "single-cell isolation evidence"})
                continue
        if assay is None:
            all_text = exp_text + " " + ena_text + " " + attr_text
            assay = "snRNA-seq" if any(w in all_text for w in NUCLEI_WORDS) else "scRNA-seq"
        # tissue / treatment / genotype / growth_time from BioSample attributes
        tissue_raw = dejunk(pick_attr(attrs, "tissue", "organ", "body site"))
        treat_raw = dejunk(pick_attr(attrs, "treatment", "condition", "stress", "exposure"))
        geno_raw = dejunk(pick_attr(attrs, "genotype", "cultivar", "variety", "strain",
                             "genetic background", "ecotype"))
        time_raw = pick_attr(attrs, "age", "developmental stage", "growth",
                             "time point", "timepoint", "collection time")
        tissue = clean_tissue(tissue_raw)
        tissue_src = ("biosample %r" % tissue_raw) if tissue_raw else ""
        treatment = clean_treatment(treat_raw)
        treat_src = ("biosample %r" % treat_raw) if treat_raw else ""
        genotype = clean_genotype(geno_raw)
        growth_time = clean_time(time_raw)
        time_src = ("biosample %r" % time_raw) if growth_time else ""
        # Title fallback: treatment / time may live in the experiment title
        # when the BioSample has no such attribute (pilot finding).
        title_text = " ".join([ena_titles.get(exp_acc, ""),
                               attrs.get("_title", "")]).lower()
        if not treatment:
            for kw, val in TITLE_TREATMENT:
                if kw in title_text:
                    treatment = val
                    treat_src = "title (%r)" % kw
                    break
        if not tissue:
            for kw, val in TITLE_TISSUE:
                if kw in title_text:
                    tissue = val
                    tissue_src = "title (%r)" % kw
                    break
        if not growth_time:
            growth_time = clean_time(title_text)
            if growth_time:
                time_src = "title"
        # ENA sample description fallback: genotype / tissue / age are often
        # stated there when the BioSample attributes are empty or junk
        # (pilot finding). Only fills still-empty fields; traced.
        geno_src = ("biosample %r" % geno_raw) if geno_raw else ""
        if ena_desc:
            if not genotype:
                m = re.search(r"genotype[^A-Za-z0-9]{0,4}([A-Za-z0-9][\w.-]*)",
                              ena_desc, re.IGNORECASE)
                if m:
                    genotype = clean_genotype(m.group(1))
                    geno_src = "ENA sample description (genotype %r)" % m.group(1)
            if not tissue:
                for kw, val in TITLE_TISSUE:
                    if kw in ena_desc_text:
                        tissue = val
                        tissue_src = "ENA sample description (%r)" % kw
                        break
            if not growth_time:
                growth_time = clean_time(ena_desc)
                if growth_time:
                    time_src = "ENA sample description"
        defaults = []
        if not treatment:
            treatment = "control"
            defaults.append("treatment")
        if not genotype:
            genotype = "WT"
            defaults.append("genotype")
        if not tissue:
            tissue = "whole_plant"
            defaults.append("tissue")
        confidence = "H" if not defaults else "M"
        if platform == "unknown":
            confidence = "M"
        row = {
            "study_accession": study_acc,
            "experiment_accession": exp_acc,
            "run_accession": run_acc,
            "sample_accession": sam_acc,
            "tissue": tissue,
            "treatment": treatment,
            "genotype": genotype,
            "growth_time": growth_time,
            "platform": platform,
            "resolution": resolution,
            "spatial": spatial,
            "default_used": ";".join(defaults),
            "confidence": confidence,
            "assay": assay,
        }
        rows.append(row)
        traces[run_acc] = {
            "platform": plat_src,
            "assay": "nuclei words" if assay == "snRNA-seq" else plat_src,
            "tissue": tissue_src if tissue_src else "default whole_plant",
            "treatment": treat_src if treat_src else "default control",
            "genotype": geno_src if geno_src else "default WT",
            "growth_time": time_src if growth_time else "empty",
        }
        src_rows.append({
            "run_accession": run_acc, "experiment_accession": exp_acc,
            "sample_accession": sam_acc, "study_accession": study_acc,
            "platform": platform, "assay": assay, "resolution": resolution,
            "spatial": spatial, "experiment_title": ena_titles.get(exp_acc, ""),
            "library_selection": run.get("LibrarySelection", ""),
        })

    # source TSV + hash
    src_path = os.path.join(outdir, "source", slug + ".tsv")
    with open(src_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(src_rows[0].keys()) if src_rows else [],
                           delimiter="\t")
        w.writeheader()
        w.writerows(src_rows)
    with open(src_path, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    doc = {"schema_version": 1, "source_sha256": sha,
           "source_label": "single-cell curation pilot / 2026-11-25",
           "rows": rows}
    with open(os.path.join(outdir, "expression-metadata.proposed.json"), "w") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
    with open(os.path.join(outdir, "trace.json"), "w") as fh:
        json.dump(traces, fh, indent=2, ensure_ascii=False)
    with open(os.path.join(outdir, slug + ".unresolved.tsv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["run", "experiment", "sample", "study",
                                           "title", "library_selection", "reason"],
                           delimiter="\t")
        w.writeheader()
        w.writerows(unresolved)
    with open(os.path.join(outdir, slug + ".excluded.tsv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["run", "experiment", "sample", "study",
                                           "title", "library_selection", "reason"],
                           delimiter="\t")
        w.writeheader()
        w.writerows(excluded)
    # EVIDENCE draft
    plats = {}
    for r in rows:
        plats[r["platform"]] = plats.get(r["platform"], 0) + 1
    n_bulk = sum(1 for e in excluded if e["reason"].startswith("bulk"))
    n_dup = sum(1 for e in excluded
                if e["reason"].startswith("cross-archive duplicate"))
    n_empty = sum(1 for e in excluded if e["reason"].startswith("empty run"))
    with open(os.path.join(outdir, "EVIDENCE.md"), "w") as fh:
        fh.write("# EVIDENCE (pilot draft)\n\n")
        fh.write("- runs pulled: %d; rows curated: %d; unresolved: %d; "
                 "excluded: %d (bulk %d + cross-archive duplicate %d + "
                 "empty run %d)\n" % (
                     len(runs), len(rows), len(unresolved), len(excluded),
                     n_bulk, n_dup, n_empty))
        fh.write("- platforms: %s\n" % ", ".join(
            "%s:%d" % kv for kv in sorted(plats.items())))
        fh.write("- source_sha256: %s\n" % sha)
        fh.write("- confidence: H %d / M %d\n" % (
            sum(1 for r in rows if r["confidence"] == "H"),
            sum(1 for r in rows if r["confidence"] == "M")))
    print("%s: runs=%d rows=%d unresolved=%d excluded=%d platforms=%s" % (
        slug, len(runs), len(rows), len(unresolved), len(excluded), plats))


if __name__ == "__main__":
    main()
