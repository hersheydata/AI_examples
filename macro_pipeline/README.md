# Macro Tracker Pipeline

Weekly Macro Notes의 **I. Major Macro Assets Breakdown (US, Korea)** 항목에서 다루는
변수를 매일 수집하고, 매주 월요일 하나의 문서로 발행하는 파이프라인.

## 추적 변수

| 섹션 | 변수 | 소스 |
| --- | --- | --- |
| Price Level | 미국 CPI·Core CPI·PPI (YoY/MoM), 한국 CPI·Core CPI | BLS, OECD |
| Employment | 미국 실업률·비농업 고용·시간당 임금, 한국 실업률·고용률 | BLS, OECD |
| Exchange Rate | USD/KRW, 달러인덱스, USD/JPY, EUR/USD | Yahoo Finance |
| Interest Rate | 미·한 정책금리, 연방기금선물 내재금리(FedWatch 대용), 미국채 3M~30Y·스프레드, 한국 콜·3개월·10년, SHY/IEF/TLT | BIS, Yahoo Finance, U.S. Treasury, OECD |
| Oil | WTI, Brent | Yahoo Finance |
| Gold | 금 선물, Rebase 100 비교(금·TLT·IEF·DXY) | Yahoo Finance |
| 공통 | 섹션별 리서치/뉴스 헤드라인 (한국어·영어) | Google News RSS |

모든 소스는 API 키가 필요 없다. 변수·검색어는 `config.py`에서 수정한다.

## 실행

```bash
# 매일: 스냅샷 수집 -> data/daily/<KST 날짜>.json
python -m macro_pipeline.collect

# 월요일: 최근 7일 스냅샷 -> reports/weekly/<날짜>.md / .html
python -m macro_pipeline.report --commentary commentary.json
```

- `collect`는 소스별로 독립 실행되며, 실패한 소스는 스냅샷의 `errors`에 기록되고
  리포트는 직전 스냅샷 값으로 대체한다. 전날 스냅샷이 없으면 뉴스 검색 범위를
  자동으로 7일로 넓힌다.
- `--commentary`는 `summary, price, employment, fx, rates, oil, gold, calendar` 키를
  갖는 JSON (값은 문단 / `- ` 불릿 텍스트). 생략하면 수치·헤드라인만 담긴 초안이 나온다.
- `.html`은 Google Doc 업로드용(변환 시 표가 유지됨)이며 git에는 `.md`만 보관한다.

## 스케줄

Claude Code 예약 작업 "Daily Macro Tracker"가 매일 07:42 KST에 실행된다.

1. 매일: `collect` 실행 후 스냅샷을 이 브랜치에 커밋·푸시
2. 월요일: 웹 검색으로 코멘터리(한국 PPI 등 API 미제공 지표, 최신 발표치, 주간 일정
   포함)를 작성해 `report`를 실행하고 `Weekly Macro Tracker_YYMMDD` Google Doc으로 발행

## 알려진 한계

- 한국 PPI, 한국 국고채 일별 금리, 미국 신규 실업수당 청구는 무료 API가 없어
  월요일 코멘터리에서 검색으로 보완한다.
- 한국 지표(OECD)는 공식 발표 대비 2~4주 늦게 반영될 수 있다.
- CME FedWatch 확률 자체는 수집하지 않고, 연방기금선물 내재금리로 대신한다.
- 실행 환경의 네트워크 허용 목록에 다음 호스트가 필요하다:
  `query1.finance.yahoo.com`, `api.bls.gov`, `home.treasury.gov`, `sdmx.oecd.org`,
  `stats.bis.org`, `news.google.com`.
