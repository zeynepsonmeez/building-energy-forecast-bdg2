"""Baselines every model has to beat, scored on the validation period.

- Dummy:          DummyRegressor(strategy="mean") — one constant, the training mean
- Seasonal naive: the same hour one week earlier (EDA: weekly autocorrelation peak)

Usage: python -m src.models.baselines
"""
import matplotlib.dates as mdates
import pandas as pd
from sklearn.dummy import DummyRegressor

from src.config import load_config
from src.evaluate import by_group, evaluate
from src.features import TARGET, load_features, split
from src.viz import MUTED, SERIES, TYPE_LABELS, plt, save


def seasonal_naive(df: pd.DataFrame, train: pd.DataFrame) -> pd.Series:
    """Same hour last week; if that reading is missing, same hour yesterday;
    if both are missing, the building's training mean."""
    fallback = df.building_id.map(train.groupby("building_id", observed=True)[TARGET].mean())
    return df.lag_168.fillna(df.lag_24).fillna(fallback)


def fit_dummy(train: pd.DataFrame) -> DummyRegressor:
    t = train[train[TARGET].notna()]
    return DummyRegressor(strategy="mean").fit(t[["hour"]], t[TARGET])


def plot_week(valid: pd.DataFrame, building: str, path) -> None:
    week = valid[(valid.building_id == building) & (valid.timestamp >= "2017-03-06")
                 & (valid.timestamp < "2017-03-20")]
    fig, ax = plt.subplots(figsize=(12, 4.2))
    ax.plot(week.timestamp, week[TARGET], color=SERIES[0], label="actual")
    ax.plot(week.timestamp, week.pred_seasonal_naive, color=SERIES[1], label="seasonal naive (last week)")
    ax.plot(week.timestamp, week.pred_dummy, color=MUTED, linestyle="--", label="dummy (training mean)")
    ax.set_ylabel("kWh")
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))
    ax.legend(ncol=3, loc="upper left", bbox_to_anchor=(0, -0.12))
    usage = TYPE_LABELS[str(week.space_usage.iloc[0])]
    ax.set_title(f"Seasonal naive copies last week, so it misses a change in routine for a full week "
                 f"({building}, {usage})", fontsize=12)
    save(fig, path)


def main() -> None:
    cfg = load_config()
    parts = split(load_features(cfg), cfg)
    train, valid = parts["train"], parts["valid"].copy()  # the test period is not touched here

    dummy = fit_dummy(train)
    valid["pred_dummy"] = dummy.predict(valid[["hour"]])
    valid["pred_seasonal_naive"] = seasonal_naive(valid, train)

    results = pd.DataFrame({
        "Dummy (training mean)": evaluate(valid, "pred_dummy"),
        "Seasonal naive (same hour last week)": evaluate(valid, "pred_seasonal_naive"),
    }).T
    per_type = by_group(valid, "pred_seasonal_naive", "space_usage").rename(index=TYPE_LABELS)

    tables = cfg["paths"]["tables"]
    lines = [
        "# Baselines — validation period (2017-01-01 to 2017-06-30)",
        "",
        f"Scored on {valid[TARGET].notna().sum():,} building-hours with an observed target.",
        "",
        results.reset_index(names="model").to_markdown(index=False, floatfmt=".2f"),
        "",
        "## Seasonal naive by building type",
        "",
        per_type.reset_index(names="type").to_markdown(index=False, floatfmt=".2f"),
        "",
    ]
    (tables / "03_baselines_validation.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"table   {tables / '03_baselines_validation.md'}")
    print(results.round(2).to_string())

    # Example week: the median building by seasonal-naive error
    errs = valid.dropna(subset=[TARGET]).groupby("building_id", observed=True).apply(
        lambda g: (g[TARGET] - g.pred_seasonal_naive).abs().mean() / g[TARGET].mean())
    typical = errs.sort_values().index[len(errs) // 2]
    plot_week(valid, typical, cfg["paths"]["figures"] / "03_baseline_example_week.png")


if __name__ == "__main__":
    main()
