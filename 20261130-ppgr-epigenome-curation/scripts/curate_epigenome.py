#!/usr/bin/env python3
"""Curate run-level epigenome rows from runinfo + BioSample attributes (STANDARD v1)."""
import hashlib, json, os, re, sys

KEYS = ["study_accession", "experiment_accession", "run_accession", "sample_accession",
        "tissue", "treatment", "genotype", "growth_time", "target",
        "default_used", "confidence", "assay"]

TISSUES = ["leaf", "root", "stem", "flower", "fruit", "seed", "bud", "bark", "xylem", "phloem",
           "callus", "shoot", "cotyledon", "pollen", "ovule", "embryo", "endosperm", "peel",
           "flesh", "branch", "twig", "needle", "cone", "catkin", "rhizome", "tuber", "whole plant"]
TREATMENTS = ["drought", "salt", "cold", "heat", "aba", "abscisic", "meja", "jasmon", "salicylic",
              "pathogen", "inoculat", "infection", "wounding", "flooding", "submergence", "shade",
              "light", "dark", "nutrient", "nitrogen", "phosphorus", "iron", "cadmium", "copper",
              "zinc", "lead", "uv", "ozone", "ethylene", "gibberellin", "cytokinin", "auxin"]
MARK_RE = re.compile(r"(?<![A-Za-z0-9])(H[234][A-Z](?:\.[A-Z])?(?:me[123]|ac|ub|ph)?|5mC|5hmC|H3K\d+(?:me[123]|ac)?|H4K\d+(?:me[123]|ac)?)(?![A-Za-z0-9])", re.I)

def pick(attrs, names):
    for n in names:
        v = attrs.get(n, "").strip()
        if v and v.lower() not in ("not applicable", "missing", "na", "none", "unknown"):
            return v
    return ""

def find_vocab(text, vocab):
    low = text.lower()
    for w in vocab:
        if w in low:
            return w.replace(" ", "_")
    return ""

def curate(slug, taxid, pkgdir):
    runinfo = json.load(open(os.path.join(pkgdir, "evidence", "runinfo.json")))
    attrs_all = json.load(open(os.path.join(pkgdir, "evidence", "biosample_attrs.json")))
    titles_path = os.path.join(pkgdir, "evidence", "experiment_titles.json")
    titles = json.load(open(titles_path)) if os.path.exists(titles_path) else {}
    rows, excluded, src_lines = [], [], []
    header = None
    for r in runinfo:
        if str(r.get("TaxID", "")) != str(taxid):
            excluded.append((r.get("Run", ""), f"organism TaxID={r.get('TaxID','')}"))
            continue
        if r.get("LibraryStrategy", "") not in ("ChIP-Seq", "ATAC-seq", "Bisulfite-Seq", "DNase-Hypersensitivity", "MNase-Seq"):
            excluded.append((r.get("Run", ""), f"strategy={r.get('LibraryStrategy','')} (esearch lead, runinfo differs)"))
            continue
        attrs = attrs_all.get(r.get("BioSample", "") or r.get("Sample", ""), {})
        title = titles.get(r.get("Experiment", ""), "")
        sample_text = " ".join([r.get("SampleName", ""), r.get("LibraryName", ""), title] + list(attrs.values()))
        tissue = pick(attrs, ["tissue", "tissue_type", "plant_structure", "organism_part", "body_site", "source_name"])
        if not tissue:
            tissue = find_vocab(sample_text, TISSUES)
        treatment = pick(attrs, ["treatment", "stress", "condition", "experimental_factor"])
        if treatment and not find_vocab(treatment, TREATMENTS) and treatment.lower() not in ("control", "untreated", "mock", "none"):
            treatment = treatment  # keep submitter text as direct evidence
        if not treatment:
            treatment = find_vocab(sample_text, TREATMENTS)
        genotype = pick(attrs, ["cultivar", "genotype", "ecotype", "variety", "strain", "isolate"])
        genotype = re.sub(r"^genotype\s+", "", genotype, flags=re.I)
        growth = pick(attrs, ["age", "dev_stage", "developmental_stage", "growth_stage", "time_point"])
        target = ""
        if r.get("LibraryStrategy") == "ChIP-Seq":
            t = pick(attrs, ["chip_antibody", "chip antibody", "antibody", "target", "chip_target"])
            m = MARK_RE.search(t) or MARK_RE.search(sample_text)
            if m:
                target = m.group(1)
            elif re.search(r"(?<![A-Za-z])input(?![A-Za-z])", sample_text, re.I):
                target = "input"
            elif t:
                target = t
        defaults = []
        if not treatment:
            treatment = "control"; defaults.append("treatment")
        if not genotype:
            genotype = "WT"; defaults.append("genotype")
        if not tissue:
            tissue = "whole_plant"; defaults.append("tissue")
        direct = sum(1 for d in ("tissue", "treatment", "genotype") if d not in defaults)
        confidence = "H" if direct == 3 else ("M" if direct >= 1 else "")
        row = {
            "study_accession": r.get("BioProject", ""),
            "experiment_accession": r.get("Experiment", ""),
            "run_accession": r.get("Run", ""),
            "sample_accession": r.get("BioSample", "") or r.get("Sample", ""),
            "tissue": tissue, "treatment": treatment, "genotype": genotype,
            "growth_time": growth, "target": target,
            "default_used": ";".join(defaults), "confidence": confidence,
            "assay": r.get("LibraryStrategy", ""),
        }
        rows.append(row)
        if header is None:
            header = sorted(r.keys())
            src_lines.append("\t".join(header))
        src_lines.append("\t".join(str(r.get(h, "")).replace("\t", " ") for h in header))
    os.makedirs(os.path.join(pkgdir, "source"), exist_ok=True)
    src_text = "\n".join(src_lines) + ("\n" if src_lines else "")
    with open(os.path.join(pkgdir, "source", "source.tsv"), "w") as f:
        f.write(src_text)
    doc = {
        "schema_version": 1,
        "source_sha256": hashlib.sha256(src_text.encode()).hexdigest(),
        "source_label": "NCBI SRA runinfo + BioSample attributes",
        "rows": rows,
    }
    with open(os.path.join(pkgdir, "epigenome-metadata.json"), "w") as f:
        json.dump(doc, f, indent=1)
    with open(os.path.join(pkgdir, "EVIDENCE.md"), "w") as f:
        f.write(f"# EVIDENCE {slug}\n\n")
        f.write(f"- runinfo rows pulled: {len(runinfo)}\n- curated rows: {len(rows)}\n- excluded: {len(excluded)}\n")
        for acc, why in excluded:
            f.write(f"  - {acc}: {why}\n")
        by_assay = {}
        for row in rows:
            by_assay[row["assay"]] = by_assay.get(row["assay"], 0) + 1
        f.write(f"- rows by assay: {by_assay}\n")
        f.write(f"- confidence H: {sum(1 for x in rows if x['confidence']=='H')}, M: {sum(1 for x in rows if x['confidence']=='M')}, empty: {sum(1 for x in rows if not x['confidence'])}\n")
        f.write(f"- target non-empty: {sum(1 for x in rows if x['target'])}\n")
    print(f"{slug}: curated {len(rows)} excluded {len(excluded)}")
    return len(rows), len(excluded)

if __name__ == "__main__":
    curate(sys.argv[1], int(sys.argv[2]), sys.argv[3])
