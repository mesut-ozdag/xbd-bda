"""Backward and forward snowballing on the OpenAlex citation graph.

Start set  = unique records whose title/abstract/keywords name xBD or xView2.
Backward   = works referenced by the start set; forward = works citing it.
A candidate moves on if its title or abstract is about building/disaster damage from
overhead imagery, or names xBD/xView2. Rounds repeat with newly found xBD-naming works
until a round adds none (or MAXR is reached)."""
import collections, sys
import pandas as pd
from common import *
MAXR = 3
XBD = re.compile(r"\bxbd\b|\bxview[\s-]?2\b", re.I)
DMG = re.compile(r"damag|destr[ou]|collaps|disaster|post-?(event|earthquake|hurricane)|hazard", re.I)
IMG = re.compile(r"satellite|remote[ -]?sens|remotely|aerial|overhead|earth observation|very[ -]high[ -]resolution|\bvhr\b|\buav|imagery|bi-?temporal|change detection", re.I)
topical = lambda x: bool(XBD.search(x) or (DMG.search(x) and IMG.search(x)))

m = pd.read_csv(INTERIM / "merged.csv", dtype=str).fillna("")
# 1. attach OpenAlex ids/references to records found only in Scopus/WoS/IEEE/ACM
need = m[(m.openalex == "") & (m.doi != "")]
by = {}
ds = [d for d in need.doi if "," not in d and "|" not in d]
for i in range(0, len(ds), 100):
    for w in oa_all("doi:" + "|".join(ds[i:i + 100])):
        r = oa_row(w); by.setdefault(r["doi"], r)
for i, r in need.iterrows():
    if r.doi in by:
        o = by[r.doi]
        for c in ("openalex", "refs", "arxiv", "oa_url"):
            m.at[i, c] = m.at[i, c] or str(o[c])
        m.at[i, "abstract"] = m.at[i, "abstract"] or o["abstract"]
m.to_csv(INTERIM / "merged_oa.csv", index=False)
print("with OpenAlex id", int((m.openalex != "").sum()), "/", len(m))

txt = m.title + " " + m.abstract + " " + m.keywords
start = m[txt.str.contains(XBD) & (m.in_topic == "True")]
print("start set", len(start), "with OpenAlex id", int((start.openalex != "").sum()))
known_oa = {o: r for o, r in zip(m.openalex, m.rid) if o}
known_t = {norm_title(t): r for t, r in zip(m.title, m.rid)}; known_d = {d: r for d, r in zip(m.doi, m.rid) if d}
frontier = {r.openalex: r.refs.split() for r in start.itertuples() if r.openalex}
seen, found, log, edges = set(frontier), {}, [], []
for rnd in range(1, MAXR + 1):
    ids = list(frontier)
    back = collections.Counter(x for refs in frontier.values() for x in refs)
    # forward: citing works of the frontier (the xBD paper itself is added in round 1)
    fids = ids + ([XBD_OPENALEX] if rnd == 1 else [])
    fw = {}
    for i in range(0, len(fids), 50):
        for w in oa_all("cites:" + "|".join(fids[i:i + 50]) + f",publication_year:{YEAR_MIN}-{YEAR_MAX}"):
            fw[w["id"].rsplit("/", 1)[-1]] = oa_row(w)
    bids = [b for b in back if b not in seen and b not in known_oa and b not in found]
    bw = {}
    for i in range(0, len(bids), 100):
        for w in oa_all("openalex:" + "|".join(bids[i:i + 100])):
            r = oa_row(w)
            if r["year"] and int(r["year"]) >= YEAR_MIN: bw[r["openalex"]] = r
    new = {}
    for direction, pool in (("backward", bw), ("forward", fw)):
        n_new = n_top = 0
        for k, r in pool.items():
            if k in known_oa or norm_title(r["title"]) in known_t or (r["doi"] and r["doi"] in known_d) or k in found:
                continue
            n_new += 1
            if not topical(r["title"] + " " + r["abstract"]): continue
            n_top += 1
            if k in new: new[k]["direction"] = "both"; continue
            new[k] = dict(r, direction=direction, round=rnd)
            known_t[norm_title(r["title"])] = k
        log.append(dict(round=rnd, direction=direction, frontier=len(ids), retrieved=len(back) if direction == "backward" else len(fw), resolved=len(pool), new=n_new, new_topical=n_top))
    found.update(new); seen |= set(frontier)
    frontier = {k: r["refs"].split() for k, r in new.items() if XBD.search(r["title"] + " " + r["abstract"])}
    print(log[-2:], "new xBD-naming", len(frontier))
    if not frontier: break
pd.DataFrame(log).to_csv(PROCESSED / "snowball_log.csv", index=False)
pd.DataFrame(found.values()).to_csv(INTERIM / "snowball.csv", index=False)
print("snowball candidates", len(found))
