# Post-hoc analyses (pre-registered in docs/post_hoc_plan.md)

All on the saved test-period predictions of the frozen models; nothing refitted.

## A1–A2. Improvement of the Random Forest (with history): building vs site bootstrap

| vs                          | resampled   | metric    |   improvement % | 95% CI         |   share of replicates > 0 |
|:----------------------------|:------------|:----------|----------------:|:---------------|--------------------------:|
| Seasonal naive (last week)  | buildings   | MAE       |            25.2 | [22.34, 27.54] |                       1.0 |
| Seasonal naive (last week)  | buildings   | RMSE      |            26.9 | [24.86, 27.88] |                       1.0 |
| Seasonal naive (last week)  | buildings   | median CV |            32.5 | [28.39, 34.76] |                       1.0 |
| Seasonal naive (last week)  | sites (13)  | MAE       |            25.2 | [20.80, 28.67] |                       1.0 |
| Seasonal naive (last week)  | sites (13)  | RMSE      |            26.9 | [21.27, 27.64] |                       1.0 |
| Seasonal naive (last week)  | sites (13)  | median CV |            32.5 | [23.02, 35.24] |                       1.0 |
| Naive (same hour yesterday) | buildings   | MAE       |            13.3 | [8.83, 17.25]  |                       1.0 |
| Naive (same hour yesterday) | buildings   | RMSE      |            19.0 | [15.03, 21.50] |                       1.0 |
| Naive (same hour yesterday) | buildings   | median CV |            21.3 | [16.17, 25.59] |                       1.0 |
| Naive (same hour yesterday) | sites (13)  | MAE       |            13.3 | [8.11, 19.29]  |                       1.0 |
| Naive (same hour yesterday) | sites (13)  | RMSE      |            19.0 | [14.27, 21.06] |                       1.0 |
| Naive (same hour yesterday) | sites (13)  | median CV |            21.3 | [15.63, 34.97] |                       1.0 |
| Random Forest (no history)  | buildings   | MAE       |            41.9 | [35.62, 48.82] |                       1.0 |
| Random Forest (no history)  | buildings   | RMSE      |            24.4 | [19.30, 34.07] |                       1.0 |
| Random Forest (no history)  | buildings   | median CV |            32.2 | [25.69, 35.32] |                       1.0 |
| Random Forest (no history)  | sites (13)  | MAE       |            41.9 | [34.95, 45.81] |                       1.0 |
| Random Forest (no history)  | sites (13)  | RMSE      |            24.4 | [19.69, 30.06] |                       1.0 |
| Random Forest (no history)  | sites (13)  | median CV |            32.2 | [19.17, 35.46] |                       1.0 |

## A3. Cleaning sensitivity

Hours scored: 776,638 with the cleaned target vs 839,904 with the raw reading (+63,266), on the same 191 buildings.

Correction after an external review: an earlier version also scored the raw readings of 6 of the 9 buildings left out of the main results, so it compared different building sets.

| rule                      |   test readings removed |   share of observed raw readings % |   share of removed readings % |
|:--------------------------|------------------------:|-----------------------------------:|------------------------------:|
| zero run >= 24 h          |                 4658.00 |                               0.55 |                          7.36 |
| stuck meter >= 24 h       |                58600.00 |                               6.98 |                         92.62 |
| spike > 3x training p99.9 |                    8.00 |                               0.00 |                          0.01 |

Scores against the **raw** reading (cleaned-out hours count as real consumption):

| model                        |    MAE |   RMSE |   median building CV(RMSE) % |   MAE (cleaned target) |   RMSE (cleaned target) |   median building CV(RMSE) % (cleaned target) |
|:-----------------------------|-------:|-------:|-----------------------------:|-----------------------:|------------------------:|----------------------------------------------:|
| Random Forest (with history) |  13.61 |  53.57 |                        17.18 |                  13.85 |                   54.14 |                                         16.85 |
| Naive (same hour yesterday)  |  14.89 |  65.14 |                        21.65 |                  15.98 |                   66.88 |                                         21.42 |
| Ridge (with history)         |  16.76 |  59.87 |                        19.82 |                  17.96 |                   61.25 |                                         19.37 |
| Seasonal naive (last week)   |  17.63 |  73.70 |                        25.29 |                  18.52 |                   74.05 |                                         24.97 |
| Random Forest (no history)   |  23.41 |  72.04 |                        25.52 |                  23.83 |                   71.61 |                                         24.86 |
| Ridge (no history)           |  73.16 | 173.62 |                        56.18 |                  78.03 |                  180.01 |                                         54.15 |
| Dummy (training mean)        | 143.19 | 234.35 |                       175.72 |                 144.02 |                  240.59 |                                        172.32 |

## A4. MASE (per building; scale = in-sample seasonal-naive MAE, 2016 + 2017 H1)

MASE < 1 means the model beats the in-sample seasonal naive on that building.

| model                        |   median MASE |   buildings with MASE < 1 % |
|:-----------------------------|--------------:|----------------------------:|
| Random Forest (with history) |         0.703 |                      91.623 |
| Naive (same hour yesterday)  |         0.822 |                      70.157 |
| Ridge (with history)         |         0.840 |                      68.063 |
| Seasonal naive (last week)   |         1.007 |                      48.691 |
| Random Forest (no history)   |         1.053 |                      42.932 |
| Ridge (no history)           |         2.699 |                       2.094 |
| Dummy (training mean)        |        11.135 |                       0.000 |

## A5. Relative error by site (Σ|error| ÷ Σ actual, %)

| site    |   buildings |   Random Forest (with history) |   Seasonal naive (last week) |   Naive (same hour yesterday) |
|:--------|------------:|-------------------------------:|-----------------------------:|------------------------------:|
| Moose   |           2 |                            4.0 |                          6.0 |                           4.6 |
| Bear    |           7 |                            5.8 |                          7.6 |                           5.9 |
| Peacock |           9 |                            6.0 |                          8.0 |                           7.0 |
| Fox     |          22 |                            7.4 |                          9.6 |                           9.8 |
| Crow    |           1 |                            7.5 |                          9.7 |                          11.7 |
| Bull    |          26 |                            9.9 |                         12.3 |                          10.2 |
| Robin   |           6 |                           10.1 |                         13.4 |                          13.1 |
| Hog     |          18 |                           10.3 |                         14.4 |                          12.4 |
| Rat     |          58 |                           11.4 |                         16.6 |                          12.7 |
| Eagle   |          14 |                           13.5 |                         16.5 |                          16.7 |
| Wolf    |           4 |                           22.2 |                         28.4 |                          27.3 |
| Lamb    |          21 |                           22.4 |                         29.2 |                          30.5 |
| Bobcat  |           3 |                           22.5 |                         29.5 |                          28.6 |

## A7. Monthly error against both naives (added after review; not pre-registered)

| month   |   Random Forest (with history) · MAE |   Random Forest (with history) · median CV |   Naive (same hour yesterday) · MAE |   Naive (same hour yesterday) · median CV |   Seasonal naive (last week) · MAE |   Seasonal naive (last week) · median CV |
|:--------|-------------------------------------:|-------------------------------------------:|------------------------------------:|------------------------------------------:|-----------------------------------:|-----------------------------------------:|
| 2017-07 |                                12.65 |                                      12.93 |                               15.40 |                                     17.80 |                              14.53 |                                    17.87 |
| 2017-08 |                                13.17 |                                      14.06 |                               15.07 |                                     19.82 |                              17.78 |                                    20.15 |
| 2017-09 |                                15.16 |                                      14.70 |                               17.93 |                                     19.65 |                              20.04 |                                    19.01 |
| 2017-10 |                                13.40 |                                      13.52 |                               15.98 |                                     19.54 |                              17.60 |                                    19.74 |
| 2017-11 |                                14.75 |                                      16.87 |                               16.72 |                                     22.42 |                              18.95 |                                    23.58 |
| 2017-12 |                                14.13 |                                      15.98 |                               14.90 |                                     20.48 |                              22.55 |                                    24.65 |

Random Forest (with history) lower than both naives on MAE and median CV in every month: True.

## A6. Buildings without a valid test-period reading

9 of 200 buildings: Gator_assembly_Erich (Entertainment), Hog_lodging_Edgar (Lodging), Lamb_assembly_Dudley (Entertainment), Lamb_assembly_Eugenia (Entertainment), Lamb_office_Jo (Office), Lamb_public_Bradly (Public services), Moose_education_Sasha (Education), Rat_assembly_Karen (Entertainment), Rat_lodging_Lucille (Lodging). Their meters report no usable reading after cleaning in 2017 H2; buildings were selected on 2016 data only, so they stay in the modelling set but cannot be scored.
