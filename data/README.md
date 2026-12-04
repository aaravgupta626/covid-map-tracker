# Data

## `time_series_covid19_confirmed_global.csv`

Johns Hopkins CSSE COVID-19 global confirmed-cases time series, downloaded
2026-12-04 from:

`https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/csse_covid_19_data/csse_covid_19_time_series/time_series_covid19_confirmed_global.csv`

- **Rows:** 289 (201 countries; 91 rows carry a Province/State value)
- **Date columns:** 1/22/20 → 3/9/23 (1,143 dates)
- **Size:** 1,819,904 bytes
- **md5:** `2c1fd68f3bc3f496d9189de0673211e8`
- **Licence:** the JHU CSSE COVID-19 data is released for educational and
  academic research use; see the source repository for terms.

The file is **archived**: Johns Hopkins stopped updating the CSSE time series
in March 2023, so 3/9/23 is the last date and the file will not change.
That is why a copy is bundled here instead of fetched at run time.

## Verification

- Re-fetch and check with `scripts/download_data.py` (verifies row count,
  last date column, and md5 against this copy).
- Sanity checks, verified 2026-12-04: no missing values in the case columns,
  no negative counts, world total 6,789,073 on 6/5/20 and 676,570,149 on
  3/9/23 (raw column sums, including the two rows with no coordinates that
  the map skips — see the README).

## Columns

`Province/State`, `Country/Region`, `Lat`, `Long`, then one column per date
(`M/D/YY`) holding cumulative confirmed cases for that location on that date.
