# The Great Britain second market: results

Data: Elexon Balancing Mechanism Reporting Service (BMRS) open data, retrieved through the Insights
Solution API. Market index price from the APX provider; settlement system prices (DISEBSP); the
transmission operator's day-ahead wind forecast (DGWS); actual wind generation (AGWS).

Attribution, as the licences require:

- Contains BMRS data (c) Elexon Limited copyright and database right 2026.
- Supported by National Energy SO Open Data.

Panel: 180,484 settlement periods on 3,762 settlement dates, 2016-09-15 to 2026-12-29.

## Validation

- No duplicate (settlementDate, settlementPeriod) keys among 180,367 system-price rows.
- Daylight saving: 46 periods on every spring-forward Sunday 2017-2026, 50 on every autumn Sunday,
  48 on every other date.
- 43 missing calendar dates, all 2016-08-02 to 2016-09-13, before the price series begins.
- Missing values: system prices 117 (0.06 per cent), index 2,248 (1.25 per cent), wind forecast
  6,004 (3.33 per cent), actual wind 6,095 (3.38 per cent). Forecast gaps are concentrated in 2022
  (2,544) and in 2020 and 2021 (960 each).
- 188 periods (0.11 per cent) dropped because the day-ahead forecast was published at or after the
  period start.
- Index choice: N2EX carries zero traded volume in 99.71 per cent of settlement periods against
  0.12 per cent for APX. The index is the APX price; the 443 periods in which both traded are
  volume-weighted, and 866 periods in which neither traded carry the published APX price.

## Day-ahead to settlement spread, like-for-like window 2025-09-30 to 2026-10-25

Belgium, day-ahead minus imbalance, 9,384 hours: mean absolute spread 37.92 EUR/MWh, interquartile
range -19.66 to +24.83, 99th percentile 131.11, 35.7 per cent of the mean absolute day-ahead price,
no hour at exactly zero.

Great Britain, system sell price minus index, 18,770 settlement periods: mean absolute spread 19.80
GBP/MWh, interquartile range -15.42 to +16.75, 99th percentile 73.52, 19.7 per cent of the mean
absolute index price, and 10.8 per cent of periods at exactly zero.

## The cell

Wind target, test window 2025-09-30 to 2026-10-25, 17,439 settlement periods on which every schedule
and both prices are present. Cost rule: cost = sum over periods of schedule times day-ahead price plus
error times the spread, with the scheduled position taken as the negative of the wind forecast.

Mean absolute error in MW: multi-task net 1,749.8, single-task net 1,779.6, ridge with weather
1,812.8, persistence frozen 2,084.0, operator reference (NESO) 2,277.8, ridge without weather 2,685.2,
persistence same-hour 2,900.1.

Total settlement cost in million GBP, negative meaning revenue, on the common sample: ridge without
weather -15,887.0, ridge with weather -15,871.1, single-task net -15,868.1, multi-task net -15,867.9,
persistence frozen -15,866.7, persistence same-hour -15,853.8, operator reference -15,830.4.

Pairwise: 0 of 21 pairs separates at this record length. Median interval width 122.5 million against a
median absolute difference of 17.2 million. The shortest record that would separate any pair is 8.3
years; the median pair would need 46.3 years. The full table is `gb_cell_pairs.csv`.

## Gate axis

Reading the weather 24 hours earlier, at a 48-hour lead, displaces the cost of ridge regression with
weather by 15.8 million and that of the single-task network by 16.2 million. Compared seven schedules
against seven, the ordering is unchanged in the primary run. Across the three seeds the 48-hour
single-task network takes first place in one of them, a two-place displacement. Every displacement
sits inside the intervals.

## Seeds

`seeds.csv` holds the three-seed run of the two network schedules. The single-task network's total
cost ranges over 2.5 million and its mean absolute error over 19 MW; the multi-task network's ranges
over 3.1 million and 26 MW. The extremes of the table do not move across seeds; the middle moves by up
to two places.

## Files

| File | What it is |
|---|---|
| `retrieve_gb.py` | retrieval from the BMRS API, resumable, one log line per request |
| `convert_raw.py` | converts the raw responses into one newline-delimited file per series |
| `build_panel2.py` | assembles and validates the settlement-period panel |
| `cell.py` | the six-model family, the cost rule, the pairwise intervals and the gate axis |
| `gb_periods.csv` | the derived panel, one row per settlement period, index column withheld |
| `gb_cell_pairs.csv` | the 21 pairwise differences with intervals and record lengths |
| `seeds.csv` | the three-seed run of the two network schedules |
| `RESULTS.md` | this file |

## What is not in this repository

The raw BMRS responses, 5,369 requests, are not committed. `retrieve_gb.py` regenerates them and
`convert_raw.py` turns them into the four newline-delimited files the panel is built from.

The index price column of the panel is withheld as well. The BMRS licence exempts third-party rights
that Elexon is not authorised to license, and the market index data arrives from external market index
data providers, so the index series is regenerated by the retrieval script rather than redistributed
here. Everything else in the panel, including the settlement system prices and the wind series, is
Elexon's own data and is redistributed under the licence with the attribution above.
