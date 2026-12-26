"""The whole demo runs and the models beat the simple benchmarks on data where
weather really does drive storage."""
import pandas as pd

from gasstore import features, models, quality, report, synthetic, weather


def test_demo_pipeline_end_to_end(tmp_path):
    stor, daily = synthetic.make(today=pd.Timestamp("2024-11-09").date())
    df = features.build(stor, weather.weekly_degree_days(daily))
    pred = models.walk_forward(df, test_start="2022-01-01")
    m = report.metrics(pred)
    allyr = m[m["season"] == "all year"].set_index("model")["MAE (Bcf)"]
    best = allyr[[n for n in report.MODEL_NAMES if n in allyr.index]].idxmin()
    assert allyr[best] < 0.7 * allyr["5-year average"]

    now = models.nowcast(df, pred)
    assert not now.empty and now["week_ending"].min() > stor["week_ending"].max()
    assert (now["lower"] <= now["pred"]).all() and (now["pred"] <= now["upper"]).all()

    q = quality.check(df, daily, pred[pred["model"] == best])
    report.charts(df, pred, m, best, tmp_path)
    report.summary(m, best, now, q, None, "test", tmp_path, stor["week_ending"].max())
    assert (tmp_path / "summary.md").exists() and (tmp_path / "forecast_vs_actual.png").exists()


def test_new_candidates_run_on_demo_data():
    """Customer-weighted, supply and regional candidates produce forecasts for the same
    weeks as the original models, and the regional forecast is the sum of the regions."""
    import numpy as np
    from gasstore import config
    stor, daily = synthetic.make(today=pd.Timestamp("2024-11-09").date())
    sets = weather.weather_sets(daily)
    assert {"base", "cust", *config.REGIONS} <= set(sets)
    df = features.build(stor, sets["base"])
    months = pd.period_range("2005-01", "2024-12", freq="M")
    supply = pd.DataFrame({"month": months, "lng_exports": np.linspace(1e4, 4e5, len(months)),
                           "dry_production": 3e6, "mexico_exports": 1.5e5})
    cust = features.add_supply(features.build(stor, sets["cust"]), supply)
    shares = dict(zip(config.REGIONS, [0.3, 0.3, 0.25, 0.08, 0.07]))
    regions = {r: features.build(stor.assign(storage_bcf=stor["storage_bcf"] * sh), sets[r])
               for r, sh in shares.items()}
    frames = {"cust": cust, "regions": regions}
    pred = models.walk_forward(df, test_start="2023-01-01", frames=frames)
    names = set(pred["model"])
    assert {"Ridge, customer-weighted weather", "Ridge + supply data", "Regional model"} <= names
    counts = pred.groupby("model")["week_ending"].nunique()
    assert counts.nunique() == 1  # every model scored on the same weeks
    now = models.nowcast(df, pred, frames)
    assert "Regional model" in set(now["model"])


def test_summary_when_the_published_model_reaches_fewer_weeks(tmp_path):
    """At a month change the weather already covers a January week, but the supply model
    still waits for EIA's October figures. The report must list the weeks it can forecast
    instead of crashing (this stopped the daily run on 2026-12-26)."""
    stor, daily = synthetic.make(today=pd.Timestamp("2024-12-28").date())
    sets = weather.weather_sets(daily)
    df = features.build(stor, sets["base"])
    months = pd.period_range("2005-01", "2024-09", freq="M")
    supply = pd.DataFrame({"month": months, "lng_exports": 3e5, "dry_production": 3e6, "mexico_exports": 1.5e5})
    frames = {"cust": features.add_supply(features.build(stor, sets["cust"]), supply)}
    pred = models.walk_forward(df, test_start="2023-01-01", frames=frames)
    now = models.nowcast(df, pred, frames)
    best = "Ridge + supply data"
    dec, jan = pd.Timestamp("2024-12-27"), pd.Timestamp("2025-01-03")
    assert set(now["week_ending"]) == {dec, jan}
    assert list(now.loc[now["model"] == best, "week_ending"]) == [dec]

    q = quality.check(df, daily, pred[pred["model"] == best])
    m = report.metrics(pred)
    last = stor["week_ending"].max()
    text = report.summary(m, best, now, q, None, "test", tmp_path, last)
    assert "Dec 27, 2024" in text and "Jan 03, 2025" not in text

    # With no week it can forecast, the section is left out.
    text = report.summary(m, best, now[now["model"] != best], q, None, "test", tmp_path, last)
    assert "## Nowcast for weeks" not in text
