"""The money test must only use what was known before each report."""
import numpy as np
import pandas as pd

from gasstore import value


def _fake(n=80, seed=0):
    rng = np.random.default_rng(seed)
    weeks = pd.date_range("2022-01-07", periods=n, freq="W-FRI")
    actual = rng.normal(0, 60, n)
    pred = actual + rng.normal(0, 10, n)
    avg5 = actual + rng.normal(0, 30, n)
    before = 3 + rng.normal(0, 0.2, n)
    move = -(actual - pred) * 0.002 + rng.normal(0, 0.01, n)   # prices react to surprise vs the model
    px = pd.DataFrame({"week_ending": weeks, "report_date": weeks + pd.Timedelta(days=6),
                       "price_before": before, "price_after": before + move, "move": move})
    pb = pd.DataFrame({"week_ending": weeks, "model": "m", "pred": pred, "actual": actual, "avg5": avg5})
    return pb, px


def test_positions_use_only_pre_report_information():
    pb, px = _fake()
    m = value.moves(pb, px)
    np.testing.assert_array_equal(m["position"], np.sign(m["avg5"] - m["pred"]))
    assert (m["report_date"] > m["week_ending"]).all()


def test_price_reaction_is_recovered():
    pb, px = _fake()
    s = value.summarize(value.moves(pb, px), "2022-01-01")
    assert s["model"]["cents_per_10bcf"] < 0
    assert abs(s["model"]["r"]) > abs(s["avg5"]["r"])


def test_price_file_is_sane():
    px = value.load()
    assert px is not None and len(px) > 300
    assert px["report_date"].dt.dayofweek.isin([2, 3, 4]).all()      # Wed-Fri
    assert (px["report_date"] > px["week_ending"]).all()
    assert px["price_before"].between(1, 11).all() and px["price_after"].between(1, 11).all()
