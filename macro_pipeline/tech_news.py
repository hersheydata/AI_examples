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
that host is not reachable (the scheduled environment blocks it), Google News RSS
is used instead:

1. one ``site:techcrunch.com <term> when:<days>d`` query per search term of each domain;
2. for a domain still short of ``PER_DOMAIN`` stories, the same terms without the
   site filter, kept only from ``TECH_OUTLETS`` (major tech/business outlets), with
   the look-back widened to ``FALLBACK_DAYS``.

Google News does not honour the query's keywords strictly (a domain query can
return unrelated TechCrunch pages), so fallback stories are classified by their
*title* against ``TITLE_WORDS`` (same order: specific domains first, AI last), not
by the query that found them. Non-article pages ("Latest News", "Page 3 of 20")
are dropped. Each row keeps its ``outlet`` so the card shows non-TechCrunch sources.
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

TECH_DIR = config.DATA_DIR / "tech"
PER_DOMAIN = 3
FALLBACK_DAYS = 14

# Google News fallback: search terms per domain (one query each)
SEARCH_TERMS = {
    "ai": ["OpenAI", "Anthropic", "AI model", "AI agent"],
    "enterprise": ["enterprise software", "cloud computing", "SaaS", "data center"],
    "security": ["hackers", "data breach", "vulnerability", "privacy"],
    "consumer": ["app", "social media", "Instagram", "TikTok"],
    "media": ["streaming", "video game", "Netflix", "Spotify"],
    "hardware": ["chip", "semiconductor", "iPhone", "smartphone"],
    "robotics": ["robot", "robotics", "humanoid"],
    "mobility": ["robotaxi", "electric vehicle", "Tesla", "Waymo"],
    "space": ["SpaceX", "rocket launch", "satellite", "space startup"],
    "climate": ["battery", "fusion", "solar", "nuclear power"],
    "health": ["biotech", "health startup", "drug", "medical device"],
    "fintech": ["fintech", "crypto", "stablecoin", "payments"],
    "commerce": ["e-commerce", "retail", "Amazon", "Shopify"],
}
# title words that place a fallback story in a domain (regex, case-insensitive, word starts)
TITLE_WORDS = {
    "robotics": r"robot(?!axi)|humanoid|figure ai|boston dynamics",
    "space": r"spacex|rocket|satellite|orbit|nasa|blue origin|starlink|lunar|moon|space station|astronaut|launch vehicle",
    "mobility": r"tesla|waymo|robotaxi|\bev\b|\bevs\b|electric vehicle|autonomous|self-driving|uber|lyft|rivian|zoox|scooter|drone deliver|vay\b|cars?\b|automaker",
    "climate": r"climate|battery|batteries|fusion|solar|geothermal|nuclear|carbon|energy|grid|wind power|hydrogen",
    "health": r"health|biotech|drug|medical|clinic|patient|fda|hospital|therapy|genom|pharma",
    "fintech": r"fintech|crypto|bitcoin|ethereum|stablecoin|payment|bank|neobank|stripe|coinbase|robinhood|lending",
    "commerce": r"e-commerce|ecommerce|retail|shopify|amazon|doordash|instacart|marketplace|shopping|temu|shein",
    "security": r"hack|breach|vulnerab|ransomware|malware|spyware|privacy|surveillance|cyber|exploit|phishing|leak",
    "hardware": r"chip|semiconductor|nvidia|\bamd\b|intel|tsmc|iphone|ipad|pixel|smartphone|gadget|wearable|laptop|headphone|e-reader|reader\b|device|export control",
    "media": r"stream|netflix|spotify|disney|youtube|music|game|gaming|xbox|playstation|nintendo|film|movie|podcast|hollywood",
    "consumer": r"\bapps?\b|social|instagram|tiktok|threads|bluesky|reddit|snapchat|whatsapp|dating|creator|siri|ios\b|android",
    "enterprise": r"enterprise|cloud|saas|data cent|developer|database|software|salesforce|workday|oracle|aws\b|azure",
    "ai": r"\bai\b|openai|anthropic|chatgpt|claude|gemini|llm|perplexity|mistral|xai\b|grok|model|agent|deepmind",
}
# outlets accepted when the fallback widens beyond TechCrunch (Google News <source> names)
TECH_OUTLETS = ["TechCrunch", "The Verge", "Ars Technica", "WIRED", "Wired", "Engadget", "Reuters", "Bloomberg",
                "CNBC", "VentureBeat", "ZDNET", "ZDNet", "Axios", "Financial Times", "The Wall Street Journal",
                "The Information", "Fierce Biotech", "STAT", "Electrek", "SpaceNews", "Space.com", "CoinDesk",
                "The Block", "The Robot Report", "IEEE Spectrum", "Canary Media", "MIT Technology Review",
                "9to5Mac", "9to5Google", "Tom's Hardware", "The Register", "BleepingComputer", "Fortune",
                "Business Insider", "Forbes", "GeekWire", "SiliconANGLE", "Semafor", "The New York Times"]
_OUTLETS = {o.lower() for o in TECH_OUTLETS}
_JUNK = re.compile(r"^(latest news|exclusive|news|home|techcrunch)$|page \d+ of \d+|^\d{4}\s*\|", re.I)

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
            "outlet": source or "TechCrunch",
        })
    return items


def _key(title: str) -> str:
    return re.sub(r"\W+", "", title).lower()


def _is_article(title: str) -> bool:
    return bool(title) and not _JUNK.search(title.strip()) and len(title.split()) >= 4


def classify(title: str):
    """Domain of a story by its title (ASSIGN_ORDER: specific first, AI last), or None."""
    for dom_id in ASSIGN_ORDER:
        if re.search(rf"\b(?:{TITLE_WORDS[dom_id]})", title, re.I):
            return dom_id
    return None


def _google(query: str, errors: list, label: str) -> list:
    params = {"q": query, "hl": "en-US", "gl": "US", "ceid": "US:en"}
    try:
        return _parse_feed(_get("https://news.google.com/rss/search", params=params).content)
    except Exception as exc:
        errors.append(f"google news {label}: {type(exc).__name__}")
        return []


def _fresh(items: list, since: datetime) -> list:
    items = [i for i in items if _is_article(i["title"]) and (i["published"] is None or i["published"] >= since)]
    return sorted(items, key=lambda i: i["published"] or since, reverse=True)


def fetch_google(days: int, errors: list) -> dict:
    """Fallback when techcrunch.com is unreachable: {domain: [item]} classified by title."""
    now = datetime.now(timezone.utc)
    since, wide = now - timedelta(days=days), now - timedelta(days=max(days, FALLBACK_DAYS))
    pool, seen = {d[0]: [] for d in DOMAINS}, set()

    def add(items: list, outlets_ok) -> None:
        for item in items:
            k = _key(item["title"])
            dom_id = classify(item["title"])
            if k in seen or dom_id is None or not outlets_ok(item["outlet"]):
                continue
            seen.add(k)
            pool[dom_id].append(item)

    for dom_id, terms in SEARCH_TERMS.items():  # 1. TechCrunch only
        for term in terms:
            add(_fresh(_google(f'site:techcrunch.com "{term}" when:{days}d', errors, f"tc {term}"), since),
                lambda o: True)
    for dom_id, terms in SEARCH_TERMS.items():  # 2. still short: other tech outlets, wider window
        for term in terms:
            if len(pool[dom_id]) >= PER_DOMAIN:
                break
            add(_fresh(_google(f'"{term}" when:{max(days, FALLBACK_DAYS)}d', errors, f"wide {term}"), wide),
                lambda o: o.lower() in _OUTLETS)
    # TechCrunch first, then newest
    return {d: sorted(v, key=lambda i: (i["outlet"] != "TechCrunch", -(i["published"] or wide).timestamp()))
            for d, v in pool.items()}


def fetch(days: int = 7) -> tuple[dict, str, list]:
    """Stories per domain before de-duplication: ({domain: [item]}, source label, errors)."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    per_domain, errors = {}, []
    for dom_id, *_, topics, _keywords in DOMAINS:
        items = []
        for topic in topics:
            try:
                items += _parse_feed(_get(f"https://techcrunch.com/{topic}/feed/").content)
            except Exception as exc:
                errors.append(f"techcrunch {topic}: {type(exc).__name__}")
        per_domain[dom_id] = _fresh(items, since)
    if any(per_domain.values()):
        return per_domain, "TechCrunch RSS", errors
    # host blocked or every feed down: Google News, classified by title
    google_errors = []
    per_domain = fetch_google(days, google_errors)
    errors = [f"techcrunch.com 접속 불가 ({len(errors)}개 피드)"] + google_errors[:10] if errors else google_errors[:10]
    return per_domain, "Google News (TechCrunch 우선, 부족한 분야는 주요 테크 매체·최근 14일)", errors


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
                "lenses": ", ".join(lenses) or None, "outlet": item.get("outlet") or "TechCrunch",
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
    # domain's stories only (like title_ko). A same-day re-fetch keeps them for cards whose stories did not change.
    out["takeaways"] = takeaways.kept(path, out["news"], "domain")  # only cards whose headlines are unchanged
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
