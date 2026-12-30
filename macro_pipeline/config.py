"""Tracked variables for the weekly macro note, section
"I. Major Macro Assets Breakdown (US, Korea)".

Every entry here maps to one of the headings of that section:
Price Level / Employment / Exchange Rate / Interest Rate / Oil / Gold.
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Overridable so a server (or a test) can keep data outside the repository.
DATA_DIR = Path(os.environ.get("MACRO_DATA_DIR") or ROOT / "data")
DAILY_DIR = DATA_DIR / "daily"
REPORT_DIR = Path(os.environ.get("MACRO_REPORT_DIR") or ROOT / "reports" / "weekly")

TIMEZONE = "Asia/Seoul"

# --- Market prices (Yahoo Finance chart API) --------------------------------
# kind: "price" -> changes in %, "total_return" -> % on dividend-adjusted close
# scale: optional multiplier on the quoted price (won per 100 yen, as quoted in Korea)
YAHOO = {
    # Exchange Rate
    "usdkrw": {"symbol": "KRW=X", "label": "USD/KRW", "section": "fx", "kind": "price", "digits": 1},
    "dxy": {"symbol": "DX-Y.NYB", "label": "달러인덱스 (DXY)", "section": "fx", "kind": "price", "digits": 2},
    "usdjpy": {"symbol": "JPY=X", "label": "USD/JPY", "section": "fx", "kind": "price", "digits": 2},
    "jpykrw": {"symbol": "JPYKRW=X", "label": "JPY/KRW (100엔)", "section": "fx", "kind": "price", "digits": 1, "scale": 100},
    "eurusd": {"symbol": "EURUSD=X", "label": "EUR/USD", "section": "fx", "kind": "price", "digits": 4},
    # Interest Rate - bond ETFs tracked in the note
    "shy": {"symbol": "SHY", "label": "iShares 1-3Y Treasury (SHY)", "section": "bond_etf", "kind": "total_return", "digits": 2},
    "ief": {"symbol": "IEF", "label": "iShares 7-10Y Treasury (IEF)", "section": "bond_etf", "kind": "total_return", "digits": 2},
    "tlt": {"symbol": "TLT", "label": "iShares 20+Y Treasury (TLT)", "section": "bond_etf", "kind": "total_return", "digits": 2},
    # Oil
    "wti": {"symbol": "CL=F", "label": "WTI 원유 선물 ($/bbl)", "section": "oil", "kind": "price", "digits": 2},
    "brent": {"symbol": "BZ=F", "label": "Brent 원유 선물 ($/bbl)", "section": "oil", "kind": "price", "digits": 2},
    # Gold
    "gold": {"symbol": "GC=F", "label": "금 선물 ($/oz)", "section": "gold", "kind": "price", "digits": 1},
}

# Assets compared on a rebased-to-100 basis in the Gold section
# ("100으로 Rebase해서 미국 채권, 달러 인덱스와 비교해보자").
REBASE_KEYS = ["gold", "tlt", "ief", "dxy"]

# --- US Treasury par yield curve (home.treasury.gov) -------------------------
UST_TENORS = ["3 Mo", "1 Yr", "2 Yr", "5 Yr", "10 Yr", "30 Yr"]
UST_SPREADS = {"10Y-2Y": ("10 Yr", "2 Yr"), "10Y-3M": ("10 Yr", "3 Mo")}

# --- 30-day Fed Funds futures (CME FedWatch proxy) ---------------------------
FED_FUNDS_FUTURES_MONTHS = 9
FUTURES_MONTH_CODES = "FGHJKMNQUVXZ"  # Jan..Dec

# --- US monthly macro (BLS public API v1, no key) ----------------------------
BLS_SERIES = {
    "cpi_nsa": "CUUR0000SA0",        # CPI-U all items, NSA  -> YoY
    "cpi_sa": "CUSR0000SA0",         # CPI-U all items, SA   -> MoM
    "core_nsa": "CUUR0000SA0L1E",    # CPI-U ex food & energy, NSA -> YoY
    "core_sa": "CUSR0000SA0L1E",     # CPI-U ex food & energy, SA  -> MoM
    "ppi_nsa": "WPUFD4",             # PPI final demand, NSA -> YoY
    "ppi_sa": "WPSFD4",              # PPI final demand, SA  -> MoM
    "unrate": "LNS14000000",         # Unemployment rate, SA
    "payrolls": "CES0000000001",     # Nonfarm payrolls, SA (thousands)
    "ahe": "CES0500000003",          # Avg hourly earnings, private, SA -> YoY
}

# --- OECD SDMX (no key): Korea first, US as cross-check ----------------------
OECD_BASE = "https://sdmx.oecd.org/public/rest/data/"
OECD_QUERIES = {
    # key: (dataflow/key, {series selector column: value -> metric name})
    "cpi": "OECD.SDD.TPS,DSD_PRICES@DF_PRICES_ALL,1.0/KOR+USA.M.N.CPI.PA._T+_TXCP01_NRG.N.GY",
    "unemployment": "OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,1.0/KOR+USA..._Z.Y._T.Y_GE15..M",
    "employment_rate": "OECD.SDD.TPS,DSD_LFS@DF_IALFS_INDIC,1.0/KOR+USA.EMP_WAP.._Z.Y._T.Y15T64..M",
    "rates": "OECD.SDD.STES,DSD_STES@DF_FINMARK,4.0/KOR+USA.M.IRLT+IR3TIB+IRSTCI.PA.....",
}

# --- Central bank policy rates (BIS, daily) ----------------------------------
BIS_POLICY_URL = "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/D.KR+US"

# --- Research / news tracking (Google News RSS) ------------------------------
# (query, edition) per section. edition: "kr" or "us".
NEWS_QUERIES = {
    "price": [
        ("소비자물가 OR 생산자물가 OR 근원물가", "kr"),
        ("미국 CPI OR PCE OR 인플레이션 관세", "kr"),
        ("US consumer prices CPI inflation report", "us"),
    ],
    "employment": [
        ("미국 비농업 고용 OR 실업수당 청구", "kr"),
        ("고용동향 통계청 취업자", "kr"),
        ("US jobs report OR jobless claims OR payrolls", "us"),
    ],
    "fx": [
        ("원달러 환율 OR 달러-원 OR 서울외환시장", "kr"),
        ("달러인덱스 OR 달러화 강세 OR 달러화 약세", "kr"),
    ],
    "rates": [
        ("FOMC OR 연준 기준금리 OR 페드워치", "kr"),
        ("금통위 OR 한국은행 기준금리 OR 통화정책방향", "kr"),
        ("국고채 금리 OR 미 국채 금리 OR 국채 수익률", "kr"),
        ("Fed rate decision OR Treasury yields", "us"),
    ],
    "oil": [
        ("국제유가 OR WTI OR 브렌트유 OR OPEC", "kr"),
        ("oil prices OPEC OR WTI OR Brent", "us"),
    ],
    "gold": [
        ("금값 OR 국제 금 가격 OR 금 시세", "kr"),
        ("gold prices", "us"),
    ],
}
NEWS_PER_QUERY = 6
NEWS_PER_SECTION_IN_REPORT = 8

SECTION_TITLES = {
    "price": "Price Level",
    "employment": "Employment",
    "fx": "Exchange Rate",
    "rates": "Interest Rate",
    "oil": "Oil",
    "gold": "Gold",
}
