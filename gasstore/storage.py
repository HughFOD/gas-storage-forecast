"""EIA weekly natural gas storage (Lower 48, Bcf).

Three ways to get it, tried in order:
  1. the free Excel download on eia.gov (no key needed)
  2. the EIA API, if you have a free key in eia_key.txt or EIA_API_KEY
  3. a file you saved yourself at data/raw/storage_manual.csv with
     columns week_ending,storage_bcf
"""
from __future__ import annotations

import io
import os

import numpy as np
import pandas as pd

from . import config, sources


def parse_xls(content: bytes) -> pd.DataFrame:
    """Parse EIA's 'hist_xls' workbook. Sheet 'Data 1': two title rows, then
    a Date column and one value column."""
    raw = pd.read_excel(io.BytesIO(content), sheet_name="Data 1", header=None)
    # Find the header row: the first row whose first cell says "Date".
    hdr = raw.index[raw.iloc[:, 0].astype(str).str.strip().str.lower() == "date"]
    start = int(hdr[0]) + 1 if len(hdr) else 0
    df = raw.iloc[start:, :2].copy()
    df.columns = ["week_ending", "storage_bcf"]
    df["week_ending"] = pd.to_datetime(df["week_ending"], errors="coerce")
    df["storage_bcf"] = pd.to_numeric(df["storage_bcf"], errors="coerce")
    return _tidy(df)


def _tidy(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["storage_bcf"] = pd.to_numeric(df["storage_bcf"], errors="coerce")  # the API sends text
    df = df.dropna(subset=["week_ending", "storage_bcf"])
    df["week_ending"] = pd.to_datetime(df["week_ending"]).dt.normalize()
    df = df.drop_duplicates("week_ending", keep="last").sort_values("week_ending")
    return df.reset_index(drop=True)[["week_ending", "storage_bcf"]]


WNGSR_JSON = "https://ir.eia.gov/ngs/wngsr.json"
_REGION_IDS = {"r48": "total", "r31": "East", "r32": "Midwest", "r33": "South Central", "r34": "Mountain", "r35": "Pacific"}


def fetch_latest_report() -> pd.DataFrame:
    """The latest Weekly Natural Gas Storage Report as JSON (current week and the week
    before, for the Lower 48 and each region): a second route when the history files
    are refused. Columns: week_ending, total, East, Midwest, ...; raises on failure."""
    from .http import get

    j = get(WNGSR_JSON).json()
    rows = {}
    for s in j["series"]:
        code = s["series_id"].split("_")[-2]  # e.g. r31
        name = _REGION_IDS.get(code)
        if not name:
            continue
        for d, v in s["data"][:2]:            # current week and week ago (not the year-ago value)
            rows.setdefault(d, {})[name] = float(v)
    df = pd.DataFrame.from_dict(rows, orient="index").rename_axis("week_ending").reset_index()
    df["week_ending"] = pd.to_datetime(df["week_ending"])
    return df.sort_values("week_ending").reset_index(drop=True)


def _merge_latest(cache_df: pd.DataFrame, latest: pd.DataFrame, cols: dict) -> pd.DataFrame:
    """Append (or overwrite) weeks from the latest report onto a saved history."""
    add = latest[["week_ending", *cols]].rename(columns=cols)
    out = pd.concat([cache_df[~cache_df["week_ending"].isin(add["week_ending"])], add])
    return out.sort_values("week_ending").reset_index(drop=True)


def _api_key() -> str | None:
    key = os.environ.get("EIA_API_KEY")
    f = config.ROOT / "eia_key.txt"
    if not key and f.exists():
        key = f.read_text().strip()
    return key or None


def _fetch_api(key: str) -> pd.DataFrame:
    from .http import get

    r = get(config.API_URL, params={
        "api_key": key, "frequency": "weekly", "data[0]": "value",
        "facets[series][]": config.SERIES_ID, "start": config.STORAGE_START[:10],
        "sort[0][column]": "period", "sort[0][direction]": "asc", "length": 5000,
    })
    rows = r.json()["response"]["data"]
    df = pd.DataFrame(rows).rename(columns={"period": "week_ending", "value": "storage_bcf"})
    return _tidy(df)


def fetch_storage(refresh: bool = False) -> pd.DataFrame:
    config.RAW.mkdir(parents=True, exist_ok=True)
    cache = config.RAW / "storage.csv"
    manual = config.RAW / "storage_manual.csv"
    if cache.exists() and not refresh:
        return _tidy(pd.read_csv(cache))

    errors = []
    df = None
    try:
        from .http import get

        r = get(config.XLS_URL)
        df = parse_xls(r.content)
        print(f"  Downloaded EIA storage history: {len(df)} weeks")
    except Exception as e:  # noqa: BLE001 - try the next source
        errors.append(f"Excel download: {e}")
    if df is None and cache.exists():
        try:
            latest = fetch_latest_report()
            df = _tidy(_merge_latest(_tidy(pd.read_csv(cache)), latest, {"total": "storage_bcf"}))
            print(f"  History file refused; added the latest EIA report (to {latest['week_ending'].max():%Y-%m-%d})")
        except Exception as e:  # noqa: BLE001
            df = None
            errors.append(f"Weekly report JSON: {e}")
    if df is None and _api_key():
        try:
            df = _fetch_api(_api_key())
            print(f"  Downloaded EIA storage via API: {len(df)} weeks")
        except Exception as e:  # noqa: BLE001
            errors.append(f"EIA API: {e}")
    if df is None and manual.exists():
        df = _tidy(pd.read_csv(manual))
        print(f"  Using your saved file {manual.name}: {len(df)} weeks")
    if (df is None or df.empty) and cache.exists():
        print("::warning::Couldn't download new EIA storage data; using the last saved copy. " + " | ".join(errors))
        sources.failed("storage", " | ".join(errors))
        return _tidy(pd.read_csv(cache))
    if df is None or df.empty:
        raise RuntimeError(
            "Couldn't get EIA storage data.\n  " + "\n  ".join(errors) +
            f"\nFix: open {config.XLS_URL} in your browser, copy the Date and value "
            f"columns into {manual} with headers week_ending,storage_bcf, and run again.")
    df = df[df["week_ending"] >= config.STORAGE_START]
    sources.ok("storage", f"{df['week_ending'].max():%Y-%m-%d}")
    df.to_csv(cache, index=False)
    return df


def add_changes(df: pd.DataFrame) -> pd.DataFrame:
    """Weekly net change = this week's level minus last week's.

    EIA's headline 'implied flow' can differ from this when it reclassifies gas
    between working and base gas; quality.py flags those weeks."""
    df = df.sort_values("week_ending").copy()
    gap = df["week_ending"].diff().dt.days
    df["change_bcf"] = df["storage_bcf"].diff()
    df.loc[gap != 7, "change_bcf"] = np.nan  # don't difference across a missing week
    return df


def parse_hist_htm(text: str) -> pd.DataFrame:
    """Parse an EIA weekly history page (dnav/ng/hist/...w.htm): one table row per month,
    labelled like '2026-Nov', then (MM/DD, value) pairs for each week."""
    import re

    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", text, flags=re.S | re.I):
        cells = [re.sub(r"<[^>]+>|&nbsp;", " ", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S | re.I)]
        m = re.match(r"(\d{4})-([A-Z][a-z]{2})$", cells[0]) if cells else None
        if not m:
            continue
        year, month = int(m.group(1)), pd.Timestamp(f"1 {m.group(2)} 2000").month
        for date, val in zip(cells[1::2], cells[2::2]):
            dm = re.match(r"(\d{2})/(\d{2})$", date)
            if not dm or not val.replace(",", "").strip():
                continue
            mo, dy = int(dm.group(1)), int(dm.group(2))
            yr = year + 1 if mo < month else year  # a January date listed under December
            rows.append({"week_ending": pd.Timestamp(yr, mo, dy), "storage_bcf": float(val.replace(",", ""))})
    return _tidy(pd.DataFrame(rows, columns=["week_ending", "storage_bcf"]))


SPANS: dict = {}  # weeks downloaded per region, for run_notes.json


def _fill_from_total(df: pd.DataFrame) -> pd.DataFrame:
    """If one region's series stops early (EIA's Pacific page stalled in May 2026), fill
    its missing weeks as the Lower 48 total minus the other four regions: the five
    regions add up to the total. Checked against weeks where the region was published."""
    total = fetch_storage(refresh=False).set_index("week_ending")["storage_bcf"]
    for region in df.columns:
        others = df.drop(columns=region)
        gap = df[region].isna() & others.notna().all(axis=1) & df.index.isin(total.index)
        if not gap.any():
            continue
        both = df[region].notna() & others.notna().all(axis=1) & df.index.isin(total.index)
        implied = total.reindex(df.index) - others.sum(axis=1)
        err = (implied[both] - df.loc[both, region]).abs()
        SPANS[f"{region} check"] = {"weeks compared": int(both.sum()), "largest difference (Bcf)": float(err.max()),
                                    "weeks filled": int(gap.sum())}
        if err.tail(104).max() <= 5:  # only fill if the identity holds in the last two years
            df.loc[gap, region] = implied[gap]
    return df


def fetch_regional(refresh: bool = True) -> pd.DataFrame | None:
    """Working gas by EIA storage region: week_ending plus one column per region (Bcf).
    Optional: returns the cached copy, or None, if the download fails."""

    cache = config.RAW / "storage_regional.csv"
    if cache.exists() and not refresh:
        return pd.read_csv(cache, parse_dates=["week_ending"])
    try:
        from .http import get

        parts = []
        for region, (code, _) in config.REGIONS.items():
            s = parse_hist_htm(get(config.REGION_HTM.format(code=code.lower())).text)
            if s.empty:  # page layout changed: fall back to the spreadsheet
                s = parse_xls(get(config.REGION_XLS.format(code=code)).content)
            print(f"    {region}: {len(s)} weeks, {s['week_ending'].min():%Y-%m-%d} to {s['week_ending'].max():%Y-%m-%d}")
            SPANS[region] = [len(s), f"{s['week_ending'].min():%Y-%m-%d}", f"{s['week_ending'].max():%Y-%m-%d}"]
            parts.append(s.set_index("week_ending")["storage_bcf"].rename(region))
        df = pd.concat(parts, axis=1)
        df = _fill_from_total(df)
        df = df.dropna().reset_index()
        df = df[df["week_ending"] >= config.STORAGE_START]
        df.to_csv(cache, index=False)
        sources.ok("regional storage", f"{df['week_ending'].max():%Y-%m-%d}")
        print(f"  Downloaded EIA regional storage: {len(df)} weeks")
        return df
    except Exception as e:  # noqa: BLE001 - the regional model is optional
        if cache.exists():
            try:
                latest = fetch_latest_report()
                cols = {r: r for r in config.REGIONS}
                df = _merge_latest(pd.read_csv(cache, parse_dates=["week_ending"]), latest, cols)
                df.to_csv(cache, index=False)
                sources.ok("regional storage", f"{df['week_ending'].max():%Y-%m-%d} (weekly report)")
                return df
            except Exception as e2:  # noqa: BLE001
                e = f"{e} | weekly report: {e2}"
        print(f"::warning::Couldn't download EIA regional storage ({e}).")
        sources.failed("regional storage", str(e))
        return pd.read_csv(cache, parse_dates=["week_ending"]) if cache.exists() else None
