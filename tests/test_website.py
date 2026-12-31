"""The page is rebuilt every day with nobody checking it, so its wording has to stay true for
any week: injections, withdrawals, misses, no forecast waiting and an empty live log."""
import re
import shutil

import pandas as pd
import pytest

from gasstore import config, forecastlog, siteparts, website


def record(rows):
    """rows: (pred, lower, upper, actual, avg5, consensus)"""
    d = pd.DataFrame(rows, columns=["pred", "lower", "upper", "actual", "avg5", "consensus_bcf"], dtype=float)
    d["week_ending"] = pd.date_range("2026-10-30", periods=len(d), freq="7D")
    d["miss"], d["miss_avg5"] = (d["pred"] - d["actual"]).abs(), (d["avg5"] - d["actual"]).abs()
    d["miss_cons"] = (d["consensus_bcf"] - d["actual"]).abs()
    d["model_closer"] = d["miss"] < d["miss_avg5"]
    d["in_range"] = (d["actual"] >= d["lower"]) & (d["actual"] <= d["upper"])
    d["model"], d["logged_at"] = "Ridge regression", "2026-11-04T17:02Z"
    return d


NAN = float("nan")
HIT = (-87, -105, -66, -101, -98, NAN)
MISS = (83, 77.3, 106.7, 77, 69.8, 81)


@pytest.mark.parametrize("pred,avg5,lo,hi,want", [
    (-69, -118, -89, -49, "Expect a much smaller gas withdrawal than normal"),
    (-160, -118, -180, -140, "Expect a bigger gas withdrawal than normal"),
    (90, 60, 75, 105, "Expect a bigger gas injection than normal"),
    (60, 55, 45, 75, "Near-normal gas injection expected"),
    (2, 40, -15, 19, "Gas storage expected to barely change"),
    (-25, 10, -40, -10, "Gas expected to leave storage in a week it usually enters"),
    (25, -30, 10, 40, "Gas expected to enter storage in a week it usually leaves"),
])
def test_headline(pred, avg5, lo, hi, want):
    assert siteparts.headline(pred, avg5, lo, hi) == want


@pytest.mark.parametrize("pred,avg5,want", [
    (-68.5, -117.8, "49 Bcf less gas taken out than the 5-year average"),
    (-150, -118, "32 Bcf more gas taken out than the 5-year average"),
    (80, 60, "20 Bcf more gas added than the 5-year average"),
    (40, 60, "20 Bcf less gas added than the 5-year average"),
    (-5, 10, "The 5-year average is 10 Bcf added"),
    (60, 60, "The same as the 5-year average"),
])
def test_versus_normal(pred, avg5, want):
    assert siteparts.versus_normal(pred, avg5) == want


def test_halves_round_away_from_zero_and_zero_has_no_sign():
    assert [siteparts.sgn(v) for v in (10.5, -44.5, 0.3, -0.2)] == ["+11", "−45", "0", "0"]


@pytest.mark.parametrize("lower,upper,want", [
    (-93.7, -53.6, "54 to 94 taken out"), (47, 87, "47 to 87 added"), (-8, 40, "8 taken out to 40 added"),
    (-20, 0.3, "0 to 20 taken out"), (-0.4, 21, "0 to 21 added"),
])
def test_ranges_in_words(lower, upper, want):
    assert siteparts.moved_range(lower, upper) == want


def test_amounts_and_lean_in_words():
    assert [siteparts.moved(v) for v in (-73.7, 20, 0.2)] == ["74 taken out", "20 added", "0"]
    assert "storage ended up 10 Bcf lower" in siteparts.lean_line("high", 10.2)
    assert "storage ended up 10 Bcf higher" in siteparts.lean_line("low", -10.2)
    assert siteparts.lean_line("", 3) == ""


def test_forecast_and_result_say_the_direction_once_unless_it_differs():
    text = lambda *a: re.sub("<[^>]+>", "", siteparts.pair(*a)).strip()
    assert text(-73.7, -79) == "Forecast 73.7 EIA 79 taken out"
    assert text(16.3, 20) == "Forecast 16.3 EIA 20 added"
    assert text(2.1, -5) == "Forecast 2.1 added EIA 5 taken out"
    assert text(2.1, 0) == "Forecast 2.1 added EIA 0"


def test_weather_line_by_season():
    assert "heating need 16% below" in siteparts.weather_line(dict(hdd=161, hdd_normal=192, cdd=4, cdd_normal=6), 2)
    assert siteparts.weather_line(dict(hdd=0, hdd_normal=2, cdd=90, cdd_normal=75)).startswith("Hot week")
    assert siteparts.weather_line(dict(hdd=20, hdd_normal=30, cdd=9, cdd_normal=8)) == ""


def test_a_hairline_miss_is_wrong_and_shows_the_decimals():
    r = siteparts.last_result(record([HIT, MISS]))
    assert r["word"] == "Wrong" and "77.0 added" in r["text"] and "77.3 to" in r["text"]
    assert "0.3 outside range" in siteparts.landing(record([MISS]))


def test_last_result_says_when_the_average_was_closer():
    assert "The 5-year average was closer (it missed by 3, I missed by 14)" in siteparts.last_result(record([HIT]))["text"]
    assert "I was closer than the 5-year average (I missed by 6, it missed by 7)" in siteparts.last_result(record([MISS]))["text"]


def test_duplicate_surveys_do_not_count_twice():
    live = record([HIT]).drop(columns=["consensus_bcf", "miss_cons"])
    twice = pd.DataFrame({"week_ending": list(live["week_ending"]) * 2, "consensus_bcf": [-90, -99]})
    assert list(siteparts.with_consensus(live, twice)["consensus_bcf"]) == [-99]


def test_first_week_of_a_year_and_the_chart_average():
    days = pd.date_range("2020-01-03", "2027-01-01", freq="W-FRI")
    d = website._level_data(pd.DataFrame({"week_ending": days, "storage_bcf": 3000.0}))
    assert d["year"] == 2027 and d["dates"][0] == "2027-01-01" and d["cur"][0] == 3000 and d["avg"][0] == 3000


def test_luck_wording():
    assert siteparts.luck(4, 8).startswith("If the range worked as intended") and "1 time in 18" in siteparts.luck(4, 8)
    assert siteparts.luck(2, 3) == "Too few to judge yet."
    assert siteparts.luck(9, 10) == "On target so far."
    assert siteparts.luck(5, 20) == "Far below target."


def test_report_card_says_the_bad_news():
    card = siteparts.report_card(record([MISS] * 6))
    assert "Loses to the analysts" in card and "Storage ends up lower than forecast" in card
    assert "Nothing yet" in siteparts.misses(record([HIT]))
    assert "And 2 earlier" in siteparts.misses(record([MISS] * 6))


# The daily run tests before it downloads, so these must not fail because of what this week's
# committed data happens to hold: skip if there is nothing to build from.
@pytest.fixture
def results(tmp_path):
    needed = ("weekly_features.csv", "predictions.csv", "quality.csv", "metrics.csv")
    if not all((config.OUTPUT / "real" / f).exists() for f in needed):
        pytest.skip("no saved results")
    src = tmp_path / "real"
    shutil.copytree(config.OUTPUT / "real", src)
    return src


def build(src):
    return open(website.build(src, src.parent / "docs"), encoding="utf-8").read()


def test_page_shows_a_verdict_for_every_live_forecast(results):
    page = build(results)
    wf = pd.read_csv(results / "weekly_features.csv", parse_dates=["week_ending"])
    live = forecastlog.scored(forecastlog.load(), wf)
    if live.empty:
        pytest.skip("no scored live forecasts")
    chart = page.split("class=landing>")[1].split("</ul>")[0]
    assert len(re.findall(r"'tag (?:hit|miss)'", chart)) == min(len(live), 12)
    assert f"Right in {int(live['in_range'].sum())} of {len(live)} live forecasts" in page


def test_page_builds_with_no_forecast_and_no_live_record(results, monkeypatch):
    (results / "nowcast.csv").unlink(missing_ok=True)
    monkeypatch.setattr(forecastlog, "FILE", results / "none.csv")
    page = build(results)
    assert "on its way" in page and "No live results yet" in page and "class=landing" not in page
