"""Weekly document step (run on Mondays).

    python -m macro_pipeline.report [--date YYYY-MM-DD] [--commentary file.json]

Reads the daily snapshots of the last 7 days and writes one document in two
formats under ``macro_pipeline/reports/weekly/``:

* ``<date>.md``   - archive copy
* ``<date>.html`` - same content, for upload as a Google Doc

``--commentary`` takes a JSON object with optional keys ``summary``, ``price``,
``employment``, ``fx``, ``rates``, ``oil``, ``gold``, ``calendar``. Each value
is text: blank-line separated paragraphs, lines starting with "- " are
bullets; ``**bold**`` and ``[text](url)`` are supported.
"""

from __future__ import annotations

import argparse
import html
import json
import re
from datetime import date, datetime, timedelta, timezone

from . import config
from .collect import today_kst

SOURCES_NOTE = [
    "시장 가격(환율·달러인덱스·ETF·원유·금·연방기금선물): Yahoo Finance 일별 종가",
    "미국 국채 수익률: U.S. Treasury Daily Par Yield Curve",
    "미국 CPI·PPI·고용: BLS Public Data API",
    "한국 CPI·근원 CPI·실업률·고용률·시장금리(월평균): OECD Data Explorer (공식 발표 대비 2~4주 시차 가능)",
    "정책금리: BIS Central Bank Policy Rates",
    "헤드라인: Google News RSS",
]


# --- snapshot loading --------------------------------------------------------

def load_snapshots(day: date) -> list:
    snaps = []
    for i in range(0, 8):
        path = config.DAILY_DIR / f"{(day - timedelta(days=i)).isoformat()}.json"
        if path.exists():
            snaps.append(json.loads(path.read_text(encoding="utf-8")))
    return snaps  # newest first


def latest(snaps: list, key: str):
    for snap in snaps:
        if snap.get(key):
            return snap[key]
    return None


def merged_news(snaps: list, section: str, day: date) -> list:
    cutoff = datetime.combine(day - timedelta(days=8), datetime.min.time(), tzinfo=timezone.utc).isoformat()
    seen, items = set(), []
    for snap in snaps:
        for item in ((snap.get("news") or {}).get(section) or []):
            norm = re.sub(r"\W+", "", item["title"]).lower()
            if norm in seen or (item.get("published") or "9") < cutoff:
                continue
            seen.add(norm)
            items.append(item)
    items.sort(key=lambda x: x.get("published") or "", reverse=True)
    return items[: config.NEWS_PER_SECTION_IN_REPORT]


# --- formatting --------------------------------------------------------------

def num(value, digits=2, suffix=""):
    return "n/a" if value is None else f"{value:,.{digits}f}{suffix}"


def signed(value, digits=2, suffix="%"):
    return "n/a" if value is None else f"{value:+,.{digits}f}{suffix}"


def stat(item, digits=2, suffix="%"):
    """'2.82% (2026-10, 전월 2.88%)' for a monthly indicator dict."""
    if not item:
        return "n/a"
    value = num(item.get("value"), digits, suffix)
    prev = item.get("prev")
    tail = f", 직전 {num(prev, digits, suffix)}" if prev is not None else ""
    est = ", 추정치" if item.get("estimated") else ""
    return f"{value} ({item.get('period', '?')}{tail}{est})"


def md_date(iso: str) -> str:
    return iso[5:].replace("-", "/")


# --- document model ----------------------------------------------------------

class Doc:
    def __init__(self):
        self.blocks = []

    def h(self, level, text):
        self.blocks.append(("h", level, text))

    def p(self, text):
        self.blocks.append(("p", text))

    def ul(self, items):
        if items:
            self.blocks.append(("ul", list(items)))

    def table(self, header, rows):
        if rows:
            self.blocks.append(("table", list(header), [list(map(str, r)) for r in rows]))

    def text(self, raw: str | None, placeholder="(코멘터리 미작성)"):
        """Free text: paragraphs + '- ' bullets."""
        if not raw or not raw.strip():
            self.p(f"_{placeholder}_")
            return
        bullets = []
        for chunk in raw.strip().splitlines():
            line = chunk.strip()
            if line.startswith("- "):
                bullets.append(line[2:])
                continue
            if bullets:
                self.ul(bullets)
                bullets = []
            if line:
                self.p(line)
        self.ul(bullets)

    # renderers
    def to_markdown(self) -> str:
        out = []
        for block in self.blocks:
            kind = block[0]
            if kind == "h":
                out.append(f"{'#' * block[1]} {block[2]}")
            elif kind == "p":
                out.append(block[1])
            elif kind == "ul":
                out.append("\n".join(f"- {item}" for item in block[1]))
            elif kind == "table":
                esc = lambda c: c.replace("|", "\\|")
                lines = ["| " + " | ".join(map(esc, block[1])) + " |",
                         "|" + "|".join(" --- " for _ in block[1]) + "|"]
                lines += ["| " + " | ".join(map(esc, row)) + " |" for row in block[2]]
                out.append("\n".join(lines))
        return "\n\n".join(out) + "\n"

    def to_html(self, title: str) -> str:
        def inline(text: str) -> str:
            text = html.escape(text, quote=False)
            text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', text)
            text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
            text = re.sub(r"(?<![\w*])_(.+?)_(?![\w*])", r"<i>\1</i>", text)
            return text

        cell = 'style="border:1px solid #999;padding:4px 8px;font-size:10pt"'
        out = [f"<html><head><meta charset='utf-8'><title>{html.escape(title)}</title></head><body>"]
        for block in self.blocks:
            kind = block[0]
            if kind == "h":
                out.append(f"<h{block[1]}>{inline(block[2])}</h{block[1]}>")
            elif kind == "p":
                out.append(f"<p>{inline(block[1])}</p>")
            elif kind == "ul":
                out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in block[1]) + "</ul>")
            elif kind == "table":
                rows = ["<tr>" + "".join(f"<th {cell} bgcolor='#eeeeee'>{inline(c)}</th>" for c in block[1]) + "</tr>"]
                rows += ["<tr>" + "".join(f"<td {cell}>{inline(c)}</td>" for c in row) + "</tr>" for row in block[2]]
                out.append("<table style='border-collapse:collapse'>" + "".join(rows) + "</table>")
        out.append("</body></html>")
        return "\n".join(out)


# --- section builders --------------------------------------------------------

CHG_COLS = [("1d", "1D"), ("1w", "1W"), ("1m", "1M"), ("ytd", "YTD"), ("1y", "1Y")]


def market_rows(markets: dict, section: str):
    rows = []
    for item in markets.values():
        if item["section"] != section:
            continue
        chg = item["chg_pct"]
        rows.append([item["label"], num(item["last"], item["digits"]), md_date(item["last_date"])]
                    + [signed(chg.get(k)) for k, _ in CHG_COLS])
    return ["자산", "종가", "기준일"] + [label for _, label in CHG_COLS], rows


def trajectory(doc: Doc, items: list):
    """Daily closes of the last sessions, one row per asset."""
    items = [i for i in items if i and i.get("recent")]
    if not items:
        return
    days = sorted({d for i in items for d, _ in i["recent"]})[-5:]
    rows = []
    for i in items:
        values = dict(i["recent"])
        rows.append([i["label"]] + [num(values.get(d), i["digits"]) if d in values else "-" for d in days])
    doc.table(["일별 종가"] + [md_date(d) for d in days], rows)


def headlines(doc: Doc, snaps: list, section: str, day: date):
    items = merged_news(snaps, section, day)
    if not items:
        return
    doc.h(4, "주간 헤드라인")
    doc.ul(
        f"[{i['title'].replace('[', '(').replace(']', ')').rstrip(' |')}]({i['link']}) — {i['source']}" + (f" ({md_date(i['published'][:10])})" if i.get("published") else "")
        for i in items
    )


def build(day: date, snaps: list, commentary: dict) -> Doc:
    markets = latest(snaps, "markets") or {}
    ust = latest(snaps, "ust")
    futures = latest(snaps, "fed_funds_futures") or []
    policy = latest(snaps, "policy_rates") or {}
    us = latest(snaps, "us_macro") or {}
    oecd = latest(snaps, "oecd") or {}
    kr, us_oecd = oecd.get("KOR", {}), oecd.get("USA", {})

    week_start, week_end = day - timedelta(days=7), day - timedelta(days=1)
    doc = Doc()
    doc.h(1, f"Weekly Macro Tracker ({week_start:%y.%m.%d} ~ {week_end:%y.%m.%d})")
    doc.p(f"**{day.isoformat()} ({'월화수목금토일'[day.weekday()]}) 발행** · I. Major Macro Assets Breakdown (US, Korea) · "
          f"일별 수집 스냅샷 {len(snaps)}건 반영")

    # 0. glance
    doc.h(2, "0. This Week at a Glance")
    doc.text(commentary.get("summary"))
    rows = []
    for key in ("usdkrw", "dxy", "wti", "gold"):
        if key in markets:
            m = markets[key]
            rows.append([m["label"], num(m["last"], m["digits"]), signed(m["chg_pct"].get("1w")), signed(m["chg_pct"].get("ytd"))])
    if ust:
        for tenor in ("1 Yr", "10 Yr"):
            t = ust["tenors"][tenor]
            rows.append([f"미국채 {tenor.replace(' Yr', '년')}물 수익률", num(t["last"], 2, "%"),
                         signed(t["chg_bp"].get("1w"), 0, "bp"), signed(t["chg_bp"].get("ytd"), 0, "bp")])
    for area, label in (("US", "미국 기준금리 (FF 목표 중간값)"), ("KR", "한국 기준금리")):
        if area in policy:
            rows.append([label, num(policy[area]["rate"], 3 if area == "US" else 2, "%"), "-", "-"])
    doc.table(["지표", "최신", "1W", "YTD"], rows)

    # Price level
    doc.h(2, "1. Price Level")
    doc.table(
        ["", "미국", "한국"],
        [
            ["**CPI** (YoY)", stat(us.get("cpi_yoy")), stat(kr.get("cpi_yoy"))],
            ["**Core CPI** (YoY)", stat(us.get("core_cpi_yoy")), stat(kr.get("core_cpi_yoy"))],
            ["**PPI** (YoY)", stat(us.get("ppi_yoy")), "API 미제공 — 코멘터리 참조"],
        ],
    )
    doc.table(
        ["미국 MoM (계절조정)", "최신", "직전"],
        [[label, f"{num((us.get(k) or {}).get('value'), 2, '%')} ({(us.get(k) or {}).get('period', '?')})",
          num((us.get(k) or {}).get("prev"), 2, "%")]
         for k, label in (("cpi_mom", "CPI"), ("core_cpi_mom", "Core CPI"), ("ppi_mom", "PPI Final Demand"))]
        if us else [],
    )
    if us and (us.get("cpi_yoy") or {}).get("value") is None:
        doc.p("_미국 CPI YoY가 n/a인 경우: 전년 동월 지수가 BLS에서 발표되지 않아(예: 2025년 10월 셧다운) 산출 불가._")
    doc.text(commentary.get("price"))
    headlines(doc, snaps, "price", day)

    # Employment
    doc.h(2, "2. Employment")
    payroll = us.get("payrolls_change_k")
    doc.table(
        ["", "미국", "한국"],
        [
            ["실업률", stat(us.get("unemployment_rate"), 1), stat(kr.get("unemployment_rate"), 1)],
            ["고용률 (15~64세)", stat(us_oecd.get("employment_rate_15_64"), 1), stat(kr.get("employment_rate_15_64"), 1)],
            ["비농업 고용 증감 (천명)", stat(payroll, 0, "") if payroll else "n/a", "-"],
            ["시간당 평균임금 (YoY)", stat(us.get("avg_hourly_earnings_yoy")), "-"],
        ],
    )
    doc.text(commentary.get("employment"))
    headlines(doc, snaps, "employment", day)

    # FX
    doc.h(2, "3. Exchange Rate")
    doc.table(*market_rows(markets, "fx"))
    trajectory(doc, [m for m in markets.values() if m["section"] == "fx"])
    doc.text(commentary.get("fx"))
    headlines(doc, snaps, "fx", day)

    # Rates
    doc.h(2, "4. Interest Rate")
    doc.h(3, "정책금리")
    rows = []
    for area, label in (("US", "미국 (FED, 목표범위 중간값)"), ("KR", "한국 (금통위)")):
        if area in policy:
            p = policy[area]
            rows.append([label, num(p["rate"], 3 if area == "US" else 2, "%"),
                         f"{p['last_change']} ({num(p['prev_rate'], 3 if area == 'US' else 2, '%')} →)" if p.get("last_change") else "-",
                         p["as_of"]])
    doc.table(["", "현재", "최근 변경", "데이터 기준일"], rows)

    if futures:
        doc.h(3, "연방기금선물 내재금리 (CME FedWatch 대용)")
        base = policy.get("US", {}).get("rate")
        doc.table(
            ["계약월", "내재 평균 FF금리", "1주 전", "주간 변화", "현 기준금리 대비"],
            [[f["contract"], num(f["implied_rate"], 3, "%"), num(f.get("implied_rate_1w_ago"), 3, "%"),
              signed((f["implied_rate"] - f["implied_rate_1w_ago"]) * 100 if f.get("implied_rate_1w_ago") else None, 1, "bp"),
              signed((f["implied_rate"] - base) * 100 if base is not None else None, 0, "bp")]
             for f in futures],
        )
        doc.p("_내재금리 = 100 − 30일 연방기금선물 가격. 현 기준금리 대비 +25bp ≈ 해당 월까지 1회 인상, −25bp ≈ 1회 인하가 가격에 반영된 수준._")

    if ust:
        doc.h(3, f"미국 국채 수익률 (기준일 {ust['last_date']})")
        doc.table(
            ["만기", "수익률", "1D", "1W", "1M", "YTD", "1Y"],
            [[tenor, num(t["last"], 2, "%")] + [signed(t["chg_bp"].get(k), 0, "bp") for k, _ in CHG_COLS]
             for tenor, t in ust["tenors"].items()]
            + [[f"스프레드 {name}", num(s["last_bp"], 0, "bp")] + [signed(s["chg_bp"].get(k), 0, "bp") for k, _ in CHG_COLS]
               for name, s in ust["spreads"].items()],
        )
        trajectory(doc, [{"label": f"미국채 {t}", "digits": 2, "recent": ust["tenors"][t]["recent"]} for t in ("1 Yr", "10 Yr")])

    doc.h(3, "한국 시장금리 (월평균, OECD)")
    doc.table(
        ["", "한국", "미국"],
        [[label, stat(kr.get(k)), stat(us_oecd.get(k))]
         for k, label in (("call_rate", "콜금리 (익일물)"), ("interbank_3m", "3개월 (CD/은행간)"), ("gov_bond_10y", "국채 10년물"))]
        if oecd else [],
    )

    etf = [m for m in markets.values() if m["section"] == "bond_etf"]
    if etf:
        doc.h(3, "채권형 ETF (배당 재투자 총수익 기준)")
        doc.table(
            ["ETF", "종가", "1W", "YTD", "1Y", "5Y", "5년 전 $10,000 투자 시"],
            [[m["label"], num(m["last"], 2)]
             + [signed(m["total_return_pct"].get(k)) for k in ("1w", "ytd", "1y", "5y")]
             + [num(10000 * (1 + m["total_return_pct"]["5y"] / 100), 0, "") if m["total_return_pct"].get("5y") is not None else "n/a"]
             for m in etf],
        )
    doc.text(commentary.get("rates"))
    headlines(doc, snaps, "rates", day)

    # Oil
    doc.h(2, "5. Oil")
    header, rows = market_rows(markets, "oil")
    doc.table(header + ["5Y"], [r + [signed(m["chg_pct"].get("5y"))] for r, m in
                                 zip(rows, [m for m in markets.values() if m["section"] == "oil"])])
    trajectory(doc, [m for m in markets.values() if m["section"] == "oil"])
    doc.text(commentary.get("oil"))
    headlines(doc, snaps, "oil", day)

    # Gold
    doc.h(2, "6. Gold")
    header, rows = market_rows(markets, "gold")
    doc.table(header + ["5Y"], [r + [signed(m["chg_pct"].get("5y"))] for r, m in
                                 zip(rows, [m for m in markets.values() if m["section"] == "gold"])])
    trajectory(doc, [m for m in markets.values() if m["section"] == "gold"])
    rebase = []
    for key in config.REBASE_KEYS:
        m = markets.get(key)
        if not m:
            continue
        chg = m.get("total_return_pct") or m["chg_pct"]
        rebase.append([m["label"]] + [num(100 * (1 + chg[k] / 100), 1, "") if chg.get(k) is not None else "n/a"
                                      for k in ("ytd", "1y", "5y")])
    if rebase:
        doc.h(3, "Rebase 100 비교: 금 vs 미국 채권 vs 달러인덱스")
        doc.table(["자산", "연초=100", "1년 전=100", "5년 전=100"], rebase)
    doc.text(commentary.get("gold"))
    headlines(doc, snaps, "gold", day)

    # Calendar + notes
    doc.h(2, "7. 이번 주 주요 일정")
    doc.text(commentary.get("calendar"), "(일정 미작성)")

    doc.h(2, "Data Notes")
    doc.ul(SOURCES_NOTE)
    errors = sorted({e for s in snaps[:1] for e in s.get("errors", [])})
    if errors:
        doc.p("**최근 수집 오류**")
        doc.ul(errors)
    return doc


def run(day: date, commentary: dict | None = None) -> tuple:
    """Write ``reports/weekly/<day>.md`` and ``.html``; returns (title, md_path, html_path)."""
    snaps = load_snapshots(day)
    if not snaps:
        raise RuntimeError("no daily snapshots in the last 7 days - run `python -m macro_pipeline.collect` first")
    doc = build(day, snaps, commentary or {})
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    title = f"Weekly Macro Tracker_{day:%y%m%d}"
    md_path = config.REPORT_DIR / f"{day.isoformat()}.md"
    html_path = config.REPORT_DIR / f"{day.isoformat()}.html"
    md_path.write_text(doc.to_markdown(), encoding="utf-8")
    html_path.write_text(doc.to_html(title), encoding="utf-8")
    return title, md_path, html_path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", help="report date (KST), default today")
    parser.add_argument("--commentary", help="JSON file with commentary per section")
    args = parser.parse_args()

    day = date.fromisoformat(args.date) if args.date else today_kst()
    commentary = {}
    if args.commentary:
        with open(args.commentary, encoding="utf-8") as fh:
            commentary = json.load(fh)
    try:
        title, md_path, html_path = run(day, commentary)
    except RuntimeError as exc:
        raise SystemExit(str(exc))
    print(f"title: {title}\nwrote {md_path}\nwrote {html_path}")


if __name__ == "__main__":
    main()
