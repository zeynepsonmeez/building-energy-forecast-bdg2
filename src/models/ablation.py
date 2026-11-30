"""Which part of past consumption helps, and does weather still matter once it is known?

Random Forest with the settings chosen for the history model, refitted on 2016 with
different input sets and scored on the VALIDATION period. This is an analysis of the
chosen model, so it stays off the test period, which is used only once.

Usage: python -m src.models.ablation
"""
import os

from src.config import ROOT, load_config

os.environ.setdefault("JOBLIB_TEMP_FOLDER", str(ROOT / "data" / "tmp"))

import joblib  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.base import clone  # noqa: E402

from src.evaluate import evaluate  # noqa: E402
from src.features import (BUILDING_CATEGORICAL, BUILDING_NUMERIC, CALENDAR, TARGET, WEATHER,  # noqa: E402
                          feature_sets, history_columns, load_features, split)
from src.models.train import make_forest  # noqa: E402
from src.viz import MUTED, SERIES, TEXT_SECONDARY, plt, save  # noqa: E402


def input_sets(cfg: dict) -> dict[str, list[str]]:
    base = CALENDAR + BUILDING_CATEGORICAL + BUILDING_NUMERIC + WEATHER
    lag24, lag48, lag168, mean7 = history_columns(cfg)
    return {
        "no history (weather + calendar + building)": base,
        "+ yesterday (lag 24 h)": base + [lag24],
        "+ last week (lag 168 h)": base + [lag168],
        "+ yesterday + last week": base + [lag24, lag168],
        "+ all history (full model)": feature_sets(cfg)["with_history"],
        "all history, no weather": CALENDAR + BUILDING_CATEGORICAL + BUILDING_NUMERIC + [lag24, lag48, lag168, mean7],
    }


def plot(results: pd.DataFrame, path) -> None:
    col = "median building CV(RMSE) %"
    r = results[col]
    fig, ax = plt.subplots(figsize=(10, 4.6))
    colors = [MUTED if n.startswith("no history") else (SERIES[0] if "no weather" in n else SERIES[1]) for n in r.index]
    y = range(len(r))[::-1]
    ax.barh(list(y), r.values, color=colors, height=0.65)
    for yy, v in zip(y, r.values):
        ax.text(v + 0.3, yy, f"{v:.1f}%", va="center", color=TEXT_SECONDARY, fontsize=10)
    ax.set_yticks(list(y), r.index)
    ax.set_xlabel("median per-building CV(RMSE), validation period (lower is better)")
    ax.grid(axis="y", visible=False)
    ax.set_title("Yesterday's reading does most of the work; once history is known, weather adds nothing")
    save(fig, path)


def main() -> None:
    cfg = load_config()
    parts = split(load_features(cfg), cfg)
    train = parts["train"][parts["train"][TARGET].notna()]
    valid = parts["valid"].copy()
    tuned = joblib.load(ROOT / "models" / "random_forest_with_history.joblib")
    settings = {k: v for k, v in tuned.get_params().items() if k.endswith(("__max_features", "__min_samples_leaf"))}

    for name, cols in input_sets(cfg).items():
        model = clone(make_forest(cols, cfg)).set_params(**settings)
        model.fit(train[cols], train[TARGET])
        valid[f"pred_{name}"] = model.predict(valid[cols])
        print(f"fitted  {name}")

    results = pd.DataFrame({n: evaluate(valid, f"pred_{n}") for n in input_sets(cfg)}).T
    print(results.round(2).to_string())
    lines = [
        "# Ablation — which inputs matter (validation period, Random Forest with the tuned settings)",
        "",
        f"Settings: {', '.join(f'{k.split('__')[-1]} = {v}' for k, v in settings.items())}; refitted on 2016 for each input set.",
        "",
        results.reset_index(names="inputs").to_markdown(index=False, floatfmt=".2f"),
        "",
    ]
    out = cfg["paths"]["tables"] / "07_ablation.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"table   {out}")
    plot(results, cfg["paths"]["figures"] / "07_ablation.png")


if __name__ == "__main__":
    main()
