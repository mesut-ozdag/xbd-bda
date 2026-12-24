"""Full-text audit: does a study use xBD, and what does it report about its evaluation protocol?

Pattern matching only locates candidate passages and stores them in data/interim/audit_raw.csv.
The final codes, assigned after reading the passages, are in config/audit_codes.csv."""
import sys
import pandas as pd
from common import *
FT = ROOT / "data" / "fulltext"
XBD = re.compile(r"\bx[\s-]?BD\b|\bxview[\s-]?2\b", re.I)
P = {
 "official_split": r"tier[\s-]?[13]\b|hold[\s-]?out|official (?:data ?set )?(?:split|test|train|partition)|(?:train|training)[^.]{0,60}\b(?:9,?168|2,?799|18,?336|8,?399|8,?368)|\b933\b|original (?:split|partition)|1,?866",
 "random_split": r"random(?:ly)?[^.]{0,60}(?:split|divid|partition|select|sampl|shuffl)|(?:split|divid|partition)[^.]{0,60}random|(?:\b\d0\s?%?\s?[:/,]\s?){1,2}\d0\s?%?[^.]{0,40}(?:split|train|ratio)|(?:ratio|split)[^.]{0,30}\b\d(?:\.\d)?\s?:\s?\d(?:\.\d)?(?:\s?:\s?\d)?\b",
 "event_disjoint": r"leave[\s-]one[\s-](?:disaster|event|out)|event[\s-](?:disjoint|based|level|wise|held)[^.]{0,30}(?:split|test|eval|hold|out)|(?:unseen|held[\s-]?out|out[\s-]of[\s-](?:domain|distribution)|new|novel)\s+(?:disaster|event|region|domain)s?|cross[\s-](?:disaster|event|domain|region)",
 "leakage_ack": r"(?:data|spatial|information|geographic|train[\s-]?test)\s+leak|leak(?:age|ing)\b|spatial(?:ly)? auto-?correlat|overlapping (?:tiles|images|areas)|spatial(?:ly)? (?:overlap|disjoint)",
 "repeats": r"random seeds?|(?:three|five|ten|3|5|10|multiple) (?:random |independent |different )?(?:runs|seeds|trials|repetitions)|standard deviation|cross[\s-]validation|k[\s-]?fold|confidence interval|bootstrap|wilcoxon|mcnemar|t-test",
 "calibration": r"\bcalibrat(?:ion|ed)\b[^.]{0,80}(?:error|confiden|probab|temperature|reliab|model)|expected calibration|\bECE\b|brier|temperature scaling|reliability diagram",
 "uncertainty": r"(?:predictive|model|epistemic|aleatoric|prediction|pixel|bayesian)[\s-]*(?:wise)?\s*uncertaint|uncertainty (?:quantif|estimat|map|aware|score|based)|monte[\s-]carlo dropout|mc[\s-]dropout|deep ensemble|conformal|abstain|abstention|selective prediction",
 "code": r"github\.com/[\w.\-]+/[\w.\-]+|code (?:is|are|will be)(?: made)?(?: publicly)? available|zenodo\.org|huggingface\.co",
 "label_noise": r"(?:label(?:l?ing)?|annotation)\s*(?:noise|error|inconsisten|ambigu|quality)|noisy (?:label|annotation)|mislabel",
}
P = {k: re.compile(v, re.I) for k, v in P.items()}
def body(t):
    t = re.sub(r"-\n(?=[a-z])", "", t); t = re.sub(r"\s+", " ", t)
    k = [m.start() for m in re.finditer(r"\b(?:References|REFERENCES|Bibliography|R EFERENCES)\b", t)]
    k = [x for x in k if x > 0.45 * len(t)]
    return t[:k[0]] if k else t
def ev(p, t, n=3, w=130):
    out = []; last = -999
    for m in p.finditer(t):
        if m.start() - last < 2 * w: continue
        last = m.start(); out.append(t[max(0, m.start() - w):m.end() + w].strip())
        if len(out) == n: break
    return " || ".join(out)
def main():
    q = pd.read_csv(INTERIM / "xbd_linked.csv", dtype=str).fillna("").set_index("rid"); rows = []
    for f in sorted(FT.glob("*.txt")):
        if f.stem not in q.index: continue
        r = q.loc[f.stem]; t = body(f.read_text(errors="ignore")); n = len(XBD.findall(t))
        use = re.compile(r"(?:train|evaluat|experiment|test|fine-?tun|pre-?train|validat|perform|conduct|result|us(?:e|ed|ing)|benchmark|sample|select|adopt|employ|subset|derived)[^.]{0,120}(?:\bx[\s-]?BD\b|xview[\s-]?2)|(?:\bx[\s-]?BD\b|xview[\s-]?2)[^.]{0,80}(?:dataset (?:is|was|are|were)|(?:is|was|were) (?:used|split|divided|employed|adopted)|test set|train|test|results?)", re.I)
        d = dict(rid=f.stem, title=r.title, year=r.year, names_xbd=r.names_xbd, route=r.route, chars=len(t), n_xbd=n, use_hits=len(use.findall(t)), use_ev=ev(use, t, 3))
        for k, p in P.items(): d[k] = len(p.findall(t)); d[k + "_ev"] = ev(p, t, 3 if "split" in k or k == "event_disjoint" else 2)
        rows.append(d)
    a = pd.DataFrame(rows); a.to_csv(INTERIM / "audit_raw.csv", index=False)
    print(len(a), "texts | named", (a.names_xbd == "True").sum(), "| unnamed with >=5 xBD mentions", ((a.names_xbd != "True") & (a.n_xbd >= 5)).sum(), "| unnamed 0-4", ((a.names_xbd != "True") & (a.n_xbd < 5)).sum())
if __name__ == "__main__": main()
