import json
from datetime import date, datetime, timezone

from macro_pipeline import dashboard_export
from macro_pipeline import digital_assets as da


def _item(title, lang="us"):
    return {"title": title, "source": "t", "link": "https://example.com", "lang": lang, "published": datetime(2026, 12, 20, tzinfo=timezone.utc)}


def test_each_story_goes_to_one_country():
    assert da.country_of("Thai SEC proposes stablecoin cap") == "th"  # not the American SEC
    assert da.country_of("Philippines SEC warns on crypto exchanges") == "ph"
    assert da.country_of("SEC plans rules for tokenized securities") == "us"
    assert da.country_of("US sanctions firm in Myanmar crypto scam case") == "asean"
    assert da.country_of("Brazil's Senate approves crypto rules") is None
    assert da.country_of("Join us for a crypto meetup") is None
    assert da.country_of("싱가포르 스테이블코인 법안") == "sg"
    assert da.country_of("금융위, 토큰증권 하위법규 입법예고") == "kr"
    assert da.country_of("South Korea delays crypto tax to 2029") == "kr"
    assert da.country_of("업비트 싱가포르, 기관 서비스 확대") == "sg"
    assert da.country_of("North Korean hackers steal crypto") is None


def test_each_story_goes_to_one_sector():
    assert da.classify("금융위, 토큰증권 장외거래소 인가") == ("sec", ["sto", "invest", "rules"])
    assert da.classify("Stablecoin rules for exchanges take effect") == ("pay", ["stable"])
    assert da.classify("Maybank tests tokenised deposits") == ("pay", ["cbdc"])
    assert da.classify("카카오페이, 원화 스테이블코인 결제 검토") == ("pay", ["stable", "use"])
    assert da.classify("한국은행 예금토큰 실거래 시작") == ("pay", ["cbdc"])
    assert da.classify("Police arrest crypto miners") == (None, [])


def test_lens_cards_choose_first_and_country_cards_do_not_repeat():
    assert da.lens_of("OCC opens stablecoin license window") == "reg"
    assert da.lens_of("Visa partners with bank on stablecoin payouts") == "biz"
    assert da.lens_of("Stablecoin payment volume hits record") == "mkt"
    assert da.lens_of("예탁결제원, 토큰증권 분산원장 연결") == "tech"
    rows = da.pick_news([_item("Thailand weighs stablecoin wallet transfer limits rules"), _item("Visa partners with bank on stablecoin payouts"),
                         _item("Thai regulator weighs limits on stablecoin wallet transfers")])
    assert [(r["id"], r["country"]) for r in rows] == [("pay-reg-1", "th"), ("pay-biz-1", None)]


def test_news_drops_noise_and_repeated_events():
    rows = da.pick_news([
        _item("BSP and SEC tighten oversight of Philippine crypto firms"),
        _item("BSP, SEC launch joint oversight of crypto in the Philippines"),
        _item("Bitcoin price prediction for Philippines traders"),
        _item("Philippines exports rise in December"),
    ])
    assert [r["country"] for r in rows] == ["ph"] and rows[0]["id"] == "sec-reg-1"


def test_registry_and_grid_are_complete(data_dir):
    assert sorted(da.DISPLAY_ORDER) == sorted(c[0] for c in da.COUNTRIES)
    newest = sorted((data_dir / "digital").glob("*.json"))[-1]
    data = json.loads(newest.read_text())
    assert da.check(data) == []
    data["cells"] = [c for c in data["cells"] if c["id"] != "vn/rules"]
    data["outlook"] = [o for o in data["outlook"] if o["id"] != "sg/pay"]
    data["brief"] = [b for b in data["brief"] if b.get("sector") != "pay"]
    data["cells"][0]["link"] = None
    data["library"] = [r for r in data["library"] if r["sector"] == "sec"]
    data["library"][0]["basis"] = None
    problems = da.check(data)
    assert any("outlook/sg/pay" in p for p in problems) and {"brief: lead of pay is required", "brief: lens tech of pay is required"} <= set(problems)
    assert "library: a report of pay is required" in problems and any("basis" in p for p in problems)
    assert "cells/vn/rules: missing" in problems and any("link" in p for p in problems)


def test_refetch_carries_curated_parts_and_failed_prices(tmp_path, monkeypatch):
    monkeypatch.setattr(da, "DA_DIR", tmp_path)
    cells = [{"id": "us/rules", "country": "us", "theme": "rules"}]
    old = {"cells": cells, "prices": [{"key": "btc", "value": 1}, {"key": "eth", "value": 2}],
           "news": [{"title": "SEC crypto rule", "title_ko": "번역"}]}
    (tmp_path / "2026-12-22.json").write_text(json.dumps(old))
    monkeypatch.setattr(da, "fetch_news", lambda errors: da.pick_news([_item("SEC crypto rule")]))
    monkeypatch.setattr(da, "fetch_prices", lambda errors: [{"key": "btc", "value": 9}])
    _, out = da.run(date(2026, 12, 23))
    assert out["cells"] == cells
    assert {p["key"]: p["value"] for p in out["prices"]} == {"btc": 9, "eth": 2}
    assert out["news"][0]["title_ko"] == "번역"


def test_export_datasets(data_dir):
    day = date.fromisoformat(sorted((data_dir / "digital").glob("*.json"))[-1].stem)
    rows = dashboard_export.digital_rows(day)
    assert set(rows) == {f"da_{p}" for p in dashboard_export.DA_PARTS} and rows["da_news"][0]["stale_days"] == 0
    assert all(v == [] for v in dashboard_export.digital_rows(date(2020, 1, 1)).values())


def test_offline_job_keeps_the_file(client, data_dir):
    newest = sorted((data_dir / "digital").glob("*.json"))[-1]
    before = newest.read_text()
    job = client.post("/api/jobs/digital", json={"date": newest.stem}).json()
    assert client.app.state.runner.wait(job["id"], timeout=30)["status"] == "failed"
    assert newest.read_text() == before
    assert client.get("/api/digital/latest").json()["date"] == newest.stem
