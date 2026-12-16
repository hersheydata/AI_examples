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
    now = snapshot["generated_at"]
    snapshot["refreshed_at"] = {}
    for name, fn in _steps(day, news_window).items():
        try:
            snapshot[name] = fn()
            snapshot["refreshed_at"][name] = now
        except Exception as exc:  # keep going; the report falls back to older snapshots
            snapshot[name] = None
            snapshot["errors"].append(f"{name}: {type(exc).__name__}: {exc}")
    return snapshot


def _steps(day: date, news_window: str) -> dict:
    return {
        "markets": sources.fetch_markets,
        "ust": lambda: sources.fetch_ust_curve(day),
        "fed_funds_futures": lambda: sources.fetch_fed_funds_futures(day),
        "policy_rates": lambda: sources.fetch_policy_rates(day),
        "us_macro": lambda: sources.fetch_bls(day),
        "oecd": sources.fetch_oecd,
        "news": lambda: sources.fetch_news(news_window),
    }


def refresh(day: date, keys: list[str], news_window: str = "1d") -> tuple:
    """Re-fetch only ``keys`` into ``data/daily/<day>.json`` (live updates during the day).

    Starts from that day's snapshot, or from the newest older one when the day has none yet.
    A source that fails keeps its previous value; its error is recorded.
    Returns (path, snapshot, {key: error or None}).
    """
    path = config.DAILY_DIR / f"{day.isoformat()}.json"
    base = None
    for i in range(8):
        p = config.DAILY_DIR / f"{(day - timedelta(days=i)).isoformat()}.json"
        if p.exists():
            base = json.loads(p.read_text(encoding="utf-8"))
            break
    if base is None:
        return run(day) + ({k: None for k in keys},)
    snap = dict(base) if base.get("as_of") == day.isoformat() else {**base, "news": None if "news" in keys else base.get("news")}
    snap["as_of"] = day.isoformat()
    snap.setdefault("refreshed_at", {})
    snap.setdefault("news_window", news_window)
    now = datetime.now(ZoneInfo(config.TIMEZONE)).isoformat(timespec="seconds")
    errors = [e for e in snap.get("errors", []) if e.split(":")[0] not in keys]
    result = {}
    steps = _steps(day, news_window)
    for name in keys:
        try:
            value = steps[name]()
            if _empty(value):
                raise RuntimeError("empty result")
            snap[name] = value
            snap["refreshed_at"][name] = now
            result[name] = None
        except Exception as exc:
            result[name] = f"{type(exc).__name__}: {exc}"[:200]
            errors.append(f"{name}: {result[name]}")
    if base.get("as_of") != day.isoformat() and all(result.values()):
        # nothing new for a new day: do not create a file that only copies yesterday
        raise RuntimeError("; ".join(f"{k}: {v}" for k, v in result.items()))
    snap["errors"] = errors
    snap["generated_at"] = now
    config.DAILY_DIR.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)
    return path, snap, result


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
