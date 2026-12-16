"""Daily collection step.

    python -m macro_pipeline.collect [--date YYYY-MM-DD] [--news-window 1d]

Writes ``macro_pipeline/data/daily/<date>.json`` (date in KST). Each source is
fetched independently: a failing source is recorded under ``errors`` and the
rest of the snapshot is still written.
"""

from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from . import config, sources


SOURCE_KEYS = ("markets", "ust", "fed_funds_futures", "policy_rates", "us_macro", "oecd", "news")


def today_kst() -> date:
    return datetime.now(ZoneInfo(config.TIMEZONE)).date()


def collect(day: date, news_window: str | None = None) -> dict:
    if news_window is None:
        # Self-heal: if yesterday's run is missing, widen the news window so
        # the weekly document still covers the whole week.
        yesterday = config.DAILY_DIR / f"{(day - timedelta(days=1)).isoformat()}.json"
        news_window = "1d" if yesterday.exists() else "7d"

    snapshot = {
        "as_of": day.isoformat(),
        "generated_at": datetime.now(ZoneInfo(config.TIMEZONE)).isoformat(timespec="seconds"),
        "news_window": news_window,
        "errors": [],
    }
    steps = {
        "markets": sources.fetch_markets,
        "ust": lambda: sources.fetch_ust_curve(day),
        "fed_funds_futures": lambda: sources.fetch_fed_funds_futures(day),
        "policy_rates": lambda: sources.fetch_policy_rates(day),
        "us_macro": lambda: sources.fetch_bls(day),
        "oecd": sources.fetch_oecd,
        "news": lambda: sources.fetch_news(news_window),
    }
    for name, fn in steps.items():
        try:
            snapshot[name] = fn()
        except Exception as exc:  # keep going; the report falls back to older snapshots
            snapshot[name] = None
            snapshot["errors"].append(f"{name}: {type(exc).__name__}: {exc}")
    return snapshot


def _empty(value) -> bool:
    if isinstance(value, dict):
        return all(_empty(v) for v in value.values())
    return not value


def run(day: date, news_window: str | None = None) -> tuple:
    """Collect and write ``data/daily/<day>.json``; returns (path, snapshot)."""
    snapshot = collect(day, news_window)
    config.DAILY_DIR.mkdir(parents=True, exist_ok=True)
    path = config.DAILY_DIR / f"{day.isoformat()}.json"
    if path.exists() and all(_empty(snapshot.get(name)) for name in SOURCE_KEYS):
        # every source failed (e.g. offline with an empty cache): keep the good file
        raise RuntimeError("all sources failed; kept existing snapshot. " + " | ".join(e[:160] for e in snapshot["errors"]))
    path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1), encoding="utf-8")
    return path, snapshot


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", help="snapshot date (KST), default today")
    parser.add_argument("--news-window", help="Google News 'when:' window, e.g. 1d or 7d")
    args = parser.parse_args()

    day = date.fromisoformat(args.date) if args.date else today_kst()
    path, snapshot = run(day, args.news_window)

    n_news = sum(len(v) for v in (snapshot.get("news") or {}).values())
    print(f"wrote {path} ({n_news} headlines, news window {snapshot['news_window']})")
    for err in snapshot["errors"]:
        print(f"  WARN {err}")


if __name__ == "__main__":
    main()
