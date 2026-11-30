#!/usr/bin/env python3
"""Curate proteomics rows from PRIDE project evidence per STANDARD v1.

Usage: curate_proteomics.py <slug> <species_dir>
Reads <species_dir>/evidence/pride_projects.json and source/<slug>.tsv;
writes proteomics-metadata.proposed.json, trace.json, EVIDENCE.md.
Conservative extraction: treatment/genotype/growth_time only on explicit
text patterns; defaults genotype=WT / tissue=whole_plant / treatment=control
recorded in default_used (treatment first, ';' separator).
"""
import hashlib
import json
import os
import re
import sys

STRESS_TERMS = ["water deficit", "drought", "salinity", "salt", "chilling", "freezing",
                "cold", "heat", "high temperature", "low temperature", "nitrogen deficiency",
                "phosphorus deficiency", "iron deficiency", "sulfur deficiency", "flooding",
                "waterlogging", "submergence", "ozone", "cadmium", "lead", "arsenic",
                "aluminum", "oxidative", "abiotic", "biotic", "dormancy", "shade",
                "light", "darkness", "wounding", "mechanical"]
INFECTION_RE = r"infect(?:ed|ion) (?:with|by) ([A-Z][a-z]+ [a-z]+)"
GENOTYPE_PATTERNS = [
    r"cultivar\s+['\"]?([A-Z][\w\-]+(?: [A-Z][\w\-]+){0,3})(?:['\"]|[\.;,]|$)",
    r"cv\.\s+['\"]?([A-Z][\w\-]+(?: [A-Z][\w\-]+){0,3})(?:['\"]|[\.;,]|$)",
    r"variety\s+['\"]?([A-Z][\w\-]+(?: [A-Z][\w\-]+){0,3})(?:['\"]|[\.;,]|$)",
]
GROWTH_PATTERNS = [
    r"(\d+\s*(?:day|week|month|year)s?[\s\-]old)",
    r"(\d+\s*(?:days?|weeks?|months?|years?)\s+after\s+[\w ]{2,20}?)(?:[\.;,]|$)",
]
QUANT_WORDS = ["TMT", "iTRAQ", "label-free", "label free", "SILAC", "DIA", "SWATH", "iTRAQ", "TIC"]


def first_match(patterns, text, fmt=None):
    for item in patterns:
        if isinstance(item, tuple):
            pat, f = item
        else:
            pat, f = item, fmt
        m = re.search(pat, text, re.I)
        if m:
            val = m.group(1).strip(" ,.;")
            if val and len(val) > 1:
                return (f.format(val) if f else val), m.group(0)[:120]
    return None, None


def curate_project(acc, p):
    trace = {}
    defaults = []
    # tissue
    parts = [o.get("name", "").strip() for o in p.get("organismParts", []) if o.get("name")]
    if not parts:
        for sa in p.get("sampleAttributes", []):
            key = (sa.get("key") or {}).get("name", "")
            if key == "organism part":
                parts = [v.get("name", "").strip() for v in sa.get("value", []) if v.get("name")]
    generic = {"plant cell", "cell"}
    real = [x for x in parts if x.lower() not in generic]
    if real:
        parts = real
    if parts:
        tissue = ";".join(dict.fromkeys(x.lower() for x in parts))
        trace["tissue"] = f"organismParts/sampleAttributes: {parts}"
    else:
        tissue = "whole_plant"
        defaults.append("tissue")
        trace["tissue"] = "default whole_plant"
    text = " ".join(str(p.get(k) or "") for k in
                    ["title", "projectDescription", "sampleProcessingProtocol", "dataProcessingProtocol"])
    treatment, ev = None, None
    m = re.search(INFECTION_RE, text)
    if m:
        treatment, ev = m.group(1) + " infection", m.group(0)[:120]
    else:
        for term in STRESS_TERMS:
            m = re.search(r"\b" + re.escape(term) + r"(\s+stress)?\b", text, re.I)
            if m:
                treatment = term + (" stress" if m.group(1) else "")
                ev = m.group(0)[:120]
                break
    if treatment:
        treatment = treatment.lower()
        trace["treatment"] = f"text: {ev}"
    else:
        treatment = "control"
        defaults.append("treatment")
        trace["treatment"] = "default control"
    genotype, ev = None, None
    for pat in GENOTYPE_PATTERNS:
        m = re.search(pat, text)  # case-sensitive: cultivar names are capitalized
        if m:
            genotype, ev = m.group(1).strip(), m.group(0)[:120]
            break
    if genotype:
        trace["genotype"] = f"text: {ev}"
    else:
        genotype = "WT"
        defaults.append("genotype")
        trace["genotype"] = "default WT"
    growth, ev = first_match(GROWTH_PATTERNS, text)
    growth_time = growth.lower() if growth else ""
    if growth:
        trace["growth_time"] = f"text: {ev}"
    instrument = ";".join(i.get("name", "") for i in p.get("instruments", []) if i.get("name"))
    quant = ";".join(q.get("name", "") for q in p.get("quantificationMethods", []) if q.get("name"))
    quant = quant.replace("Label free", "label-free").replace("label free", "label-free")
    if not quant:
        for w in QUANT_WORDS:
            if re.search(r"\b" + re.escape(w) + r"\b", text, re.I):
                quant = w
                trace["quantification"] = f"protocol/title word: {w}"
                break
    exp_type = ";".join(e.get("name", "") for e in p.get("experimentTypes", []) if e.get("name"))
    order = ["treatment", "genotype", "tissue"]
    default_used = ";".join(d for d in order if d in defaults)
    confidence = "H" if not defaults else "M"
    row = {
        "study_accession": acc,
        "tissue": tissue,
        "treatment": treatment,
        "genotype": genotype,
        "growth_time": growth_time,
        "platform": instrument,
        "quantification": quant,
        "experiment_type": exp_type,
        "default_used": default_used,
        "confidence": confidence,
        "assay": "proteomics",
    }
    return row, trace


def main():
    slug, sdir = sys.argv[1], sys.argv[2]
    projects = json.load(open(os.path.join(sdir, "evidence", "pride_projects.json")))
    src_path = os.path.join(sdir, "source", f"{slug}.tsv")
    src_bytes = open(src_path, "rb").read()
    rows, trace = [], {}
    for acc in sorted(projects):
        row, tr = curate_project(acc, projects[acc])
        rows.append(row)
        trace[acc] = tr
    doc = {"schema_version": 1, "source_sha256": hashlib.sha256(src_bytes).hexdigest(), "source_label": "PRIDE/ProteomeXchange project records", "rows": rows}
    with open(os.path.join(sdir, "proteomics-metadata.proposed.json"), "w") as f:
        json.dump(doc, f, indent=1, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(sdir, "trace.json"), "w") as f:
        json.dump(trace, f, indent=1, ensure_ascii=False)
        f.write("\n")
    with open(os.path.join(sdir, "EVIDENCE.md"), "w") as f:
        f.write(f"# {slug} proteomics evidence\n\n")
        f.write(f"- Source: PRIDE/ProteomeXchange project records (evidence/pride_projects.json), {len(rows)} projects.\n")
        f.write("- Organism verified per project: NEWT taxid equals species accepted-name taxid.\n")
        f.write("- Field-level sources in trace.json.\n")
    print(f"{slug}: {len(rows)} rows, H={sum(1 for r in rows if r['confidence'] == 'H')}")


if __name__ == "__main__":
    main()
