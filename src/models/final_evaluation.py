"""Final, one-time evaluation on the held-out test period (2017-07-01 to 2017-12-31).

The models keep the settings chosen on the validation period and are refitted on
training + validation data (2016 and 2017 H1). Nothing about model choice may
change after this script has been run: the test period is used once.

Also produces:
  - bootstrap 95 % confidence intervals, resampling buildings (hours of one building
    are not independent, so resampling hours would make the intervals too narrow),
  - per-building comparison with the seasonal naive ("better in N of 200 buildings"),
  - error by month of the test period,
  - ASHRAE Guideline 14 hourly criteria per building (CV(RMSE) <= 30 %, |NMBE| <= 10 %),
  - test predictions for the error analysis (data/processed/test_predictions.parquet).

Usage: python -m src.models.final_evaluation
"""
import os

from src.config import ROOT, load_config

os.environ.setdefault("JOBLIB_TEMP_FOLDER", str(ROOT / "data" / "tmp"))

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.base import clone  # noqa: E402

from src.evaluate import evaluate  # noqa: E402
from src.features import TARGET, feature_sets, load_features, split  # noqa: E402
from src.models.baselines import fit_dummy  # noqa: E402
from src.models.train import PROFILE, add_profile  # noqa: E402
from src.viz import MUTED, SERIES, TEXT_SECONDARY, TYPE_COLORS, TYPE_LABELS, plt, save  # noqa: E402

# label -> (saved model file, feature set, uses the type x hour x weekend profile column)
MODELS = {
    "Random Forest (with history)": ("random_forest_with_history", "with_history", False),
    "Ridge (with history)": ("ridge_with_history", "with_history", True),
    "Random Forest (no history)": ("random_forest_no_history", "no_history", False),
    "Ridge (no history)": ("ridge_no_history", "no_history", True),
}
BEST, NAIVE = "Random Forest (with history)", "Seasonal naive (last week)"


def naive(df: pd.DataFrame, history: pd.DataFrame, first: str, second: str) -> pd.Series:
    """A lagged reading, falling back to another lag, then to the building's mean."""
    fallback = df.building_id.map(history.groupby("building_id", observed=True)[TARGET].mean())
    return df[first].fillna(df[second]).fillna(fallback)


def per_building(d: pd.DataFrame, pred: str) -> pd.DataFrame:
    """Sufficient statistics per building, so bootstrap metrics are quick to recompute."""
    e = d[TARGET] - d[pred]
    g = pd.DataFrame({"building_id": d.building_id, "n": 1, "abs": e.abs(), "sq": e ** 2, "err": e, "y": d[TARGET]})
    s = g.groupby("building_id", observed=True).sum()
    s["cv_rmse"] = np.sqrt(s.sq / s.n) / (s.y / s.n) * 100
    s["nmbe"] = s.err / s.y * 100  # positive = model under-predicts
    return s


def bootstrap(stats: dict[str, pd.DataFrame], reps: int, seed: int) -> dict[str, dict[str, np.ndarray]]:
    """Resample buildings with replacement; return replicate values of MAE, RMSE, median CV(RMSE)."""
    buildings = next(iter(stats.values())).index
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(buildings), size=(reps, len(buildings)))
    weights = np.stack([np.bincount(row, minlength=len(buildings)) for row in idx])
    out = {}
    for name, s in stats.items():
        s = s.loc[buildings]
        out[name] = {
            "MAE": weights @ s["abs"].to_numpy() / (weights @ s.n.to_numpy()),
            "RMSE": np.sqrt(weights @ s.sq.to_numpy() / (weights @ s.n.to_numpy())),
            "median CV": np.median(s.cv_rmse.to_numpy()[idx], axis=1),
        }
    return out


def ci(x: np.ndarray) -> str:
    lo, hi = np.percentile(x, [2.5, 97.5])
    return f"[{lo:.2f}, {hi:.2f}]"


def model_color(name: str) -> str:
    if "naive" in name.lower() or "Dummy" in name:
        return MUTED
    return SERIES[1] if "with history" in name else SERIES[0]


def plot_test_comparison(results: pd.DataFrame, boots: dict, path) -> None:
    order = results["median building CV(RMSE) %"].sort_values(ascending=False).index.drop("Dummy (training mean)")
    fig, ax = plt.subplots(figsize=(10, 4.8))
    for y, name in enumerate(order):
        lo, hi = np.percentile(boots[name]["median CV"], [2.5, 97.5])
        mid = results.loc[name, "median building CV(RMSE) %"]
        ax.plot([lo, hi], [y, y], color=model_color(name), linewidth=2.5, solid_capstyle="round")
        ax.scatter([mid], [y], s=70, color=model_color(name), zorder=3, edgecolor="#fcfcfb", linewidth=1.5)
        ax.text(hi + 0.6, y, f"{mid:.1f}%  [{lo:.1f}–{hi:.1f}]", va="center", color=TEXT_SECONDARY, fontsize=10)
    ax.set_yticks(range(len(order)), order)
    ax.set_xlabel("median per-building CV(RMSE), test period · line = 95% bootstrap interval (lower is better)")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(left=0)
    ax.set_title("Test period: the Random Forest with history clears both naive baselines (95% intervals)")
    save(fig, path)


def plot_building_scatter(stats: dict, types: pd.Series, path) -> int:
    a, b = stats[NAIVE].cv_rmse, stats[BEST].cv_rmse.reindex(stats[NAIVE].index)
    better = int((b < a).sum())
    fig, ax = plt.subplots(figsize=(7.5, 7))
    for t, color in TYPE_COLORS.items():
        ids = types[types == t].index.intersection(a.index)
        ax.scatter(a[ids], b[ids], s=26, color=color, alpha=0.85, label=TYPE_LABELS[t])
    lim = [min(a.min(), b.min()) * 0.8, max(a.max(), b.max()) * 1.2]
    ax.plot(lim, lim, color=MUTED, linestyle="--", linewidth=1)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_xlabel("seasonal naive — CV(RMSE) % per building")
    ax.set_ylabel("Random Forest with history — CV(RMSE) %")
    ax.text(0.03, 0.97, f"below the line = model better\n{better} of {len(a)} buildings",
            transform=ax.transAxes, va="top", color=TEXT_SECONDARY, fontsize=11)
    ax.legend(loc="lower right")
    ax.set_title(f"Random Forest with history beats the seasonal naive in {better} of {len(a)} buildings", fontsize=12)
    save(fig, path)
    return better


def plot_monthly(monthly: pd.DataFrame, path) -> None:
    fig, ax = plt.subplots(figsize=(10, 4.8))
    for name in monthly.columns:
        ax.plot(monthly.index, monthly[name], color=model_color(name), marker="o", markersize=5, label=name,
                linestyle="--" if "Ridge" in name else "-")
    ax.set_xticks(monthly.index, ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_ylabel("median per-building CV(RMSE) %")
    ax.set_ylim(bottom=0)
    ax.legend(ncol=2, loc="upper left", bbox_to_anchor=(0, -0.1))
    ax.set_title("The models with past consumption lead in every month of the test period")
    save(fig, path)


def main() -> None:
    cfg = load_config()
    ev = cfg["evaluation"]
    tables, figures = cfg["paths"]["tables"], cfg["paths"]["figures"]
    sets = feature_sets(cfg)

    parts = split(add_profile(load_features(cfg)), cfg)
    history = pd.concat([parts["train"], parts["valid"]])
    history = history[history[TARGET].notna()]
    test = parts["test"].copy()

    # Baselines: fitted / looked up on train + validation only
    test["pred_Dummy (training mean)"] = fit_dummy(history).predict(test[["hour"]])
    test[f"pred_{NAIVE}"] = naive(test, history, "lag_168", "lag_24")
    test["pred_Naive (same hour yesterday)"] = naive(test, history, "lag_24", "lag_168")

    # Models: same hyperparameters as chosen on validation, refitted on train + validation
    chosen = []
    for name, (file, set_name, ridge) in MODELS.items():
        cols = sets[set_name] + ([PROFILE] if ridge else [])
        model = clone(joblib.load(ROOT / "models" / f"{file}.joblib"))
        params = {k: v for k, v in model.get_params().items() if k.endswith(("__alpha", "__max_features",
                                                                                "__min_samples_leaf"))}
        chosen.append({"model": name, **{k.split("__")[-1]: v for k, v in params.items()}})
        model.fit(history[cols], history[TARGET])
        test[f"pred_{name}"] = model.predict(test[cols])
        print(f"fitted  {name}")

    preds = [c for c in test.columns if c.startswith("pred_")]
    names = [c.removeprefix("pred_") for c in preds]
    results = pd.DataFrame({n: evaluate(test, f"pred_{n}") for n in names}).T.sort_values("MAE")
    print(results.round(2).to_string())

    # Per-building statistics on hours with an observed target
    scored = test[test[TARGET].notna()]
    stats = {n: per_building(scored, f"pred_{n}") for n in names}
    boots = bootstrap(stats, ev["bootstrap_reps"], cfg["seed"])

    def rel_gain(metric: str, base: str, model: str) -> np.ndarray:
        return (boots[base][metric] - boots[model][metric]) / boots[base][metric] * 100

    gains = []
    for base in [NAIVE, "Random Forest (no history)"]:
        for metric in ["MAE", "RMSE", "median CV"]:
            g = rel_gain(metric, base, BEST)
            point = (results.loc[base, {"MAE": "MAE", "RMSE": "RMSE", "median CV": "median building CV(RMSE) %"}[metric]]
                     - results.loc[BEST, {"MAE": "MAE", "RMSE": "RMSE", "median CV": "median building CV(RMSE) %"}[metric]]
                     ) / results.loc[base, {"MAE": "MAE", "RMSE": "RMSE", "median CV": "median building CV(RMSE) %"}[metric]] * 100
            gains.append({"comparison": f"{BEST} vs {base}", "metric": metric, "improvement %": point,
                          "95% CI": ci(g), "share of replicates > 0": f"{(g > 0).mean():.3f}"})
    gains = pd.DataFrame(gains)

    # Per-building wins and ASHRAE Guideline 14
    types = test.drop_duplicates("building_id").set_index("building_id").space_usage.astype(str)
    wins = {}
    for base in [NAIVE, "Naive (same hour yesterday)", "Random Forest (no history)"]:
        a, b = stats[base].cv_rmse, stats[BEST].cv_rmse.reindex(stats[base].index)
        wins[base] = (b < a)
    wins_by_type = pd.DataFrame({f"better than {k}": v.groupby(types.reindex(v.index)).mean() * 100
                                 for k, v in wins.items()}).rename(index=TYPE_LABELS)
    ashrae = pd.DataFrame({
        n: {"CV(RMSE) ≤ 30 %": (s.cv_rmse <= ev["ashrae_cv_rmse_max"]).mean() * 100,
            "|NMBE| ≤ 10 %": (s.nmbe.abs() <= ev["ashrae_nmbe_max"]).mean() * 100,
            "both (meets Guideline 14)": ((s.cv_rmse <= ev["ashrae_cv_rmse_max"])
                                          & (s.nmbe.abs() <= ev["ashrae_nmbe_max"])).mean() * 100}
        for n, s in stats.items() if n != "Dummy (training mean)"}).T.sort_values("both (meets Guideline 14)",
                                                                              ascending=False)

    # Error by month of the test period
    focus = [BEST, "Ridge (with history)", "Random Forest (no history)", NAIVE]
    monthly = pd.DataFrame({
        n: scored.groupby("month").apply(lambda g, n=n: per_building(g, f"pred_{n}").cv_rmse.median())
        for n in focus})

    ci_table = pd.DataFrame({n: {f"{m} 95% CI": ci(v) for m, v in boots[n].items()} for n in names}).T
    n_build = len(stats[BEST])
    lines = [
        "# Final evaluation — test period (2017-07-01 to 2017-12-31)",
        "",
        f"Models refitted on 2016 + 2017 H1 with the settings chosen on validation; scored once on "
        f"{len(scored):,} building-hours in {n_build} buildings. Confidence intervals: {ev['bootstrap_reps']} "
        "bootstrap resamples of buildings.",
        "",
        "## Scores",
        "",
        results.join(ci_table).reset_index(names="model").to_markdown(index=False, floatfmt=".2f"),
        "",
        "## Improvement of the best model",
        "",
        gains.to_markdown(index=False, floatfmt=".1f"),
        "",
        f"## Buildings where {BEST} has the lower CV(RMSE)",
        "",
        "\n".join(f"- vs {k}: {int(v.sum())} of {len(v)} ({v.mean():.0%})" for k, v in wins.items()),
        "",
        wins_by_type.reset_index(names="type").to_markdown(index=False, floatfmt=".0f"),
        "",
        "## ASHRAE Guideline 14 (hourly): share of buildings meeting the criteria",
        "",
        ashrae.reset_index(names="model").to_markdown(index=False, floatfmt=".0f"),
        "",
        "## Median per-building CV(RMSE) % by month",
        "",
        monthly.rename(index={7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"})
        .reset_index(names="month").to_markdown(index=False, floatfmt=".1f"),
        "",
        "## Settings (chosen on validation)",
        "",
        pd.DataFrame(chosen).to_markdown(index=False),
        "",
    ]
    (tables / "05_test_results.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"table   {tables / '05_test_results.md'}")

    plot_test_comparison(results, boots, figures / "05_test_comparison.png")
    plot_building_scatter(stats, types, figures / "05_building_wins.png")
    plot_monthly(monthly, figures / "05_monthly_error.png")

    keep = ["building_id", "timestamp", "space_usage", "site_id", "hour", "day_of_week", "month", "is_weekend",
            "season", "air_temp_c", TARGET, "kwh_raw"] + preds
    out = cfg["paths"]["processed"] / "test_predictions.parquet"
    test[keep].to_parquet(out, index=False)
    print(f"written {out}")


if __name__ == "__main__":
    main()
