"""Digital asset trends tab: Korea, the United States, Singapore and the rest of ASEAN.

    python -m macro_pipeline.digital_assets [--date YYYY-MM-DD] [--check]

Writes ``data/digital/<date>.json``.

Structure: two sectors, each a grid of country x theme
------------------------------------------------------
* ``SECTORS`` splits the whole tab: securities (``sec``: security tokens, investment products, exchanges)
  and payments (``pay``: stablecoins, CBDC and deposit tokens). Every theme, asset, KPI, brief point,
  outlook row and news story belongs to exactly one sector.
* ``COUNTRIES`` is the registry. Korea is ``home``; the United States and Singapore are ``core``; the five other
  large ASEAN markets are ``sea``; the remaining ASEAN members share one ``watch`` row, so the
  region is covered without gaps or overlaps. To add a country (or move one out of the watch
  row), add one entry here and its rows in ``cells`` and ``outlook``: the export, the API and
  the page read the registry and need no change.
* ``LENSES`` cut each sector the other way: regulation, business, market and technology, for the whole
  world and not only the listed countries. Each has sourced notes (``brief`` rows of kind ``lens``) and its own news.
* ``THEMES`` are the questions asked of every country, so the columns compare like with like.

Content
-------
* Fetched here, no key: ``prices`` (Yahoo Finance; ``dashboard_export`` adds the daily closes of the
  same ``ASSETS`` to the ``history`` dataset) and ``news`` (Google News RSS). A story belongs to one
  country and one sector and carries theme tags; a story that fits no theme is dropped. ``title_ko`` (Korean headline) is empty until Claude fills it.
* ``library`` is the reading list of each sector: reports by central banks, payment bodies and asset managers
  (kind ``report``: ``org``, ``title``, ``text`` = the conclusion, ``detail``, ``format``, ``basis`` = what the
  summary was written from, see ``BASIS``) and what the asset managers themselves run (kind ``biz``). It links to the publisher; the files stay out of this
  public repository. ``as_of`` is the publication date, YYYY-MM where the day is not known.
* Curated (``CURATED``): ``brief``, ``kpis``, ``cells``, ``outlook`` and ``library``. No keyless API reports the
  state of regulation, so whoever runs the daily job (Claude) looks it up and edits the file.
  ``run`` carries these over from the newest earlier file; every row keeps its own ``as_of``,
  ``source`` and ``link``, so an unchanged fact visibly ages.

``--check`` validates the newest file (complete grid, sources, dates) without any network.
"""

from __future__ import annotations

import argparse
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import config
from .collect import today_kst
from .geopolitics import _EDITIONS, _coverage, _key, _parse_feed, _words
from .sources import _get, changes, yahoo_history

KST = ZoneInfo(config.TIMEZONE)
DA_DIR = config.DATA_DIR / "digital"
CURATED = ["brief", "kpis", "cells", "outlook", "library"]
# what a library summary was written from
BASIS = {"full": "원문 확인", "excerpt": "검색 발췌", "press": "보도 기준"}
NEWS_DAYS = 14
PER_CARD = 3  # stories per country and sector
PER_LENS = 5  # stories per sector and lens, at most half of them Korean

# id, Korean name, English name, group, regulators, Google News subject, title pattern.
# News goes to the first country (in this order, the United States last) whose pattern the title matches.
COUNTRIES = [
    ("sg", "싱가포르", "Singapore", "core", "MAS(통화청)", "Singapore OR MAS", r"singapore|\bMAS\b|\bSGX\b|싱가포르"),
    ("th", "태국", "Thailand", "sea", "SEC, 태국중앙은행", "Thailand OR Thai", r"thailand|\bthai\b|bangkok|bitkub|태국"),
    ("id", "인도네시아", "Indonesia", "sea", "OJK(금융감독청), 인도네시아은행", "Indonesia", r"indonesia|\bOJK\b|rupiah|인도네시아"),
    ("vn", "베트남", "Vietnam", "sea", "재무부, 국가증권위원회(SSC)", "Vietnam", r"viet ?nam|hanoi|베트남"),
    ("my", "말레이시아", "Malaysia", "sea", "증권위원회(SC), 네가라은행(BNM)", "Malaysia OR ringgit", r"malaysia|ringgit|bank negara|labuan|말레이시아"),
    ("ph", "필리핀", "Philippines", "sea", "SEC, 필리핀중앙은행(BSP)", "Philippines OR Philippine", r"philippin|\bBSP\b|\bPDAX\b|manila|필리핀"),
    ("asean", "기타 아세안", "Other ASEAN", "watch", "캄보디아·라오스·미얀마·브루나이·동티모르", "Cambodia OR Laos OR Myanmar OR Brunei OR ASEAN",
     r"cambodia|\blaos\b|myanmar|brunei|timor|\basean\b|southeast asia|캄보디아|라오스|미얀마|브루나이|아세안|동남아"),
    # after the entries above: "업비트 싱가포르" or "빗썸, 필리핀 …" is a story about the other country
    ("kr", "한국", "South Korea", "home", "금융위원회, 한국은행", "\"South Korea\" OR Korean",
     r"(?<!north )(?<!north-)korea|\bkrw\b|upbit|bithumb|dunamu|한국|국내|금융위|금감원|한은|원화|정무위|국회|업비트|빗썸|두나무|토큰증권|디지털자산기본법|kakao|k ?bank\b|카카오|네이버|토스|케이뱅크|예탁결제원|코스콤|헥토|쿠콘|NHN"),
    ("us", "미국", "United States", "core", "SEC, CFTC, OCC, 연준", "SEC OR CFTC OR Senate OR Congress OR \"Bitcoin ETF\" OR \"GENIUS Act\"",
     None),  # matched by _US_NAMED and _US_BODY below
]
_US_NAMED = re.compile(r"\bU\.?S\.?(?![\w.$])|\bAmerican?\b|United States|\bCFTC\b|\bOCC\b|\bFDIC\b|GENIUS Act|CLARITY Act|White House|미국")
# bodies whose names other countries share: American unless the title names another place
_US_BODY = re.compile(r"\bSEC\b|\bFed\b|Senat|Congress|Trump|Treasury|Bitcoin ETF|연준|트럼프")
_ELSEWHERE = re.compile(r"brazil|korea|japan|hong kong|china|india\b|russia|\bE\.?U\b|europe|\bU\.?K\b|brit|canad|austral|nigeria|kenya|argentin|"
                        r"mexic|pakistan|turk|poland|ukrain|한국|일본|홍콩|중국|유럽|영국", re.I)
DISPLAY_ORDER = ["kr", "us", "sg", "th", "id", "vn", "my", "ph", "asean"]
# subject of the Korean-language search, where the country name alone finds too little
KO_QUERY = {"kr": "(금융위 OR 한국은행 OR 국회 OR 국내)", "asean": "동남아"}
# search subjects per sector: English, Korean
SECTOR_QUERY = {"sec": ('(crypto OR tokenization OR "digital asset")', "(가상자산 OR 토큰증권 OR 토큰화)"),
                "pay": ('(stablecoin OR CBDC OR "tokenized deposit")', "(스테이블코인 OR 예금토큰 OR 디지털화폐)")}
GROUPS = {"home": "국내", "core": "필수", "sea": "동남아 주요국", "watch": "관찰"}

# id, Korean name, what it covers
SECTORS = [
    ("sec", "증권업", "토큰으로 발행·거래·결제되는 증권"),
    ("pay", "지급결제", "결제·정산·송금에 쓰이는 '화폐'로서의 스테이블코인"),
]

# id, Korean name, title pattern, search words (English, Korean) per sector. A headline takes the first match in LENS_ORDER.
LENSES = [
    ("reg", "규제", r"regulat|licen[cs]|\bbills?\b|\bact\b|\blaws?\b|\brules?\b|\bban\b|congress|senate|parliament|central bank|treasury|\bSEC\b|\bOCC\b|\bMiCA\b|"
                    r"규제|법안|기본법|시행령|개정|입법|인가|허가|감독|금융위|국회",
     {"sec": ('(tokenized OR tokenization) (SEC OR regulation OR rule OR law)', "토큰증권 (규제 OR 시행령 OR 금융위 OR 인가)"),
      "pay": ("stablecoin (regulation OR rules OR law OR license)", "스테이블코인 (규제 OR 법안 OR 한국은행 OR 외국환거래법)")}),
    ("biz", "사업", r"launch|partner|acqui|\bjoins?\b|deal|pilot|bank|visa|mastercard|stripe|paypal|circle|tether|coinbase|dtcc|nasdaq|nyse|blackrock|merchant|"
                    r"출시|제휴|협력|맞손|협약|MOU|진출|인수|사업|은행|증권|카드|페이|플랫폼|컨소시엄",
     {"sec": ('(tokenized OR tokenization) (DTCC OR Nasdaq OR NYSE OR BlackRock OR broker) launch', "토큰증권 (증권사 OR 협약 OR 플랫폼 OR 컨소시엄)"),
      "pay": ("stablecoin (Visa OR Mastercard OR Stripe OR PayPal OR bank) (payments OR remittance)", "스테이블코인 (결제 OR 송금 OR 정산) (협력 OR 출시 OR 카드 OR 은행)")}),
    ("mkt", "시장", r"market (?:cap|size|share)|volumes?\b|supply|billion|trillion|record|growth|surge|inflow|outflow|adoption|demand|share of|report|forecast|"
                    r"시가총액|거래량|거래액|시장 ?규모|조원|조 원|억 ?달러|급증|성장|전망|점유율|수요|보고서",
     {"sec": ('tokenized (stocks OR treasuries OR funds) (market OR volume OR billion)', "(토큰화 OR 토큰증권) (시장 규모 OR 전망 OR 거래액)"),
      "pay": ("stablecoin (supply OR volume OR adoption) (payments OR remittance)", "스테이블코인 (시가총액 OR 거래액 OR 결제액 OR 전망)")}),
    ("tech", "기술", r"mainnet|testnet|\blayer[- ]?[12]\b|interoperab|cross-chain|protocol|\bAI\b|agentic|\bagents?\b|wallets?\b|smart contract|\bledger\b|x402|infrastructure|quantum|on-?chain|security flaw|"
                     r"블록체인|메인넷|분산원장|지갑|에이전트|인프라|기술|시스템|상호운용|온체인|프로토콜|양자",
     {"sec": ('(tokenized OR tokenization) securities (blockchain OR ledger OR interoperability OR infrastructure)', "토큰증권 (분산원장 OR 예탁결제원 OR 인프라 OR 시스템)"),
      "pay": ("stablecoin (mainnet OR \"AI agents\" OR wallet OR interoperability OR x402)", "스테이블코인 (블록체인 OR 지갑 OR AI OR 메인넷 OR 인프라)")}),
]
LENS_ORDER = ["reg", "tech", "mkt", "biz"]

# id, sector, Korean name, the question every country answers, title pattern for news tags
THEMES = [
    ("sto", "sec", "토큰증권(STO)", "채권·주식·펀드·실물자산을 토큰으로 발행하고 거래할 수 있는가",
     r"tokeni[sz]|\brwa\b|\bstos?\b|security token|digital bond|sukuk|토큰증권|토큰화|조각투자|실물자산"),
    ("invest", "sec", "투자상품", "ETF, 선물을 통해 누가 어떻게 투자하는가",
     r"\betfs?\b|futures|perpetual|exchange|trading|investor|inflow|outflow|\bfunds?\b|거래소|투자|선물"),
    ("rules", "sec", "거래소·사업자 규제", "거래소와 사업자에게 적용되는 법이 있는가, 누가 허가하는가",
     r"regulat|licen[cs]|\bbill\b|\bact\b|\blaws?\b|\brules?\b|framework|circular|compliance|\btax|oversight|규제|법안|기본법|인가|허가|과세|감독"),
    ("stable", "pay", "스테이블코인", "법정화폐 연동 코인을 발행하고 결제·송금에 쓸 수 있는가",
     r"stablecoin|\busdt\b|\busdc\b|tether|\bcircle\b|genius act|스테이블코인|테더"),
    ("use", "pay", "결제·송금 활용", "가맹점 결제, 기업 정산, 해외 송금에 실제로 쓰이는가",
     r"payments?\b|remittance|merchant|settlement|payroll|cross-border|결제|송금|정산|가맹점"),
    ("cbdc", "pay", "CBDC·예금토큰", "중앙은행 디지털화폐와 은행 예금토큰이 어디까지 왔는가",
     r"\bcbdcs?\b|central bank digital|digital (?:currency|rupiah|dong|peso|baht|ringgit|kip)|deposit tokens?|tokeni[sz]ed deposit|예금 ?토큰|디지털 ?화폐|프로젝트 한강"),
]
STAGES = {"live": "시행", "pilot": "시험", "draft": "논의", "blocked": "제한", "unknown": "미확인"}

# key, Yahoo symbol, label, digits, sector
ASSETS = [("btc", "BTC-USD", "비트코인 ($)", 0, "sec"), ("eth", "ETH-USD", "이더리움 ($)", 0, "sec"),
          ("coin", "COIN", "코인베이스 ($, 거래소)", 2, "sec"), ("crcl", "CRCL", "서클 ($, USDC 발행사)", 2, "pay")]

_TOPIC = re.compile(r"crypto|bitcoin|\bbtc\b|ether|stablecoin|tokeni[sz]|digital (?:asset|token|currency)|blockchain|\bcbdc\b|"
                    r"\busd[ct]\b|\brwa\b|virtual asset|가상자산|암호화폐|(?<!포스)코인|디지털 ?자산|디지털 ?화폐|토큰|digital (?:rupiah|dong|peso|baht|ringgit|kip)", re.I)
_NOISE = re.compile(r"price prediction|how to (?:buy|trade)|best .*(?:exchange|wallet|casino|card)|casino|presale|\bguide\b|airdrop|"
                    r"weekly top ?10|horoscope|converter|price, |live chart|marketcap|notice concerning|news today|paper trading|convert \d|cashback|기념촬영|recovered|stolen|theft|fugitive|froze|도난|절도|\| insights \||시세 전망", re.I)
# words shared by unrelated headlines of one country do not make them the same event
_GENERIC = {"crypto", "bitcoin", "digital", "asset", "assets", "stablecoin", "stablecoins", "tokenized", "new", "news", "market", "exchange",
            "singapore", "mas", "indonesian", "malaysian", "vietnamese", "thailand", "thai", "indonesia", "vietnam", "malaysia", "philippines", "philippine", "korea", "korean", "south", "가상자산", "스테이블코인", "토큰증권", "디지털자산", "myanmar", "cambodia",
            "etf", "etfs", "2026", "2027", "its", "has", "are", "how", "why", "what", "rules", "december", "group", "business"}


def country_of(title: str) -> str | None:
    """First country in COUNTRIES order whose pattern matches; the United States needs a U.S. word of its own."""
    for cid, *_, pattern in COUNTRIES[:-1]:
        if re.search(pattern, title, re.I):
            return cid
    if _US_NAMED.search(title) or (_US_BODY.search(title) and not _ELSEWHERE.search(title)):
        return "us"
    return None


def classify(title: str) -> tuple:
    """(sector, theme ids) of a headline. Payments win: a stablecoin or CBDC story is one whatever else it mentions."""
    hits = [t for t in THEMES if re.search(t[4], title, re.I)]
    money, securities = any(t[0] in ("stable", "cbdc") for t in hits), any(t[1] == "sec" for t in hits)
    sector = "sec" if securities and not money else "pay" if hits else None  # "settlement" of a tokenized bond stays with securities
    return sector, [t[0] for t in hits if t[1] == sector]


def lens_of(title: str) -> str | None:
    pattern = {x[0]: x[2] for x in LENSES}
    return next((x for x in LENS_ORDER if re.search(pattern[x], title, re.I)), None)


def usable(items: list) -> list:
    """Stories on the subject, without noise or repeated headlines, with their sector and themes."""
    out, seen = [], set()
    for item in items:
        key, (sector, themes) = _key(item["title"]), classify(item["title"])
        if key in seen or not sector or not _TOPIC.search(item["title"]) or _NOISE.search(item["title"]):
            continue
        seen.add(key)
        out.append({**item, "sector": sector, "themes": themes, "country": country_of(item["title"])})
    return out


def choose(pool: list, limit: int, taken: list, korean: int | None = None) -> list:
    """Most covered stories of a pool, skipping events in ``taken`` (word sets, extended in place)."""
    picked = []
    for item in _coverage(pool, _GENERIC):
        words = _words(item["title"]) - _GENERIC
        if any(len(words & t) >= 2 for t in taken):
            continue
        if korean is not None and item["country"] == "kr" and sum(p["country"] == "kr" for p in picked) >= korean:
            continue
        picked.append(item)
        taken.append(words)
        if len(picked) >= limit:
            break
    return picked


def news_row(rid: str, rank: int, item: dict, **group) -> dict:
    return {"id": rid, **group, "rank": rank, "title": item["title"], "title_ko": None,
            "source": re.sub(r"^(?:https?://)?(?:www\.)?|/$", "", item["source"]), "link": item["link"], "lang": item["lang"],
            "published": item["published"].astimezone(KST).date().isoformat() if item["published"] else None,
            "themes": ", ".join(item["themes"])}


def pick_news(items: list) -> list:
    """Rows from raw stories. The lens cards choose first (any country), then the country cards take what is left."""
    stories, rows, taken = usable(items), [], []
    for sector, *_ in SECTORS:
        for lens, *_ in LENSES:
            pool = [i for i in stories if i["sector"] == sector and lens_of(i["title"]) == lens]
            rows += [news_row(f"{sector}-{lens}-{n}", n, i, sector=sector, lens=lens, country=i["country"])
                     for n, i in enumerate(choose(pool, PER_LENS, taken, korean=PER_LENS // 2), 1)]
    for country in DISPLAY_ORDER:
        for sector, *_ in SECTORS:
            pool = [i for i in stories if i["sector"] == sector and i["country"] == country]
            rows += [news_row(f"{country}-{sector}-{n}", n, i, sector=sector, lens=None, country=country)
                     for n, i in enumerate(choose(pool, PER_CARD, taken), 1)]
    return rows


def fetch_news(errors: list) -> list:
    since = datetime.now(timezone.utc) - timedelta(days=NEWS_DAYS)
    searches = [(cid, edition, q) for cid, name, _, _, _, query, _ in COUNTRIES for en, ko in SECTOR_QUERY.values()
                for edition, q in (("us", f"({query}) {en}"), ("kr", f"{KO_QUERY.get(cid, name)} {ko}"))
                if (cid, edition) != ("kr", "us")]  # Korean headlines need no translation and would repeat the English ones
    searches += [(f"{sector}/{lens}", edition, q) for lens, _, _, queries in LENSES for sector, pair in queries.items()
                 for edition, q in zip(("us", "kr"), pair)]

    def search(job: tuple) -> list:
        cid, edition, q = job
        try:
            feed = _parse_feed(_get("https://news.google.com/rss/search",
                                    params={"q": f"{q} when:{NEWS_DAYS}d", **_EDITIONS[edition]}).content, edition)
        except Exception as exc:
            errors.append(f"google news {cid}/{edition}: {type(exc).__name__}")
            return []
        return [i for i in feed if i["title"] and i["published"] and i["published"] >= since]

    with ThreadPoolExecutor(max_workers=4) as pool:
        items = [i for found in pool.map(search, searches) for i in found]
    return pick_news(items)


def fetch_prices(errors: list) -> list:
    """Latest value and changes per asset."""
    prices = []
    for key, symbol, label, digits, sector in ASSETS:
        try:
            close = [list(p) for p in yahoo_history(symbol, rng="2y")["close"]]
            chg = changes(close, "pct")
        except Exception as exc:
            errors.append(f"yahoo {key}: {type(exc).__name__}")
            continue
        prices.append({"key": key, "sector": sector, "label": label, "value": round(close[-1][1], digits), "digits": digits, "chg_unit": "%", "as_of": close[-1][0],
                       **{f"chg_{k}": None if chg.get(k) is None else round(chg[k], 2) for k in ("1d", "1w", "1m", "1y")}})
    return prices


def schema_rows() -> list:
    by_id = {c[0]: c for c in COUNTRIES}
    rows = [{"id": cid, "type": "country", "order": n, "name_ko": by_id[cid][1], "name_en": by_id[cid][2], "group": by_id[cid][3],
             "group_label": GROUPS[by_id[cid][3]], "scope": by_id[cid][4]} for n, cid in enumerate(DISPLAY_ORDER, 1)]
    rows += [{"id": s[0], "type": "sector", "order": n, "name_ko": s[1], "scope": s[2]} for n, s in enumerate(SECTORS, 1)]
    rows += [{"id": x[0], "type": "lens", "order": n, "name_ko": x[1]} for n, x in enumerate(LENSES, 1)]
    return rows + [{"id": t[0], "type": "theme", "sector": t[1], "order": n, "name_ko": t[2], "scope": t[3]} for n, t in enumerate(THEMES, 1)]


def previous(day: date) -> dict:
    files = sorted((p for p in DA_DIR.glob("*.json") if p.stem <= day.isoformat()), reverse=True) if DA_DIR.exists() else []
    return json.loads(files[0].read_text(encoding="utf-8")) if files else {}


def run(day: date) -> tuple:
    """Refresh prices and news, carry the curated parts over; returns (path, data)."""
    prev, errors = previous(day), []
    news = fetch_news(errors)
    known = {n["title"]: n.get("title_ko") for n in prev.get("news", [])}
    for n in news:  # a translation written for this headline earlier stays
        n["title_ko"] = known.get(n["title"])
    prices = fetch_prices(errors)
    if not news and not prices:
        raise RuntimeError("nothing fetched; kept existing file. " + "; ".join(errors[:3]))
    # an asset that failed today keeps its last known value and date
    got = {p["key"] for p in prices}
    prices += [p for p in prev.get("prices", []) if p["key"] not in got]
    out = {"as_of": day.isoformat(),
           "fetched_at": datetime.now(KST).isoformat(timespec="seconds") if news else prev.get("fetched_at"),
           "errors": errors, "schema": schema_rows(), **{k: prev.get(k) or [] for k in CURATED},
           "prices": prices, "news": news or prev.get("news", [])}
    DA_DIR.mkdir(parents=True, exist_ok=True)
    path = DA_DIR / f"{day.isoformat()}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return path, out


def check(data: dict) -> list:
    """Problems in the curated parts, as text lines (empty when fine)."""
    bad = []

    def sourced(part: str) -> None:
        for r in data.get(part) or []:
            if part == "brief" and r.get("kind") != "lens":
                continue  # the title and leads sum up sourced rows
            if r.get("stage") == "unknown":
                continue  # an honest gap has nothing to cite
            if not r.get("source") or not str(r.get("link", "")).startswith("http"):
                bad.append(f"{part}/{r.get('id')}: source and http link are required")
            try:
                as_of = r.get("as_of") or ""
                date.fromisoformat(f"{as_of}-01" if part == "library" and len(as_of) == 7 else as_of)
            except ValueError:
                bad.append(f"{part}/{r.get('id')}: as_of must be YYYY-MM-DD")

    want = {f"{c}/{t[0]}" for c in DISPLAY_ORDER for t in THEMES}
    ids = [r.get("id") for r in data.get("cells") or []]
    bad += [f"cells/{i}: missing" for i in sorted(want - set(ids))]
    bad += [f"cells/{i}: unknown or repeated" for i in ids if i not in want or ids.count(i) > 1]
    for r in data.get("cells") or []:
        if r.get("id") != f"{r.get('country')}/{r.get('theme')}" or r.get("stage") not in STAGES or not r.get("short") or not r.get("text"):
            bad.append(f"cells/{r.get('id')}: country, theme, stage, short and text are required")
        if len(r.get("short") or "") > 22:
            bad.append(f"cells/{r.get('id')}: short is over 22 characters")
    sectors = [s[0] for s in SECTORS]
    written = {r.get("id") for r in data.get("outlook") or [] if r.get("stance") and r.get("watch")}
    bad += [f"outlook/{i}: stance and watch are required" for i in sorted({f"{c}/{s}" for c in DISPLAY_ORDER for s in sectors} - written)]
    brief = [r for r in data.get("brief") or [] if r.get("text")]
    if not any(r.get("kind") == "title" for r in brief):
        bad.append("brief: title is required")
    for sector in sectors:
        if not any(r.get("kind") == "lead" and r.get("sector") == sector for r in brief):
            bad.append(f"brief: lead of {sector} is required")
        bad += [f"brief: lens {x[0]} of {sector} is required" for x in LENSES
                if not any(r.get("kind") == "lens" and r.get("sector") == sector and r.get("lens") == x[0] for r in brief)]
    bad += [f"kpis/{r.get('id')}: sector is required" for r in data.get("kpis") or [] if r.get("sector") not in sectors]
    library = data.get("library") or []
    ids = [r.get("id") for r in library]
    bad += [f"library/{i}: repeated" for i in sorted({i for i in ids if ids.count(i) > 1}, key=str)]
    for r in library:
        need = ("org", "text", "title", "detail", "format") if r.get("kind") == "report" else ("org", "text")
        if r.get("kind") not in ("report", "biz") or r.get("sector") not in sectors or r.get("basis") not in BASIS or not all(r.get(k) for k in need):
            bad.append(f"library/{r.get('id')}: kind, sector, basis, {', '.join(need)} are required")
    bad += [f"library: a report of {s} is required" for s in sectors if not any(r.get("kind") == "report" and r.get("sector") == s for r in library)]
    sourced("library")
    sourced("brief")
    sourced("cells")
    sourced("kpis")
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
        print(f"wrote {path}: {len(out['news'])} stories, {len(out['prices'])} prices")
        for err in out["errors"]:
            print(f"  WARN {err}")
    problems = check(out)
    for p in problems:
        print(f"  CHECK {p}")
    if args.check:
        print("OK" if not problems else f"{len(problems)} problems")
        raise SystemExit(1 if problems else 0)


if __name__ == "__main__":
    main()
