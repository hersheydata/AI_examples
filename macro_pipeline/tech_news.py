"""TechCrunch technology trends: a MECE domain schema and ~3 trending stories per domain.

    python -m macro_pipeline.tech_news [--date YYYY-MM-DD] [--days 7]

Writes ``data/tech/<date>.json``: ``{"as_of", "source", "schema": [...], "news": [...]}``.

Schema (MECE)
-------------
TechCrunch's "Topics" menu mixes three different axes: technology domains (AI,
Space, ...), companies (Google, Meta, TikTok, ...) and business events
(Startups, Venture, Fundraising, Layoffs) plus a policy lens. Only the first
axis is a partition of technology, so the schema uses it alone: 13 domains that
together cover every TechCrunch technology topic, each topic in exactly one
domain. Companies, business events and policy are kept as *lenses*: tags on a
story, never a bucket of their own.

Each story belongs to exactly one domain. TechCrunch tags many stories with
several topics (AI above all), so a story is placed in the first domain of
``ASSIGN_ORDER`` whose feed lists it: specific domains first, AI last, so the AI
bucket holds stories about AI itself rather than AI used in another industry.

"Trending" here means the newest stories in each domain's TechCrunch feeds
within ``--days`` (TechCrunch publishes no per-topic popularity ranking).

Sources: TechCrunch's own RSS feeds (``techcrunch.com/<topic>/feed/``). Where
that host is not reachable, Google News RSS restricted to ``site:techcrunch.com``
with the domain's keywords is used instead (classification is then by keyword).
"""

from __future__ import annotations

import argparse
import json
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

from . import config
from .collect import today_kst
from .sources import _get
KST = ZoneInfo(config.TIMEZONE)

TECH_DIR = config.DATA_DIR / "tech"
PER_DOMAIN = 3

# id, Korean name, English name, scope (what belongs here), TechCrunch topics, Google News fallback keywords
DOMAINS = [
    ("ai", "인공지능", "AI", "AI 모델·에이전트·AI 기업과 AI 규제. 다른 산업에 AI를 쓴 이야기는 그 산업으로 분류",
     ["category/artificial-intelligence"], '"AI" OR "OpenAI" OR "Anthropic" OR "LLM" OR "agent"'),
    ("enterprise", "엔터프라이즈 SW·클라우드", "Enterprise & Cloud", "기업용 소프트웨어, 개발 도구, 클라우드·데이터센터 인프라",
     ["category/enterprise", "tag/cloud-computing"], '"enterprise" OR "cloud" OR "SaaS" OR "data center"'),
    ("security", "보안·프라이버시", "Security & Privacy", "해킹·유출·취약점, 개인정보와 감시",
     ["category/security", "category/privacy"], '"breach" OR "hackers" OR "vulnerability" OR "privacy"'),
    ("consumer", "컨슈머 앱·소셜", "Apps & Social", "모바일·웹 앱, 소셜 네트워크, 크리에이터 플랫폼",
     ["category/apps", "category/social"], '"app" OR "social network" OR "Instagram" OR "TikTok" OR "Reddit"'),
    ("media", "미디어·게임", "Media & Gaming", "음악·영상·출판 등 콘텐츠 산업과 게임",
     ["category/media-entertainment", "category/gaming"], '"streaming" OR "gaming" OR "Spotify" OR "Netflix" OR "video game"'),
    ("hardware", "반도체·하드웨어·기기", "Hardware & Devices", "반도체, 스마트폰·웨어러블 등 기기, 가전",
     ["category/hardware", "category/gadgets"], '"chip" OR "iPhone" OR "gadget" OR "wearable" OR "semiconductor"'),
    ("robotics", "로보틱스", "Robotics", "산업·서비스·휴머노이드 로봇과 로봇용 AI",
     ["category/robotics"], '"robot" OR "robotics" OR "humanoid"'),
    ("mobility", "모빌리티·EV", "Transportation & EVs", "전기차, 자율주행, 승차 공유·배달·드론 물류",
     ["category/transportation", "tag/evs"], '"EV" OR "Tesla" OR "autonomous" OR "Uber" OR "Waymo"'),
    ("space", "우주", "Space", "발사체, 위성, 우주 인프라",
     ["category/space"], '"SpaceX" OR "rocket" OR "satellite" OR "Blue Origin"'),
    ("climate", "기후·에너지", "Climate & Energy", "에너지 생산·저장(배터리·핵융합·지열), 탄소 감축 기술",
     ["category/climate"], '"climate" OR "battery" OR "fusion" OR "solar" OR "geothermal"'),
    ("health", "바이오·헬스케어", "Biotech & Health", "바이오테크, 디지털 헬스, 의료 기기",
     ["category/biotech-health"], '"biotech" OR "health" OR "drug" OR "medical"'),
    ("fintech", "핀테크·크립토", "Fintech & Crypto", "결제·은행·투자 서비스와 가상자산",
     ["category/fintech", "category/cryptocurrency"], '"fintech" OR "crypto" OR "bitcoin" OR "payments" OR "stablecoin"'),
    ("commerce", "커머스", "Commerce", "전자상거래, 리테일, 음식 배달·마켓플레이스",
     ["category/commerce"], '"e-commerce" OR "retail" OR "Amazon" OR "Shopify" OR "DoorDash"'),
]
# specific domains first, AI last (see module doc)
ASSIGN_ORDER = ["robotics", "space", "mobility", "climate", "health", "fintech", "commerce",
                "security", "hardware", "media", "consumer", "enterprise", "ai"]

# lenses: TechCrunch topics that are not technology domains, kept as tags on a story
LENSES = [
    ("business", "비즈니스 이벤트", "Business events", "투자·창업·감원 등 기업 활동. 어느 기술 분야에서든 일어남",
     ["Startups", "Venture", "Fundraising", "Layoffs"]),
    ("company", "기업", "Companies", "빅테크 개별 기업. 한 기업이 여러 기술 분야에 걸침",
     ["Amazon", "Google", "Meta", "Microsoft", "Instagram", "TikTok", "Apple", "Nvidia", "OpenAI", "Anthropic"]),
    ("policy", "정책·규제", "Government & Policy", "정부·법원·규제. 대상 기술의 분야로 분류하고 정책은 태그로 표시",
     ["Government & Policy", "Policy"]),
]
LENS_WORDS = {word.lower(): lens for lens, *_, words in LENSES for word in words}


def _parse_feed(xml: bytes) -> list:
    root = ET.fromstring(xml)
    items = []
    for node in root.iter("item"):
        title = (node.findtext("title") or "").strip()
        source = (node.findtext("source") or "").strip()
        if source and title.endswith(f" - {source}"):
            title = title[: -len(source) - 3]
        try:
            published = parsedate_to_datetime(node.findtext("pubDate")).astimezone(timezone.utc)
        except Exception:
            published = None
        items.append({
            "title": title,
            "link": (node.findtext("link") or "").strip(),
            "published": published,
            "categories": [(c.text or "").strip() for c in node.findall("category") if c.text],
        })
    return items


def _key(title: str) -> str:
    return re.sub(r"\W+", "", title).lower()


def fetch(days: int = 7) -> tuple[dict, str, list]:
    """Stories per domain before de-duplication: ({domain: [item]}, source label, errors)."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    per_domain, errors, used_google = {}, [], False
    for dom_id, *_, topics, keywords in DOMAINS:
        items = []
        for topic in topics:
            try:
                items += _parse_feed(_get(f"https://techcrunch.com/{topic}/feed/").content)
            except Exception as exc:
                errors.append(f"techcrunch {topic}: {type(exc).__name__}")
        if not items:  # host blocked or feed down: fall back to Google News, TechCrunch only
            used_google = True
            params = {"q": f"site:techcrunch.com ({keywords}) when:{days}d", "hl": "en-US", "gl": "US", "ceid": "US:en"}
            try:
                items = _parse_feed(_get("https://news.google.com/rss/search", params=params).content)
            except Exception as exc:
                errors.append(f"google news {dom_id}: {type(exc).__name__}")
        items = [i for i in items if i["title"] and (i["published"] is None or i["published"] >= since)]
        items.sort(key=lambda i: i["published"] or since, reverse=True)
        per_domain[dom_id] = items
    source = "TechCrunch RSS" + (" (일부 Google News site:techcrunch.com 대체)" if used_google else "")
    return per_domain, source, errors


def assign(per_domain: dict) -> list:
    """One domain per story (ASSIGN_ORDER), newest PER_DOMAIN per domain, as flat rows."""
    owner = {}
    for dom_id in ASSIGN_ORDER:
        for item in per_domain.get(dom_id, []):
            owner.setdefault(_key(item["title"]), dom_id)
    rows = []
    for dom_id, *_ in DOMAINS:
        picked, seen = [], set()
        for item in per_domain.get(dom_id, []):
            k = _key(item["title"])
            if owner.get(k) != dom_id or k in seen:
                continue
            seen.add(k)
            picked.append(item)
            if len(picked) >= PER_DOMAIN:
                break
        for rank, item in enumerate(picked, 1):
            lenses = sorted({LENS_WORDS[c.lower()] for c in item["categories"] if c.lower() in LENS_WORDS})
            rows.append({
                "id": f"{dom_id}-{rank}", "domain": dom_id, "rank": rank, "title": item["title"], "title_ko": None,
                "link": item["link"], "published": item["published"].date().isoformat() if item["published"] else None,
                "lenses": ", ".join(lenses) or None,
            })
    return rows


def schema_rows() -> list:
    rows = [{"id": d[0], "type": "domain", "order": n, "name_ko": d[1], "name_en": d[2], "scope": d[3],
             "tc_topics": ", ".join(t.split("/")[-1] for t in d[4])} for n, d in enumerate(DOMAINS, 1)]
    rows += [{"id": l[0], "type": "lens", "order": n, "name_ko": l[1], "name_en": l[2], "scope": l[3],
              "tc_topics": ", ".join(l[4])} for n, l in enumerate(LENSES, 1)]
    return rows


def run(day: date, days: int = 7) -> tuple:
    """Write ``data/tech/<day>.json``; returns (path, data)."""
    per_domain, source, errors = fetch(days)
    out = {"as_of": day.isoformat(), "fetched_at": datetime.now(KST).isoformat(timespec="seconds"), "source": source, "errors": errors,
           "schema": schema_rows(), "news": assign(per_domain)}
    TECH_DIR.mkdir(parents=True, exist_ok=True)
    path = TECH_DIR / f"{day.isoformat()}.json"
    # takeaways: {domain_id: [3 Korean bullets]}, written afterwards by the daily job from that
    # domain's stories only (like title_ko). A same-day re-fetch keeps them.
    out["takeaways"] = {}
    if path.exists():
        try:
            out["takeaways"] = json.loads(path.read_text(encoding="utf-8")).get("takeaways") or {}
        except (ValueError, OSError):
            pass
    if not out["news"] and path.exists():
        # every feed failed (e.g. offline with an empty cache): keep the good file
        raise RuntimeError("no stories fetched; kept existing file. " + "; ".join(errors[:3]))
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return path, out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--date", help="date (KST), default today")
    parser.add_argument("--days", type=int, default=7, help="look-back window in days")
    args = parser.parse_args()
    day = date.fromisoformat(args.date) if args.date else today_kst()
    try:
        path, out = run(day, args.days)
    except RuntimeError as exc:
        raise SystemExit(str(exc))
    print(f"wrote {path}: {len(out['news'])} stories from {out['source']}")
    for err in out["errors"]:
        print(f"  WARN {err}")


if __name__ == "__main__":
    main()
