"""Fetchers for the public, key-less data sources used by the pipeline.

Every fetcher returns plain JSON-serialisable structures. Time series are
lists of ``[iso_date, value]`` sorted by date.
"""

from __future__ import annotations

import csv
import io
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote

import requests

from . import config

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) macro-pipeline/1.0"}
TIMEOUT = 40


def _get(url: str, **kwargs) -> requests.Response:
    headers = {**UA, **kwargs.pop("headers", {})}
    last_error = None
    for _ in range(3):
        try:
            resp = requests.get(url, headers=headers, timeout=TIMEOUT, **kwargs)
            resp.raise_for_status()
            return resp
        except requests.RequestException as exc:  # retry transient failures
            last_error = exc
    raise last_error


# --- helpers on series -------------------------------------------------------

def asof(series: list, day: str):
    """Last value observed on or before ``day`` (ISO date), else None."""
    value = None
    for d, v in series:
        if d > day:
            break
        value = v
    return value


def lookbacks(last_day: str) -> dict:
    d = date.fromisoformat(last_day)

    def years_ago(n):
        try:
            return d.replace(year=d.year - n)
        except ValueError:  # Feb 29
            return d.replace(year=d.year - n, day=28)

    return {
        "1w": (d - timedelta(days=7)).isoformat(),
        "1m": (d - timedelta(days=30)).isoformat(),
        "ytd": date(d.year - 1, 12, 31).isoformat(),
        "1y": years_ago(1).isoformat(),
        "5y": years_ago(5).isoformat(),
    }


def changes(series: list, mode: str) -> dict:
    """Change of the latest value vs 1d/1w/1m/ytd/1y/5y ago.

    mode "pct" -> percent change, "bp" -> difference in basis points
    (series quoted in percent).
    """
    if not series:
        return {}
    last_day, last = series[-1]
    refs = {"1d": series[-2][1] if len(series) > 1 else None}
    first_day = series[0][0]
    for name, day in lookbacks(last_day).items():
        refs[name] = asof(series, day) if day >= first_day else None
    out = {}
    for name, ref in refs.items():
        if ref is None or (mode == "pct" and ref == 0):
            out[name] = None
        elif mode == "pct":
            out[name] = round((last / ref - 1) * 100, 2)
        else:
            out[name] = round((last - ref) * 100, 1)
    return out


# --- Yahoo Finance -----------------------------------------------------------

def yahoo_history(symbol: str, rng: str = "10y") -> dict:
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}"
    result = _get(url, params={"range": rng, "interval": "1d"}).json()["chart"]["result"][0]
    offset = result["meta"].get("gmtoffset", 0)
    stamps = result.get("timestamp") or []
    closes = result["indicators"]["quote"][0]["close"]
    adj = (result["indicators"].get("adjclose") or [{}])[0].get("adjclose") or closes
    close_series, adj_series = {}, {}
    for ts, c, a in zip(stamps, closes, adj):
        if c is None:
            continue
        day = datetime.fromtimestamp(ts + offset, tz=timezone.utc).date().isoformat()
        close_series[day] = c
        adj_series[day] = a if a is not None else c
    return {
        "close": sorted(close_series.items()),
        "adjclose": sorted(adj_series.items()),
    }


def fetch_markets() -> dict:
    out = {}
    for key, spec in config.YAHOO.items():
        hist = yahoo_history(spec["symbol"])
        close = [list(x) for x in hist["close"]]
        item = {
            "label": spec["label"],
            "symbol": spec["symbol"],
            "section": spec["section"],
            "digits": spec["digits"],
            "last_date": close[-1][0],
            "last": close[-1][1],
            "chg_pct": changes(close, "pct"),
            "recent": close[-6:],
        }
        if spec["kind"] == "total_return":
            item["total_return_pct"] = changes([list(x) for x in hist["adjclose"]], "pct")
        out[key] = item
    return out


def fetch_fed_funds_futures(today: date) -> list:
    """Implied average fed funds rate per contract month (100 - price)."""
    out = []
    year, month = today.year, today.month
    for i in range(config.FED_FUNDS_FUTURES_MONTHS):
        m = (month - 1 + i) % 12 + 1
        y = year + (month - 1 + i) // 12
        symbol = f"ZQ{config.FUTURES_MONTH_CODES[m - 1]}{y % 100:02d}.CBT"
        try:
            close = yahoo_history(symbol, rng="1mo")["close"]
        except Exception:
            continue
        if not close:
            continue
        week_ago = asof(close, (date.fromisoformat(close[-1][0]) - timedelta(days=7)).isoformat())
        out.append({
            "contract": f"{y}-{m:02d}",
            "symbol": symbol,
            "last_date": close[-1][0],
            "implied_rate": round(100 - close[-1][1], 3),
            "implied_rate_1w_ago": round(100 - week_ago, 3) if week_ago else None,
        })
    return out


# --- US Treasury par yield curve ---------------------------------------------

def ust_series(today: date) -> dict:
    """Daily par yields per tenor: {tenor: [[iso_date, pct], ...]}."""
    rows = {}
    for year in (today.year - 1, today.year):
        url = (
            "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
            f"daily-treasury-rates.csv/{year}/all"
        )
        params = {"type": "daily_treasury_yield_curve", "field_tdr_date_value": str(year), "_format": "csv"}
        try:
            text = _get(url, params=params).text
        except Exception:
            if year == today.year:
                raise
            continue
        for row in csv.DictReader(io.StringIO(text)):
            try:
                day = datetime.strptime(row["Date"], "%m/%d/%Y").date().isoformat()
            except (KeyError, ValueError):
                continue
            rows[day] = row
    days = sorted(rows)
    series = {}
    for tenor in config.UST_TENORS:
        s = []
        for day in days:
            try:
                s.append([day, float(rows[day][tenor])])
            except (KeyError, ValueError, TypeError):
                continue
        series[tenor] = s
    return series


def fetch_ust_curve(today: date) -> dict:
    series = ust_series(today)
    out = {"last_date": max(s[-1][0] for s in series.values()), "tenors": {}, "spreads": {}}
    for tenor, s in series.items():
        out["tenors"][tenor] = {"last": s[-1][1], "chg_bp": changes(s, "bp"), "recent": s[-6:]}
    for name, (long_t, short_t) in config.UST_SPREADS.items():
        short = dict(series[short_t])
        s = [[d, round(v - short[d], 4)] for d, v in series[long_t] if d in short]
        out["spreads"][name] = {"last_bp": round(s[-1][1] * 100, 1), "chg_bp": changes(s, "bp")}
    return out


# --- BLS (US monthly macro) --------------------------------------------------

def _shift_month(period: str, months: int) -> str:
    y, m = map(int, period.split("-"))
    idx = y * 12 + (m - 1) + months
    return f"{idx // 12}-{idx % 12 + 1:02d}"


def fetch_bls(today: date) -> dict:
    payload = {
        "seriesid": list(config.BLS_SERIES.values()),
        "startyear": str(today.year - 2),
        "endyear": str(today.year),
    }
    resp = requests.post(
        "https://api.bls.gov/publicAPI/v1/timeseries/data/", json=payload, headers=UA, timeout=TIMEOUT
    )
    resp.raise_for_status()
    body = resp.json()
    if body.get("status") != "REQUEST_SUCCEEDED":
        raise RuntimeError(f"BLS: {body.get('message')}")
    by_id = {}
    for s in body["Results"]["series"]:
        values = {}
        for obs in s["data"]:
            if not obs["period"].startswith("M") or obs["period"] == "M13":
                continue
            try:
                values[f"{obs['year']}-{obs['period'][1:]}"] = float(obs["value"])
            except ValueError:
                continue  # "-" when a month was not published
        by_id[s["seriesID"]] = values
    data = {name: by_id.get(sid, {}) for name, sid in config.BLS_SERIES.items()}

    def growth(values: dict, months: int, period: str | None = None):
        if not values:
            return None
        period = period or max(values)
        base = values.get(_shift_month(period, -months))
        if base is None or period not in values:
            return {"period": period, "value": None}
        return {"period": period, "value": round((values[period] / base - 1) * 100, 2)}

    def with_prev(values: dict, months: int):
        cur = growth(values, months)
        if cur is None:
            return None
        prev = growth(values, months, _shift_month(cur["period"], -1))
        cur["prev"] = prev["value"] if prev else None
        return cur

    def level(values: dict):
        if not values:
            return None
        period = max(values)
        return {"period": period, "value": values[period], "prev": values.get(_shift_month(period, -1))}

    payroll = level(data["payrolls"])
    payroll_chg = None
    if payroll and payroll["prev"] is not None:
        prev2 = data["payrolls"].get(_shift_month(payroll["period"], -2))
        payroll_chg = {
            "period": payroll["period"],
            "value": round(payroll["value"] - payroll["prev"], 0),
            "prev": round(payroll["prev"] - prev2, 0) if prev2 is not None else None,
        }
    return {
        "cpi_yoy": with_prev(data["cpi_nsa"], 12),
        "cpi_mom": with_prev(data["cpi_sa"], 1),
        "core_cpi_yoy": with_prev(data["core_nsa"], 12),
        "core_cpi_mom": with_prev(data["core_sa"], 1),
        "ppi_yoy": with_prev(data["ppi_nsa"], 12),
        "ppi_mom": with_prev(data["ppi_sa"], 1),
        "unemployment_rate": level(data["unrate"]),
        "payrolls_change_k": payroll_chg,
        "avg_hourly_earnings_yoy": with_prev(data["ahe"], 12),
    }


# --- OECD (Korea + US monthly) -----------------------------------------------

def _oecd_csv(key: str, last_n: int = 3) -> list:
    resp = _get(
        config.OECD_BASE + key,
        params={"lastNObservations": last_n},
        headers={"Accept": "application/vnd.sdmx.data+csv; charset=utf-8"},
    )
    return list(csv.DictReader(io.StringIO(resp.text)))


def _latest(rows: list) -> dict | None:
    rows = sorted((r for r in rows if r.get("OBS_VALUE")), key=lambda r: r["TIME_PERIOD"])
    if not rows:
        return None
    out = {"period": rows[-1]["TIME_PERIOD"], "value": round(float(rows[-1]["OBS_VALUE"]), 2)}
    out["prev"] = round(float(rows[-2]["OBS_VALUE"]), 2) if len(rows) > 1 else None
    if rows[-1].get("OBS_STATUS") == "E":
        out["estimated"] = True
    return out


def fetch_oecd() -> dict:
    out = {"KOR": {}, "USA": {}}

    def put(rows, name, **filters):
        for area in out:
            sel = [r for r in rows if r["REF_AREA"] == area and all(r.get(k) == v for k, v in filters.items())]
            latest = _latest(sel)
            if latest:
                out[area][name] = latest

    cpi = _oecd_csv(config.OECD_QUERIES["cpi"])
    put(cpi, "cpi_yoy", EXPENDITURE="_T")
    put(cpi, "core_cpi_yoy", EXPENDITURE="_TXCP01_NRG")
    put(_oecd_csv(config.OECD_QUERIES["unemployment"]), "unemployment_rate")
    put(_oecd_csv(config.OECD_QUERIES["employment_rate"]), "employment_rate_15_64")
    rates = _oecd_csv(config.OECD_QUERIES["rates"])
    put(rates, "call_rate", MEASURE="IRSTCI")
    put(rates, "interbank_3m", MEASURE="IR3TIB")
    put(rates, "gov_bond_10y", MEASURE="IRLT")
    return out


# --- BIS policy rates --------------------------------------------------------

def fetch_policy_rates(today: date) -> dict:
    resp = _get(
        config.BIS_POLICY_URL,
        params={"startPeriod": str(today.year - 4), "format": "csv"},
    )
    series = {}
    for row in csv.DictReader(io.StringIO(resp.text)):
        if row.get("OBS_VALUE") in (None, "", "NaN"):
            continue
        series.setdefault(row["REF_AREA"], []).append([row["TIME_PERIOD"], float(row["OBS_VALUE"])])
    out = {}
    for area, s in series.items():
        s.sort()
        last_day, last = s[-1]
        changed_on, prev = None, None
        for (d0, v0), (d1, v1) in zip(reversed(s[:-1]), reversed(s[1:])):
            if v0 != v1:
                changed_on, prev = d1, v0
                break
        out[area] = {"rate": last, "as_of": last_day, "last_change": changed_on, "prev_rate": prev}
    return out


# --- Google News RSS ---------------------------------------------------------

_EDITIONS = {
    "kr": {"hl": "ko", "gl": "KR", "ceid": "KR:ko"},
    "us": {"hl": "en-US", "gl": "US", "ceid": "US:en"},
}


def fetch_news(window: str = "1d") -> dict:
    """Headlines per section. ``window`` is a Google News ``when:`` value."""
    out = {}
    for section, queries in config.NEWS_QUERIES.items():
        items, seen = [], set()
        for query, edition in queries:
            params = {"q": f"{query} when:{window}", **_EDITIONS[edition]}
            try:
                root = ET.fromstring(_get("https://news.google.com/rss/search", params=params).content)
            except Exception:
                continue
            count = 0
            for node in root.iter("item"):
                title = (node.findtext("title") or "").strip()
                source = (node.findtext("source") or "").strip()
                if source and title.endswith(f" - {source}"):
                    title = title[: -len(source) - 3]
                norm = re.sub(r"\W+", "", title).lower()
                if not title or norm in seen:
                    continue
                seen.add(norm)
                try:
                    published = parsedate_to_datetime(node.findtext("pubDate")).astimezone(timezone.utc).isoformat()
                except Exception:
                    published = None
                items.append({
                    "title": title,
                    "source": source,
                    "link": node.findtext("link"),
                    "published": published,
                    "lang": edition,
                })
                count += 1
                if count >= config.NEWS_PER_QUERY:
                    break
        out[section] = items
    return out
