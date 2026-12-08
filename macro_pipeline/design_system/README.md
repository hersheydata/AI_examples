# Macro Tracker

Daily Macro Tracker 대시보드(Weekly Macro Notes의 "I. Major Macro Assets Breakdown (US, Korea)"를 매일 확인하는 화면)의 디자인 시스템. 토큰, 컴포넌트, 그리고 컴포넌트별 스토리(프리뷰)를 한곳에 둔다.

## 원칙

1. **숫자가 먼저.** 화면의 주인공은 수치다. 수치는 `ink`, tabular-nums, 대표 수치만 serif. 장식은 수치를 읽는 데 도움이 될 때만 쓴다.
2. **색으로 등락을 말하지 않는다.** 금리·환율·유가가 오르는 것이 좋은지는 보는 사람에 따라 다르다. 방향은 글리프(▲ ▼ –)와 부호로, 색은 중립으로 둔다.
3. **모든 수치에 기준을 붙인다.** 기준일, 비교 기간(전일 대비 / 1W / YTD), 단위(% 또는 bp)를 가까이에 적는다. 값이 늦거나 비면 이유를 주석으로 남긴다.
4. **해석과 데이터를 구분한다.** 뉴스 요약처럼 사람이·모델이 쓴 문장은 작성 주체를 태그로 밝히고 원문 링크를 함께 둔다.
5. **선으로 면을 나눈다.** 카드와 표는 `line` 1px 테두리로 구분하고 그림자는 툴팁에만 쓴다.

## 글쓰기

- 섹션 이름은 원 노트의 영어 제목 그대로: Price Level, Employment, Exchange Rate, Interest Rate, Oil, Gold. 순서도 고정.
- 본문과 라벨은 한국어, 지표·티커는 통용 표기(USD/KRW, DXY, WTI, CPI, YoY, bp).
- 요약 불릿은 숫자를 포함한 완결된 한 문장. "~로 보도됐다"처럼 출처가 헤드라인임을 드러낸다.
- 날짜는 `2026-12-08`(기준일)과 `12/07`(목록·축) 두 형식만 쓴다. 월간 지표의 기준월은 `2026-11`.
- 값 없음은 `—` 하나. "N/A", "없음", 0을 섞지 않는다.

## 시각 기초

| 역할 | 토큰 | 대시보드 페이지의 런타임 변수 |
| --- | --- | --- |
| 페이지 바탕 | `bg` | `--color-bg` |
| 카드·타일 표면 | `panel` | `--color-panel` |
| 본문·수치 | `ink` | `--color-fg` |
| 라벨·캡션·축 | `ink-muted` | `--color-fg-muted`, `--cds-text-secondary` |
| 테두리·행 구분 | `line` | `--color-border-line` |
| 차트 시리즈 | `series-1` … `series-4` | `dash.colors[0…3]` |
| 비교선 / 격자 / 십자선 / 기준선 | `chart-muted` / `chart-grid` / `chart-axis` / `chart-ref` | `--cds-chart-muted` / `-grid` / `-axis` / `-reference` |
| 간격 | `space-1` … `space-5` | `--cds-gap-xs…xl`, `--cds-pad-md·lg` |
| 모서리 | `radius-md` | `--cds-radius` |

대시보드 페이지는 호스트가 주는 런타임 변수를 쓰고, 이 시스템의 `components/bundle.css`는 같은 클래스(`mt-*`)를 이 시스템의 토큰에 묶어 둔 것이다. 클래스 이름과 구조가 같으므로 한쪽에서 바꾼 규칙은 다른 쪽에도 그대로 옮긴다.

- **타이포**: 제목과 대표 수치는 serif 400(`title`, `figure`), 나머지는 sans. 크기는 26 / 17 / 14 / 12px 네 단계뿐이다. 글꼴 파일은 싣지 않으며, 지정한 서체가 없는 기기에서는 시스템 서체로 보인다.
- **간격**: 4 · 8 · 12 · 16 · 24px. 섹션 사이 `space-5`, 카드 사이 `space-3`, 카드 안쪽 `space-4`.
- **차트 색**: `series-1`~`4`는 라이트(`panel` #ffffff)·다크(#191919) 표면 각각에서 색각 이상 구분과 명도 범위를 검증한 값이다. 라이트에서 `series-2`~`4`는 표면 대비가 3:1 아래이므로 차트마다 표를 함께 둔다.
- **상태색**(`status-ok` / `-warn` / `-bad`)은 데이터 수집 상태에만 쓴다.

## 아이콘과 글리프

아이콘 세트는 없다. 쓰는 기호는 방향 글리프 ▲ ▼ –, 값 없음 —, 구분점 · 뿐이다. 범례는 아이콘 대신 시리즈와 같은 색·같은 선 모양의 짧은 선 조각을 쓴다.

## 컴포넌트와 스토리

각 컴포넌트의 프리뷰가 스토리 역할을 한다. 한 프리뷰에 그 컴포넌트의 상태를 나란히 놓는다. Storybook으로 옮길 때는 아래 제목을 `title`로, 상태를 story 이름으로 쓴다.

| 스토리 제목 | 상태(스토리) | 대시보드에서 쓰는 곳 |
| --- | --- | --- |
| `Figures/KpiTile` | Down, Up(bp), Policy(추이선 없음), Loading | 핵심 지표 8개 타일 |
| `Figures/Delta` | Up, Down, Flat, Bp, Empty | 타일, 표, 제목 아래 요약 문장 |
| `News/NewsBrief` | Default(탭 선택됨), Empty | 주요 뉴스 요약 |
| `Controls/Tabs` | Tabs, Segmented | 뉴스 섹션 전환, 차트 기간 |
| `Tables/DataTable` | AssetChanges, UsKorea | 섹션별 표 |
| `Charts/LineChart` | TimeSeries, Comparison, Reference, Hover | 환율·금리·유가·금 차트, 수익률 곡선, 내재금리 |
| `Text/StatusNote` | Tag, Note, Ok, Warn, Bad | 주석, 작성 태그, 수집 상태 |

컴포넌트는 React 번들이 아니라 HTML 구조 + `mt-*` 클래스다. 새 화면을 만들 때는 프리뷰의 마크업을 그대로 가져다 쓰고 값만 바꾼다.

## 페이지 구성

1. 제목 + 오늘 수치를 담은 한 문장 요약
2. NewsBrief
3. KpiTile 그리드 + 기준 주석
4. 섹션 여섯 개: 제목 → 차트 카드 그리드 → DataTable → Note

폭은 고정하지 않는다. 그리드는 `auto-fit`으로 넓은 화면에서 2~4열, 400px 안팎에서 1~2열이 된다.
