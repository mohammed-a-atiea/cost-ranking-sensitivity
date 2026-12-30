"""Gate-closure feature builder, parameterised by gate and weather run.

Faithful to code/build_features.py at tag v27 for the base settings (gate 12:00 on D-1, 00Z run of
D-1, read from the archive's nwp_gate.csv). Two parameters generalise it:

  gate_before_midnight : hours before the delivery day's local midnight
                         12 = 12:00 on D-1 (base), 6 = 18:00 on D-1, 0 = 00:00 on D,
                         36 = 12:00 on D-2
  run                  : ("archive",) for the base weather archive, or ("file", offset_days, hour)
                         to read the 12Z/00Z single-run CSV for the run of D-offset_days

Everything else, including the two-hour publication offset that fixes the last complete observed
hour, is the archive's own convention and is not changed. Nothing here scores a model.
"""
import json, os
import numpy as np, pandas as pd

G = os.environ.get("BENCH", "/tmp/elia")
ALIGNED = os.path.join(G, "data", "elia_aligned_hourly.csv")
NWPG = os.path.join(G, "data", "nwp_gate.csv")
REPORT = os.path.join(G, "data", "dataset_report.json")
NWP12 = "/workspace/paper2/prep/nwp12"

CALC = ["hour_sin", "hour_cos", "dow_sin", "dow_cos", "doy_sin", "doy_cos"]
NWPV = ["wind_speed_100m", "wind_direction_100m", "wind_speed_10m", "wind_gusts_10m", "temperature_2m",
        "shortwave_radiation", "cloud_cover", "relative_humidity_2m", "surface_pressure",
        "boundary_layer_height"]


def _frames():
    df = pd.read_csv(ALIGNED, index_col=0, parse_dates=True)
    df.index = pd.to_datetime(df.index, utc=True)
    rep = json.load(open(REPORT))
    imputed = set(pd.to_datetime(rep["imputed_timestamps"], utc=True))
    grid = pd.date_range(df.index.min(), df.index.max(), freq="h", tz="UTC")
    df = df.reindex(grid)
    ceiling = df["cap_pv_mw"] * df["poa_clear_max_hourly_wm2"] / 1000.0
    day = ceiling >= 1.0
    kt = pd.Series(0.0, index=df.index)
    kt[day] = (df.loc[day, "pv_mw"] / ceiling[day]).clip(0.0, 1.2)
    p = (df["wind_mw"] / df["cap_wind_total_mw"]).clip(lower=0.0)
    v_imp = pd.Series(np.where(p.values > 0, (p.values * 1701 + 27) ** (1 / 3), 0.0), index=df.index)
    S = {"load": df["load_mw"].astype(float), "wind": df["wind_mw"].astype(float),
         "pv": df["pv_mw"].astype(float), "windv": v_imp, "kt": kt}
    roll = {k: pd.DataFrame({"r24mean": s.rolling(24).mean(), "r24std": s.rolling(24).std(),
                             "r24max": s.rolling(24).max(), "r24min": s.rolling(24).min(),
                             "r168mean": s.rolling(168).mean()}, index=df.index) for k, s in S.items()}
    loc = df.index.tz_convert("Europe/Brussels")
    cal = pd.DataFrame({"hour_sin": np.sin(2 * np.pi * loc.hour / 24), "hour_cos": np.cos(2 * np.pi * loc.hour / 24),
                        "dow_sin": np.sin(2 * np.pi * loc.dayofweek / 7), "dow_cos": np.cos(2 * np.pi * loc.dayofweek / 7),
                        "doy_sin": np.sin(2 * np.pi * loc.dayofyear / 365.25),
                        "doy_cos": np.cos(2 * np.pi * loc.dayofyear / 365.25)}, index=df.index)
    return df, imputed, grid, S, roll, cal


def _nwp_archive(grid):
    W = pd.read_csv(NWPG, index_col=0, parse_dates=True)
    W.index = pd.to_datetime(W.index, utc=True)
    W = W.reindex(grid)
    raw_ok = W.notna().all(axis=1)
    W = W.interpolate(limit_direction="both")
    rad = np.deg2rad(W["wind_direction_100m"])
    W["u100"] = -W["wind_speed_100m"] * np.sin(rad)
    W["v100"] = -W["wind_speed_100m"] * np.cos(rad)
    W["shear"] = W["wind_speed_100m"] - W["wind_speed_10m"]
    cols = [c for c in W.columns if c not in ("run", "delivery_day")]
    return W, raw_ok, cols


def _nwp_run(day, hours, offset_days, hour):
    """The run of D-offset_days at `hour` UTC, read at the delivery hours of day."""
    run_day = (pd.Timestamp(day) - pd.Timedelta(days=offset_days)).strftime("%Y-%m-%d")
    path = os.path.join(NWP12, f"{run_day}.csv")
    if not os.path.exists(path):
        return None, None, run_day
    d = pd.read_csv(path, index_col=0, parse_dates=True)
    d.index = pd.to_datetime(d.index, utc=True)
    sub = d.reindex(hours)
    ok = bool(sub.notna().all(axis=1).all())
    sub = sub.interpolate(limit_direction="both") if not ok else sub
    rad = np.deg2rad(sub["wind_direction_100m"])
    sub = sub.copy()
    sub["u100"] = -sub["wind_speed_100m"] * np.sin(rad)
    sub["v100"] = -sub["wind_speed_100m"] * np.cos(rad)
    sub["shear"] = sub["wind_speed_100m"] - sub["wind_speed_10m"]
    return sub, ok, run_day


def build(gate_before_midnight=12, run=("archive",), first="2020-10-08", last="2026-10-25"):
    df, imputed, grid, S, roll, cal = _frames()
    Wa, rawa_ok, NWPC = _nwp_archive(grid)
    rows = []
    for D in pd.date_range(first, last, freq="D"):
        Dl = pd.Timestamp(D.strftime("%Y-%m-%d"), tz="Europe/Brussels")
        T = Dl - pd.Timedelta(hours=gate_before_midnight)
        Tu = T.tz_convert("UTC")
        L = Tu.floor("h") - pd.Timedelta(hours=2)
        lo = Dl.tz_convert("UTC")
        hi = (pd.Timestamp((D + pd.Timedelta(days=1)).strftime("%Y-%m-%d"), tz="Europe/Brussels")).tz_convert("UTC")
        tgt = pd.date_range(lo, hi, freq="h", tz="UTC")[:-1]
        if run[0] == "archive":
            Wd, okd = Wa, bool(rawa_ok.loc[tgt].all())
        else:
            Wd, okd, _ = _nwp_run(D, tgt, run[1], run[2])
            if Wd is None:
                continue
        row = {"delivery_day": D.strftime("%Y-%m-%d"), "T_utc": Tu, "L": L}
        ok = True
        for k, s in S.items():
            try:
                v = [s.at[L], s.at[L - pd.Timedelta(hours=1)], s.at[L - pd.Timedelta(hours=2)],
                     s.at[L - pd.Timedelta(hours=24)], s.at[L - pd.Timedelta(hours=48)], s.at[L - pd.Timedelta(hours=168)]]
                rr = roll[k].loc[L]
            except KeyError:
                ok = False; break
            if any(pd.isna(x) for x in v) or rr.isna().any():
                ok = False; break
            for nm, val in zip(["L0", "L1", "L2", "L24", "L48", "L168"], v):
                row[f"{k}_{nm}"] = val
            for nm in ["r24mean", "r24std", "r24max", "r24min", "r168mean"]:
                row[f"{k}_{nm}"] = rr[nm]
        if not ok:
            continue
        if df.loc[tgt, ["load_mw", "wind_mw", "pv_mw"]].isna().any().any():
            continue
        for t in tgt:
            r = dict(row); r["ts"] = t; r["lead_h"] = (t - Tu).total_seconds() / 3600; r["nwp_ok"] = okd
            for c in cal.columns: r[c] = cal.at[t, c]
            for c in NWPC: r[c] = Wd.at[t, c]
            r["y_load"] = df.at[t, "load_mw"]; r["y_wind"] = df.at[t, "wind_mw"]; r["y_pv"] = df.at[t, "pv_mw"]
            r["y_net"] = r["y_load"] - r["y_wind"] - r["y_pv"]
            r["kt_t"] = S["kt"].at[t]; r["windv_t"] = S["windv"].at[t]
            for k in ["load", "wind", "pv"]:
                r[f"p_old_{k}"] = df[k + "_mw"].at[t - pd.Timedelta(hours=24)] if (t - pd.Timedelta(hours=24)) in df.index else np.nan
                r[f"p_new_{k}"] = r[f"{k}_L0"]
            rows.append(r)
    F = pd.DataFrame(rows)
    F = F[~F.ts.isin(imputed)]
    return F


if __name__ == "__main__":
    import sys, time
    ref = pd.read_csv(f"{G}/data/features.csv.gz", parse_dates=["ts"])
    t0 = time.perf_counter()
    base = build(12, ("archive",), "2025-09-29", "2025-10-03")
    t_base = time.perf_counter() - t0
    refs = ref[(ref.delivery_day >= "2025-10-01") & (ref.delivery_day <= "2025-10-02")].reset_index(drop=True)
    print("base build rows", len(base), "reference rows", len(refs), "seconds %.2f" % t_base)
    common = [c for c in refs.columns if c in base.columns]
    a = base[common].reset_index(drop=True); b = refs[common].reset_index(drop=True)
    same = True
    for c in common:
        if a[c].dtype.kind in "fi" and b[c].dtype.kind in "fi":
            d = float(np.nanmax(np.abs(a[c].values - b[c].values))) if len(a) == len(b) else float("nan")
        else:
            d = 0.0 if a[c].astype(str).equals(b[c].astype(str)) else float("nan")
        if not (d == 0.0):
            same = False; print("  mismatch", c, d)
    print("base reproduces the archive exactly:", same and len(a) == len(b))

    t0 = time.perf_counter()
    alt = build(6, ("file", 1, 12), "2025-09-29", "2025-10-03")
    t_alt = time.perf_counter() - t0
    print("alt build rows", len(alt), "seconds %.2f" % t_alt)
    print("alt lead_h range", alt.lead_h.min(), alt.lead_h.max())
    print("alt nwp_ok all true:", bool(alt.nwp_ok.all()), "nulls", int(alt.isna().sum().sum()))
    print("alt vs base, wind_speed_100m mean abs diff: %.3f" %
          float(np.abs(alt.wind_speed_100m.values - base.wind_speed_100m.values).mean()))
    print("alt vs base, load_L0 mean abs diff: %.3f" %
          float(np.abs(alt.load_L0.values - base.load_L0.values).mean()))
