"""Re-download the JHU CSSE global confirmed-cases time series and verify it.

The file is archived (Johns Hopkins stopped updating it in March 2023), so
the bundled copy in data/ is the reference; this script re-fetches it and
checks the download matches the bundled file's shape and md5.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
DATA_DIR = HERE.parent / "data"
FILENAME = "time_series_covid19_confirmed_global.csv"
URL = (
    "https://raw.githubusercontent.com/CSSEGISandData/COVID-19/master/"
    "csse_covid_19_data/csse_covid_19_time_series/" + FILENAME
)
EXPECTED_MD5 = "2c1fd68f3bc3f496d9189de0673211e8"
EXPECTED_ROWS = 289
EXPECTED_LAST_DATE = "3/9/23"


def md5_of(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def main() -> int:
    target = DATA_DIR / FILENAME
    print(f"downloading {URL}")
    try:
        resp = requests.get(URL, timeout=120)
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"download failed: {exc}", file=sys.stderr)
        return 1
    tmp = DATA_DIR / (FILENAME + ".tmp")
    tmp.write_bytes(resp.content)
    df = pd.read_csv(tmp)
    checks = {
        "rows": len(df) == EXPECTED_ROWS,
        "last date column": str(df.columns[-1]) == EXPECTED_LAST_DATE,
        "md5": md5_of(tmp) == EXPECTED_MD5,
    }
    for name, ok in checks.items():
        print(f"  {'OK ' if ok else 'FAIL'} {name}")
    if not all(checks.values()):
        print("downloaded file does not match the bundled copy; keeping the old one.",
              file=sys.stderr)
        tmp.unlink()
        return 1
    tmp.replace(target)
    print(f"saved {target} ({len(df)} rows, through {df.columns[-1]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
