"""How much better would the model *look* if leakage were not controlled?

The tuned Random Forest (history features) is refitted under deliberately wrong set-ups
and compared with the correct one. All runs use only 2016 and 2017 H1, so the test period
(used once) stays untouched.

  correct          train 2016, score 2017 H1, every lag >= 24 h
  look-ahead lag   + the reading 1 h before the target (not known a day ahead)
  random split     2016 + 2017 H1 shuffled, random 80 % train / 20 % score
  both             random split and the 1 h lag together

Usage: python -m src.models.leakage_experiment
"""
import gc
import os

from src.config import ROOT, load_config

os.environ.setdefault("JOBLIB_TEMP_FOLDER", str(ROOT / "data" / "tmp"))

import joblib  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.base import clone  # noqa: E402
from sklearn.model_selection import train_test_split  # noqa: E402

from src.evaluate import evaluate  # noqa: E402
from src.features import TARGET, feature_sets, load_features, split  # noqa: E402
from src.models.train import make_forest  # noqa: E402
from src.viz import MUTED, SERIES, TEXT_SECONDARY, plt, save  # noqa: E402

CORRECT = "correct (time split, lags ≥ 24 h)"


def run(name: str, cols: list[str], fit: pd.DataFrame, score: pd.DataFrame, cfg: dict, settings: dict) -> dict:
    # n_jobs=8 instead of all cores: each worker holds its own sample arrays, and this script keeps
    # several copies of the data in memory. Results do not depend on n_jobs.
    model = clone(make_forest(cols, cfg)).set_params(**settings, regressor__randomforestregressor__n_jobs=8)
    model.fit(fit[cols], fit[TARGET])
    out = evaluate(score.assign(pred=model.predict(score[cols])), "pred")
    del model
    gc.collect()
    print(f"fitted  {name}")
    return out


def plot(results: pd.DataFrame, path) -> None:
    """Reported MAE per set-up; the dashed line is the honest (correct) error."""
    r = results["MAE"]
    honest = r[CORRECT]
    fig, ax = plt.subplots(figsize=(10.5, 4.4))
    y = list(range(len(r)))[::-1]
    colors = [SERIES[0] if n == CORRECT else SERIES[1] for n in r.index]
    ax.barh(y, r.values, color=colors, height=0.62)
    for yy, (name, v) in zip(y, r.items()):
        note = "honest error" if name == CORRECT else f"reported {honest / v:.2f}× smaller than the honest error"
        ax.text(honest + 0.3, yy, f"{v:.1f} kWh · {note}", va="center", color=TEXT_SECONDARY, fontsize=10)
    ax.axvline(honest, color=MUTED, linestyle="--", linewidth=1)
    ax.set_yticks(y, r.index)
    ax.set_xlabel("reported MAE on the scored rows (kWh, lower looks better)")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, honest * 2.3)
    ax.set_title("A 1-hour look-ahead lag would have halved the reported error; a shuffled split shrinks it a little")
    save(fig, path)


def main() -> None:
    cfg = load_config()
    legal = feature_sets(cfg)["with_history"]
    keep = ["building_id", "timestamp", TARGET, "kwh_raw"] + legal
    df = load_features(cfg)[keep]
    df["lag_1"] = df.groupby("building_id", observed=True).kwh_raw.shift(1)  # deliberately illegal feature
    parts = split(df, cfg)
    train, valid = parts["train"], parts["valid"]
    pool = pd.concat([train, valid])
    pool = pool[pool[TARGET].notna()]
    random_fit, random_score = train_test_split(pool, test_size=0.2, random_state=cfg["seed"])
    del df, pool, parts
    gc.collect()

    tuned = joblib.load(ROOT / "models" / "random_forest_with_history.joblib")
    settings = {k: v for k, v in tuned.get_params().items() if k.endswith(("__max_features", "__min_samples_leaf"))}
    look_ahead = legal + ["lag_1"]
    fit_time = train[train[TARGET].notna()]

    results = pd.DataFrame({
        CORRECT: run(CORRECT, legal, fit_time, valid, cfg, settings),
        "look-ahead lag (1 h)": run("look-ahead", look_ahead, fit_time, valid, cfg, settings),
        "random split (shuffled hours)": run("random split", legal, random_fit, random_score, cfg, settings),
        "random split + look-ahead lag": run("both", look_ahead, random_fit, random_score, cfg, settings),
    }).T
    print(results.round(2).to_string())

    honest = results.loc[CORRECT]
    ratio = (honest / results).rename(columns=lambda c: f"{c} — correct ÷ leaky")
    lines = [
        "# Leakage experiment — what uncontrolled leakage would have reported",
        "",
        "Random Forest with the tuned history settings, refitted under each set-up. Only 2016 and 2017 H1 are used; "
        "the test period stays untouched. 'correct ÷ leaky' > 1 means the leaky set-up reports a smaller error "
        "than the model really has.",
        "",
        results.reset_index(names="set-up").to_markdown(index=False, floatfmt=".2f"),
        "",
        ratio[[c for c in ratio.columns if c.startswith(("MAE", "RMSE", "median"))]]
        .reset_index(names="set-up").to_markdown(index=False, floatfmt=".2f"),
        "",
    ]
    out = cfg["paths"]["tables"] / "08_leakage_experiment.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"table   {out}")
    plot(results, cfg["paths"]["figures"] / "08_leakage_experiment.png")


if __name__ == "__main__":
    main()
