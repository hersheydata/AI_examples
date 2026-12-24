"""Read/write of the pipeline's JSON and Markdown files. The file layout under
``macro_pipeline/data`` and ``reports`` stays the single source of truth."""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

from .. import config

DATA = config.DATA_DIR
FOLDERS = {
    "snapshots": config.DAILY_DIR,
    "briefs": DATA / "brief",
    "articles": DATA / "article",
    "weekly": DATA / "weekly",
    "tech": DATA / "tech",
    "geo": DATA / "geo",
    "realestate": DATA / "realestate",
    "digital": DATA / "digital",
}
DASHBOARD_FILE = DATA / "dashboard.json"
REPORT_DIR = config.REPORT_DIR


def dates(kind: str) -> list[str]:
    """ISO dates that have a file of this kind, newest first."""
    folder = FOLDERS[kind]
    out = []
    for p in folder.glob("*.json") if folder.exists() else []:
        try:
            out.append(date.fromisoformat(p.stem).isoformat())
        except ValueError:
            continue
    return sorted(out, reverse=True)


def path(kind: str, day: date) -> Path:
    return FOLDERS[kind] / f"{day.isoformat()}.json"


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p: Path, data, indent: int | None = 1) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=indent), encoding="utf-8")
    os.replace(tmp, p)


def report_dates() -> list[str]:
    out = []
    for p in REPORT_DIR.glob("*.md") if REPORT_DIR.exists() else []:
        try:
            out.append(date.fromisoformat(p.stem).isoformat())
        except ValueError:
            continue
    return sorted(out, reverse=True)
