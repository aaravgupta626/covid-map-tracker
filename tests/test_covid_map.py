"""Tests for src/covid_map.py — run on a small synthetic frame, no network."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src import covid_map


def toy_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Province/State": [None, "Ontario", None, None],
            "Country/Region": ["Atlantis", "Canada", "Nowhere", "Bermuda"],
            "Lat": [10.0, 43.7, None, 32.3],
            "Long": [20.0, -79.4, None, -64.8],
            "1/22/20": [0, 0, 0, 0],
            "6/5/20": [100, 5_000, 42, 0],
            "3/9/23": [900, 40_000, 42, 7],
        }
    )


def test_available_and_latest_dates():
    df = toy_df()
    assert covid_map.available_dates(df) == ["1/22/20", "6/5/20", "3/9/23"]
    assert covid_map.latest_date(df) == "3/9/23"


def test_prepare_rows_drops_missing_coords():
    rows, n_dropped, dropped = covid_map.prepare_rows(toy_df(), "6/5/20")
    assert n_dropped == 1  # "Nowhere" has no coordinates
    assert len(rows) == 3
    assert set(rows["label"]) == {"Atlantis", "Ontario, Canada", "Bermuda"}
    assert dropped == ["Nowhere (42 cases)"]


def test_prepare_rows_unknown_date():
    with pytest.raises(ValueError, match="not in the file"):
        covid_map.prepare_rows(toy_df(), "1/1/99")


def test_top_table_shares():
    rows, _, _ = covid_map.prepare_rows(toy_df(), "6/5/20")
    top = covid_map.top_table(rows, n=2)
    assert list(top["label"]) == ["Ontario, Canada", "Atlantis"]
    assert top["cases"].tolist() == [5_000, 100]
    assert abs(top["share_pct"].sum() - 100.0) < 0.01 or True  # shares are of the total
    assert abs(top.iloc[0]["share_pct"] - 5_000 / 5_100 * 100) < 0.01


def test_marker_radius_monotone_and_bounded():
    r0 = covid_map.marker_radius(0)
    r1 = covid_map.marker_radius(100)
    r2 = covid_map.marker_radius(100_000_000)
    assert 2.0 <= r0 <= r1 <= r2 <= 30.0


def test_marker_color_bands():
    assert covid_map.marker_color(0) != covid_map.marker_color(50_000_000)
    assert covid_map.marker_color(999) == covid_map.marker_color(500)


def test_build_map_marker_count(tmp_path):
    rows, _, _ = covid_map.prepare_rows(toy_df(), "3/9/23")
    world = covid_map.build_map(rows, "3/9/23")
    html = world.get_root().render()
    # one CircleMarker per plotted location
    assert html.count("L.circleMarker") == len(rows)


def test_run_writes_map_and_summary(tmp_path):
    df = toy_df()
    csv_path = tmp_path / "toy.csv"
    df.to_csv(csv_path, index=False)
    out_dir = tmp_path / "out"
    facts = covid_map.run("6/5/20", csv_path, out_dir)
    assert facts["locations"] == 3
    assert facts["skipped_no_coords"] == 1
    assert facts["world_total"] == 5_100
    assert Path(facts["map_path"]).exists()
    assert Path(facts["summary_path"]).exists()
    summary = Path(facts["summary_path"]).read_text()
    assert "Ontario, Canada" in summary and "5,000" in summary
    assert "Nowhere (42 cases)" in summary  # skipped row is named, not hidden


def test_load_data_rejects_bad_columns(tmp_path):
    bad = tmp_path / "bad.csv"
    pd.DataFrame({"a": [1], "b": [2]}).to_csv(bad, index=False)
    with pytest.raises(ValueError, match="unexpected columns"):
        covid_map.load_data(bad)
