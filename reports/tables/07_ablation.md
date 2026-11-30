# Ablation — which inputs matter (validation period, Random Forest with the tuned settings)

Settings: max_features = 1.0, min_samples_leaf = 10; refitted on 2016 for each input set.

| inputs                                     |   MAE |   RMSE |   R2 |   CV(RMSE) % |   median building CV(RMSE) % |
|:-------------------------------------------|------:|-------:|-----:|-------------:|-----------------------------:|
| no history (weather + calendar + building) | 20.13 |  55.31 | 0.94 |        39.93 |                        22.69 |
| + yesterday (lag 24 h)                     | 14.51 |  47.18 | 0.96 |        34.06 |                        18.46 |
| + last week (lag 168 h)                    | 18.17 |  58.58 | 0.93 |        42.29 |                        21.37 |
| + yesterday + last week                    | 13.76 |  46.05 | 0.96 |        33.24 |                        17.09 |
| + all history (full model)                 | 13.18 |  42.92 | 0.96 |        30.99 |                        16.86 |
| all history, no weather                    | 13.18 |  42.08 | 0.97 |        30.38 |                        16.57 |
