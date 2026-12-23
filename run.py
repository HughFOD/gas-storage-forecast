"""Runs the whole pipeline. Use the step*.py files in PyCharm rather than this.

    python run.py demo              fake data, no internet needed
    python run.py analyze           real EIA + weather data
    python run.py analyze --refresh re-download everything
"""
import argparse
import json
import sys
import time

import pandas as pd

from gasstore import (config, features, forecastlog, models, quality, report, storage, supply, synthetic,
                      value, weather)


def build_frames(stor, daily, regional=None, monthly=None) -> dict:
    """Feature tables for the newer candidate models. Anything missing is skipped, and
    the models that need it are left out of the comparison."""
    frames = {}
    if daily is None or daily.empty:
        return frames
    sets = weather.weather_sets(daily)
    if "cust" in sets:
        frames["cust"] = features.add_supply(features.build(stor, sets["cust"]), monthly)
    if regional is not None and "cust" in sets:
        frames["regions"] = {
            r: features.build(regional[["week_ending", r]].rename(columns={r: "storage_bcf"}), sets[r])
            for r in config.REGIONS if r in regional.columns and r in sets}
    return frames


def analyze(stor: pd.DataFrame, wk: pd.DataFrame, daily: pd.DataFrame, out, mode: str,
            regional=None, monthly=None) -> str:
    """Everything after the download. wk = weekly degree days; daily = daily temperatures
    (used for the newer weightings and the weather data checks; may be empty)."""
    out.mkdir(parents=True, exist_ok=True)
    print("2/5 Building weekly features ...")
    df = features.build(stor, wk)
    frames = build_frames(stor, daily, regional, monthly)
    print(f"    candidate inputs: base{''.join(', ' + k for k in frames)}")
    notes = {"inputs": sorted(frames),
             "regional storage weeks": None if regional is None else int(len(regional)),
             "regional spans": storage.SPANS,
             "supply months": None if monthly is None else int(len(monthly)),
             "daily weather cities": sorted(daily["city"].unique()) if daily is not None and len(daily) else [],
             "region frames": {r: int(f[["hdd", "cdd", "change_bcf"]].notna().all(axis=1).sum())
                               for r, f in frames.get("regions", {}).items()}}
    last_week = df.loc[df["change_bcf"].notna(), "week_ending"].max()
    print(f"    {df['change_bcf'].notna().sum()} storage weeks, latest {last_week:%Y-%m-%d}")

    print("3/5 Walk-forward test (each week predicted using only earlier data) ...")
    if "regions" in frames:  # which test weeks the regional model can't use, and why
        from gasstore.features import FEATURES_PLUS
        e = frames["regions"]["East"]
        e = e[e["week_ending"] >= config.TEST_START]
        bad = e[~(e[FEATURES_PLUS].notna().all(axis=1) & e["change_bcf"].notna())]
        nat = set(df.loc[df["week_ending"] >= config.TEST_START, "week_ending"])
        notes["regional gaps"] = {
            "weeks missing from the regional table": sorted(f"{w:%Y-%m-%d}" for w in nat - set(e["week_ending"]))[:40],
            "unusable weeks": {f"{r['week_ending']:%Y-%m-%d}": [c for c in FEATURES_PLUS + ["change_bcf"] if pd.isna(r[c])]
                               for _, r in bad.head(40).iterrows()}}
    pred = models.walk_forward(df, frames=frames)
    notes["models"] = models.NOTES
    from gasstore import sources
    notes["warnings"] = sources.problems() if mode == "analyze" else []
    if mode == "analyze":  # is the newest EIA week actually in the data?
        now_et = pd.Timestamp.now(tz=forecastlog.ET)
        w = pd.Timestamp(now_et.date()) - pd.Timedelta(days=(now_et.dayofweek - 4) % 7)  # last Friday
        while forecastlog.report_due(w) > now_et:
            w -= pd.Timedelta(days=7)
        have = stor["week_ending"].max()
        if have < w:
            notes["warnings"].append(f"Storage data ends with the week of {have:%b %-d}; EIA has since "
                                     f"published through {w:%b %-d}, but the download is failing.")
            print(f"::warning::{notes['warnings'][-1]}")
    (out / "run_notes.json").write_text(json.dumps(notes, indent=1, default=str))
    m = report.metrics(pred)
    hold = pd.Timestamp(config.HOLDOUT_START)
    m_val = report.metrics(pred[pred["week_ending"] < hold])
    m_hold = report.metrics(pred[pred["week_ending"] >= hold])
    # The model is chosen on the validation years only, so the holdout score is an honest estimate.
    val = m_val[(m_val["season"] == "all year") & m_val["model"].isin(report.MODEL_NAMES)]
    best = val.sort_values("MAE (Bcf)").iloc[0]["model"]
    print("    validation (2018-2021) average miss: " +
          ", ".join(f"{r['model']} {r['MAE (Bcf)']:.1f}" for _, r in val.sort_values("MAE (Bcf)").iterrows()))
    # The model chosen when every input loaded is the 'preferred' one. If its data is missing
    # today, the runner-up is published and the site says so, instead of switching silently.
    prev_file = out / "best.json"
    preferred = (json.loads(prev_file.read_text()).get("preferred", best) if prev_file.exists() else best)
    if not any(isinstance(v, str) and v.startswith("skipped") for v in models.NOTES.values()):
        preferred = best
    if preferred != best:
        notes.setdefault("warnings", []).append(
            f"Publishing {best} because the preferred model ({preferred}) is missing data this run.")
        print(f"::warning::{notes['warnings'][-1]}")
    notes["preferred"] = preferred
    (out / "run_notes.json").write_text(json.dumps(notes, indent=1, default=str))
    now = models.nowcast(df, pred, frames)
    if mode == "analyze" and not now.empty:
        forecastlog.update(now[now["model"] == best])

    print("4/5 Checking data quality ...")
    q = quality.check(df, daily, pred[pred["model"] == best])
    q.to_csv(out / "quality.csv", index=False)
    print(f"    {len(q)} items flagged")

    print("5/5 Writing results ...")
    pred.to_csv(out / "predictions.csv", index=False)
    m.round(2).to_csv(out / "metrics.csv", index=False)
    m_val.round(2).to_csv(out / "metrics_validation.csv", index=False)
    m_hold.round(2).to_csv(out / "metrics_holdout.csv", index=False)
    (out / "best.json").write_text(json.dumps({
        "best": best, "preferred": preferred, "chosen_on": f"{config.TEST_START[:4]}-{hold.year - 1}",
        "holdout_from": config.HOLDOUT_START, "last_week": f"{last_week:%Y-%m-%d}"}))
    df.to_csv(out / "weekly_features.csv", index=False)
    if not now.empty:
        now.round({"pred": 1, "lower": 1, "upper": 1}).to_csv(out / "nowcast.csv", index=False)
    if mode == "analyze":
        # What the forecast is worth in futures prices (report days up to April 2024).
        try:
            v = value.run(pred, best, out, config.HOLDOUT_START)
            if v:
                print(f"    Price check: {v['reports']} report days, trading test {v['total_pnl']:+,.0f} $ per contract")
        except Exception as e:  # noqa: BLE001 - never stops the run
            print(f"    !! Skipped the price check: {e}")
    cons = report.consensus_compare(pred, best)
    report.charts(df, pred, m, best, out)
    return report.summary(m, best, now, q, cons, mode, out, last_week, m_hold=m_hold)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["demo", "analyze"])
    ap.add_argument("--refresh", action="store_true", help="re-download all data")
    ap.add_argument("--fresh-storage", action="store_true", help="always re-download the EIA storage data")
    args = ap.parse_args()
    t0 = time.time()

    print("1/5 Getting data ...")
    if args.mode == "demo":
        stor, daily = synthetic.make()
        out = config.OUTPUT / "demo"
    else:
        stor = storage.fetch_storage(refresh=args.refresh or args.fresh_storage)
        # Always refresh the latest storage weeks if the cache is old.
        if not args.refresh and stor["week_ending"].max() < pd.Timestamp.today() - pd.Timedelta(days=13):
            stor = storage.fetch_storage(refresh=True)
        daily = weather.fetch_daily(refresh=args.refresh)
        regional = storage.fetch_regional()
        monthly = supply.fetch_supply()
        out = config.OUTPUT / "real"
    if args.mode == "demo":
        regional = monthly = None
    text = analyze(stor, weather.weekly_degree_days(daily), daily, out, args.mode, regional, monthly)
    print("\n" + text)
    print(f"Finished in {time.time() - t0:.0f}s. Results in {out}")


if __name__ == "__main__":
    sys.exit(main())
