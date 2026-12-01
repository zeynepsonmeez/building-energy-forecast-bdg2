"""Builds the modelling table data/processed/hourly.parquet.

Steps:
  1. clean the raw electricity readings (src/data/clean.py)
  2. select buildings: 2016 completeness after cleaning, fixed number per type
  3. reshape and join meters, metadata and weather with DuckDB (sql/)
Also writes the cleaning/selection tables and a before/after figure to reports/.

Usage: python -m src.data.prepare
"""
import duckdb
import matplotlib.dates as mdates
import pandas as pd

from src.config import ROOT, load_config
from src.data.clean import clean
from src.viz import MUTED, SERIES, save, plt


def select_buildings(kwh: pd.DataFrame, meta: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Picks the modelling buildings using training-period (2016) data only."""
    sel = cfg["selection"]
    train_start, train_end = cfg["split"]["train"]
    completeness = kwh.loc[train_start:train_end].notna().mean()
    usage = meta.reindex(kwh.columns)["primaryspaceusage"]
    pool = pd.DataFrame({"space_usage": usage, "completeness_2016": completeness})
    pool = pool[(pool.completeness_2016 >= sel["min_completeness_2016"]) & pool.space_usage.isin(sel["space_usages"])]
    chosen = (
        pool.sort_index()
        .groupby("space_usage", group_keys=False)
        .sample(n=sel["per_type"], random_state=cfg["seed"])
    )
    chosen = chosen.join(meta[["site_id"]]).rename_axis("building_id").reset_index()
    return pool, chosen.sort_values(["space_usage", "building_id"])


def run_sql(con: duckdb.DuckDBPyConnection, name: str, **params) -> None:
    sql = (ROOT / "sql" / name).read_text(encoding="utf-8").format(**params)
    con.execute(sql)


def plot_cleaning_examples(raw: pd.DataFrame, cleaned: pd.DataFrame, masks: dict, path) -> None:
    """One panel per cleaning rule: the building where that rule removed the most readings."""
    fig, axes = plt.subplots(len(masks), 1, figsize=(11, 2.9 * len(masks)))
    for ax, (rule, mask) in zip(axes, masks.items()):
        # Most-affected building; for non-zero rules, skip cases stuck near zero so each panel looks distinct
        ranked = mask.sum().sort_values(ascending=False)
        visible = [c for c in ranked.index[ranked > 0]
                   if rule.startswith("zero") or raw[c][mask[c]].median() >= 0.2 * raw[c].median()]
        b = visible[0] if visible else ranked.index[0]
        start = pd.Timestamp(mask[b].idxmax())
        window = slice(start - pd.Timedelta(days=7), start + pd.Timedelta(days=14))
        r, c, m = raw.loc[window, b], cleaned.loc[window, b], mask.loc[window, b]
        ax.plot(r.index, r, color=MUTED, linewidth=1.2, label="raw reading")
        ax.plot(c.index, c, color=SERIES[0], label="kept")
        ax.scatter(r.index[m], r[m], s=10, color=SERIES[1], zorder=3, label="removed")
        ax.set_title(f"{rule}  ·  {b}", fontsize=11)
        ax.set_ylabel("kWh")
        ax.xaxis.set_major_locator(mdates.AutoDateLocator(maxticks=6))
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))
    axes[0].legend(loc="upper right", ncol=3)
    fig.suptitle("Cleaning removes meter faults: zero runs, frozen readings and spikes",
                 x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    save(fig, path)


def prepare() -> None:
    cfg = load_config()
    paths, cl = cfg["paths"], cfg["cleaning"]
    raw_dir, out_dir, tables, figures = paths["raw"], paths["processed"], paths["tables"], paths["figures"]
    out_dir.mkdir(parents=True, exist_ok=True)
    tables.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(raw_dir / "electricity.csv", parse_dates=["timestamp"], index_col="timestamp")
    raw = raw.apply(pd.to_numeric, errors="coerce")  # two all-empty columns are read as text
    meta = pd.read_csv(raw_dir / "metadata.csv", index_col="building_id")
    train_end = cfg["split"]["train"][1]

    # 1. Clean every building (rules are per building; the spike limit uses 2016 only)
    cleaned, summary_all, _ = clean(raw, train_end, cl["max_run_hours"], cl["spike_ratio"])

    # 2. Select buildings on cleaned 2016 completeness
    pool, chosen = select_buildings(cleaned, meta, cfg)
    ids = chosen.building_id.tolist()
    _, summary_sel, masks_sel = clean(raw[ids], train_end, cl["max_run_hours"], cl["spike_ratio"])
    chosen.to_csv(tables / "01_selected_buildings.csv", index=False)

    # 3. Reshape and join with DuckDB; temp files stay on the project drive
    con = duckdb.connect()
    con.execute(f"SET temp_directory = '{(out_dir / 'duckdb_tmp').as_posix()}'")
    meters_raw_wide = raw[ids].reset_index()
    meters_clean_wide = cleaned[ids].reset_index()
    con.register("meters_raw_wide", meters_raw_wide)
    con.register("meters_clean_wide", meters_clean_wide)
    con.execute(f"CREATE VIEW metadata_raw AS SELECT * FROM read_csv_auto('{(raw_dir / 'metadata.csv').as_posix()}')")
    con.execute(f"CREATE VIEW weather_raw AS SELECT * FROM read_csv_auto('{(raw_dir / 'weather.csv').as_posix()}')")
    run_sql(con, "01_meters_long.sql")
    run_sql(con, "02_weather_grid.sql", ffill_hours=cl["weather_ffill_hours"])
    run_sql(con, "03_hourly.sql")
    out = out_dir / "hourly.parquet"
    con.execute(f"COPY hourly TO '{out.as_posix()}' (FORMAT parquet)")
    n_rows, n_b, missing_raw, missing_clean, missing_temp = con.execute("""
        SELECT count(*), count(DISTINCT building_id),
               avg((kwh_raw IS NULL)::INT) * 100, avg((kwh IS NULL)::INT) * 100,
               avg((air_temp_c IS NULL)::INT) * 100
        FROM hourly""").fetchone()
    print(f"written {out}  ({n_rows:,} rows, {n_b} buildings)")

    # 4. Report tables
    fmt = lambda df: df.to_markdown(index=False, floatfmt=".2f")  # noqa: E731
    per_type = pool.space_usage.value_counts().rename_axis("space_usage").reset_index(name="eligible")
    per_type["selected"] = per_type.space_usage.map(chosen.space_usage.value_counts())
    report = [
        "# Cleaning and selection",
        "",
        f"## Cleaning rules — all {raw.shape[1]:,} buildings",
        "",
        fmt(summary_all),
        "",
        f"## Cleaning rules — {len(ids)} selected buildings",
        "",
        fmt(summary_sel),
        "",
        "## Selection (2016 completeness after cleaning ≥ "
        f"{cfg['selection']['min_completeness_2016']:.0%}, {cfg['selection']['per_type']} per type, seed {cfg['seed']})",
        "",
        fmt(per_type),
        "",
        "## Modelling table",
        "",
        f"- {n_rows:,} rows = {n_b} buildings × {n_rows // n_b:,} hours",
        f"- Target missing: {missing_raw:.2f}% before cleaning → {missing_clean:.2f}% after",
        f"- Air temperature missing after {cl['weather_ffill_hours']} h forward fill: {missing_temp:.2f}%",
        "",
    ]
    (tables / "01_cleaning_selection.md").write_text("\n".join(report), encoding="utf-8")
    print(f"table   {tables / '01_cleaning_selection.md'}")

    # 5. Before/after figure: one example per cleaning rule
    plot_cleaning_examples(raw[ids], cleaned[ids], masks_sel, figures / "01_cleaning_before_after.png")


main = prepare  # common entry point used by run_all.py


if __name__ == "__main__":
    prepare()
