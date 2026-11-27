"""Shared figure style so every chart in reports/figures looks the same.

Colours follow a colour-blind-checked categorical palette in a fixed order;
each building type always gets the same colour across all figures.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
GRID = "#e4e3df"

SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
MUTED = "#a9a8a2"

TYPE_COLORS = {
    "Education": SERIES[0],
    "Office": SERIES[1],
    "Entertainment/public assembly": SERIES[2],
    "Public services": SERIES[3],
    "Lodging/residential": SERIES[4],
}
TYPE_LABELS = {
    "Education": "Education",
    "Office": "Office",
    "Entertainment/public assembly": "Entertainment",
    "Public services": "Public services",
    "Lodging/residential": "Lodging",
}

# Single-hue sequential ramp (light -> dark) for heatmaps
SEQUENTIAL = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]

plt.rcParams.update({
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "font.family": "Arial",
    "font.size": 11,
    "text.color": TEXT,
    "axes.labelcolor": TEXT_SECONDARY,
    "axes.edgecolor": GRID,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": GRID,
    "grid.linewidth": 0.8,
    "xtick.color": TEXT_SECONDARY,
    "ytick.color": TEXT_SECONDARY,
    "lines.linewidth": 1.6,
    "legend.frameon": False,
})


def save(fig: plt.Figure, path: Path) -> None:
    """Saves a slide-ready PNG (200 dpi) and closes the figure."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"figure  {path}")
