# Day-Ahead Hourly Forecasting of Building Electricity Consumption

**A time-based, leakage-controlled comparison on the Building Data Genome Project 2**

> **Result:** on a held-out half year, a Random Forest that adds past consumption to weather and calendar data
> cuts the forecast error of a same-hour-last-week baseline by 25 % (MAE; 95 % CI 22–28 %) and beats it in
> 188 of 191 buildings. 79 % of buildings meet the ASHRAE Guideline 14 hourly accuracy criteria.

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

Models were tuned on 2016 with time-ordered cross-validation and chosen on the validation period (2017 H1).
The chosen settings were then refitted on 2016 + 2017 H1 and scored **once** on the test period (2017 H2).

**Test period (2017-07-01 – 2017-12-31, 191 buildings)**

| Model | MAE (kWh) | RMSE (kWh) | median building CV(RMSE) [95 % CI] |
|---|---|---|---|
| **Random Forest, with past consumption** | **13.9** | **54.1** | **16.9 % [16.1, 18.2]** |
| Naive (same hour yesterday) | 16.0 | 66.9 | 21.4 % [19.8, 23.6] |
| Ridge, with past consumption | 18.0 | 61.3 | 19.4 % [17.8, 21.8] |
| Seasonal naive (same hour last week) | 18.5 | 74.1 | 25.0 % [23.8, 26.2] |
| Random Forest, weather + calendar only | 23.8 | 71.6 | 24.9 % [22.3, 26.7] |
| Ridge, weather + calendar only | 78.0 | 180.0 | 54.2 % [50.0, 61.5] |
| Dummy (training mean) | 144.0 | 240.6 | 172.3 % |

![Test comparison](reports/figures/05_test_comparison.png)

- **Past consumption is what moves a model past the baselines.** The Random Forest with history improves on the
  seasonal naive by 25 % in MAE (95 % CI 22–28 %) and 33 % in median per-building error; the same forest
  without history only matches the seasonal naive.
- **It holds building by building** — better than the seasonal naive in 188 of 191 buildings and than the
  same-hour-yesterday naive in 179 — and in every month of the test period.
- **Validation and test agree** (median per-building CV(RMSE) 16.9 % on both), so model choice did not overfit
  the validation period.

![Per-building comparison](reports/figures/05_building_wins.png)

| ASHRAE Guideline 14 (hourly) | share of buildings meeting CV(RMSE) ≤ 30 % and \|NMBE\| ≤ 10 % |
|---|---|
| Random Forest, with past consumption | 79 % |
| Ridge, with past consumption | 75 % |
| Seasonal naive (last week) | 68 % |
| Naive (yesterday) | 65 % |
| Random Forest, weather + calendar only | 53 % |

### Where the model fails

![Actual vs predicted](reports/figures/06_actual_vs_predicted.png)

- **Event-driven buildings** are hardest: entertainment venues 14.5 % relative error, offices 12.0 %, schools 6.6 %.
- **Holidays.** The worst days are US Thanksgiving week and Labor Day — the model has no holiday input, and its
  lags carry a holiday's low use into the next working days.
- **A 3 % under-prediction** across all hours, the expected bias of back-transforming a log-scale model;
  a correction is left for future work rather than tuned after seeing the test period.
- Where a building's level shifts, the model adapts within a day; the seasonal naive needs a week.

### Which inputs matter

![Ablation](reports/figures/07_ablation.png)

On the validation period, yesterday's reading alone closes about 80 % of the gap between the weather-and-calendar
model and the final one. Once past consumption is known, removing all weather inputs changes nothing — so using
observed weather in place of a weather forecast does not flatter the results.

### Why the leakage controls matter

![Leakage experiment](reports/figures/08_leakage_experiment.png)

The same model, refitted with one illegal input — the reading from one hour before the target, which does not
exist yet when forecasting a day ahead — would have reported less than half its real error (R² 0.99). Every
leakage type and the evidence against it: [docs/leakage_checklist.md](docs/leakage_checklist.md).

Validation results, the tuning grid and feature importance: [reports/tables/04_validation_results.md](reports/tables/04_validation_results.md).
Everything else: [reports/findings.md](reports/findings.md).

## Reproduce

Tested with Python 3.13.2 on Windows 11 (Intel i7-14700HX, 16 GB RAM).

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run_all.py
```

`run_all.py` runs every step in order and finishes with the leakage tests; `python run_all.py --from train`
resumes from a step. A full run from a fresh clone takes about 22 minutes (12 of them for model tuning) and
reproduces every metric in `reports/` exactly — only the timing columns differ between runs. The fixed seed and
all settings live in [configs/config.yaml](configs/config.yaml).

Each step can also be run on its own:

```bash
python -m src.data.download   # fetch BDG2 files into data/raw
python -m src.data.audit      # raw-data audit -> reports/tables/data_audit.md
python -m src.data.prepare    # clean, select, join -> data/processed/hourly.parquet
python -m src.eda             # exploratory figures -> reports/figures/02_*
python -m src.features        # feature table -> data/processed/features.parquet
python -m src.models.baselines  # baseline scores on the validation period
python -m src.models.train    # tune and fit Ridge / Random Forest (~10 min) -> models/
python -m src.models.final_evaluation  # refit on 2016 + 2017 H1, score the test period once (~2 min)
python -m src.error_analysis  # error by type, hour and day on the saved test predictions
python -m src.models.ablation  # which inputs matter, on the validation period (~3 min)
python -m src.models.leakage_experiment  # what leakage would have reported (~6 min)
python -m pytest              # leakage checks
```

## Repository layout

```
configs/      experiment settings
run_all.py    runs the whole pipeline in order
docs/         data source, licence, data dictionary, feature definitions, leakage checklist
reports/      generated tables, figures and findings log
sql/          DuckDB queries: reshape and join
src/data/     download, audit, cleaning, preparation
src/eda.py    exploratory analysis (training period only)
src/error_analysis.py   where and when the final model fails (test predictions)
src/features.py   feature engineering and chronological split
src/evaluate.py   shared metrics
src/models/   baselines, tuning and training, final test evaluation, ablation, leakage experiment
src/viz.py    shared figure style
tests/        leakage checks
```

## Acknowledgements

- Data: Miller, C. et al. (2020). The Building Data Genome Project 2. *Scientific Data, 7*, 368. https://doi.org/10.1038/s41597-020-00712-x

## License

Code: [MIT](LICENSE). Data: see the BDG2 licence terms above.
