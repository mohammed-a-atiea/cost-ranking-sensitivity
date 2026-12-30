"""Generate the boosting row that cell K2 needs, and hold it fixed.

The archive saves only the boosting row's settlement totals, not its forecasts, so K2 cannot be a
re-scoring cell without this one generation. It reproduces code/settle_boosting.py exactly: same
feature blocks, same training window, same hyperparameters, same seed. No score is computed.
"""
import os
import hashlib, json, time
import numpy as np, pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

G = os.environ.get("BENCH", "/tmp/elia")
F = pd.read_csv(f"{G}/data/features.csv.gz", parse_dates=["ts"]).sort_values("ts").reset_index(drop=True)
CAL = ["hour_sin","hour_cos","dow_sin","dow_cos","doy_sin","doy_cos"]
NWP = ["wind_speed_100m","wind_direction_100m","wind_speed_10m","wind_gusts_10m","temperature_2m",
       "shortwave_radiation","cloud_cover","relative_humidity_2m","surface_pressure",
       "boundary_layer_height","u100","v100","shear"]
def block(k):
    return [f"{k}_{s}" for s in ["L0","L1","L2","L24","L48","L168","r24mean","r24std","r24max","r24min","r168mean"]]
tr = ((F.delivery_day >= "2024-03-15") & (F.delivery_day <= "2024-09-30") & F.nwp_ok).values
te = ((F.delivery_day >= "2025-10-01") & (F.delivery_day <= "2026-10-25") & F.nwp_ok).values
t0 = time.perf_counter(); pred = {}
for tgt in ["load", "wind", "pv"]:
    y = F[f"y_{tgt}"].values
    X = F[CAL + block(tgt) + NWP].values
    mu, sg = y[tr].mean(), y[tr].std()
    g = HistGradientBoostingRegressor(max_iter=400, learning_rate=0.06, max_leaf_nodes=31,
                                      early_stopping=True, validation_fraction=0.1, random_state=42)
    g.fit(X[tr], (y[tr] - mu) / sg)
    pred[tgt] = g.predict(X[te]) * sg + mu
dt = time.perf_counter() - t0
out = pd.DataFrame({"ts": F.ts.values[te], "load": pred["load"], "wind": pred["wind"], "pv": pred["pv"]})
out["net"] = out.load - out.wind - out.pv
out.to_csv("/workspace/paper2/prep/boosting_test_predictions.csv", index=False)
digest = hashlib.sha256(np.round(out[["load","wind","pv","net"]].values, 6).tobytes()).hexdigest()[:16]
print(json.dumps({"rows": int(len(out)), "seconds": round(dt, 2),
                  "train_rows": int(tr.sum()), "test_rows": int(te.sum()),
                  "first": str(out.ts.iloc[0]), "last": str(out.ts.iloc[-1]),
                  "checksum": digest}, indent=2))
json.dump({"rows": int(len(out)), "seconds": round(dt, 2), "checksum": digest,
           "seed": 42, "max_iter": 400, "lr": 0.06, "leaves": 31,
           "train": ["2024-03-15", "2024-09-30"]},
          open("/workspace/paper2/prep/boosting_row.json", "w"), indent=2)
