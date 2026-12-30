"""The registered statistics: exactness, resolvability, structural zeros, resolution floor."""
import itertools, json, os
import numpy as np, pandas as pd
import score_grid as G

HERE = os.path.dirname(os.path.abspath(__file__))
TAB = os.path.join(HERE, "tables")
df = G.load_base(); idx = df.index; n = len(df); a = df.y_net.values
P = df.P.values; I = df.imbalanceprice.values; s = I - P
allm = np.ones(n, bool)
ranked = list(G.M6)
base_cost = {m: G.cost_rule(df, allm, "single", G.sched(df, m)) for m in ranked}
pairs = list(itertools.combinations(ranked, 2))
D0 = {p: base_cost[p[0]] - base_cost[p[1]] for p in pairs}
med = float(np.median([abs(v) for v in D0.values()]))
print("median |base difference| Meur: %.3f" % med)
print("base pairwise differences (Meur):")
for p in sorted(pairs, key=lambda p: -abs(D0[p])):
    print("   %-22s %-22s %+9.3f  %s" % (p[0], p[1], D0[p], "below median" if abs(D0[p]) < med else ""))

# ---- H1 exactness: direct cost against the identity route, per cell
def spread_of(df, rule, q):
    aa = df.y_net.values; PP = df.P.values; II = df.imbalanceprice.values
    if rule == "single": return II - PP
    if rule == "da_only": return -PP
    if rule == "winsor":
        lo, hi = np.nanpercentile(II - PP, [1, 99]); return np.clip(II - PP, lo, hi)
    if rule == "dual":
        MIP = df.marginalincrementalprice.values; MDP = df.marginaldecrementalprice.values
        dev = aa - q; SI = df.systemimbalance.values
        agg = np.sign(dev) == np.sign(SI)
        Id = np.where(agg, np.where(dev >= 0, MIP, MDP), np.where(dev >= 0, MDP, MIP))
        return Id - PP
    raise KeyError(rule)

def check(cid, mask, rule, models=ranked):
    worst = 0.0; worst_m = ""
    for m in models:
        q = G.sched(df, m)
        direct = G.cost_rule(df, mask, rule, q)
        e = (df.y_net.values - q)
        ident = float((a * P)[mask].sum() / 1e6 + (e * spread_of(df, rule, q))[mask].sum() / 1e6)
        den = max(abs(direct), 1e-9)
        rel = abs(direct - ident) / den
        if rel > worst: worst, worst_m = rel, m
    return worst, worst_m

abs_s = np.abs(s); ramp = np.abs(np.diff(a, prepend=a[0])) >= np.nanpercentile(np.abs(np.diff(a, prepend=a[0])), 80)
mon = pd.Series(s, index=idx).groupby(idx.to_period("M")).transform("mean").values
t1, t2 = np.nanpercentile(s, [33.33, 66.67])
rows = []
for cid, mask, rule in [("S1", allm, "dual"), ("S2", allm, "da_only"), ("X1", abs_s <= np.nanpercentile(abs_s, 99), "single"),
                        ("X2", abs_s <= np.nanpercentile(abs_s, 95), "single"), ("X3", allm, "winsor"),
                        ("X4", ramp, "single"), ("X5", ~ramp, "single"), ("R1", mon <= 0, "single"), ("R2", mon > 0, "single"),
                        ("R3", s >= t2, "single"), ("R4", s <= t1, "single")]:
    w, wm = check(cid, mask, rule)
    rows.append(dict(cell=cid, max_rel_error=w, worst_model=wm, hours=int(mask.sum())))
H1 = pd.DataFrame(rows); H1.to_csv(os.path.join(TAB, "h1_exactness.csv"), index=False)
print("\nH1 exactness (direct cost vs identity route), worst relative error per cell:")
print(H1.to_string(index=False))

# ---- H2 resolvability across the seven information cells
info = ["G1", "G2", "G3", "V1", "V2", "GV1", "GV3"]
fz_gate = {c: G.GATES[c] for c in info}
per = []
for cid in info:
    c = pd.read_csv(os.path.join(HERE, "cells", f"{cid}.csv"), parse_dates=["ts"])
    c["ts"] = pd.to_datetime(c.ts, utc=True); c = c.set_index("ts").reindex(idx)
    cc = df.copy(); fz = G.frozen_at(cc, fz_gate[cid])
    cst = {}
    for m in ranked:
        if m == "Persistence same-hour": q = G.sched(cc, m)
        elif m == "Persistence frozen": q = fz["load"] - fz["wind"] - fz["pv"]
        else:
            pre = {"Ridge with weather": "Ridge_nwp", "Ridge no weather": "Ridge_nowx",
                   "Single-task net": "numpy_single", "Multi-task net": "numpy_multi"}[m]
            q = (c[f"{pre}|load"] - c[f"{pre}|wind"] - c[f"{pre}|pv"]).values
        cst[m] = G.cost_rule(cc, allm, "single", q)
    for p in pairs:
        d = cst[p[0]] - cst[p[1]]
        per.append(dict(cell=cid, a=p[0], b=p[1], d=d, d0=D0[p], flipped=int(np.sign(d) != np.sign(D0[p])),
                        below=int(abs(D0[p]) < med)))
P2 = pd.DataFrame(per); P2.to_csv(os.path.join(TAB, "h2_pairs.csv"), index=False)
fl = P2[P2.flipped == 1]
contain = float(fl.below.mean()) if len(fl) else float("nan")
print("\nH2: flips %d of %d pair-cells; containment below median %.3f" % (len(fl), len(P2), contain))
rng = np.random.default_rng(11); reps = []
cells = info
for _ in range(2000):
    pick = rng.choice(len(cells), len(cells), replace=True)
    sub = pd.concat([P2[P2.cell == cells[i]] for i in pick])
    f = sub[sub.flipped == 1]
    if len(f) >= 3: reps.append(f.below.mean())
print("cluster bootstrap containment: %.3f [%.3f, %.3f] over %d reps" % (
    contain, np.percentile(reps, 2.5), np.percentile(reps, 97.5), len(reps)))
rho = float(pd.Series(P2.d0.abs()).corr(pd.Series(P2.flipped), method="spearman"))
print("Spearman(|d0|, flipped) pooled: %.3f" % rho)
by = P2.groupby("cell").agg(flips=("flipped", "sum"), contain=("below", "mean"))
print(by.to_string())
json.dump({"flips": int(len(fl)), "pair_cells": int(len(P2)), "containment": contain,
           "ci": [float(np.percentile(reps, 2.5)), float(np.percentile(reps, 97.5))],
           "spearman": rho, "median_abs_d0": med},
          open(os.path.join(TAB, "h2_summary.json"), "w"), indent=2)

# ---- resolution floor: interval width at three block lengths
B = 2000
for L in [24, 168, 336]:
    nb = int(np.ceil(n / L)); rg = np.random.default_rng(23)
    bidx = [(rg.integers(0, n, nb)[:, None] + np.arange(L)[None, :]).ravel() % n for _ in range(B)]
    w = []
    for p in pairs:
        d = np.array([G.cost_rule(df, allm, "single", G.sched(df, p[0])) - G.cost_rule(df, allm, "single", G.sched(df, p[1]))])
        dd = (G.sched(df, p[0]) - G.sched(df, p[1])) * s
        r = np.array([dd[i].sum() / 1e6 for i in bidx])
        w.append(np.percentile(r, 97.5) - np.percentile(r, 2.5))
    print("block %3d h: median interval width %.2f Meur, max %.2f" % (L, float(np.median(w)), float(np.max(w))))
