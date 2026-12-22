"""Runtime settings, all from environment variables (no config file to keep in sync).

MACRO_NET_MODE        online (default) | offline | refresh   - see ``macro_pipeline.net``
MACRO_CACHE_DIR       HTTP cache folder, default ``macro_pipeline/data/cache/http``
MACRO_SCHEDULE_DAILY  "HH:MM" (KST) to run the daily job in-process; empty = off
MACRO_SCHEDULE_WEEKLY_REPORT  "1" to also write the weekly report on Mondays (default 1)
MACRO_REFRESH         live refresh minutes per tier while the server runs,
                      default "markets=15,news=30,macro=360"; "off" disables.
                      markets = Yahoo prices, Treasury curve, fed funds futures (+ charts)
                      news    = headlines, tech trends, geopolitics, real estate, digital assets
                      macro   = BIS policy rates, BLS, OECD (BLS keyless: 25 requests/day per IP)
MACRO_API_TOKEN       if set, POST/PUT/DELETE need ``Authorization: Bearer <token>``
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

DEFAULT_REFRESH = {"markets": 15, "news": 30, "macro": 360}


@dataclass(frozen=True)
class Settings:
    schedule_daily: str | None
    schedule_weekly_report: bool
    api_token: str | None
    refresh: dict = field(default_factory=lambda: dict(DEFAULT_REFRESH))

    @classmethod
    def from_env(cls) -> "Settings":
        daily = (os.environ.get("MACRO_SCHEDULE_DAILY") or "").strip() or None
        if daily and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", daily):
            raise ValueError(f"MACRO_SCHEDULE_DAILY must be HH:MM, got {daily!r}")
        return cls(
            schedule_daily=daily,
            schedule_weekly_report=os.environ.get("MACRO_SCHEDULE_WEEKLY_REPORT", "1") != "0",
            api_token=os.environ.get("MACRO_API_TOKEN") or None,
            refresh=parse_refresh(os.environ.get("MACRO_REFRESH")),
        )


def parse_refresh(spec: str | None) -> dict:
    """"markets=15,news=30" -> {"markets": 15, "news": 30, "macro": 360}; "off" -> {}."""
    if spec is None or not spec.strip():
        return dict(DEFAULT_REFRESH)
    if spec.strip().lower() in ("off", "0", "none"):
        return {}
    out = dict(DEFAULT_REFRESH)
    for part in spec.split(","):
        name, _, minutes = part.partition("=")
        name = name.strip()
        if name not in DEFAULT_REFRESH or not minutes.strip().isdigit():
            raise ValueError(f"MACRO_REFRESH: bad entry {part!r}")
        out[name] = int(minutes)
    if out.get("macro") and out["macro"] < 60:
        raise ValueError("MACRO_REFRESH: macro below 60 minutes would exhaust the keyless BLS limit")
    return {k: v for k, v in out.items() if v > 0}
