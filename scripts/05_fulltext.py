"""Build the full-text queue and fetch open-access full texts (arXiv first, then other OA PDFs).

Usage: 05_fulltext.py queue | html-old | html-new | arxiv | other
Texts are kept locally only (data/fulltext is git-ignored); no paywall or bot check is bypassed."""
import sys, io, time, html, collections, concurrent.futures as cf
import pandas as pd
from urllib.parse import urlparse
from common import *
FT = ROOT / "data" / "fulltext"; FT.mkdir(exist_ok=True)
XBD = re.compile(r"\bxbd\b|\bxview[\s-]?2\b", re.I)

def queue():
    m = pd.read_csv(INTERIM / "merged_oa.csv", dtype=str).fillna(""); m["route"] = m.in_topic.map({"True": "database", "False": "citation (Scopus)"})
    s = pd.read_csv(INTERIM / "snowball.csv", dtype=str).fillna("")
    s["rid"] = [f"S{i:04d}" for i in range(1, len(s) + 1)]; s["route"] = "snowball " + s.direction; s["sources"] = "snowball"; s["primary_source"] = "snowball"
    a = pd.concat([m, s], ignore_index=True).fillna("")
    a["names_xbd"] = (a.title + " " + a.abstract + " " + a.keywords).str.contains(XBD)
    wos = a.wos_refs.str.contains(r"1911\.09296|8135576|XBD DATASET|gupta r[^;]*2019[^;]*(?:cvprw|C COMPU|P IEEE)", case=False, regex=True)
    a["cites_xbd"] = (a.cites_xbd_scopus == "True") | wos | a.refs.str.contains(XBD_OPENALEX)
    q = a[a.names_xbd | a.cites_xbd].copy()
    loc = {}
    ids = [o for o in q.openalex if o]
    for i in range(0, len(ids), 100):
        j = get("https://api.openalex.org/works", dict(filter="openalex:" + "|".join(ids[i:i+100]), per_page=100, select="id,locations"))
        for w in j["results"]:
            loc[w["id"].rsplit("/", 1)[-1]] = [(l.get("landing_page_url") or "", l.get("pdf_url") or "") for l in w["locations"] if l.get("is_oa")]
    ax, pdf = [], []
    for r in q.itertuples():
        L = loc.get(r.openalex, []); x = r.arxiv
        for u in [u for p in L for u in p]:
            k = re.search(r"arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})|arxiv\.(\d{4}\.\d{4,5})", u)
            if k and not x: x = k.group(1) or k.group(2)
        ax.append(x); pdf.append("|".join(dict.fromkeys(p for _, p in L if p and "arxiv" not in p)))
    q["arxiv"], q["pdf_urls"] = ax, pdf
    a.to_csv(INTERIM / "all_candidates.csv", index=False); q.to_csv(INTERIM / "xbd_linked.csv", index=False)
    print("all", len(a), "xBD-linked", len(q), "| names", int(q.names_xbd.sum()), "| cites only", int((~q.names_xbd).sum()))
    print("arXiv", int((q.arxiv != "").sum()), "other OA pdf", int(((q.arxiv == "") & (q.pdf_urls != "")).sum()))
    print(q.groupby(["route", "names_xbd"]).size())

def save(rid, content):
    import pypdf
    t = "\n".join((p.extract_text() or "") for p in pypdf.PdfReader(io.BytesIO(content)).pages)
    if len(t) > 3000: (FT / f"{rid}.txt").write_text(t, errors="ignore"); return True
    return False
UA = {"User-Agent": "xbd-bda-survey/1.0"}
def arxiv():
    q = pd.read_csv(INTERIM / "xbd_linked.csv", dtype=str).fillna(""); q = q[q.arxiv != ""]
    q = q.sort_values("names_xbd", ascending=False)
    for r in q.itertuples():
        if (FT / f"{r.rid}.txt").exists(): continue
        try:
            x = requests.get(f"https://export.arxiv.org/pdf/{r.arxiv}", headers=UA, timeout=60)
            print(r.rid, r.arxiv, x.status_code, save(r.rid, x.content) if x.ok else "", flush=True)
        except Exception as e: print(r.rid, r.arxiv, type(e).__name__, flush=True)
        time.sleep(3)
def _html_text(h):
    h = re.sub(r"(?s)<(script|style|math)\b.*?</\1>", " ", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h)))
def arxiv_html(lane):
    """Light-weight alternative to PDFs. lane 'old' = ar5iv mirror, 'new' = arxiv.org/html (15 s crawl delay as in robots.txt)."""
    q = pd.read_csv(INTERIM / "xbd_linked.csv", dtype=str).fillna(""); q = q[q.arxiv != ""].sort_values("names_xbd", ascending=False)
    new = q.arxiv.str[:4].astype(int) >= 2402; q = q[new] if lane == "new" else q[~new]
    base, delay = ("https://arxiv.org/html/", 15) if lane == "new" else ("https://ar5iv.labs.arxiv.org/html/", 3)
    for r in q.itertuples():
        f = FT / f"{r.rid}.txt"
        if f.exists(): continue
        try:
            x = requests.get(base + r.arxiv, headers=UA, timeout=60); s = _html_text(x.text) if x.ok else ""
            ok = len(s) > 8000
            if ok: f.write_text(s)
            print(r.rid, r.arxiv, x.status_code, ok, flush=True)
        except Exception as e: print(r.rid, r.arxiv, type(e).__name__, flush=True)
        time.sleep(delay)
def other():
    q = pd.read_csv(INTERIM / "xbd_linked.csv", dtype=str).fillna(""); q = q[(q.arxiv == "") & (q.pdf_urls != "")]
    hosts = collections.defaultdict(list)
    for r in q.itertuples():
        for u in r.pdf_urls.split("|")[:2]: hosts[urlparse(u).netloc].append((r.rid, u))
    def work(h):
        bad = 0
        for rid, u in hosts[h]:
            if bad >= 3: print(h, "refuses, skipped", flush=True); return
            if (FT / f"{rid}.txt").exists(): continue
            try:
                x = requests.get(u, headers=UA, timeout=40); ok = x.ok and x.content[:5].startswith(b"%PDF") and save(rid, x.content)
                bad = 0 if ok else bad + 1; print(rid, h, x.status_code, bool(ok), flush=True)
            except Exception as e: bad += 1; print(rid, h, type(e).__name__, flush=True)
            time.sleep(1.5)
    with cf.ThreadPoolExecutor(6) as ex: list(ex.map(work, hosts))
{"queue": queue, "arxiv": arxiv, "other": other, "html-old": lambda: arxiv_html("old"), "html-new": lambda: arxiv_html("new")}[sys.argv[1]]()
