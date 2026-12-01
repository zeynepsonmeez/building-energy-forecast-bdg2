# Leakage Checklist

Adapted from the *model info sheet* of Kapoor & Narayanan (2023), *Leakage and the reproducibility crisis in
machine-learning-based science*, Patterns 4(9), 100804. Each leakage type is answered with the evidence that
backs it: a file, a line, a test or a result.

**Claim being evaluated.** Each evening, forecast every hour of the next day's electricity use for known
buildings. The claim is about *future hours of the same buildings*, not about unseen buildings.

## L1 — Clean separation of training and test data

| Type | Question | Answer | Evidence |
|---|---|---|---|
| L1.1 No test set | Is performance reported on data never used for fitting or choices? | Yes. 2017 H2 is held out and scored **once**, after model choice was fixed on 2017 H1. | `src/models/final_evaluation.py` (docstring); `configs/config.yaml` → `split` |
| L1.2 Pre-processing on train + test | Are imputation, scaling, encoding and cleaning thresholds fitted on training data only? | Yes. All transforms live in a scikit-learn `Pipeline`, fitted per CV fold on training rows. The spike threshold uses 2016 only. Weather gaps are forward-filled from past values only. | `src/models/train.py` → `make_ridge`, `make_forest`; `src/data/clean.py` → `spikes` (`kwh.loc[:train_end]`); `sql/02_weather_grid.sql` |
| L1.3 Feature selection on train + test | Were features or design choices made by looking at validation/test data? | No. Exploratory analysis uses 2016 only; the ablation uses 2016 → 2017 H1; the test period was never used for a choice. | `src/eda.py` → `load_train`; `src/models/ablation.py` |
| L1.4 Duplicates | Can the same record appear in training and test? | No. Each row is one building-hour; the hourly grid has no duplicate timestamps, and the time splits are disjoint. | `reports/tables/data_audit.md`; `tests/test_leakage.py::test_splits_are_disjoint_and_ordered` |

## L2 — Legitimacy of every feature

| Question | Answer | Evidence |
|---|---|---|
| Is every input known when the forecast is made (end of the previous day)? | Calendar and building features: yes. Past consumption: every lag ≥ 24 h, checked by an `assert` and by tests. Weather: **observed** weather stands in for a day-ahead weather forecast — the one exception, see "Known limitations". | `docs/features.md`; `src/features.py` (`assert lag >= horizon`); `tests/test_leakage.py` |
| Is any feature the target or derived from it at the same hour? | No. `kwh` and `kwh_raw` are never inputs. | `tests/test_leakage.py::test_features_never_include_the_target_or_same_hour_reading` |
| Could cleaning decisions leak future readings into features? | Avoided: lags use the raw reading, because the run-based cleaning rules depend on later hours. | `src/features.py` (docstring, `kwh_raw.shift`) |

## L3 — Does the test set match the claim?

| Type | Question | Answer | Evidence |
|---|---|---|---|
| L3.1 Temporal leakage | Is the test period strictly after all training data? Is tuning time-ordered? | Yes. Train 2016 < validation 2017 H1 < test 2017 H2. Tuning uses expanding-window folds over the 2016 timeline with a one-week gap (the longest lag). No shuffled k-fold. | `tests/test_leakage.py::test_splits_are_disjoint_and_ordered`; `src/models/train.py` → `time_folds` |
| L3.2 Non-independence | Are dependent samples split across train and test? | The same buildings appear in all periods, matching the claim (future hours of known buildings). Confidence intervals resample **buildings**, not hours, because hours of one building are correlated. | `src/models/final_evaluation.py` → `bootstrap` |
| L3.3 Sampling bias | Was the test set filtered in a way that makes it easier? | No. Buildings were selected on 2016 completeness only, so meters that fail later stay in (9 buildings have no valid test reading). A first spike rule that removed genuine 2017 level shifts was rejected for exactly this reason. | `src/data/prepare.py` → `select_buildings`; `src/data/clean.py` → `spikes` (docstring); `reports/findings.md` §1 |

## What uncontrolled leakage would have reported

Same Random Forest, same settings, refitted under deliberately wrong set-ups (2016 and 2017 H1 only) —
`reports/tables/08_leakage_experiment.md`, `src/models/leakage_experiment.py`:

| Set-up | Reported MAE (kWh) | Reported vs honest |
|---|---|---|
| Correct: time split, lags ≥ 24 h | 13.18 | honest error |
| + reading 1 h before the target (look-ahead) | 5.83 | 2.26× smaller |
| Shuffled hours, random 80/20 split | 11.50 | 1.15× smaller |
| Both | 5.58 | 2.36× smaller |

A single illegal feature would have halved the reported error (R² 0.99) for a model that cannot run a day ahead.
The shuffled split matters less here because the legal lags already carry most of the recent-day signal — but
its size cannot be known without running the correct set-up, so it is avoided by design.

## Known limitations (not fully controlled)

1. **Observed weather instead of a weather forecast.** Tested: without any weather input the history model scores
   the same (validation MAE 13.18 vs 13.18), so this does not drive the result — `reports/tables/07_ablation.md`.
2. **The source's own outlier filter.** BDG2's `raw` files had values above mean + 3 SD of the log series set to
   missing, computed over both years. This cannot be undone; it removes only extreme readings.
3. **Holiday effects** are not modelled and are left in the test set (they are the worst days, not removed).
