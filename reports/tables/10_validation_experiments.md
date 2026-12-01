# Validation-only experiments (pre-registered in docs/post_hoc_plan.md)

Train 2016, score 2017 H1 (validation). The final model and its test result are unchanged.

| model                                    |   MAE |   RMSE |   R2 |   CV(RMSE) % |   median building CV(RMSE) % |
|:-----------------------------------------|------:|-------:|-----:|-------------:|-----------------------------:|
| Random Forest (with history) — reference | 13.18 |  42.92 | 0.96 |        30.99 |                        16.86 |
| B2 HistGradientBoosting                  | 14.24 |  48.39 | 0.95 |        34.94 |                        19.64 |
| B3 Random Forest + holiday flags         | 13.13 |  42.92 | 0.96 |        30.98 |                        16.87 |
| B1 Profile naive (4-week mean)           | 15.67 |  45.15 | 0.96 |        32.59 |                        22.32 |
| Naive (same hour yesterday)              | 14.02 |  47.58 | 0.96 |        34.35 |                        21.33 |
| Seasonal naive (last week)               | 16.12 |  53.40 | 0.95 |        38.55 |                        24.12 |

## Decisions (rules fixed in advance)

- **B1 profile naive:** extra baseline, no decision. Median building CV(RMSE) 22.3 % vs the reference forest's 16.9 %.
- **B2 gradient boosting:** validation MAE 8.0 % higher than the forest's, with one fixed, untuned setting (rule: ≥ 5 % lower → report as a likely improvement). Outcome: **conclusion does not depend on the model family**.
- **B3 holiday flags:** validation MAE 0.3 % lower than the forest's; on holidays and the days after them MAE 17.42 → 16.98 kWh (rule: ≥ 2 % overall **and** lower on those days). Outcome: **not shown to help on validation**. Evidence is partial: the validation period holds 22,556 holiday building-hours (e.g. Presidents' Day, Memorial Day), not the test period's worst days (Thanksgiving week).
- **B4 smearing (post-hoc sensitivity):** factor 1.0405 estimated on validation, applied to the saved test predictions. Not a replacement for the main result.

### B3 — holidays and the days after them (validation)

| model                        |   MAE |   RMSE |
|:-----------------------------|------:|-------:|
| Random Forest (with history) | 17.42 |  53.87 |
| + holiday flags              | 16.98 |  53.27 |

### B4 — test predictions with and without the smearing factor

| test predictions                     |   MAE |   RMSE |   R2 |   CV(RMSE) % |   median building CV(RMSE) % |   bias % |
|:-------------------------------------|------:|-------:|-----:|-------------:|-----------------------------:|---------:|
| as reported (frozen)                 | 13.85 |  54.14 | 0.95 |        38.19 |                        16.85 |     3.19 |
| × 1.0405 (smearing, from validation) | 13.97 |  53.46 | 0.95 |        37.71 |                        16.89 |    -0.73 |

## Deviation from the plan

Holiday country comes from the site's timezone, except Moose and Crow: their timezone is US/Eastern, but the BDG2 data descriptor (Miller et al., 2020a, Table 1) places both in Ottawa, so Canadian holidays are used. Mapping: US — Bear, Bobcat, Bull, Eagle, Fox, Gator, Hog, Peacock, Rat; CA — Moose, Crow; GB — Lamb, Robin; IE — Wolf.
