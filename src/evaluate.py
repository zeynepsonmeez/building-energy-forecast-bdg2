"""Metrics shared by every model, so all of them are scored the same way.

Errors are in kWh on hours with an observed (cleaned) target. Because buildings
differ 100-1,000x in size, pooled MAE/RMSE are dominated by large buildings;
CV(RMSE) per building (RMSE / mean load, %) is reported alongside as a
scale-free view.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def scores(y_true, y_pred) -> dict:
    y_true, y_pred = np.asarray(y_true, dtype=float), np.asarray(y_pred, dtype=float)
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    return {
        "MAE": float(mean_absolute_error(y_true, y_pred)),
        "RMSE": rmse,
        "R2": float(r2_score(y_true, y_pred)),
        "CV(RMSE) %": rmse / float(y_true.mean()) * 100,
    }


def evaluate(df: pd.DataFrame, pred_col: str, target: str = "kwh") -> dict:
    """Pooled scores plus the median per-building CV(RMSE)."""
    d = df[df[target].notna()]
    out = scores(d[target], d[pred_col])
    per_building = d.groupby("building_id", observed=True).apply(
        lambda g: np.sqrt(((g[target] - g[pred_col]) ** 2).mean()) / g[target].mean() * 100)
    out["median building CV(RMSE) %"] = float(per_building.median())
    return out


def by_group(df: pd.DataFrame, pred_col: str, group: str, target: str = "kwh") -> pd.DataFrame:
    d = df[df[target].notna()]
    return pd.DataFrame({g: scores(x[target], x[pred_col]) for g, x in d.groupby(group, observed=True)}).T
