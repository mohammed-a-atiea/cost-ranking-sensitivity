# Revised contribution and section outline

Working title: **The resolution of a settlement-cost ranking: how evaluation choices move a league
table that cannot separate its entries**

## The contribution, in one sentence

Across a pre-registered grid of thirty-four evaluation protocols on a national day-ahead benchmark,
the choices that never touch the forecasts are arithmetically determined by the settlement identity
and move the ranking by exactly the amount the identity predicts, the information set moves the cost
ranking by up to sixty per cent of pairs while leaving the error ranking untouched, and the interval
on any pairwise cost difference, a median of 125 million euro, is larger than the entire spread
across the six schedules, 73 million, so the rankings that the protocol-sensitivity literature argues
about separate nothing until the record is five to thirteen years long.

Two claims carry the paper: sensitivity is arithmetic on the settlement side and empirical only on
the information side, and even the empirical part is dominated by a resolution that no published
benchmark in this literature states.

## What the paper must report as failed

The registration is public at commit cfba036, so all four predictions are reported whatever they
came to. Three of them did not survive.

| Registered | Outcome |
|---|---|
| H1, exactness of the 27 non-information cells | **supported**: worst relative deviation 4.0e-16 across the eleven cost cells, structural zeros exact in all sixteen remaining cells |
| H2, resolvability, containment above 0.5 with a cluster interval excluding it | **not supported**: 19 of 33 flips below the median, containment 0.576, interval [0.480, 0.778], Spearman -0.142 against a registered -0.3 |
| Secondary ordering on the accuracy ranking, information above window above metric | **falsified**: information 0.000, window 0.067, metric 0.000, resampling 0.000, the reverse of the prediction |
| H3, metric-induced flips concentrated in the persistence rows | **not estimable**: no metric cell produced a flip, because nMAE, MASE and pinball at 0.5 are monotone transforms of MAE over a fixed hour set and MAE and RMSE agree on these six schedules |

The paper states in the introduction that one of its three propositions failed its own test and that
the finding which replaced it was not pre-registered. That is the honest position and it is also the
stronger paper, because a reader who sees the failures will believe the zeros.

## Section outline

**1. Introduction.** A ranking is a decision aid; the 2026 literature shows rankings move with the
protocol; that literature measures the movement after the fact. Two questions follow: which choices
can move a decision-cost ranking, and how large a record does a ranking need before the movement is
measurable at all. Preview the three results, including the failure.

**2. The identity, and what it settles without an experiment.** The settlement identity as the
benchmark computes it; the pairwise difference as the error-spread inner product; Proposition 1
(channel and structural zeros) and Proposition 2 (determinability: every axis that leaves the
forecasts alone is closed-form). State plainly that this makes a large part of the 2026
protocol-sensitivity literature arithmetic, and cite the three papers whose grids are mostly of that
kind.

**3. Registration and design.** The frozen document and its commit; the thirty-four cells; the seven
information cells and the publication-lag constraint that redrew them; the refit of the base protocol
as an implementation control, which reproduced the archive exactly; the power calculation, including
what it could not detect.

**4. Result one: the exact cells are exact.** H1. The identity check per cell, the structural zeros,
the candidate-set insertion, the quarter-hourly cell (a shift identical across schedules, 10.4
million euro, and no change of order). This section is short and it is the foundation.

**5. Result two: the information set moves the cost ranking and not the error ranking.** The seven
cells: 0.600, 0.600, 0.133, 0.133, 0.133, 0.400, 0.200 on cost and 0.000 on accuracy. The gate
dominates, the vintage saturates after one run, and the newest run adds nothing at the midnight gate.
This is where the registered accuracy range failed, and the section says so.

**6. Result three: what the record can resolve.** The resolution table (below), the interval widths at
three block lengths, and the observation that no pair separates today. This is the constructive
result: it converts "the ranking is unstable" into "the ranking is unresolved, and here is how long
it would take". It also reframes the benchmark paper's own p = 0.297: not a weak signal, but a
ranking of schedules the record cannot tell apart.

**7. Why the resolvability test failed, and what that teaches.** The registered test used a median
split as a proxy for unresolved pairs; the interval widths show every pair is unresolved, so the
proxy was too coarse and the test underpowered by construction. Report the failure as a design error
in the statistic, not as evidence against the mechanism, and say which statistic should have been
registered.

**8. What this means for benchmark papers.** A reporting rule that follows from the result: report
the interval on every pairwise difference, report the record length at which the top pair would
separate, and do not report a ranking whose entries the record cannot distinguish. Apply it to the
2026 papers cited in Section 2.

**9. Limitations.** One market, one four-year record, six schedules, a constructed dual-price cell, a
single weather point, and a resolution calculation that assumes stationarity of the block-level
difference.

**10. Conclusion.** The ranking is not unstable because the protocol is arbitrary; it is unresolved
because the record is short relative to the size of the differences. Evaluation choices that act on
the settlement side are not choices at all, they are arithmetic, and the choices that act on the
forecasts are the only ones worth an experiment.

## The resolution table

Record length computed as T* = T0 (W / |D|)^2 from the measured interval width W at 168-hour blocks
and the measured difference D, with T0 = 9,361 hours.

| pair | base difference (Meur) | interval width (Meur) | record needed (hours) | years |
|---|---|---|---|---|
| Persistence frozen vs Single-task net | -73.1 | 162.4 | 46,213 | 5.3 |
| Persistence frozen vs Multi-task net | -63.4 | 149.1 | 51,862 | 5.9 |
| Persistence frozen vs Ridge no weather | -60.6 | 212.2 | 114,883 | 13.1 |
| Persistence frozen vs Ridge with weather | -57.0 | 130.4 | 48,992 | 5.6 |
| Persistence same-hour vs Persistence frozen | +43.4 | 87.0 | 37,526 | 4.3 |
| Persistence same-hour vs Single-task net | -29.7 | 150.6 | 241,512 | 27.6 |
| Persistence same-hour vs Multi-task net | -19.9 | 135.6 | 434,422 | 49.6 |
| Persistence same-hour vs Ridge no weather | -17.1 | 214.3 | 1,464,811 | 167.2 |
| Ridge with weather vs Single-task net | -16.1 | 44.1 | 70,338 | 8.0 |
| Persistence same-hour vs Ridge with weather | -13.6 | 121.1 | 745,348 | 85.1 |
| Ridge no weather vs Single-task net | -12.5 | 90.7 | 490,777 | 56.0 |
| Single-task net vs Multi-task net | +9.8 | 21.2 | 44,103 | 5.0 |
| Ridge with weather vs Multi-task net | -6.3 | 29.7 | 205,968 | 23.5 |
| Ridge with weather vs Ridge no weather | -3.6 | 125.1 | 11,585,980 | 1322.6 |
| Ridge no weather vs Multi-task net | -2.8 | 106.9 | 13,890,716 | 1585.7 |

## What is still missing before this is a paper

The dual-price cell is a construction, not an observation, and must be labelled as one wherever it
appears. The resolution calculation assumes the block-level difference is stationary; the three block
lengths give widths within eight per cent of each other, which supports the assumption but does not
prove it. And the paper needs one external benchmark where the same resolution arithmetic is applied,
or a reviewer will say the result is a property of this record; the published per-series scores of a
public leaderboard are enough for that, and the computation is the same.
