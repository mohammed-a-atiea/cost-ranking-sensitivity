"""Score the protocol grid and compute the registered statistics.

Reads the benchmark's saved predictions for the base cell and the refitted predictions for the seven
information cells, builds every cell of the grid, and writes the tables in tables/. Nothing here is
interactive; every statistic is the one fixed in PREREGISTRATION.md.
"""
import glob, itertools, json, os, sys
import numpy as np, pandas as pd

BENCH = os.environ.get("BENCH", "/tmp/elia")
HERE = os.path.dirname(os.path.abspath(__file__))
TAB = os.path.join(HERE, "tables")
CELLS = os.path.join(HERE, "cells")
BOOST = os.environ.get("BOOST", "/workspace/paper2/prep/boosting_test_predictions.csv")
os.makedirs(TAB, exist_ok=True)

M6 = {"Persistence same-hour": "any|Persistence_old",
      "Persistence frozen": "any|Persistence_new",
      "Ridge with weather": "short|Ridge_nwp",
      "Ridge no weather": "long|Ridge_nowx",
      "Single-task net": "numpy_single",
      "Multi-task net": "numpy_multi"}
OP = "Operator reference"
ORACLE = "Perfect foresight"


def load_base():
    P = {t: pd.read_csv(f"{BENCH}/results/preds_clean_{t}.csv") for t in ["load", "wind", "pv"]}
    b = P["load"][["ts", "delivery_day", "y_load", "y_wind", "y_pv", "y_net"]].copy()
    for t in ["load", "wind", "pv"]:
        for c in [c for c in P[t].columns if "|" in c]:
            b[c] = P[t][c].values
    mt = sorted(glob.glob(f"{BENCH}/results/mt_preds/raw_nwp_[0-9]*.npz"))
    S = np.stack([np.load(f)["single"] for f in mt]); M = np.stack([np.load(f)["multi"] for f in mt])
    for j, t in enumerate(["load", "wind", "pv"]):
        b[f"numpy_single|{t}"] = S[:, :, j].mean(0)
        b[f"numpy_multi|{t}"] = M[:, :, j].mean(0)
    el = pd.read_csv(f"{BENCH}/results/preds_clean_elia.csv")
    el["ts"] = pd.to_datetime(el.ts, utc=True)
    el = el.set_index("ts").reindex(pd.to_datetime(b.ts, utc=True))
    for t in ["load", "wind", "pv"]:
        b[f"elia|{t}"] = el[f"elia|{t}"].values
    bt = pd.read_csv(BOOST)
    bt["ts"] = pd.to_datetime(bt.ts, utc=True)
    bt = bt.set_index("ts").reindex(pd.to_datetime(b.ts, utc=True))
    for t in ["load", "wind", "pv"]:
        b[f"boost|{t}"] = bt[t].values
    b["oracle|load"], b["oracle|wind"], b["oracle|pv"] = b.y_load, b.y_wind, b.y_pv

    da = json.load(open(f"{BENCH}/data/da_entsoe_be.json"))
    das = pd.Series({pd.to_datetime(int(k), unit="ms", utc=True): (float(v) if v is not None else np.nan)
                     for k, v in da.items()}).sort_index().resample("h").mean()

    def drive(path):
        d = pd.read_csv(path)
        t = pd.to_datetime(d["MTU (UTC)"].str.split(" - ").str[0], format="%d/%m/%Y %H:%M:%S", utc=True)
        return pd.Series(pd.to_numeric(d["Day-ahead Price (EUR/MWh)"], errors="coerce").values,
                         index=t).resample("h").mean()

    dr = pd.concat([drive(f"{BENCH}/data/drive_b.csv"), drive(f"{BENCH}/data/drive_a.csv")]).sort_index()
    dr = dr[~dr.index.duplicated()]
    dap = das.combine_first(dr)

    pr = pd.read_csv(f"{BENCH}/data/extracts/imbprices.csv", parse_dates=["datetime"])
    if "qualitystatus" in pr.columns:
        pr = pr[pr["qualitystatus"].astype(str).str.strip().str.lower() == "validated"].reset_index(drop=True)
    for c in ["imbalanceprice", "systemimbalance", "marginalincrementalprice", "marginaldecrementalprice"]:
        pr[c] = pd.to_numeric(pr[c], errors="coerce")
    num = ["imbalanceprice", "systemimbalance", "marginalincrementalprice", "marginaldecrementalprice"]
    g = pr.set_index("datetime")[num].resample("h").mean()

    b["ts"] = pd.to_datetime(b.ts, utc=True)
    b = b.set_index("ts").sort_index()
    b["P"] = dap.reindex(b.index)
    for c in ["imbalanceprice", "systemimbalance", "marginalincrementalprice", "marginaldecrementalprice"]:
        b[c] = g[c].reindex(b.index)
    b = b[b.P.notna() & b.imbalanceprice.notna()]
    return b


GATES = {"B0": 12, "B0R": 12, "G1": 0, "G2": 0, "G3": 36, "V1": 12, "V2": 12, "GV1": 0, "GV3": 36}


def frozen_at(df, gate_hours):
    """Frozen persistence at a gate: the last complete observed value, held across the delivery day."""
    al = pd.read_csv(f"{BENCH}/data/elia_aligned_hourly.csv", index_col=0, parse_dates=True)
    al.index = pd.to_datetime(al.index, utc=True)
    out = {t: np.full(len(df), np.nan) for t in ["load", "wind", "pv"]}
    dd = df.delivery_day.values
    for D in np.unique(dd):
        T = pd.Timestamp(str(D), tz="Europe/Brussels") - pd.Timedelta(hours=gate_hours)
        L = T.tz_convert("UTC").floor("h") - pd.Timedelta(hours=2)
        m = dd == D
        for t, col in [("load", "load_mw"), ("wind", "wind_mw"), ("pv", "pv_mw")]:
            if L in al.index:
                out[t][m] = al.at[L, col]
    return out


def sched(df, key):
    if key in M6:
        k = M6[key]
        return (df[f"{k}|load"] - df[f"{k}|wind"] - df[f"{k}|pv"]).values
    if key == OP:
        return (df["elia|load"] - df["elia|wind"] - df["elia|pv"]).values
    if key == ORACLE:
        return df.y_net.values
    if key == "Boosting":
        return (df["boost|load"] - df["boost|wind"] - df["boost|pv"]).values
    raise KeyError(key)


def cost_rule(df, mask, rule, q=None):
    """Total settlement cost in million euro of one schedule over the hours in mask."""
    a = df.y_net.values; P = df.P.values; I = df.imbalanceprice.values
    s = I - P
    if rule == "single":
        return float(((q * P + (a - q) * I)[mask]).sum() / 1e6)
    if rule == "da_only":
        return float(((q * P)[mask]).sum() / 1e6)
    if rule == "dual":
        MIP = df.marginalincrementalprice.values; MDP = df.marginaldecrementalprice.values
        SI = df.systemimbalance.values
        dev = a - q
        aggravating = np.sign(dev) == np.sign(SI)
        Id = np.where(aggravating, np.where(dev >= 0, MIP, MDP), np.where(dev >= 0, MDP, MIP))
        return float(((q * P + dev * Id)[mask]).sum() / 1e6)
    if rule == "winsor":
        lo, hi = np.nanpercentile(s, [1, 99])
        return float(((q * P + (a - q) * (P + np.clip(s, lo, hi)))[mask]).sum() / 1e6)
    raise KeyError(rule)


def acc_rule(df, mask, metric, key):
    a = df.y_net.values
    e = a - sched(df, key)
    if metric == "per_target":
        tot = []
        pre = M6[key] if key in M6 else ("elia" if key == OP else "boost")
        for t in ["load", "wind", "pv"]:
            et = df[f"y_{t}"].values - df[f"{pre}|{t}"].values
            tot.append(np.sqrt(np.mean(et[mask] ** 2)))
        return float(np.mean(tot))
    if metric == "rmse":
        return float(np.sqrt(np.mean(e[mask] ** 2)))
    if metric == "mae":
        return float(np.mean(np.abs(e[mask])))
    if metric == "nmae":
        return float(np.mean(np.abs(e[mask])) / np.mean(a[mask]))
    if metric == "mase":
        a_s = pd.Series(a, index=df.index).shift(24).values
        den = np.nanmean(np.abs(a[mask] - a_s[mask]))
        return float(np.mean(np.abs(e[mask])) / den)
    if metric == "pinball05":
        return float(0.5 * np.mean(np.abs(e[mask])))
    raise KeyError(metric)


def rank_of(vals):
    s = pd.Series(vals)
    return s.rank(method="average").astype(int).to_dict()


def order(vals):
    s = pd.Series(vals)
    return list(s.sort_values(kind="mergesort").index)


def displacement(base_order, cell_order):
    common = [m for m in base_order if m in cell_order]
    bp = {m: i for i, m in enumerate(base_order)}
    cp = {m: i for i, m in enumerate(cell_order)}
    pairs = list(itertools.combinations(common, 2))
    if not pairs:
        return float("nan"), 0, 0
    flips = sum(1 for x, y in pairs if (bp[x] < bp[y]) != (cp[x] < cp[y]))
    return flips / len(pairs), flips, len(pairs)


def main():
    df = load_base()
    idx = df.index
    n = len(df)
    a = df.y_net.values
    s = df.imbalanceprice.values - df.P.values
    allm = np.ones(n, bool)
    dnet = np.abs(np.diff(a, prepend=a[0]))
    ramp = dnet >= np.nanpercentile(dnet, 80)
    base_set = list(M6)
    ranked = base_set
    base_cost = {m: cost_rule(df, allm, "single", sched(df, m)) for m in ranked}
    base_acc = {m: acc_rule(df, allm, "rmse", m) for m in ranked}
    base_order_cost = order(base_cost)
    base_order_acc = order(base_acc)
    rows = []

    def record(cid, axis, kind, mask, rule, metric, models, note=""):
        cst = {m: cost_rule(df, mask, rule, sched(df, m)) for m in models}
        acc = {m: acc_rule(df, mask, metric, m) for m in models}
        oc, oa = order(cst), order(acc)
        dc, fc, pc = displacement(base_order_cost, oc)
        da_, fa, pa = displacement(base_order_acc, oa)
        rows.append(dict(cell=cid, axis=axis, kind=kind, hours=int(mask.sum()), models=len(models),
                         cost_disp=dc, cost_flips=fc, cost_pairs=pc,
                         acc_disp=da_, acc_flips=fa, acc_pairs=pa,
                         winner_cost=oc[0], winner_acc=oa[0],
                         top1_cost_same=(oc[0] == base_order_cost[0]),
                         top1_acc_same=(oa[0] == base_order_acc[0]), note=note))
        return cst, acc

    record("B0", "base", "base", allm, "single", "rmse", ranked)
    # settlement rule
    record("S1", "settlement", "exact", allm, "dual", "rmse", ranked)
    record("S2", "settlement", "exact", allm, "da_only", "rmse", ranked)
    # extreme hours
    abs_s = np.abs(s)
    for cid, q in [("X1", 99), ("X2", 95)]:
        thr = np.nanpercentile(abs_s, q)
        record(cid, "extreme hours", "exact", abs_s <= thr, "single", "rmse", ranked)
    record("X3", "extreme hours", "exact", allm, "winsor", "rmse", ranked)
    record("X4", "extreme hours", "exact", ramp, "single", "rmse", ranked)
    record("X5", "extreme hours", "exact", ~ramp, "single", "rmse", ranked)
    # price regime
    mon = pd.Series(s, index=idx).groupby(idx.to_period("M")).transform("mean").values
    record("R1", "price regime", "exact", mon <= 0, "single", "rmse", ranked)
    record("R2", "price regime", "exact", mon > 0, "single", "rmse", ranked)
    t1, t2 = np.nanpercentile(s, [33.33, 66.67])
    record("R3", "price regime", "exact", s >= t2, "single", "rmse", ranked)
    record("R4", "price regime", "exact", s <= t1, "single", "rmse", ranked)
    # test window
    ddp = pd.PeriodIndex(pd.to_datetime(df.delivery_day.values), freq="Q")
    counts = pd.Series(ddp).value_counts()
    keep = list(counts.sort_values(ascending=False).index[:4])
    keep = sorted(keep)
    for i, q in enumerate(keep):
        record(f"W{i+1}", "test window", "exact", np.asarray(ddp == q), "single", "rmse", ranked, note=str(q))
    for cid, L, k in [("W5", 90, 4), ("W6", 30, 13)]:
        disps_c, disps_a = [], []
        for j in range(k):
            m = np.zeros(n, bool); m[j * L * 24:(j + 1) * L * 24] = True
            if m.sum() == 0: continue
            cst = {mm: cost_rule(df, m, "single", sched(df, mm)) for mm in ranked}
            acc = {mm: acc_rule(df, m, "rmse", mm) for mm in ranked}
            dc, _, _ = displacement(base_order_cost, order(cst))
            da_, _, _ = displacement(base_order_acc, order(acc))
            disps_c.append(dc); disps_a.append(da_)
        rows.append(dict(cell=cid, axis="test window", kind="exact", hours=int(L * 24 * k), models=len(ranked),
                         cost_disp=float(np.mean(disps_c)), cost_flips=-1, cost_pairs=15,
                         acc_disp=float(np.mean(disps_a)), acc_flips=-1, acc_pairs=15,
                         winner_cost="", winner_acc="", top1_cost_same="", top1_acc_same="",
                         note=f"mean over {k} windows of {L} days"))
    # metrics
    for cid, met in [("M1", "mae"), ("M2", "nmae"), ("M3", "mase"), ("M4", "pinball05")]:
        record(cid, "error summary", "exact", allm, "single", met, ranked)
    record("U1", "unit of analysis", "exact", allm, "single", "per_target", ranked)
    # candidate set
    record("K1", "candidate set", "exact", allm, "single", "rmse", ranked + [OP])
    record("K2", "candidate set", "exact", allm, "single", "rmse", ranked + ["Boosting"])
    # null
    for cid in ["N1", "N2"]:
        record(cid, "resampling", "null", allm, "single", "rmse", ranked, note="point estimates unchanged")
    # information cells
    for cid in ["G1", "G2", "G3", "V1", "V2", "GV1", "GV3", "B0R"]:
        p = os.path.join(CELLS, f"{cid}.csv")
        if not os.path.exists(p):
            rows.append(dict(cell=cid, axis="information", kind="info", hours=0, models=0,
                             cost_disp=float("nan"), cost_flips=0, cost_pairs=0, acc_disp=float("nan"),
                             acc_flips=0, acc_pairs=0, winner_cost="", winner_acc="",
                             top1_cost_same="", top1_acc_same="", note="MISSING REFIT"))
            continue
        c = pd.read_csv(p, parse_dates=["ts"])
        c["ts"] = pd.to_datetime(c.ts, utc=True)
        c = c.set_index("ts").reindex(idx)
        for t in ["y_load", "y_wind", "y_pv", "y_net"]:
            c[t] = df[t].values
        m = c["numpy_single|load"].notna().values & allm
        cc = df.loc[m].copy()
        cc2 = c.loc[m].copy()
        fz = frozen_at(cc, GATES[cid])
        cst = {}; acc = {}
        for mm in ranked:
            if mm == "Persistence same-hour":
                q = sched(cc, mm)
            elif mm == "Persistence frozen":
                q = fz["load"] - fz["wind"] - fz["pv"]
            else:
                pre = {"Ridge with weather": "Ridge_nwp", "Ridge no weather": "Ridge_nowx",
                       "Single-task net": "numpy_single", "Multi-task net": "numpy_multi"}[mm]
                q = (cc2[f"{pre}|load"] - cc2[f"{pre}|wind"] - cc2[f"{pre}|pv"]).values
            cst[mm] = cost_rule(cc, np.ones(len(cc), bool), "single", q)
            e = cc.y_net.values - q
            acc[mm] = float(np.sqrt(np.mean(e ** 2)))
        oc, oa = order(cst), order(acc)
        dc, fc, pc = displacement(base_order_cost, oc)
        da_, fa, pa = displacement(base_order_acc, oa)
        rows.append(dict(cell=cid, axis="information", kind="info", hours=int(m.sum()), models=len(ranked),
                         cost_disp=dc, cost_flips=fc, cost_pairs=pc, acc_disp=da_, acc_flips=fa, acc_pairs=pa,
                         winner_cost=oc[0], winner_acc=oa[0],
                         top1_cost_same=(oc[0] == base_order_cost[0]), top1_acc_same=(oa[0] == base_order_acc[0]), note=""))
    R = pd.DataFrame(rows)
    R.to_csv(os.path.join(TAB, "grid_results.csv"), index=False)
    pd.set_option("display.width", 250)
    print(R[["cell", "axis", "kind", "hours", "cost_disp", "cost_flips", "acc_disp", "acc_flips",
             "winner_cost", "top1_cost_same"]].round(3).to_string(index=False))
    print("\nbase cost order:", base_order_cost)
    print("base acc order :", base_order_acc)
    print("ramp threshold MW:", round(float(np.nanpercentile(dnet, 80)), 1), "ramp hours", int(ramp.sum()))
    print("spread terciles:", round(float(t1), 2), round(float(t2), 2))


if __name__ == "__main__":
    main()
