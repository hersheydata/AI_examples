"""Build the data file behind the daily dashboard.

    python -m macro_pipeline.dashboard_export [--date YYYY-MM-DD] [--out path]

Reads the latest daily snapshots (falling back to an older one per source when
today's fetch failed), adds one year of daily history for the charts, and the
news brief from ``data/brief/<date>.json`` when present. Writes one JSON file
whose top-level keys are the dashboard's datasets, each a list of flat rows.

The brief file is written by whoever runs the daily job (it is a reading of
the headlines, not data): ``{"top": ["...", ...], "price": ["..."], ...}``.
"""

from __future__ import annotations

import argparse
import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from . import config, sources
from .collect import today_kst
from .report import latest, load_snapshots, merged_news

BRIEF_DIR = config.ROOT / "data" / "brief"
DEFAULT_OUT = config.ROOT / "data" / "dashboard.json"
HISTORY_DAYS = 370
HISTORY_KEYS = ["usdkrw", "dxy", "wti", "brent", "gold", "tlt", "ief"]
UST_KEYS = {"3 Mo": "ust_3m", "1 Yr": "ust_1y", "2 Yr": "ust_2y", "5 Yr": "ust_5y", "10 Yr": "ust_10y", "30 Yr": "ust_30y"}
UST_LABELS = {"3 Mo": "미국채 3개월", "1 Yr": "미국채 1년", "2 Yr": "미국채 2년", "5 Yr": "미국채 5년",
              "10 Yr": "미국채 10년", "30 Yr": "미국채 30년"}
UST_YEARS = {"3 Mo": 0.25, "1 Yr": 1, "2 Yr": 2, "5 Yr": 5, "10 Yr": 10, "30 Yr": 30}
NEWS_PER_SECTION = 6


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
            series = sources.yahoo_history(spec["symbol"], rng="2y")[field]
        except Exception:
            continue
        rows += [{"date": d, "key": key, "value": r(v, spec["digits"])} for d, v in series if d >= start]
    try:
        for tenor, series in sources.ust_series(day).items():
            rows += [{"date": d, "key": UST_KEYS[tenor], "value": v} for d, v in series if d >= start]
    except Exception:
        pass
    return rows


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


def build(day: date) -> dict:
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
        "history": history_rows(day),
        "news": news,
        "brief": brief_rows(day),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", help="date (KST), default today")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()
    day = date.fromisoformat(args.date) if args.date else today_kst()
    data = build(day)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {args.out}: " + ", ".join(f"{k}={len(v)}" for k, v in data.items()))


if __name__ == "__main__":
    main()
