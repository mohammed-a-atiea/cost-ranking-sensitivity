# Run record

The grid was scored on 30 December 2026, after the freeze at commit cfba036. Every table below is
produced by `score_grid.py` and `stats_grid.py` from the benchmark's saved predictions at tag v27 and
the eight refits in `cells/`. Nothing was edited by hand.

| File | Contents |
|---|---|
| `tables/grid_results.csv` | one row per cell: hours, models, cost and accuracy displacement, flips, winner, top-1 stability |
| `tables/h1_exactness.csv` | the identity check per cost cell: direct settlement arithmetic against the closed-form route |
| `tables/h2_pairs.csv` | the seven information cells, pair by pair: base difference, cell difference, flip, below median |
| `tables/h2_summary.json` | the registered H2 statistics: flips, containment, cluster interval, Spearman |
| `cells/*.csv` | the refitted predictions, one file per information cell, plus the refit of the base protocol |

Headline numbers, for orientation only; the registered decision rules and the interval are in the
tables.

- The identity holds to machine precision: the worst relative difference between the direct
  settlement arithmetic and the closed-form route is 4.0e-16 across the eleven cost cells checked.
- The structural zeros hold exactly: the four metric cells, the unit-of-analysis cell, the two
  candidate-set cells and the two resampling cells all leave the cost ranking identical, and the
  three settlement cells leave the accuracy ranking identical.
- The seven information cells move the cost ranking by 0.133 to 0.600 of pairs and the accuracy
  ranking by nothing at all.
- The paired bootstrap interval on a pairwise cost difference is about 125 million euro at every
  block length tried, while the whole spread across the six schedules is 73 million euro.
