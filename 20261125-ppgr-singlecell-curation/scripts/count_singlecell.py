#!/usr/bin/env python3
"""Pilot count of single-cell experiments per species via NCBI SRA esearch.

Usage: count_singlecell.py <species.tsv> [out.tsv]
Input TSV columns: slug <tab> taxid (taxids are local inputs, not hardcoded).
Two counts per species (esearch db=sra, Count = experiments, not runs):
  A: txid[Organism] AND single cell[All Fields]
  B: txid[Organism] AND RNA-Seq[Strategy] AND (10x OR Chromium OR Smart-seq
     OR Drop-seq OR Stereo-seq OR Visium)[All Fields]  (platform-terms,
     measures the gap; the RNA-Seq filter is required -- without it the
     platform terms also match WGS linked-read data)
Rate-limited to ~2 requests/second (NCBI asks <=3/s without an API key).
"""
import json
import sys
import time
import urllib.parse
import urllib.request

ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
UA = {"User-Agent": "ppgr-singlecell-count/1.0"}


def esearch_count(term):
    url = ESEARCH + "?" + urllib.parse.urlencode(
        {"db": "sra", "term": term, "retmode": "json", "retmax": 0})
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    return int(data["esearchresult"]["count"])


def main():
    inp, outp = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
    rows = []
    with open(inp, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            slug, taxid = line.split("\t")[:2]
            term_a = "txid%s[Organism] AND single cell[All Fields]" % taxid
            term_b = ("txid%s[Organism] AND RNA-Seq[Strategy] AND (10x[All Fields] "
                      "OR Chromium[All Fields] OR Smart-seq[All Fields] "
                      "OR Drop-seq[All Fields] OR Stereo-seq[All Fields] "
                      "OR Visium[All Fields])" % taxid)
            a = esearch_count(term_a)
            time.sleep(0.5)
            b = esearch_count(term_b)
            time.sleep(0.5)
            rows.append((slug, taxid, a, b))
            print("%s\ttaxid=%s\tsingle-cell-text=%d\tplatform-terms=%d" % (
                slug, taxid, a, b), flush=True)
    if outp:
        with open(outp, "w", encoding="utf-8") as fh:
            fh.write("slug\ttaxid\tcount_single_cell_text\tcount_platform_terms\n")
            for slug, taxid, a, b in rows:
                fh.write("%s\t%s\t%d\t%d\n" % (slug, taxid, a, b))
        print("wrote %s" % outp)


if __name__ == "__main__":
    main()
