# Day-Ahead Hourly Forecasting of Building Electricity Consumption

**A time-based, leakage-controlled comparison on the Building Data Genome Project 2**

> 🚧 Work in progress — data preparation and exploratory analysis done; modelling follows.

## Question

Each evening, forecast every building's electricity use (kWh) for each hour of the next day.

- **Research question:** how much does adding past consumption (lagged ≥ 24 h) to weather and calendar features reduce the forecast error?
- **Hypothesis:** a Random Forest with past consumption beats both a weather-and-calendar-only model and a seasonal-naive baseline on MAE and RMSE in a chronological test.

## Data

[Building Data Genome Project 2](https://github.com/buds-lab/building-data-genome-project-2) (Miller et al., 2020) — hourly meter data for non-residential buildings across 19 sites in North America and Europe.

| File | Size | Used for |
|---|---|---|
| `electricity.csv` | 17,544 hours × 1,578 buildings | target (kWh) and lagged features |
| `metadata.csv` | 1,636 buildings × 32 columns | building type, floor area, site |
| `weather.csv` | 331,166 rows × 10 columns | temperature, dew point, wind |

The data is **not** stored in this repository (GitHub: CC BY-SA; Zenodo v1.0: CC BY 4.0). `src/data/download.py` fetches it. Full audit: [reports/tables/data_audit.md](reports/tables/data_audit.md). Source and licence notes: [docs/data_source.md](docs/data_source.md).

## Data preparation

Raw meters contain long stretches of faulty readings, so three rules set them to missing before modelling:

![Cleaning examples](reports/figures/01_cleaning_before_after.png)

| Rule | Buildings affected (of 1,578) | Readings removed |
|---|---|---|
| Zero for ≥ 24 h (outage) | 538 | 3.9 % |
| Same non-zero value for ≥ 24 h (frozen meter) | 447 | 7.3 % |
| Above 3 × the building's 2016 99.9th percentile (spike) | 75 | 0.1 % |

The modelling set is **200 buildings** — 40 each of education, office, entertainment/public assembly,
public services and lodging/residential, from 14 sites — chosen on 2016 data completeness only:
3.5 M building-hours. Meters, building metadata and weather are joined in DuckDB on `building_id` and
`site_id + timestamp` ([sql/](sql/)). Column definitions: [docs/data_dictionary.md](docs/data_dictionary.md).

The spike limit is deliberately loose. A tighter, distribution-based limit was tried first and removed
genuine 2017 level shifts — hard cases that belong in the test period. Details: [reports/findings.md](reports/findings.md).

## What the data shows

Exploratory analysis uses the 2016 training period only. Two findings shape the models:

![Autocorrelation](reports/figures/02_autocorrelation.png)

Consumption at the same hour yesterday (r = 0.76) and last week (r = 0.73) is strongly related to today's —
both lags are available a day ahead, and the weekly peak makes "same hour last week" a natural baseline.

![Temperature response](reports/figures/02_temperature_response.png)

Weather matters as a threshold: use is flat up to ~20 °C and rises with cooling demand above it, most in public
services (+42 % on hot days) and entertainment (+30 %). All figures and numbers: [reports/findings.md](reports/findings.md).

## Method

| Step | Choice |
|---|---|
| Split | train 2016 · validation 2017 H1 · test 2017 H2 (test used once) |
| Baselines | `DummyRegressor`, seasonal naive (same hour last week) |
| Models | `Ridge`, `RandomForestRegressor` (with and without lagged consumption) |
| Metrics | MAE, RMSE (kWh); R² and CV(RMSE) as extras |
| Features | calendar, building, weather (incl. cooling/heating degrees); "with history" adds 24/48/168 h lags and a 7-day mean — see [docs/features.md](docs/features.md) |
| Leakage controls | lags ≥ 24 h from raw readings · transforms fitted on training data only (`Pipeline`) · `TimeSeriesSplit` for tuning · building selection uses 2016 only · checked by `pytest` |

## Results

**Validation period (2017 H1).** Models tuned on 2016 with time-ordered cross-validation; the test period
(2017 H2) is held back for a single final evaluation.

| Model | MAE (kWh) | RMSE (kWh) | median building CV(RMSE) |
|---|---|---|---|
| **Random Forest, with past consumption** | **13.2** | **42.9** | **16.9 %** |
| Ridge, with past consumption | 15.7 | 44.9 | 19.4 % |
| Seasonal naive (same hour last week) | 16.1 | 53.4 | 24.1 % |
| Random Forest, weather + calendar only | 20.1 | 55.9 | 23.1 % |
| Ridge, weather + calendar only | 74.7 | 166.0 | 57.2 % |
| Dummy (training mean) | 140.6 | 227.9 | 171.7 % |

![Validation comparison](reports/figures/04_validation_comparison.png)

Past consumption is what moves a model past the seasonal naive: with it, the Random Forest cuts the median
per-building error by 30 %; without it, the same forest only matches the baseline. Test-period results follow.

## Reproduce

Tested with Python 3.13.2 on Windows 11.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m src.data.download   # fetch BDG2 files into data/raw
python -m src.data.audit      # raw-data audit -> reports/tables/data_audit.md
python -m src.data.prepare    # clean, select, join -> data/processed/hourly.parquet
python -m src.eda             # exploratory figures -> reports/figures/02_*
python -m src.features        # feature table -> data/processed/features.parquet
python -m src.models.baselines  # baseline scores on the validation period
python -m src.models.train    # tune and fit Ridge / Random Forest (~10 min) -> models/
python -m pytest              # leakage checks
```

All settings (seed, dates, selection rules) live in [configs/config.yaml](configs/config.yaml).

## Repository layout

```
configs/      experiment settings
docs/         data source, licence notes, data dictionary, feature definitions
reports/      generated tables, figures and findings log
sql/          DuckDB queries: reshape and join
src/data/     download, audit, cleaning, preparation
src/eda.py    exploratory analysis (training period only)
src/features.py   feature engineering and chronological split
src/evaluate.py   shared metrics
src/models/   baselines, model tuning and training
src/viz.py    shared figure style
tests/        leakage checks
```

## Acknowledgements

- Data: Miller, C. et al. (2020). The Building Data Genome Project 2. *Scientific Data, 7*, 368. https://doi.org/10.1038/s41597-020-00712-x

## License

Code: [MIT](LICENSE). Data: see the BDG2 licence terms above.
