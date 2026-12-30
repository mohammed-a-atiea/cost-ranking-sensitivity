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

## The second market: Great Britain

Added after the Belgian grid was scored. The paper needed a settlement market the authors do not own,
so the same arithmetic was run on the British settlement system, with a different target, a different
currency and twice the observations per year. Everything for it is in `gb/`.

**Source.** The Elexon Balancing Mechanism Reporting Service, through the Insights Solution API
documented at https://bmrs.elexon.co.uk/api-documentation. The endpoints used are
`/balancing/settlement/system-prices/{settlementDate}` for the settlement system prices,
`/datasets/MID` for the market index price, `/datasets/DGWS` for the day-ahead wind generation
forecast and `/datasets/AGWS` for actual wind generation. The transmission operator's own published
forecasts are also available on the NESO data portal, https://www.neso.energy/data-portal/.

**Attribution.** The BMRS open data licence requires the statement

> Contains BMRS data © Elexon Limited copyright and database right 2026.

The NESO Open Data Licence requires

> Supported by National Energy SO Open Data

Both apply to the files in `gb/`. The licence texts are at
https://www.elexon.co.uk/bsc/data/balancing-mechanism-reporting-agent/copyright-licence-bmrs-data/
and https://www.neso.energy/data-portal/neso-open-licence.

**Pinned start dates.** Each series was probed for its true first date rather than assumed. Settlement
system prices: 2016-01-01 returns data, 2015-01-01 returns an empty array. Market index data:
2016-09-15 returns data, 2016-09-01 returns an empty array, and this is the binding start. Day-ahead
wind forecast: the first settlement period present is 2016-07-31. Actual wind: the first is
2016-09-14. The panel therefore runs from 2016-09-15 to 2026-12-29, 180,484 settlement periods on
3,762 settlement dates.

**Validation.** No duplicate settlement keys. The half-hourly index handles both daylight-saving
transitions: 46 periods on every spring-forward Sunday from 2017 to 2026 and 50 on every autumn
Sunday, with no other date departing from 48. Forty-three calendar dates are missing, all of them
before the price series begins. Missing values are 0.06 per cent for settlement prices, 1.25 per cent
for the index, 3.33 per cent for the day-ahead wind forecast and 3.38 per cent for actual wind, with
the forecast gaps concentrated in 2022. A further 188 periods, 0.11 per cent, are dropped because the
forecast was published at or after the period started. Nothing is imputed. The full log is in
`gb/RESULTS.md`.

**Why APX is the index.** The index is not chosen for convenience but because the alternative carries
no trades: N2EX has zero traded volume in 99.71 per cent of settlement periods against 0.12 per cent
for APX. The 443 periods in which both traded are volume-weighted, and the 866 periods in which
neither traded carry the published APX price. A referee asking how the index was selected has the
measured answer in `gb/RESULTS.md`.

**What is not committed.** The raw BMRS responses, 5,369 requests, are not in this repository;
`gb/retrieve_gb.py` regenerates them and `gb/convert_raw.py` turns them into the newline-delimited
files the panel is built from. The index price column of the panel is withheld for the reason given
in `gb/RESULTS.md`: the BMRS licence exempts third-party rights that Elexon is not authorised to
license, and the index arrives from external market index data providers. Regenerating it is one
command.
