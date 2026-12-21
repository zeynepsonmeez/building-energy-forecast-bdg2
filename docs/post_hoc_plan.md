# Post-hoc Analysis Plan

**Written before any of these analyses were run (see this file's commit date).** The final models and their single
test-period evaluation (`reports/tables/05_test_results.md`) are frozen. The analyses below respond to an external
review of the results. They are fixed in advance so that what gets reported does not depend on what the results
turn out to be: **every analysis listed here will be reported, whatever its outcome.**

Three groups:

- **A — Reporting on saved predictions.** No model is refitted; the saved test predictions are scored or broken
  down differently. Labelled *post-hoc* in all write-ups.
- **B — Validation-only experiments.** Run on 2017 H1 only, never on the test period. Results are reported as
  "shown on validation, not tested", and do not change the final model.
- **C — Out of scope.** Listed as future work.

## A. Reporting on saved test predictions (post-hoc)

| ID | Analysis | Definition |
|---|---|---|
| A1 | Headline against both naive baselines | Paired building-bootstrap 95 % CIs of the MAE, RMSE and median per-building CV(RMSE) improvement of the Random Forest (with history) over the *same-hour-yesterday* naive, alongside the existing comparison with the seasonal naive. |
| A2 | Site-level cluster bootstrap | Resample the 14 sites (with all their buildings) instead of buildings; 1,000 replicates; the same paired improvements as A1. Reported next to the building-level intervals. |
| A3 | Cleaning sensitivity | Share of test-period target hours removed by cleaning, by rule. Re-score all models against the **raw** reading (`kwh_raw`) on every hour where it exists, so removed zero runs and frozen readings count as real consumption. |
| A4 | Scale-free error (MASE) | Per building: model MAE ÷ in-sample MAE of the seasonal naive (same hour last week) over 2016 + 2017 H1. Report the median over buildings for every model. |
| A5 | Error breakdown by site | Relative error by site, added to the existing breakdowns by type, hour and day. |
| A6 | Documentation | Reason for 191 of 200 buildings in the test; a limitations section in the README; wording: "best among the models tried", "no sign of overfitting to validation"; ASHRAE Guideline 14 noted as a calibration standard used here as a reference. |

## Forecast issue time (correctness check)

**Definition to check:** forecasts for every hour of day D are issued at 00:00 of day D (end of day D−1). A
timestamp marks the *start* of its hour, so the reading at hour h of D−1 is complete at h+1 of D−1 ≤ 00:00 of D.

**Check:** a test asserting that every past-consumption input of a target hour comes from an hour that ends no later
than 00:00 of the target's day. **If the check fails,** the features are corrected, all results are regenerated, and
both the old and new results are kept and documented. If it passes, only the wording changes ("each evening" →
"at midnight").

## B. Validation-only experiments (train 2016, score 2017 H1)

All use the Random Forest with history features and the already-tuned settings unless stated. Variants are fixed
here; no others will be tried.

| ID | Experiment | Variants | Decision rule (fixed in advance) |
|---|---|---|---|
| B1 | Profile naive baseline | Mean of the same weekday and hour over the previous 4 weeks (lags 168, 336, 504, 672 h, from raw readings) | Reported as an extra baseline; no decision depends on it. |
| B2 | Gradient boosting | `HistGradientBoostingRegressor` on the history features, log target, one fixed setting: learning_rate 0.1, max_leaf_nodes 31, max_iter 300, min_samples_leaf 20, seed 42 | If its validation MAE is ≥ 5 % below the Random Forest's, report boosting as a likely improvement for future work; otherwise report that the conclusion does not depend on the model family. |
| B3 | Holiday feature | Two flags from the `holidays` package by site country (from the timezone): `is_holiday` and `day_after_holiday`, added to the history features | If validation MAE improves by ≥ 2 % **and** error on holiday days falls, report as promising. Caveat stated in all cases: the validation period's holidays (e.g. Memorial Day) differ from the test period's worst days (Thanksgiving week), so the evidence is partial. |
| B4 | Log retransformation bias | Smearing factor = Σ actual ÷ Σ predicted of the 2016-trained model on 2017 H1; multiply the saved test predictions by it | Reported as a post-hoc sensitivity analysis (bias, MAE, RMSE before and after). The decision to look at this was made after seeing the test bias, so it does not replace the main result. |

## C. Out of scope (future work)

Probabilistic / quantile forecasts; per-building models; gradient boosting as the main model; a CI badge (the tests
need the licensed data, which is not in the repository).

## Changes after the first run

- **A3 corrected.** The raw-reading scores first included the raw readings of 6 of the 9 buildings that have no valid
  cleaned reading in the test period, so they were computed on a different building set from the main results. They
  are now restricted to the same 191 buildings. The conclusion is unchanged (the gap to the yesterday naive narrows on
  MAE but holds on RMSE and median per-building error); the numbers moved in the model's favour.
- **A7 added (not pre-registered).** Monthly MAE and median per-building error against both naives, to back the
  statement that the model leads in every test month. Reported as an addition, not as part of the plan.
