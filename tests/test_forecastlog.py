"""Logged forecasts can change while the week's report is still to come, never after."""
import pandas as pd

from gasstore import forecastlog


def _now(pred, week="2026-12-04"):
    return pd.DataFrame([{"week_ending": pd.Timestamp(week), "model": "m", "pred": pred, "lower": pred - 10,
                          "upper": pred + 10, "avg5": -50.0, "forecast_days": 3}])


def test_rows_freeze_at_report_time(tmp_path, monkeypatch):
    monkeypatch.setattr(forecastlog, "FILE", tmp_path / "log.csv")
    wed = pd.Timestamp("2026-12-09 16:00", tz="UTC")            # Wednesday 11:00 ET
    forecastlog.update(_now(-40.0), at=wed)
    forecastlog.update(_now(-42.0), at=wed + pd.Timedelta(hours=6))  # still before the report: allowed
    assert forecastlog.load()["pred"].tolist() == [-42.0]
    thu_after = pd.Timestamp("2026-12-10 15:31", tz="UTC")      # Thursday 10:31 ET: report is out
    forecastlog.update(_now(-99.0), at=thu_after)
    assert forecastlog.load()["pred"].tolist() == [-42.0]


def test_holiday_weeks_lock_a_day_early():
    # Thanksgiving 2026 is Thursday Nov 26, so the week ending Nov 20 locks Wednesday Nov 25.
    due = forecastlog.report_due("2026-11-20")
    assert due.strftime("%Y-%m-%d %H:%M") == "2026-11-25 10:30"
    assert forecastlog.report_due("2026-12-04").strftime("%a %H:%M") == "Thu 10:30"


def test_new_week_appends_without_touching_old(tmp_path, monkeypatch):
    monkeypatch.setattr(forecastlog, "FILE", tmp_path / "log.csv")
    forecastlog.update(_now(-40.0), at=pd.Timestamp("2026-12-09 16:00", tz="UTC"))
    forecastlog.update(_now(-60.0, "2026-12-11"), at=pd.Timestamp("2026-12-16 16:00", tz="UTC"))
    log = forecastlog.load()
    assert log["pred"].tolist() == [-40.0, -60.0]
