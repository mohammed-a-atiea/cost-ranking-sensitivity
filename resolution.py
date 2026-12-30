"""S3, the quarter-hourly settlement cell, and the record length each pair needs to separate."""
import itertools, json, os
import numpy as np, pandas as pd
import score_grid as G

BENCH = G.BENCH
HERE = os.path.dirname(os.path.abspath(__file__))
TAB = os.path.join(HERE, "tables")
df = G.load_base(); idx = df.index; n = len(df); a = df.y_net.values
ranked = list(G.M6); pairs = list(itertools.combinations(ranked, 2))

# ---------------- S3: quarter-hourly settlement, hourly schedule held flat
q = pd.read_csv(f"{BENCH}/data/quarter_hourly/load_q.csv", encoding="utf-8-sig", sep=";")
q["datetime"] = pd.to_datetime(q["datetime"], utc=True); ld = q.groupby("datetime").totalload.sum()
w = pd.read_csv(f"{BENCH}/data/quarter_hourly/wind_q.csv", encoding="utf-8-sig", sep=";")
w["datetime"] = pd.to_datetime(w["datetime"], utc=True)
on = w[w.offshoreonshore == "Onshore"].groupby("datetime").measured.sum()
off = w[w.offshoreonshore == "Offshore"].groupby("datetime").measured.sum().clip(lower=0.0)
wt = on.add(off, fill_value=0.0)
pv = pd.read_csv(f"{BENCH}/data/quarter_hourly/pv_q.csv", encoding="utf-8-sig", sep=";")
pv["datetime"] = pd.to_datetime(pv["datetime"], utc=True); pv = pv.groupby("datetime").measured.sum()
Q = pd.DataFrame({"load": ld, "wind": wt, "pv": pv}).sort_index()
Q = Q.interpolate(limit_direction="both"); Q["net"] = Q.load - Q.wind - Q.pv

def drive(path):
    d = pd.read_csv(path)
    t = pd.to_datetime(d["MTU (UTC)"].str.split(" - ").str[0], format="%d/%m/%Y %H:%M:%S", utc=True)
    return pd.Series(pd.to_numeric(d["Day-ahead Price (EUR/MWh)"], errors="coerce").values, index=t).sort_index()
daq = pd.concat([drive(f"{BENCH}/data/drive_b.csv"), drive(f"{BENCH}/data/drive_a.csv")])
daq = daq[~daq.index.duplicated()].sort_index()
pr = pd.read_csv(f"{BENCH}/data/extracts/imbprices.csv", parse_dates=["datetime"])
if "qualitystatus" in pr.columns:
    pr = pr[pr["qualitystatus"].astype(str).str.strip().str.lower() == "validated"]
imbq = pd.to_numeric(pr.set_index("datetime").imbalanceprice, errors="coerce").sort_index()

quarters = pd.date_range(idx[0], idx[-1] + pd.Timedelta(minutes=45), freq="15min", tz="UTC")
AQ = Q.net.reindex(quarters); PQ = daq.reindex(quarters); IQ = imbq.reindex(quarters)
okq = AQ.notna() & PQ.notna() & IQ.notna()
print("quarters %d, complete %.1f%%, hours with all four %.1f%%" % (
    len(quarters), 100 * okq.mean(), 100 * okq.groupby(okq.index.floor("h")).all().mean()))

def cost_qh(qhour):
    rep = pd.Series(qhour, index=idx).reindex(quarters, method="ffill")
    m = okq.values & rep.notna().values
    return float(0.25 * (rep.values[m] * PQ.values[m] + (AQ.values[m] - rep.values[m]) * IQ.values[m]).sum() / 1e6)

base_cost = {m: G.cost_rule(df, np.ones(n, bool), "single", G.sched(df, m)) for m in ranked}
base_order = G.order(base_cost)
qh_cost = {m: cost_qh(G.sched(df, m)) for m in ranked}
qh_order = G.order(qh_cost)
dc, fc, pc = G.displacement(base_order, qh_order)
print("S3 quarter-hourly: cost displacement %.3f (%d of %d pairs), winner %s" % (dc, fc, pc, qh_order[0]))
shifts = {m: qh_cost[m] - base_cost[m] for m in ranked}
print("shift per schedule (Meur): " + ", ".join("%s %+.2f" % (k, v) for k, v in shifts.items()))
R = pd.read_csv(os.path.join(TAB, "grid_results.csv"))
if "S3" not in set(R.cell):
    R = pd.concat([R, pd.DataFrame([dict(cell="S3", axis="settlement", kind="exact", hours=int(len(quarters)),
        models=len(ranked), cost_disp=dc, cost_flips=fc, cost_pairs=pc, acc_disp=0.0, acc_flips=0, acc_pairs=pc,
        winner_cost=qh_order[0], winner_acc="", top1_cost_same=(qh_order[0] == base_order[0]),
        top1_acc_same="", note="quarter-hourly settlement, flat hourly schedule")])], ignore_index=True)
    R.to_csv(os.path.join(TAB, "grid_results.csv"), index=False)
json.dump({"cell": "S3", "cost_displacement": dc, "flips": fc, "pairs": pc, "winner": qh_order[0],
           "shifts_meur": shifts, "quarters_complete_share": float(okq.mean())},
          open(os.path.join(TAB, "s3_quarter_hourly.json"), "w"), indent=2)

# ---------------- resolution: record length needed per pair
B, L = 2000, 168
nb = int(np.ceil(n / L)); rg = np.random.default_rng(23)
bidx = [(rg.integers(0, n, nb)[:, None] + np.arange(L)[None, :]).ravel() % n for _ in range(B)]
s = df.imbalanceprice.values - df.P.values
rows = []
for p in pairs:
    dd = (G.sched(df, p[0]) - G.sched(df, p[1])) * s
    r = np.array([dd[i].sum() / 1e6 for i in bidx])
    lo, hi = np.percentile(r, [2.5, 97.5])
    width = float(hi - lo); d0 = float(base_cost[p[0]] - base_cost[p[1]])
    t_star = n * (width / abs(d0)) ** 2 if d0 != 0 else float("inf")
    rows.append(dict(a=p[0], b=p[1], base_diff_meur=round(d0, 3), interval_width_meur=round(width, 2),
                     hours_needed=int(round(t_star)), years_needed=round(t_star / 8760, 2),
                     resolves_today=bool(abs(d0) > width)))
T = pd.DataFrame(rows).sort_values("base_diff_meur", key=lambda c: c.abs(), ascending=False)
T.to_csv(os.path.join(TAB, "resolution.csv"), index=False)
pd.set_option("display.width", 220)
print("\nrecord length needed to separate each pair at its measured effect size:")
print(T.to_string(index=False))
print("\nmedian interval width %.1f Meur; spread across schedules %.1f Meur" % (
    T.interval_width_meur.median(), base_cost[max(base_cost, key=base_cost.get)] - base_cost[min(base_cost, key=base_cost.get)]))
