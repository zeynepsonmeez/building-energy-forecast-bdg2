"""Exploratory analysis of the modelling set.

Uses the TRAINING period (2016) only: what we learn here drives feature and
model choices, so looking at the validation/test periods would leak. The one
exception is the building-type count, which comes from metadata.

Consumption is shown normalised per building (kWh / the building's 2016 mean)
so that buildings of very different size can be compared.

Usage: python -m src.eda
"""
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from src.config import load_config
from src.viz import MUTED, SEQUENTIAL, SERIES, TEXT_SECONDARY, TYPE_COLORS, TYPE_LABELS, plt, save

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load_train(cfg: dict) -> pd.DataFrame:
    df = pd.read_parquet(cfg["paths"]["processed"] / "hourly.parquet")
    start, end = cfg["split"]["train"]
    df = df[(df.timestamp >= start) & (df.timestamp <= end)].copy()
    df["kwh_norm"] = df.kwh / df.groupby("building_id").kwh.transform("mean")
    return df


def fig_building_types(meta: pd.DataFrame, elec_ids: pd.Index, selected: list[str], path) -> pd.Series:
    counts = meta.loc[meta.index.intersection(elec_ids), "primaryspaceusage"].fillna("(missing)").value_counts()
    counts = counts.sort_values()
    fig, ax = plt.subplots(figsize=(9, 6))
    colors = [SERIES[0] if t in selected else MUTED for t in counts.index]
    ax.barh(counts.index, counts.values, color=colors, height=0.7)
    for y, v in enumerate(counts.values):
        ax.text(v + 6, y, f"{v}", va="center", color=TEXT_SECONDARY, fontsize=10)
    ax.set_xlabel("buildings with an electricity meter")
    ax.grid(axis="y", visible=False)
    ax.set_title("Five primary uses cover 90% of the buildings — these are modelled (blue)")
    save(fig, path)
    return counts


def fig_distribution(df: pd.DataFrame, path) -> dict:
    kwh = df.kwh.dropna()
    positive = kwh[kwh > 0]
    building_mean = df.groupby(["space_usage", "building_id"]).kwh.mean().reset_index()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5), gridspec_kw={"width_ratios": [1, 1.3]})
    bins = np.logspace(np.log10(positive.quantile(0.001)), np.log10(positive.max()), 60)
    ax1.hist(positive, bins=bins, color=SERIES[0], edgecolor="#fcfcfb", linewidth=0.5)
    ax1.set_xscale("log")
    ax1.set_xlabel("hourly consumption (kWh, log scale)")
    ax1.set_ylabel("building-hours")
    ax1.set_title("Hourly kWh spans four orders of magnitude")

    rng = np.random.default_rng(0)
    for i, (t, color) in enumerate(TYPE_COLORS.items()):
        vals = building_mean.loc[building_mean.space_usage == t, "kwh"]
        ax2.scatter(vals, i + rng.uniform(-0.18, 0.18, len(vals)), s=22, color=color, alpha=0.85)
        ax2.plot([vals.median()] * 2, [i - 0.3, i + 0.3], color=TEXT_SECONDARY, linewidth=2)
    ax2.set_yticks(range(len(TYPE_COLORS)), [TYPE_LABELS[t] for t in TYPE_COLORS])
    ax2.set_xscale("log")
    ax2.set_xlabel("building's mean hourly kWh (log scale) · bar = median")
    ax2.grid(axis="y", visible=False)
    ax2.set_title("Buildings differ 100–1,000× in size within a type")
    fig.tight_layout()
    save(fig, path)
    return {"skew": float(kwh.skew()), "p50": float(kwh.median()), "p99": float(kwh.quantile(0.99)),
            "max": float(kwh.max())}


def fig_daily_profile(df: pd.DataFrame, path) -> pd.DataFrame:
    prof = df.groupby(["space_usage", "is_weekend", "hour"]).kwh_norm.mean().unstack("is_weekend")
    fig, axes = plt.subplots(1, 5, figsize=(16, 3.8), sharey=True)
    for ax, t in zip(axes, TYPE_COLORS):
        p = prof.loc[t]
        ax.plot(p.index, p[False], color=SERIES[0], label="weekday")
        ax.plot(p.index, p[True], color=SERIES[1], label="weekend")
        ax.set_title(TYPE_LABELS[t], fontsize=11)
        ax.set_xticks([0, 6, 12, 18, 23])
        ax.set_xlabel("hour of day")
    axes[0].set_ylabel("kWh / building's mean")
    axes[0].legend(loc="upper left")
    fig.suptitle("Offices and schools follow the working day; lodging barely changes at weekends",
                 x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    save(fig, path)
    # weekend-to-weekday ratio of mean daytime (8-18 h) use
    day = df[df.hour.between(8, 18)].groupby(["space_usage", "is_weekend"]).kwh_norm.mean().unstack()
    return (day[True] / day[False]).rename("weekend_to_weekday_daytime")


def fig_month_hour(df: pd.DataFrame, path) -> None:
    grid = df.groupby(["month", "hour"]).kwh_norm.mean().unstack("hour")
    cmap = LinearSegmentedColormap.from_list("seq", SEQUENTIAL)
    fig, ax = plt.subplots(figsize=(12, 5.5))
    im = ax.imshow(grid.values, aspect="auto", cmap=cmap)
    ax.set_yticks(range(12), MONTHS)
    ax.set_xticks(range(0, 24, 2), range(0, 24, 2))
    ax.set_xlabel("hour of day")
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    cbar = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cbar.set_label("kWh / building's mean", color=TEXT_SECONDARY)
    cbar.outline.set_visible(False)
    ax.set_title("Daytime dominates all year; the heaviest hours are Jun–Sep afternoons (200 buildings, 2016)")
    save(fig, path)


def fig_monthly_by_type(df: pd.DataFrame, path) -> pd.DataFrame:
    monthly = df.groupby(["space_usage", "month"]).kwh_norm.mean().unstack("space_usage")
    fig, ax = plt.subplots(figsize=(11, 5))
    for t, color in TYPE_COLORS.items():
        ax.plot(monthly.index, monthly[t], color=color, marker="o", markersize=5, label=TYPE_LABELS[t])
    ax.set_xticks(range(1, 13), MONTHS)
    ax.set_ylabel("kWh / building's mean")
    ax.axhline(1, color=MUTED, linewidth=1, linestyle="--")
    ax.legend(ncol=5, loc="upper left", bbox_to_anchor=(0, -0.08))
    ax.set_title("Summer lifts public services and entertainment; schools dip in July, peak in September")
    save(fig, path)
    season = df.groupby(["space_usage", "season"]).kwh_norm.mean().unstack()
    return (season["summer"] / season["winter"]).rename("summer_to_winter")


def fig_temperature(df: pd.DataFrame, path) -> pd.Series:
    daily = (df.assign(date=df.timestamp.dt.date)
               .groupby(["space_usage", "building_id", "date"])
               .agg(kwh_norm=("kwh_norm", "mean"), temp=("air_temp_c", "mean")).dropna())
    daily["temp_bin"] = (daily.temp // 2) * 2 + 1
    curve = daily.groupby(["space_usage", "temp_bin"]).kwh_norm.agg(["median", "size"])
    # sort: unstack appends bins that only one type has (e.g. -13 °C) at the end
    curve = curve[curve["size"] >= 50]["median"].unstack("space_usage").sort_index()
    fig, ax = plt.subplots(figsize=(11, 5))
    for t, color in TYPE_COLORS.items():
        s = curve[t].dropna()
        ax.plot(s.index, s, color=color, label=TYPE_LABELS[t])
    ax.set_xlabel("daily mean outdoor temperature (°C, 2 °C bins)")
    ax.set_ylabel("daily kWh / building's mean (median)")
    ax.axhline(1, color=MUTED, linewidth=1, linestyle="--")
    ax.legend(ncol=5, loc="upper left", bbox_to_anchor=(0, -0.12))
    ax.set_title("Cooling drives use above ~20 °C in public services and entertainment; others barely respond")
    save(fig, path)
    # The response is a threshold, not a straight line, so compare hot days with mild days
    hot = daily[daily.temp >= 24].groupby("space_usage").kwh_norm.mean()
    mild = daily[daily.temp.between(10, 18)].groupby("space_usage").kwh_norm.mean()
    return (hot / mild).rename("hot_to_mild_days")


def fig_autocorrelation(df: pd.DataFrame, path) -> pd.Series:
    wide = df.pivot(index="timestamp", columns="building_id", values="kwh")
    lags = range(1, 24 * 8 + 1)
    acf = pd.DataFrame({lag: wide.apply(lambda s: s.autocorr(lag)) for lag in lags})
    med = acf.median()
    q25, q75 = acf.quantile(0.25), acf.quantile(0.75)
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.fill_between(med.index, q25, q75, color=SEQUENTIAL[0], label="middle 50% of buildings")
    ax.plot(med.index, med, color=SERIES[0], label="median building")
    for lag in (24, 168):
        ax.axvline(lag, color=SERIES[1], linewidth=1, linestyle="--")
        ax.text(lag + 3, 0.97, f"lag {lag} h · r = {med[lag]:.2f}", va="top", color=TEXT_SECONDARY, fontsize=10)
    ax.set_xticks(range(0, 24 * 8 + 1, 24))
    ax.set_xlabel("lag (hours)")
    ax.set_ylabel("autocorrelation of kWh")
    ax.set_ylim(0, 1)
    ax.legend(loc="lower left")
    ax.set_title("Yesterday and last week, same hour, still predict today well (2016)")
    save(fig, path)
    return med.loc[[1, 24, 168]]


def eda() -> None:
    cfg = load_config()
    raw, figs, tables = cfg["paths"]["raw"], cfg["paths"]["figures"], cfg["paths"]["tables"]
    df = load_train(cfg)

    meta = pd.read_csv(raw / "metadata.csv", index_col="building_id")
    elec_ids = pd.read_csv(raw / "electricity.csv", nrows=0).columns.drop("timestamp")
    counts = fig_building_types(meta, elec_ids, cfg["selection"]["space_usages"], figs / "02_building_types.png")
    dist = fig_distribution(df, figs / "02_consumption_distribution.png")
    weekend = fig_daily_profile(df, figs / "02_daily_profile.png")
    fig_month_hour(df, figs / "02_month_hour_heatmap.png")
    summer = fig_monthly_by_type(df, figs / "02_monthly_by_type.png")
    temp = fig_temperature(df, figs / "02_temperature_response.png")
    acf = fig_autocorrelation(df, figs / "02_autocorrelation.png")

    per_type = pd.concat([weekend, summer, temp], axis=1).rename(index=TYPE_LABELS).round(2)
    share = counts[cfg["selection"]["space_usages"]].sum() / counts.sum() * 100
    lines = [
        "# Exploratory analysis (training period 2016)",
        "",
        "## Consumption distribution",
        "",
        f"- Hourly kWh: median {dist['p50']:.1f}, 99th percentile {dist['p99']:.0f}, max {dist['max']:.0f}; "
        f"skewness {dist['skew']:.1f} (strongly right-skewed → model log1p(kWh))",
        f"- The five modelled primary uses cover {share:.0f}% of the 1,578 metered buildings",
        "",
        "## Per building type (normalised consumption)",
        "",
        per_type.reset_index(names="type").to_markdown(index=False),
        "",
        "- weekend_to_weekday_daytime: mean 08–18 h use at weekends ÷ weekdays",
        "- summer_to_winter: mean use Jun–Aug ÷ Dec–Feb",
        "- hot_to_mild_days: mean daily use on days ≥ 24 °C ÷ days 10–18 °C",
        "",
        "## Autocorrelation of hourly kWh (median building)",
        "",
        f"- lag 1 h: {acf[1]:.2f} · lag 24 h: {acf[24]:.2f} · lag 168 h: {acf[168]:.2f}",
        "",
    ]
    out = tables / "02_eda_summary.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"table   {out}")


main = eda  # common entry point used by run_all.py


if __name__ == "__main__":
    eda()
