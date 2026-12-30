"""Build the data file behind the daily dashboard.

    python -m macro_pipeline.dashboard_export [--date YYYY-MM-DD] [--out path] [--article-only]

Reads the latest daily snapshots (falling back to an older one per source when
today's fetch failed), adds one year of daily history for the charts, and the
news brief from ``data/brief/<date>.json`` when present. Writes one JSON file
whose top-level keys are the dashboard's datasets, each a list of flat rows.

The brief file is written by whoever runs the daily job (it is a reading of
the headlines, not data): ``{"top": ["...", ...], "price": ["..."], ...}``.

The article file ``data/article/<date>.json`` is the narrative summary shown on
the dashboard's "요약 리포트" tab, also written by the daily job after reading
``dashboard.json``: ``{"title": "...", "dek": "...", "sections":
[{"heading": "...", "paragraphs": ["...", ...]}, ...]}``. ``--article-only``
re-reads it into an existing ``dashboard.json`` without fetching anything.

The weekly summary under it reads ``data/weekly/<Monday of the week>.json`` (same
shape as an article, written once a week) for every week on file, and the weekly
moves computed here from the daily history. Those are merged into
``data/weekly/moves.json``, so weeks older than the one-year history stay available.
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from . import config, digital_assets, sources
from .collect import today_kst
from .report import latest, load_snapshots, merged_news

BRIEF_DIR = config.DATA_DIR / "brief"
ARTICLE_DIR = config.DATA_DIR / "article"
WEEKLY_DIR = config.DATA_DIR / "weekly"
WEEKLY_MOVES_FILE = WEEKLY_DIR / "moves.json"
TECH_DIR = config.DATA_DIR / "tech"
GEO_DIR = config.DATA_DIR / "geo"
RE_DIR = config.DATA_DIR / "realestate"
DA_DIR = config.DATA_DIR / "digital"
DA_PARTS = ["schema", "brief", "kpis", "prices", "cells", "outlook", "library", "news"]
RE_PARTS = ["kpis", "regions", "prices", "types", "loans", "rules", "experts", "couple_loans", "couple_homes", "series", "news"]
DEFAULT_OUT = config.DATA_DIR / "dashboard.json"
HISTORY_DAYS = 370
HISTORY_KEYS = ["usdkrw", "jpykrw", "dxy", "wti", "brent", "gold", "tlt", "ief"]
UST_KEYS = {"3 Mo": "ust_3m", "1 Yr": "ust_1y", "2 Yr": "ust_2y", "5 Yr": "ust_5y", "10 Yr": "ust_10y", "30 Yr": "ust_30y"}
UST_LABELS = {"3 Mo": "미국채 3개월", "1 Yr": "미국채 1년", "2 Yr": "미국채 2년", "5 Yr": "미국채 5년",
              "10 Yr": "미국채 10년", "30 Yr": "미국채 30년"}
UST_YEARS = {"3 Mo": 0.25, "1 Yr": 1, "2 Yr": 2, "5 Yr": 5, "10 Yr": 10, "30 Yr": 30}
# weekly summary table: (history key, label, digits, value unit, change unit)
WEEKLY_ASSETS = [
    ("usdkrw", "USD/KRW", 1, "", "%"), ("jpykrw", "JPY/KRW (100엔)", 1, "", "%"),
    ("dxy", "달러인덱스", 2, "", "%"),
    ("ust_2y", "미국채 2년", 2, "%", "bp"), ("ust_10y", "미국채 10년", 2, "%", "bp"),
    ("wti", "WTI ($/bbl)", 2, "", "%"), ("brent", "브렌트 ($/bbl)", 2, "", "%"), ("gold", "금 ($/oz)", 1, "", "%"),
]
NEWS_PER_SECTION = 6
# snapshot keys refreshed together during the day (see backend.scheduler); meta shows <tier>_at
REFRESH_TIERS = {"markets": ["markets", "ust", "fed_funds_futures"], "news": ["news"],
                 "macro": ["policy_rates", "us_macro", "oecd"]}


def _refreshed(snaps: list, keys: list) -> str | None:
    """When the data of these snapshot keys was last fetched (older snapshots: their generated_at)."""
    for snap in snaps:
        if any(snap.get(k) for k in keys):
            stamps = [(snap.get("refreshed_at") or {}).get(k) for k in keys]
            return max((s for s in stamps if s), default=snap.get("generated_at"))
    return None


def r(value, digits=2):
    return None if value is None else round(value, digits)


def kpi_rows(markets: dict, ust: dict | None) -> list:
    rows = []
    for key, m in markets.items():
        chg = m.get("total_return_pct") or m["chg_pct"]
        rows.append({
            "key": key, "label": m["label"], "section": m["section"],
            "value": r(m["last"], m["digits"]), "digits": m["digits"], "unit": "", "chg_unit": "%",
            "as_of": m["last_date"],
            **{f"chg_{k}": r(m["chg_pct"].get(k) if k in ("1d", "1w", "1m") else chg.get(k)) for k in ("1d", "1w", "1m", "ytd", "1y", "5y")},
        })
    if ust:
        for tenor, t in ust["tenors"].items():
            rows.append({
                "key": UST_KEYS[tenor], "label": UST_LABELS[tenor], "section": "ust",
                "value": r(t["last"]), "digits": 2, "unit": "%", "chg_unit": "bp", "as_of": ust["last_date"],
                **{f"chg_{k}": r(t["chg_bp"].get(k), 0) for k in ("1d", "1w", "1m", "ytd", "1y", "5y")},
            })
        for name, s in ust["spreads"].items():
            rows.append({
                "key": "spread_" + name.lower().replace("-", "_"), "label": f"스프레드 {name}", "section": "ust_spread",
                "value": r(s["last_bp"], 0), "digits": 0, "unit": "bp", "chg_unit": "bp", "as_of": ust["last_date"],
                **{f"chg_{k}": r(s["chg_bp"].get(k), 0) for k in ("1d", "1w", "1m", "ytd", "1y", "5y")},
            })
    return rows


def macro_rows(us: dict, oecd: dict) -> list:
    kr, us_o = oecd.get("KOR", {}), oecd.get("USA", {})

    def row(section, indicator, unit, us_item, kr_item, digits=2):
        us_item, kr_item = us_item or {}, kr_item or {}
        return {
            "section": section, "indicator": indicator, "unit": unit, "digits": digits,
            "us_value": r(us_item.get("value"), digits), "us_period": us_item.get("period"), "us_prev": r(us_item.get("prev"), digits),
            "kr_value": r(kr_item.get("value"), digits), "kr_period": kr_item.get("period"), "kr_prev": r(kr_item.get("prev"), digits),
        }

    return [
        row("price", "CPI (YoY)", "%", us.get("cpi_yoy"), kr.get("cpi_yoy")),
        row("price", "Core CPI (YoY)", "%", us.get("core_cpi_yoy"), kr.get("core_cpi_yoy")),
        row("price", "PPI (YoY)", "%", us.get("ppi_yoy"), None),
        row("price", "CPI (MoM, 계절조정)", "%", us.get("cpi_mom"), None),
        row("price", "Core CPI (MoM, 계절조정)", "%", us.get("core_cpi_mom"), None),
        row("employment", "실업률", "%", us.get("unemployment_rate"), kr.get("unemployment_rate"), 1),
        row("employment", "고용률 (15~64세)", "%", us_o.get("employment_rate_15_64"), kr.get("employment_rate_15_64"), 1),
        row("employment", "비농업 고용 증감 (천명)", "", us.get("payrolls_change_k"), None, 0),
        row("employment", "시간당 평균임금 (YoY)", "%", us.get("avg_hourly_earnings_yoy"), None),
        row("rates", "콜금리 (월평균)", "%", us_o.get("call_rate"), kr.get("call_rate")),
        row("rates", "3개월 금리 (월평균)", "%", us_o.get("interbank_3m"), kr.get("interbank_3m")),
        row("rates", "국채 10년 (월평균)", "%", us_o.get("gov_bond_10y"), kr.get("gov_bond_10y")),
    ]


def history_rows(day: date) -> list:
    """One year of daily closes per chart series: [{date, key, value}]."""
    start = (day - timedelta(days=HISTORY_DAYS)).isoformat()
    rows = []
    for key in HISTORY_KEYS:
        spec = config.YAHOO[key]
        field = "adjclose" if spec["kind"] == "total_return" else "close"
        try:
            series = sources.yahoo_history(spec["symbol"], rng="2y", scale=spec.get("scale", 1))[field]
        except Exception:
            continue
        rows += [{"date": d, "key": key, "value": r(v, spec["digits"])} for d, v in series if d >= start]
    for key, symbol, *_ in digital_assets.ASSETS:
        try:
            series = sources.yahoo_history(symbol, rng="2y")["close"]
        except Exception:
            continue
        rows += [{"date": d, "key": key, "value": r(v)} for d, v in series if d >= start]
    try:
        for tenor, series in sources.ust_series(day).items():
            rows += [{"date": d, "key": UST_KEYS[tenor], "value": v} for d, v in series if d >= start]
    except Exception:
        pass
    return rows


def realestate_rows(day: date) -> dict:
    """Newest real estate file (``python -m macro_pipeline.realestate``) as datasets re_article, re_kpis, ..."""
    files = sorted((p for p in RE_DIR.glob("*.json") if p.stem <= day.isoformat()), reverse=True) if RE_DIR.exists() else []
    if not files:
        return {f"re_{part}": [] for part in ["article", *RE_PARTS]}
    feed = json.loads(files[0].read_text(encoding="utf-8"))
    meta = {"fetched_at": feed.get("fetched_at"), "stale_days": (day - date.fromisoformat(files[0].stem)).days}
    return {"re_article": _article_to_rows(feed["article"], feed.get("curated_at")) if feed.get("article") else [],
            **{f"re_{part}": feed.get(part) or [] for part in RE_PARTS},
            "re_news": [{**row, **meta} for row in feed.get("news") or []]}


def digital_rows(day: date) -> dict:
    """Newest digital asset file (``python -m macro_pipeline.digital_assets``) as datasets da_schema, da_brief, ..."""
    files = sorted((p for p in DA_DIR.glob("*.json") if p.stem <= day.isoformat()), reverse=True) if DA_DIR.exists() else []
    feed = json.loads(files[0].read_text(encoding="utf-8")) if files else {}
    meta = {"fetched_at": feed.get("fetched_at"), "stale_days": (day - date.fromisoformat(files[0].stem)).days} if files else {}
    return {**{f"da_{part}": feed.get(part) or [] for part in DA_PARTS},
            "da_news": [{**row, **meta} for row in feed.get("news") or []]}


def brief_rows(day: date) -> list:
    """Latest news brief within the last 3 days, as [{id, section, text, as_of}]."""
    for i in range(3):
        d = day - timedelta(days=i)
        path = BRIEF_DIR / f"{d.isoformat()}.json"
        if not path.exists():
            continue
        brief = json.loads(path.read_text(encoding="utf-8"))
        rows = []
        for section in ["top", *config.SECTION_TITLES]:
            lines = brief.get(section) or []
            if isinstance(lines, str):
                lines = [lines]
            rows += [{"id": f"{section}-{n}", "section": section, "text": text, "as_of": d.isoformat()}
                     for n, text in enumerate(lines, 1)]
        return rows
    return []


def _article_to_rows(art: dict, as_of: str | None) -> list:
    rows = [{"id": "title", "kind": "title", "text": art["title"], "as_of": as_of}]
    if art.get("dek"):
        rows.append({"id": "dek", "kind": "dek", "text": art["dek"], "as_of": as_of})
    for s, sec in enumerate(art.get("sections", []), 1):
        if sec.get("heading"):
            rows.append({"id": f"s{s}", "kind": "h2", "text": sec["heading"], "as_of": as_of})
        paras = sec.get("paragraphs") or []
        if isinstance(paras, str):
            paras = [p for p in paras.split("\n\n") if p.strip()]
        rows += [{"id": f"s{s}-p{n}", "kind": "p", "text": text, "as_of": as_of} for n, text in enumerate(paras, 1)]
    return rows


def article_rows(day: date) -> list:
    """Latest narrative article within the last 3 days, as ordered rows [{id, kind, text, as_of}].

    kind is title, dek, h2 or p; rows keep the reading order.
    """
    for i in range(3):
        d = day - timedelta(days=i)
        path = ARTICLE_DIR / f"{d.isoformat()}.json"
        if not path.exists():
            continue
        return _article_to_rows(json.loads(path.read_text(encoding="utf-8")), d.isoformat())
    return []


def last_full_week(day: date) -> date:
    """Monday of the last completed Monday-Sunday week before ``day``."""
    return day - timedelta(days=day.weekday() + 7)


def weekly_rows(day: date) -> list:
    """Every weekly summary up to the last completed week, newest first: article rows plus ``week`` (its Monday)."""
    rows = []
    for path in sorted(WEEKLY_DIR.glob("*-*-*.json"), reverse=True) if WEEKLY_DIR.exists() else []:
        if path.stem > last_full_week(day).isoformat():
            continue
        art = json.loads(path.read_text(encoding="utf-8"))
        rows += [{**row, "id": f"{path.stem}/{row['id']}", "week": path.stem} for row in _article_to_rows(art, path.stem)]
    return rows


def compute_weekly_moves(history: list, day: date) -> list:
    """Change of each asset per completed week: last close of the week against the last close before it."""
    series = {}
    for row in history:
        if row["value"] is not None:
            series.setdefault(row["key"], []).append((row["date"], row["value"]))
    rows = []
    for key, label, digits, unit, chg_unit in WEEKLY_ASSETS:
        points = sorted(series.get(key, []))
        monday = last_full_week(day)
        while points and monday.isoformat() > points[0][0]:
            start, end = monday.isoformat(), (monday + timedelta(days=6)).isoformat()
            # a base older than a week means the series has a gap, not a weekly change
            before = [p for p in points if (monday - timedelta(days=7)).isoformat() <= p[0] < start]
            within = [p for p in points if start <= p[0] <= end]
            if before and within:
                (base_date, base), (last_date, last) = before[-1], within[-1]
                chg = (last - base) * 100 if chg_unit == "bp" else (last / base - 1) * 100
                rows.append({"id": f"{start}/{key}", "week": start, "week_end": end, "key": key, "label": label,
                             "digits": digits, "unit": unit, "chg_unit": chg_unit, "base": base, "base_date": base_date,
                             "last": last, "last_date": last_date, "chg": r(chg, 0 if chg_unit == "bp" else 2)})
            monday -= timedelta(days=7)
    return rows


def weekly_move_rows(history: list, day: date) -> list:
    """Weekly moves on file updated with those computable from ``history``, newest week first."""
    saved = json.loads(WEEKLY_MOVES_FILE.read_text(encoding="utf-8")) if WEEKLY_MOVES_FILE.exists() else []
    merged = {row["id"]: row for row in saved}
    merged.update({row["id"]: row for row in compute_weekly_moves(history, day)})
    order = {asset[0]: n for n, asset in enumerate(WEEKLY_ASSETS)}
    rows = sorted(merged.values(), key=lambda row: order.get(row["key"], len(order)))
    rows.sort(key=lambda row: row["week"], reverse=True)
    if rows != saved:
        WEEKLY_DIR.mkdir(parents=True, exist_ok=True)
        tmp = WEEKLY_MOVES_FILE.with_suffix(".json.tmp")
        tmp.write_text("[\n" + ",\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n]\n", encoding="utf-8")
        os.replace(tmp, WEEKLY_MOVES_FILE)
    return [row for row in rows if row["week"] <= last_full_week(day).isoformat()]


def _latest_feed(folder, day: date, with_file: bool = False):
    """Newest non-empty news file on or before ``day`` (any age, so a tab is never blank):
    (schema, news rows). Each row carries as_of, fetched_at, source and stale_days."""
    files = sorted((p for p in folder.glob("*.json") if p.stem <= day.isoformat()), reverse=True) if folder.exists() else []
    schema = []
    for path in files:
        try:
            feed = json.loads(path.read_text(encoding="utf-8"))
            stale = (day - date.fromisoformat(feed.get("as_of") or path.stem)).days
        except (ValueError, OSError):
            continue
        schema = schema or feed.get("schema", [])
        if feed.get("news"):
            meta = {"as_of": feed.get("as_of"), "fetched_at": feed.get("fetched_at"),
                    "source": feed.get("source"), "stale_days": stale}
            out = (feed.get("schema") or schema, [{**row, **meta} for row in feed["news"]])
            return (*out, feed) if with_file else out
    return (schema, [], {}) if with_file else (schema, [])


def _takeaway_rows(feed: dict, group: str) -> list:
    """``feed["takeaways"]`` ({card_id: [bullets]}) as rows {id: "<card>-<n>", <group>, n, text, as_of}, 3 per card."""
    rows = []
    for card, lines in (feed.get("takeaways") or {}).items():
        if isinstance(lines, str):
            lines = [lines]
        rows += [{"id": f"{card}-{n}", group: card, "n": n, "text": text, "as_of": feed.get("as_of")}
                 for n, text in enumerate([l for l in lines if l and l.strip()][:3], 1)]
    return rows


def tech_rows(day: date) -> tuple[list, list, list]:
    """Latest TechCrunch trends file (``python -m macro_pipeline.tech_news``): (schema, news, takeaways)."""
    schema, news, feed = _latest_feed(TECH_DIR, day, with_file=True)
    return schema, news, _takeaway_rows(feed, "domain")


def geo_rows(day: date) -> tuple[list, list, list]:
    """Latest geopolitics file (``python -m macro_pipeline.geopolitics``): (schema, news, takeaways)."""
    schema, news, feed = _latest_feed(GEO_DIR, day, with_file=True)
    return schema, news, _takeaway_rows(feed, "region")


def build(day: date, history: list | None = None) -> dict:
    snaps = load_snapshots(day)
    if not snaps:
        raise SystemExit("no daily snapshots - run `python -m macro_pipeline.collect` first")
    markets = latest(snaps, "markets") or {}
    ust = latest(snaps, "ust")
    policy = latest(snaps, "policy_rates") or {}
    futures = latest(snaps, "fed_funds_futures") or []
    base = (policy.get("US") or {}).get("rate")

    news = []
    for section, label in config.SECTION_TITLES.items():
        for n, item in enumerate(merged_news(snaps[:2], section, day)[:NEWS_PER_SECTION], 1):
            news.append({
                "id": f"{section}-{n}", "section": section, "section_label": label,
                "title": item["title"].rstrip(" |"), "source": item["source"], "link": item["link"],
                "published": item.get("published"), "lang": item.get("lang"),
            })

    curve = []
    if ust:
        for tenor, t in ust["tenors"].items():
            chg = t["chg_bp"]
            curve.append({
                "tenor": tenor.replace(" Mo", "M").replace(" Yr", "Y"), "years": UST_YEARS[tenor], "yield": r(t["last"]),
                "yield_1w": r(t["last"] - chg["1w"] / 100) if chg.get("1w") is not None else None,
                "yield_1m": r(t["last"] - chg["1m"] / 100) if chg.get("1m") is not None else None,
            })

    return {
        "meta": [{
            "as_of": snaps[0]["as_of"], "generated_at": datetime.now(ZoneInfo(config.TIMEZONE)).isoformat(timespec="seconds"),
            "snapshots": len(snaps), "errors": "; ".join(e.split(":")[0] for e in snaps[0].get("errors", [])),
            **{f"{tier}_at": _refreshed(snaps, keys) for tier, keys in REFRESH_TIERS.items()},
        }],
        "kpis": kpi_rows(markets, ust),
        "macro": macro_rows(latest(snaps, "us_macro") or {}, latest(snaps, "oecd") or {}),
        "policy": [
            {"area": area, "label": label, "rate": p["rate"], "last_change": p.get("last_change"),
             "prev_rate": p.get("prev_rate"), "as_of": p["as_of"]}
            for area, label in (("US", "미국 (FF 목표 중간값)"), ("KR", "한국 (기준금리)")) if (p := policy.get(area))
        ],
        "futures": [
            {"contract": f["contract"], "implied": f["implied_rate"], "implied_1w": f.get("implied_rate_1w_ago"),
             "vs_policy_bp": r((f["implied_rate"] - base) * 100, 0) if base is not None else None}
            for f in futures
        ],
        "curve": curve,
        "history": history if history is not None else history_rows(day),
        "news": news,
        "brief": brief_rows(day),
        "article": article_rows(day),
        "weekly": weekly_rows(day),
        **dict(zip(("tech_schema", "tech_news", "tech_takeaways"), tech_rows(day))),
        **dict(zip(("geo_schema", "geo_news", "geo_takeaways"), geo_rows(day))),
        **realestate_rows(day),
        **digital_rows(day),
    }


def run(day: date, out=DEFAULT_OUT, article_only: bool = False, reuse_history: bool = False) -> tuple:
    """Write the dashboard file; ``article_only`` refreshes article/tech keys of an existing file
    without any network access. Returns (path, data)."""
    if article_only:
        with open(out, encoding="utf-8") as fh:
            data = json.load(fh)
        data["article"] = article_rows(day)
        data["brief"] = brief_rows(day)
        data["weekly"] = weekly_rows(day)
        data["weekly_moves"] = weekly_move_rows(data.get("history") or [], day)
        data["tech_schema"], data["tech_news"], data["tech_takeaways"] = tech_rows(day)
        data["geo_schema"], data["geo_news"], data["geo_takeaways"] = geo_rows(day)
        data.update(realestate_rows(day))
        data.update(digital_rows(day))
    else:
        history = None
        if reuse_history and os.path.exists(out):  # light rebuild: keep charts, re-read snapshots
            with open(out, encoding="utf-8") as fh:
                history = json.load(fh).get("history") or None
        data = build(day, history)
        if not data["history"] and os.path.exists(out):
            # history is fetched live; if that failed (offline, no cache) keep yesterday's charts
            with open(out, encoding="utf-8") as fh:
                data["history"] = json.load(fh).get("history", [])
            data["meta"][0]["errors"] = "; ".join(filter(None, [data["meta"][0]["errors"], "history(이전 값 유지)"]))
        data["weekly_moves"] = weekly_move_rows(data["history"], day)
    tmp = f"{out}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, out)
    return out, data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", help="date (KST), default today")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--article-only", action="store_true",
                        help="only refresh the article, weekly, brief, tech, geo, real estate and digital asset keys of an existing output file (no network)")
    args = parser.parse_args()
    day = date.fromisoformat(args.date) if args.date else today_kst()
    _, data = run(day, args.out, args.article_only)
    print(f"wrote {args.out}: " + ", ".join(f"{k}={len(v)}" for k, v in data.items()))


if __name__ == "__main__":
    main()
