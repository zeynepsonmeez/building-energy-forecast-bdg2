# Day-Ahead Hourly Forecasting of Building Electricity Consumption

**A time-based, leakage-controlled comparison on the Building Data Genome Project 2**

> 🚧 Work in progress — data audit done; cleaning, EDA and modelling follow.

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

## Method

| Step | Choice |
|---|---|
| Split | train 2016 · validation 2017 H1 · test 2017 H2 (test used once) |
| Baselines | `DummyRegressor`, seasonal naive (same hour last week) |
| Models | `Ridge`, `RandomForestRegressor` (with and without lagged consumption) |
| Metrics | MAE, RMSE (kWh); R² and CV(RMSE) as extras |
| Leakage controls | lags ≥ 24 h · transforms fitted on training data only (`Pipeline`) · `TimeSeriesSplit` for tuning · building selection uses 2016 only |

## Results

_Coming soon._

## Reproduce

Tested with Python 3.13.2 on Windows 11.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m src.data.download
python -m src.data.audit
```

All settings (seed, dates, selection rules) live in [configs/config.yaml](configs/config.yaml).

## Repository layout

```
configs/      experiment settings
docs/         data source and licence notes
reports/      generated tables and figures
src/data/     download and audit
```

## Acknowledgements

- Data: Miller, C. et al. (2020). The Building Data Genome Project 2. *Scientific Data, 7*, 368. https://doi.org/10.1038/s41597-020-00712-x

## License

Code: [MIT](LICENSE). Data: see the BDG2 licence terms above.
