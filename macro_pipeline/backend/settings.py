"""Runtime settings, all from environment variables (no config file to keep in sync).

MACRO_NET_MODE        online (default) | offline | refresh   - see ``macro_pipeline.net``
MACRO_CACHE_DIR       HTTP cache folder, default ``macro_pipeline/data/cache/http``
MACRO_SCHEDULE_DAILY  "HH:MM" (KST) to run the daily job in-process; empty = off
MACRO_SCHEDULE_WEEKLY_REPORT  "1" to also write the weekly report on Mondays (default 1)
MACRO_NEWS_REFRESH_MIN  minutes between tech/geo news refreshes while the server runs (default 30, 0 = off)
MACRO_API_TOKEN       if set, POST/PUT/DELETE need ``Authorization: Bearer <token>``
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    schedule_daily: str | None
    schedule_weekly_report: bool
    api_token: str | None
    news_refresh_min: int = 30

    @classmethod
    def from_env(cls) -> "Settings":
        daily = (os.environ.get("MACRO_SCHEDULE_DAILY") or "").strip() or None
        if daily and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", daily):
            raise ValueError(f"MACRO_SCHEDULE_DAILY must be HH:MM, got {daily!r}")
        return cls(
            schedule_daily=daily,
            schedule_weekly_report=os.environ.get("MACRO_SCHEDULE_WEEKLY_REPORT", "1") != "0",
            api_token=os.environ.get("MACRO_API_TOKEN") or None,
            news_refresh_min=max(0, int(os.environ.get("MACRO_NEWS_REFRESH_MIN", "30") or 0)),
        )
