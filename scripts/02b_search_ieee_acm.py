"""IEEE Xplore: result list transcribed from the web interface (data/raw/ieee_xplore.tsv).
ACM DL: the site refuses automated access, so ACM records are taken from Crossref (DOI prefix 10.1145)."""
import pandas as pd
from common import *
i = pd.read_csv(RAW / "ieee_xplore.tsv", sep="\t", dtype=str)
I = pd.DataFrame(dict(source="ieee", source_id=i["document"], title=i["title"], year=i["year"], doctype=i["type"], doi=""))
rows = {}
for q in ["xBD building damage satellite", "xView2 building damage assessment", "building damage satellite deep learning",
          "disaster damage assessment remote sensing", "damaged building detection aerial imagery"]:
    for off in (0, 200):
        j = get("https://api.crossref.org/prefixes/10.1145/works", {"query.bibliographic": q, "rows": 200, "offset": off,
             "filter": f"from-pub-date:{YEAR_MIN}", "select": "DOI,title,abstract,issued,type,container-title,author"})
        for m in j["message"]["items"]:
            t = (m.get("title") or [""])[0]; a = re.sub(r"<[^>]+>", " ", m.get("abstract", "")); x = (t + " " + a).lower()
            # ACM rarely deposits abstracts with Crossref, so the filter works on the title.
            tl = t.lower()
            if re.search(r"\bxbd\b|xview ?-?2", x) or (re.search(r"damage|destr|collaps|disaster", tl)
                    and re.search(r"building|satellite|aerial|remote sens|imagery|drone|change detection|post-disaster|hurricane|geoai", tl)
                    and not re.search(r"road damage|agricultur|rice|concrete|animal|flood simulation|geologic", tl)):
                rows[m["DOI"].lower()] = dict(source="acm", source_id=m["DOI"].lower(), doi=m["DOI"].lower(), title=t, abstract=a.strip(),
                    year=(m.get("issued", {}).get("date-parts") or [[None]])[0][0], doctype=m.get("type"), venue=(m.get("container-title") or [""])[0],
                    authors="; ".join(f'{x.get("family","")}, {x.get("given","")}' for x in m.get("author", [])))
pd.concat([I, pd.DataFrame(rows.values())]).to_csv(INTERIM / "ieee_acm.csv", index=False)
print("ieee", len(I), "acm", len(rows))
for r in rows.values(): print("  ", r["year"], r["title"][:120])
