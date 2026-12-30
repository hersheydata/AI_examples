# Macro Tracker Pipeline

Weekly Macro Notes의 **I. Major Macro Assets Breakdown (US, Korea)** 항목에서 다루는
변수를 매일 수집하고, 매주 월요일 하나의 문서로 발행하는 파이프라인.

## 추적 변수

| 섹션 | 변수 | 소스 |
| --- | --- | --- |
| Price Level | 미국 CPI·Core CPI·PPI (YoY/MoM), 한국 CPI·Core CPI | BLS, OECD |
| Employment | 미국 실업률·비농업 고용·시간당 임금, 한국 실업률·고용률 | BLS, OECD |
| Exchange Rate | USD/KRW, JPY/KRW(100엔당 원), 달러인덱스, USD/JPY, EUR/USD | Yahoo Finance |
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

## 대시보드와 디자인 시스템

```bash
# 스냅샷(+ data/brief/<날짜>.json 요약) -> data/dashboard.json
python -m macro_pipeline.dashboard_export
# data/article/<날짜>.json 을 쓴 뒤, 네트워크 없이 article 키만 다시 넣기
python -m macro_pipeline.dashboard_export --article-only
```

- `dashboard/` (`index.html`, `style.css`, `app.js`): Claude 아티팩트 "Daily Macro Tracker"의
  화면 파일. "요약 리포트"(기본으로 열림), "대시보드", "테크 트렌드", "지정학·국제관계", "디지털 자산", "수도권 부동산" 여섯 탭으로 나뉜다.
  데이터는 `dashboard.json` 하나를 첨부 파일로 올려 38개 데이터셋
  (`meta, kpis, macro, policy, futures, curve, history, news, brief, article, weekly, weekly_moves, tech_schema, tech_news,
  tech_takeaways, geo_schema, geo_news, geo_takeaways, re_article, re_kpis, re_regions, re_prices, re_types, re_loans,
  re_rules, re_experts, re_couple_loans, re_couple_homes, re_series, re_news,
  da_schema, da_brief, da_kpis, da_prices, da_cells, da_outlook, da_library, da_news`)이 나눠 읽는다.
- `data/brief/<날짜>.json`: 주요 뉴스 요약. 키는 `top, price, employment, fx, rates, oil, gold`,
  값은 불릿 문자열 목록. 수집된 헤드라인을 읽고 Claude가 작성한다.
- `data/article/<날짜>.json`: "요약 리포트" 탭의 서술형 글.
  `{"title", "dek", "sections": [{"heading", "paragraphs": [...]}]}`. `dashboard.json`의 수치와
  헤드라인만 근거로 Claude가 사람이 쓴 칼럼처럼 작성하고, 해석에는 '(필자 해석)'을 붙인다.
- `data/weekly/<그 주 월요일>.json`: "요약 리포트" 탭 아래의 "위클리 요약". 형식은 `data/article` 과 같다.
  한 주는 월~일이고, 끝난 주의 글을 월요일에 한 번 쓴다. 파일을 지우지 않으므로 지난 주차가 계속 쌓이고,
  화면에서 주차를 골라 본다(기본은 직전 주). 글이 없는 주는 수치만 나온다.
- `data/weekly/moves.json`: 주차별 자산 변화(그 주 마지막 종가 대 전주 마지막 종가). `dashboard_export` 가
  최근 1년 일별 값으로 계산해 기존 파일에 합치므로, 1년이 지난 주도 남는다. 직접 고치지 않는다.
- `data/tech/<날짜>.json`: "테크 트렌드" 탭. `python -m macro_pipeline.tech_news` 가 만든다.
  TechCrunch 토픽을 13개 기술 분야(MECE)와 3개 렌즈(기업·비즈니스 이벤트·정책)로 정리한 스키마,
  분야별 최근 7일 최신 기사 3건. 한 기사는 한 분야에만 들어간다(구체적 분야 우선, AI는 마지막).
  `title_ko`(한국어 제목)는 비어 있으면 Claude가 채운다. 소스는 TechCrunch RSS, 접속이 막히면
  Google News `site:techcrunch.com` 으로 대체한다.
- 핵심 요약(key takeaways): `data/tech`·`data/geo` 파일의 `"takeaways": {카드 id: [불릿 3개]}`.
  수집 뒤 Claude가 그 카드의 기사만 근거로 한국어 3줄을 쓰고(`PUT /api/{tech,geo}/{날짜}/takeaways`
  또는 파일 직접 수정), 같은 날 재수집해도 유지된다. 비어 있으면 카드에 표시하지 않는다.
- `data/geo/<날짜>.json`: "지정학·국제관계" 탭. `python -m macro_pipeline.geopolitics` 가 만든다(daily 작업에 포함).
  국제 이슈를 겹치지 않는 8개 지역(미·중, 한반도, 러·우, 중동, 일본·인도태평양, 유럽·NATO, 미주, 글로벌·기타)으로 나누고,
  통상·에너지·군사·제재는 렌즈 태그(연결 시장: 환율·유가·금·금리)로 붙인다. 지역별로 최근 3일 보도량이 많은 사건 4건.
  소스는 Google News RSS 한국어·영어판(키 불필요).
- `data/realestate/<날짜>.json`: "수도권 부동산" 탭. `python -m macro_pipeline.realestate` 가 만든다(daily 작업에 포함).
  자동: 주제별 뉴스(Google News), BIS 주택가격지수, 한국부동산원 주간 아파트 가격동향(보도자료 PDF: 지역 지도와 주간 지표 3개). 사람이 읽고 채우는 부분
  (`article, kpis, regions, prices, types, loans, rules, experts, couple_loans, couple_homes`)은 직전 파일에서 이어받고, 웹 검색으로 갱신한다.
  모든 행에 `source`·`link`·`as_of`가 필요하며 `--check` 로 검사한다. 가격과 한도 단위는 만원.
- 부동산 탭의 개인 조건(소득, 현금 등)은 화면에서 입력하고 아티팩트의 사용자별 저장소(`re_profile`)에만 저장한다.
  이 저장소는 공개이므로 데이터 파일, 글, 커밋에 개인 수치를 적지 않는다. 로컬 서버에서는 저장되지 않는다.
- `data/digital/<날짜>.json`: "디지털 자산" 탭. `python -m macro_pipeline.digital_assets` 가 만든다(daily 작업에 포함).
  탭은 두 분야(`SECTORS`)로 나뉜다: 증권업(`sec`: 토큰으로 발행·거래·결제되는 증권)과 지급결제(`pay`: 결제·정산·송금에 쓰이는 화폐로서의 스테이블코인).
  분야마다 두 가지로 본다. (1) `LENSES` 네 갈래(규제·사업·시장·기술): 나라 구분 없이 출처 있는 핵심 정리(`brief` 의 `kind: lens`)와 뉴스 최대 5건.
  (2) 나라 × 주제 격자: 나라는 `COUNTRIES`(한국 = 국내, 미국·싱가포르 = 필수, 태국·인도네시아·베트남·말레이시아·필리핀 = 동남아 주요국, 나머지 아세안 = 관찰 한 줄),
  주제는 `THEMES`(증권업: 토큰증권·투자상품·거래소 규제 / 지급결제: 스테이블코인·결제와 송금 활용·CBDC와 예금토큰). 네 갈래에 실린 기사는 나라 카드에 다시 싣지 않는다.
  나라를 늘리려면 `COUNTRIES`·`DISPLAY_ORDER` 에 한 줄씩 추가하고 `cells` 6행, `outlook` 2행(`나라/분야`)을 쓰면 된다(API 수정 불필요, 화면은 필터 버튼만 추가).
  자동: 가격(Yahoo: BTC·ETH·COIN·CRCL, 1년 일별 값은 `history` 에 합류)과 나라별 뉴스(Google News, 14일). 사람이 읽고 채우는 부분:
  `brief`(제목 1개, 분야별 `lead` 1개와 갈래별 `lens` 1개 이상), `kpis`(시장 규모), `cells`(격자, `stage` = live·pilot·draft·blocked·unknown), `outlook`(한 줄 판단·다음 볼 것),
  `library`(기관 보고서 `kind: report` 와 운용사 토큰화 사업 `kind: biz`; `basis` = full 원문의 요약과 주요 부분을 직접 읽음·excerpt 검색 발췌·press 보도. 원문은 저장소에 올리지 않고 발행 기관 링크로 연결),
  뉴스의 `title_ko`. 직전 파일에서 이어받고, 출처·링크·기준일이 없으면 `--check` 가 잡는다. 확인하지 못한 칸은 `unknown` 으로 둔다.
- `design_system/`: 대시보드 UI의 디자인 시스템 원본 (`tokens.json`, `components/bundle.css`,
  컴포넌트별 `preview.html` = 스토리, `README.md` = 가이드). 아티팩트
  "Macro Tracker Design System"에 같은 파일이 게시돼 있다.

## 로컬 백엔드 (FastAPI)

수집·대시보드·리포트를 한 서버에서 돌리고, 대시보드 화면도 그대로 띄운다. 외부 의존성은
`requests`, `fastapi`, `uvicorn` 세 개뿐이며 d3도 `backend/static/vendor/`에 들어 있어 인터넷 없이 열린다.

```bash
pip install -r macro_pipeline/requirements.txt
python -m macro_pipeline.backend                 # http://127.0.0.1:8000/dashboard/ , API 문서 /docs
python -m macro_pipeline.backend --offline       # 네트워크 없이 캐시로만 동작
```

| 경로 | 내용 |
| --- | --- |
| `GET /dashboard/` | 대시보드 (아티팩트와 같은 `dashboard/` 파일 + 로컬용 `dash` 셤) |
| `GET /api/health` | 네트워크 모드, HTTP 캐시 현황, 최신 스냅샷·대시보드 기준일 |
| `GET /api/dashboard[/{dataset}]` | `dashboard.json` 전체 또는 데이터셋 하나 |
| `GET /api/{snapshots,briefs,articles,weekly,tech,geo,realestate,digital}[/latest\|/{날짜}]` | 날짜별 파일 |
| `PUT /api/{briefs,articles,weekly}/{날짜}` | 요약·서술형·위클리 글 저장 (스키마 검증, weekly 는 그 주 월요일 날짜) |
| `PUT /api/{tech,geo}/{날짜}/takeaways` | 카드별 핵심 요약 3줄 저장 (카드 id·3줄 이하 검증) |
| `GET /api/reports/weekly[/{날짜}?format=md\|html]` | 주간 리포트 |
| `GET /api/stream` | 실시간 스트림(SSE). `dashboard.json`이 바뀌면 `update` 이벤트 → 대시보드가 자동으로 다시 그림 |
| `POST /api/jobs/{collect,tech,geo,realestate,digital,dashboard,report,daily}` | 파이프라인 실행 (`daily` = collect→tech→geo→realestate→digital→dashboard, `live-markets`·`live-news`·`live-macro` = 소스 묶음별 부분 갱신), `GET /api/jobs/{id}`로 로그 확인 |

- **HTTP 캐시와 오프라인 모드** (`net.py`): 모든 외부 요청 응답을 `data/cache/http/`에 저장한다.
  `MACRO_NET_MODE=online`(기본)은 실패 시 마지막 캐시로 대체, `offline`은 캐시만 사용, `refresh`는 캐시 대체 없음.
  모든 소스가 실패하면 기존 스냅샷을 덮어쓰지 않고, 차트용 history를 못 받으면 직전 값을 유지한다.
- **실시간 갱신 (모든 탭)**: 서버가 떠 있는 동안 소스 묶음별로 다시 수집해 오늘 스냅샷에 합치고 `dashboard.json`을 다시 만든다.
  열린 대시보드는 `/api/stream`(SSE)으로 즉시 다시 그린다. 주기는 `MACRO_REFRESH`(기본 `markets=15,news=30,macro=360`, `off`로 끔):
  시장(Yahoo 가격·미 국채 곡선·연방기금선물·차트) 15분, 뉴스(헤드라인·테크·지정학) 30분, 월간지표(BIS·BLS·OECD) 6시간
  (키 없는 BLS는 IP당 하루 25회라 60분 미만은 거부). 실패한 소스는 직전 값을 유지하고, 화면 상단에 소스별 마지막 갱신 시각을 보여 준다.
  요약 리포트의 '한눈에 보기' 수치는 실시간이지만, 본문 글은 Claude가 쓰는 것이라 예약 작업이 돌 때 갱신된다.
- **환경 변수**: `MACRO_DATA_DIR`·`MACRO_REPORT_DIR`(데이터 위치 변경), `MACRO_SCHEDULE_DAILY=06:47`(서버 안에서 매일
  KST 실행, 월요일엔 주간 리포트도), `MACRO_API_TOKEN`(설정 시 쓰기 요청에 `Authorization: Bearer` 필요).
- **오프라인 설치**: 인터넷 되는 곳에서 `pip download -r macro_pipeline/requirements.txt -d wheels` 후
  `pip install --no-index --find-links wheels -r macro_pipeline/requirements.txt`.
- **테스트**: `pip install -r macro_pipeline/requirements-dev.txt && python -m pytest macro_pipeline/tests`
  (데이터 사본·오프라인 모드에서 돌아 실제 파일과 네트워크를 건드리지 않음).
- 기존 CLI(`python -m macro_pipeline.collect` 등)는 그대로 쓸 수 있고, 서버 작업과 같은 `run()` 함수를 공유한다.

## PowerPoint 장표

```bash
npm install pptxgenjs   # 최초 1회
node macro_pipeline/deck/build_deck.js citi   # -> reports/deck/Weekly_Macro_Tracker_<기준일>_Citi-style.pptx
node macro_pipeline/deck/build_deck.js bain   # -> reports/deck/Weekly_Macro_Tracker_<기준일>_Bain-style.pptx
```

`data/dashboard.json`을 읽어 같은 내용을 두 가지 형식의 장표로 만든다.

- `citi`: IB 자료 관례. 목차와 번호 붙은 섹션, 짧은 명사형 제목 + 한 줄 스트랩라인, 남색 머리글의
  조밀한 표, 음수는 붉은 괄호 표기, 표 바로 아래 Note/Source 각주.
- `bain`: 컨설팅 실사 보고서 관례. 섹션 트래커, 결론을 쓴 문장형 제목, 가로선만 있는 회색 표,
  빨강·회색 차트, 장표당 결론 박스 하나.

형식 관례만 따르며 해당 회사의 이름·로고·템플릿은 쓰지 않는다.

## 스케줄

Claude Code 예약 작업 "Daily Macro Dashboard"가 매일 06:47 KST에 이 저장소에 푸시 권한이
있는 세션을 깨워 실행한다.

1. 매일: `collect` -> 헤드라인 요약(`data/brief`) 작성 -> `dashboard_export` ->
   요약 리포트(`data/article`) 작성 -> `tech_news` 후 한국어 제목·카드별 핵심 요약 3줄 채우기 ->
   `geopolitics` 후 지역 카드별 핵심 요약 3줄 채우기 ->
   `realestate` 후 바뀐 수치·대출 조건 갱신, `realestate --check` ->
   `digital_assets` 후 뉴스 제목 번역·바뀐 제도 갱신, `digital_assets --check` ->
   `dashboard_export --article-only` ->
   대시보드 아티팩트의 데이터 파일 교체 -> 이 브랜치에 커밋·푸시
2. 월요일: 끝난 주의 위클리 요약(`data/weekly/<지난주 월요일>.json`) 작성. 이어서 웹 검색으로 코멘터리(한국 PPI 등 API 미제공 지표, 최신 발표치, 주간 일정
   포함)를 작성해 `report`를 실행하고 `Weekly Macro Tracker_YYMMDD` Google Doc으로 발행

## 알려진 한계

- 한국 PPI, 한국 국고채 일별 금리, 미국 신규 실업수당 청구는 무료 API가 없어
  월요일 코멘터리에서 검색으로 보완한다.
- 한국 지표(OECD)는 공식 발표 대비 2~4주 늦게 반영될 수 있다.
- CME FedWatch 확률 자체는 수집하지 않고, 연방기금선물 내재금리로 대신한다.
- 실행 환경의 네트워크 허용 목록에 다음 호스트가 필요하다:
  `query1.finance.yahoo.com`, `api.bls.gov`, `home.treasury.gov`, `sdmx.oecd.org`,
  `stats.bis.org`, `news.google.com`, (테크 트렌드를 TechCrunch에서 직접 받으려면) `techcrunch.com`.
