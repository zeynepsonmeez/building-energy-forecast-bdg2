"""Cleaning rules for the wide electricity table (rows = hours, columns = buildings).

Each rule only sets readings to NaN; rows are kept so every building keeps a
complete hourly grid for lag features later. Thresholds that are learned from
data (the spike limit) are fitted on the training period only.
"""
import numpy as np
import pandas as pd


def long_runs(mask: pd.DataFrame, min_len: int) -> pd.DataFrame:
    """True where a cell belongs to a run of True values at least `min_len` long."""
    out = np.zeros(mask.shape, dtype=bool)
    for j, col in enumerate(mask.to_numpy(dtype=np.int8).T):
        edges = np.diff(np.r_[0, col, 0])
        for start, end in zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)):
            if end - start >= min_len:
                out[start:end, j] = True
    return pd.DataFrame(out, index=mask.index, columns=mask.columns)


def zero_runs(kwh: pd.DataFrame, min_len: int) -> pd.DataFrame:
    """Meter reports exactly zero for a long stretch (outage or disconnected meter)."""
    return long_runs(kwh.eq(0), min_len)


def stuck_runs(kwh: pd.DataFrame, min_len: int) -> pd.DataFrame:
    """Meter repeats the same non-zero value for a long stretch (frozen reading).

    diff() == 0 marks every hour after the first of a constant stretch, so the
    first hour is added back to flag the whole run.
    """
    same_as_previous = kwh.diff().eq(0) & kwh.ne(0)
    runs = long_runs(same_as_previous, min_len - 1)
    return runs | runs.shift(-1, fill_value=False)


def spikes(kwh: pd.DataFrame, train_end: str, ratio: float) -> pd.DataFrame:
    """Physically implausible readings: above `ratio` x the building's training-period
    99.9th percentile.

    A tighter, distribution-based limit (median + k*IQR) was tried first and rejected:
    it flagged genuine level shifts in 2017 (e.g. a building whose use doubled), which
    would have removed hard cases from the test period and flattered the models.
    """
    limit = kwh.loc[:train_end].quantile(0.999)
    return kwh.gt(ratio * limit, axis=1)


def clean(kwh: pd.DataFrame, train_end: str, max_run: int, spike_ratio: float):
    """Applies all rules.

    Returns the cleaned table, a per-rule summary, and per-rule masks of the
    readings each rule removed (each reading counted once, under the first rule that hits it).
    """
    rules = {
        f"zero run >= {max_run} h": zero_runs(kwh, max_run),
        f"stuck meter >= {max_run} h": stuck_runs(kwh, max_run),
        f"spike > {spike_ratio:g}x training p99.9": spikes(kwh, train_end, spike_ratio),
    }
    observed = kwh.notna()
    removed = pd.DataFrame(False, index=kwh.index, columns=kwh.columns)
    masks, rows = {}, []
    for name, mask in rules.items():
        masks[name] = mask & observed & ~removed
        rows.append({"rule": name, "buildings": int(masks[name].any().sum()),
                     "readings": int(masks[name].to_numpy().sum())})
        removed |= masks[name]
    summary = pd.DataFrame(rows)
    summary["share_of_observed_%"] = summary.readings / observed.to_numpy().sum() * 100
    return kwh.mask(removed), summary, masks
