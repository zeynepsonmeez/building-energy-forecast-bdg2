# Models — validation period (2017-01-01 to 2017-06-30)

Scored on 784,500 building-hours. Models tuned on 2016 with 3 expanding-window folds and a 168 h gap; best setting by CV MAE, then refitted on all of 2016.

| model                        |    MAE |   RMSE |    R2 |   CV(RMSE) % |   median building CV(RMSE) % |
|:-----------------------------|-------:|-------:|------:|-------------:|-----------------------------:|
| Random Forest (with history) |  13.18 |  42.92 |  0.96 |        30.99 |                        16.86 |
| Ridge (with history)         |  15.73 |  44.92 |  0.96 |        32.43 |                        19.43 |
| Seasonal naive (last week)   |  16.12 |  53.40 |  0.95 |        38.55 |                        24.12 |
| Random Forest (no history)   |  20.10 |  55.90 |  0.94 |        40.35 |                        23.10 |
| Ridge (no history)           |  74.73 | 165.98 |  0.47 |       119.83 |                        57.21 |
| Dummy (training mean)        | 140.58 | 227.93 | -0.00 |       164.55 |                       171.67 |

## Tuning (cross-validation inside 2016)

| model                        |   alpha |   CV MAE (kWh) |   fit time (s) |   max_features |   min_samples_leaf |
|:-----------------------------|--------:|---------------:|---------------:|---------------:|-------------------:|
| Ridge (no history)           |   0.01  |           70.8 |           2.81 |         nan    |                nan |
| Ridge (no history)           |   0.1   |           70.8 |           2.64 |         nan    |                nan |
| Ridge (no history)           |   1     |           70.8 |           2.66 |         nan    |                nan |
| Ridge (no history)           |  10     |           70.8 |           2.74 |         nan    |                nan |
| Ridge (no history)           | 100     |           70.8 |           2.56 |         nan    |                nan |
| Ridge (no history)           |   1e+03 |           71   |           2.53 |         nan    |                nan |
| Random Forest (no history)   | nan     |           32.5 |           2.11 |           0.33 |                  3 |
| Random Forest (no history)   | nan     |           36.3 |           1.81 |           0.33 |                 10 |
| Random Forest (no history)   | nan     |           45.8 |           1.58 |           0.33 |                 50 |
| Random Forest (no history)   | nan     |           21.8 |           3.23 |           0.66 |                  3 |
| Random Forest (no history)   | nan     |           22.5 |           2.83 |           0.66 |                 10 |
| Random Forest (no history)   | nan     |           26.8 |           2.6  |           0.66 |                 50 |
| Random Forest (no history)   | nan     |           21.8 |           5.03 |           1    |                  3 |
| Random Forest (no history)   | nan     |           22   |           4.76 |           1    |                 10 |
| Random Forest (no history)   | nan     |           24.7 |           4.26 |           1    |                 50 |
| Ridge (with history)         |   0.01  |           18.8 |           3.02 |         nan    |                nan |
| Ridge (with history)         |   0.1   |           18.8 |           3.15 |         nan    |                nan |
| Ridge (with history)         |   1     |           18.8 |           3.02 |         nan    |                nan |
| Ridge (with history)         |  10     |           18.8 |           3.09 |         nan    |                nan |
| Ridge (with history)         | 100     |           18.7 |           4.9  |         nan    |                nan |
| Ridge (with history)         |   1e+03 |           18.3 |           3.21 |         nan    |                nan |
| Random Forest (with history) | nan     |           14.1 |           3.66 |           0.33 |                  3 |
| Random Forest (with history) | nan     |           14   |           3.11 |           0.33 |                 10 |
| Random Forest (with history) | nan     |           14.6 |           2.67 |           0.33 |                 50 |
| Random Forest (with history) | nan     |           13.9 |           8.42 |           0.66 |                  3 |
| Random Forest (with history) | nan     |           13.9 |          12.7  |           0.66 |                 10 |
| Random Forest (with history) | nan     |           14.3 |           9.87 |           0.66 |                 50 |
| Random Forest (with history) | nan     |           14.1 |           9.52 |           1    |                  3 |
| Random Forest (with history) | nan     |           13.8 |           7.83 |           1    |                 10 |
| Random Forest (with history) | nan     |           14.3 |           6.82 |           1    |                 50 |

## Permutation importance — Random Forest (with history), validation sample

| feature           |   MAE increase (kWh) |
|:------------------|---------------------:|
| lag_24            |                93.04 |
| lag_168           |                16.42 |
| lag_48            |                 9.87 |
| mean_168h_lag_24  |                 8.25 |
| log_floor_area    |                 2.17 |
| month             |                 1.13 |
| air_temp_mean_24h |                 1.09 |
| day_of_week       |                 0.96 |
| air_temp_c        |                 0.29 |
| dew_temp_c        |                 0.21 |
| is_weekend        |                 0.19 |
| hour              |                 0.17 |
| site_id           |                 0.14 |
| space_usage       |                 0.12 |
| wind_speed_ms     |                 0.09 |
| cooling_degree    |                 0.05 |
| heating_degree    |                 0.03 |
