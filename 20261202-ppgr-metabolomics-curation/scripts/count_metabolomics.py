#!/usr/bin/env python3
"""Enumerate MetaboLights studies for a species via EBI Search; verify organism field."""
import json, sys, time, urllib.parse, urllib.request

def fetch(url, timeout=60):
    for a in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            if a == 2:
                raise
            time.sleep(2 * (a + 1) ** 2)

def enumerate_studies(latin):
    ids = []
    start = 0
    while True:
        q = urllib.parse.urlencode({"query": 'organism:"%s"' % latin, "format": "json",
                                    "size": 100, "start": start,
                                    "fields": "name,description,organism,technology_type"})
        d = json.loads(fetch("https://www.ebi.ac.uk/ebisearch/ws/rest/metabolights?" + q))
        entries = d.get("entries", [])
        if not entries:
            break
        for e in entries:
            f = e.get("fields", {})
            orgs = f.get("organism", [])
            ids.append({"id": e["id"], "name": (f.get("name") or [""])[0],
                        "description": (f.get("description") or [""])[0][:2000],
                        "organisms": orgs, "technology_type": f.get("technology_type", [])})
        start += len(entries)
        if start >= d.get("hitCount", 0):
            break
        time.sleep(0.3)
    return ids

if __name__ == "__main__":
    latin = sys.argv[1]
    studies = enumerate_studies(latin)
    verified = [s for s in studies if latin in s["organisms"]]
    print("enumerated:", len(studies), "organism-verified:", len(verified))
    for s in verified[:5]:
        print(s["id"], s["name"][:80])
