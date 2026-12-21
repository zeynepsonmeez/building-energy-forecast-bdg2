"""Leakage checks on the feature table. Run: python -m pytest

They verify the claims the method rests on:
  - every past-consumption feature only uses readings >= 24 h before the target hour,
  - no feature is the target or a same-hour reading,
  - train / validation / test are disjoint and in time order.
"""
import numpy as np
import pandas as pd
import pytest

from src.config import load_config
from src.features import TARGET, feature_sets, history_columns, load_features, split

CFG = load_config()


@pytest.fixture(scope="module")
def df():
    return load_features(CFG)


@pytest.fixture(scope="module")
def sample(df):
    # a few buildings are enough and keep the tests fast
    ids = df.building_id.drop_duplicates().sample(5, random_state=0)
    return df[df.building_id.isin(ids)].sort_values(["building_id", "timestamp"])


def test_lags_are_at_least_the_horizon():
    assert min(CFG["features"]["lags"]) >= CFG["features"]["horizon_hours"]


@pytest.mark.parametrize("lag", CFG["features"]["lags"])
def test_lag_equals_reading_exactly_lag_hours_earlier(sample, lag):
    for _, g in sample.groupby("building_id", observed=True):
        raw = g.set_index("timestamp").kwh_raw
        expected = raw.reindex(g.timestamp - pd.Timedelta(hours=lag)).to_numpy()
        np.testing.assert_allclose(g[f"lag_{lag}"].to_numpy(), expected, rtol=1e-6, equal_nan=True)


def test_rolling_mean_ends_at_the_horizon(sample):
    f = CFG["features"]
    col = f"mean_{f['rolling_hours']}h_lag_{f['horizon_hours']}"
    g = sample[sample.building_id == sample.building_id.iloc[0]].set_index("timestamp")
    t = g.index[2000]
    window = g.kwh_raw.loc[t - pd.Timedelta(hours=f["horizon_hours"] + f["rolling_hours"] - 1):
                           t - pd.Timedelta(hours=f["horizon_hours"])]
    assert len(window) == f["rolling_hours"]
    assert g.loc[t, col] == pytest.approx(window.mean(), rel=1e-5)


def test_every_consumption_input_is_complete_at_the_issue_time(sample):
    """Forecasts for day D are issued at 00:00 of D. A timestamp marks the start of its hour, so a
    reading taken at time s is complete at s + 1 h; that must be no later than 00:00 of the target's day.
    Covers the consumption lags and the rolling mean. Weather inputs are observed values standing in for a
    day-ahead weather forecast (a documented limitation), so they are not covered here."""
    f = CFG["features"]
    issue = sample.timestamp.dt.normalize()  # 00:00 of the target day
    shortest_lookback = min(f["lags"] + [f["horizon_hours"]])  # the rolling mean also ends horizon_hours back
    newest_input_end = sample.timestamp - pd.Timedelta(hours=shortest_lookback) + pd.Timedelta(hours=1)
    assert (newest_input_end <= issue).all()
    # and the latest target hour of a day (23:00) uses exactly the last complete hour before issue
    late = sample[sample.timestamp.dt.hour == 23]
    assert ((late.timestamp - pd.Timedelta(hours=shortest_lookback - 1)) == late.timestamp.dt.normalize()).all()


def test_features_never_include_the_target_or_same_hour_reading():
    for cols in feature_sets(CFG).values():
        assert TARGET not in cols and "kwh_raw" not in cols


def test_history_set_differs_only_by_past_consumption():
    sets = feature_sets(CFG)
    assert set(sets["with_history"]) - set(sets["no_history"]) == set(history_columns(CFG))


def test_splits_are_disjoint_and_ordered(df):
    parts = split(df, CFG)
    assert parts["train"].timestamp.max() < parts["valid"].timestamp.min()
    assert parts["valid"].timestamp.max() < parts["test"].timestamp.min()
    assert sum(len(p) for p in parts.values()) == len(df)
