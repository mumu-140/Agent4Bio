#!/usr/bin/env python3
"""Count epigenome experiments per species via NCBI SRA esearch (by library_strategy)."""
import json, sys, time, urllib.parse, urllib.request

STRATEGIES = ["ChIP-Seq", "ATAC-seq", "Bisulfite-Seq", "DNase-Hypersensitivity", "MNase-Seq"]

def esearch(term, retmax=0):
    q = urllib.parse.urlencode({"db": "sra", "term": term, "retmode": "json", "retmax": retmax})
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + q
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)["esearchresult"]
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1) ** 2)

def count_species(taxid):
    out = {}
    for strat in STRATEGIES:
        term = f'txid{taxid}[Organism] AND "{strat}"[Library Strategy]'
        out[strat] = int(esearch(term)["count"])
        time.sleep(0.4)
    return out

if __name__ == "__main__":
    tsv = sys.argv[1]
    rows = [ln.split("\t") for ln in open(tsv).read().splitlines()[1:] if ln.strip()]
    print("slug\t" + "\t".join(STRATEGIES) + "\ttotal")
    for slug, taxid, _latin in rows:
        c = count_species(int(taxid))
        print(slug + "\t" + "\t".join(str(c[s]) for s in STRATEGIES) + "\t" + str(sum(c.values())), flush=True)
