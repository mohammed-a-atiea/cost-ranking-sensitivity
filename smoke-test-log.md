# Smoke test log: base cell re-score

Executed 30 December 2026, before the pre-registration was deposited and before any other cell was
scored. One cell only, the base cell, re-scored from the saved predictions in the archive at tag v27.

Purpose: confirm that the re-scoring path runs on the saved predictions, and measure its wall-clock
cost so the compute plan rests on a measurement rather than an estimate.

What was read from the run: elapsed time, row and column counts, the gap in the settlement identity,
and a checksum of the cost vector. No per-model score and no ranking was printed or inspected. The
cost vector was written to `scratch/base_cost_vector.csv`, which is not part of the study record.

## Measured

| Quantity | Value |
|---|---|
| Hours scored | 9,361 |
| Model rows loaded | 8 (six schedules, operator reference, perfect foresight) |
| Pairs in the bootstrap | 28 |
| Load and price join | 1.04 s |
| Score all models | under 0.01 s |
| Paired moving-block bootstrap, 168 h blocks, 2,000 replicates, 28 pairs | 0.84 s |
| Total wall clock, process start to finish | 2.37 s |
| Identity gap, sum q P + (a - q) I against sum a P + (a - q)(I - P), one schedule | 0.0 million euro |

Environment: Python 3.10.12, pandas 2.3.3, numpy 2.2.6, one core.

## What this establishes

The re-scoring path runs: the prediction files parse, the model columns resolve, the day-ahead and
imbalance price series join to the same 9,361 hours the benchmark settles, and the settlement
arithmetic reproduces the identity of equation (1) of the theory note to floating-point zero on the
schedule tested. The bootstrap cost is small enough that every cell can carry its own interval.

## Cost per cell, and the grid

A cell costs about 2.4 s including a 2,000-replicate bootstrap over 28 pairs, which is a conservative
figure for the 15-pair ranked set at the base cell. The 27 cells that do not change the forecasts
therefore cost under two minutes of compute in total, in one process, on one core. The bootstrap over
28 pairs is an upper bound because the base ranked set has six rows and fifteen pairs.

## What this does not establish

The refit cost of the seven information cells is not measured here, by design: measuring it would
score a cell before the pre-registration was frozen. It is a separate step and a separate budget, and
the compute plan for it should be built from the archive's own timings for the gate-closure refits
rather than from this run.

The quarter-hourly cell's input availability was not exercised. The archive carries the three
quarter-hourly actual series and the quarter-hourly price series, and the benchmark reports that cell,
but this run did not re-open them.
