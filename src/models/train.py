"""Tunes and fits Ridge and Random Forest on both feature sets, scores them on
the validation period, and saves the fitted models.

- Target: log1p(kWh) inside TransformedTargetRegressor; scores are in kWh.
- Every preprocessing step sits inside a Pipeline, so it is fitted on the
  training rows of each fold only.
- Tuning: expanding-window folds over the hours of 2016 with a one-week gap
  (TimeSeriesSplit on timestamps, not rows, so all buildings share the same cut).
- Model choice uses the validation period (2017 H1); the test period is not touched.

Usage: python -m src.models.train
"""
import os
import time

from src.config import ROOT, load_config

# joblib temp files go to the project drive (the system drive is nearly full)
os.environ.setdefault("JOBLIB_TEMP_FOLDER", str(ROOT / "data" / "tmp"))

import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor  # noqa: E402
from sklearn.ensemble import RandomForestRegressor  # noqa: E402
from sklearn.impute import SimpleImputer  # noqa: E402
from sklearn.inspection import permutation_importance  # noqa: E402
from sklearn.linear_model import Ridge  # noqa: E402
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, OrdinalEncoder, StandardScaler  # noqa: E402

from src.evaluate import evaluate  # noqa: E402
from src.features import (BUILDING_CATEGORICAL, TARGET, feature_sets,  # noqa: E402
                          history_columns, load_features, split)
from src.models.baselines import fit_dummy, seasonal_naive  # noqa: E402
from src.viz import SERIES, MUTED, TEXT_SECONDARY, plt, save  # noqa: E402

PROFILE = "type_hour_weekend"  # building type x hour x weekend: lets a linear model learn each type's daily shape


def add_profile(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df[PROFILE] = df.space_usage.astype(str) + "|" + df.hour.astype(str) + "|" + df.is_weekend.astype(str)
    return df


def make_ridge(features: list[str], history: list[str], seed: int):
    categorical = BUILDING_CATEGORICAL + ["month", "day_of_week", PROFILE]
    numeric = [c for c in features if c not in categorical + ["hour", "is_weekend"] + history]
    steps = [
        ("categorical", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=20), categorical),
        ("numeric", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), numeric),
    ]
    present = [h for h in history if h in features]
    if present:  # consumption is skewed: log it, impute, scale
        steps.append(("history", make_pipeline(FunctionTransformer(np.log1p), SimpleImputer(strategy="median"),
                                               StandardScaler()), present))
    pipe = make_pipeline(ColumnTransformer(steps), Ridge(random_state=seed))
    return TransformedTargetRegressor(regressor=pipe, func=np.log1p, inverse_func=np.expm1)


def make_forest(features: list[str], cfg: dict):
    rf = cfg["models"]["random_forest"]
    encode = ColumnTransformer(
        [("categorical", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), BUILDING_CATEGORICAL)],
        remainder="passthrough")
    forest = RandomForestRegressor(n_estimators=rf["n_estimators"], max_samples=rf["max_samples"],
                                   n_jobs=-1, random_state=cfg["seed"])  # handles missing values natively
    return TransformedTargetRegressor(regressor=make_pipeline(encode, forest), func=np.log1p, inverse_func=np.expm1)


def time_folds(train: pd.DataFrame, n_splits: int, gap_hours: int):
    """Expanding-window folds on the hourly timeline, mapped back to row positions."""
    hours = np.sort(train.timestamp.unique())
    position = train.timestamp.reset_index(drop=True)
    for fit_idx, val_idx in TimeSeriesSplit(n_splits=n_splits, gap=gap_hours).split(hours):
        fit_rows = np.flatnonzero(position.isin(hours[fit_idx]).to_numpy())
        val_rows = np.flatnonzero(position.isin(hours[val_idx]).to_numpy())
        yield fit_rows, val_rows


def tune(name: str, estimator, grid: dict, X: pd.DataFrame, y: pd.Series, folds: list) -> GridSearchCV:
    search = GridSearchCV(estimator, grid, cv=folds, scoring="neg_mean_absolute_error", n_jobs=1,
                          refit=True, error_score="raise")
    start = time.perf_counter()
    search.fit(X, y)
    print(f"tuned   {name} in {time.perf_counter() - start:.0f} s  best={search.best_params_}")
    return search


def plot_importance(imp: pd.Series, path) -> None:
    imp = imp.sort_values()
    fig, ax = plt.subplots(figsize=(9, 6))
    colors = [SERIES[1] if c.startswith(("lag_", "mean_")) else SERIES[0] for c in imp.index]
    ax.barh(imp.index, imp.values, color=colors, height=0.7)
    ax.set_xlabel("increase in validation MAE when the feature is shuffled (kWh)")
    ax.grid(axis="y", visible=False)
    ax.text(0.98, 0.04, "orange = past consumption · blue = calendar, building, weather",
            transform=ax.transAxes, ha="right", color=TEXT_SECONDARY, fontsize=10)
    ax.set_title("Yesterday at the same hour dominates; weather adds little once history is known")
    save(fig, path)


def plot_comparison(results: pd.DataFrame, path) -> None:
    col = "median building CV(RMSE) %"
    r = results[col].sort_values(ascending=False)
    fig, ax = plt.subplots(figsize=(10, 4.8))
    colors = [MUTED if "Dummy" in m or "naive" in m else (SERIES[1] if "with history" in m else SERIES[0])
              for m in r.index]
    ax.barh(r.index, r.values, color=colors, height=0.65)
    for y, v in enumerate(r.values):
        ax.text(v + 1, y, f"{v:.1f}%", va="center", color=TEXT_SECONDARY, fontsize=10)
    ax.set_xlabel("median per-building CV(RMSE), validation period (lower is better)")
    ax.grid(axis="y", visible=False)
    ax.set_title("Past consumption is what beats the baseline (grey = baselines, orange = with history)")
    save(fig, path)


def main() -> None:
    cfg = load_config()
    (ROOT / "data" / "tmp").mkdir(parents=True, exist_ok=True)
    models_dir = ROOT / "models"
    models_dir.mkdir(exist_ok=True)
    tables, figures = cfg["paths"]["tables"], cfg["paths"]["figures"]
    m = cfg["models"]

    parts = split(add_profile(load_features(cfg)), cfg)
    train = parts["train"][parts["train"][TARGET].notna()].reset_index(drop=True)
    valid = parts["valid"].copy()  # the test period is not touched here
    folds = list(time_folds(train, m["cv_splits"], m["cv_gap_hours"]))
    history = history_columns(cfg)

    valid["pred_Dummy (training mean)"] = fit_dummy(train).predict(valid[["hour"]])
    valid["pred_Seasonal naive (last week)"] = seasonal_naive(valid, train)

    tuning_rows = []
    for set_name, features in feature_sets(cfg).items():
        label = "with history" if set_name == "with_history" else "no history"
        ridge_cols = features + [PROFILE]
        candidates = {
            f"Ridge ({label})": (make_ridge(ridge_cols, history, cfg["seed"]), ridge_cols,
                                 {"regressor__ridge__alpha": m["ridge"]["alpha"]}),
            f"Random Forest ({label})": (make_forest(features, cfg), features,
                                         {"regressor__randomforestregressor__max_features": m["random_forest"]["max_features"],
                                          "regressor__randomforestregressor__min_samples_leaf": m["random_forest"]["min_samples_leaf"]}),
        }
        for name, (est, cols, grid) in candidates.items():
            search = tune(name, est, grid, train[cols], train[TARGET], folds)
            cv = pd.DataFrame(search.cv_results_)
            for _, row in cv.iterrows():
                tuning_rows.append({"model": name, **{k.split("__")[-1]: v for k, v in row["params"].items()},
                                    "CV MAE (kWh)": -row["mean_test_score"], "fit time (s)": row["mean_fit_time"]})
            valid[f"pred_{name}"] = search.best_estimator_.predict(valid[cols])
            joblib.dump(search.best_estimator_, models_dir / f"{name.lower().replace(' ', '_').replace('(', '').replace(')', '')}.joblib",
                        compress=3)

    preds = [c for c in valid.columns if c.startswith("pred_")]
    results = pd.DataFrame({c.removeprefix("pred_"): evaluate(valid, c) for c in preds}).T
    results = results.sort_values("MAE")
    print(results.round(2).to_string())

    # Permutation importance of the best history model, on a validation sample
    rf_hist = joblib.load(models_dir / "random_forest_with_history.joblib")
    cols = feature_sets(cfg)["with_history"]
    sample = valid[valid[TARGET].notna()].sample(m["importance_sample_rows"], random_state=cfg["seed"])
    imp = permutation_importance(rf_hist, sample[cols], sample[TARGET], scoring="neg_mean_absolute_error",
                                 n_repeats=3, random_state=cfg["seed"], n_jobs=1)
    importance = pd.Series(imp.importances_mean, index=cols)

    tuning = pd.DataFrame(tuning_rows)
    lines = [
        "# Models — validation period (2017-01-01 to 2017-06-30)",
        "",
        f"Scored on {valid[TARGET].notna().sum():,} building-hours. Models tuned on 2016 with "
        f"{m['cv_splits']} expanding-window folds and a {m['cv_gap_hours']} h gap; best setting by CV MAE, "
        "then refitted on all of 2016.",
        "",
        results.reset_index(names="model").to_markdown(index=False, floatfmt=".2f"),
        "",
        "## Tuning (cross-validation inside 2016)",
        "",
        tuning.to_markdown(index=False, floatfmt=".3g"),
        "",
        "## Permutation importance — Random Forest (with history), validation sample",
        "",
        importance.sort_values(ascending=False).rename_axis("feature").reset_index(name="MAE increase (kWh)")
        .to_markdown(index=False, floatfmt=".2f"),
        "",
    ]
    (tables / "04_validation_results.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"table   {tables / '04_validation_results.md'}")
    plot_comparison(results, figures / "04_validation_comparison.png")
    plot_importance(importance, figures / "04_feature_importance.png")


if __name__ == "__main__":
    main()
