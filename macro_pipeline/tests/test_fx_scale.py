"""JPY/KRW is quoted per 1 yen by the source and shown per 100 yen."""

from macro_pipeline import config, sources


class _Response:
    def json(self):
        return {"chart": {"result": [{"meta": {"gmtoffset": 0}, "timestamp": [1798502400, 1798588800],
                                      "indicators": {"quote": [{"close": [8.2, 8.15]}]}}]}}


def test_jpykrw_is_per_100_yen(monkeypatch):
    monkeypatch.setattr(sources, "_get", lambda *a, **k: _Response())
    monkeypatch.setattr(config, "YAHOO", {k: config.YAHOO[k] for k in ("usdkrw", "jpykrw")})
    markets = sources.fetch_markets()
    assert round(markets["jpykrw"]["last"], 6) == 815
    assert markets["usdkrw"]["last"] == 8.15  # no scale: unchanged
    assert markets["jpykrw"]["chg_pct"]["1d"] == markets["usdkrw"]["chg_pct"]["1d"]
