"""Refit one information cell and write its predictions. Never scores anything.

A cell is a gate and a weather run. The script builds the feature matrix at that gate and run, fits
the six schedules of the benchmark, and writes one row per delivery hour with one column per
schedule and target. Scoring is a separate script that reads these files, so a refit cannot leak a
ranking into the analysis before the pre-registration is timestamped.

Usage:
  python3 refit_cell.py --cell G1 --out cells/G1.csv
  python3 refit_cell.py --cell G1 --dry-run          # one delivery hour, two epochs, one seed
"""
import argparse, os, sys, time
import numpy as np, pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_features_at import build, CALC as CAL, NWPV as NWP

CELLS = {
    "B0R": dict(gate=12, run=("archive",), label="12:00 D-1, 00Z of D-1, the base protocol refitted"),
    # gate = hours before the delivery day's local midnight; run = (mode, offset_days, hour)
    # Every cell is feasible: the run is published at least four hours before the gate.
    "G1":  dict(gate=0,  run=("file", 1, 0),  label="00:00 D, 00Z of D-1"),
    "G2":  dict(gate=0,  run=("file", 1, 12), label="00:00 D, 12Z of D-1"),
    "G3":  dict(gate=36, run=("file", 2, 0),  label="12:00 D-2, 00Z of D-2"),
    "V1": dict(gate=12, run=("file", 2, 12), label="12:00 D-1, 12Z of D-2"),
    "V2": dict(gate=12, run=("file", 2, 0),  label="12:00 D-1, 00Z of D-2"),
    "GV1": dict(gate=0,  run=("file", 2, 12), label="00:00 D, 12Z of D-2"),
    "GV3": dict(gate=36, run=("file", 3, 12), label="12:00 D-2, 12Z of D-3"),
}

H1, H2, EPOCHS, LR, BATCH = 32, 16, 200, 3e-3, 256


def train_net(Xtr, Ytr, Xva, Yva, seed, epochs=EPOCHS):
    rng = np.random.default_rng(seed)
    n, d = Xtr.shape; k = Ytr.shape[1]
    W1 = rng.normal(0, 1 / np.sqrt(d), (d, H1)); b1 = np.zeros(H1)
    W2 = rng.normal(0, 1 / np.sqrt(H1), (H1, H2)); b2 = np.zeros(H2)
    W3 = rng.normal(0, 1 / np.sqrt(H2), (H2, k)); b3 = np.zeros(k)
    ps = [W1, b1, W2, b2, W3, b3]; m = [np.zeros_like(p) for p in ps]; v = [np.zeros_like(p) for p in ps]
    t = 0; best = (np.inf, None)
    for ep in range(epochs):
        idx = rng.permutation(n)
        for s in range(0, n, BATCH):
            b = idx[s:s + BATCH]; x, y = Xtr[b], Ytr[b]
            a1 = np.tanh(x @ W1 + b1); a2 = np.tanh(a1 @ W2 + b2); out = a2 @ W3 + b3
            g3 = 2 * (out - y) / out.size
            gW3 = a2.T @ g3; gb3 = g3.sum(0)
            g2 = (g3 @ W3.T) * (1 - a2 ** 2); gW2 = a1.T @ g2; gb2 = g2.sum(0)
            g1 = (g2 @ W2.T) * (1 - a1 ** 2); gW1 = x.T @ g1; gb1 = g1.sum(0)
            grads = [gW1, gb1, gW2, gb2, gW3, gb3]; t += 1
            for i, (p, g) in enumerate(zip(ps, grads)):
                m[i] = 0.9 * m[i] + 0.1 * g; v[i] = 0.999 * v[i] + 0.001 * g * g
                p -= LR * (m[i] / (1 - 0.9 ** t)) / (np.sqrt(v[i] / (1 - 0.999 ** t)) + 1e-8)
        a1 = Xva @ W1 + b1; a2 = np.tanh(np.tanh(a1) @ W2 + b2)
        vl = float(np.mean((a2 @ W3 + b3 - Yva) ** 2))
        if vl < best[0]:
            best = (vl, [p.copy() for p in ps])
    W1, b1, W2, b2, W3, b3 = best[1]
    return lambda X: np.tanh(np.tanh(X @ W1 + b1) @ W2 + b2) @ W3 + b3


def block(k):
    return [f"{k}_{s}" for s in ["L0", "L1", "L2", "L24", "L48", "L168",
                                 "r24mean", "r24std", "r24max", "r24min", "r168mean"]]


def fit_cell(F, seeds=range(10), epochs=EPOCHS, alphas=(0.1, 1.0, 10.0, 100.0), masks=None):
    if masks is None:
        tr_short = ((F.delivery_day >= "2024-03-15") & (F.delivery_day <= "2024-09-30") & F.nwp_ok).values
        tr_long = ((F.delivery_day >= "2020-10-09") & (F.delivery_day <= "2024-09-30")).values
        va = ((F.delivery_day >= "2024-10-01") & (F.delivery_day <= "2025-09-30") & F.nwp_ok).values
        te = ((F.delivery_day >= "2025-10-01") & (F.delivery_day <= "2026-10-25") & F.nwp_ok).values
    else:
        tr_short = tr_long = va = te = np.ones(len(F), bool)
    out = pd.DataFrame({"ts": F.loc[te, "ts"].values})

    # ridge, with and without the weather block
    for tag, tr, cols in [("Ridge_nwp", tr_short, None), ("Ridge_nowx", tr_long, "nowx")]:
        for tgt in ["load", "wind", "pv"]:
            use = CAL + block(tgt) + ([] if cols == "nowx" else NWP)
            X = F[use].values
            y = F[f"y_{tgt}"].values
            best = None
            for a in alphas:
                m = make_pipeline(StandardScaler(), Ridge(alpha=a)).fit(X[tr], y[tr])
                err = float(np.mean((m.predict(X[va]) - y[va]) ** 2))
                if best is None or err < best[0]:
                    best = (err, m)
            out[f"{tag}|{tgt}"] = best[1].predict(X[te])

    # the net grid: raw_nwp set, three single-task nets and one multi-task net per seed
    cols = CAL + block("load") + block("wind") + block("pv") + NWP
    X = F[cols].values
    Y = np.column_stack([F.y_load.values, F.y_wind.values, F.y_pv.values])
    xs = StandardScaler().fit(X[tr_short]); ys = StandardScaler().fit(Y[tr_short])
    Xtr, Xva, Xte = xs.transform(X[tr_short]), xs.transform(X[va]), xs.transform(X[te])
    Ytr, Yva = ys.transform(Y[tr_short]), ys.transform(Y[va])
    single = {t: [] for t in ["load", "wind", "pv"]}; multi = []
    for sd in seeds:
        for j, t in enumerate(["load", "wind", "pv"]):
            f = train_net(Xtr, Ytr[:, [j]], Xva, Yva[:, [j]], sd, epochs)
            single[t].append(f(Xte) * ys.scale_[j] + ys.mean_[j])
        f = train_net(Xtr, Ytr, Xva, Yva, sd, epochs)
        multi.append(f(Xte) * ys.scale_ + ys.mean_)
    for j, t in enumerate(["load", "wind", "pv"]):
        out[f"numpy_single|{t}"] = np.mean(np.stack(single[t]), axis=0)
        out[f"numpy_multi|{t}"] = np.mean(np.stack([m[:, j] for m in multi]), axis=0)
    out["y_load"] = F.loc[te, "y_load"].values
    out["y_wind"] = F.loc[te, "y_wind"].values
    out["y_pv"] = F.loc[te, "y_pv"].values
    out["y_net"] = F.loc[te, "y_net"].values
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    spec = CELLS[a.cell]
    t0 = time.perf_counter()
    if a.dry_run:
        F = build(spec["gate"], spec["run"], "2025-10-01", "2025-10-01")
        F = F.iloc[:1].copy()
        out = fit_cell(F, seeds=range(1), epochs=2, masks=True)
        out.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"dryrun_{a.cell}.csv"), index=False)
        print(f"{a.cell} dry-run ok  {spec['label']}  rows_in={len(F)} rows_out={len(out)} "
              f"cols={len(out.columns)} seconds={time.perf_counter()-t0:.2f}")
    else:
        F = build(spec["gate"], spec["run"], "2020-10-08", "2026-10-25")
        print(f"{a.cell}: feature rows {len(F)}, nwp_ok {int(F.nwp_ok.sum())}, "
              f"build {time.perf_counter()-t0:.1f} s", flush=True)
        t1 = time.perf_counter()
        out = fit_cell(F)
        path = a.out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "cells", f"{a.cell}.csv")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        out.to_csv(path, index=False)
        print(f"{a.cell}: {len(out)} rows written to {path}, fit {time.perf_counter()-t1:.1f} s")
