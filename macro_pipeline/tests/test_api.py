import json


def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok" and body["net_mode"] == "offline"
    assert body["latest_snapshot"]


def test_dashboard_data(client):
    full = client.get("/api/dashboard").json()
    for key in ("meta", "kpis", "macro", "history", "news", "article"):
        assert key in full
    assert client.get("/api/dashboard/kpis").json() == full["kpis"]
    assert client.get("/api/dashboard/nope").status_code == 404


def test_dated_files(client):
    days = client.get("/api/snapshots").json()
    assert days == sorted(days, reverse=True)
    latest = client.get("/api/snapshots/latest").json()
    assert latest["date"] == days[0]
    assert client.get(f"/api/snapshots/{days[0]}").json()["as_of"] == days[0]
    assert client.get("/api/snapshots/1999-01-01").status_code == 404
    assert client.get("/api/snapshots/not-a-date").status_code == 422
    assert client.get("/api/snapshots/..%2F..%2Fconfig").status_code in (404, 422)


def test_put_article_then_article_only_dashboard_job(client, data_dir):
    day = client.get("/api/dashboard/meta").json()[0]["as_of"]
    article = {"title": "테스트 제목", "dek": "리드", "sections": [{"heading": "소제목", "paragraphs": ["문단 1", "문단 2"]}]}
    assert client.put(f"/api/articles/{day}", json=article).status_code == 200
    assert client.put(f"/api/articles/{day}", json={"dek": "no title"}).status_code == 422
    assert json.loads((data_dir / "article" / f"{day}.json").read_text())["title"] == "테스트 제목"

    job = client.post("/api/jobs/dashboard", json={"date": day, "article_only": True}).json()
    done = client.app.state.runner.wait(job["id"], timeout=30)
    assert done["status"] == "succeeded", done
    rows = client.get("/api/dashboard/article").json()
    assert rows[0] == {"id": "title", "kind": "title", "text": "테스트 제목", "as_of": day}
    assert client.get(f"/api/jobs/{job['id']}").json()["http"]["network"] == 0


def test_put_brief(client):
    day = client.get("/api/dashboard/meta").json()[0]["as_of"]
    assert client.put(f"/api/briefs/{day}", json={"top": ["a"], "fx": ["b"]}).status_code == 200
    assert client.get(f"/api/briefs/{day}").json()["fx"] == ["b"]


def test_weekly_report_job_offline(client):
    day = client.get("/api/dashboard/meta").json()[0]["as_of"]
    job = client.post("/api/jobs/report", json={"date": day, "commentary": {"summary": "요약"}}).json()
    done = client.app.state.runner.wait(job["id"], timeout=30)
    assert done["status"] == "succeeded", done
    assert day in client.get("/api/reports/weekly").json()
    md = client.get(f"/api/reports/weekly/{day}").text
    assert "요약" in md
    assert client.get(f"/api/reports/weekly/{day}?format=html").headers["content-type"].startswith("text/html")


def test_collect_offline_empty_cache_keeps_existing_snapshot(client, data_dir):
    day = client.get("/api/snapshots").json()[0]
    before = (data_dir / "daily" / f"{day}.json").read_text()
    job = client.post("/api/jobs/collect", json={"date": day}).json()
    done = client.app.state.runner.wait(job["id"], timeout=60)
    assert done["status"] == "failed" and "kept existing snapshot" in done["error"]
    assert (data_dir / "daily" / f"{day}.json").read_text() == before


def test_unknown_job_rejected(client):
    assert client.post("/api/jobs/deploy").status_code == 422


def test_dashboard_page_and_assets(client):
    assert client.get("/", follow_redirects=False).status_code in (302, 307)
    page = client.get("/dashboard/").text
    assert "/static/dash-shim.js" in page and 'data-draw="art-body"' in page
    for url in ("/dashboard/app.js", "/dashboard/style.css", "/static/vendor/d3.min.js", "/static/dash-shim.css"):
        assert client.get(url).status_code == 200, url


def test_token_protects_writes(monkeypatch):
    from fastapi.testclient import TestClient

    from macro_pipeline.backend.app import create_app
    from macro_pipeline.backend.settings import Settings

    app = create_app(Settings(schedule_daily=None, schedule_weekly_report=True, api_token="s3cret", refresh={}))
    with TestClient(app) as c:
        assert c.put("/api/briefs/2026-01-01", json={}).status_code == 401
        assert c.put("/api/briefs/2026-01-01", json={}, headers={"Authorization": "Bearer s3cret"}).status_code == 200
        assert c.get("/api/health").status_code == 200


def test_scheduler_next_run():
    from datetime import datetime

    from macro_pipeline.backend.jobs import KST
    from macro_pipeline.backend.scheduler import next_run

    now = datetime(2026, 12, 16, 7, 0, tzinfo=KST)
    assert next_run(now, "06:47") == datetime(2026, 12, 17, 6, 47, tzinfo=KST)
    assert next_run(now, "08:00") == datetime(2026, 12, 16, 8, 0, tzinfo=KST)


def test_daily_job_continues_after_failed_step(client):
    day = client.get("/api/snapshots").json()[0]
    job = client.post("/api/jobs/daily", json={"date": day}).json()
    done = client.app.state.runner.wait(job["id"], timeout=120)
    # offline + empty cache: collect and tech keep their files and fail, dashboard still rebuilds
    assert done["status"] == "partial", done
    assert any(line.startswith("dashboard:") for line in done["log"])
    # geo either writes an empty file (no earlier one) or keeps the existing file and warns
    assert any(line.startswith("geo:") or "geo" in line for line in done["log"]), done["log"]
    assert client.get("/api/dashboard/history").json()  # charts kept from the previous file


def test_stale_tech_file_still_shown(client, data_dir):
    import json as _json
    (data_dir / "tech").mkdir(exist_ok=True)
    for f in (data_dir / "tech").glob("*.json"):  # only the old file is left
        f.unlink()
    old = {"as_of": "2026-11-01", "source": "t", "schema": [{"id": "ai", "type": "domain", "order": 1}],
           "news": [{"id": "ai-1", "domain": "ai", "rank": 1, "title": "old story"}]}
    (data_dir / "tech" / "2026-11-01.json").write_text(_json.dumps(old))
    from datetime import date
    from macro_pipeline import dashboard_export
    day = client.get("/api/dashboard/meta").json()[0]["as_of"]
    schema, news, _ = dashboard_export.tech_rows(date.fromisoformat(day))
    assert news, "a stale file must still fill the tab"
    assert news[0]["stale_days"] >= 1


def test_live_news_job_offline_keeps_data(client, data_dir):
    day = client.get("/api/snapshots").json()[0]
    before = client.get("/api/dashboard/news").json()
    job = client.post("/api/jobs/live-news", json={"date": day}).json()
    done = client.app.state.runner.wait(job["id"], timeout=60)
    # offline: every fetch fails, but the dashboard is still rebuilt from the kept data
    assert any(line.startswith("dashboard(light):") for line in done["log"]), done
    assert client.get("/api/dashboard/news").json() == before


def test_refresh_merges_only_given_sources(data_dir, monkeypatch):
    import json as _json
    from datetime import date
    from macro_pipeline import collect

    day = sorted(p.stem for p in (data_dir / "daily").glob("*.json"))[-1]
    old = _json.loads((data_dir / "daily" / f"{day}.json").read_text())
    monkeypatch.setattr(collect.sources, "fetch_markets", lambda: {"usdkrw": {"last": 1.0}})
    _, snap, result = collect.refresh(date.fromisoformat(day), ["markets", "oecd"])
    assert result["markets"] is None and result["oecd"]  # oecd failed offline
    assert snap["markets"] == {"usdkrw": {"last": 1.0}}
    assert snap["oecd"] == old["oecd"]  # failed source keeps its previous value
    assert snap["ust"] == old["ust"]  # untouched source
    assert "markets" in snap["refreshed_at"]
    (data_dir / "daily" / f"{day}.json").write_text(_json.dumps(old))  # restore for other tests


def test_parse_refresh():
    import pytest
    from macro_pipeline.backend.settings import parse_refresh

    assert parse_refresh(None) == {"markets": 15, "news": 30, "macro": 360}
    assert parse_refresh("markets=5,news=0") == {"markets": 5, "macro": 360}
    assert parse_refresh("off") == {}
    with pytest.raises(ValueError):
        parse_refresh("macro=10")


def test_stream_emits_update(monkeypatch):
    import asyncio
    from macro_pipeline.backend import app as app_mod

    monkeypatch.setattr(app_mod, "STREAM_POLL_S", 0.01)
    application = app_mod.create_app(app_mod.Settings(schedule_daily=None, schedule_weekly_report=False,
                                                      api_token=None, refresh={}))
    route = next(r for r in application.routes if getattr(r, "path", "") == "/api/stream")

    class Req:
        n = 0

        async def is_disconnected(self):
            Req.n += 1
            return Req.n > 3

    async def collect():
        resp = await route.endpoint(Req())
        return [chunk async for chunk in resp.body_iterator]

    chunks = asyncio.run(collect())
    assert chunks[0].startswith("retry:")
    assert any(c.startswith("event: update") for c in chunks)


def test_takeaways_roundtrip(client, data_dir):
    import json as _json
    from macro_pipeline import geopolitics as g
    day = client.get("/api/dashboard/meta").json()[0]["as_of"]
    (data_dir / "geo").mkdir(exist_ok=True)
    geo = {"as_of": day, "source": "t", "schema": g.schema_rows(),
           "news": [{"id": "korea-1", "region": "korea", "rank": 1, "title": "북한 미사일 발사"}]}
    (data_dir / "geo" / f"{day}.json").write_text(_json.dumps(geo, ensure_ascii=False))
    body = {"takeaways": {"korea": ["첫째", "둘째", "셋째"]}}
    assert client.put(f"/api/geo/{day}/takeaways", json=body).status_code == 200
    assert client.put(f"/api/geo/{day}/takeaways", json={"takeaways": {"mars": ["x"]}}).status_code == 422
    assert client.put(f"/api/geo/{day}/takeaways", json={"takeaways": {"korea": ["1", "2", "3", "4"]}}).status_code == 422
    job = client.post("/api/jobs/dashboard", json={"date": day, "article_only": True}).json()
    assert client.app.state.runner.wait(job["id"], timeout=30)["status"] == "succeeded"
    rows = client.get("/api/dashboard/geo_takeaways").json()
    assert [r["text"] for r in rows] == ["첫째", "둘째", "셋째"] and rows[0]["id"] == "korea-1"
    assert client.get("/api/dashboard/tech_takeaways").json() == []


def test_refetch_keeps_takeaways(data_dir, monkeypatch):
    import json as _json
    from datetime import date
    from macro_pipeline import geopolitics as g
    day = date(2026, 1, 5)
    p = data_dir / "geo" / f"{day}.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(_json.dumps({"takeaways": {"korea": ["a", "b", "c"]}, "news": [{"region": "korea", "title": "North Korea missile test"}]}))
    monkeypatch.setattr(g, "fetch", lambda days: ({"korea": g._parse_feed(
        b"<rss><channel><item><title>North Korea missile test</title><pubDate>Mon, 05 Jan 2026 00:00:00 GMT</pubDate></item></channel></rss>", "us")}, []))
    _, out = g.run(day)
    assert out["takeaways"] == {"korea": ["a", "b", "c"]}


def test_weekly_moves_compare_last_closes_and_skip_the_running_week():
    from datetime import date

    from macro_pipeline.dashboard_export import compute_weekly_moves

    history = [{"key": "wti", "date": d, "value": v} for d, v in
               [("2026-12-04", 80.0), ("2026-12-11", 100.0), ("2026-12-14", 90.0), ("2026-12-18", 110.0), ("2026-12-22", 50.0)]]
    history += [{"key": "ust_10y", "date": d, "value": v} for d, v in [("2026-12-11", 4.88), ("2026-12-17", 4.98)]]
    rows = {r["id"]: r for r in compute_weekly_moves(history, date(2026, 12, 23))}
    assert set(rows) == {"2026-12-14/wti", "2026-12-07/wti", "2026-12-14/ust_10y"}
    assert (rows["2026-12-14/wti"]["base"], rows["2026-12-14/wti"]["last"], rows["2026-12-14/wti"]["chg"]) == (100.0, 110.0, 10.0)
    assert (rows["2026-12-14/ust_10y"]["last_date"], rows["2026-12-14/ust_10y"]["chg"]) == ("2026-12-17", 10.0)
    # on a Sunday the week is still running
    assert not any(r["week"] == "2026-12-14" for r in compute_weekly_moves(history, date(2026, 12, 20)))


def test_weekly_moves_keep_weeks_that_left_the_history(tmp_path, monkeypatch):
    from datetime import date

    from macro_pipeline import dashboard_export as de

    monkeypatch.setattr(de, "WEEKLY_DIR", tmp_path)
    monkeypatch.setattr(de, "WEEKLY_MOVES_FILE", tmp_path / "moves.json")
    old = [{"key": "wti", "date": "2026-12-11", "value": 100.0}, {"key": "wti", "date": "2026-12-18", "value": 80.0}]
    new = [{"key": "wti", "date": "2026-12-18", "value": 80.0}, {"key": "wti", "date": "2026-12-24", "value": 88.0}]
    before = de.weekly_move_rows(old, date(2026, 12, 23))
    after = de.weekly_move_rows(new, date(2026, 12, 28))
    assert [(r["week"], r["chg"]) for r in after] == [("2026-12-21", 10.0), ("2026-12-14", -20.0)]
    assert de.weekly_move_rows([], date(2026, 12, 23)) == before  # nothing computable: weeks on file stay


def test_put_weekly_shows_every_week(client):
    day = client.get("/api/dashboard/meta").json()[0]["as_of"]
    article = {"title": "주간 제목", "sections": [{"heading": "소제목", "paragraphs": ["문단"]}]}
    assert client.put("/api/weekly/2026-11-23", json=article).status_code == 200
    assert client.put("/api/weekly/2026-11-24", json=article).status_code == 422  # not a Monday
    assert "moves" not in client.get("/api/weekly").json()
    job = client.post("/api/jobs/dashboard", json={"date": day, "article_only": True}).json()
    assert client.app.state.runner.wait(job["id"], timeout=30)["status"] == "succeeded"
    rows = client.get("/api/dashboard/weekly").json()
    weeks = [r["week"] for r in rows]
    assert weeks == sorted(weeks, reverse=True) and {"2026-12-14", "2026-12-07", "2026-11-30", "2026-11-23"} <= set(weeks)
    assert len({r["id"] for r in rows}) == len(rows)
