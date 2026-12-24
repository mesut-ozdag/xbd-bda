"""Eligibility decisions and title/abstract/keyword-level coding of the included studies."""
import pandas as pd
from common import *
q = pd.read_csv(INTERIM / "xbd_linked.csv", dtype=str).fillna("").set_index("rid")
man = pd.read_csv(ROOT / "config/manual_screening.csv", dtype=str).set_index("rid")
aud = pd.read_csv(ROOT / "config/audit_codes.csv", dtype=str).set_index("rid") if (ROOT / "config/audit_codes.csv").exists() else pd.DataFrame(columns=["uses_xbd"])
NOT_SECONDARY = {"R0604", "R0945"}   # "survey"/"review" in the title is not a literature review
SECONDARY = re.compile(r"\breview\b|\bsurvey\b(?! data)|state[- ]of[- ]the[- ]art and|bibliometric", re.I)
def decide(rid, r):
    if rid in man.index: return "excluded", man.loc[rid, "reason"]
    if r.doctype.lower() in ("review", "dissertation", "dataset", "software", "other", "short survey", "note", "peer-review", "editorial", "book"): return "excluded", "E2/E4/E5 document type: " + r.doctype
    if rid not in NOT_SECONDARY and SECONDARY.search(r.title): return "excluded", "E2 secondary study (review)"
    if r.retracted == "True": return "excluded", "E8 retracted"
    if rid in aud.index:
        return ("included", "full text: xBD used") if aud.loc[rid, "uses_xbd"] == "1" else ("excluded", "E7 full text: xBD cited or named, not used")
    if r.names_xbd == "True": return "included", "title/abstract/keywords: xBD used"
    return "not assessed", "cites xBD; no open full text retrieved"
dec = [decide(i, r) for i, r in q.iterrows()]; q["decision"], q["reason"] = zip(*dec)
F = {
 "Transformer": r"transformer|\bvit\b|swin|segformer|self-attention", "State-space (Mamba)": r"mamba|state[- ]space",
 "Foundation or vision-language model": r"foundation model|segment anything|\bsam\b|\bsam2|\bclip\b|dino|vision[- ]language|\bvlms?\b|large language|\bllms?\b|multimodal large|zero-shot|open-vocabulary|prithvi",
 "Graph network": r"graph (?:neural|convolution|attention|sage)|\bgnn|\bgcn|bldnet", "Generative": r"diffusion|\bgans?\b|generative adversarial|cyclegan|text-to-image|image synthesis|synthetic (?:data|imag)",
 "Siamese / two-stream": r"siamese|two-stream|dual-branch|dual-stream|twin network|bi-?temporal fusion",
 "Object detection": r"\byolo|object detect|instance segmentation|faster r-?cnn|mask r-?cnn"}
T = {
 "Class imbalance": r"imbalanc|focal loss|class[- ]weight|cost-sensitive|minority class|long-tail", "Cross-event or cross-region transfer": r"cross[- ](?:disaster|event|domain|region|geograph|hazard)|unseen|domain (?:shift|adapt|general)|transferab|generali[sz](?:ab|ation (?:ability|capab|across|to))|out-of-(?:domain|distribution)|leave-one",
 "Label efficiency": r"semi-supervis|self-supervis|weakly|few-shot|unsupervis|active learning|label-efficien|limited label|contrastive (?:learning|pre)|pseudo[- ]label|box-supervis", "Lightweight or on-board": r"lightweight|light-weight|on-?board|embedded|edge (?:device|comput|deploy)|knowledge distill|parameter-efficient|real-time|computational (?:cost|complexity|efficien)",
 "Uncertainty or calibration": r"uncertaint|calibrat|conformal|abstain|abstention|bayesian", "Explainability": r"explainab|interpretab|grad-?cam|\bxai\b|saliency", "Multi-sensor": r"\bsar\b|multi-?modal|sentinel-1|sentinel-2|multi-?sensor|optical[-– ]sar|lidar", "Bias, shortcut or label quality": r"\bbias(?:es|ed)?\b|shortcut|label noise|noisy label|data integrity|mislabel|annotation (?:error|quality)"}
x = q.title + " " + q.abstract + " " + q.keywords
for k, p in {**F, **T}.items(): q[k] = x.str.contains(p, case=False, regex=True)
q.to_csv(INTERIM / "coded.csv")
inc = q[q.decision == "included"]
pub = ["title", "authors", "year", "venue", "doctype", "doi", "arxiv", "openalex", "sources", "route", "names_xbd", "decision", "reason"]
q[pub].to_csv(PROCESSED / "screening_decisions.csv"); inc[pub + list(F) + list(T)].to_csv(PROCESSED / "included_studies.csv")
print(q.decision.value_counts().to_dict()); print(q[q.decision == "excluded"].reason.str[:2].value_counts().to_dict())
print("included by route", inc.route.value_counts().to_dict(), "names", inc.names_xbd.value_counts().to_dict())
print("year", inc.year.str[:4].value_counts().sort_index().to_dict())
for k in list(F) + list(T): print(f"{k:42s}{inc[k].sum():4d} {100*inc[k].mean():5.1f}%")
print(inc.venue.value_counts().head(15))
