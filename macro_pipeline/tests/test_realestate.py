import copy
import json
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from types import SimpleNamespace

from macro_pipeline import dashboard_export
from macro_pipeline import realestate as re_


def _feed(items):
    now = datetime.now(timezone.utc)
    body = "".join(
        f"<item><title>{t} - {src}</title><source>{src}</source><link>https://n.test/{i}</link>"
        f"<pubDate>{format_datetime(now - timedelta(days=age))}</pubDate></item>" for i, (t, src, age) in enumerate(items))
    return SimpleNamespace(content=f"<rss><channel>{body}</channel></rss>".encode())


def _newest(data_dir):
    return json.loads(sorted((data_dir / "realestate").glob("*.json"))[-1].read_text(encoding="utf-8"))


def test_expert_feed_keeps_blog_and_drops_old_and_foreign(monkeypatch):
    queries = []

    def fake_get(url, params=None, **_):
        queries.append(params["q"])
        if "when:" in params["q"]:  # the other topics
            return _feed([])
        return _feed([
            ("꼬마빌딩 칼럼 공실의 역설", "매체", 1),
            ("일본 꼬마빌딩 투자 칼럼", "매체", 2),
            ("꼬마빌딩 돈 버는 방법 - 스타벅스 사례", "브런치", 50),
            ("꼬마빌딩 건물주 수익 결과 분석", "브런치", 900),
        ])

    monkeypatch.setattr(re_, "_get", fake_get)
    rows = [r for r in re_.fetch_news([]) if r["topic"] == "expert"]
    assert [r["source"] for r in rows] == ["브런치", "매체"]
    assert any("when:" in q for q in queries) and any("when:" not in q for q in queries)


def test_curated_file_is_valid_and_check_finds_problems(data_dir):
    data = _newest(data_dir)
    assert re_.check(data) == []
    broken = copy.deepcopy(data)
    broken["prices"][0]["type"] = "castle"
    broken["kpis"][0]["link"] = ""
    broken["loans"][0]["limit_basis"] = "guess"
    assert len(re_.check(broken)) == 3


def test_export_has_every_dataset_and_no_profile(data_dir):
    out = json.loads((data_dir / "dashboard.json").read_text(encoding="utf-8"))
    keys = {k for k in out if k.startswith("re_")}
    assert keys == {f"re_{k}" for k in
                    ("article", "kpis", "regions", "prices", "types", "loans", "rules", "experts", "couple_loans", "couple_homes", "series", "news")}
    assert all(out[k] for k in keys)
    assert dashboard_export.RE_DIR.name == "realestate"


def test_weekly_release_parse_and_apply():
    sale = "서  울 8.25 8.75 0.07 0.03 0.01 -0.01 -0.05 -0.10 \n경  기 1.15 7.43 0.21 0.21 0.17 0.15 0.10 0.07 \n"
    rent = "서  울 3.00 9.00 0.07 0.03 0.01 0.01 0.10 0.06 \n"
    text = (
        "주간 아파트 시도별 통계표\n□ 매매가격지수 변동률\n" + sale + "□ 전세가격지수 변동률\n" + rent
        + "□ 매매가격지수 변동률\n강서 4.65 14.13 0.16 0.20 0.15 0.14 0.04 0.02 \n"
        "고 양  일 산 동-3.46 -2.97 -0.01 -0.03 -0.11 -0.10 -0.01 -0.07 \n제물포 - -0.11 0.06 0.08 -0.03 -0.09 -0.10 -0.09 \n"
        "4대광역시 통계표\n강서 -9.00 -9.00 -9.00 -9.00 -9.00 -9.00 -9.00 -9.00 \n"
    )
    tables = re_.parse_reb(text)
    assert tables["sale"]["서울"] == (-0.05, -0.10) and tables["rent"]["서울"] == (0.10, 0.06)
    assert tables["sale"]["강서"] == (0.04, 0.02) and tables["sale"]["제물포"] == (-0.10, -0.09)
    out = {"regions": [{"id": "x", "name": "일산동", "chg": None}, {"id": "y", "name": "없는곳", "chg": 0.5}],
           "kpis": [{"id": "gg_w", "value": 9}, {"id": "vol", "value": 1}]}
    re_.apply_reb(out, {"as_of": "2026-12-14", "link": "https://x.test", **tables})
    assert [r["chg"] for r in out["regions"]] == [-0.07, 0.5]
    assert [k["value"] for k in out["kpis"]] == [0.07, 1]


def test_curated_part_missing_in_newest_file_comes_from_an_older_one(tmp_path, monkeypatch):
    monkeypatch.setattr(re_, "RE_DIR", tmp_path)
    (tmp_path / "2026-12-01.json").write_text('{"couple_loans": [{"id": "a"}]}', encoding="utf-8")
    (tmp_path / "2026-12-02.json").write_text('{"loans": [{"id": "b"}]}', encoding="utf-8")
    day = re_.date(2026, 12, 3)
    assert re_.carried(day, "couple_loans") == [{"id": "a"}]
    assert re_.carried(day, "article") == {} and re_.carried(day, "rules") == []
