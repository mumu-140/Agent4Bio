#!/usr/bin/env python3
"""Curate study-level metabolomics metadata rows from pulled evidence."""
import csv, hashlib, io, json, os, re, sys

TISSUES = ["leaf", "leaves", "root", "roots", "fruit", "berry", "berries", "seed", "seeds",
           "flower", "flowers", "stem", "bark", "grain", "bud", "buds", "petal", "peel",
           "pulp", "juice", "xylem", "phloem", "callus", "shoot", "needle", "cone"]
STRESS = ["drought", "salt", "salinity", "cold", "chilling", "freezing", "heat", "high temperature",
          "pathogen", "infection", "infected", "fungal", "bacterial", "viral", "uv", "ozone",
          "nutrient deficiency", "nitrogen", "phosphorus", "iron deficiency", "heavy metal",
          "cadmium", "wounding", "flooding", "waterlogging", "shading", "light"]
STAGES = ["seedling", "flowering", "fruiting", "ripening", "mature", "maturity", "veraison",
          "germination", "senescence", "dormancy", "overwintering"]
CULTIVAR_RE = re.compile(r"(?:cultivar|variety|genotype|cv\.?)\s+['\"]?([A-Z][A-Za-z0-9\-]+(?:\s+[A-Z][A-Za-z0-9\-]+){0,2})")
WINE_RE = re.compile(r"\b(wine|winemaking|wine-making|fermentation|fermenting|must|oenolog)", re.I)
PLATFORM_RE = re.compile(r"(UPLC|HPLC|LC-MS|LC/MS|GC-MS|GC/MS|NMR|Orbitrap|QTOF|TOF|Triple Quad|QQQ|"
                         r"Thermo|Agilent|Waters|Bruker|Shimadzu|Sciex|AB Sciex)[^\n,;]{0,60}", re.I)

def find_first(text, vocab):
    low = text.lower()
    for w in vocab:
        if re.search(r"(?<![a-z])" + re.escape(w) + r"(?![a-z])", low):
            return w
    return ""

def sample_field(chars, needles):
    for col, vals in chars.items():
        low = col.lower()
        if any(n in low for n in needles) and vals:
            return ";".join(vals[:4])
    return ""

def curate(ev):
    rows = []
    for st in ev["studies"]:
        text = (st.get("title", "") + " " + st.get("description", "") + " " +
                st.get("ebi", {}).get("description", "")).strip()
        chars = st.get("sample_chars", {}) or {}
        tissue = sample_field(chars, ["organism part", "tissue", "organ"]) or find_first(text, TISSUES)
        treatment = sample_field(chars, ["treatment", "stress", "condition"]) or find_first(text, STRESS)
        if treatment.lower() in ("control", "mock", "untreated", "normal", "ck"):
            treatment = ""
        stage = sample_field(chars, ["timepoint", "time point", "developmental stage", "growth stage", "age"]) or find_first(text, STAGES)
        genotype = sample_field(chars, ["variant", "genotype", "cultivar", "strain", "line"])
        if not genotype:
            m = CULTIVAR_RE.search(text)
            genotype = m.group(1).strip() if m else ""
        assays = st.get("assays", [])
        measurement = assays[0]["measurement"] if assays else ""
        technology = assays[0]["technology"] if assays else ""
        if not technology and st.get("ebi", {}).get("technology_type"):
            technology = st["ebi"]["technology_type"][0]
        proto_text = " ".join(p.get("name", "") + " " + p.get("description", "") for p in st.get("protocols", []))
        pm = PLATFORM_RE.search(proto_text + " " + text)
        platform = pm.group(0).strip() if pm else ""
        defaults = []
        if not treatment:
            treatment = "control"; defaults.append("treatment")
        if not genotype:
            genotype = "WT"; defaults.append("genotype")
        if not tissue:
            tissue = "whole_plant"; defaults.append("tissue")
        conf = "H" if not defaults else "M"
        rows.append({
            "study_accession": st["id"], "tissue": tissue, "treatment": treatment,
            "genotype": genotype, "growth_time": stage, "platform": platform,
            "measurement_type": measurement, "technology": technology,
            "default_used": ";".join(defaults), "confidence": conf, "assay": "metabolomics",
            "_wine": bool(WINE_RE.search(text)),
        })
    return rows

if __name__ == "__main__":
    slug, ev_dir, out_dir = sys.argv[1], sys.argv[2], sys.argv[3]
    ev = json.load(open(os.path.join(ev_dir, "evidence.json")))
    rows = curate(ev)
    wine = sum(1 for r in rows if r.pop("_wine"))
    os.makedirs(os.path.join(out_dir, "source"), exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter="\t", lineterminator="\n")
    w.writerow(["study_accession", "organism", "title", "technology_type"])
    for st in ev["studies"]:
        w.writerow([st["id"], ev["latin"], (st.get("title", "") or "")[:200],
                    ";".join(st.get("ebi", {}).get("technology_type", []))])
    src_text = buf.getvalue()
    with open(os.path.join(out_dir, "source", "source.tsv"), "w") as f:
        f.write(src_text)
    doc = {"schema_version": 1, "source_sha256": hashlib.sha256(src_text.encode()).hexdigest(),
           "source_label": "MetaboLights study records (EBI Search + ISA)", "rows": rows}
    with open(os.path.join(out_dir, "metabolomics-metadata.json"), "w") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, "EVIDENCE.md"), "w") as f:
        f.write("# %s\n\n- enumerated: %d\n- organism-verified: %d\n- curated rows: %d\n- wine/fermentation-related: %d\n"
                % (slug, ev["enumerated"], ev["verified"], len(rows), wine))
    print(slug, "rows:", len(rows), "wine-related:", wine)
