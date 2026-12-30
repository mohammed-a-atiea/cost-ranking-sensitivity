# Pre-registration: protocol sensitivity of a decision-cost forecast ranking

This repository is the frozen pre-registration for a paper that has not been run. It is deposited
here, as a public timestamped commit, before any protocol cell of the grid is scored. The commit date
is the freeze; the paper will cite this commit.

**Author.** Mohammed A. Atiea, Suez University.
**Date.** 30 December 2026.
**Status.** Frozen. No protocol cell has been scored. No result, no ranking and no grid number appears
in this repository.

## What the paper asks

A ranking of forecasting models is produced by an evaluation protocol, and a 2026 literature shows
that the ranking moves when the protocol moves. That literature measures the movement after the grid
has been run. This paper asks whether the movement can be determined in advance for a ranking scored
by market settlement cost, and which evaluation choices are left as genuinely empirical.

The answer is derived from the settlement identity that the benchmark already uses: total cost is a
schedule-invariant term plus the inner product of the forecast error with the realised day-ahead to
imbalance spread. Three propositions follow, stated and proved in `theory-v1.0.md`. The grid of 34
cells beside the base tests them.

## What was done before this commit

- The base cell was re-scored once, as a smoke test, to confirm that the scoring path runs and to
  measure its cost. Only elapsed time, row counts and a checksum were read; no ranking was inspected.
  The log is `smoke-test-log.md`.
- The weather runs the information cells need were retrieved and are recorded in the two provenance
  files.
- The boosting row that one cell needs was generated once from the benchmark's own recipe and fixed.
- The feature builder was checked against the benchmark's own feature file at the base settings.
- The refit script was dry-run on a single delivery hour per cell. It computes no score.

`prep-log.md` records all of it.

## Files

| File | What it is |
|---|---|
| `PREREGISTRATION.md` | the registration: hypotheses, grid, measures, statistics, power, decision rules, falsification conditions, deviations policy |
| `theory-v1.0.md` | the formal derivation and the predicted effect of every axis |
| `grid-v1.1.csv` | the grid, one row per cell, machine-readable |
| `build_features_at.py` | the benchmark's feature builder, parameterised by gate and weather run |
| `refit_cell.py` | refits one information cell and writes predictions; computes no score |
| `gen_boosting_row.py` | generates the boosting row that one cell needs |
| `prep-log.md` | retrieval, validation, timings and the refit budget |
| `smoke-test-log.md` | the single base-cell smoke test |
| `nwp12_provenance.jsonl`, `nwp00_provenance.jsonl` | what the weather service returned, one line per request |

## Provenance of the data

The measurements, prices and forecasts are those of the open day-ahead benchmark for the Belgian
system, https://github.com/mohammed-a-atiea/elia-day-ahead-benchmark, at tag v27 (commit 5ac89ce). The
scripts read that archive from the path in the `BENCH` environment variable, defaulting to a local
clone. The two provenance files record requests to the Open-Meteo single-runs service for the weather
runs the information cells need; the 00Z retrieval reproduces the benchmark's own weather series
exactly, which is the check that the route returns what the benchmark used.

## What this repository is not

It is not the paper, and it contains no result. The predictions, the displacement tables and the
analysis will be added only after the grid has run, and any deviation from this registration will be
recorded in a dated deviations file rather than by editing the registered text.
