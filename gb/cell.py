#!/usr/bin/env python3
"""The Great Britain wind cell: six schedules, settlement cost, pairwise intervals, record length.

Cost rule mirrors the Belgian benchmark: cost = sum_t [ q_t * P_t + (a_t - q_t) * I_t ],
with q the scheduled position, a the realised one, P the day-ahead index, I the settlement price.
Here q = -wind forecast and a = -wind actual, so a wind forecast error is settled at the spread.
"""
import collections, csv, json, math, os, sys, time
import numpy as np
import pandas as pd

T0 = time.time()
SEED = int(os.environ.get("MLP_SEED", "0"))
def say(*a):
    print(*a, flush=True)

# ---------- panel
p = pd.read_csv("/tmp/gb/gb_periods.csv")
p["ts"] = pd.to_datetime(p["startTime"], utc=True)
p = p.sort_values("ts").reset_index(drop=True)
say("panel", len(p), p.ts.min(), p.ts.max())

# onshore / offshore actuals
on, off = {}, {}
for line in open("/tmp/gb/agws.ndjson"):
    r = json.loads(line)
    if r.get("businessType", "").lower() != "wind generation":
        continue
    k = (r["settlementDate"], r["settlementPeriod"])
    d = on if "Onshore" in (r.get("psrType") or "") else off
    cur = d.get(k)
    if cur is None or r["publishTime"] > cur[0]:
        d[k] = [r["publishTime"], r["quantity"]]
    elif r["publishTime"] == cur[0]:
        cur[1] += r["quantity"]
p["windOn"] = [on.get((a, b), [None, np.nan])[1] for a, b in zip(p.settlementDate, p.settlementPeriod)]
p["windOff"] = [off.get((a, b), [None, np.nan])[1] for a, b in zip(p.settlementDate, p.settlementPeriod)]
say("onshore periods", p.windOn.notna().sum(), "offshore", p.windOff.notna().sum())

# ---------- NWP features
PTS = ["gb_n", "gb_ne", "gb_e", "gb_off"]
frames = []
for pt in PTS:
    d = json.load(open(f"/workspace/gb/nwp/{pt}.json"))["hourly"]
    f = pd.DataFrame(d)
    f["time"] = pd.to_datetime(f["time"], utc=True)
    f = f.set_index("time").drop(columns=["wind_direction_100m"], errors="ignore")
    f.columns = [f"{pt}_{c}" for c in f.columns]
    frames.append(f)
nwp = pd.concat(frames, axis=1).sort_index()
say("nwp hours", len(nwp), nwp.index.min(), nwp.index.max())

hour = p["ts"].dt.floor("h")
X = nwp.reindex(hour).reset_index(drop=True)
X.index = p.index
cal = pd.DataFrame({
    "h_sin": np.sin(2 * np.pi * p.ts.dt.hour / 24), "h_cos": np.cos(2 * np.pi * p.ts.dt.hour / 24),
    "d_sin": np.sin(2 * np.pi * p.ts.dt.dayofyear / 365.25), "d_cos": np.cos(2 * np.pi * p.ts.dt.dayofyear / 365.25),
}, index=p.index)
lag1d = p["windAct"].shift(48)
feat_wx = pd.concat([X, cal, lag1d.rename("wind_lag1d")], axis=1)
feat_nowx = pd.concat([cal, lag1d.rename("wind_lag1d")], axis=1)

# gate 48h: weather valid at t but read from t-24h
X48 = nwp.reindex(hour - pd.Timedelta(hours=24)).reset_index(drop=True)
X48.index = p.index
feat_wx48 = pd.concat([X48, cal, lag1d.rename("wind_lag1d")], axis=1)

TEST = (p.ts >= "2025-09-30") & (p.ts <= "2026-10-25 23:59")
say("test periods", int(TEST.sum()), "train", int((~TEST).sum()))

def fit_ridge(F, y, mask, alpha=1.0):
    A = F[mask].to_numpy(float); b = y[mask]
    ok = ~np.isnan(b) & ~np.isnan(A).any(1)
    A, b = A[ok], b[ok]
    mu, sd = A.mean(0), A.std(0) + 1e-9
    A = (A - mu) / sd
    A = np.hstack([A, np.ones((len(A), 1))])
    w = np.linalg.solve(A.T @ A + alpha * np.eye(A.shape[1]), A.T @ b)
    def pred(Fx):
        B = (Fx.to_numpy(float) - mu) / sd
        B = np.hstack([B, np.ones((len(B), 1))])
        return B @ w
    return pred

def fit_mlp(F, Y, mask, hidden=48, epochs=12, lr=0.08, seed=0):
    A = F[mask].to_numpy(float); B = Y[mask]
    ok = ~np.isnan(B).any(1) & ~np.isnan(A).any(1)
    A, B = A[ok], B[ok]
    mu, sd = A.mean(0), A.std(0) + 1e-9
    A = (A - mu) / sd
    ym, ys = B.mean(0), B.std(0) + 1e-9
    Bz = (B - ym) / ys
    rng = np.random.default_rng(seed)
    d = A.shape[1]; k = B.shape[1]
    W1 = rng.normal(0, 1 / math.sqrt(d), (d, hidden)); b1 = np.zeros(hidden)
    W2 = rng.normal(0, 1 / math.sqrt(hidden), (hidden, k)); b2 = np.zeros(k)
    n = len(A)
    for ep in range(epochs):
        idx = rng.permutation(n)
        for s in range(0, n, 4096):
            j = idx[s:s + 4096]
            x, t = A[j], Bz[j]
            h = np.maximum(x @ W1 + b1, 0)
            yhat = h @ W2 + b2
            e = (yhat - t) / len(j)
            gW2 = h.T @ e; gb2 = e.sum(0)
            gh = (e @ W2.T) * (h > 0)
            gW1 = x.T @ gh; gb1 = gh.sum(0)
            W1 -= lr * gW1; b1 -= lr * gb1; W2 -= lr * gW2; b2 -= lr * gb2
        say(f"    epoch {ep+1}/{epochs} t={time.time()-T0:.0f}s")
    def pred(Fx):
        Z = (Fx.to_numpy(float) - mu) / sd
        return (np.maximum(Z @ W1 + b1, 0) @ W2 + b2) * ys + ym
    return pred

y_tot = p["windAct"].to_numpy(float)
y_two = np.column_stack([p["windOn"].to_numpy(float), p["windOff"].to_numpy(float)])

sched = {}
sched["Persistence same-hour"] = lag1d.to_numpy(float)
# frozen persistence at the 12:00 London gate
loc = p.ts.dt.tz_convert("Europe/London")
dd = (loc - pd.to_timedelta((loc.dt.hour < 12).astype(int), unit="D")).dt.date
frozen = np.full(len(p), np.nan)
last = {}
for i, (d, v) in enumerate(zip(dd, y_tot)):
    if not np.isnan(v):
        last[d] = v
for i, d in enumerate(dd):
    frozen[i] = last.get(d, np.nan)
sched["Persistence frozen"] = frozen
sched["Operator reference"] = p["windFc"].to_numpy(float)
sched["Perfect foresight"] = y_tot

say("fitting ridge (weather) t=%.0fs" % (time.time() - T0))
sched["Ridge with weather"] = fit_ridge(feat_wx, y_tot, ~TEST)(feat_wx)
say("fitting ridge (no weather)")
sched["Ridge no weather"] = fit_ridge(feat_nowx, y_tot, ~TEST)(feat_nowx)
say("fitting single-task net")
sched["Single-task net"] = fit_mlp(feat_wx, y_tot[:, None], ~TEST, seed=SEED)(feat_wx)[:, 0]
say("fitting multi-task net")
mt = fit_mlp(feat_wx, y_two, ~TEST, seed=SEED + 100)
sched["Multi-task net"] = mt(feat_wx).sum(1)

P = p["mid"].to_numpy(float); I = p["sysSell"].to_numpy(float); A = -y_tot
mask = TEST.to_numpy() & ~np.isnan(P) & ~np.isnan(I) & ~np.isnan(A)
say("evaluation periods", int(mask.sum()))

cost = {}
for name, q in sched.items():
    q = -q
    ok = mask & ~np.isnan(q)
    cost[name] = np.where(ok, q * P + (A - q) * I, np.nan)
    say(f"{name:24s} n={int(ok.sum()):6d} total cost {np.nansum(cost[name])/1e6:9.3f} million GBP "
        f"MAE {np.nanmean(np.abs(q - A)):7.1f} MW")

names = [n for n in sched if n != "Perfect foresight"]
# common sample so every pairwise difference is computed on the same periods
common = mask.copy()
for n in names:
    common &= ~np.isnan(cost[n])
say("common evaluation periods", int(common.sum()))
for n in names:
    cost[n] = np.where(common, cost[n], np.nan)
    say(f"{n:24s} total cost {np.nansum(cost[n])/1e6:9.3f} million GBP")
rows = []
rng = np.random.default_rng(7)
T = int(common.sum())
blk = 336
nb = math.ceil(T / blk)
starts = rng.integers(0, T - blk, size=(2000, nb))
idx_sets = [np.concatenate([np.arange(s0, s0 + blk) for s0 in row])[:T] for row in starts]
for i in range(len(names)):
    for j in range(i + 1, len(names)):
        d = (cost[names[i]] - cost[names[j]])[common]
        tot = d.sum() / 1e6
        boots = np.array([d[ix].sum() / 1e6 for ix in idx_sets])
        lo, hi = np.percentile(boots, [2.5, 97.5])
        rows.append((names[i], names[j], tot, lo, hi, hi - lo))
res = pd.DataFrame(rows, columns=["a", "b", "diff", "lo", "hi", "width"])
res["sep"] = (res.lo > 0) | (res.hi < 0)
years = T / 17520.0
res["T_star_years"] = np.where(res["diff"].abs() > 0, (res["width"] / res["diff"].abs()) ** 2 * years, np.inf)
res.to_csv("/workspace/gb/gb_cell_pairs.csv", index=False)
say("\n=== PAIRWISE COST DIFFERENCES, million GBP over the test window")
say(res.sort_values("diff").to_string(index=False, float_format=lambda v: f"{v:9.3f}"))
say("\npairs separable at this record length: %d of %d" % (int(res.sep.sum()), len(res)))
say("median interval width %.1f, median |difference| %.1f" % (res.width.median(), res["diff"].abs().median()))
finite = res.T_star_years.replace([np.inf], np.nan).dropna()
say("shortest record length to separate: %.2f years, median %.2f" % (finite.min(), finite.median()))
say("done t=%.0fs" % (time.time() - T0))

# ---------------- gate axis: the same two weather-driven schedules read at 48 hours ----
say("\n=== GATE AXIS (weather read 24 hours earlier)")
sched48 = {}
sched48["Ridge with weather"] = fit_ridge(feat_wx48, y_tot, ~TEST)(feat_wx48)
sched48["Single-task net"] = fit_mlp(feat_wx48, y_tot[:, None], ~TEST, seed=SEED)(feat_wx48)[:, 0]
for n, q in sched48.items():
    q = -q
    c = np.where(common, q * P + (A - q) * I, np.nan)
    say(f"{n:24s} at 48h: total cost {np.nansum(c)/1e6:9.3f} million GBP "
        f"MAE {np.nanmean(np.abs(q - A)):7.1f} MW, displacement vs 24h "
        f"{(np.nansum(c) - np.nansum(cost[n]))/1e6:8.3f} million")
    sched48[n] = c
    cost[n + " (48h)"] = c

allnames = [n for n in cost if not n.startswith("Perfect")]
tot = {n: np.nansum(cost[n]) / 1e6 for n in allnames}
rank = {n: r + 1 for r, (n, _) in enumerate(sorted(tot.items(), key=lambda kv: -kv[1]))}
say("\ncost ranking, cheapest first (million GBP, negative is cheaper):")
for n, v in sorted(tot.items(), key=lambda kv: kv[1]):
    say(f"  {rank[n]:2d}. {n:32s} {v:10.3f}")
shift = {n: rank[n] - rank[n + " (48h)"] for n in sched48}
say("\nrank change when the gate moves from day-ahead to 48 hours:")
for n, s in shift.items():
    say(f"  {n:24s} rank {rank[n]} -> {rank[n + ' (48h)']} (change {s:+d}), "
        f"cost displacement {tot[n + ' (48h)'] - tot[n]:+.3f} million")
say("max rank displacement across the gate axis: %d" % max(abs(v) for v in shift.values()))
