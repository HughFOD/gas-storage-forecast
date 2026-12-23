"""One polite way to download from EIA and others: a clear User-Agent, a pause between
requests, and a few retries with growing waits. Since Dec 19 2026 EIA has refused the
pipeline's burst of back-to-back requests from GitHub's servers while single requests
still worked, so every download goes through here."""
from __future__ import annotations

import time

USER_AGENT = "gas-storage-forecast/1.0 (student research project; https://github.com/HughFOD/gas-storage-forecast)"
PAUSE_S = 3.0                 # between consecutive requests
RETRY_WAITS_S = (10, 30, 90)  # waits before each retry

_last = 0.0


def get(url: str, timeout: int = 60, **kw):
    """requests.get with pacing and retries; raises the last error if all attempts fail."""
    import requests

    global _last
    headers = {"User-Agent": USER_AGENT, **kw.pop("headers", {})}
    err = None
    for i, wait in enumerate((0, *RETRY_WAITS_S)):
        time.sleep(max(wait, PAUSE_S - (time.monotonic() - _last), 0))
        _last = time.monotonic()
        try:
            r = requests.get(url, timeout=timeout, headers=headers, **kw)
            code = getattr(r, "status_code", 200)
            if code in (403, 429) or code >= 500:
                raise requests.HTTPError(f"HTTP {code} from {url}", response=r)
            r.raise_for_status()
            return r
        except Exception as e:  # noqa: BLE001
            err = e
            print(f"    attempt {i + 1} failed: {e}")
    raise err
