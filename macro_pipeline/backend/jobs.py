"""Pipeline steps run as background jobs, one at a time (they write the same files).

A job is a list of steps; each step calls the pipeline module's ``run`` function
directly (no subprocess), so the backend and the CLI share one code path.
Status is succeeded, partial (some steps failed) or failed. Job history is kept in memory and appended to ``data/cache/jobs.jsonl``.
"""

from __future__ import annotations

import json
import threading
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from zoneinfo import ZoneInfo

from .. import collect, config, dashboard_export, digital_assets, geopolitics, net, realestate, report, tech_news
from .schemas import JobRequest

KST = ZoneInfo(config.TIMEZONE)
LOG_FILE = config.DATA_DIR / "cache" / "jobs.jsonl"
HISTORY = 200


def _now() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


def step_collect(day: date, req: JobRequest, log) -> None:
    path, snap = collect.run(day, req.news_window)
    n_news = sum(len(v) for v in (snap.get("news") or {}).values())
    log(f"collect: {path.name} ({n_news} headlines, window {snap['news_window']})")
    for err in snap["errors"]:
        log(f"  WARN {err}")


def step_tech(day: date, req: JobRequest, log) -> None:
    path, out = tech_news.run(day, req.days)
    log(f"tech: {path.name} ({len(out['news'])} stories, {out['source']})")
    for err in out["errors"]:
        log(f"  WARN {err}")


def step_geo(day: date, req: JobRequest, log) -> None:
    path, out = geopolitics.run(day, req.geo_days)
    log(f"geo: {path.name} ({len(out['news'])} stories)")
    for err in out["errors"]:
        log(f"  WARN {err}")


def step_realestate(day: date, req: JobRequest, log) -> None:
    path, out = realestate.run(day)
    log(f"realestate: {path.name} ({len(out['news'])} stories, curated {out['curated_at']})")
    for err in out["errors"] + realestate.check(out):
        log(f"  WARN {err}")


def step_digital(day: date, req: JobRequest, log) -> None:
    path, out = digital_assets.run(day)
    log(f"digital: {path.name} ({len(out['news'])} stories, {len(out['prices'])} prices)")
    for err in out["errors"] + digital_assets.check(out):
        log(f"  WARN {err}")


def step_dashboard(day: date, req: JobRequest, log) -> None:
    out, data = dashboard_export.run(day, article_only=req.article_only)
    log("dashboard: " + ", ".join(f"{k}={len(v)}" for k, v in data.items()))


def step_report(day: date, req: JobRequest, log) -> None:
    title, md_path, _ = report.run(day, req.commentary)
    log(f"report: {title} -> {md_path.name}")


def _live(keys: list[str], tier: str):
    def step(day: date, req: JobRequest, log) -> None:
        _, _, result = collect.refresh(day, keys)
        failed = {k: v for k, v in result.items() if v}
        log(f"live-{tier}: refreshed {', '.join(k for k in keys if k not in failed) or 'nothing'}")
        if failed and len(failed) == len(keys):
            raise RuntimeError("; ".join(f"{k}: {v}" for k, v in failed.items()))
        for k, v in failed.items():
            log(f"  WARN {k}: {v} (kept previous value)")
    step.__name__ = f"step_live_{tier}"
    return step


def step_dashboard_light(day: date, req: JobRequest, log) -> None:
    """Rebuild dashboard.json from files, keeping the existing chart history (no Yahoo history fetch)."""
    _, data = dashboard_export.run(day, reuse_history=True)
    log(f"dashboard(light): kpis={len(data['kpis'])}, news={len(data['news'])}, tech_news={len(data['tech_news'])}, geo_news={len(data['geo_news'])}")


TIERS = dashboard_export.REFRESH_TIERS


PIPELINES = {
    "collect": [step_collect],
    "tech": [step_tech],
    "geo": [step_geo],
    "realestate": [step_realestate],
    "digital": [step_digital],
    "dashboard": [step_dashboard],
    "report": [step_report],
    "daily": [step_collect, step_tech, step_geo, step_realestate, step_digital, step_dashboard],
    # live tiers (backend.scheduler): partial snapshot refresh, then dashboard rebuild
    "live-markets": [_live(TIERS["markets"], "markets"), step_dashboard],
    "live-news": [_live(TIERS["news"], "news"), step_tech, step_geo, step_realestate, step_digital, step_dashboard_light],
    "live-macro": [_live(TIERS["macro"], "macro"), step_dashboard_light],
}


class JobRunner:
    def __init__(self) -> None:
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="macro-job")
        self._lock = threading.Lock()
        self._jobs: dict[str, dict] = {}

    def busy(self, name: str) -> bool:
        with self._lock:
            return any(j["name"] == name and j["status"] in ("queued", "running") for j in self._jobs.values())

    def submit(self, name: str, req: JobRequest, trigger: str = "api") -> dict:
        day = req.date or collect.today_kst()
        job = {"id": uuid.uuid4().hex[:12], "name": name, "date": day.isoformat(), "trigger": trigger,
               "status": "queued", "net_mode": net.mode(), "created_at": _now(),
               "started_at": None, "finished_at": None, "log": [], "error": None}
        with self._lock:
            self._jobs[job["id"]] = job
            for old in list(self._jobs)[:-HISTORY]:
                del self._jobs[old]
        self._pool.submit(self._run, job, day, req)
        return self.get(job["id"])

    def _run(self, job: dict, day: date, req: JobRequest) -> None:
        log = job["log"].append
        job.update(status="running", started_at=_now())
        before = net.stats()
        steps, errors = PIPELINES[job["name"]], []
        for step in steps:  # a failed step does not stop the next (dashboard still rebuilds from older files)
            try:
                step(day, req, log)
            except Exception as exc:  # report, never crash the server
                errors.append(f"{step.__name__.removeprefix('step_')}: {type(exc).__name__}: {exc}")
                log(traceback.format_exc(limit=3))
        job["error"] = " | ".join(errors) or None
        job["status"] = "succeeded" if not errors else "failed" if len(errors) == len(steps) else "partial"
        after = net.stats()
        job["http"] = {k: after[k] - before[k] for k in after}
        job["finished_at"] = _now()
        try:
            LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
            with LOG_FILE.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(job, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def get(self, job_id: str) -> dict | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return json.loads(json.dumps(job)) if job else None

    def list(self) -> list[dict]:
        with self._lock:
            return [{k: v for k, v in j.items() if k != "log"} for j in reversed(self._jobs.values())]

    def wait(self, job_id: str, timeout: float | None = None) -> dict | None:
        """Block until the job has finished (used by tests and the CLI)."""
        import time
        end = None if timeout is None else time.monotonic() + timeout
        while True:
            job = self.get(job_id)
            if job is None or job["status"] in ("succeeded", "partial", "failed"):
                return job
            if end is not None and time.monotonic() > end:
                return job
            time.sleep(0.05)

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
