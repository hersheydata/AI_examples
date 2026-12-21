"""Google News fallback for the tech tab: classification by title, junk pages, wider outlets."""

from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

from macro_pipeline import tech_news


def _rss(items):
    now = datetime.now(timezone.utc)
    body = "".join(
        f"<item><title>{t} - {o}</title><link>https://x/{n}</link><source>{o}</source>"
        f"<pubDate>{format_datetime(now - timedelta(days=d))}</pubDate></item>"
        for n, (t, o, d) in enumerate(items))
    return f"<rss><channel>{body}</channel></rss>".encode()


class _Resp:
    def __init__(self, content):
        self.content = content


def test_fallback_classifies_by_title_and_fills_from_other_outlets(monkeypatch):
    tc = [("Latest News", "TechCrunch", 1), ("2026 | Page 162 of 202", "TechCrunch", 1),
          ("Figure unveils a new humanoid robot for warehouses", "TechCrunch", 1),
          ("Tesla kicks off regulatory push for robotaxi service", "TechCrunch", 2)]
    wide = [("SpaceX launches another batch of Starlink satellites", "SpaceNews", 9),
            ("Random blog post about rockets and satellites", "Some Blog", 1)]

    def fake_get(url, params=None, **kw):
        if "techcrunch.com/" in url and "news.google" not in url:
            raise ConnectionError("blocked")
        q = params["q"]
        return _Resp(_rss(tc if q.startswith("site:techcrunch.com") else wide))

    monkeypatch.setattr(tech_news, "_get", fake_get)
    per_domain, source, errors = tech_news.fetch(7)
    assert "Google News" in source and errors[0].startswith("techcrunch.com")
    titles = {d: [i["title"] for i in v] for d, v in per_domain.items()}
    assert titles["robotics"] == ["Figure unveils a new humanoid robot for warehouses"]
    assert titles["mobility"] == ["Tesla kicks off regulatory push for robotaxi service"]
    assert titles["space"] == ["SpaceX launches another batch of Starlink satellites"]  # 9 days old, from SpaceNews
    assert not any("Page" in t or t == "Latest News" for v in titles.values() for t in v)
    rows = tech_news.assign(per_domain)
    assert {r["domain"]: r["outlet"] for r in rows}["space"] == "SpaceNews"


def test_takeaways_dropped_when_card_stories_change(tmp_path):
    import json

    from macro_pipeline import takeaways
    path = tmp_path / "t.json"
    path.write_text(json.dumps({"news": [{"domain": "ai", "title": "a"}, {"domain": "space", "title": "s"}],
                                "takeaways": {"ai": ["x", "y", "z"], "space": ["p", "q", "r"]}}))
    news = [{"domain": "ai", "title": "a"}, {"domain": "space", "title": "new"}]
    assert takeaways.kept(path, news, "domain") == {"ai": ["x", "y", "z"]}
