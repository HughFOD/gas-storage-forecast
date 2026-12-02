"""What the forecast is worth in money: Henry Hub futures prices on EIA report days.

data/futures_report_days.csv holds the front-month NYMEX settlement the trading day
before each report and on the report day (from EIA, which stopped publishing the
series in April 2024). Settlement is at 2:30 p.m. ET, after the 10:30 release, so the
move includes the market's reaction to the report, plus whatever else happened that day.

Three questions, scored only on weeks the model never saw while it was being built:

1. Do report days move more than ordinary days?
2. Does the surprise against the model explain the move? If the market expected roughly
   what the model expected, a report above the model (more gas) should push prices down.
3. Would trading on the model have made money? The day before each report, go long one
   contract if the model expects less gas than the 5-year average (tighter than normal),
   short if more, and close at the report-day settlement. Uses only information known
   before the report. No trading costs, so real results would be slightly worse.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import config

FILE = config.DATA / "futures_report_days.csv"
CONTRACT_MMBTU = 10_000  # one NYMEX Henry Hub contract
# Average absolute daily move on ordinary trading days (no report, no contract roll),
# measured from the same EIA series: see the header of FILE.
ORDINARY_CENTS = {"2022-01-01": 17.04, "2018-01-01": 10.54}


def load() -> pd.DataFrame | None:
    if not FILE.exists():
        return None
    df = pd.read_csv(FILE, comment="#", parse_dates=["week_ending", "report_date"])
    df = df[df["expiry_day"] == 0].copy()  # expiry-day moves are about the contract, not storage
    df["move"] = df["price_after"] - df["price_before"]
    return df


def moves(pred_best: pd.DataFrame, px: pd.DataFrame) -> pd.DataFrame:
    m = px.merge(pred_best[["week_ending", "pred", "actual", "avg5"]], on="week_ending").dropna()
    m["surprise_model"] = m["actual"] - m["pred"]
    m["surprise_avg5"] = m["actual"] - m["avg5"]
    # Decided before the report: long if the model expects less gas than normal, short if more.
    m["position"] = np.sign(m["avg5"] - m["pred"])
    m["pnl"] = m["position"] * m["move"] * CONTRACT_MMBTU
    return m.sort_values("report_date").reset_index(drop=True)


def _fit(x, y) -> dict:
    slope = float(np.polyfit(x, y, 1)[0])
    r = float(np.corrcoef(x, y)[0, 1])
    return {"cents_per_10bcf": slope * 100 * 10, "r": r}


def summarize(m: pd.DataFrame, start: str) -> dict | None:
    g = m[m["week_ending"] >= pd.Timestamp(start)]
    if len(g) < 20:
        return None
    t = g[g["position"] != 0]
    pnl = t["pnl"]
    se = pnl.std(ddof=1) / np.sqrt(len(pnl))
    big = g[g["surprise_model"].abs() >= 5]
    return {
        "from": f"{g['report_date'].min():%Y-%m-%d}", "to": f"{g['report_date'].max():%Y-%m-%d}",
        "reports": int(len(g)),
        "report_day_move_cents": float(g["move"].abs().mean() * 100),
        "ordinary_day_move_cents": ORDINARY_CENTS.get(start),
        "model": _fit(g["surprise_model"], g["move"]), "avg5": _fit(g["surprise_avg5"], g["move"]),
        "direction_agree_pct": float((np.sign(big["move"]) == -np.sign(big["surprise_model"])).mean() * 100),
        "trades": int(len(t)), "hit_rate_pct": float((pnl > 0).mean() * 100),
        "total_pnl": float(pnl.sum()), "avg_pnl": float(pnl.mean()),
        "t_stat": float(pnl.mean() / se) if se > 0 else None,
        "cum": {"date": [f"{d:%Y-%m-%d}" for d in t["report_date"]],
                "pnl": [round(float(v)) for v in pnl.cumsum()]},
    }


def run(pred: pd.DataFrame, best: str, out, start) -> dict | None:
    """Writes value.json and value_moves.csv; returns None if the price file is missing."""
    px = load()
    if px is None:
        return None
    m = moves(pred[pred["model"] == best], px)
    if m.empty:
        return None
    m.round({c: 4 for c in m.select_dtypes("number").columns}).to_csv(out / "value_moves.csv", index=False)
    s = summarize(m, start)
    if s:
        s["all_since_2018"] = {k: v for k, v in (summarize(m, "2018-01-01") or {}).items() if k != "cum"}
        (out / "value.json").write_text(json.dumps(s, indent=1))
    return s
