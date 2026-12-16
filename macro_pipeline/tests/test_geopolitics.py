from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

from macro_pipeline import geopolitics as geo


def _rss(titles):
    now = datetime.now(timezone.utc)
    items = "".join(
        f"<item><title>{t} - 매체{i}</title><source>매체{i}</source><link>https://n.test/{i}</link>"
        f"<pubDate>{format_datetime(now - timedelta(hours=i))}</pubDate></item>" for i, t in enumerate(titles)
    )
    return f"<rss><channel>{items}</channel></rss>".encode()


def test_parse_assign_and_rank():
    per_region = {
        "middle_east": geo._parse_feed(_rss([
            "이란 호르무즈 해협 봉쇄 경고에 국제유가 급등",
            "이란 호르무즈 봉쇄 경고, 유가 5% 상승",
            "사우디 왕세자 방미 일정 확정",
        ]), "kr"),
        # found by the Americas query but names China: belongs to US-China
        "americas": geo._parse_feed(_rss(["트럼프, 중국산 반도체 관세 인상 발표", "멕시코 대선 결과"]), "kr"),
        "global": geo._parse_feed(_rss(["유엔 총회 기후 결의안 채택"]), "kr"),
    }
    rows = geo.assign(per_region)
    by_region = {}
    for r in rows:
        by_region.setdefault(r["region"], []).append(r)
    # each story in exactly one region; the second Hormuz headline is the same event and is folded in
    assert len({r["title"] for r in rows}) == len(rows) == 5
    assert len(by_region["middle_east"]) == 2
    assert [r["title"] for r in by_region["us_china"]] == ["트럼프, 중국산 반도체 관세 인상 발표"]
    top = by_region["middle_east"][0]
    assert top["coverage"] == 1 and "호르무즈" in top["title"]
    assert "energy" in top["lenses"] and "유가" in top["markets"]
    assert by_region["us_china"][0]["lenses"] == "trade"
    assert by_region["global"][0]["title"].startswith("유엔")
    assert rows[0]["source"] == "매체0" and rows[0]["link"].startswith("https://")


def test_schema_is_mece_ids():
    rows = geo.schema_rows()
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids))
    assert sorted(r["id"] for r in rows if r["type"] == "region") == sorted(geo.ASSIGN_ORDER)
    assert all(r["market"] for r in rows if r["type"] == "lens")
