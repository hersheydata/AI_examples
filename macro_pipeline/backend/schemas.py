"""Request bodies. Field names match the JSON files the pipeline already reads."""

from __future__ import annotations

import datetime as dt
from typing import Literal

from pydantic import BaseModel, Field


class Brief(BaseModel):
    """``data/brief/<date>.json``: bullet lines per section."""
    top: list[str] = Field(default_factory=list)
    price: list[str] = Field(default_factory=list)
    employment: list[str] = Field(default_factory=list)
    fx: list[str] = Field(default_factory=list)
    rates: list[str] = Field(default_factory=list)
    oil: list[str] = Field(default_factory=list)
    gold: list[str] = Field(default_factory=list)


class ArticleSection(BaseModel):
    heading: str = ""
    paragraphs: list[str] = Field(default_factory=list)


class Article(BaseModel):
    """``data/article/<date>.json``: the '요약 리포트' tab."""
    title: str = Field(min_length=1)
    dek: str = ""
    sections: list[ArticleSection] = Field(default_factory=list)


class Takeaways(BaseModel):
    """``takeaways`` of a tech/geo file: {card id: up to 3 Korean bullets}."""
    takeaways: dict[str, list[str]]


JobName = Literal["collect", "tech", "geo", "realestate", "digital", "dashboard", "report", "daily", "live-markets", "live-news", "live-macro"]


class JobRequest(BaseModel):
    date: dt.date | None = Field(default=None, description="KST date; default today")
    news_window: str | None = Field(default=None, pattern=r"^\d{1,2}[dh]$", description="collect: Google News window, e.g. 1d")
    days: int = Field(default=7, ge=1, le=30, description="tech: look-back days")
    geo_days: int = Field(default=3, ge=1, le=14, description="geo: look-back days")
    article_only: bool = Field(default=False, description="dashboard: refresh article/brief/tech only, no network")
    commentary: dict[str, str] | None = Field(default=None, description="report: text per section")
