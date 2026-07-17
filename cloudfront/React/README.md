# 노트북마켓

React + Vite + Tailwind CSS로 만든 노트북 가격비교 예제 웹사이트 (강의용).

## 프로젝트 구조

- `data/` — Playwright + BeautifulSoup으로 크롤링한 노트북 30종 데이터 (`laptops.csv`, `images/`)
- `design/` — 화면설계 와이어프레임 (`homepage.svg`)
- `scripts/build-data.mjs` — `data/laptops.csv`를 `src/data/laptops.json`으로 변환하는 스크립트
- `src/` — React 앱 소스
  - `components/` — Header, Tabs, FilterBar, ProductGrid, ProductCard, Pagination
  - `data/laptops.json` — 크롤링 데이터를 변환한 상품 데이터

## 실행 방법

```bash
npm install
npm run dev       # 개발 서버 실행 (http://localhost:5173)
npm run build      # 프로덕션 빌드
```

데이터를 다시 만들고 싶다면(예: `data/laptops.csv`를 갱신한 경우):

```bash
node scripts/build-data.mjs
```

## 주요 기능

- 회사명 탭(전체 / LG전자 / MSI / HP / 레노버 / 에이서 / ASUS / 삼성전자)
- 조회 조건: 금액, 인치, 무게, CPU, 그래픽
- 상품명 검색
- 카드형 상품 목록 + 페이지네이션(8개씩)
- 찜하기 토글
