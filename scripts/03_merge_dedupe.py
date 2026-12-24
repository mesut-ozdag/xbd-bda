"""Merge all sources and remove duplicates.

Two records are the same work if they share a DOI, an arXiv id, or a normalised title.
Clusters are formed with union-find; the retained record is the one from the highest-priority
source (Scopus > WoS > IEEE > ACM > OpenAlex > arXiv), and empty fields are filled from the others."""
import pandas as pd
from common import *

d = pd.concat([pd.read_csv(INTERIM / f, dtype=str) for f in ("exports.csv", "ieee_acm.csv", "open.csv")], ignore_index=True).fillna("")
par = list(range(len(d)))
def find(i):
    while par[i] != i:
        par[i] = par[par[i]]; i = par[i]
    return i
keys = {}
for i, r in d.iterrows():
    ks = [("d", r.doi), ("a", r.arxiv), ("t", norm_title(r.title) if len(norm_title(r.title)) > 20 else "")]
    for k in ks:
        if not k[1]: continue
        if k in keys: par[find(i)] = find(keys[k])
        else: keys[k] = i
d["cluster"] = [find(i) for i in range(len(d))]
d["rank"] = d["source"].map(PRIORITY.index)
rows = []
for c, g in d.sort_values("rank").groupby("cluster", sort=False):
    base = g.iloc[0].to_dict()
    for col in ("doi", "abstract", "keywords", "arxiv", "openalex", "refs", "wos_refs", "venue", "authors", "year", "oa_url", "cited_by"):
        base[col] = next((v for v in g[col] if v), "")
    base["sources"] = "|".join(sorted(set(g["source"]), key=PRIORITY.index)); base["primary_source"] = g.iloc[0]["source"]
    base["n_records"] = len(g)
    base["in_topic"] = any(g["in_topic"] == "True") or bool(set(g["source"]) - {"scopus", "wos"})
    base["cites_xbd_scopus"] = any(g["cites_xbd_scopus"] == "True")
    base["retracted"] = any(g["retracted"] == "True") or "Retracted" in " ".join(g["doctype"]) or base["title"].upper().startswith("RETRACTED")
    rows.append(base)
m = pd.DataFrame(rows).drop(columns=["cluster", "rank", "source"])
m.insert(0, "rid", [f"R{i:04d}" for i in range(1, len(m) + 1)])
m.to_csv(INTERIM / "merged.csv", index=False)
print("records", len(d), "-> unique", len(m), "| topic", int(m.in_topic.sum()), "| citation-only (S2)", int((~m.in_topic).sum()))
print(m.primary_source.value_counts().to_dict())
print("retracted", int(m.retracted.sum()), "no abstract", int((m.abstract == "").sum()))
