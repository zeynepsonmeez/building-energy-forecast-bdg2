# Features

Forecasts are issued at **00:00 of day D** (the end of day D−1) for every hour of day D, so a feature is legitimate
only if it is known at that moment. The one exception is weather: observed values stand in for a day-ahead weather
forecast (see the table below). A timestamp marks the *start* of its hour: the reading at 23:00 of D−1 is
complete at 00:00 of D. With a 24 h lag, the target hour h of D uses hour h of D−1, which is always complete at
issue time; `test_every_consumption_input_is_complete_at_the_issue_time` checks this for every lag and the rolling mean. Built by `python -m src.features` → `data/processed/features.parquet`;
settings in `configs/config.yaml` → `features`. Checked by `python -m pytest` (`tests/test_leakage.py`).

| Feature | Set | Definition | Why it is available at forecast time |
|---|---|---|---|
| `hour`, `day_of_week`, `month`, `is_weekend` | both | From the timestamp | Calendar is known in advance |
| `space_usage`, `site_id` | both | Building metadata (categorical) | Static |
| `log_floor_area` | both | log(floor area, m²) | Static |
| `air_temp_c`, `dew_temp_c`, `wind_speed_ms` | both | Observed weather at the site | Stands in for a day-ahead weather forecast (limitation) |
| `cooling_degree` | both | max(0, air temp − 20 °C) | As above; 20 °C threshold from the EDA |
| `heating_degree` | both | max(0, 10 °C − air temp) | As above |
| `air_temp_mean_24h` | both | Mean air temperature over the last 24 h | As above (thermal inertia) |
| `lag_24`, `lag_48`, `lag_168` | with history | Meter reading 24 / 48 / 168 h before the target hour | ≥ 24 h old, so already metered at issue time |
| `mean_168h_lag_24` | with history | Mean reading over the 7 days ending 24 h before the target hour | Same |

**Past consumption comes from the raw meter reading (`kwh_raw`), not the cleaned target.** The cleaning
rules judge whole runs (e.g. "zero for ≥ 24 h"), so whether an hour is cleaned can depend on hours after it —
information a live forecaster would not have. The target `kwh` is the cleaned reading.

**Not used:** `cloud_cover_oktas` (21 % missing), public holidays (sites span several countries and are
partly anonymised), and any lag shorter than 24 h.
