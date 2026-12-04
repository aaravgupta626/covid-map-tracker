"""COVID-19 world map tracker.

Builds a folium map of confirmed COVID-19 cases per location for a chosen
date, from the Johns Hopkins CSSE global time series (archived; the file's
last date is 2023-03-09).

The original notebook hard-coded the date to 6/5/20, plotted identical pins
for every location (no encoding of case counts), and never saved the map.
This rebuild parameterises the date, sizes each marker by the case count,
and exports the map as a standalone HTML file plus a top-10 summary.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import folium
import pandas as pd

DATA_URL = (
    "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/"
    "csse_covid_19_data/csse_covid_19_time_series/"
    "time_series_covid19_confirmed_global.csv"
)
DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / (
    "time_series_covid19_confirmed_global.csv"
)

DATE_COLUMNS_START = 4  # first four columns are Province/State, Country/Region, Lat, Long


def load_data(path: str | Path = DEFAULT_DATA) -> pd.DataFrame:
    """Load the JHU global confirmed-cases time series and validate it."""
    df = pd.read_csv(path)
    expected = ["Province/State", "Country/Region", "Lat", "Long"]
    if list(df.columns[:4]) != expected:
        raise ValueError(f"unexpected columns: {list(df.columns[:4])}")
    date_cols = list(df.columns[DATE_COLUMNS_START:])
    if not date_cols:
        raise ValueError("no date columns found in the file")
    if df[date_cols].isna().any().any():
        raise ValueError("missing values in the case-count columns")
    if (df[date_cols] < 0).any().any():
        raise ValueError("negative case counts in the file")
    return df


def available_dates(df: pd.DataFrame) -> list[str]:
    return list(df.columns[DATE_COLUMNS_START:])


def latest_date(df: pd.DataFrame) -> str:
    return available_dates(df)[-1]


def location_label(row: pd.Series) -> str:
    """'Country' or 'Province, Country' for rows that have a province/state."""
    country = str(row["Country/Region"])
    province = row["Province/State"]
    if pd.notna(province) and str(province).strip():
        return f"{province}, {country}"
    return country


def prepare_rows(df: pd.DataFrame, date: str) -> pd.DataFrame:
    """One row per mappable location for `date`, with case counts.

    Rows with missing coordinates (the two cruise-ship rows in the JHU file)
    cannot be placed on a map and are dropped; the caller reports how many.
    """
    if date not in available_dates(df):
        raise ValueError(
            f"date {date!r} is not in the file "
            f"(range {available_dates(df)[0]} to {available_dates(df)[-1]})"
        )
    out = df[["Province/State", "Country/Region", "Lat", "Long"]].copy()
    out["cases"] = pd.to_numeric(df[date])
    out["label"] = df.apply(location_label, axis=1)
    dropped = out[out["Lat"].isna()]
    dropped_labels = [
        f"{r['label']} ({int(r['cases']):,} cases)"
        for _, r in dropped.iterrows()
    ]
    n_dropped = len(dropped_labels)
    out = out.dropna(subset=["Lat", "Long"]).reset_index(drop=True)
    return out, n_dropped, dropped_labels


def marker_radius(cases: float) -> float:
    """Radius in pixels, scaled so the largest counts stay readable.

    Square-root scaling: a place with 100x the cases gets a 10x radius.
    """
    if cases <= 0:
        return 2.0
    return max(2.0, min(30.0, 2.0 * math.sqrt(cases) / 10.0))


def marker_color(cases: float) -> str:
    if cases >= 10_000_000:
        return "#800026"
    if cases >= 1_000_000:
        return "#BD0026"
    if cases >= 100_000:
        return "#E31A1C"
    if cases >= 10_000:
        return "#FC4E2A"
    if cases >= 1_000:
        return "#FD8D3C"
    return "#FEB24C"


def build_map(rows: pd.DataFrame, date: str) -> folium.Map:
    """Folium map with one circle marker per location, sized by case count."""
    world = folium.Map(location=[20, 0], zoom_start=2)
    for _, r in rows.sort_values("cases").iterrows():
        folium.CircleMarker(
            location=[r["Lat"], r["Long"]],
            radius=marker_radius(float(r["cases"])),
            color=marker_color(float(r["cases"])),
            fill=True,
            fill_opacity=0.6,
            popup=(
                f"{r['label']}<br>{int(r['cases']):,} confirmed cases"
                f"<br>as of {date}"
            ),
            tooltip=r["label"],
        ).add_to(world)
    return world


def top_table(rows: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Top `n` locations by case count, with share of the plotted total."""
    top = rows.sort_values("cases", ascending=False).head(n).copy()
    total = int(rows["cases"].sum())
    top["share_pct"] = (top["cases"] / total * 100).round(2)
    return top[["label", "cases", "share_pct"]].reset_index(drop=True)


def run(date: str | None, data_path: str | Path, out_dir: str | Path) -> dict:
    """Build the map + summary for `date` (default: latest in the file).

    Returns a dict of run facts for the caller to print / save.
    """
    df = load_data(data_path)
    date = date or latest_date(df)
    rows, n_dropped, dropped_labels = prepare_rows(df, date)
    world = build_map(rows, date)

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    safe_date = date.replace("/", "-")
    map_path = out_dir / f"covid_map_{safe_date}.html"
    world.save(str(map_path))

    top = top_table(rows)
    summary_path = out_dir / f"summary_{safe_date}.md"
    lines = [
        f"# COVID-19 confirmed cases — {date}",
        "",
        f"Source: Johns Hopkins CSSE global time series "
        f"({len(df)} rows, {len(rows)} plotted, {n_dropped} skipped: no coordinates).",
        f"World total (plotted locations): {int(rows['cases'].sum()):,}.",
    ]
    if dropped_labels:
        lines.append(
            "Skipped rows (no coordinates, so not on the map): "
            + "; ".join(dropped_labels)
            + "."
        )
        lines.append("")
    lines += [
        "## Top 10 locations",
        "",
        "| Location | Confirmed cases | Share of plotted total |",
        "| --- | ---: | ---: |",
    ]
    for _, r in top.iterrows():
        lines.append(f"| {r['label']} | {int(r['cases']):,} | {r['share_pct']:.2f}% |")
    summary_path.write_text("\n".join(lines) + "\n")

    return {
        "date": date,
        "locations": len(rows),
        "skipped_no_coords": n_dropped,
        "world_total": int(rows["cases"].sum()),
        "map_path": str(map_path),
        "summary_path": str(summary_path),
        "top_location": top.iloc[0]["label"],
        "top_cases": int(top.iloc[0]["cases"]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--date",
        default=None,
        help="date column to map, e.g. 6/5/20 (default: latest in the file)",
    )
    parser.add_argument(
        "--data",
        default=str(DEFAULT_DATA),
        help="path to the JHU confirmed-cases CSV",
    )
    parser.add_argument(
        "--out-dir",
        default=str(Path(__file__).resolve().parent.parent / "results"),
        help="directory for the map HTML and summary",
    )
    args = parser.parse_args(argv)
    try:
        facts = run(args.date, args.data, args.out_dir)
    except (ValueError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Date: {facts['date']}")
    print(f"Locations plotted: {facts['locations']} "
          f"({facts['skipped_no_coords']} skipped: no coordinates)")
    print(f"World total: {facts['world_total']:,}")
    print(f"Top location: {facts['top_location']} ({facts['top_cases']:,})")
    print(f"Map: {facts['map_path']}")
    print(f"Summary: {facts['summary_path']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
