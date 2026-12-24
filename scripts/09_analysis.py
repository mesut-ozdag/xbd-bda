"""All numbers, tables and figures of the manuscript. Writes outputs/numbers.json, outputs/tables/*.csv, outputs/figures/*."""
import json, sys
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch
from common import *
OUT = ROOT / "outputs"; FIG, TAB = OUT / "figures", OUT / "tables"; N = {}
B, O, A = "#257de0", "#f47230", "#00b894"; INK, SUB, GRID, LIGHT = "#191919", "#666666", "#e4e4e4", "#c9c9c9"
plt.rcParams.update({"font.family": "Arial", "font.size": 8, "axes.edgecolor": LIGHT, "axes.linewidth": .6, "axes.spines.top": False, "axes.spines.right": False, "text.color": INK, "axes.labelcolor": INK,
    "xtick.color": SUB, "ytick.color": INK, "xtick.major.size": 0, "ytick.major.size": 0, "axes.axisbelow": True, "pdf.fonttype": 42, "savefig.facecolor": "white"})
def save(f, name):
    f.savefig(FIG / f"{name}.png", dpi=600, bbox_inches="tight"); f.savefig(FIG / f"{name}.pdf", bbox_inches="tight"); plt.close(f)
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k/n; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))/d; return (100*(c-h), 100*(c+h))
rd = lambda f: pd.read_csv(f, dtype=str).fillna("")
ex, op, ia, mg, sn, q = [rd(INTERIM / f"{f}.csv") for f in ("exports", "open", "ieee_acm", "merged", "snowball", "coded")]
aud = rd(ROOT / "config/audit_codes.csv"); log = pd.read_csv(PROCESSED / "snowball_log.csv"); inc = q[q.decision == "included"].copy(); inc["y"] = inc.year.str[:4].astype(int)
# ---------- counts ----------
s = {**ex.source.value_counts().to_dict(), **op.source.value_counts().to_dict(), **ia.source.value_counts().to_dict()}
N.update(src=s, records=int(sum(s.values())), unique=len(mg), primary=mg.primary_source.value_counts().to_dict(), snow=len(sn), candidates=len(mg)+len(sn), linked=len(q), names=int((q.names_xbd == "True").sum()),
    decision=q.decision.value_counts().to_dict(), excl=q[q.decision == "excluded"].reason.str[:2].value_counts().to_dict(), snowlog=log.to_dict("records"))
N["excl_docs"] = int(q[(q.decision == "excluded") & ~q.reason.str.startswith("E7 full")].shape[0]); N["excl_ft"] = int(q[q.reason.str.startswith("E7 full")].shape[0])
N["ft_total"] = len(aud); N["ft_uses"] = int((aud.uses_xbd == "1").sum())
nn = q[q.names_xbd != "True"].set_index("rid"); a2 = aud[aud.rid.isin(nn.index)]; k, n = int((a2.uses_xbd == "1").sum()), len(a2)
rest = int((nn.decision == "not assessed").sum()); lo, hi = wilson(k, n)
N["hidden"] = dict(assessed=n, use=k, pct=100*k/n, ci=[lo, hi], not_assessed=rest, extrapolated=rest*k/n, ext_ci=[rest*lo/100, rest*hi/100], share_missed_now=100*k/len(inc))
N["route"] = inc.route.value_counts().to_dict(); N["inc"] = len(inc); N["inc_named"] = int((inc.names_xbd == "True").sum()); N["year"] = {int(a): int(b) for a, b in inc.y.value_counts().sort_index().items()}
N["venues"] = inc.venue.value_counts().head(12).to_dict(); N["n_venues"] = int(inc.venue.replace("", np.nan).nunique())
N["preprint"] = int(inc.venue.str.contains("arxiv|research square|preprint|ssrn|techrxiv", case=False).sum())
# ---------- themes ----------
M = ["Transformer", "Siamese / two-stream", "Foundation or vision-language model", "Object detection", "Generative", "State-space (Mamba)", "Graph network"]
T = ["Cross-event or cross-region transfer", "Lightweight or on-board", "Label efficiency", "Class imbalance", "Multi-sensor", "Uncertainty or calibration", "Explainability", "Bias, shortcut or label quality"]
e, r = inc[inc.y <= 2023], inc[inc.y >= 2024]; N["early_n"], N["late_n"] = len(e), len(r); R = []
for g, L in (("Method", M), ("Theme", T)):
    for c in L:
        f = lambda d: int((d[c] == "True").sum()); a, b = f(e), f(r)
        R.append(dict(group=g, item=c, n=f(inc), pct=100*f(inc)/len(inc), early_n=a, early_pct=100*a/len(e), late_n=b, late_pct=100*b/len(r), late_lo=wilson(b, len(r))[0], late_hi=wilson(b, len(r))[1]))
R = pd.DataFrame(R); R.to_csv(TAB / "themes.csv", index=False, float_format="%.1f"); N["themes"] = R.round(1).to_dict("records")
# ---------- protocol audit ----------
u = aud[aud.uses_xbd == "1"].merge(q[["rid", "year", "names_xbd"]], on="rid"); u["y"] = u.year.str[:4].astype(int); F = {"code": "Links to own code or data", "external_test": "Tests on damage imagery outside xBD", "repeats": "Repeated runs, cross-validation or intervals",
    "leakage_ack": "Guards against or discusses train–test dependence", "event_holdout": "Holds out whole disaster events", "uncertainty": "Quantifies predictive uncertainty", "calibration": "Measures calibration"}
P = [dict(item=l, key=c, k=int((u[c] == "1").sum()), n=len(u), pct=100*(u[c] == "1").mean(), lo=wilson((u[c] == "1").sum(), len(u))[0], hi=wilson((u[c] == "1").sum(), len(u))[1],
          early=100*(u[u.y <= 2023][c] == "1").mean(), late=100*(u[u.y >= 2024][c] == "1").mean()) for c, l in F.items()]
P = pd.DataFrame(P).sort_values("k", ascending=False).reset_index(drop=True); P.to_csv(TAB / "protocol_audit.csv", index=False, float_format="%.1f"); N["audit"] = P.round(1).to_dict("records"); N["split"] = u["split"].value_counts().to_dict(); N["audit_named"] = int((u.names_xbd == "True").sum())
bench = u[u["split"].isin(["official", "random", "event"])]; N["bench_n"] = len(bench); N["both_ev_rep"] = int(((u.event_holdout == "1") & (u.repeats == "1")).sum()); N["all3"] = int(((u.event_holdout == "1") & (u.repeats == "1") & ((u.uncertainty == "1") | (u.calibration == "1"))).sum())
D = pd.read_csv(TAB / "dataset_events.csv"); X = pd.read_csv(TAB / "split_exposure.csv"); C = pd.read_csv(TAB / "dataset_cross_event_overlap.csv"); N["exposure"] = X.round(1).to_dict("records"); N["cross"] = C.to_dict("records")
N["geo"] = dict(pairs=int(D.pairs.sum()), one_km2=D.tile_km2.sum(), both_km2=2*D.tile_km2.sum(), unique_km2=D.unique_km2.sum(), gsd_min=D.gsd_m.min(), gsd_max=D.gsd_m.max(), usa=100*D[D.country == "USA"].pairs.sum()/D.pairs.sum(), haz={k: [int(v.pairs.sum()), int(len(v))] for k, v in D.groupby("hazard")})
vn = inc.venue.str.strip(); N["venues_exact"] = {"Remote Sensing": int((vn == "Remote Sensing").sum()), "arXiv": int((vn == "arXiv").sum()), "IGARSS": int(vn.str.contains("IGARSS|International Geoscience and Remote Sensing Symposium").sum()),
    "JSTARS": int(vn.str.contains("Selected Topics in Applied Earth").sum()), "TGRS": int(vn.str.contains("Transactions on Geoscience and Remote").sum()), "IJRS": int((vn == "International Journal of Remote Sensing").sum())}
N["hidden_route"] = inc[inc.names_xbd != "True"].route.value_counts().to_dict(); N["gsd_med"] = float(np.median(np.repeat(D.gsd_m, D.pairs)))
json.dump(N, open(OUT / "numbers.json", "w"), indent=1, default=float)
# ================= figures =================
f, ax = plt.subplots(figsize=(7.1, 5.6)); ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
def box(x, y, w, h, t, fc="white", bold=False): ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=.8", fc=fc, ec="#8a8a8a", lw=.7)); ax.text(x+w/2, y+h/2, t, ha="center", va="center", fontsize=7.2, linespacing=1.35, weight="bold" if bold else "normal")
def arr(a, b): ax.annotate("", b, a, arrowprops=dict(arrowstyle="-|>", lw=.7, color=SUB, shrinkA=0, shrinkB=0, mutation_scale=7))
g = {(d["round"], d["direction"]): d for d in N["snowlog"]}; b1, f1 = g[(1, "backward")], g[(1, "forward")]
box(2, 94, 46, 5, "Database and cited-reference searches", "#eaf2fc", True); box(52, 94, 46, 5, "Bidirectional snowballing (OpenAlex graph)", "#eaf2fc", True)
box(2, 74, 46, 17, f"Records identified: {N['records']:,}\nScopus {s['scopus']:,}   Web of Science {s['wos']}   OpenAlex {s['openalex']}\narXiv {s['arxiv']}   IEEE Xplore {s['ieee']}   ACM (Crossref) {s['acm']}")
box(52, 74, 46, 17, f"Start set: {b1['frontier']} records naming xBD\nBackward: {b1['resolved']:,} references resolved, {b1['new_topical']} new on topic\nForward: {f1['resolved']:,} citing works, {f1['new_topical']} new on topic\nRound 2: no new records")
box(2, 61, 46, 8, f"Unique after merging: {N['unique']:,}"); box(52, 61, 46, 8, f"New candidate records: {N['snow']}")
box(22, 47, 56, 8, f"Candidates: {N['candidates']:,}"); box(22, 33, 56, 8, f"Name xBD in title, abstract or keywords, or cite it: {N['linked']}")
box(80, 45, 20, 12, f"No link to xBD\n{N['candidates']-N['linked']:,}", "#f5f5f5"); box(80, 27.5, 20, 15, f"Excluded: {N['excl_docs']+N['excl_ft']}\nxBD not used: {N['excl_ft']}\nother document\ntypes, duplicates: {N['excl_docs']}", "#f5f5f5"); box(1, 30, 17, 14, f"Only cite xBD, no\nopen full text:\nnot assessed\n{N['decision'].get('not assessed', 0)}", "#f5f5f5")
box(22, 17, 56, 9, f"Studies included: {N['inc']}\n{N['inc_named']} name xBD in the abstract record, {N['inc']-N['inc_named']} found only in full text", "#eaf2fc"); box(22, 3, 56, 8, f"Protocol audited in full text: {N['ft_uses']}", "#eaf2fc")
for a, b in (((25, 94), (25, 91)), ((75, 94), (75, 91)), ((25, 74), (25, 69)), ((75, 74), (75, 69)), ((35, 61), (42, 55)), ((65, 61), (58, 55)), ((50, 47), (50, 41)), ((50, 33), (50, 26)), ((50, 17), (50, 11)), ((78, 51), (80, 51)), ((78, 36), (80, 36)), ((22, 37), (18, 37))): arr(a, b)
save(f, "Figure_1")
# Fig 2: events
d = D.sort_values("pairs"); f, ax = plt.subplots(figsize=(6.2, 4.3)); lab = d.event.str.replace("-", " ").str.capitalize().str.replace(r"(Hurricane|Lower|Santa) (\w)", lambda m: m[1] + " " + m[2].upper(), regex=True).replace({"Socal fire": "SoCal fire"})
ax.barh(lab, d.pairs, color=np.where(d.tier == 1, B, O), height=.68); ax.set_xlabel("Image pairs"); ax.xaxis.grid(True, color=GRID, lw=.6); ax.spines["left"].set_visible(False)
for y, (p, h) in enumerate(zip(d.pairs, d.hazard)): ax.text(p+18, y, f"{p:,}  {h}", va="center", fontsize=7, color=SUB)
ax.set_xlim(0, 2350); ax.legend([Rectangle((0, 0), 1, 1, color=B), Rectangle((0, 0), 1, 1, color=O)], ["Tier 1 (train, test, holdout)", "Tier 3 (additional training data)"], frameon=False, loc="lower right"); save(f, "Figure_2")
# Fig 3: lattice and split
J = json.load(open(ROOT / "data/raw/xview_geotransforms.json")); sp = pd.read_csv(ROOT / "data/raw/official_split.csv").set_index("tile")["split"]
def tiles(ev): return pd.DataFrame([(k.split("_pre")[0], g[0], g[3], g[1]) for k, (g, _) in J.items() if k.startswith(ev) and "_pre" in k], columns="t x y d".split()).assign(s=lambda z: z.t.map(sp))
f, axs = plt.subplots(1, 3, figsize=(7.1, 3.0), gridspec_kw=dict(width_ratios=[1, 1, 1.25], wspace=.12))
t = tiles("portugal-wildfire"); lat = t.y.mean(); kx, ky = 111320*np.cos(np.radians(lat))/1000, 110.9 + .1; S = float(D[D.event == "portugal-wildfire"].spacing_x_m.iloc[0])/1000
cx = t.x.median(); cy = t.y.median(); t = t.assign(X=(t.x-cx)*kx, Y=(t.y-cy)*ky); w = t[(t.X.abs() < 1.05) & (t.Y.abs() < 1.05)]
for ax, (ww, hh), ti in ((axs[0], (w.d.iloc[0]*1024*kx, w.d.iloc[0]*1024*ky), "(a) Footprints as stored"), (axs[1], (S, S), "(b) Footprints from tile origins")):
    for z in w.itertuples(): ax.add_patch(Rectangle((z.X, z.Y-hh), ww, hh, fc=B, alpha=.28, ec=B, lw=.7))
    ax.set_xlim(-1.1, 1.6); ax.set_ylim(-1.75, 1.1); ax.set_title(ti, fontsize=8, loc="left"); ax.set_aspect("equal"); ax.axis("off")
axs[0].plot([-1, -.5], [-1.72]*2, color=INK, lw=1.5); axs[0].text(-.75, -1.69, "500 m", ha="center", va="bottom", fontsize=7)
ax = axs[2]; t = tiles("santa-rosa-wildfire"); lat = t.y.mean(); kx = 111320*np.cos(np.radians(lat))/1000; S = float(D[D.event == "santa-rosa-wildfire"].spacing_x_m.iloc[0])/1000; t["X"], t["Y"] = (t.x-t.x.min())*kx, (t.y-t.y.min())*111.0
for sset, col in (("train", "#d5d5d5"), ("hold", A), ("test", O)):
    for z in t[t.s == sset].itertuples(): ax.add_patch(Rectangle((z.X, z.Y-S), S, S, fc=col, ec="white", lw=.4))
ax.set_xlim(-.2, t.X.max()+S+.2); ax.set_ylim(-S-.2, t.Y.max()+.2); ax.set_aspect("equal"); ax.axis("off"); ax.set_title("(c) Official split, Santa Rosa wildfire", fontsize=8, loc="left")
ax.legend([Rectangle((0, 0), 1, 1, color=c) for c in ("#d5d5d5", O, A)], ["Train", "Test", "Holdout"], frameon=False, loc="upper center", fontsize=7, bbox_to_anchor=(.5, .02), ncol=3, handlelength=1, columnspacing=1); ax.plot([t.X.max()-1.6, t.X.max()+.4], [-S-.1]*2, color=INK, lw=1.5); ax.text(t.X.max()-.6, -S, "2 km", ha="center", va="bottom", fontsize=7); save(f, "Figure_3")
# Fig 4: years
f, ax = plt.subplots(figsize=(6.4, 3.0)); ys = sorted(N["year"]); a = [int(((inc.y == y) & (inc.names_xbd == "True")).sum()) for y in ys]; b = [int(((inc.y == y) & (inc.names_xbd != "True")).sum()) for y in ys]
ax.bar(ys, a, color=B, width=.62, ec="white", lw=1); ax.bar(ys, b, bottom=a, color=O, width=.62, ec="white", lw=1); ax.yaxis.grid(True, color=GRID, lw=.6); ax.set_ylabel("Included studies"); ax.spines["left"].set_visible(False)
for y, i, j in zip(ys, a, b): ax.text(y, i+j+1.5, str(i+j), ha="center", fontsize=8)
ax.tick_params(axis="x", colors=INK); ax.legend(["Names xBD in title, abstract or keywords", "Use of xBD visible only in full text"], frameon=False, loc="upper left"); save(f, "Figure_4")
# Fig 5: dumbbell
f, axs = plt.subplots(1, 2, figsize=(7.1, 2.9), gridspec_kw=dict(wspace=.95))
for ax, g, ti in zip(axs, ("Method", "Theme"), ("(a) Methods", "(b) Themes")):
    d = R[R.group == g].sort_values("late_pct").reset_index(drop=True); ax.hlines(d.index, d.early_pct, d.late_pct, color=LIGHT, lw=2); ax.scatter(d.early_pct, d.index, s=34, color="white", ec=O, lw=1.6, zorder=3); ax.scatter(d.late_pct, d.index, s=38, color=B, ec="white", lw=1, zorder=4)
    ax.set_yticks(d.index, d["item"]); ax.set_xlim(-1.5, 42); ax.set_xlabel("Share of studies (%)"); ax.xaxis.grid(True, color=GRID, lw=.6); ax.spines["left"].set_visible(False); ax.set_title(ti, fontsize=8, loc="left")
f.legend([plt.Line2D([], [], marker="o", ls="", mfc="white", mec=O, mew=1.6), plt.Line2D([], [], marker="o", ls="", mfc=B, mec="white")], [f"2020–2023 (n = {len(e)})", f"2024–2026 (n = {len(r)})"], frameon=False, loc="upper center", ncol=2, bbox_to_anchor=(.5, 1.06)); save(f, "Figure_5")
# Fig 6: audit
f, axs = plt.subplots(2, 1, figsize=(6.4, 3.9), gridspec_kw=dict(height_ratios=[1, 5.2], hspace=.75)); ax = axs[0]; x = 0
SL = [("official", "Official test\nor holdout", B), ("random", "Random\ntile split", O), ("event", "Event\nheld out", A), ("other", "xBD in\nother role", "#8f8f8f"), ("nr", "Split not\nreported", "#cfcfcf")]
for k, l, c in SL:
    v = N["split"].get(k, 0); ax.barh(0, v, left=x, color=c, ec="white", lw=1.5, height=.6); ax.text(x+v/2, 0, str(v), ha="center", va="center", fontsize=8, color="white" if k in ("official", "other") else INK); ax.text(x+v/2, -.42, l, ha="center", va="top", fontsize=7); x += v
ax.set_xlim(0, x); ax.set_ylim(-.35, .4); ax.axis("off"); ax.set_title(f"(a) Data split behind the xBD experiment ({x} studies)", fontsize=8, loc="left")
ax = axs[1]; d = P.iloc[::-1].reset_index(drop=True); ax.barh(d["item"], d.pct, color=B, height=.58); ax.errorbar(d.pct, d.index, xerr=[(d.pct-d.lo).clip(lower=0), (d.hi-d.pct).clip(lower=0)], fmt="none", ecolor=INK, lw=.8, capsize=2)
for i, z in d.iterrows(): ax.text(z.hi+.8, i, f"{z.k} ({z.pct:.0f}%)", va="center", fontsize=7.5, color=SUB)
ax.set_xlim(0, 45); ax.set_xlabel("Share of audited studies (%), with 95% Wilson interval"); ax.xaxis.grid(True, color=GRID, lw=.6); ax.spines["left"].set_visible(False); ax.set_title("(b) Protocol elements reported", fontsize=8, loc="left"); save(f, "Figure_6")
# Fig 7: published within-event vs held-out-event pairs
G = pd.read_csv(ROOT / "config/generalisation_pairs.csv"); G["study"] = G.study.str.replace("|", "\n"); f, ax = plt.subplots(figsize=(6.2, 4.4)); G = G.iloc[::-1].reset_index(drop=True); ax.hlines(G.index, G.heldout, G.within, color=LIGHT, lw=2); ax.scatter(G.within, G.index, s=40, color=B, ec="white", zorder=3); ax.scatter(G.heldout, G.index, s=40, color=O, ec="white", zorder=3)
for i, z in G.iterrows(): ax.text(z.within+.012, i, f"{z.within:.2f}", va="center", fontsize=7.5, color=SUB); ax.text(z.heldout-.012, i, f"{z.heldout:.2f}", va="center", ha="right", fontsize=7.5, color=SUB)
ax.set_yticks(G.index, G.study); ax.set_xlim(.38, .88); ax.set_xlabel("Reported score (metric differs between rows, see Table 6)"); ax.xaxis.grid(True, color=GRID, lw=.6); ax.spines["left"].set_visible(False)
ax.legend([plt.Line2D([], [], marker="o", ls="", color=B), plt.Line2D([], [], marker="o", ls="", color=O)], ["Same events in training and test", "Held-out events"], frameon=False, loc="lower center", bbox_to_anchor=(.45, 1.0), ncol=2); save(f, "Figure_7")
print(json.dumps({k: v for k, v in N.items() if k not in ("themes",)}, indent=0, default=float)[:5200]); print(R.round(1).to_string())
