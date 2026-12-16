"""Optional in-process schedule (no cron, no extra package): the daily job at
``MACRO_SCHEDULE_DAILY`` KST, plus the weekly report on Mondays."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta

from .jobs import KST, JobRunner
from .schemas import JobRequest
from .settings import Settings


def next_run(now: datetime, hhmm: str) -> datetime:
    h, m = map(int, hhmm.split(":"))
    at = now.replace(hour=h, minute=m, second=0, microsecond=0)
    return at if at > now else at + timedelta(days=1)


async def loop(runner: JobRunner, settings: Settings) -> None:
    while True:
        now = datetime.now(KST)
        at = next_run(now, settings.schedule_daily)
        await asyncio.sleep((at - now).total_seconds())
        req = JobRequest(date=at.date())
        runner.submit("daily", req, trigger="schedule")
        if settings.schedule_weekly_report and at.weekday() == 0:
            runner.submit("report", req, trigger="schedule")  # queued after daily (single worker)
