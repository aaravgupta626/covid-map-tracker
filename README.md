# COVID-19 Map Tracker

A world map of confirmed COVID-19 cases, built from the Johns Hopkins CSSE
global time series. Pick any date in the file and get a standalone HTML map
plus a top-10 summary.

## What this is

The original was a 3-cell notebook from December 2020: load the JHU CSV, draw
a folium map for the hard-coded date **6/5/20**, print a dtype. It ran, but
three things were wrong with it as a deliverable:

1. **The date was hard-coded.** The map could only ever show 6/5/20.
2. **Every location got an identical pin.** A place with 100 cases looked
   exactly like a place with 2 million - the map encoded no magnitude.
3. **The map was never saved.** It only rendered inside the notebook.

This rebuild fixes all three: the date is a parameter (CLI `--date` or the
`DATE` variable in the notebook), each location gets a circle marker sized by
its case count, and the map is exported as a standalone HTML file.

## Quick start

```bash
pip install -r requirements.txt

# Latest date in the file (3/9/23)
python -m src.covid_map

# The original notebook's date
python -m src.covid_map --date 6/5/20

# Any other date in the file
python -m src.covid_map --date 1/22/20
```

Output goes to `results/`: `covid_map_<date>.html` and `summary_<date>.md`.
Or run the notebook: `notebooks/covid_map_tracker.ipynb` (executed, 8 cells,
0 errors).

## Verified results

Data: JHU CSSE `time_series_covid19_confirmed_global.csv`, 289 rows
(201 countries, some with province/state rows), dates 1/22/20 → 3/9/23.
The file is archived - Johns Hopkins stopped updating it in March 2023, so
3/9/23 is the last date. A copy is bundled in `data/`; run
`scripts/download_data.py` to re-fetch and verify it (md5 checked).

| Date | Locations plotted | World total (plotted) | Top location |
| --- | ---: | ---: | --- |
| 6/5/20 (original date) | 287 | 6,785,689 | US - 1,902,280 (28.03%) |
| 3/9/23 (last date) | 287 | 675,048,320 | US - 103,802,702 (15.38%) |

Two rows have no coordinates and cannot be placed on a map. They are counted
and named in every summary rather than silently dropped:

- **Repatriated Travellers, Canada** - 0 cases on 6/5/20, 13 on 3/9/23.
- **Unknown, China** - 3,384 cases on 6/5/20, 1,521,816 on 3/9/23. This is
  why the plotted world total is lower than the file's raw column sum.

Top 10 on 6/5/20: US 1,902,280; Brazil 653,103; Russia 449,256; United
Kingdom 262,727; Spain 240,978; India 236,184; Italy 234,531; France
188,808; Peru 187,400; Germany 183,271.

## How the map encodes cases

Circle markers, radius ∝ √cases (capped at 30 px so the largest counts stay
readable), colour bands from yellow (<1,000) through orange to dark red
(≥10M). Hover for the location name; click for the case count and date.

## Limitations

- **Historical snapshot, not a live tracker.** The source file ends
  3/9/23 and will never be updated. The repo is a record of the pandemic's
  first three years, not a current dashboard.
- Case counts are confirmed cases as reported to JHU; they undercount true
  infections everywhere, and reporting definitions changed over time.
- Country-level (plus provinces where the file splits them); there is no
  state/county detail except what the file itself carries.

## Files

| Path | What it is |
| --- | --- |
| `src/covid_map.py` | The pipeline: load, validate, map, summarise, CLI |
| `notebooks/covid_map_tracker.ipynb` | Cleaned original notebook, executed |
| `scripts/download_data.py` | Re-fetch the JHU file and verify md5/shape |
| `scripts/build_notebook.py` | Rebuilds + executes the notebook from scratch |
| `data/time_series_covid19_confirmed_global.csv` | Bundled JHU data (1.8 MB) + `data/README.md` |
| `results/` | Exported maps + summaries for 6/5/20 and 3/9/23 |
| `tests/test_covid_map.py` | 9 tests (synthetic data, no network) |

## What I'd do next

- A time-slider map (one layer per month) instead of one map per date.
- Deaths and recovered series from the same JHU repo, as toggleable layers.
- A per-capita view (cases per 100k), which reorders the top 10 substantially.
