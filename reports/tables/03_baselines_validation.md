# Baselines — validation period (2017-01-01 to 2017-06-30)

Scored on 784,500 building-hours with an observed target.

| model                                |    MAE |   RMSE |    R2 |   CV(RMSE) % |   median building CV(RMSE) % |
|:-------------------------------------|-------:|-------:|------:|-------------:|-----------------------------:|
| Dummy (training mean)                | 140.58 | 227.93 | -0.00 |       164.55 |                       171.67 |
| Seasonal naive (same hour last week) |  16.12 |  53.40 |  0.95 |        38.55 |                        24.12 |

## Seasonal naive by building type

| type            |   MAE |   RMSE |   R2 |   CV(RMSE) % |
|:----------------|------:|-------:|-----:|-------------:|
| Education       | 15.28 |  43.70 | 0.98 |        19.82 |
| Entertainment   | 22.08 |  69.71 | 0.88 |        60.22 |
| Lodging         | 11.85 |  24.65 | 0.97 |        21.55 |
| Office          | 25.05 |  83.40 | 0.91 |        45.18 |
| Public services |  7.15 |  13.87 | 0.96 |        23.61 |
