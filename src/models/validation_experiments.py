"""Validation-only experiments B1–B4 of docs/post_hoc_plan.md.

Train 2016, score 2017 H1. The test period is never scored here except in B4, which
only rescales the saved, frozen test predictions by a factor estimated on validation.
The variants and decision rules were fixed in docs/post_hoc_plan.md before running.

Deviation from the plan (documented in the output): holiday country is taken from
the site's timezone, except Moose and Crow, which the BDG2 data descriptor places in
Ottawa although their timezone is US/Eastern.

Usage: python -m src.models.validation_experiments
"""
import gc
import os

from src.config import ROOT, load_config

os.environ.setdefault("JOBLIB_TEMP_FOLDER", str(ROOT / "data" / "tmp"))

import holidays  # noqa: E402
import joblib  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.base import clone  # noqa: E402
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor  # noqa: E402
from sklearn.ensemble import HistGradientBoostingRegressor  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import OrdinalEncoder  # noqa: E402

from src.evaluate import evaluate  # noqa: E402
from src.features import BUILDING_CATEGORICAL, TARGET, feature_sets, load_features, split  # noqa: E402
from src.models.final_evaluation import BEST  # noqa: E402
from src.models.train import make_forest  # noqa: E402

COUNTRY_BY_TIMEZONE = {"US/Pacific": "US", "US/Mountain": "US", "US/Central": "US", "US/Eastern": "US",
                       "Europe/London": "GB", "Europe/Dublin": "IE"}
COUNTRY_OVERRIDE = {"Moose": "CA", "Crow": "CA"}  # Ottawa per Miller et al. (2020a), Table 1


def holiday_flags(df: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    site_tz = meta.drop_duplicates("site_id").set_index("site_id").timezone
    country = {s: COUNTRY_OVERRIDE.get(s, COUNTRY_BY_TIMEZONE[tz]) for s, tz in site_tz.items()}
    calendars = {c: holidays.country_holidays(c, years=[2016, 2017]) for c in set(country.values())}
    date = df.timestamp.dt.date
    prev = (df.timestamp - pd.Timedelta(days=1)).dt.date
    site = df.site_id.astype(str)
    df["is_holiday"] = [int(d in calendars[country[s]]) for d, s in zip(date, site)]
    df["day_after_holiday"] = [int(d in calendars[country[s]]) for d, s in zip(prev, site)]
    return df


def fit_score(model, cols, train, valid) -> pd.Series:
    model.fit(train[cols], train[TARGET])
    pred = pd.Series(model.predict(valid[cols]), index=valid.index)
    del model
    gc.collect()
    return pred


def main() -> None:
    cfg = load_config()
    seed = cfg["seed"]
    hist = feature_sets(cfg)["with_history"]
    keep = ["building_id", "timestamp", "site_id", TARGET, "kwh_raw"] + [c for c in hist if c != "site_id"]
    df = load_features(cfg)[keep]
    by_b = df.groupby("building_id", observed=True).kwh_raw
    for lag in (336, 504, 672):
        df[f"lag_{lag}"] = by_b.shift(lag)  # B1 only; all >= 24 h
    meta = pd.read_csv(cfg["paths"]["raw"] / "metadata.csv")
    df = holiday_flags(df, meta)
    parts = split(df, cfg)
    train = parts["train"][parts["train"][TARGET].notna()]
    valid = parts["valid"].copy()
    del df, parts
    gc.collect()

    tuned = joblib.load(ROOT / "models" / "random_forest_with_history.joblib")
    settings = {k: v for k, v in tuned.get_params().items() if k.endswith(("__max_features", "__min_samples_leaf"))}
    settings["regressor__randomforestregressor__n_jobs"] = 8  # memory; results do not depend on n_jobs

    def forest(cols):
        return clone(make_forest(cols, cfg)).set_params(**settings)

    # Reference: the Random Forest with history, refitted on 2016 (same as the ablation's full model)
    valid["pred_rf"] = fit_score(forest(hist), hist, train, valid)
    print("fitted  reference forest")

    # B1 profile naive
    fallback = valid.building_id.map(train.groupby("building_id", observed=True)[TARGET].mean())
    profile = valid[["lag_168", "lag_336", "lag_504", "lag_672"]].mean(axis=1, skipna=True)
    valid["pred_profile"] = profile.fillna(valid.lag_24).fillna(fallback)
    valid["pred_seasonal"] = valid.lag_168.fillna(valid.lag_24).fillna(fallback)
    valid["pred_yesterday"] = valid.lag_24.fillna(valid.lag_168).fillna(fallback)

    # B2 gradient boosting, one fixed setting
    encode = ColumnTransformer(
        [("categorical", OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1), BUILDING_CATEGORICAL)],
        remainder="passthrough")
    hgb = HistGradientBoostingRegressor(learning_rate=0.1, max_leaf_nodes=31, max_iter=300, min_samples_leaf=20,
                                        early_stopping=False, random_state=seed)
    gbm = TransformedTargetRegressor(regressor=make_pipeline(encode, hgb), func=np.log1p, inverse_func=np.expm1)
    valid["pred_gbm"] = fit_score(gbm, hist, train, valid)
    print("fitted  gradient boosting")

    # B3 holiday flags
    hol = hist + ["is_holiday", "day_after_holiday"]
    valid["pred_rf_holiday"] = fit_score(forest(hol), hol, train, valid)
    print("fitted  forest + holiday flags")

    names = {"pred_rf": "Random Forest (with history) — reference", "pred_gbm": "B2 HistGradientBoosting",
             "pred_rf_holiday": "B3 Random Forest + holiday flags", "pred_profile": "B1 Profile naive (4-week mean)",
             "pred_yesterday": "Naive (same hour yesterday)", "pred_seasonal": "Seasonal naive (last week)"}
    results = pd.DataFrame({label: evaluate(valid, col) for col, label in names.items()}).T

    rf_mae = results.loc[names["pred_rf"], "MAE"]
    gbm_gain = (rf_mae - results.loc[names["pred_gbm"], "MAE"]) / rf_mae * 100
    hol_gain = (rf_mae - results.loc[names["pred_rf_holiday"], "MAE"]) / rf_mae * 100
    special = valid[(valid.is_holiday == 1) | (valid.day_after_holiday == 1)]
    special = special[special[TARGET].notna()]
    hol_days = pd.DataFrame({
        "Random Forest (with history)": evaluate(special, "pred_rf"),
        "+ holiday flags": evaluate(special, "pred_rf_holiday")}).T[["MAE", "RMSE"]]
    hol_better_on_days = hol_days.loc["+ holiday flags", "MAE"] < hol_days.loc["Random Forest (with history)", "MAE"]

    # B4 smearing factor from validation, applied to the saved frozen test predictions
    factor = valid.loc[valid[TARGET].notna(), TARGET].sum() / valid.loc[valid[TARGET].notna(), "pred_rf"].sum()
    test = pd.read_parquet(cfg["paths"]["processed"] / "test_predictions.parquet")
    test = test[test[TARGET].notna()].copy()
    test["pred_smeared"] = test[f"pred_{BEST}"] * factor
    bias = lambda d, p: (d[TARGET] - d[p]).sum() / d[TARGET].sum() * 100  # noqa: E731
    b4 = pd.DataFrame({
        "as reported (frozen)": {**evaluate(test, f"pred_{BEST}"), "bias %": bias(test, f"pred_{BEST}")},
        f"× {factor:.4f} (smearing, from validation)": {**evaluate(test, "pred_smeared"),
                                                        "bias %": bias(test, "pred_smeared")}}).T

    holiday_hours = int(((valid.is_holiday == 1) & valid[TARGET].notna()).sum())
    lines = [
        "# Validation-only experiments (pre-registered in docs/post_hoc_plan.md)",
        "",
        "Train 2016, score 2017 H1 (validation). The final model and its test result are unchanged.",
        "",
        results.reset_index(names="model").to_markdown(index=False, floatfmt=".2f"),
        "",
        "## Decisions (rules fixed in advance)",
        "",
        f"- **B1 profile naive:** extra baseline, no decision. Median building CV(RMSE) "
        f"{results.loc[names['pred_profile'], 'median building CV(RMSE) %']:.1f} % vs the reference forest's "
        f"{results.loc[names['pred_rf'], 'median building CV(RMSE) %']:.1f} %.",
        f"- **B2 gradient boosting:** validation MAE {abs(gbm_gain):.1f} % {'lower' if gbm_gain > 0 else 'higher'} than "
        f"the forest's, with one fixed, untuned setting (rule: ≥ 5 % lower → report as a "
        f"likely improvement). Outcome: **{'likely improvement — future work' if gbm_gain >= 5 else 'conclusion does not depend on the model family'}**.",
        f"- **B3 holiday flags:** validation MAE {abs(hol_gain):.1f} % {'lower' if hol_gain > 0 else 'higher'} than the "
        f"forest's; on holidays and the days after them "
        f"MAE {hol_days.iloc[0]['MAE']:.2f} → {hol_days.iloc[1]['MAE']:.2f} kWh (rule: ≥ 2 % overall **and** lower on "
        f"those days). Outcome: **{'promising' if (hol_gain >= 2 and hol_better_on_days) else 'not shown to help on validation'}**. "
        f"Evidence is partial: the validation period holds {holiday_hours:,} holiday building-hours "
        "(e.g. Presidents' Day, Memorial Day), not the test period's worst days (Thanksgiving week).",
        f"- **B4 smearing (post-hoc sensitivity):** factor {factor:.4f} estimated on validation, applied to the saved test "
        "predictions. Not a replacement for the main result.",
        "",
        "### B3 — holidays and the days after them (validation)",
        "",
        hol_days.reset_index(names="model").to_markdown(index=False, floatfmt=".2f"),
        "",
        "### B4 — test predictions with and without the smearing factor",
        "",
        b4.reset_index(names="test predictions").to_markdown(index=False, floatfmt=".2f"),
        "",
        "## Deviation from the plan",
        "",
        "Holiday country comes from the site's timezone, except Moose and Crow: their timezone is US/Eastern, but the BDG2 "
        "data descriptor (Miller et al., 2020a, Table 1) places both in Ottawa, so Canadian holidays are used. "
        "Mapping: US — Bear, Bobcat, Bull, Eagle, Fox, Gator, Hog, Peacock, Rat; CA — Moose, Crow; GB — Lamb, Robin; IE — Wolf.",
        "",
    ]
    out = cfg["paths"]["tables"] / "10_validation_experiments.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
