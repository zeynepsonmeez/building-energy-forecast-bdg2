# Final evaluation — test period (2017-07-01 to 2017-12-31)

Models refitted on 2016 + 2017 H1 with the settings chosen on validation; scored once on 776,638 building-hours in 191 buildings. Confidence intervals: 1000 bootstrap resamples of buildings.

## Scores

| model                        |    MAE |   RMSE |    R2 |   CV(RMSE) % |   median building CV(RMSE) % | MAE 95% CI       | RMSE 95% CI      | median CV 95% CI   |
|:-----------------------------|-------:|-------:|------:|-------------:|-----------------------------:|:-----------------|:-----------------|:-------------------|
| Random Forest (with history) |  13.85 |  54.14 |  0.95 |        38.19 |                        16.85 | [10.20, 18.17]   | [32.86, 75.70]   | [16.10, 18.24]     |
| Naive (same hour yesterday)  |  15.98 |  66.88 |  0.92 |        47.18 |                        21.42 | [11.99, 20.82]   | [40.52, 94.58]   | [19.82, 23.59]     |
| Ridge (with history)         |  17.96 |  61.25 |  0.94 |        43.21 |                        19.37 | [13.59, 22.90]   | [40.74, 81.78]   | [17.82, 21.81]     |
| Seasonal naive (last week)   |  18.52 |  74.05 |  0.91 |        52.23 |                        24.97 | [13.77, 24.56]   | [43.90, 104.00]  | [23.75, 26.22]     |
| Random Forest (no history)   |  23.83 |  71.61 |  0.91 |        50.52 |                        24.86 | [18.36, 31.02]   | [47.50, 96.90]   | [22.31, 26.72]     |
| Ridge (no history)           |  78.03 | 180.01 |  0.44 |       126.98 |                        54.15 | [58.03, 101.83]  | [122.42, 234.38] | [50.00, 61.46]     |
| Dummy (training mean)        | 144.02 | 240.59 | -0.00 |       169.72 |                       172.32 | [119.66, 173.23] | [178.72, 304.59] | [140.86, 229.62]   |

## Improvement of the best model

| comparison                                                 | metric    |   improvement % | 95% CI         |   share of replicates > 0 |
|:-----------------------------------------------------------|:----------|----------------:|:---------------|--------------------------:|
| Random Forest (with history) vs Seasonal naive (last week) | MAE       |            25.2 | [22.34, 27.54] |                       1.0 |
| Random Forest (with history) vs Seasonal naive (last week) | RMSE      |            26.9 | [24.86, 27.88] |                       1.0 |
| Random Forest (with history) vs Seasonal naive (last week) | median CV |            32.5 | [28.39, 34.76] |                       1.0 |
| Random Forest (with history) vs Random Forest (no history) | MAE       |            41.9 | [35.62, 48.82] |                       1.0 |
| Random Forest (with history) vs Random Forest (no history) | RMSE      |            24.4 | [19.30, 34.07] |                       1.0 |
| Random Forest (with history) vs Random Forest (no history) | median CV |            32.2 | [25.69, 35.32] |                       1.0 |

## Buildings where Random Forest (with history) has the lower CV(RMSE)

- vs Seasonal naive (last week): 188 of 191 (98%)
- vs Naive (same hour yesterday): 179 of 191 (94%)
- vs Random Forest (no history): 168 of 191 (88%)

| type            |   better than Seasonal naive (last week) |   better than Naive (same hour yesterday) |   better than Random Forest (no history) |
|:----------------|-----------------------------------------:|------------------------------------------:|-----------------------------------------:|
| Education       |                                       97 |                                        92 |                                       90 |
| Entertainment   |                                       94 |                                        92 |                                       97 |
| Lodging         |                                      100 |                                        95 |                                       92 |
| Office          |                                      100 |                                        95 |                                       82 |
| Public services |                                      100 |                                        95 |                                       79 |

## ASHRAE Guideline 14 (hourly): share of buildings meeting the criteria

| model                        |   CV(RMSE) ≤ 30 % |   |NMBE| ≤ 10 % |   both (meets Guideline 14) |
|:-----------------------------|------------------:|----------------:|----------------------------:|
| Random Forest (with history) |                79 |              96 |                          79 |
| Ridge (with history)         |                75 |              92 |                          75 |
| Seasonal naive (last week)   |                68 |              95 |                          68 |
| Naive (same hour yesterday)  |                65 |             100 |                          65 |
| Random Forest (no history)   |                66 |              64 |                          53 |
| Ridge (no history)           |                14 |              15 |                           7 |

## Median per-building CV(RMSE) % by month

| month   |   Random Forest (with history) |   Ridge (with history) |   Random Forest (no history) |   Seasonal naive (last week) |
|:--------|-------------------------------:|-----------------------:|-----------------------------:|-----------------------------:|
| Jul     |                           12.9 |                   15.3 |                         18.4 |                         17.9 |
| Aug     |                           14.1 |                   16.3 |                         20.5 |                         20.2 |
| Sep     |                           14.7 |                   15.9 |                         18.5 |                         19.0 |
| Oct     |                           13.5 |                   17.1 |                         21.8 |                         19.7 |
| Nov     |                           16.9 |                   19.6 |                         23.0 |                         23.6 |
| Dec     |                           16.0 |                   17.9 |                         22.9 |                         24.7 |

## Settings (chosen on validation)

| model                        |   max_features |   min_samples_leaf |   alpha |
|:-----------------------------|---------------:|-------------------:|--------:|
| Random Forest (with history) |           1    |                 10 |   nan   |
| Ridge (with history)         |         nan    |                nan |  1000   |
| Random Forest (no history)   |           0.66 |                  3 |   nan   |
| Ridge (no history)           |         nan    |                nan |     0.1 |
