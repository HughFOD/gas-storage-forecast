"""Benchmarks, models, and the walk-forward test.

Walk-forward means: to predict the week ending on date t, a model is trained
only on weeks before t, exactly as if we were standing on that Thursday
morning. Then t's real number is revealed and we move on a week. Every
prediction in the results was made this way, so none of them saw the answer.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import config
from .features import FEATURES, FEATURES_PLUS
from .supply import FEATURES as SUPPLY_FEATURES

# The simple rules a trader would compare against.
BENCHMARKS = {
    "5-year average": lambda df: df["avg5"],
    "Same week last year": lambda df: df["last_year"],
    "Last week's change": lambda df: df["chg_lag1"],
}

WEATHER_ADJ = ["hdd_dev", "cdd_dev", "dev_lag1"]


class WeatherAdjusted:
    """5-year average, plus a correction for this week being colder or hotter than
    normal. Learns only from the last few years, because the market keeps
    changing (more LNG exports, more gas-fired power), so old years mislead."""
    name = "Weather-adjusted 5-yr avg"
    refit_every = 1
    frame, features = "base", WEATHER_ADJ

    def fit(self, df):
        recent = df[df["week_ending"] > df["week_ending"].max() - pd.DateOffset(years=config.DRIFT_YEARS)]
        self.m = LinearRegression().fit(recent[WEATHER_ADJ], recent["change_bcf"] - recent["avg5"])
        return self

    def predict(self, df):
        return df["avg5"] + self.m.predict(df[WEATHER_ADJ])


class RidgeModel:
    """Linear model on every feature, trained on all past weeks."""
    name = "Ridge regression"
    refit_every = 1
    frame, features = "base", FEATURES

    def fit(self, df):
        self.m = make_pipeline(StandardScaler(), Ridge(alpha=1.0)).fit(df[self.features], df["change_bcf"])
        return self

    def predict(self, df):
        return self.m.predict(df[self.features])


class Boosting:
    """Gradient-boosted trees: can learn that 10 extra HDDs in January matter
    differently from 10 extra HDDs in October. Predicts the surprise versus the
    5-year average, then adds the average back."""
    name = "Gradient boosting"
    refit_every = 13  # retrain every quarter to keep the run quick
    frame, features = "base", FEATURES

    def fit(self, df):
        self.m = HistGradientBoostingRegressor(
            max_iter=300, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=20,
            l2_regularization=1.0, random_state=config.RANDOM_SEED,
        ).fit(df[self.features], df["change_bcf"] - df["avg5"])
        return self

    def predict(self, df):
        return df["avg5"] + self.m.predict(df[self.features])


# ---- Candidates added later (chosen or rejected on 2018-2021 like the rest) ----------

class CustomerRidge(RidgeModel):
    """Same ridge model, but weather weighted by where gas is actually used: residential
    gas customers for heating, gas burned in power plants for cooling. Also knows the
    summer holiday weeks."""
    name = "Ridge, customer-weighted weather"
    frame, features = "cust", FEATURES_PLUS


class SupplyRidge(RidgeModel):
    """Customer-weighted ridge plus monthly LNG exports, production and exports to Mexico
    (as published three months later)."""
    name = "Ridge + supply data"
    frame, features = "cust", FEATURES_PLUS + SUPPLY_FEATURES


class RegionalModel(RidgeModel):
    """One ridge model per EIA storage region, each with its own region's weather and
    storage history; the national forecast is the sum of the five."""
    name = "Regional model"
    frame, features = "regions", FEATURES_PLUS


MODELS = [WeatherAdjusted, RidgeModel, Boosting, CustomerRidge, SupplyRidge, RegionalModel]
MIN_COVERAGE = 0.95  # a candidate that can't forecast 95% of the test weeks is dropped
NOTES: dict = {}     # why candidates were skipped, written to run_notes.json


def usable(df: pd.DataFrame, features=FEATURES) -> pd.Series:
    return df[list(features)].notna().all(axis=1) if set(features) <= set(df.columns) else pd.Series(False, index=df.index)


def _frames_for(M, frames: dict) -> dict | None:
    """{label: frame} the model runs on: one national frame, or the five regions."""
    if M.frame == "regions":
        regs = frames.get("regions")
        return dict(regs) if regs and all(set(M.features) <= set(f.columns) for f in regs.values()) else None
    f = frames.get(M.frame)
    return {"": f} if f is not None and set(M.features) <= set(f.columns) else None


def _walk_one(M, f: pd.DataFrame, weeks) -> dict:
    """{week_ending: prediction} for one frame, training only on earlier weeks."""
    ok = usable(f, M.features) & f["change_bcf"].notna()
    pos = pd.Series(f.index, index=f["week_ending"])
    out, model, since = {}, None, 0
    for t in weeks:
        if t not in pos.index or not ok[pos[t]]:
            continue
        i = pos[t]
        if model is None or since >= M.refit_every:
            model, since = M().fit(f[ok & (f["week_ending"] < t)]), 0
        since += 1
        out[t] = float(np.asarray(model.predict(f.loc[[i]]))[0])
    return out


def walk_forward(df: pd.DataFrame, test_start: str | None = None, frames: dict | None = None) -> pd.DataFrame:
    """Long frame: week_ending, model, pred, actual, avg5, season, lower, upper.

    frames: optional extra feature tables ({'cust': ..., 'regions': {region: ...}});
    df itself is 'base'. Every model is scored on the same weeks."""
    frames = {"base": df, **(frames or {})}
    test_start = pd.Timestamp(test_start or config.TEST_START)
    ok = usable(df) & df["change_bcf"].notna()
    weeks = list(df.loc[ok & (df["week_ending"] >= test_start), "week_ending"])
    preds = {}
    for M in MODELS:
        fs = _frames_for(M, frames)
        if fs is None:
            have = frames.get(M.frame)
            if M.frame != "regions" and have is not None:
                missing = sorted(set(M.features) - set(have.columns))
                NOTES[M.name] = f"skipped: missing inputs {', '.join(missing)}"
            else:
                NOTES[M.name] = f"skipped: no '{M.frame}' data this run"
            continue
        parts = [_walk_one(M, f, weeks) for f in fs.values()]
        NOTES[M.name] = {"test weeks": len(weeks), **{k or "national": len(pp) for k, pp in zip(fs, parts)}}
        common = set.intersection(*(set(p) for p in parts))
        p = {t: sum(pp[t] for pp in parts) for t in common}
        if len(p) >= MIN_COVERAGE * len(weeks):
            preds[M.name] = p
        else:
            print(f"    (dropped {M.name}: forecasts only {len(p)} of {len(weeks)} test weeks)")
            NOTES[M.name]["dropped"] = True
    keep = set(weeks).intersection(*(set(p) for p in preds.values())) if preds else set(weeks)
    rows = [(t, name, p[t]) for name, p in preds.items() for t in weeks if t in keep]
    for name, rule in BENCHMARKS.items():
        r = rule(df)
        rows += [(df.at[i, "week_ending"], name, r[i]) for i in df.index[ok & df["week_ending"].isin(keep)]]
    out = pd.DataFrame(rows, columns=["week_ending", "model", "pred"])
    out = out.merge(df[["week_ending", "change_bcf", "avg5", "season", "forecast_days"]],
                    on="week_ending").rename(columns={"change_bcf": "actual"})
    return add_intervals(out)


def _range(errors: pd.Series) -> tuple[float, float]:
    """Offsets for the 80% range from a set of past errors (actual minus forecast),
    widened about its centre by config.INTERVAL_SCALE."""
    lo_q, hi_q = (1 - config.INTERVAL) / 2, 1 - (1 - config.INTERVAL) / 2
    lo, hi = errors.quantile(lo_q), errors.quantile(hi_q)
    c = (lo + hi) / 2
    return c + (lo - c) * config.INTERVAL_SCALE, c + (hi - c) * config.INTERVAL_SCALE


def _season_errors(g: pd.DataFrame, t, season) -> pd.Series:
    """The model's errors for weeks before t, in the same season (injection or
    withdrawal), over the previous INTERVAL_YEARS years. Winter errors are much larger
    than summer ones, so mixing them made winter ranges too narrow."""
    m = ((g["week_ending"] < t) & (g["season"] == season)
         & (g["week_ending"] > t - pd.DateOffset(years=config.INTERVAL_YEARS)) & g["actual"].notna())
    return g.loc[m, "actual"] - g.loc[m, "pred"]


def add_intervals(pred: pd.DataFrame, min_hist: int = 26) -> pd.DataFrame:
    """80% range for each week from that model's own past errors in the same season
    (only errors already known at the time). Chosen and scaled on 2018-2021."""
    out = []
    for _, g in pred.sort_values("week_ending").groupby("model", sort=False):
        g = g.copy()
        lo, hi = [], []
        for _, r in g.iterrows():
            e = _season_errors(g, r["week_ending"], r["season"])
            a, b = _range(e) if len(e) >= min_hist else (np.nan, np.nan)
            lo.append(r["pred"] + a)
            hi.append(r["pred"] + b)
        out.append(g.assign(lower=lo, upper=hi))
    return pd.concat(out, ignore_index=True)


def _nowcast_one(M, f: pd.DataFrame, targets) -> dict:
    """{week_ending: prediction} for the weeks EIA hasn't reported, chaining the first
    prediction into 'last week' for the second."""
    train = f[usable(f, M.features) & f["change_bcf"].notna()]
    if train.empty:
        return {}
    model = M().fit(train)
    work = f.copy()
    out = {}
    for t in targets:
        hit = work.index[work["week_ending"] == t]
        if not len(hit) or hit[0] < 2:
            return out
        i = hit[0]
        row = work.loc[[i]].copy()
        prev, prev2 = work.loc[i - 1], work.loc[i - 2]
        row["chg_lag1"] = prev["change_bcf"]
        row["dev_lag1"] = prev["change_bcf"] - prev["avg5"]
        row["surplus_lag1"] = prev["storage_bcf"] - prev["storage_avg5"]
        row["dev_lag2"] = prev2["change_bcf"] - prev2["avg5"]
        if row[list(M.features)].isna().any(axis=None):
            return out
        p = float(np.asarray(model.predict(row))[0])
        work.at[i, "change_bcf"] = p
        work.at[i, "storage_bcf"] = work.at[i - 1, "storage_bcf"] + p
        out[t] = p
    return out


def nowcast(df: pd.DataFrame, history: pd.DataFrame, frames: dict | None = None) -> pd.DataFrame:
    """Predict weeks that have full weather but no EIA number yet."""
    frames = {"base": df, **(frames or {})}
    last = df.loc[df["change_bcf"].notna(), "week_ending"].max()
    target = df[df["change_bcf"].isna() & df[["hdd", "cdd", "avg5"]].notna().all(axis=1)
                & (df["week_ending"] > last)]
    if target.empty:
        return pd.DataFrame()
    weeks = list(target["week_ending"])
    out = []
    for M in MODELS:
        fs = _frames_for(M, frames)
        if fs is None or M.name not in set(history["model"]):
            continue
        parts = [_nowcast_one(M, f, weeks) for f in fs.values()]
        h = history[history["model"] == M.name].sort_values("week_ending")
        for t in weeks:
            if not all(t in p for p in parts):
                break
            p = sum(pp[t] for pp in parts)
            r = target[target["week_ending"] == t].iloc[0]
            a, b = _range(_season_errors(h, t, r["season"]))
            out.append({"week_ending": t, "model": M.name, "pred": p,
                        "lower": p + a, "upper": p + b,
                        "avg5": r["avg5"], "forecast_days": r["forecast_days"]})
    return pd.DataFrame(out)
