"""Record the analyst survey number for a week: python -m gasstore.consensus 2026-12-04 -45 "Reuters poll"

Used by the GitHub workflow form, or by hand. Checks the input and replaces any earlier
number for the same week."""
from __future__ import annotations

import sys

import pandas as pd

from . import config

FILE = config.DATA / "consensus.csv"


def record(week: str, bcf: str, source: str = "") -> pd.DataFrame:
    w = pd.Timestamp(week)
    if w.dayofweek != 4:
        raise SystemExit(f"{week} is not a Friday: storage weeks end on Fridays.")
    v = float(bcf)
    if not -500 <= v <= 200:
        raise SystemExit(f"{bcf} Bcf looks wrong: weekly changes are between -500 and +200.")
    df = pd.read_csv(FILE) if FILE.exists() else pd.DataFrame(columns=["week_ending", "consensus_bcf", "source"])
    if "source" not in df:
        df["source"] = ""
    df = df[df["week_ending"] != f"{w:%Y-%m-%d}"]
    row = pd.DataFrame([{"week_ending": f"{w:%Y-%m-%d}", "consensus_bcf": v, "source": source.strip()}])
    df = pd.concat([df, row]).sort_values("week_ending")
    df.to_csv(FILE, index=False)
    print(f"Recorded consensus {v:+.0f} Bcf for the week ending {w:%Y-%m-%d}.")
    return df


if __name__ == "__main__":
    record(*sys.argv[1:4])
