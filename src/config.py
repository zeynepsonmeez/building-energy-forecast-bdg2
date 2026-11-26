"""Loads configs/config.yaml and resolves paths relative to the project root."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_config(path: Path = ROOT / "configs" / "config.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["paths"] = {name: ROOT / p for name, p in cfg["paths"].items()}
    return cfg
