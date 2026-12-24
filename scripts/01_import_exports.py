"""Read the Scopus CSV and WoS tab-delimited exports in data/raw into one schema."""
import csv, re
import pandas as pd
from common import *

def arx(s):
    m = re.search(r"arxiv\.(\d{4}\.\d{4,5})", str(s).lower()); return m.group(1) if m else ""

s1 = pd.read_csv(RAW / "S1.csv", encoding="utf-8-sig", dtype=str)   # topic query
s2 = pd.read_csv(RAW / "S2.csv", encoding="utf-8-sig", dtype=str)   # REFTITLE query: works citing the xBD paper
s = pd.concat([s1, s2]).drop_duplicates("EID")
S = pd.DataFrame(dict(source="scopus", source_id=s["EID"], doi=s["DOI"].map(norm_doi), title=s["Title"], year=s["Year"],
    doctype=s["Document Type"], venue=s["Source title"], abstract=s["Abstract"], authors=s["Author full names"].str.replace(r" \(\d+\)", "", regex=True),
    keywords=s["Author Keywords"].fillna("") + "; " + s["Index Keywords"].fillna(""), cited_by=s["Cited by"], wos_refs=""))
w = pd.concat([pd.read_csv(f, sep="\t", encoding="utf-8-sig", quoting=csv.QUOTE_NONE, index_col=False, dtype=str) for f in sorted(RAW.glob("WoS*.txt"))])
W = pd.DataFrame(dict(source="wos", source_id=w["UT"], doi=w["DI"].map(norm_doi), title=w["TI"], year=w["PY"].fillna(w["EA"].str[-4:]),
    doctype=w["DT"], venue=w["SO"], abstract=w["AB"], authors=w["AF"], keywords=w["DE"].fillna("") + "; " + w["ID"].fillna(""),
    cited_by=w["TC"], wos_refs=w["CR"]))
d = pd.concat([S, W], ignore_index=True)
d["arxiv"] = d["doi"].map(arx)
d["in_topic"] = (d["source"] == "wos") | d["source_id"].isin(s1["EID"])
d["cites_xbd_scopus"] = d["source_id"].isin(s2["EID"])
print("S1", len(s1), "S2", len(s2), "union", len(s))
d.to_csv(INTERIM / "exports.csv", index=False)
print(d.groupby("source").size().to_dict())
