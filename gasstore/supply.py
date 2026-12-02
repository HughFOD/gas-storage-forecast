"""Monthly US gas supply and exports from EIA: LNG exports, dry production and
pipeline exports to Mexico. These drive storage too, especially in summer, but EIA
publishes them about three months late, so each week only sees the month
config.SUPPLY_LAG_MONTHS earlier. Optional: the analysis runs without them.
"""
from __future__ import annotations

import io

import pandas as pd

from . import config

FEATURES = ["lng_bcfd", "prod_bcfd", "mex_bcfd", "lng_yoy", "prod_yoy"]


def _parse(content: bytes, name: str) -> pd.Series:
    raw = pd.read_excel(io.BytesIO(content), sheet_name="Data 1", header=None)
    hdr = raw.index[raw.iloc[:, 0].astype(str).str.strip().str.lower() == "date"]
    df = raw.iloc[int(hdr[0]) + 1 if len(hdr) else 0:, :2]
    df.columns = ["month", name]
    df["month"] = pd.to_datetime(df["month"], errors="coerce").dt.to_period("M")
    df[name] = pd.to_numeric(df[name], errors="coerce")
    return df.dropna().set_index("month")[name]


def fetch_supply(refresh: bool = True) -> pd.DataFrame | None:
    """month (Period), lng_exports, dry_production, mexico_exports in MMcf per month."""
    cache = config.RAW / "supply_monthly.csv"
    if cache.exists() and not refresh:
        df = pd.read_csv(cache)
        df["month"] = pd.PeriodIndex(df["month"], freq="M")
        return df
    try:
        import requests

        cols = []
        for name, url in config.SUPPLY_SERIES.items():
            r = requests.get(url, timeout=60, headers={"User-Agent": "gas-storage-nowcast (student project)"})
            r.raise_for_status()
            cols.append(_parse(r.content, name))
        df = pd.concat(cols, axis=1).dropna().reset_index()
        df.to_csv(cache, index=False)
        print(f"  Downloaded EIA monthly supply data through {df['month'].max()}")
        return df
    except Exception as e:  # noqa: BLE001
        print(f"  !! Couldn't download supply data ({e}); skipping the supply model.")
        if cache.exists():
            df = pd.read_csv(cache)
            df["month"] = pd.PeriodIndex(df["month"], freq="M")
            return df
        return None


def weekly_features(weeks: pd.Series, monthly: pd.DataFrame) -> pd.DataFrame:
    """For each week, the supply figures for the month SUPPLY_LAG_MONTHS before it, in
    billion cubic feet per day, plus their change from a year earlier."""
    m = monthly.set_index("month").sort_index()
    days = m.index.to_timestamp(how="end").day
    bcfd = pd.DataFrame({"lng_bcfd": m["lng_exports"] / days / 1000,
                         "prod_bcfd": m["dry_production"] / days / 1000,
                         "mex_bcfd": m["mexico_exports"] / days / 1000}, index=m.index)
    bcfd["lng_yoy"] = bcfd["lng_bcfd"] - bcfd["lng_bcfd"].shift(12)
    bcfd["prod_yoy"] = bcfd["prod_bcfd"] - bcfd["prod_bcfd"].shift(12)
    use = pd.to_datetime(weeks).dt.to_period("M") - config.SUPPLY_LAG_MONTHS
    out = bcfd.reindex(use)
    out.index = weeks.index
    return out
