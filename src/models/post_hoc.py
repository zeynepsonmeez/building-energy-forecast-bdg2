"""Post-hoc analyses A1–A5 of docs/post_hoc_plan.md, on the saved test predictions.

No model is refitted and nothing is re-predicted: the frozen models' saved test
predictions (data/processed/test_predictions.parquet) are scored and broken down
in ways fixed in advance in docs/post_hoc_plan.md. Every analysis listed there is
reported here, whatever its outcome.

Usage: python -m src.models.post_hoc
"""
import numpy as np
import pandas as pd

from src.config import load_config
from src.data.clean import clean
from src.evaluate import evaluate
from src.features import TARGET, load_features, split
from src.models.final_evaluation import BEST, NAIVE, ci, per_building
from src.viz import TYPE_LABELS

YESTERDAY = "Naive (same hour yesterday)"
COMPARE = [NAIVE, YESTERDAY, "Random Forest (no history)"]


def weights_by_building(groups: np.ndarray, reps: int, rng) -> np.ndarray:
    """Bootstrap weights (reps x buildings): resample whole groups, each building inheriting its group's count."""
    labels, inverse = np.unique(groups, return_inverse=True)
    draws = rng.integers(0, len(labels), size=(reps, len(labels)))
    counts = np.stack([np.bincount(row, minlength=len(labels)) for row in draws])
    return counts[:, inverse]


def paired_gains(stats: dict, weights: np.ndarray, base: str) -> dict:
    """Relative improvement of BEST over `base` per replicate, for MAE, RMSE and median CV(RMSE)."""
    b, m = stats[base], stats[BEST].reindex(stats[base].index)
    out = {}
    for metric in ["MAE", "RMSE"]:
        def value(s):
            num = weights @ (s["abs"] if metric == "MAE" else s.sq).to_numpy()
            v = num / (weights @ s.n.to_numpy())
            return v if metric == "MAE" else np.sqrt(v)
        vb, vm = value(b), value(m)
        out[metric] = (vb - vm) / vb * 100
    # weighted median of per-building CV(RMSE) via repetition counts
    cv_b, cv_m = b.cv_rmse.to_numpy(), m.cv_rmse.to_numpy()
    med = lambda cv, w: np.median(np.repeat(cv, w))  # noqa: E731
    gb = np.array([med(cv_b, w) for w in weights])
    gm = np.array([med(cv_m, w) for w in weights])
    out["median CV"] = (gb - gm) / gb * 100
    return out


def main() -> None:
    cfg = load_config()
    reps, seed = cfg["evaluation"]["bootstrap_reps"], cfg["seed"]
    proc, tables = cfg["paths"]["processed"], cfg["paths"]["tables"]
    d = pd.read_parquet(proc / "test_predictions.parquet")
    preds = [c for c in d.columns if c.startswith("pred_")]
    names = [c.removeprefix("pred_") for c in preds]
    scored = d[d[TARGET].notna()]
    stats = {n: per_building(scored, f"pred_{n}") for n in names}
    buildings = stats[BEST].index
    site_of = scored.drop_duplicates("building_id").set_index("building_id").site_id.astype(str).reindex(buildings)
    lines = ["# Post-hoc analyses (pre-registered in docs/post_hoc_plan.md)", "",
             "All on the saved test-period predictions of the frozen models; nothing refitted.", ""]

    # A1 + A2: paired improvements, building-level and site-level bootstrap
    rng = np.random.default_rng(seed)
    w_building = weights_by_building(np.arange(len(buildings)), reps, rng)
    w_site = weights_by_building(site_of.to_numpy(), reps, np.random.default_rng(seed))
    point = pd.DataFrame({n: evaluate(scored, f"pred_{n}") for n in names}).T
    rows = []
    for base in COMPARE:
        for level, w in [("buildings", w_building), (f"sites ({site_of.nunique()})", w_site)]:
            g = paired_gains({k: stats[k] for k in (base, BEST)}, w, base)
            for metric, col in [("MAE", "MAE"), ("RMSE", "RMSE"), ("median CV", "median building CV(RMSE) %")]:
                p = (point.loc[base, col] - point.loc[BEST, col]) / point.loc[base, col] * 100
                rows.append({"vs": base, "resampled": level, "metric": metric, "improvement %": p,
                             "95% CI": ci(g[metric]), "share of replicates > 0": f"{(g[metric] > 0).mean():.3f}"})
    lines += ["## A1–A2. Improvement of the Random Forest (with history): building vs site bootstrap", "",
              pd.DataFrame(rows).to_markdown(index=False, floatfmt=".1f"), ""]

    # A3: cleaning sensitivity — share removed in the test period, and scores against the raw reading
    raw = pd.read_csv(cfg["paths"]["raw"] / "electricity.csv", parse_dates=["timestamp"], index_col="timestamp")
    raw = raw.apply(pd.to_numeric, errors="coerce")[list(buildings)]
    cl = cfg["cleaning"]
    _, _, masks = clean(raw, cfg["split"]["train"][1], cl["max_run_hours"], cl["spike_ratio"])
    t0, t1 = cfg["split"]["test"]
    observed_raw = raw.loc[t0:t1].notna().to_numpy().sum()
    removed = pd.DataFrame({rule: {"test readings removed": int(m.loc[t0:t1].to_numpy().sum()),
                                   "share of observed raw readings %": m.loc[t0:t1].to_numpy().sum() / observed_raw * 100}
                            for rule, m in masks.items()}).T
    removed["share of removed readings %"] = removed["test readings removed"] / removed["test readings removed"].sum() * 100
    # same 191 buildings as the main results; the 9 unscorable buildings would otherwise enter through their raw readings
    raw_scored = d[d.kwh_raw.notna() & d.building_id.isin(buildings)]
    vs_raw = pd.DataFrame({n: evaluate(raw_scored, f"pred_{n}", target="kwh_raw") for n in names}).T
    vs_raw = vs_raw.sort_values("MAE")
    vs_clean = point[["MAE", "RMSE", "median building CV(RMSE) %"]].add_suffix(" (cleaned target)")
    lines += ["## A3. Cleaning sensitivity", "",
              f"Hours scored: {len(scored):,} with the cleaned target vs {len(raw_scored):,} with the raw reading "
              f"(+{len(raw_scored) - len(scored):,}), on the same {raw_scored.building_id.nunique()} buildings.", "",
              "Correction after an external review: an earlier version also scored the raw readings of 6 of the 9 "
              "buildings left out of the main results, so it compared different building sets.", "",
              removed.reset_index(names="rule").to_markdown(index=False, floatfmt=".2f"), "",
              "Scores against the **raw** reading (cleaned-out hours count as real consumption):", "",
              vs_raw[["MAE", "RMSE", "median building CV(RMSE) %"]].join(vs_clean)
              .reset_index(names="model").to_markdown(index=False, floatfmt=".2f"), ""]

    # A4: MASE — scaled by the in-sample MAE of the seasonal naive over 2016 + 2017 H1
    f = load_features(cfg)
    parts = split(f, cfg)
    insample = pd.concat([parts["train"], parts["valid"]])
    insample = insample[insample[TARGET].notna() & insample.lag_168.notna()]
    scale = (insample[TARGET] - insample.lag_168).abs().groupby(insample.building_id, observed=True).mean()
    mase = pd.DataFrame({n: (stats[n]["abs"] / stats[n].n) / scale.reindex(stats[n].index) for n in names})
    mase_summary = mase.median().sort_values().rename("median MASE").to_frame()
    mase_summary["buildings with MASE < 1 %"] = (mase < 1).mean().reindex(mase_summary.index) * 100
    lines += ["## A4. MASE (per building; scale = in-sample seasonal-naive MAE, 2016 + 2017 H1)", "",
              "MASE < 1 means the model beats the in-sample seasonal naive on that building.", "",
              mase_summary.reset_index(names="model").to_markdown(index=False, floatfmt=".3f"), ""]

    # A5: relative error by site
    def rel(g, p):
        return (g[TARGET] - g[p]).abs().sum() / g[TARGET].sum() * 100
    by_site = scored.groupby(scored.site_id.astype(str)).apply(
        lambda g: pd.Series({"buildings": g.building_id.nunique(),
                             BEST: rel(g, f"pred_{BEST}"), NAIVE: rel(g, f"pred_{NAIVE}"),
                             YESTERDAY: rel(g, f"pred_{YESTERDAY}")})).sort_values(BEST)
    by_site["buildings"] = by_site["buildings"].astype(int)
    lines += ["## A5. Relative error by site (Σ|error| ÷ Σ actual, %)", "",
              by_site.reset_index(names="site").to_markdown(index=False, floatfmt=".1f"), ""]

    # A7 (added after an external review, not in the pre-registered plan): monthly comparison with both naives
    months = {}
    for month, g in scored.groupby(scored.timestamp.dt.strftime("%Y-%m")):
        months[month] = {f"{n} · {metric}": evaluate(g, f"pred_{n}")[col]
                         for n in (BEST, YESTERDAY, NAIVE)
                         for metric, col in [("MAE", "MAE"), ("median CV", "median building CV(RMSE) %")]}
    months = pd.DataFrame(months).T
    lead = all((months[f"{BEST} · {m}"] < months[f"{b} · {m}"]).all()
               for b in (YESTERDAY, NAIVE) for m in ("MAE", "median CV"))
    lines += ["## A7. Monthly error against both naives (added after review; not pre-registered)", "",
              months.reset_index(names="month").to_markdown(index=False, floatfmt=".2f"), "",
              f"Random Forest (with history) lower than both naives on MAE and median CV in every month: {lead}.", ""]

    # A6 note on the 9 buildings without test readings
    all_ids = d.building_id.astype(str).unique()
    missing = sorted(set(all_ids) - set(buildings.astype(str)))
    types = d.drop_duplicates("building_id").set_index("building_id").space_usage.astype(str)
    lines += ["## A6. Buildings without a valid test-period reading", "",
              f"{len(missing)} of {len(all_ids)} buildings: "
              + ", ".join(f"{b} ({TYPE_LABELS.get(types[b], types[b])})" for b in missing)
              + ". Their meters report no usable reading after cleaning in 2017 H2; buildings were selected on "
              "2016 data only, so they stay in the modelling set but cannot be scored.", ""]

    out = tables / "09_post_hoc.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
