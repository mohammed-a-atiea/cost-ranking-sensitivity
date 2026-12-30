# Protocol sensitivity of a decision-cost forecast ranking: the theory

Working note, version 1.0, 30 December 2026. Companion to the pre-registration in
`preregistration-v1.0.md`. No results appear in either document.

## 1. Setting and notation

Hours are indexed by h over the test block H0, 9,361 hourly observations from 1 October 2025 to
25 October 2026 (UTC). Write a_h for realised net load, q_h(m) for the schedule produced by model m,
and e_h(m) = a_h - q_h(m) for its error, with a positive error meaning the schedule is short. P_h is
the realised Belgian day-ahead price, averaged from the quarter-hourly market time unit to the hour;
I_h is the realised Elia imbalance price; s_h = I_h - P_h is the day-ahead to imbalance spread.

The settlement arithmetic below is the arithmetic of the archive at tag v27, in
`code/settlement_full.py` and `code/spread_regimes.py`, not a stylised version of it. For a schedule q,

    DA(m)  = 10^-6 * sum_h q_h(m) * P_h
    IMB(m) = 10^-6 * sum_h (a_h - q_h(m)) * I_h
    TOT(m) = DA(m) + IMB(m)

with TOT in million euro. Substituting q = a - e and collecting terms gives the identity the archive
uses in its own docstring:

    TOT(m) = 10^-6 * [ sum_h a_h * P_h + sum_h e_h(m) * s_h ]
           = K + 10^-6 * <e(m), s>                                        (1)

where K = 10^-6 * sum_h a_h * P_h does not depend on the schedule and <.,.> is the unnormalised inner
product over H0. Equation (1) is exact, not an approximation: the day-ahead term and the imbalance
term are the two halves of one rearrangement.

## 2. The pairwise difference

Subtracting (1) for two schedules,

    TOT(m') - TOT(m) = 10^-6 * <e(m') - e(m), s>                          (2)

so m' is the cheaper schedule if and only if <e(m') - e(m), s> is negative. Everything a forecaster
can influence is in that inner product. Splitting the error into a bias and a demeaned part over the
hours of a cell, e_h = b + eps_h with mean(eps) = 0 over H_c,

    <e(m') - e(m), s> = (b' - b) * sum_{h in H_c} s_h + <eps(m') - eps(m), s>   (3)

which is the decomposition the archive reports in its regime table: a bias channel that scales with
the sum of the spread over the cell, and a covariance channel that does not.

## 3. Cells and two rankings

A protocol cell is a tuple c = (H_c, s_c, R_c, sigma_c, M_c): the hours scored, the spread applied,
the settlement rule that maps (a, q, prices) to a cost, the error summary used to report accuracy, and
the candidate set. Each cell induces two orders on its candidate set:

- pi^C_c, the cost ranking, the order of the cell's settlement cost;
- pi^E_c, the accuracy ranking, the order of the cell's error summary.

The base cell c0 scores all 9,361 hours at the realised single imbalance price, uses RMSE of net-load
error as the error summary, and ranks the six pre-declared schedules. Two schedules keep the operator
reference outside the ranked set and one keeps the boosting row outside it, exactly as the archive
does; the ranked set at the base cell is therefore six, and the candidate-set axis expands it to seven
and eight.

Displacement of a cell is the fraction of unordered pairs whose relative order differs from the base
cell, reported separately for pi^C and pi^E. A pair is *at risk* at the base cell if its block-bootstrap
interval for the difference in (2) straddles zero.

## 4. Propositions

**Proposition 1 (channel).** The cost of a schedule depends on its forecast only through <e, s> over
H_c. Hence a protocol change that leaves (e, s, H) fixed cannot change pi^C, whatever it does to the
reported error; and a protocol change that leaves (e, H) fixed cannot change pi^E, whatever it does to
the settlement rule. Both are structural zeros, not empirical findings.

*Proof.* Immediate from (1) and (2). The first sentence is (1). For the second, pi^E is a function of
the error vectors over H_c only, and a change of settlement rule leaves both unchanged.

**Proposition 2 (determinability).** If an axis acts on (s, H, sigma, M) and not on e, then every
cell's cost vector and accuracy vector are functions of the base cell's saved predictions alone, and
its displacement is computable in closed form without refitting any model. Consequently the only cells
whose displacement is not determined in advance are those that change the forecasts, which in this
design are the information cut-off and the weather vintage.

*Proof.* e is held fixed by hypothesis. The settlement rule and the spread are arithmetic on (a, q,
prices); the hour set is a selection; the error summary is a function of e over H_c; the candidate set
is an insertion. None of these requires a new forecast. Apply (1) to each.

Proposition 2 is the load-bearing claim of the paper. It says that a large part of what the recent
literature measures as "protocol sensitivity" is arithmetic on a fixed set of forecasts and could have
been stated before the grid was run. It also says where the genuinely empirical question sits.

**Proposition 3 (resolvability, and the metric case).** A pair flips under a perturbation delta if and
only if its base difference and its perturbed difference have opposite signs, which requires
|Delta_0| < |delta|. Displacement is therefore governed by the resolvability of the pairwise
differences, not by the identity of the axis: an axis matters for a pair exactly when it moves an
unresolved difference across zero. Two consequences follow. The number of flips rises with the number
of at-risk pairs, which is why expanding the candidate set raises the flip rate in published work. And
a change of error summary alone cannot touch pi^C, so metric-induced flips are confined to pairs whose
error distributions differ in tail weight, which in this candidate set means the persistence rows
against the smooth learners.

*Proof.* The first sentence is the definition of a sign change. The candidate-set consequence follows
because adding a row adds pairs without changing the existing differences, by (2). The metric
consequence follows from Proposition 1, second clause.

## 5. What each axis is predicted to do

The predictions below are drawn from (1) to (3), not from intuition. "Exact" means the displacement is
an algebraic consequence, either zero or computable from the base cell; "empirical" means it requires
a refit. The ordinal position is predicted only where a comparison is meaningful: the exact axes are
not ordered against the empirical ones, because their displacement is determined, not estimated.

| Axis | Changes | Predicted cost displacement | Predicted accuracy displacement | Basis in the identity | What would make it fail |
|---|---|---|---|---|---|
| Settlement rule: dual price | s | exact, computed | zero | (1); s enters only through <e,s>, the error vector is untouched | if the constructed dual price never opposes the single price on the hours where a pair's difference is concentrated, the axis is inert and the prediction of a non-zero displacement fails |
| Settlement rule: day-ahead only | R_c | exact, computed | zero | (1) with s replaced by -P | if P and s are close to uncorrelated, the day-ahead term dominates and the axis is inert |
| Settlement rule: quarter-hourly, flat allocation | R_c | exact, computed | zero | the schedule cancels within the hour, as the archive shows | if a schedule were shaped within the hour, the cancellation fails; this design does not shape it |
| Extreme hours: drop top 1 and 5 per cent of abs(s) | H | exact, computed | computed | (3); removing hours removes mass from the covariance channel | if the top 1 per cent of abs(s) carries a negligible share of sum e*s for every pair, the axis is inert |
| Extreme hours: winsorise abs(s) at 1/99 | H | exact, computed | computed | (3) | as above |
| Extreme hours: ramp-only, calm-only | H | exact, computed | computed | (3), with the cell restricted to the quintile | if the cost per MWh of error is equal in the two regimes for the pairs in question |
| Price regime: negative and positive months | H | exact, computed | computed | (3); the bias channel changes sign with sum s | if the monthly sign classification does not change the sign of any pairwise difference |
| Price regime: spread terciles | H | exact, computed | computed | (3) | if the terciles are too thin to change any sign |
| Test window: four quarters, rolling 90 and 30 day | H | exact, computed | computed | (3); a shorter H shrinks both channels and raises noise | if within-quarter differences are large relative to the perturbation, in which case displacement is near zero and the window is not decision-relevant |
| Error summary: MAE, nMAE, MASE, pinball 0.5 | sigma | zero | computed | Proposition 1, second clause | if the metric axis shows any cost displacement at all, Proposition 1 is false or the code changes something else |
| Unit of analysis: mean of per-target RMSE | sigma | zero | computed | the schedule is unchanged, so (1) is unchanged | if the per-target ranking coincides with the net-load ranking, the axis is inert |
| Candidate set: add the operator, add boosting | M | exact: pairwise order among the original six preserved | exact: same | (2) is unchanged for existing pairs | only a code error can break this; it is a check, not a hypothesis |
| Resampling: blocks of 24 and 336 hours | none | null, below 0.05 | null, below 0.05 | nothing in (1) moves | if the null exceeds 0.05, the intervals are too wide to support any claim and the study reports that instead |
| Information gate: midnight on the base run, midnight on the newest run, and a day early | e | empirical, predicted in [0.2, 0.6] | empirical, predicted in [0.1, 0.5] | Proposition 3; the perturbation must exceed the base resolution to flip a pair | if the displacement is at or below the base at-risk share, the information set is not decision-relevant at this resolution |
| Weather vintage at a fixed gate: one run older, two runs older | e | empirical, predicted in [0.1, 0.4] | empirical, predicted in [0.05, 0.3] | Proposition 3 | as above |
| Gate crossed with vintage | e | empirical, predicted in [0.2, 0.6] | empirical, predicted in [0.1, 0.5] | Proposition 3 | as above |

One constraint shapes the information rows and is worth stating because it is easy to get wrong. A
weather run exists only after it is published, and the 12Z run of D-1 is published at about 18:00 UTC,
after the 12:00 local gate. A cell that read it at that gate would use a forecast that did not exist
when the schedule had to be committed, and the comparison would be meaningless. Every information cell
in the grid therefore reads a run published at least four hours before its gate, which is why the
vintage is varied by reading older runs at a fixed gate rather than newer ones.

The ordinal prediction that survives the derivation is confined to the accuracy ranking, where all
axes move something: information cut-off and vintage above test window above error summary above
resampling. The earlier and looser claim, that settlement choices displace more than extreme-hour
choices and those more than metrics, is not retained as a hypothesis, because Proposition 1 makes the
metric term a structural zero for the cost ranking and the comparison is then undefined. It is
reported here as a correction to the sketch that preceded this note.

## 6. What the paper claims

If Propositions 1 to 3 hold on the grid, the paper's claim is that the sensitivity of a decision-cost
ranking to an evaluation choice is not a property of the choice. It is a property of the pair of
schedules being compared and of whether their difference is resolved. The choice matters exactly when
it moves an unresolved difference across zero, and for every choice that acts on the settlement side
rather than on the forecasts, that can be determined before any cell is run. The empirical content of
a protocol-sensitivity study is then confined to the information set, which is where a forecaster's
decisions live.
