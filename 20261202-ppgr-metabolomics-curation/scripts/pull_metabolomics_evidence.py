#!/usr/bin/env python3
"""Pull MetaboLights ISA evidence for verified studies of one species."""
import json, os, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from count_metabolomics import enumerate_studies, fetch

def pull_sample_chars(mtbls_id):
    """Download ISA sample table (s_*.txt) and extract distinct characteristic/factor values."""
    import urllib.parse
    try:
        d = json.loads(fetch("https://www.ebi.ac.uk/metabolights/ws/studies/" + mtbls_id + "/files"))
        sample_files = [f["file"] for f in d.get("study", []) if f["file"].startswith("s_")]
        if not sample_files:
            return {}
        text = fetch("https://www.ebi.ac.uk/metabolights/ws/studies/" + mtbls_id +
                     "/download?file=" + urllib.parse.quote(sample_files[0]))
    except Exception as e:
        return {"error": repr(e)[:120]}
    lines = text.splitlines()
    if len(lines) < 2:
        return {}
    header = lines[0].split("\t")
    wanted = {}
    for idx, col in enumerate(header):
        low = col.lower()
        if col.startswith("Characteristics[") or col.startswith("Factor Value["):
            wanted[idx] = col
    values = {}
    for ln in lines[1:]:
        parts = ln.split("\t")
        for idx, col in wanted.items():
            if idx < len(parts) and parts[idx].strip():
                values.setdefault(col, set()).add(parts[idx].strip())
    return {k: sorted(v)[:12] for k, v in values.items()}

def pull_isa(mtbls_id):
    try:
        d = json.loads(fetch("https://www.ebi.ac.uk/metabolights/ws/studies/" + mtbls_id))
    except Exception as e:
        return {"id": mtbls_id, "error": repr(e)[:150]}
    inv = d.get("isaInvestigation", {})
    studies = inv.get("studies", [])
    st = studies[0] if studies else {}
    assays = [{"measurement": a.get("measurementType", {}).get("annotationValue", ""),
               "technology": a.get("technologyType", {}).get("annotationValue", "")}
              for a in st.get("assays", [])]
    factors = [f.get("factorName", "") for f in st.get("factors", [])]
    protocols = [{"name": p.get("name", ""), "type": p.get("protocolType", {}).get("annotationValue", ""),
                  "description": (p.get("description") or "")[:400]}
                 for p in st.get("protocols", [])]
    return {"id": mtbls_id,
            "title": st.get("title", "") or inv.get("title", ""),
            "description": (st.get("description", "") or "")[:1500],
            "factors": factors, "assays": assays, "protocols": protocols,
            "sample_chars": pull_sample_chars(mtbls_id)}

if __name__ == "__main__":
    latin, outdir = sys.argv[1], sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    studies = enumerate_studies(latin)
    verified = [s for s in studies if latin in s["organisms"]]
    from concurrent.futures import ThreadPoolExecutor
    def job(s):
        isa = pull_isa(s["id"])
        isa["ebi"] = s
        return isa
    with ThreadPoolExecutor(max_workers=8) as ex:
        evidence = list(ex.map(job, verified))
    with open(os.path.join(outdir, "evidence.json"), "w") as f:
        json.dump({"latin": latin, "enumerated": len(studies), "verified": len(verified),
                   "studies": evidence}, f, ensure_ascii=False, indent=1)
    print("enumerated:", len(studies), "verified:", len(verified), "evidence pulled:", len(evidence))
