"""수도권 부동산 tab: housing (apartment, officetel, villa) and small commercial buildings.

    python -m macro_pipeline.realestate [--date YYYY-MM-DD] [--check]

Writes ``data/realestate/<date>.json``. The file has two kinds of content:

* Fetched here, no key: ``news`` (Google News RSS per topic, plus expert posts on small
  buildings) and ``series`` rows with key ``bis_*`` (BIS residential property prices).
  The Korea Real Estate Board weekly press release (PDF) fills ``chg`` in ``regions`` and
  the three weekly ``kpis``; when it can't be read, last week's figures stay with their date.
* Curated: everything else in ``CURATED``. The Korean statistics and loan rules have no keyless
  API, so whoever runs the daily job (Claude) looks them up and edits the file. ``run``
  carries them over from the newest earlier file, so each row keeps its own ``as_of``,
  ``source`` and ``link`` and an unchanged fact visibly ages instead of disappearing.

``--check`` validates the newest file (fields, sources, dates) without any network.

This repository is public: the file holds market facts only. A reader's own income, cash
or birth year is typed on the page and never written here.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import config
from .collect import today_kst
from .geopolitics import _coverage, _key, _matches, _parse_feed, _words
from .sources import _get

KST = ZoneInfo(config.TIMEZONE)
RE_DIR = config.DATA_DIR / "realestate"
CURATED = ["article", "kpis", "regions", "prices", "types", "loans", "rules", "experts", "couple_loans", "couple_homes"]
PER_TOPIC = 4
HOUSE_TYPES = {"apt", "officetel", "villa", "presale"}
LIMIT_BASES = {"dti60", "dsr40", "none"}

# id, label, Google News query, look-back days, words of which the title must contain one
TOPICS = [
    ("housing", "아파트 매매", "수도권 아파트값 OR 서울 아파트 매매 OR 고양 일산 아파트 OR 금천구 아파트", 7,
     ["아파트", "집값", "주택"]),
    ("officetel", "오피스텔·빌라", "오피스텔 매매 OR 빌라 매매 OR 연립다세대 서울", 14, ["오피스텔", "빌라", "연립", "다세대", "비아파트"]),
    ("rent", "전세·월세", "서울 전세 OR 수도권 전월세 OR 전셋값", 7, ["전세", "전셋", "월세", "전월세", "임대차"]),
    ("loan", "대출·정책", "주담대 OR 보금자리론 OR 디딤돌대출 OR 생애최초 대출 OR 토지거래허가구역", 7,
     ["대출", "주담대", "보금자리", "디딤돌", "생애최초", "허가구역", "토허", "규제지역", "코픽스", "청약"]),
    ("building", "꼬마빌딩·상업용", "꼬마빌딩 OR 상업업무용 빌딩 OR 상가 공실 서울", 14,
     ["빌딩", "상가", "상업용", "오피스 ", "건물주"]),
    # several queries, joined by "|": blogs and columns drown in news when searched together
    ("expert", "전문가 글", "이단단 꼬마빌딩|김용남 부동산 자산관리|꼬마빌딩 칼럼|상업용 부동산 칼럼", 120,
     ["꼬마빌딩", "빌딩", "상업용", "상가", "건물주"]),
]
# expert topic: columns and blog posts only, not news reports about buildings
_GENERIC = {"서울", "수도권", "아파트", "부동산", "전국", "내년", "올해"}  # shared by unrelated headlines
_EXPERT = re.compile(r"칼럼|기고|자산관리|건물주 되기|글로벌 부동산|돈 버는 방법|수익 결과 분석|가치 판정")

_ABROAD = re.compile(r"미주|라스베가스|뉴욕|일본|베트남")


def _same_event(a: str, b: str) -> bool:
    return len((_words(a) & _words(b)) - _GENERIC) >= 2


def fetch_news(errors: list) -> list:
    rows, seen = [], set()
    now = datetime.now(timezone.utc)
    for topic, label, query, days, words in TOPICS:
        items = []
        for q in query.split("|"):
            try:
                # "when:" drops brunch.co.kr posts, so expert queries rely on the date filter below
                params = {"q": q if topic == "expert" else f"{q} when:{days}d", "hl": "ko", "gl": "KR", "ceid": "KR:ko"}
                items += _parse_feed(_get("https://news.google.com/rss/search", params=params).content, "kr")
            except Exception as exc:
                errors.append(f"google news {topic}: {type(exc).__name__}")
        items = [i for i in items if _matches(i["title"], words) and i["published"] and i["published"] >= now - timedelta(days=days)]
        if topic == "expert":
            items = sorted((i for i in items if _EXPERT.search(i["title"]) and not _ABROAD.search(i["title"] + i["source"])),
                           key=lambda i: i["published"], reverse=True)
            blogs = [i for i in items if i["source"] == "브런치"][:2]  # 이단단 posts on brunch.co.kr; keep a seat for them
            ranked = blogs + [i for i in items if i not in blogs]
        else:
            ranked = _coverage(items)
        picked = []
        for item in ranked:
            if _key(item["title"]) in seen or any(_same_event(item["title"], p["title"]) for p in picked):
                continue
            seen.add(_key(item["title"]))
            picked.append(item)
            if len(picked) >= PER_TOPIC:
                break
        rows += [{"id": f"{topic}-{n}", "topic": topic, "topic_label": label, "rank": n, "title": i["title"],
                  "source": i["source"], "link": i["link"], "published": i["published"].astimezone(KST).date().isoformat()}
                 for n, i in enumerate(picked, 1)]
    return rows


def fetch_bis(errors: list) -> list:
    """Korea residential property prices, quarterly index 2010=100: nominal (N) and real (R)."""
    try:
        text = _get("https://stats.bis.org/api/v2/data/dataflow/BIS/WS_SPP/1.0/Q.KR.N+R.628",
                    params={"format": "csv", "lastNObservations": "40"}).text
    except Exception as exc:
        errors.append(f"bis house prices: {type(exc).__name__}")
        return []
    names = {"N": "bis_nominal", "R": "bis_real"}
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        year, quarter = r["TIME_PERIOD"].split("-Q")
        rows.append({"key": names[r["VALUE"]], "period": f"{year}-{int(quarter) * 3 - 2:02d}-01",
                     "value": round(float(r["OBS_VALUE"]), 1), "source": "BIS"})
    return sorted(rows, key=lambda r: (r["key"], r["period"]))


REB = "https://www.reb.or.kr/reb"
_REB_ROW = re.compile(r"^\s*([가-힣][가-힣 ]*?)\s*((?:(?:-?\d+\.\d+|-)\s+){7}-?\d+\.\d+)\s*$", re.M)
_REB_NAME = {"중구": "중", "덕양": "고양덕양", "일산동": "고양일산동", "일산서": "고양일산서", "분당": "성남분당",
             "영통": "수원영통", "기흥": "용인기흥", "수지": "용인수지", "동탄": "화성동탄"}


def parse_reb(text: str) -> dict:
    """{"sale"|"rent": {region: (last week, this week)}} from the text of the weekly release.

    The tables repeat for sale and rent. The last one (four metropolitan cities) is cut off:
    it reuses district names such as 강서 and 중.
    """
    text = text.split("주간 아파트 시도별 통계표", 1)[-1].split("4대광역시 통계표")[0]
    out = {"sale": {}, "rent": {}}
    parts = re.split(r"□ (매매|전세)가격지수 변동률", text)
    for kind, body in zip(parts[1::2], parts[2::2]):
        table = out["sale" if kind == "매매" else "rent"]
        for name, cells in _REB_ROW.findall(body):
            values = cells.split()
            if values[-2] != "-":
                # spacing differs from row to row ("서  울", "고 양  일 산 동")
                table.setdefault(name.replace(" ", ""), (float(values[-2]), float(values[-1])))
    return out


def fetch_reb(errors: list) -> dict:
    """Newest weekly apartment price release: {"as_of", "link", "sale", "rent"}, or {} on failure."""
    try:
        from pypdf import PdfReader

        post = re.search(r"nttSn=(\d+)\">\s*주간아파트가격동향\((\d{8})기준\)", _get(f"{REB}/main.do").text)
        link = f"{REB}/na/ntt/selectNttInfo.do?mi=9565&nttSn={post[1]}"
        key = re.search(r"\.pdf', '', '\d+', '([0-9a-f]{32})'", _get(link).text)[1]
        pdf = _get(f"{REB}/common/nttFileDownload.do", params={"fileKey": key}).content
        tables = parse_reb("\n".join(page.extract_text() for page in PdfReader(io.BytesIO(pdf)).pages))
        if "서울" not in tables["sale"] or "서울" not in tables["rent"]:
            raise ValueError("table not found")
        return {"as_of": datetime.strptime(post[2], "%Y%m%d").date().isoformat(), "link": link, **tables}
    except Exception as exc:
        errors.append(f"reb weekly: {type(exc).__name__}")
        return {}


def apply_reb(out: dict, reb: dict) -> None:
    source = {"source": "한국부동산원", "link": reb["link"], "as_of": reb["as_of"]}
    for r in out["regions"]:
        row = reb["sale"].get(_REB_NAME.get(r["name"], r["name"]))
        if row:
            r.update(chg=row[1], **source)
    weekly = {"seoul_w": ("sale", "서울"), "gg_w": ("sale", "경기"), "jeonse_w": ("rent", "서울")}
    for k in out["kpis"]:
        if k["id"] in weekly:
            table, name = weekly[k["id"]]
            before, now = reb[table][name]
            k.update(value=now, note=f"전주 {before:+.2f}%", **source)


def previous(day: date) -> dict:
    files = sorted((p for p in RE_DIR.glob("*.json") if p.stem <= day.isoformat()), reverse=True) if RE_DIR.exists() else []
    return json.loads(files[0].read_text(encoding="utf-8")) if files else {}


def carried(day: date, part: str):
    """The newest non-empty version of a curated part (a file written by older code may lack it)."""
    for path in sorted((p for p in RE_DIR.glob("*.json") if p.stem <= day.isoformat()), reverse=True):
        rows = json.loads(path.read_text(encoding="utf-8")).get(part)
        if rows:
            return rows
    return {} if part == "article" else []


def run(day: date) -> tuple:
    """Refresh news and BIS series, carry the curated parts over; returns (path, data)."""
    prev, errors = previous(day), []
    news, bis = fetch_news(errors), fetch_bis(errors)
    if not prev and not news:
        raise RuntimeError("no stories fetched and no earlier file. " + "; ".join(errors[:3]))
    old = prev.get("series", [])
    out = {
        "as_of": day.isoformat(), "fetched_at": datetime.now(KST).isoformat(timespec="seconds"),
        "curated_at": prev.get("curated_at"), "errors": errors,
        **{k: carried(day, k) for k in CURATED},
        "series": [r for r in old if not r["key"].startswith("bis_")] + (bis or [r for r in old if r["key"].startswith("bis_")]),
        "news": news or prev.get("news", []),
    }
    reb = fetch_reb(errors)
    if reb and reb["as_of"] <= day.isoformat():
        apply_reb(out, reb)
    if not news:  # keep the honest collection time of the stories we still show
        out["fetched_at"] = prev.get("fetched_at")
    RE_DIR.mkdir(parents=True, exist_ok=True)
    path = RE_DIR / f"{day.isoformat()}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return path, out


def check(data: dict) -> list:
    """Problems in the curated parts, as text lines (empty when fine)."""
    bad = []
    art = data.get("article") or {}
    if not art.get("title") or not art.get("sections"):
        bad.append("article: title and sections are required")
    for part in CURATED[1:]:
        rows, ids = data.get(part) or [], set()
        if not rows:
            bad.append(f"{part}: empty")
        for r in rows:
            where = f"{part}/{r.get('id')}"
            if not r.get("id") or r["id"] in ids:
                bad.append(f"{where}: missing or repeated id")
            ids.add(r.get("id"))
            if part == "regions" and r.get("chg") is None:
                continue  # a tile without a figure needs no source
            if not r.get("source") or not str(r.get("link", "")).startswith("http"):
                bad.append(f"{where}: source and http link are required")
            try:
                date.fromisoformat(r.get("as_of") or "")
            except ValueError:
                bad.append(f"{where}: as_of must be YYYY-MM-DD")
    regions = {r["id"] for r in data.get("regions") or []}
    for r in data.get("prices") or []:
        if r.get("type") not in HOUSE_TYPES or not isinstance(r.get("price"), (int, float)):
            bad.append(f"prices/{r.get('id')}: type and numeric price (만원) are required")
        if r.get("region") and r["region"] not in regions:
            bad.append(f"prices/{r.get('id')}: unknown region {r['region']}")
    for r in data.get("couple_homes") or []:
        if r.get("group") not in {"구입", "임대"}:
            bad.append(f"couple_homes/{r.get('id')}: group must be 구입 or 임대")
    for r in (data.get("loans") or []) + (data.get("couple_loans") or []):
        if r.get("limit_basis") not in LIMIT_BASES or set((r.get("house_types") or "").split(",")) - HOUSE_TYPES - {""}:
            bad.append(f"loans/{r.get('id')}: bad limit_basis or house_types")
    return bad


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", help="date (KST), default today")
    parser.add_argument("--check", action="store_true", help="validate the newest file only (no network)")
    args = parser.parse_args()
    day = date.fromisoformat(args.date) if args.date else today_kst()
    if args.check:
        out = previous(day)
    else:
        try:
            path, out = run(day)
        except RuntimeError as exc:
            raise SystemExit(str(exc))
        print(f"wrote {path}: {len(out['news'])} stories, curated {out['curated_at']}")
        for err in out["errors"]:
            print(f"  WARN {err}")
    problems = check(out)
    for p in problems:
        print(f"  CHECK {p}")
    if args.check:
        raise SystemExit(1 if problems else 0)


if __name__ == "__main__":
    main()
