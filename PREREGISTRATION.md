# Pre-registration: is the protocol sensitivity of a decision-cost forecast ranking predictable in advance?

**Author.** Mohammed A. Atiea, Suez University.
**Version.** 1.1, 30 December 2026.
**Timestamp.** Pending. The document is deposited with a third-party timestamp before the first
protocol cell is scored, and the deposit date is the freeze.
**Status.** Study registration. No results appear in this document. The only cell executed before
this version is the smoke test described in Section 11, which reports timing and row counts and no
score.
**Revision history.** 1.0 to 1.1, before any deposit. The information cells were redrawn because the
12Z run of D-1 is published at about 18:00 UTC, after the benchmark's gate, so it is not gate-feasible
there; the seven cells now cross three gates with three run ages, each reading a run published at
least four hours before its gate. The window cells were corrected to four 90-day and thirteen 30-day
windows. The boosting row was moved to preparation, because the archive saves its settlement totals
and not its forecasts.
**Instrument.** The open day-ahead benchmark for the Belgian system, repository
https://github.com/mohammed-a-atiea/elia-day-ahead-benchmark, tag v27 (commit 5ac89ce). The study
scores that benchmark; it does not modify it.

## 1. Summary

Comparative evaluations of forecasting models end in a ranking, and a 2026 literature shows that the
ranking moves when the evaluation protocol moves. That literature measures the movement after the
grid has been run. This study asks a prior question: for a ranking scored by market settlement cost,
can the movement be determined before the grid is run, and if so, which choices are left as genuinely
empirical? The answer follows from an identity that the benchmark already uses. Total settlement cost
decomposes into a term common to every schedule and a term that prices the forecast error against the
realised day-ahead to imbalance spread, so the difference between two schedules is the inner product
of their error difference with the spread. Every protocol choice that acts on the settlement side,
the hour set, the error summary or the candidate set leaves the forecasts untouched, and its effect is
therefore arithmetic on saved predictions. Only choices that change the forecasts, which here means
the information cut-off and the weather vintage, require an experiment. The study tests this claim on
a grid of 34 protocol cells beside the base cell, and states in advance what each axis will do.

## 2. What is already published, and what this study adds

The sensitivity of rankings to protocol choices is established. Monahan and da Silva formalise
protocol-induced ranking uncertainty, define a Protocol Sensitivity Score and compare between-protocol
displacement against a full-refit within-protocol null on daily PM10 at 790 stations (arXiv:2609.26288,
August 2026). Kendiukhov measures pairwise reversal rates across four protocol axes in gene regulatory
network benchmarking with a permutation null and a decomposition into base-rate and discrimination
effects (arXiv:2603.03493, March 2026). In energy forecasting, Li et al. report that nine evaluation
choices move a load-forecasting ranking by 1 to 36 per cent across 300 buildings (SSRN 7434302,
September 2026); Kim et al. evaluate renewable bidding forecasts under explicit settlement rules with a
Shapley decomposition of decision regret (SSRN 7601149, October 2026); and Islam and Shihavuddin show
that seven evaluation choices change a power-system detection result with the model families fixed
(arXiv:2608.15617, August 2026). Leaderboard resolution has been quantified by Sikder and Pillutla
(arXiv:2611.31619, November 2026).

Three protocol cells of this benchmark are already published in the benchmark paper itself: the rank
correlation between accuracy and cost moves from -0.543 over six schedules to -0.643 when the operator
row is added as a seventh; it changes sign between negative-spread and positive-spread months; and it
is unchanged under quarter-hourly settlement. Those three are prior evidence, declared here, and no
cell beyond them has been scored for this study.

What is not published, as far as the searches of 30 December 2026 found, is a claim that the
displacement of an axis can be determined before the grid is run, or a statement of which evaluation
choices are decision-relevant in advance. Every study cited above measures displacement after the
fact. This study predicts it, and separates the part of the grid that is arithmetic from the part that
is an experiment.

## 3. Claim and propositions

The theory is stated formally in the companion note `theory-v1.0.md`, with proofs. In brief:

P1. The settlement cost of a schedule depends on its forecast only through the inner product of its
error with the realised spread over the hours scored. A protocol change that leaves the error vectors,
the spread and the hour set fixed cannot change the cost ranking; a change that leaves the errors and
the hours fixed cannot change the accuracy ranking. These are structural zeros.

P2. Every axis that acts on the settlement rule, the hour set, the error summary or the candidate set
leaves the forecasts untouched, so its displacement is computable in closed form from the base cell's
saved predictions, with no refitting. The only axes that require refitting are the information cut-off
and the weather vintage.

P3. A pair of schedules changes order under a perturbation if and only if the perturbation exceeds the
pair's base difference and reverses its sign. Displacement is therefore governed by the resolvability
of pairwise differences, not by the identity of the axis. Consequently a change of error summary alone
cannot reorder the cost ranking, and metric-induced flips in the accuracy ranking are confined to pairs
whose error distributions differ in tail weight.

## 4. Hypotheses

H1 (exactness). For the 27 cells that do not change the forecasts, the observed displacement equals
the value computed from the base cell to numerical tolerance, and every structural zero in P1 is
exactly zero.

H2 (resolvability). For the seven cells that change the forecasts, the pairs that change order are
those whose base difference is small relative to the perturbation: the flipped pairs lie
predominantly below the median of the base absolute difference, and the rank correlation between the
base absolute difference and the flip indicator is negative.

H3 (the metric case). Metric-induced flips in the accuracy ranking involve the persistence rows
disproportionately, and rarely occur between two weather-driven learners.

H4 (the null). Cells that differ only in the resampling block length show displacement below 0.05 in
both rankings, which fixes the resolution below which no claim is made.

## 5. Data

Hours: 9,361 hourly observations, 1 October 2025 to 25 October 2026, UTC, the test block of the
benchmark. Prices: realised Belgian day-ahead auction prices, hourly mean of the quarter-hourly market
time unit, from the ENTSO-E transparency platform export carried in the archive; realised Elia
imbalance prices from the Elia open data extract. Measurements and forecasts: the archive's assembled
hourly file and saved prediction files. Quarter-hourly actuals and prices for the quarter-hourly cell
are the archive's own extracts.

No data are re-downloaded for the 27 cells that do not change the forecasts. The weather runs for the seven information cells were retrieved from the Open-Meteo single-runs
service before this document was frozen: the 00Z and 12Z run of every day the cells need, each
carrying the ten archived variables over 120 hours. The retrieval is recorded in a preparation log
with the service's response for every request, and the 00Z retrieval reproduces the archive's own
weather series exactly on six sampled run dates, which is the check that the retrieval route returns
what the benchmark used. If a cell's run is missing or incomplete at the time it is built, that cell
is dropped and the omission is recorded as a deviation under Section 12, with the rest of the grid
unaffected.

## 6. Design: the grid

Thirty-four cells plus the base. Cell identifiers are fixed and used in the analysis log.

| Cell | Axis | Level | Changes | Refit |
|---|---|---|---|---|
| B0 | base | 12:00 D-1 cut-off, 00Z vintage, single imbalance price, RMSE, full block, all hours, six schedules | none | no |
| S1 | settlement rule | dual-price counterfactual built from the sign of the Belgian system imbalance | spread | no |
| S2 | settlement rule | day-ahead only, no imbalance term | settlement functional | no |
| S3 | settlement rule | quarter-hourly settlement, hourly schedule held flat within the hour | resolution | no |
| X1 | extreme hours | drop the top 1 per cent of absolute spread | hour set | no |
| X2 | extreme hours | drop the top 5 per cent of absolute spread | hour set | no |
| X3 | extreme hours | winsorise the spread at the 1st and 99th percentile | spread | no |
| X4 | extreme hours | ramp hours only, top quintile of absolute hourly change in realised net load | hour set | no |
| X5 | extreme hours | calm hours only, the remaining four quintiles | hour set | no |
| R1 | price regime | months with negative mean spread | hour set | no |
| R2 | price regime | months with positive mean spread | hour set | no |
| R3 | price regime | hours in the top tercile of the spread | hour set | no |
| R4 | price regime | hours in the bottom tercile of the spread | hour set | no |
| W1 to W4 | test window | the four calendar quarters of the block, one cell each | hour set | no |
| W5 | test window | mean over four non-overlapping 90-day windows | hour set | no |
| W6 | test window | mean over thirteen non-overlapping 30-day windows | hour set | no |
| M1 | error summary | MAE | error summary | no |
| M2 | error summary | nMAE, divided by mean realised net load | error summary | no |
| M3 | error summary | MASE against seasonal naive at lag 24 | error summary | no |
| M4 | error summary | pinball loss at the 0.5 quantile | error summary | no |
| U1 | unit of analysis | accuracy ranked by the mean of the three per-target RMSEs rather than net-load RMSE | error summary | no |
| K1 | candidate set | add the operator reference as a seventh ranked row | candidate set | no |
| K2 | candidate set | add the boosting row as a seventh ranked row | candidate set | no |
| N1 | resampling | block length 24 hours | nothing | no |
| N2 | resampling | block length 336 hours | nothing | no |
| G1 | information cut-off | 00:00 D, 00Z of D-1, the gate twelve hours later on the same run | errors | yes |
| G2 | information cut-off | 00:00 D, 12Z of D-1, the gate later and the newest run | errors | yes |
| G3 | information cut-off | 12:00 D-2, 00Z of D-2, the gate a day early | errors | yes |
| V1 | weather vintage | 12:00 D-1, 12Z of D-2, the base gate and one run older | errors | yes |
| V2 | weather vintage | 12:00 D-1, 00Z of D-2, the base gate and two runs older | errors | yes |
| GV1 | cut-off crossed with vintage | 00:00 D, 12Z of D-2 | errors | yes |
| GV3 | cut-off crossed with vintage | 12:00 D-2, 12Z of D-3 | errors | yes |

Justification for each level, in one line. The dual price is the market design that the published
literature on asymmetric settlement assumes and Belgium does not use, so it tests whether the
mechanism transfers; it is constructed, and every table that reports it says so. The day-ahead-only
cell isolates the term that is common to every schedule from the term that is not. The quarter-hourly
cell is the resolution the market now settles in. The extreme-hour cells test whether the settlement
term is carried by the spread's tail. The regime cells repeat the benchmark's published split and add
a spread tercile that does not depend on a monthly classification, which is ex post. The window cells
test whether a shorter block preserves the order. The metric cells are the four summaries in common
use in this literature. The unit-of-analysis cell tests whether the aggregation of three targets into
one schedule is itself a protocol choice. The candidate-set cells test whether an addition can reorder
what is already there. The resampling cells are the null. The cut-off and vintage cells are the only
ones that change the forecasts, and they are constrained by when a weather run is published. The 12Z
run of D-1 is issued at about 18:00 UTC, after the 12:00 local gate, so it is not available at the
gate the benchmark uses and cannot be a cell there. Every cell in this design reads a run that was
published at least four hours before its gate, which leaves three gates and three run ages: the
gate itself, twelve hours later at midnight, and a day earlier, crossed with the newest run, one run
older and two runs older. That is seven cells and it separates the gate from the vintage, which a
design that always read the newest run could not do.

Models. The six pre-declared schedules of the benchmark: same-hour persistence, persistence frozen at
the cut-off, ridge with weather, ridge without weather, the single-task network and the multi-task
network, the last two as seed means over ten initialisations. The operator reference and the boosting
row enter only through K1 and K2. No new architecture is added; the study is about the instrument.

The operator reference is saved in the archive. The boosting row's predictions are not: the archive
saves only its settlement totals. They are therefore regenerated once, before the grid, by the
archive's own script with its recorded seed and hyperparameters, and held fixed as input to every cell
thereafter. That generation is a one-off preparation and not a protocol cell, and it does not change
any other schedule's forecasts.

Ranked set. Six rows at B0, fifteen pairs. Seven rows at K1 and K2, twenty-one pairs.

## 7. Measures

Displacement of a cell, for each of the two rankings, is the fraction of unordered pairs whose relative
order differs from B0. Top-1 stability is the indicator that the cell's winner equals the base cell's
winner. The at-risk share is the fraction of pairs at B0 whose block-bootstrap interval for the cost
difference straddles zero. The base absolute difference for a pair is the absolute value of the
difference in settlement cost at B0.

## 8. Statistical methods

Intervals are paired circular moving-block bootstrap over the test hours, block length 168 hours,
2,000 replicates, seed 23, the setting the benchmark already uses for its settlement intervals; block
lengths of 24 and 336 are the sensitivity. Displacement intervals are formed by resampling the block
index and recomputing every pairwise sign, so that the dependence between pairs is preserved.

The null for H2 is the base cell's own resolvability: a pair is at risk when its interval straddles
zero, and the theory predicts that flips concentrate in that set. The test is a binomial comparison of
the containment rate against 0.5, with a cluster bootstrap over cells and a secondary Spearman
correlation between the base absolute difference and the flip indicator.

Multiplicity. H1 is a single all-cells check with no multiplicity adjustment. H2 has two statistics and
is declared supported only if both pass at the 5 per cent level; this is the pre-registered gate. H3
and H4 are secondary and reported with intervals, without a significance claim.

Exactness tolerance for H1 is a relative deviation of 1e-9 between the observed and the computed cost
vector, which allows for floating-point summation order and nothing else.

## 9. Power

The unit of inference for H2 is the pair-cell. Seven information cells at fifteen pairs give 105
pair-cells. Against a null containment rate of 0.50, a two-sided test at 5 per cent with 80 per cent
power detects a containment rate of 0.65; 0.62 would need 133 pair-cells, which this design does not
have. The design therefore has power to detect a strong resolvability effect and not a weak one, and
the paper reports the interval rather than a verdict if the estimate falls between 0.55 and 0.65.

Because pair-cells within a cell are not independent, the effective sample is smaller than 105. The
cluster bootstrap over seven cells gives the honest interval; a design-effect of two halves the
effective sample and raises the detectable containment rate to about 0.71. This is stated in advance
so that a null result cannot be reinterpreted afterwards.

For the cost comparison, the minimum detectable difference over the full block is 0.374 standard
deviations of the block-level cost difference, computed from 56 blocks of 168 hours at 80 per cent
power and 5 per cent two-sided. A pair whose difference is smaller than that is not resolvable at this
block length, and the paper does not claim that such a pair is ordered.

## 10. Decision rules and falsification

H1 is supported if all 27 cells match their computed displacement within tolerance and all structural
zeros are exactly zero. If any structural zero is non-zero, or any cell deviates, the study reports
the deviation and stops: either the implementation or Proposition 1 is wrong, and no further
hypothesis is tested until that is resolved.

H2 is supported if the containment rate exceeds 0.5 with the cluster interval excluding it and the
Spearman correlation is negative with an interval excluding zero. H2 is falsified if the containment
rate is at or below 0.5, which would mean that flips are not governed by resolvability and P3 is
wrong.

H3 is supported if at least 60 per cent of metric-induced accuracy flips involve a persistence row and
fewer than one in five weather-driven pairs flips. H3 is falsified if metric flips are spread evenly
across the candidate set, which would mean the tail-weight mechanism in P3 is not what moves them.

H4 is supported if both resampling cells fall below 0.05 in both rankings. If either exceeds it, the
study's resolution is insufficient for any claim about small displacements, and that is the reported
result.

The paper's practical claim, that the empirical content of a protocol-sensitivity study is confined to
the information set, is falsified if the seven information cells all show displacement at or below the
base at-risk share. In that case the information set is not decision-relevant at this resolution and
the paper reports a null result about the benchmark rather than a confirmation of the theory.

## 11. What was executed before this deposit

Preparation only, and no cell was scored. Five things were done.

First, the base cell was re-scored from the saved predictions to confirm that the path runs and to
measure its wall-clock cost. Its output was written to a scratch file; only the elapsed time, the row
counts and a checksum were read. The base cell's settlement numbers are already published in the
benchmark paper, so nothing in this deposit depends on a new observation.

Second, the weather runs for the seven information cells were retrieved from the Open-Meteo
single-runs service, with the service's response recorded for every request. The retrieval route was
checked against the archive's own weather series on six run dates and reproduced it exactly.

Third, the boosting row for cell K2 was generated once with the archive's recorded hyperparameters
and seed and saved, so that K2 is an insertion of a fixed row and not a refit. Its forecasts were not
scored.

Fourth, the parameterised feature builder was checked against the archive: at the base gate and the
base run it reproduces the archive's feature file for two delivery days, to a maximum absolute
difference of 2.3e-13, which is the rounding of the archive's own CSV. At an alternative gate and run
it produces the expected change in lead time and in the weather columns.

Fifth, the refit script for the seven cells was dry-run on a single delivery hour per cell, with two
epochs and one seed, to prove that each cell executes end to end. The dry runs write to a scratch
path and compute no score.

The measured cost of one refit is 56 seconds on one core, so the seven cells are about seven minutes
in total. No result in this document depends on any of the preparation.

## 12. Deviations and analysis log

Every cell is run through one script that writes a row to an append-only log: cell identifier, UTC
timestamp, input file checksums, and whether the run was the first for that cell. Any deviation from
this document, including a dropped axis, a changed level, a corrected script or a re-run, is recorded
in a dated deviations file with its reason and its effect on the hypotheses. Cells are run in the order
of the grid table, exact cells first, information cells last, so that a failure of H1 is discovered
before any refit is spent.

## 13. Out of scope

No new forecasting model is proposed. No claim is made about another market's settlement rules, and
the dual-price cell is a construction, not an observation. No claim is made about intra-hour
forecasting: the quarter-hourly cell holds the schedule flat within the hour and therefore measures
settlement resolution and not forecast resolution. No claim is made that any schedule is better than
another; the study ranks, and asks how stably it ranks.

## 14. Data and code availability

The benchmark repository is public and carries the assembled dataset, the saved predictions, the
settlement scripts and the price extracts. The grid runner, the analysis log and the deviation file
are released with the paper. The pre-registration is deposited on OSF with a timestamp that precedes
the first cell.
