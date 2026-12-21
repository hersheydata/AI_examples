"""Per-card key takeaways kept across a same-day re-fetch of tech or geopolitics news.

A card's bullets were written from that card's headlines, so they are kept only while the
card still shows the same headlines; a card whose stories changed loses its bullets until
they are written again (the dashboard then hides the list rather than show stale text).
"""

from __future__ import annotations

import json
from pathlib import Path


def _titles(news: list, group: str) -> dict:
    out: dict = {}
    for row in news:
        out.setdefault(row.get(group), []).append(row.get("title"))
    return out


def kept(path: Path, news: list, group: str) -> dict:
    """Takeaways from the existing file at ``path`` whose card headlines are unchanged."""
    if not path.exists():
        return {}
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}
    before, now = _titles(old.get("news") or [], group), _titles(news, group)
    return {card: lines for card, lines in (old.get("takeaways") or {}).items()
            if card in now and before.get(card) == now[card]}
