"""Major geopolitical / international-relations issues: a MECE region schema and the
most-covered stories of the last days per region.

    python -m macro_pipeline.geopolitics [--date YYYY-MM-DD] [--days 3]

Writes ``data/geo/<date>.json``: ``{"as_of", "source", "errors", "schema": [...], "news": [...]}``.

Schema (MECE)
-------------
Issues are split by *theatre* (where the relationship or conflict sits), which is the
only axis that partitions the news: 8 regions, each story in exactly one. Cross-cutting
themes (trade/tariffs, energy, military, sanctions) are *lenses*: tags on a story, each
mapped to the dashboard section whose prices it moves (``market``).

A story that matches several regions goes to the first of ``ASSIGN_ORDER`` (specific
bilateral theatres first, the catch-all "글로벌·기타" last).

"Major" = most covered: within a region, a headline scores one point for every other
headline of that region sharing at least two keywords with it (several outlets on the
same event); ties go to the newer story. Only the top headline of each event is shown.

Source: Google News RSS (no key), Korean and English editions, cached by ``net``.

Key takeaways: the file has ``"takeaways": {region_id: ["...", "...", "..."]}``, three
Korean bullets per region card, filled after collection by the daily job from that region's
headlines only (no outside facts). Empty until written; the dashboard then hides the list.
"""

from __future__ import annotations

import argparse
import json
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

from . import config, takeaways
from .collect import today_kst
from .sources import _get
KST = ZoneInfo(config.TIMEZONE)

GEO_DIR = config.DATA_DIR / "geo"
PER_REGION = 4

# id, Korean name, English name, scope, [(query, edition)], match words (title must contain one)
REGIONS = [
    ("us_china", "미·중 관계", "US-China", "미·중 무역·기술 통제, 대만해협, 양국 정상·고위급 외교",
     [("미중 OR 미·중 OR 대만해협 OR 수출통제 중국", "kr"), ("US China trade OR Taiwan Strait OR chip export controls", "us")],
     ["미중", "미·중", "대만", "taiwan", "중국", "china", "beijing", "xi", "시진핑"]),
    ("korea", "한반도", "Korean Peninsula", "북한 도발·비핵화, 남북 관계, 한국 외교·안보",
     [("북한 OR 북핵 OR 남북 OR 한미동맹 OR 한국 외교", "kr"), ("North Korea OR South Korea diplomacy", "us")],
     ["북한", "북핵", "남북", "김정은", "한미", "한일", "한중", "외교부", "north korea", "pyongyang", "seoul", "south korea"]),
    ("russia_ukraine", "러시아·우크라이나", "Russia-Ukraine", "전쟁 전황, 휴전·평화 협상, 대러 제재",
     [("우크라이나 OR 러시아 휴전 OR 푸틴 OR 젤렌스키", "kr"), ("Ukraine Russia war OR ceasefire OR Putin Zelensky", "us")],
     ["우크라", "러시아", "푸틴", "젤렌스키", "ukrain", "russia", "putin", "zelensky", "kremlin", "kyiv"]),
    ("middle_east", "중동", "Middle East", "이스라엘·가자·레바논, 이란 핵·제재, 홍해·호르무즈, 걸프 산유국 정치",
     [("중동 OR 이스라엘 OR 이란 OR 가자 OR 홍해 OR 사우디", "kr"), ("Israel OR Iran OR Gaza OR Red Sea OR Saudi", "us")],
     ["중동", "이스라엘", "이란", "가자", "하마스", "헤즈볼라", "홍해", "후티", "사우디", "호르무즈",
      "israel", "iran", "gaza", "hamas", "hezbollah", "houthi", "red sea", "saudi", "hormuz", "tehran"]),
    ("indo_pacific", "일본·인도태평양", "Japan & Indo-Pacific", "일본 정치·외교, 남중국해, 인도·동남아·호주",
     [("일본 총리 OR 남중국해 OR 인도태평양 OR 인도 모디 OR 아세안", "kr"), ("Japan OR South China Sea OR India OR ASEAN", "us")],
     ["일본", "日", "도쿄", "남중국해", "인도", "모디", "아세안", "필리핀", "베트남", "호주",
      "japan", "tokyo", "south china sea", "india", "modi", "asean", "philippines", "vietnam", "australia"]),
    ("europe", "유럽·NATO", "Europe & NATO", "EU 정치·통합, NATO·유럽 안보, 영국·독일·프랑스 정세",
     [("EU 집행위 OR 나토 OR 유럽연합 OR 독일 총리 OR 프랑스 대통령", "kr"), ("EU OR NATO OR European Commission OR Germany OR France", "us")],
     ["eu", "유럽", "나토", "nato", "독일", "프랑스", "영국", "europe", "brussels", "germany", "france", "britain", "uk "]),
    ("americas", "미주", "Americas", "미국의 대외정책(다른 지역에 안 묶이는 것), 캐나다·멕시코·중남미",
     [("트럼프 외교 OR 백악관 대외정책 OR 멕시코 OR 캐나다 OR 베네수엘라", "kr"), ("White House foreign policy OR Mexico OR Canada OR Venezuela", "us")],
     ["트럼프", "백악관", "미국", "멕시코", "캐나다", "베네수엘라", "브라질", "trump", "white house", "mexico", "canada",
      "venezuela", "brazil", "latin america"]),
    ("global", "글로벌·기타", "Global & Other", "UN·G7·G20 등 다자 외교, 아프리카, 위 지역에 속하지 않는 이슈",
     [("유엔 OR G20 OR G7 OR 아프리카 정세", "kr"), ("United Nations OR G20 OR G7 OR Africa", "us")],
     []),  # catch-all: takes whatever its own queries return
]
ASSIGN_ORDER = ["us_china", "korea", "russia_ukraine", "middle_east", "indo_pacific", "europe", "americas", "global"]

# id, Korean name, English name, scope, dashboard section it moves, keywords
LENSES = [
    ("trade", "통상·관세", "Trade & tariffs", "관세·수출통제·공급망 협상", "fx",
     ["관세", "무역", "수출통제", "통상", "공급망", "tariff", "trade", "export control", "supply chain"]),
    ("energy", "에너지·자원", "Energy & resources", "원유·가스 공급, 해상 운송로, 핵심광물", "oil",
     ["원유", "유가", "석유", "가스", "lng", "opec", "호르무즈", "홍해", "광물", "희토류", "oil", "crude", "gas", "rare earth", "shipping"]),
    ("military", "군사·안보", "Military & security", "무력 충돌·미사일·군사훈련·동맹", "gold",
     ["공습", "미사일", "전쟁", "교전", "군사", "훈련", "드론", "핵", "strike", "missile", "war", "military", "drone", "nuclear", "attack"]),
    ("sanctions", "제재·금융", "Sanctions & finance", "경제 제재, 자산 동결, 국제 결제", "rates",
     ["제재", "동결", "sanction", "frozen", "asset freeze", "swift"]),
]
MARKET_LABEL = {"fx": "환율", "oil": "유가", "gold": "금", "rates": "금리"}

_EDITIONS = {
    "kr": {"hl": "ko", "gl": "KR", "ceid": "KR:ko"},
    "us": {"hl": "en-US", "gl": "US", "ceid": "US:en"},
}
_STOP = {"the", "and", "for", "with", "from", "says", "after", "over", "amid", "into", "that", "this", "will", "about",
         "있다", "했다", "한다", "위해", "대해", "관련", "속보", "종합", "단독"}


def _parse_feed(xml: bytes, lang: str) -> list:
    items = []
    for node in ET.fromstring(xml).iter("item"):
        title = (node.findtext("title") or "").strip()
        source = (node.findtext("source") or "").strip()
        if source and title.endswith(f" - {source}"):
            title = title[: -len(source) - 3]
        try:
            published = parsedate_to_datetime(node.findtext("pubDate")).astimezone(timezone.utc)
        except Exception:
            published = None
        items.append({"title": title, "source": source, "link": (node.findtext("link") or "").strip(),
                      "published": published, "lang": lang})
    return items


def _key(title: str) -> str:
    return re.sub(r"\W+", "", title).lower()


def _words(title: str) -> set:
    return {w for w in re.findall(r"\w{2,}", title.lower()) if w not in _STOP}


def _matches(title: str, words: list) -> bool:
    t = f" {title.lower()} "
    return any(w in t for w in words)


def fetch(days: int = 3) -> tuple[dict, list]:
    """Headlines per region before de-duplication: ({region: [item]}, errors)."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    per_region, errors = {}, []
    for reg_id, _, _, _, queries, _ in REGIONS:
        items = []
        for query, edition in queries:
            params = {"q": f"{query} when:{days}d", **_EDITIONS[edition]}
            try:
                items += _parse_feed(_get("https://news.google.com/rss/search", params=params).content, edition)
            except Exception as exc:
                errors.append(f"google news {reg_id}/{edition}: {type(exc).__name__}")
        per_region[reg_id] = [i for i in items if i["title"] and (i["published"] is None or i["published"] >= since)]
    return per_region, errors


def _coverage(items: list, ignore: set = frozenset()) -> list:
    """Sort by how many other headlines of the region cover the same event, then newest.

    ``ignore``: words that say nothing about the event, such as the name of the region itself."""
    words = [_words(i["title"]) - ignore for i in items]
    scored = []
    for n, item in enumerate(items):
        score = sum(1 for m, w in enumerate(words) if m != n and len(words[n] & w) >= 2)
        scored.append((score, item["published"] or datetime.min.replace(tzinfo=timezone.utc), item, score))
    scored.sort(key=lambda s: (s[0], s[1]), reverse=True)
    return [{**item, "coverage": score} for *_, item, score in scored]


def assign(per_region: dict) -> list:
    """One region per story (ASSIGN_ORDER + title keywords), top PER_REGION by coverage, flat rows."""
    words_of = {r[0]: r[5] for r in REGIONS}
    owner = {}
    for reg_id in ASSIGN_ORDER:
        for item in per_region.get(reg_id, []):
            k = _key(item["title"])
            if k in owner:
                continue
            # a story found by another region's query but naming this region more specifically stays here
            claim = next((r for r in ASSIGN_ORDER if words_of[r] and _matches(item["title"], words_of[r])), reg_id)
            owner[k] = claim
    pools = {reg_id: [] for reg_id in ASSIGN_ORDER}
    seen = set()
    for reg_id in ASSIGN_ORDER:
        for item in per_region.get(reg_id, []):
            k = _key(item["title"])
            if k in seen:
                continue
            seen.add(k)
            pools[owner[k]].append(item)
    rows = []
    for reg_id, *_ in REGIONS:
        picked = []
        for item in _coverage(pools[reg_id]):  # one headline per event: skip later headlines on a picked event
            if any(len(_words(item["title"]) & _words(p["title"])) >= 2 for p in picked):
                continue
            picked.append(item)
            if len(picked) >= PER_REGION:
                break
        for rank, item in enumerate(picked, 1):
            lenses = [l[0] for l in LENSES if _matches(item["title"], l[5])]
            markets = sorted({MARKET_LABEL[l[4]] for l in LENSES if l[0] in lenses})
            rows.append({
                "id": f"{reg_id}-{rank}", "region": reg_id, "rank": rank, "title": item["title"],
                "source": item["source"], "link": item["link"], "lang": item["lang"],
                "published": item["published"].date().isoformat() if item["published"] else None,
                "coverage": item["coverage"], "lenses": ", ".join(lenses) or None, "markets": ", ".join(markets) or None,
            })
    return rows


def schema_rows() -> list:
    rows = [{"id": r[0], "type": "region", "order": n, "name_ko": r[1], "name_en": r[2], "scope": r[3], "market": None}
            for n, r in enumerate(REGIONS, 1)]
    rows += [{"id": l[0], "type": "lens", "order": n, "name_ko": l[1], "name_en": l[2], "scope": l[3],
              "market": MARKET_LABEL[l[4]]} for n, l in enumerate(LENSES, 1)]
    return rows


def run(day: date, days: int = 3) -> tuple:
    """Write ``data/geo/<day>.json``; returns (path, data)."""
    per_region, errors = fetch(days)
    out = {"as_of": day.isoformat(), "fetched_at": datetime.now(KST).isoformat(timespec="seconds"), "source": f"Google News RSS (한국어·영어판, 최근 {days}일)", "errors": errors,
           "schema": schema_rows(), "news": assign(per_region)}
    GEO_DIR.mkdir(parents=True, exist_ok=True)
    path = GEO_DIR / f"{day.isoformat()}.json"
    # takeaways: {region_id: [3 Korean bullets]}, written afterwards by whoever runs the daily job
    # (a reading of the headlines, like data/brief). A same-day re-fetch keeps them for cards whose stories did not change.
    out["takeaways"] = takeaways.kept(path, out["news"], "region")  # only cards whose headlines are unchanged
    if not out["news"] and path.exists():
        # every feed failed (e.g. offline with an empty cache): keep the good file
        raise RuntimeError("no stories fetched; kept existing file. " + "; ".join(errors[:3]))
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return path, out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", help="date (KST), default today")
    parser.add_argument("--days", type=int, default=3, help="look-back window in days")
    args = parser.parse_args()
    day = date.fromisoformat(args.date) if args.date else today_kst()
    try:
        path, out = run(day, args.days)
    except RuntimeError as exc:
        raise SystemExit(str(exc))
    print(f"wrote {path}: {len(out['news'])} stories")
    for err in out["errors"]:
        print(f"  WARN {err}")


if __name__ == "__main__":
    main()
