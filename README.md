# 대전 서구 생활정보 (daejeon-seogu)

대전광역시 서구의 생활 정보를 한 장에 모은 정적 사이트입니다. 2026-12-13 로컬 전용으로 구축·검증한 뒤, 2026-12-19 2MB 경량화를 거쳐 `seosan-info/daejeon-seogu` 저장소로 배포했습니다(`https://seosan-info.github.io/daejeon-seogu/`).

- 주소(배포 시): `https://seosan-info.github.io/daejeon-seogu/`
- 기준 템플릿: 대전광역시 사이트 최신본(`https://seosan-info.github.io/daejeon/`, 2026-12-13)
- 탭 9개: 🏥 병의원·약국 / 🛒 마트·편의 / 💪 운동·체육 / 🛝 놀이터·키즈 / 🚗 나들이 /
  🎉 축제·공연 / 🎁 내주변할인 / 🚌 버스노선표 / 🔥 실시간핫딜 (맛집·전체 탭 없음)

## 데이터

| 탭 | 출처 | 건수 |
|---|---|---|
| 병의원·약국 | 건강보험심사평가원 공개자료(2026.9.) — 진료시간·진료과목 포함 | 1,198 |
| 마트·편의 / 운동·체육 / 놀이터·키즈 | 소상공인시장진흥공단 상가(상권)정보 + 카카오맵 공개 검색(공원·키즈카페·전통시장·공공체육 보강) | 462 / 740 / 135 |
| 아이 나들이 | 인근 지역 사이트의 나들이 풀 + 대전 지역 명소, 서구청 출발 OSRM 도로 소요시간(1h·2h·3h) | 992 |
| 축제·공연 | 대전광역시 행사안내(2026-12-12) — 2026-12~2027-02에 끝나는 일정만, 서구청 차로 2시간 이내 | 44 |
| 내주변할인 | 12월 공용 할인 마스터(대전 최신본) + 카카오맵 서구 지점 | 29개 브랜드 376개 지점 |
| 버스노선표 | 국토교통부 TAGO(도시코드 25) 대전 시내버스 117개 노선 + 대전 도시철도 1호선 서구 7개 역 | 117 |

개인 휴대전화(010-)는 싣지 않았고, 확인되지 않은 값은 "확인 필요"로 남겼습니다.

## 화면

- 상단 노란색 띠배너(`.dealdock`, 천안 스타일 4) → `hotdeal/` (설치 앱 모드에서는 `hotdeal/?app=1`)
- `🔥 실시간핫딜` 탭은 `https://seosan-info.github.io/hotdeal/deals.json` 을 그대로 읽어 렌더
- 동 필터(`.townrow`): 둥근 필, 가로 1줄 스크롤(`flex-wrap:nowrap; overflow-x:auto`),
  건수 많은 동네 우선, 켜진 동을 다시 누르면 전체
- 상단 `🏠 대전 통합생활정보` 버튼은 현재 창에서 `https://seosan-info.github.io/daejeon/` 로 이동
- `sw.js`·`manifest.webmanifest` 로 홈 화면 추가 지원, `?notrack=1`·`navigator.webdriver` 조회수 제외

## 다시 만들기

```bash
python3 build/places.py          # 서구 마트·운동·놀이터 기본 수집분
python3 build/merge_shops.py     # 카카오 보강분 + 잡음 제거
python3 build/clinics.py         # 심평원 병의원·약국 (+진료시간)
python3 build/kids.py            # 나들이 풀 병합 + OSRM (raw/kids_pools.json 캐시)
python3 build/events.py          # 축제·공연 (서구청 기준 차량 시간)
python3 build/deals.py           # 할인 브랜드 서구 지점
python3 build/make_images.py     # banner.jpg · og.jpg
python3 build/build_seogu.py     # index.html · data-clinic.js
python3 tools/gen_guide.py       # guide/ · sitemap.xml
```

## 검증 결과 (2026-12-13)

- **나들이 OSRM 거리·시간 재계산(2026-12-13 수정)** — 기존 `build/kids.py` 는 OSRM table 요청을 90개씩 끊을 때
  첫 묶음에만 서구청을 기준점으로 넣고 이후 묶음은 묶음의 첫 후보를 기준점으로 써서, 후보끼리 잰 거리·시간이
  값으로 들어갔다(직선거리보다 짧은 불가능 값 1,395건 / 2,241건). 묶음마다 서구청을 첫 좌표로 다시 넣고
  `sources=0` 으로 재계산해 불가능 값 0건, 나들이 건수 2,241 → 2,248곳(화면 수록 1,380 → 992곳).

- 인라인 JS 5블록 + `data-clinic.js` + `sw.js` esprima 문법 오류 0
- Playwright(Chromium headless) 384·390px: 문서 `scrollWidth == innerWidth` → 가로 넘침 0px (9개 탭 전부), 콘솔·페이지 오류 0
- 동 필터: 둔산동 선택 시 병의원·약국 1,198 → 432, 다시 전체 1,198 (`.townrow` nowrap·overflow-x:auto·border-radius:999px, 버튼 23개, 건수 많은 순)
- 실시간핫딜: 공용 `hotdeal/deals.json` 로드해 카드 12개 표시(전체 1,044개)
- 버스: 시내버스 117개 노선 + TAGO 실시간 도착·정류장 검색 동작, 도시철도 1호선 서구 7개 역 표 렌더
- `/guide/` 26쪽·`/sitemap.xml`·`/robots.txt`·`/manifest.webmanifest`·`/sw.js`·`/data-clinic.js`·이미지 모두 200 (로컬 서버)
- 화면 캡처: `verify-shots/` (root·clinic·mart·fitness·park·kids·events·deal·bus·hotdeal·townrow·subway)

## 검증

```bash
python3 build/syntax_check.py    # esprima 인라인 JS·data-clinic.js·sw.js 문법
python3 build/audit.py           # 구조·중복 id·데이터 정합·가로 넘침 위험·자산 참조
python3 build/jstest.py          # quickjs + 최소 DOM 셰임으로 9개 탭 렌더·동 필터·검색 실행
python3 build/verify.py          # Playwright(Chromium) 실측 — 브라우저 시스템 라이브러리가 있는 환경에서만 동작
```

## 2MB 경량화 (2026-12-19)

- `index.html` 인라인 `DATA`(약 1.7~2.2MB)를 `data/*.json` 7개(`places`·`kids`·`parks`·`events`·`deals`·`bus`·`meta`)로 나눠 외부화했습니다. 메인 스크립트는 async IIFE 로 감싸 시작 시 `loadSiteData()` 로 병렬 fetch 합니다(대전 통합 허브 2026-12-14 변환과 같은 구조).
- `index.html` 2.1~2.6MB → 386~400KB. 배포 트리에서 2MB 초과 파일 0건.
- 빌드 원본 `data/*.json`(kids_raw·shops·kakao_extra 등)은 `build/datasrc/`로 옮겼고, `build/`·`raw/`·`verify-shots/`·`hira/`·`index.template.html` 은 `.gitignore` 로 추적에서 제외했습니다.
- 같은 날 06:00 정기 갱신 규칙대로 만료 할인·종료 축제를 정리하고(기준일 2026-12-19) `tools/gen_guide.py` 로 guide/·sitemap.xml 을 다시 만들었습니다. `tools/gen_guide.py` 는 `data/*.json` 을 읽도록 패치했습니다.
