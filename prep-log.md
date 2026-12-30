# Preparation log: retrieval, boosting row, refit scripts, budget

30 December 2026. Nothing in this log scores a protocol cell. No ranking was computed, printed or
read at any point.

## 1. Weather retrieval

Two archives were retrieved from the Open-Meteo single-runs service, one request per run date, at the
archive's own coordinates (50.494 N, 4.495 E) and with the archive's ten variables, `forecast_days=5`
so that a run covers three delivery days in full.

| Archive | Run dates requested | Retrieved | Hours per run | Size |
|---|---|---|---|---|
| 12Z | 393, from 2025-09-27 to 2026-10-24 | 393 | 120 | 3.5 MB |
| 00Z | 395, from 2025-09-25 to 2026-10-24 | 395 | 120 | 3.6 MB |

Thirteen requests were refused with HTTP 429 across the two passes and every one succeeded on retry
with a delay. Six concurrent requests was enough to trip the rate limit; four is the safer setting.

The provenance files record, for every request, the run, the HTTP status, the byte count, the
retrieval time, the row count, the first and last valid hour, and the number of null cells. They are
the record of exactly what the service returned.

## 2. Retrieval validated against the archive

The 00Z retrieval was compared with the archive's own weather series, `data/nwp_gate.csv`, on six run
dates spread across the block (2025-10-05, 2025-11-11, 2026-01-15, 2026-04-02, 2026-07-19, 2026-10-10).
All ten variables matched exactly on all 24 delivery hours of each date, a maximum absolute difference
of 0.0. The 12Z archive comes from the same endpoint with the same request shape, so the route is
known to return the run it is asked for. There is no independent check of the 12Z values themselves,
because no second source of a forecast run exists.

## 3. Feature builder

`prep/build_features_at.py` is the archive's builder parameterised by gate and run. At the base gate
(12:00 on D-1) and the base run (00Z of D-1) it reproduces `data/features.csv.gz` for 1 and 2 October
2025 across all 92 columns, to a maximum absolute difference of 2.3e-13, which is the rounding of the
archive's own CSV. Lead hours come out at 12 to 35, the archive's range.

At an alternative gate and run the builder changes what it should: at 18:00 on D-1 with the 12Z run of
D-1, lead hours run 6 to 29, the load lag block moves by 724 MW on average because the last complete
observed hour is six hours later, and the weather columns move by 0.56 m/s on average.

## 4. Boosting row for K2

Generated once from the archive's recipe: the same feature blocks, the same training window of 4,799
hours from 15 March to 30 September 2024, `max_iter=400`, `learning_rate=0.06`, `max_leaf_nodes=31`,
`random_state=42`. It produced 9,361 test rows in 3.49 seconds, checksum 0500486b7e053bc3 over the
load, wind, pv and net columns. Saved as `prep/boosting_test_predictions.csv` and fixed from here on.

## 5. Refit script

`prep/refit_cell.py` takes a cell identifier, builds the feature matrix at that gate and run, fits the
six schedules, and writes predictions. It computes no score: the scoring step is a separate script, so
a refit cannot put a ranking in front of anyone before the timestamp exists.

Seven cells, each feasible with the run published at least four hours before the gate:

| Cell | Gate | Weather run | What it isolates |
|---|---|---|---|
| G1 | 00:00 D | 00Z of D-1 | the gate, twelve hours later, on the base run |
| G2 | 00:00 D | 12Z of D-1 | the gate and the newest run together |
| G3 | 12:00 D-2 | 00Z of D-2 | the gate, a day earlier |
| V1 | 12:00 D-1 | 12Z of D-2 | the vintage, one run older, at the base gate |
| V2 | 12:00 D-1 | 00Z of D-2 | the vintage, two runs older, at the base gate |
| GV1 | 00:00 D | 12Z of D-2 | later gate with an older run |
| GV3 | 12:00 D-2 | 12Z of D-3 | earlier gate with an older run |

All seven dry-ran end to end on one delivery hour each, two epochs, one seed: one row in, one row out,
seventeen columns, 0.43 to 0.44 seconds per cell.

## 6. Compute budget, measured

Measured on this machine, one core, Python 3.10.12, numpy 2.2.6, pandas 2.3.3, scikit-learn 1.7.2.

| Item | Measured | Basis |
|---|---|---|
| Feature build | 0.011 s per delivery day | 3.95 s for 390 days, 2.16 s for 200 days |
| Feature build, full range | about 24 s | 2,209 days, linear in days |
| Ridge, four alphas, one target, 4,799 rows | 0.0098 s | measured |
| Net fit, single task | 0.748 s | measured, 200 epochs, 32 and 16 hidden, batch 256 |
| Net fit, multi task | 0.760 s | measured, same budget |
| Boosting fit, one target | 1.36 s | measured, 400 iterations |

One information cell is 24 s of feature building, about 1 s of ridge over the two arms and three
targets, and forty net fits at 0.75 s, which is 30 s. That is 56 seconds per cell, 6.5 minutes for
seven, and 6.8 minutes with the scoring step at 2.4 seconds per cell.

The whole grid therefore runs in a single CPU session of under ten minutes. No GPU is needed and the
Kaggle plan collapses to one notebook. Memory is not a constraint: the largest array is 34,871 rows by
39 columns for the long-window ridge arm.

## 7. Empty result tables

`tables/` carries seven CSVs with their final headers and a README: cells, displacement, pairs, costs,
accuracy, at-risk and the append-only log. The log records a checksum of the feature matrix each cell
was built from, so a silent rebuild cannot pass unnoticed.

## 8. What is not done, and why

No cell was scored, by instruction. The refits were not run beyond one hour per cell, so the fit
timings above are per-fit measurements extrapolated by the archive's own counts of fits per cell (two
ridge arms, three targets, ten seeds, three single-task nets and one multi-task net per seed), not a
timed full cell. The quarter-hourly cell's inputs were not exercised. The 12Z values have no
independent check. And the archive records no timings of its own, so nothing here is corroborated by
the archive's history.
