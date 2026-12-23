"""Health of the optional data downloads, kept in data/raw/sources.json (committed), so a
failed download shows up on the site and in run_notes.json instead of silently changing
the published model."""
from __future__ import annotations

import json

import pandas as pd

from . import config

FILE = config.RAW / "sources.json"


def _load() -> dict:
    try:
        return json.loads(FILE.read_text())
    except Exception:  # noqa: BLE001
        return {}


def _save(d: dict) -> None:
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(json.dumps(d, indent=1, sort_keys=True))


def ok(name: str, latest: str) -> None:
    d = _load()
    d[name] = {"status": "ok", "last_success": f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%dT%H:%MZ}", "latest_data": latest}
    _save(d)


def failed(name: str, error: str) -> None:
    d = _load()
    prev = d.get(name, {})
    d[name] = {**prev, "status": "failed", "last_error": error[:300],
               "failing_since": prev.get("failing_since") if prev.get("status") == "failed"
               else f"{pd.Timestamp.now(tz='UTC'):%Y-%m-%d}"}
    _save(d)


def problems() -> list[str]:
    """Plain-language lines for sources that are currently failing."""
    out = []
    for name, s in sorted(_load().items()):
        if s.get("status") == "failed":
            last = s.get("last_success", "never")[:10]
            out.append(f"EIA {name} download failing since {s.get('failing_since')} "
                       f"(last good copy: {last}).")
    return out
