"""Feature engineering and the chronological split.

Two feature sets answer the research question:
  - no_history:   calendar + building + weather
  - with_history: the same plus past consumption (every lag >= 24 h)

Past consumption is taken from `kwh_raw`, the reading as the meter reported it,
not from the cleaned target. The cleaning rules look at whole runs of readings
(e.g. "zero for >= 24 h"), so whether an hour gets cleaned can depend on later
hours; a forecaster running live would only have the raw feed.

Usage: python -m src.features   (writes data/processed/features.parquet)
"""
import numpy as np
import pandas as pd

from src.config import load_config

CALENDAR = ["hour", "day_of_week", "month", "is_weekend"]
BUILDING_CATEGORICAL = ["space_usage", "site_id"]
BUILDING_NUMERIC = ["log_floor_area"]
WEATHER = ["air_temp_c", "dew_temp_c", "wind_speed_ms", "cooling_degree", "heating_degree", "air_temp_mean_24h"]
TARGET = "kwh"
ID_COLUMNS = ["building_id", "timestamp"]


def history_columns(cfg: dict) -> list[str]:
    f = cfg["features"]
    return [f"lag_{h}" for h in f["lags"]] + [f"mean_{f['rolling_hours']}h_lag_{f['horizon_hours']}"]


def feature_sets(cfg: dict) -> dict[str, list[str]]:
    base = CALENDAR + BUILDING_CATEGORICAL + BUILDING_NUMERIC + WEATHER
    return {"no_history": base, "with_history": base + history_columns(cfg)}


def build_features(hourly: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    f = cfg["features"]
    df = hourly.sort_values(ID_COLUMNS).reset_index(drop=True)
    by_building = df.groupby("building_id", sort=False)

    # Calendar and building
    df["is_weekend"] = df.is_weekend.astype("int8")
    df["log_floor_area"] = np.log(df.floor_area_m2)

    # Weather: observed values stand in for a day-ahead weather forecast (stated as a limitation)
    df["cooling_degree"] = (df.air_temp_c - f["cooling_base_c"]).clip(lower=0)
    df["heating_degree"] = (f["heating_base_c"] - df.air_temp_c).clip(lower=0)
    df["air_temp_mean_24h"] = by_building.air_temp_c.transform(lambda s: s.rolling(24, min_periods=12).mean())

    # Past consumption. The table holds a complete hourly grid per building (checked below),
    # so shifting by n rows within a building is exactly n hours back.
    hours_per_building = by_building.size()
    assert hours_per_building.nunique() == 1, "every building needs the same complete hourly grid"
    for lag in f["lags"]:
        assert lag >= f["horizon_hours"], f"lag {lag} h is shorter than the forecast horizon"
        df[f"lag_{lag}"] = by_building.kwh_raw.shift(lag)
    window, offset = f["rolling_hours"], f["horizon_hours"]
    df[f"mean_{window}h_lag_{offset}"] = by_building.kwh_raw.transform(
        lambda s: s.shift(offset).rolling(window, min_periods=window // 2).mean())

    float_cols = df.select_dtypes("float64").columns
    df[float_cols] = df[float_cols].astype("float32")
    for c in BUILDING_CATEGORICAL + ["season"]:
        df[c] = df[c].astype("category")
    return df


def split(df: pd.DataFrame, cfg: dict) -> dict[str, pd.DataFrame]:
    """Chronological train / valid / test, using the bounds in the config."""
    parts = {}
    for name, (start, end) in cfg["split"].items():
        parts[name] = df[(df.timestamp >= start) & (df.timestamp <= end)]
    return parts


def load_features(cfg: dict | None = None) -> pd.DataFrame:
    cfg = cfg or load_config()
    return pd.read_parquet(cfg["paths"]["processed"] / "features.parquet")


def main() -> None:
    cfg = load_config()
    hourly = pd.read_parquet(cfg["paths"]["processed"] / "hourly.parquet")
    df = build_features(hourly, cfg)
    out = cfg["paths"]["processed"] / "features.parquet"
    df.to_parquet(out, index=False)
    print(f"written {out}  ({len(df):,} rows, {df.shape[1]} columns)")


if __name__ == "__main__":
    main()
