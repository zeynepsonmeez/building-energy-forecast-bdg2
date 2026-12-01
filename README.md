# Day-Ahead Hourly Forecasting of Building Electricity Consumption

**A time-based, leakage-controlled comparison on the Building Data Genome Project 2**

> **Result:** on a held-out half year, a Random Forest that adds past consumption to weather and calendar data
> cuts the forecast error of a same-hour-last-week baseline by 25 % (MAE; 95 % CI 22–28 %) and beats it in
> 188 of 191 buildings. 79 % of buildings meet the ASHRAE Guideline 14 hourly accuracy criteria.

## Question

Each evening, forecast every building's electricity use (kWh) for each hour of the next day.

- **Research question:** how much does adding past consumption (lagged ≥ 24 h) to weather and calendar features
  reduce the forecast error?
- **Hypothesis:** a Random Forest with past consumption beats both a weather-and-calendar-only model and a
  seasonal-naive baseline on MAE and RMSE in a chronological test.

## Data

[Building Data Genome Project 2](https://github.com/buds-lab/building-data-genome-project-2) (Miller et al., 2020) —
hourly meter data for non-residential buildings across 19 sites in North America and Europe, 2016–2017.

| File | Size | Used for |
|---|---|---|
| `electricity.csv` | 17,544 hours × 1,578 buildings | target (kWh) and lagged features |
| `metadata.csv` | 1,636 buildings × 32 columns | building type, floor area, site |
| `weather.csv` | 331,166 rows × 10 columns | temperature, dew point, wind |

The data is **not** stored in this repository (GitHub: CC BY-SA; Zenodo v1.0: CC BY 4.0); `src/data/download.py`
fetches it. Licence notes: [docs/data_source.md](docs/data_source.md) · column definitions:
[docs/data_dictionary.md](docs/data_dictionary.md) · raw-data audit: [reports/tables/data_audit.md](reports/tables/data_audit.md).

## Approach

**Preparation.** Meter faults are set to missing: zero readings for ≥ 24 h (538 buildings), a meter frozen on one
value for ≥ 24 h (447) and physically implausible spikes (75). The modelling set is 200 buildings — 40 each of
education, office, entertainment, public services and lodging — chosen on 2016 completeness only, giving 3.5 M
building-hours. Meters, metadata and weather are joined in DuckDB on `building_id` and `site_id + timestamp`
([sql/](sql/)).

**Models and evaluation.**

| Step | Choice |
|---|---|
| Split | train 2016 · validation 2017 H1 · test 2017 H2 (used once) |
| Baselines | `DummyRegressor`; naive forecasts: same hour last week (seasonal) and same hour yesterday |
| Models | `Ridge`, `RandomForestRegressor`, each with and without past consumption |
| Features | calendar, building, weather; "with history" adds 24/48/168 h lags and a 7-day mean ([docs/features.md](docs/features.md)) |
| Metrics | MAE, RMSE, R², per-building CV(RMSE); 95 % CIs from a bootstrap over buildings |
| Leakage controls | lags ≥ 24 h from raw readings · transforms fitted on training data only (`Pipeline`) · time-ordered tuning folds · test period used once · checked by `pytest` |

Exploratory analysis (2016 only) guided these choices: consumption at the same hour yesterday and last week is
strongly correlated with today's (r = 0.76 and 0.73), and cooling demand raises use above about 20 °C. All
figures and numbers are in [reports/findings.md](reports/findings.md).

## Results

Models were tuned on 2016 with time-ordered cross-validation and chosen on the validation period. The chosen
settings were refitted on 2016 + 2017 H1 and scored **once** on the test period (2017 H2, 191 buildings).

| Model (test period) | MAE (kWh) | RMSE (kWh) | median building CV(RMSE) [95 % CI] |
|---|---|---|---|
| **Random Forest, with past consumption** | **13.9** | **54.1** | **16.9 % [16.1, 18.2]** |
| Naive (same hour yesterday) | 16.0 | 66.9 | 21.4 % [19.8, 23.6] |
| Ridge, with past consumption | 18.0 | 61.3 | 19.4 % [17.8, 21.8] |
| Seasonal naive (same hour last week) | 18.5 | 74.1 | 25.0 % [23.8, 26.2] |
| Random Forest, weather + calendar only | 23.8 | 71.6 | 24.9 % [22.3, 26.7] |
| Ridge, weather + calendar only | 78.0 | 180.0 | 54.2 % [50.0, 61.5] |
| Dummy (training mean) | 144.0 | 240.6 | 172.3 % |

![Figure 1](reports/figures/05_test_comparison.png)
*Figure 1. Median per-building error on the test period, with 95 % bootstrap intervals.*

Figure 1 shows that the Random Forest with past consumption is the only model whose interval clears both naive
baselines. It improves on the seasonal naive by 25 % in MAE (95 % CI 22–28 %) and 33 % in median per-building
error, while the same forest without history only matches the seasonal naive. Validation and test agree
(16.9 % on both), so model choice did not overfit the validation period.

![Figure 2](reports/figures/05_building_wins.png)
*Figure 2. Per-building error of the model against the seasonal naive; points below the line favour the model.*

Figure 2 shows that the gain is not driven by a few large buildings: the model is better in 188 of 191 buildings,
and better than the same-hour-yesterday naive in 179. It also leads in every month of the test period, and 79 %
of buildings meet the ASHRAE Guideline 14 hourly criteria (CV(RMSE) ≤ 30 %, |NMBE| ≤ 10 %), against 68 % for the
seasonal naive.

## What drives the result

![Figure 3](reports/figures/07_ablation.png)
*Figure 3. Validation error of the same Random Forest with different inputs.*

Figure 3 shows that yesterday's reading alone closes about 80 % of the gap between the weather-and-calendar model
and the final one. Once past consumption is known, removing all weather inputs changes nothing — so using observed
weather in place of a weather forecast does not flatter the results.

**Where the model fails.** Event-driven buildings are hardest (entertainment venues 14.5 % relative error, schools
6.6 %). The worst days are US Thanksgiving week and Labor Day: the model has no holiday input, and its lags carry a
holiday's low use into the next working days. Predictions are 3 % low on average — the expected bias of
back-transforming a log-scale model, left as future work rather than corrected after seeing the test period.
Details: [reports/tables/06_error_analysis.md](reports/tables/06_error_analysis.md).

## Leakage control

![Figure 4](reports/figures/08_leakage_experiment.png)
*Figure 4. Error reported by the same model under deliberately leaky set-ups (validation period).*

Figure 4 shows why the controls matter: the same model, refitted with one illegal input — the reading from one hour
before the target, which does not exist yet when forecasting a day ahead — would have reported less than half its
real error (R² 0.99). A shuffled split inflates the score less here, because the legal lags already carry most of
the recent-day signal. Every leakage type and the evidence against it: [docs/leakage_checklist.md](docs/leakage_checklist.md).

## Reproduce

Tested with Python 3.13.2 on Windows 11 (Intel i7-14700HX, 16 GB RAM).

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run_all.py
```

`run_all.py` runs every step in order and finishes with the leakage tests; `python run_all.py --from train`
resumes from a step and `--list` shows them. A full run from a fresh clone takes about 22 minutes (12 of them for
model tuning) and reproduces every metric in `reports/` exactly — only timing columns differ between runs. The
fixed seed and all settings live in [configs/config.yaml](configs/config.yaml).

## Repository layout

```
configs/      experiment settings
run_all.py    runs the whole pipeline in order
docs/         data source, licence, data dictionary, feature definitions, leakage checklist
reports/      generated tables, figures and findings log
sql/          DuckDB queries: reshape and join
src/data/     download, audit, cleaning, preparation
src/eda.py    exploratory analysis (training period only)
src/features.py   feature engineering and chronological split
src/evaluate.py   shared metrics
src/models/   baselines, tuning and training, final test evaluation, ablation, leakage experiment
src/error_analysis.py   where and when the final model fails (test predictions)
src/viz.py    shared figure style
tests/        leakage checks
```

## Acknowledgements

- Data: Miller, C. et al. (2020). The Building Data Genome Project 2. *Scientific Data, 7*, 368. https://doi.org/10.1038/s41597-020-00712-x

## License

Code: [MIT](LICENSE). Data: see the BDG2 licence terms above.
