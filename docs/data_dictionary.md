# Data Dictionary — `data/processed/hourly.parquet`

One row per **building × hour**: 200 buildings × 17,544 hours (2016-01-01 00:00 – 2017-12-31 23:00, local time)
= 3,508,800 rows. Built by `python -m src.data.prepare` from the three BDG2 files (see [data_source.md](data_source.md)).

| Column | Type | Unit | Source | Description |
|---|---|---|---|---|
| `building_id` | text | – | electricity.csv column name | Pseudonymous building ID, `<site>_<use>_<name>` |
| `site_id` | text | – | metadata.csv | Site (campus/city) code; 14 sites among the selected buildings |
| `space_usage` | text | – | metadata.csv `primaryspaceusage` | Primary use (Energy Star type); one of 5 selected types |
| `floor_area_m2` | float | m² | metadata.csv `sqm` | Gross floor area (74 – 69,275) |
| `timestamp` | timestamp | local time | electricity.csv | Start of the hour; regular hourly grid, no gaps or duplicates |
| `kwh_raw` | float | kWh | electricity.csv | Electricity use in the hour, as published (NaN = missing at source) |
| `kwh` | float | kWh | `kwh_raw` + cleaning | **Target.** `kwh_raw` with meter faults set to NaN (see below) |
| `air_temp_c` | float | °C | weather.csv `airTemperature` | Outdoor air temperature at the site |
| `dew_temp_c` | float | °C | weather.csv `dewTemperature` | Dew point temperature (humidity proxy) |
| `wind_speed_ms` | float | m/s | weather.csv `windSpeed` | Wind speed |
| `cloud_cover_oktas` | float | oktas (0–9) | weather.csv `cloudCoverage` | Cloud cover; **21% missing** even after filling — use with care |
| `hour` | int | 0–23 | timestamp | Hour of day |
| `day_of_week` | int | 1–7 | timestamp | ISO day of week, 1 = Monday |
| `month` | int | 1–12 | timestamp | Month |
| `is_weekend` | bool | – | timestamp | Saturday or Sunday |
| `season` | text | – | timestamp | Meteorological season, northern hemisphere (Dec–Feb = winter) |

## How the table is built

1. **Clean** (`src/data/clean.py`) — on the wide table, per building. Readings are set to NaN, rows are kept:
   - zero runs ≥ 24 h (meter outage),
   - constant non-zero runs ≥ 24 h (frozen meter),
   - spikes above 3 × the building's 2016 99.9th percentile (limit fitted on training data only).
2. **Select** — buildings with ≥ 90 % non-missing cleaned readings in **2016** (the test period never
   influences selection), from five primary uses, 40 per type, `seed = 42`. List: `reports/tables/01_selected_buildings.csv`.
3. **Join** with DuckDB (`sql/`):
   - `01_meters_long.sql` — wide → long with `UNPIVOT INCLUDE NULLS` (keeps the full hourly grid),
   - `02_weather_grid.sql` — weather on a complete site × hour grid; gaps forward-filled up to 3 h (past values only),
   - `03_hourly.sql` — meters ⋈ metadata on `building_id`, ⋈ weather on `site_id + timestamp`, plus calendar fields.

## Missing values after preparation

| Column | Missing |
|---|---|
| `kwh_raw` | 1.12 % |
| `kwh` (target) | 5.80 % |
| `air_temp_c` | 0.07 % |
| `dew_temp_c` | 0.13 % |
| `wind_speed_ms` | 0.08 % |
| `cloud_cover_oktas` | 21.1 % |

Rows with a missing target are dropped only when a model is trained or scored; they stay in the table so
lagged features can be computed on a regular grid.
