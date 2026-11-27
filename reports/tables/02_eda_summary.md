# Exploratory analysis (training period 2016)

## Consumption distribution

- Hourly kWh: median 45.2, 99th percentile 1102, max 12571; skewness 4.2 (strongly right-skewed → model log1p(kWh))
- The five modelled primary uses cover 90% of the 1,578 metered buildings

## Per building type (normalised consumption)

| type            |   weekend_to_weekday_daytime |   summer_to_winter |   hot_to_mild_days |
|:----------------|-----------------------------:|-------------------:|-------------------:|
| Education       |                         0.64 |               0.95 |               1.13 |
| Entertainment   |                         0.79 |               1.08 |               1.3  |
| Lodging         |                         0.94 |               0.96 |               1.14 |
| Office          |                         0.7  |               1.01 |               1.15 |
| Public services |                         0.87 |               1.32 |               1.42 |

- weekend_to_weekday_daytime: mean 08–18 h use at weekends ÷ weekdays
- summer_to_winter: mean use Jun–Aug ÷ Dec–Feb
- hot_to_mild_days: mean daily use on days ≥ 24 °C ÷ days 10–18 °C

## Autocorrelation of hourly kWh (median building)

- lag 1 h: 0.93 · lag 24 h: 0.76 · lag 168 h: 0.73
