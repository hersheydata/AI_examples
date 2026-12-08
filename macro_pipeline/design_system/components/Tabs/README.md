알약 모양 버튼 묶음 두 가지. 모양은 같고 의미가 다르다.

- **Tabs** (`mt-tabs`, `role="tablist"`, `aria-selected`): 같은 자리의 내용을 바꾼다. 뉴스 요약의 섹션 전환에 쓴다.
- **Segmented** (`mt-seg`, `role="group"`, `aria-pressed`): 값 하나를 고른다. 차트 기간(1M·3M·1Y)에 쓰고, 왼쪽에 `mt-range-label`로 무엇을 고르는지 적는다.

- 선택된 버튼은 `ink` 배경에 `bg` 글자, 나머지는 `line` 테두리에 `ink-muted` 글자.
- 기간 선택은 영향을 받는 차트들 위, 한 줄에 하나만 둔다. 기본값은 3M.
- 선택지는 6개 이하. 넘으면 `select`를 쓴다.
- 포커스 링은 `ink` 2px, 바깥 2px 간격.
