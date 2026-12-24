"""Shared helpers: paths, normalisation, cached HTTP."""
import hashlib, html, json, re, time, unicodedata
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW, INTERIM, PROCESSED = (ROOT / "data" / d for d in ("raw", "interim", "processed"))
CACHE = ROOT / "data" / "cache"
FIG, TAB = ROOT / "outputs" / "figures", ROOT / "outputs" / "tables"
for p in (RAW, INTERIM, PROCESSED, CACHE, FIG, TAB):
    p.mkdir(parents=True, exist_ok=True)

# Priority used when the same work is found in several sources.
PRIORITY = ["scopus", "wos", "ieee", "acm", "openalex", "arxiv", "snowball"]
XBD_OPENALEX = "W2991131216"          # xBD full-release paper (arXiv:1911.09296)
YEAR_MIN, YEAR_MAX = 2019, 2027

def norm_doi(d):
    if not isinstance(d, str):
        return ""
    d = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", d.strip().lower())
    return d if d.startswith("10.") else ""

def norm_title(t):
    if not isinstance(t, str):
        return ""
    t = re.sub(r"<[^>]+>", "", html.unescape(t))
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", t)

def get(url, params=None, tries=6, pause=2.0, as_json=True):
    """GET with an on-disk cache so that re-runs are free and repeatable."""
    key = hashlib.sha1((url + json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()
    f = CACHE / (key + (".json" if as_json else ".txt"))
    if f.exists():
        return json.loads(f.read_text()) if as_json else f.read_text()
    for i in range(tries):
        r = requests.get(url, params=params, timeout=45, headers={"User-Agent": "xbd-bda-survey/1.0"})
        if r.status_code in (429, 500, 502, 503):
            time.sleep(pause * (i + 1)); continue
        r.raise_for_status()
        f.write_text(r.text)
        return r.json() if as_json else r.text
    raise RuntimeError(f"gave up: {r.status_code} {r.url[:200]}")

def abstract(inv):
    return " ".join(w for _, w in sorted((p, w) for w, ps in (inv or {}).items() for p in ps))

SELECT = ("id,doi,title,publication_year,type,language,abstract_inverted_index,referenced_works,"
          "cited_by_count,primary_location,open_access,ids,authorships,is_retracted")

def oa_row(w):
    src = ((w.get("primary_location") or {}).get("source") or {})
    ax = (w.get("ids") or {}).get("arxiv") or ""
    doi = norm_doi(w.get("doi") or "")
    m = re.search(r"arxiv\.(\d{4}\.\d{4,5})", doi) or re.search(r"(\d{4}\.\d{4,5})", ax)
    return dict(openalex=w["id"].rsplit("/", 1)[-1], doi=doi, title=w.get("title") or "",
                year=w.get("publication_year"), doctype=w.get("type") or "", language=w.get("language") or "",
                venue=src.get("display_name") or "", abstract=abstract(w.get("abstract_inverted_index")),
                authors="; ".join(a["author"]["display_name"] or "" for a in w.get("authorships", [])),
                keywords="", cited_by=w.get("cited_by_count"), arxiv=m.group(1) if m else "",
                refs=" ".join(r.rsplit("/", 1)[-1] for r in w.get("referenced_works", [])),
                retracted=bool(w.get("is_retracted")), oa_url=(w.get("open_access") or {}).get("oa_url") or "")

def oa_all(filt, per_page=100, maxpages=60):
    """Page-number paging: works without an API key up to 10,000 results."""
    out = []
    for page in range(1, maxpages + 1):
        j = get("https://api.openalex.org/works", dict(filter=filt, per_page=per_page, page=page, select=SELECT))
        out += j["results"]
        if len(out) >= j["meta"]["count"] or not j["results"]:
            break
    return out
