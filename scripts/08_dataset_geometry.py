"""Spatial analysis of xBD from the official geotransform file (xview_geotransforms.json).

The stored pixel size is identical in degrees of longitude and latitude, which cannot hold for
square pixels away from the equator. Taken literally it makes neighbouring tiles overlap north-south
and leaves gaps east-west. The tile ORIGINS, in contrast, form a regular lattice whose spacing is
square on the ground, so the footprint of every tile is recovered here from the lattice spacing.
data/raw/official_split.csv maps each tile to train / test / hold / tier3."""
import json
import numpy as np, pandas as pd
from pathlib import Path
from scipy.spatial import cKDTree
ROOT = Path(__file__).resolve().parents[1]; TAB = ROOT / "outputs" / "tables"
J = json.load(open(ROOT / "data/raw/xview_geotransforms.json"))
SPLIT = pd.read_csv(ROOT / "data/raw/official_split.csv").set_index("tile")["split"]
F, W, L, V, T_, Q = "Fire", "Wind", "Flood", "Volcanic eruption", "Tsunami", "Earthquake"
INFO = {"guatemala-volcano": (V, "Guatemala"), "hurricane-michael": (W, "USA"), "santa-rosa-wildfire": (F, "USA"), "hurricane-florence": (W, "USA"),
 "midwest-flooding": (L, "USA"), "palu-tsunami": (T_, "Indonesia"), "socal-fire": (F, "USA"), "hurricane-harvey": (W, "USA"), "mexico-earthquake": (Q, "Mexico"),
 "hurricane-matthew": (W, "Haiti"), "nepal-flooding": (L, "Nepal, India, Bangladesh"), "moore-tornado": (W, "USA"), "tuscaloosa-tornado": (W, "USA"),
 "sunda-tsunami": (T_, "Indonesia"), "lower-puna-volcano": (V, "USA"), "joplin-tornado": (W, "USA"), "woolsey-fire": (F, "USA"), "pinery-bushfire": (F, "Australia"),
 "portugal-wildfire": (F, "Portugal")}   # Gupta et al. (2019), Table 1
A_, E2 = 6378137.0, 0.00669437999014                                   # WGS84
def metres(lat):                                                       # metres per degree (lon, lat)
    s = np.sin(np.radians(lat)); w = np.sqrt(1 - E2 * s * s)
    return np.pi/180 * A_ * np.cos(np.radians(lat)) / w, np.pi/180 * A_ * (1 - E2) / w**3
rows = [(k.split("_pre")[0], *g) for k, (g, _) in J.items() if "_pre" in k]
u = pd.DataFrame(rows, columns="tile x0 dx rx y0 ry dy".split()); u["event"] = u.tile.str.rsplit("_", n=1).str[0]; u["split"] = u.tile.map(SPLIT)
post = {k.split("_post")[0]: g for k, (g, _) in J.items() if "_post" in k}
print("pairs", len(u), "| pre/post share an origin:", np.mean([np.allclose([r.x0, r.y0], [post[r.tile][0], post[r.tile][3]], atol=1e-9) for r in u.itertuples()]))
print("identical degree pixel size in x and y:", float(np.isclose(u.dx, -u.dy).mean())); print(u.split.value_counts().to_dict())
G, T = {}, []
for ev, g in u.groupby("event"):
    kx, ky = metres(g.y0.mean()); X, Y = g.x0.to_numpy() * kx, g.y0.to_numpy() * ky
    dx, dy = X[:, None] - X, Y[:, None] - Y
    m = (np.abs(dy) < 60) & (dx > 200) & (dx < 700); sx = np.median(dx[m]); m = (np.abs(dx) < 60) & (dy > 200) & (dy < 700); sy = np.median(dy[m])
    ov = np.clip(sx - np.abs(dx), 0, None) * np.clip(sy - np.abs(dy), 0, None) / (sx * sy); np.fill_diagonal(ov, 0)
    gap = np.hypot(np.clip(np.abs(dx) - sx, 0, None), np.clip(np.abs(dy) - sy, 0, None)); np.fill_diagonal(gap, np.inf)   # edge-to-edge distance, m
    s = 10.0; x0, y0 = X.min(), Y.min(); cells = set()
    for a, b in zip(X, Y):
        xs, ys = np.meshgrid(np.arange(round((a-x0)/s), round((a-x0+sx)/s)), np.arange(round((b-y0)/s), round((b-y0+sy)/s))); cells.update((ys.ravel().astype(np.int64) * 10**7 + xs.ravel()).tolist())
    G[ev] = (g.split.to_numpy(), ov, gap)
    T.append(dict(event=ev, hazard=INFO[ev][0], country=INFO[ev][1], tier=3 if (g.split == "tier3").all() else 1, pairs=len(g), share_pct=100*len(g)/len(u), spacing_x_m=sx, spacing_y_m=sy,
        gsd_m=(sx+sy)/2/1024, naive_gsd_x=g.dx.mean()*kx, naive_gsd_y=g.dx.mean()*ky, tile_km2=len(g)*sx*sy/1e6, unique_km2=len(cells)*s*s/1e6, tiles_overlap5_pct=100*(ov.max(1) > .05).mean(), tiles_overlap50_pct=100*(ov.max(1) > .5).mean()))
T = pd.DataFrame(T)
print("lattice spacing ratio x/y: %.4f-%.4f" % ((T.spacing_x_m/T.spacing_y_m).min(), (T.spacing_x_m/T.spacing_y_m).max()), "| GSD median %.3f range %.3f-%.3f" % (np.average(T.gsd_m, weights=T.pairs), T.gsd_m.min(), T.gsd_m.max()))
print("km2: one footprint per pair %.1f, both dates %.1f, unique ground %.1f" % (T.tile_km2.sum(), 2*T.tile_km2.sum(), T.unique_km2.sum()))
allov = np.concatenate([G[e][1].max(1) for e in G]); print("tiles overlapping another tile of the event by >5%%: %.1f%%; >50%%: %.1f%%; >95%%: %.1f%%" % tuple(100*(allov > t).mean() for t in (.05, .5, .95)))

def exposure(test, train, ov, gap):                                    # share of test tiles that touch / overlap / lie near a training tile
    if not test.any() or not train.any(): return np.zeros(4)
    o, d = ov[np.ix_(test, train)].max(1), gap[np.ix_(test, train)].min(1)
    return np.array([(o > .05).sum(), (d <= 25).sum(), (d <= 500).sum(), (d <= 1000).sum()])
OUT = []; LAB = ["overlap >5%", "adjacent (gap <=25 m)", "within 500 m", "within 1 km"]
for name, te, tr in (("Official test vs train", ["test"], ["train"]), ("Official holdout vs train", ["hold"], ["train"])):
    R = {}; 
    for ev, (sp, ov, gap) in G.items():
        t = np.isin(sp, te)
        if t.any(): R[ev] = (t.sum(), exposure(t, np.isin(sp, tr), ov, gap))
    n = sum(v[0] for v in R.values()); c = 100 * sum(v[1] for v in R.values()) / n; OUT.append(dict(protocol=name, test_tiles=n, **dict(zip(LAB, c)))); 
    if te == ["test"]:
        T["test_tiles"] = T.event.map(lambda e: R[e][0] if e in R else 0); T["test_adjacent_pct"] = T.event.map(lambda e: 100*R[e][1][1]/R[e][0] if e in R else np.nan)
def random_split(seed, frac, block=None):
    rng = np.random.default_rng(seed); n = 0; c = np.zeros(4)
    for ev, (sp, ov, gap) in G.items():
        t = rng.random(len(sp)) < frac; n += t.sum(); c += exposure(t, ~t, ov, gap)
    return 100 * c / n
for f in (.1, .2):
    r = np.array([random_split(s, f) for s in range(200)]); OUT.append(dict(protocol=f"Random {round(100-100*f)}/{round(100*f)} tile split, mean of 200 draws", test_tiles=round(f*len(u)), **dict(zip(LAB, r.mean(0))))); print("random", f, "sd", r.std(0).round(2))
# test tiles against train + tier3 (the usual training pool): the only cross-event contact is socal-fire / woolsey-fire
def pooled(which):
    n = 0; c = np.zeros(4); wf = u[u.event == "woolsey-fire"]
    for ev, (sp, ov, gap) in G.items():
        t, tr = sp == which, sp == "train"
        if not t.any(): continue
        o, d = ov[np.ix_(t, tr)].max(1), gap[np.ix_(t, tr)].min(1)
        if ev == "socal-fire":
            a = u[(u.event == ev)].loc[lambda q: q.split == which]; kx, ky = metres(a.y0.mean()); s = 468.8
            ox = np.abs(a.x0.to_numpy()[:, None] - wf.x0.to_numpy()[None]) * kx; oy = np.abs(a.y0.to_numpy()[:, None] - wf.y0.to_numpy()[None]) * ky
            o = np.maximum(o, (np.clip(s-ox, 0, None) * np.clip(s-oy, 0, None) / s**2).max(1)); d = np.minimum(d, np.hypot(np.clip(ox-s, 0, None), np.clip(oy-s, 0, None)).min(1))
        n += t.sum(); c += [(o > .05).sum(), (d <= 25).sum(), (d <= 500).sum(), (d <= 1000).sum()]
    return n, 100 * c / n
for name, w in (("Official test vs train + tier 3", "test"), ("Official holdout vs train + tier 3", "hold")):
    n, c = pooled(w); OUT.append(dict(protocol=name, test_tiles=n, **dict(zip(LAB, c))))
OUT = pd.DataFrame(OUT); OUT.to_csv(TAB / "split_exposure.csv", index=False, float_format="%.4f"); print(OUT.round(1).to_string(index=False))

# ---- overlap between different events (matters for event-held-out tests) ----
C = []; E = sorted(G); gp = {e: g for e, g in u.groupby("event")}; sp = T.set_index("event")
for a in range(len(E)):
    for b in range(a + 1, len(E)):
        A, B = gp[E[a]], gp[E[b]]
        if abs(A.y0.mean() - B.y0.mean()) > 2 or abs(A.x0.mean() - B.x0.mean()) > 4: continue
        kx, ky = metres((A.y0.mean() + B.y0.mean()) / 2); s = (sp.gsd_m[E[a]] + sp.gsd_m[E[b]]) * 512
        ox = np.abs(A.x0.to_numpy()[:, None] - B.x0.to_numpy()[None]) * kx; oy = np.abs(A.y0.to_numpy()[:, None] - B.y0.to_numpy()[None]) * ky
        ov = np.clip(s - ox, 0, None) * np.clip(s - oy, 0, None) / s**2; gap = np.hypot(np.clip(ox - s, 0, None), np.clip(oy - s, 0, None))
        if gap.min() > 5000: continue
        C.append(dict(event_a=E[a], event_b=E[b], tiles_a=len(A), tiles_b=len(B), a_overlapping=int((ov.max(1) > .05).sum()), b_overlapping=int((ov.max(0) > .05).sum()), a_gt50=int((ov.max(1) > .5).sum()), b_gt50=int((ov.max(0) > .5).sum()), max_overlap=round(ov.max(), 3)))
        if E[a] == "socal-fire": print("socal test tiles overlapping a woolsey (tier 3) tile >5%:", int((ov.max(1)[(A.split == "test").to_numpy()] > .05).sum()), "of", int((A.split == "test").sum()))
C = pd.DataFrame(C); C.to_csv(TAB / "dataset_cross_event_overlap.csv", index=False); print(C.to_string(index=False))
T = T.sort_values("pairs", ascending=False); T.to_csv(TAB / "dataset_events.csv", index=False, float_format="%.3f"); print(T.drop(columns=["naive_gsd_x", "naive_gsd_y"]).round(2).to_string(index=False))
h = T.groupby("hazard").agg(pairs=("pairs", "sum"), events=("event", "count"), km2=("unique_km2", "sum")); h["pct"] = 100*h.pairs/len(u); print(h.round(1)); print("USA", round(100*T[T.country == "USA"].pairs.sum()/len(u), 1), int((T.country == "USA").sum()))
