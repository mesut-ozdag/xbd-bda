"""Run the review query on OpenAlex and arXiv."""
import time, xml.etree.ElementTree as ET
import pandas as pd
from common import *

A = '(xBD OR xView2 OR "xView 2") AND (building OR damage OR disaster OR satellite OR "remote sensing")'
B = ('("building damage" OR "damaged buildings" OR "damaged building" OR "building collapse" OR "collapsed buildings" OR "destroyed buildings" OR "building destruction") '
     'AND (satellite OR "remote sensing" OR "remotely sensed" OR "earth observation" OR "very high resolution" OR aerial) '
     'AND ("deep learning" OR "machine learning" OR "neural network" OR transformer OR siamese OR "semantic segmentation" OR "change detection" OR "foundation model" OR "vision-language" OR mamba)')
rows = [dict(oa_row(w), source="openalex", source_id=w["id"].rsplit("/", 1)[-1])
        for w in oa_all(f"title_and_abstract.search:({A}) OR ({B}),publication_year:{YEAR_MIN}-{YEAR_MAX}")]
print("openalex", len(rows))
ns = {"a": "http://www.w3.org/2005/Atom", "o": "http://a9.com/-/spec/opensearch/1.1/", "x": "http://arxiv.org/schemas/atom"}
Q = ['all:xBD AND (all:building OR all:damage OR all:disaster OR all:satellite)', 'all:xView2',
     '(abs:"building damage" OR abs:"damaged buildings" OR abs:"building destruction") AND (abs:satellite OR abs:"remote sensing" OR abs:aerial)']
seen = {}
for q in Q:
    start = 0
    while True:
        t = get("http://export.arxiv.org/api/query", dict(search_query=q, start=start, max_results=200), as_json=False)
        r = ET.fromstring(t); es = r.findall("a:entry", ns); total = int(r.find("o:totalResults", ns).text)
        for e in es:
            i = re.search(r"abs/([^v]+)", e.find("a:id", ns).text).group(1)
            doi = e.find("x:doi", ns); jr = e.find("x:journal_ref", ns)
            seen[i] = dict(source="arxiv", source_id=i, arxiv=i, doi=norm_doi(doi.text) if doi is not None else f"10.48550/arxiv.{i}",
                title=" ".join(e.find("a:title", ns).text.split()), abstract=" ".join(e.find("a:summary", ns).text.split()),
                year=int(e.find("a:published", ns).text[:4]), doctype="preprint", venue=(jr.text if jr is not None else "arXiv"),
                authors="; ".join(a.find("a:name", ns).text for a in e.findall("a:author", ns)))
        start += 200
        print("arxiv", q[:40], total, len(seen))
        if start >= total or not es: break
        time.sleep(3)
    time.sleep(3)
ax = [v for v in seen.values() if v["year"] >= YEAR_MIN]
pd.DataFrame(rows + ax).to_csv(INTERIM / "open.csv", index=False)
print("arxiv kept", len(ax))
