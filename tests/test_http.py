"""Downloads retry politely and give up with the real error."""
import pytest

from gasstore import http


class _Resp:
    def __init__(self, code):
        self.status_code = code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


def test_retries_then_succeeds(monkeypatch):
    calls = []
    codes = iter([403, 503, 200])
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    import requests
    monkeypatch.setattr(requests, "get", lambda url, **kw: calls.append(kw["headers"]["User-Agent"]) or _Resp(next(codes)))
    assert http.get("https://example.org").status_code == 200
    assert len(calls) == 3 and all("gas-storage-forecast" in ua for ua in calls)


def test_gives_up_with_the_error(monkeypatch):
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    import requests
    monkeypatch.setattr(requests, "get", lambda url, **kw: _Resp(403))
    with pytest.raises(Exception, match="403"):
        http.get("https://example.org")
