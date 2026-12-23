"""The live record: every published forecast, frozen before EIA's report.

data/forecast_log.csv keeps one row per storage week: the last forecast the site
published before that week's report came out. A row can be updated while new weather
comes in during the week, but once the report time has passed it never changes again.
The daily GitHub run commits the file, so the commit history shows when each
forecast was made. This is the part of the track record nobody can call a backtest.
"""
from __future__ import annotations

import pandas as pd

from . import config

FILE = config.DATA / "forecast_log.csv"
COLUMNS = ["week_ending", "report_due", "model", "pred", "lower", "upper", "avg5",
           "forecast_days", "logged_at", "source"]
ET = "America/New_York"


def report_due(week_ending) -> pd.Timestamp:
    """When EIA publishes the week: Thursday 10:30 a.m. ET, six days after the week ends,
    unless EIA's holiday schedule (config.ALT_RELEASE) says otherwise. For holiday weeks
    the schedule doesn't list yet, it locks a day early (never later)."""
    w = pd.Timestamp(week_ending)
    alt = config.ALT_RELEASE.get(f"{w:%Y-%m-%d}")
    if alt:
        return pd.Timestamp(alt).tz_localize(ET)
    thu = w + pd.Timedelta(days=6)
    holiday = ((thu.month == 11 and 22 <= thu.day <= 28) or (thu.month == 12 and thu.day in (24, 25))
               or (thu.month == 1 and thu.day == 1) or (thu.month == 7 and thu.day == 4)
               or (thu.month == 6 and thu.day == 19) or (thu.month == 11 and thu.day == 11))
    day = thu - pd.Timedelta(days=1) if holiday else thu
    return pd.Timestamp(day.date()).tz_localize(ET) + pd.Timedelta(hours=10, minutes=30)


def load() -> pd.DataFrame:
    if not FILE.exists():
        return pd.DataFrame(columns=COLUMNS)
    df = pd.read_csv(FILE, parse_dates=["week_ending"])
    return df


def update(now_best: pd.DataFrame, at: pd.Timestamp | None = None, source: str = "daily run") -> pd.DataFrame:
    """Add or refresh the forecasts for weeks whose report is still to come; leave every
    other row alone. now_best: the published model's rows from nowcast.csv."""
    at = (at or pd.Timestamp.now(tz="UTC")).tz_convert("UTC")
    log = load()
    rows = log.set_index(log["week_ending"].dt.strftime("%Y-%m-%d")).to_dict("index") if len(log) else {}
    for _, r in now_best.iterrows():
        due = report_due(r["week_ending"])
        if at >= due.tz_convert("UTC"):
            continue  # too late: the report is out (or due), the row is frozen
        key = f"{pd.Timestamp(r['week_ending']):%Y-%m-%d}"
        rows[key] = {"week_ending": pd.Timestamp(r["week_ending"]), "report_due": due.isoformat(),
                     "model": r["model"], "pred": round(float(r["pred"]), 1),
                     "lower": round(float(r["lower"]), 1), "upper": round(float(r["upper"]), 1),
                     "avg5": round(float(r["avg5"]), 1), "forecast_days": int(r.get("forecast_days", 0) or 0),
                     "logged_at": at.strftime("%Y-%m-%dT%H:%MZ"), "source": source}
    out = pd.DataFrame(list(rows.values()), columns=COLUMNS)
    out["week_ending"] = pd.to_datetime(out["week_ending"])
    out = out.sort_values("week_ending").reset_index(drop=True)
    FILE.parent.mkdir(parents=True, exist_ok=True)
    out.assign(week_ending=out["week_ending"].dt.strftime("%Y-%m-%d")).to_csv(FILE, index=False)
    return out


def scored(log: pd.DataFrame, weekly: pd.DataFrame) -> pd.DataFrame:
    """Logged forecasts joined to what EIA reported (weeks already reported only)."""
    if log.empty:
        return log
    act = weekly[["week_ending", "change_bcf"]].rename(columns={"change_bcf": "actual"})
    s = log.merge(act, on="week_ending", how="left").dropna(subset=["actual"])
    s["miss"] = (s["pred"] - s["actual"]).abs()
    s["miss_avg5"] = (s["avg5"] - s["actual"]).abs()
    s["model_closer"] = s["miss"] < s["miss_avg5"]
    s["in_range"] = (s["actual"] >= s["lower"]) & (s["actual"] <= s["upper"])
    return s
