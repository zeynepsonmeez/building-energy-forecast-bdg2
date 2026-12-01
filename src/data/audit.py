"""Audits the raw BDG2 files and writes reports/tables/data_audit.md.

Every data-quality figure quoted in the documentation (missing/zero shares,
building types, zero and stuck-meter runs) is produced here, so it can be re-checked.

Usage: python -m src.data.audit
"""
import time

import numpy as np
import pandas as pd

from src.config import load_config
from src.data.clean import spikes


def run_lengths(mask: pd.DataFrame) -> list[np.ndarray]:
    """Lengths of consecutive True runs, one array per column."""
    lengths = []
    for col in mask.to_numpy(dtype=np.int8).T:
        edges = np.diff(np.r_[0, col, 0])
        lengths.append(np.flatnonzero(edges == -1) - np.flatnonzero(edges == 1))
    return lengths


def long_run_stats(mask: pd.DataFrame, min_len: int) -> tuple[int, float]:
    """Buildings with at least one run >= min_len, and share of cells inside such runs (%)."""
    runs = run_lengths(mask)
    buildings = sum(bool((r >= min_len).any()) for r in runs)
    cells = sum(int(r[r >= min_len].sum()) for r in runs)
    return buildings, cells / mask.size * 100


def pct(x: float) -> str:
    return f"{x:.2f}%"


def audit() -> str:
    cfg = load_config()
    raw = cfg["paths"]["raw"]
    sel, max_run = cfg["selection"], cfg["cleaning"]["max_run_hours"]

    start = time.perf_counter()
    elec = pd.read_csv(raw / "electricity.csv", parse_dates=["timestamp"], index_col="timestamp")
    read_seconds = time.perf_counter() - start
    meta = pd.read_csv(raw / "metadata.csv", index_col="building_id")
    weather = pd.read_csv(raw / "weather.csv", parse_dates=["timestamp"])

    lines = ["# Data audit — BDG2 raw files", ""]

    # 1. Shapes and coverage
    expected_hours = pd.date_range(elec.index.min(), elec.index.max(), freq="h")
    lines += [
        "## Files",
        "",
        "| File | Rows | Columns |",
        "|---|---|---|",
        f"| electricity.csv | {len(elec):,} | {elec.shape[1] + 1:,} (timestamp + {elec.shape[1]:,} buildings) |",
        f"| metadata.csv | {len(meta):,} | {meta.shape[1] + 1} |",
        f"| weather.csv | {len(weather):,} | {weather.shape[1]} |",
        "",
        f"- Period: {elec.index.min()} – {elec.index.max()} (local time)",
        f"- Duplicate timestamps: {elec.index.duplicated().sum()} · missing hours vs. a regular hourly grid: "
        f"{len(expected_hours.difference(elec.index))}",
        f"- electricity.csv read time (pandas): {read_seconds:.1f} s",
        "",
    ]

    # 2. Target quality
    values = elec.to_numpy()
    lines += [
        "## Target (electricity, kWh)",
        "",
        f"- Missing: {pct(np.isnan(values).mean() * 100)} · zero: {pct((values == 0).mean() * 100)} "
        f"· negative: {int((values < 0).sum())}",
    ]
    for year in (2016, 2017):
        lines.append(f"- Missing in {year}: {pct(elec.loc[str(year)].isna().to_numpy().mean() * 100)}")
    lines.append("")

    # 3. Building types (all electricity buildings)
    usage = meta.reindex(elec.columns)["primaryspaceusage"].fillna("(missing)")
    counts = usage.value_counts()
    lines += ["## Building types (all electricity buildings)", "", "| Type | Buildings | Share |", "|---|---|---|"]
    lines += [f"| {t} | {n} | {pct(n / counts.sum() * 100)} |" for t, n in counts.items()]
    lines.append("")

    # 4. Candidate buildings for modelling (2016 completeness only)
    completeness = elec.loc["2016"].notna().mean()
    eligible = completeness >= sel["min_completeness_2016"]
    candidates = elec.columns[eligible & usage.isin(sel["space_usages"])]
    cand = elec[candidates]
    lines += [
        "## Candidate buildings",
        "",
        f"- 2016 completeness ≥ {sel['min_completeness_2016']:.0%}: {int(eligible.sum())} buildings",
        f"- … and in the {len(sel['space_usages'])} selected types: {len(candidates)} buildings",
        "",
        "| Type | Candidates |",
        "|---|---|",
    ]
    lines += [f"| {t} | {n} |" for t, n in usage[candidates].value_counts().items()]
    lines.append("")

    # 5. Data-quality issues inside the candidates
    zero_b, zero_cells = long_run_stats(cand.eq(0), max_run)
    stuck_b, stuck_cells = long_run_stats(cand.diff().eq(0) & cand.ne(0), max_run)
    ratio = cfg["cleaning"]["spike_ratio"]
    spike_mask = spikes(cand, cfg["split"]["train"][1], ratio)  # limit fitted on 2016 only
    lines += [
        f"## Quality issues in the {len(candidates)} candidates",
        "",
        "| Issue | Buildings affected | Share of cells |",
        "|---|---|---|",
        f"| Zero runs ≥ {max_run} h | {zero_b} ({zero_b / len(candidates):.0%}) | {pct(zero_cells)} |",
        f"| Constant non-zero runs ≥ {max_run} h (stuck meter) | {stuck_b} ({stuck_b / len(candidates):.0%}) "
        f"| {pct(stuck_cells)} |",
        f"| Spikes: kWh > {ratio:g}× the building's 2016 p99.9 | {int(spike_mask.any().sum())} "
        f"| {pct(spike_mask.to_numpy().mean() * 100)} |",
        f"| Missing | – | {pct(cand.isna().to_numpy().mean() * 100)} |",
        "",
    ]

    # 6. Weather and metadata completeness
    lines += ["## Weather missingness", "", "| Column | Missing |", "|---|---|"]
    lines += [f"| {c} | {pct(v)} |" for c, v in weather.isna().mean().mul(100).items()]
    lines += ["", "## Metadata missingness", "", "| Column | Missing |", "|---|---|"]
    lines += [f"| {c} | {pct(v)} |" for c, v in meta.isna().mean().mul(100).sort_values().items()]

    report = "\n".join(lines) + "\n"
    out = cfg["paths"]["tables"] / "data_audit.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(f"written {out}")
    return report


main = audit  # common entry point used by run_all.py


if __name__ == "__main__":
    audit()
