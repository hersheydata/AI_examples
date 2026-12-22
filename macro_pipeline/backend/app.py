"""FastAPI app: data API, pipeline jobs, and the dashboard served locally.

    python -m macro_pipeline.backend            # http://127.0.0.1:8000
    MACRO_NET_MODE=offline python -m macro_pipeline.backend

Open ``/dashboard/`` for the dashboard and ``/docs`` for the API.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import secrets
from datetime import date
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

from .. import config, net
from . import scheduler, storage
from .jobs import PIPELINES, JobRunner
from .schemas import Article, Brief, JobName, JobRequest, Takeaways
from .settings import Settings

STATIC = Path(__file__).parent / "static"
DASHBOARD_DIR = config.ROOT / "dashboard"
STREAM_POLL_S = 2.0


def _not_found(what: str):
    raise HTTPException(status_code=404, detail=f"{what} not found")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    runner = JobRunner()

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI):
        tasks = []
        if settings.schedule_daily:
            tasks.append(asyncio.create_task(scheduler.loop(runner, settings)))
        for tier, minutes in settings.refresh.items():
            tasks.append(asyncio.create_task(scheduler.tier_loop(runner, tier, minutes)))
        yield
        for task in tasks:
            task.cancel()
        runner.shutdown()

    app = FastAPI(title="Macro Pipeline API", version="1.0", lifespan=lifespan,
                  description="Weekly/daily macro pipeline: data files, jobs and the local dashboard.")
    app.state.runner = runner
    app.state.settings = settings

    def require_token(request: Request) -> None:
        if not settings.api_token:
            return
        given = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
        if not secrets.compare_digest(given, settings.api_token):
            raise HTTPException(status_code=401, detail="missing or wrong bearer token")

    write = [Depends(require_token)]

    # --- health -----------------------------------------------------------------
    @app.get("/api/health", tags=["system"])
    def health():
        dash_meta = None
        if storage.DASHBOARD_FILE.exists():
            dash_meta = (storage.read_json(storage.DASHBOARD_FILE).get("meta") or [None])[0]
        snaps = storage.dates("snapshots")
        return {
            "status": "ok",
            "net_mode": net.mode(),
            "http": net.stats(),
            "cache": net.cache_summary(),
            "latest_snapshot": snaps[0] if snaps else None,
            "dashboard": dash_meta,
            "schedule_daily": settings.schedule_daily,
            "refresh_min": settings.refresh,
            "auth": bool(settings.api_token),
        }

    # --- dashboard data -----------------------------------------------------------
    @app.get("/api/dashboard", tags=["dashboard"], summary="Whole dashboard.json (every dataset)")
    def dashboard():
        if not storage.DASHBOARD_FILE.exists():
            _not_found("dashboard.json (run the dashboard job)")
        return FileResponse(storage.DASHBOARD_FILE, media_type="application/json")

    @app.get("/api/dashboard/{dataset}", tags=["dashboard"], summary="One dataset (kpis, macro, history, ...)")
    def dashboard_dataset(dataset: str):
        if not storage.DASHBOARD_FILE.exists():
            _not_found("dashboard.json")
        data = storage.read_json(storage.DASHBOARD_FILE)
        if dataset not in data:
            raise HTTPException(404, f"unknown dataset; one of {sorted(data)}")
        return data[dataset]

    @app.get("/api/stream", tags=["dashboard"],
             summary="Server-sent events: an 'update' event whenever dashboard.json changes")
    async def stream(request: Request):
        async def events():
            last, idle = None, 0.0
            yield "retry: 5000\n\n"
            while not await request.is_disconnected():
                try:
                    mtime = storage.DASHBOARD_FILE.stat().st_mtime_ns
                except OSError:
                    mtime = None
                if mtime != last:
                    if last is not None or mtime is not None:
                        yield f"event: update\ndata: {json.dumps({'version': mtime})}\n\n"
                    last, idle = mtime, 0.0
                elif idle >= 15:
                    yield ": keep-alive\n\n"
                    idle = 0.0
                await asyncio.sleep(STREAM_POLL_S)
                idle += STREAM_POLL_S

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    # --- dated files ----------------------------------------------------------------
    def dated(kind: str, tag: str, label: str):
        @app.get(f"/api/{kind}", tags=[tag], summary=f"Dates with a {label}, newest first")
        def list_dates():
            return storage.dates(kind)

        @app.get(f"/api/{kind}/latest", tags=[tag], summary=f"Latest {label}")
        def latest():
            days = storage.dates(kind)
            if not days:
                _not_found(label)
            return {"date": days[0], "data": storage.read_json(storage.path(kind, date.fromisoformat(days[0])))}

        @app.get(f"/api/{kind}/{{day}}", tags=[tag], summary=f"{label} of a date")
        def one(day: date):
            p = storage.path(kind, day)
            if not p.exists():
                _not_found(f"{label} {day}")
            return storage.read_json(p)

    dated("snapshots", "data", "daily snapshot")
    dated("briefs", "editorial", "news brief")
    dated("articles", "editorial", "article")
    dated("weekly", "editorial", "weekly summary (date = Monday of the week)")
    dated("tech", "data", "tech trends file")
    dated("geo", "data", "geopolitics file")
    dated("realestate", "data", "real estate file")
    dated("digital", "data", "digital asset file")

    @app.put("/api/briefs/{day}", tags=["editorial"], dependencies=write,
             summary="Write the news brief (then run the dashboard job with article_only)")
    def put_brief(day: date, body: Brief):
        storage.write_json(storage.path("briefs", day), body.model_dump())
        return {"saved": f"data/brief/{day}.json"}

    @app.put("/api/articles/{day}", tags=["editorial"], dependencies=write,
             summary="Write the '요약 리포트' article (then run the dashboard job with article_only)")
    def put_article(day: date, body: Article):
        storage.write_json(storage.path("articles", day), body.model_dump())
        return {"saved": f"data/article/{day}.json"}

    @app.put("/api/weekly/{day}", tags=["editorial"], dependencies=write,
             summary="Write the weekly summary of the week starting on this Monday (then dashboard job, article_only)")
    def put_weekly(day: date, body: Article):
        if day.weekday() != 0:
            raise HTTPException(422, "day must be the Monday the week starts on")
        storage.write_json(storage.path("weekly", day), body.model_dump())
        return {"saved": f"data/weekly/{day}.json"}

    @app.put("/api/{kind}/{day}/takeaways", tags=["editorial"], dependencies=write,
             summary="Write the 3-bullet key takeaways per card of a tech or geo file (then dashboard job, article_only)")
    def put_takeaways(kind: str, day: date, body: Takeaways):
        if kind not in ("tech", "geo"):
            raise HTTPException(404, "kind is tech or geo")
        p = storage.path(kind, day)
        if not p.exists():
            _not_found(f"{kind} file {day}")
        data = storage.read_json(p)
        cards = {r["id"] for r in data.get("schema", []) if r.get("type") in ("domain", "region")}
        unknown = sorted(set(body.takeaways) - cards)
        if unknown:
            raise HTTPException(422, f"unknown card ids: {unknown}")
        if any(len(v) > 3 for v in body.takeaways.values()):
            raise HTTPException(422, "at most 3 bullets per card")
        data["takeaways"] = body.takeaways
        storage.write_json(p, data)
        return {"saved": f"data/{kind}/{day}.json", "cards": len(body.takeaways)}

    # --- weekly reports -------------------------------------------------------------
    @app.get("/api/reports/weekly", tags=["reports"])
    def reports():
        return storage.report_dates()

    @app.get("/api/reports/weekly/{day}", tags=["reports"], summary="Weekly report as Markdown (format=md) or HTML")
    def report_file(day: date, format: str = "md"):
        if format not in ("md", "html"):
            raise HTTPException(422, "format is md or html")
        p = storage.REPORT_DIR / f"{day.isoformat()}.{format}"
        if not p.exists():
            _not_found(f"report {day}.{format}")
        text = p.read_text(encoding="utf-8")
        return HTMLResponse(text) if format == "html" else PlainTextResponse(text, media_type="text/markdown; charset=utf-8")

    # --- jobs -------------------------------------------------------------------------
    @app.post("/api/jobs/{name}", tags=["jobs"], status_code=202, dependencies=write,
              summary="Run a pipeline step: collect | tech | geo | realestate | digital | dashboard | report | daily (=collect+tech+geo+realestate+digital+dashboard) | live-markets | live-news | live-macro (partial refresh, see MACRO_REFRESH)")
    def run_job(name: JobName, body: JobRequest | None = None):
        return runner.submit(name, body or JobRequest())

    @app.get("/api/jobs", tags=["jobs"])
    def jobs():
        return runner.list()

    @app.get("/api/jobs/{job_id}", tags=["jobs"])
    def job(job_id: str):
        found = runner.get(job_id)
        if not found:
            _not_found("job")
        return found

    # --- dashboard page ------------------------------------------------------------------
    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse("/dashboard/")

    @app.get("/dashboard", include_in_schema=False)
    def dashboard_noslash():
        return RedirectResponse("/dashboard/")

    @app.get("/dashboard/", include_in_schema=False)
    def dashboard_page():
        body = (DASHBOARD_DIR / "index.html").read_text(encoding="utf-8")
        return HTMLResponse(
            "<!DOCTYPE html>\n<html lang=\"ko\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Daily Macro Tracker</title>"
            "<link rel=\"stylesheet\" href=\"/static/dash-shim.css\">"
            "<script src=\"/static/vendor/d3.min.js\"></script>"
            "<script src=\"/static/dash-shim.js\"></script>"
            "</head><body><p id=\"dash-local-bar\">불러오는 중…</p>\n" + body + "\n</body></html>"
        )

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    app.mount("/dashboard", StaticFiles(directory=DASHBOARD_DIR), name="dashboard")
    app.state.pipelines = sorted(PIPELINES)
    return app


app = create_app()
