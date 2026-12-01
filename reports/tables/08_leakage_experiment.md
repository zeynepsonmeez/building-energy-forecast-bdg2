# Leakage experiment — what uncontrolled leakage would have reported

Random Forest with the tuned history settings, refitted under each set-up. Only 2016 and 2017 H1 are used; the test period stays untouched. 'correct ÷ leaky' > 1 means the leaky set-up reports a smaller error than the model really has.

| set-up                            |   MAE |   RMSE |   R2 |   CV(RMSE) % |   median building CV(RMSE) % |
|:----------------------------------|------:|-------:|-----:|-------------:|-----------------------------:|
| correct (time split, lags ≥ 24 h) | 13.18 |  42.92 | 0.96 |        30.99 |                        16.86 |
| look-ahead lag (1 h)              |  5.83 |  20.86 | 0.99 |        15.06 |                         9.80 |
| random split (shuffled hours)     | 11.50 |  44.58 | 0.96 |        33.55 |                        16.26 |
| random split + look-ahead lag     |  5.58 |  27.39 | 0.99 |        20.62 |                        10.39 |

| set-up                            |   MAE — correct ÷ leaky |   RMSE — correct ÷ leaky |   median building CV(RMSE) % — correct ÷ leaky |
|:----------------------------------|------------------------:|-------------------------:|-----------------------------------------------:|
| correct (time split, lags ≥ 24 h) |                    1.00 |                     1.00 |                                           1.00 |
| look-ahead lag (1 h)              |                    2.26 |                     2.06 |                                           1.72 |
| random split (shuffled hours)     |                    1.15 |                     0.96 |                                           1.04 |
| random split + look-ahead lag     |                    2.36 |                     1.57 |                                           1.62 |
