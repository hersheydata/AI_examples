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
                    ("article", "kpis", "regions", "prices", "types", "loans", "rules", "experts", "series", "news")}
    assert all(out[k] for k in keys)
    assert dashboard_export.RE_DIR.name == "realestate"
