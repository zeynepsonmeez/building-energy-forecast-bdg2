"""Where and when the best model fails, on the saved test-period predictions.

Reads data/processed/test_predictions.parquet (written once by
src.models.final_evaluation); no model is refitted and nothing is re-predicted.
Relative error = sum |actual - predicted| / sum actual, so large and small
buildings count by their consumption rather than by row count.

Usage: python -m src.error_analysis
"""
import matplotlib.dates as mdates
import numpy as np
import pandas as pd

from src.config import load_config
from src.features import TARGET
from src.models.final_evaluation import BEST, NAIVE, per_building
from src.viz import MUTED, SEQUENTIAL, SERIES, TEXT_SECONDARY, TYPE_COLORS, TYPE_LABELS, plt, save

P_BEST, P_NAIVE = f"pred_{BEST}", f"pred_{NAIVE}"


def relative_error(g: pd.DataFrame, pred: str) -> float:
    return float((g[TARGET] - g[pred]).abs().sum() / g[TARGET].sum() * 100)


def by(df: pd.DataFrame, keys) -> pd.DataFrame:
    return df.groupby(keys, observed=True).apply(
        lambda g: pd.Series({BEST: relative_error(g, P_BEST), NAIVE: relative_error(g, P_NAIVE),
                             "bias %": float((g[TARGET] - g[P_BEST]).sum() / g[TARGET].sum() * 100)}))


def plot_actual_vs_predicted(d: pd.DataFrame, path) -> None:
    fig, ax = plt.subplots(figsize=(7, 6.5))
    x, y = d[TARGET].clip(lower=0.1), d[P_BEST].clip(lower=0.1)
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    hb = ax.hexbin(x, y, gridsize=70, xscale="log", yscale="log", bins=None, norm=LogNorm(), mincnt=1,
                   cmap=LinearSegmentedColormap.from_list("seq", SEQUENTIAL))
    lim = [0.1, max(x.max(), y.max()) * 1.2]
    ax.plot(lim, lim, color=SERIES[1], linewidth=1.2, linestyle="--")
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_xlabel("actual kWh (log scale)")
    ax.set_ylabel("predicted kWh (log scale)")
    cbar = fig.colorbar(hb, ax=ax, fraction=0.04, pad=0.02)
    cbar.set_label("building-hours", color=TEXT_SECONDARY)
    cbar.outline.set_visible(False)
    r = np.corrcoef(np.log1p(d[TARGET]), np.log1p(d[P_BEST]))[0, 1]
    ax.text(0.03, 0.97, f"{len(d):,} test hours · r(log) = {r:.3f}\ndashed = perfect forecast",
            transform=ax.transAxes, va="top", color=TEXT_SECONDARY, fontsize=10)
    ax.set_title("Actual vs predicted, test period (Random Forest with history)", fontsize=12)
    save(fig, path)


def plot_by_type(t: pd.DataFrame, path) -> None:
    t = t.rename(index=TYPE_LABELS).sort_values(BEST)
    y = np.arange(len(t))
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.barh(y + 0.19, t[NAIVE], height=0.36, color=MUTED, label=NAIVE)
    ax.barh(y - 0.19, t[BEST], height=0.36, color=SERIES[1], label=BEST)
    for yy, v in zip(y, t[BEST]):
        ax.text(v + 0.4, yy - 0.19, f"{v:.1f}%", va="center", color=TEXT_SECONDARY, fontsize=10)
    ax.set_yticks(y, t.index)
    ax.set_xlabel("relative error, test period (sum |error| / sum actual, %)")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="lower right")
    ax.set_title("Entertainment and office are hardest to forecast; education is easiest")
    save(fig, path)


def plot_by_hour(h: pd.DataFrame, path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.2), sharey=True)
    for ax, (weekend, label) in zip(axes, [(0, "weekdays"), (1, "weekends")]):
        part = h.xs(weekend, level="is_weekend")
        ax.plot(part.index, part[NAIVE], color=MUTED, label=NAIVE)
        ax.plot(part.index, part[BEST], color=SERIES[1], label=BEST)
        ax.set_xticks([0, 6, 12, 18, 23])
        ax.set_xlabel("hour of day")
        ax.set_title(label, fontsize=11)
    axes[0].set_ylim(0, h[[BEST, NAIVE]].to_numpy().max() * 1.1)  # shared y axis: one limit for both panels
    axes[0].set_ylabel("relative error %")
    axes[0].legend(loc="upper left")
    fig.suptitle("Errors are largest during working hours and lowest at night", x=0.01, ha="left",
                 fontweight="bold")
    fig.tight_layout()
    save(fig, path)


def plot_daily(daily: pd.DataFrame, worst: pd.DataFrame, path) -> None:
    fig, ax = plt.subplots(figsize=(13, 4.6))
    ax.plot(daily.index, daily[NAIVE], color=MUTED, linewidth=1.2, label=NAIVE)
    ax.plot(daily.index, daily[BEST], color=SERIES[1], label=BEST)
    labelled = []
    for date, row in worst.iterrows():  # label the worst days, skipping ones next to an already labelled day
        if len(labelled) == 3 or any(abs((date - other).days) <= 3 for other in labelled):
            continue
        labelled.append(date)
        ax.annotate(f"{date:%d %b}", (date, row[BEST]), xytext=(0, 8), textcoords="offset points",
                    ha="center", color=TEXT_SECONDARY, fontsize=9)
    ax.set_ylabel("relative error % (all buildings, per day)")
    ax.set_ylim(bottom=0)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))
    ax.legend(loc="upper left")
    ax.set_title("Worst days: US Thanksgiving week and single-campus events — the model has no holiday input")
    save(fig, path)


def plot_examples(d: pd.DataFrame, ids: dict[str, str], path) -> None:
    fig, axes = plt.subplots(len(ids), 1, figsize=(12, 2.9 * len(ids)))
    for ax, (label, b) in zip(axes, ids.items()):
        g = d[(d.building_id == b) & (d.timestamp >= "2017-10-09") & (d.timestamp < "2017-10-23")]
        ax.plot(g.timestamp, g[TARGET], color=SERIES[0], label="actual")
        ax.plot(g.timestamp, g[P_BEST], color=SERIES[1], label=BEST)
        ax.plot(g.timestamp, g[P_NAIVE], color=MUTED, linewidth=1, linestyle="--", label=NAIVE)
        usage = TYPE_LABELS[str(g.space_usage.iloc[0])]
        ax.set_title(f"{label}: {b} ({usage})", fontsize=11)
        ax.set_ylabel("kWh")
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))
    axes[-1].legend(ncol=3, loc="upper left", bbox_to_anchor=(0, -0.18))
    fig.suptitle("Two test weeks: a well-predicted, a typical and the worst-predicted building", x=0.01, ha="left",
                 fontweight="bold")
    fig.tight_layout()
    save(fig, path)


def main() -> None:
    cfg = load_config()
    tables, figures = cfg["paths"]["tables"], cfg["paths"]["figures"]
    hourly = pd.read_parquet(cfg["paths"]["processed"] / "hourly.parquet", columns=["building_id", "timestamp", "kwh"])
    train_mean = hourly[hourly.timestamp < "2017-01-01"].groupby("building_id").kwh.mean()
    d = pd.read_parquet(cfg["paths"]["processed"] / "test_predictions.parquet")
    d = d[d[TARGET].notna()].copy()
    d["date"] = d.timestamp.dt.normalize()

    by_type = by(d, "space_usage")
    by_hour = by(d, ["is_weekend", "hour"])
    daily = by(d, "date")
    worst_days = daily.sort_values(BEST, ascending=False).head(10)
    worst_days["weekday"] = worst_days.index.day_name()

    stats = per_building(d, P_BEST)
    naive_stats = per_building(d, P_NAIVE)
    info = d.drop_duplicates("building_id").set_index("building_id")[["space_usage", "site_id"]]
    test_mean = d.groupby("building_id", observed=True)[TARGET].mean()
    buildings = pd.DataFrame({
        "type": info.space_usage.astype(str).map(TYPE_LABELS),
        "site": info.site_id.astype(str),
        "CV(RMSE) %": stats.cv_rmse,
        "naive CV(RMSE) %": naive_stats.cv_rmse,
        "NMBE %": stats.nmbe,
        "test ÷ 2016 mean": test_mean / train_mean.reindex(test_mean.index),
        "test hours scored": stats.n,
    }).sort_values("CV(RMSE) %", ascending=False)
    # share of a building's absolute error that falls in its single worst week
    weekly = d.assign(week=d.timestamp.dt.to_period("W")).assign(abs_err=lambda x: (x[TARGET] - x[P_BEST]).abs())
    wk = weekly.groupby(["building_id", "week"], observed=True).abs_err.sum()
    buildings["worst week share of error %"] = (wk.groupby(level=0).max() / wk.groupby(level=0).sum() * 100)

    ranked = buildings.index
    examples = {"well predicted (10th percentile)": ranked[int(len(ranked) * 0.9)],
                "typical (median)": ranked[len(ranked) // 2],
                "poorly predicted (worst)": ranked[0]}

    fmt = lambda df: df.to_markdown(floatfmt=".1f")  # noqa: E731
    lines = [
        "# Error analysis — test period, Random Forest with history",
        "",
        "Relative error = sum |actual − predicted| / sum actual (%). Bias = sum(actual − predicted) / sum actual "
        "(positive = under-prediction).",
        "",
        "## By building type", "", fmt(by_type.rename(index=TYPE_LABELS)), "",
        "## By hour (weekday / weekend)", "", fmt(by_hour.unstack("is_weekend")), "",
        "## Ten worst days (all buildings pooled)", "", fmt(worst_days), "",
        "## Ten worst buildings", "", fmt(buildings.head(10)), "",
        f"Median over all buildings: CV(RMSE) {buildings['CV(RMSE) %'].median():.1f} %, "
        f"worst-week share of error {buildings['worst week share of error %'].median():.1f} % "
        f"(an even spread over the ~26 test weeks would be ~4 %).", "",
        "## Example buildings in the figure", "",
        "\n".join(f"- {k}: {v}" for k, v in examples.items()), "",
    ]
    (tables / "06_error_analysis.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"table   {tables / '06_error_analysis.md'}")

    plot_actual_vs_predicted(d, figures / "06_actual_vs_predicted.png")
    plot_by_type(by_type, figures / "06_error_by_type.png")
    plot_by_hour(by_hour, figures / "06_error_by_hour.png")
    plot_daily(daily, worst_days, figures / "06_error_by_day.png")
    plot_examples(d, examples, figures / "06_example_buildings.png")


if __name__ == "__main__":
    main()
