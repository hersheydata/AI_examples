import pytest

from macro_pipeline import net


class _Raw:
    def __init__(self, content, status=200, url="https://example.test/x"):
        self.content, self.status_code, self.url, self.headers = content, status, url, {"Content-Type": "text/plain"}

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(str(self.status_code))


@pytest.fixture()
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv("MACRO_CACHE_DIR", str(tmp_path))
    return tmp_path


def test_online_writes_cache_then_offline_serves_it(cache, monkeypatch):
    monkeypatch.setenv("MACRO_NET_MODE", "online")
    monkeypatch.setattr(net.requests, "request", lambda *a, **k: _Raw(b"hello"))
    assert net.get("https://example.test/x", params={"a": 1}).text == "hello"

    monkeypatch.setenv("MACRO_NET_MODE", "offline")
    monkeypatch.setattr(net.requests, "request", lambda *a, **k: pytest.fail("network used offline"))
    resp = net.get("https://example.test/x", params={"a": 1})
    assert resp.text == "hello" and resp.from_cache
    with pytest.raises(net.OfflineMiss):
        net.get("https://example.test/x", params={"a": 2})


def test_online_falls_back_to_stale_cache_on_error(cache, monkeypatch):
    import requests

    monkeypatch.setenv("MACRO_NET_MODE", "online")
    monkeypatch.setattr(net.requests, "request", lambda *a, **k: _Raw(b"v1"))
    net.get("https://example.test/y")

    def boom(*a, **k):
        raise requests.ConnectionError("down")

    monkeypatch.setattr(net.requests, "request", boom)
    assert net.get("https://example.test/y").text == "v1"
    monkeypatch.setenv("MACRO_NET_MODE", "refresh")
    with pytest.raises(requests.ConnectionError):
        net.get("https://example.test/y")


def test_rejected_body_is_not_cached(cache, monkeypatch):
    monkeypatch.setenv("MACRO_NET_MODE", "online")
    monkeypatch.setattr(net.requests, "request", lambda *a, **k: _Raw(b'{"status": "REQUEST_NOT_PROCESSED"}'))

    def ok(resp):
        if resp.json()["status"] != "REQUEST_SUCCEEDED":
            raise RuntimeError("limit")

    with pytest.raises(RuntimeError):
        net.post_json("https://example.test/bls", {"q": 1}, validate=ok)
    assert not list(cache.glob("*.bin"))
