"""Build notebooks/covid_map_tracker.ipynb (cleaned original, executed).

The original notebook (2020-12-26) was 3 cells: load the JHU CSV, draw a
folium map with identical pins for the hard-coded date 6/5/20, and print a
dtype. This script rebuilds it as a documented notebook that parameterises
the date, sizes markers by case count, exports the map HTML, and adds a
top-10 summary — then executes it with nbclient so the saved outputs are
real.
"""

from __future__ import annotations

import sys
import textwrap
from pathlib import Path

import nbformat as nbf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
NB_PATH = ROOT / "notebooks" / "covid_map_tracker.ipynb"


def md(text: str):
    return nbf.v4.new_markdown_cell(textwrap.dedent(text).strip())


def code(text: str):
    return nbf.v4.new_code_cell(textwrap.dedent(text).strip())


def build() -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12.3"},
    }
    nb.cells = [
        md(
            """
            # COVID-19 Map Tracker

            A world map of confirmed COVID-19 cases, built from the Johns Hopkins
            CSSE global time series. Pick any date in the file; the map below uses
            the original notebook's date, **6/5/20**, and the exported map in
            `results/` also covers the file's last date, **3/9/23**.

            The original (Dec 2020) hard-coded the date, drew identical pins for
            every location regardless of case count, and never saved the map.
            This version parameterises the date, sizes each marker by the case
            count, and exports a standalone HTML map plus a top-10 summary.

            Data: Johns Hopkins CSSE, `time_series_covid19_confirmed_global.csv`
            (archived — Johns Hopkins stopped updating it in March 2023, so the
            last date in the file is 3/9/23). A copy is bundled in `data/`;
            `scripts/download_data.py` re-fetches and verifies it.
            """
        ),
        code(
            """
            import pandas as pd
            import folium

            DATA = "../data/time_series_covid19_confirmed_global.csv"
            DATE = "6/5/20"  # change to any date column in the file, e.g. "3/9/23"

            data = pd.read_csv(DATA)
            print(data.shape)
            print("dates:", data.columns[4], "->", data.columns[-1])
            data.head()
            """
        ),
        md(
            """
            The file has one row per location (289 rows: 201 countries, some with
            province/state rows). Two rows have no coordinates — "Repatriated
            Travellers, Canada" and "Unknown, China" — so they cannot be placed
            on a map; they are counted and named below rather than silently
            dropped.
            """
        ),
        code(
            """
            assert DATE in data.columns, f"{DATE} is not a date column in the file"

            # Circle markers sized by case count: the original drew identical
            # pins, so a map of 100 cases looked the same as a map of 2 million.
            import math

            def radius(cases):
                return max(2.0, min(30.0, 2.0 * math.sqrt(max(cases, 0)) / 10.0))

            world = folium.Map(location=[20, 0], zoom_start=2)
            skipped = []
            for _, row in data.iterrows():
                if pd.isna(row["Lat"]):
                    label = row["Country/Region"]
                    if pd.notna(row["Province/State"]):
                        label = f"{row['Province/State']}, {label}"
                    skipped.append((label, int(row[DATE])))
                    continue
                label = row["Country/Region"]
                if pd.notna(row["Province/State"]):
                    label = f"{row['Province/State']}, {label}"
                folium.CircleMarker(
                    location=[row["Lat"], row["Long"]],
                    radius=radius(row[DATE]),
                    color="#E31A1C",
                    fill=True,
                    fill_opacity=0.6,
                    popup=f"{label}<br>{int(row[DATE]):,} confirmed cases<br>as of {DATE}",
                    tooltip=label,
                ).add_to(world)

            print(f"plotted {len(data) - len(skipped)} locations; skipped (no coordinates): {skipped}")
            print(f"world total on {DATE}: {int(data[DATE].sum()):,}")
            world
            """
        ),
        md(
            """
            ## Top 10 locations on the chosen date
            """
        ),
        code(
            """
            top = (
                data[["Country/Region", DATE]]
                .rename(columns={DATE: "cases"})
                .sort_values("cases", ascending=False)
                .head(10)
            )
            top["share_pct"] = (top["cases"] / data[DATE].sum() * 100).round(2)
            top
            """
        ),
        md(
            """
            ## Export the map

            The original notebook never saved the map — it only rendered it in
            the notebook. The standalone file below is the deliverable; open it
            in any browser.
            """
        ),
        code(
            """
            out = f"../results/covid_map_{DATE.replace('/', '-')}.html"
            world.save(out)
            print(f"saved {out}")
            """
        ),
    ]
    return nb


def main() -> int:
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    nb = build()
    nbf.write(nb, NB_PATH)
    print(f"wrote {NB_PATH}")
    from nbclient import NotebookClient

    client = NotebookClient(
        nb, timeout=300, kernel_name="python3",
        resources={"metadata": {"path": str(ROOT / "notebooks")}},
    )
    client.execute()
    nbf.write(nb, NB_PATH)
    errors = [
        (i, o.get("ename"), o.get("evalue"))
        for i, c in enumerate(nb.cells)
        for o in c.get("outputs", [])
        if o.get("output_type") == "error"
    ]
    if errors:
        print(f"ERRORS: {errors}", file=sys.stderr)
        return 1
    print(f"executed {NB_PATH}: {len(nb.cells)} cells, 0 errors")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
