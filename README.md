# 배움지도 — 부모가 고른 유아·초등 중심 학습 사이트

부모님이 아이에게 열어 줄 **유아·초등 중심(중등 일부 확장) 무료 핵심 콘텐츠 사이트 175곳**(국내 89 · 해외 86 — 자체 웹사이트 149곳 + 추천 유튜브 채널 26곳)을
무료·가입 여부·광고 여부·공식·공공·국내/해외 구분과 **마지막 확인일(2026-12-26)** 로 정리한
정적 한국어 가이드 사이트입니다.

- 사이트: <https://doowoki1.github.io/baeum-map/>
- 저장소: <https://github.com/doowoki1/baeum-map>
- 서버 없음 · 회원가입 없음 · 추적 없음 · 외부 폰트/스크립트 없음 (HTML/CSS/JS 100% 자체 호스팅)

## 핵심 원칙 (v2)

- **무가입·광고 없는 공공·검증 학습 사이트** 중심. 광고가 일부 있는 웹사이트는 `일부 광고` 배지로 정직하게 표시합니다.
- **추천 유튜브 채널은 `유튜브 · 일반 광고 가능` 배지로 분리**합니다. 유튜브 플랫폼 광고가 붙을 수 있어 `광고 없음`으로 표기하지 않으며, `광고 없음만` 필터에서 자동으로 빠집니다. 카드마다 재생목록 위주·부모 동반 시청 등 시청 팁을 적었습니다.
- **국내 / 해외** 배지와 지역 필터(전체·국내·해외)를 제공합니다.
- **현장 방문·예약 안내만 있는 박물관·과학관·공연장 누리집은 제외**하고, 집에서 온라인으로 직접 쓰는 콘텐츠만 담았습니다.
- **점검 주기 분리**: 자동 링크 점검(매주 월요일, `.github/workflows/check-links.yml`)은 주소 응답만 확인합니다. 요금·광고·로그인 정책은 제보가 있거나 확인일이 오래됐을 때 사람이 다시 확인합니다. 수동 링크 점검은 `python3 tools/check_links.py`.

## 페이지 구성

| 파일 | 내용 |
| --- | --- |
| `index.html` | 홈 — 히어로 나이 선택 6개 → 과목 선택 → 방식 선택(처음·보통·심화) → 오늘 저녁 10분 랜덤 + 결과 9곳(더 보기) → 나이별 주말 15분 코스 → 전체 목록 링크, 선별 기준·FAQ. 로고를 누르면 선택이 초기화된다 |
| `list.html` | 전체 목록 — 검색·다중 필터(과목·나이·지역·유형·조건·학습 주제), 175곳 카드 |
| `ebs.html` | **EBS 전용관** — EBS 초등·EBSMath·EBSe·AI 펭톡·AI이솦·지식채널e·다큐프라임·EBS 중학 + 어린 철학자·초등 스토리 한국사·위대한 수업 + 공식 채널 4곳(EBS 키즈·EBS 다큐·EBS Learning·EBSMath 유튜브) (15곳) + **결제 전 무료부터 확인하세요** 안내 + 비교표 |
| `history.html` | 역사·사회 (24곳 — 역사 자료 + 지리·경제·법·통계·기록 + 추천 채널) |
| `science.html` | 과학·자연·우주 (30곳 — 공공 연구기관·해외 과학 사이트 + 추천 유튜브 채널) |
| `math.html` | 수학·사고력 (18곳) |
| `reading.html` | 국어·독서·문해력 (12곳 — 천하무적 한자 900 포함) |
| `english.html` | 영어 (11곳) |
| `creative.html` | 코딩·디지털·예술 (17곳) |
| `forms.html` + `forms-<양식>.html` | 인쇄 양식 — 학년 세트·구구단·받아쓰기(초1~6)·한글·연산(문제 수·난이도·종류·세로셈)·한자/영단어·독서록(누적 목록표 포함)·계획표·기록/칭찬판/오답 노트·시계/화폐/모눈종이·시즌 준비표. `assets/forms.js`가 브라우저에서 생성하고 양식 한 장(세트는 묶음)만 인쇄/PDF 저장. 설정은 localStorage와 공유 주소에만 담기고 이름은 전송되지 않음 |
| `criteria.html` | 선별·확인 기준 — 배지 뜻, **웹사이트(광고 없음) vs 추천 유튜브 채널** 구분, 매주 링크 점검 준비 현황, 라이선스 |
| `404.html` | 없는 주소 안내 (GitHub Pages 가 자동 사용) |
| `sitemap.xml`, `robots.txt` | 검색엔진용 |
| `LICENSE` | 코드 MIT + 편집 콘텐츠 출처 표기 조건 |

> 페이지별 카드 수 합계는 127장입니다. EBSMath·EBSe·AI 펭톡·AI이솦·PhET·VlabON·한국민족문화대백과사전·통그라미·초등 스토리 한국사·EBSMath 유튜브·CrunchLabs·Mark Rober·용선생 클래스 13곳이 두 페이지 이상에 교차 수록되어 **고유 사이트 114곳**입니다.

## v2 기능 요약

1. **학년 빠른 선택** — 첫 화면에서 초1~2 / 초3~4 / 초5~6 / 중등 확장 카드를 누르면 해당 학년으로 필터링되어 목록으로 이동합니다.
2. **EBS 전용관 섹션을 아래로 이동** — 첫 화면에는 학년 선택과 목록이 먼저, EBS 전용관은 목록 아래에 위치합니다(`ebs.html`은 최상위 메뉴 유지).
3. **국내/해외** — 모든 카드에 `국내`·`해외` 배지, 지역 필터(전체·국내·해외).
4. **광고 배지 3단계** — `광고 없음` / `일부 광고` / `유튜브 · 일반 광고 가능`(`광고 없음만` 필터는 유튜브·일부 광고 제외).
5. **저장함 빈 상태 안내** — 과목 페이지에서 `저장함만` 결과가 0곳이고 다른 과목에 저장한 곳이 있으면 “이 과목에 저장한 곳이 없어요 (전체 저장함 N곳)” + **저장함 열기** 버튼을 보여 줍니다.
6. **키보드 접근성** — 닫힌 저장함 드로어에 `inert` + `visibility: hidden`, 열면 해제, 닫으면 포커스 복원.
7. **필터 URL 공유** — `?subject=history&grade=초5~6&format=영상&region=국내&no_login=1` 같은 쿼리로 필터 상태를 동기화합니다. 칩 클릭은 `history.pushState`라 뒤로가기로 이전 필터가 복원되고, 그 링크를 열면 같은 필터가 재현됩니다. 저장함은 `?savedList=id1,id2` 공유 링크로 다른 기기에 옮길 수 있습니다.
8. **검색 범위** — 이름·운영 기관·주소·소개·과목·학년·유형·지역·배지와 활용 팁까지 검색하되, 이름·설명 일치를 팁 일치보다 위에 정렬합니다.
9. **페이지별 검색 예시** — 홈 `예: 분수, 펭톡, 조선`, 역사·사회 `예: 조선, 연표, 경제, 지도` 등 결과가 갈리는 말로 안내합니다.
10. **빈 필터 칩 숨김** — 해당 페이지에 결과가 0곳인 학년·유형·지역 칩은 빌드 단계에서 만들지 않습니다.
11. **바로 목록 보기 ↓** — 홈·과목 페이지 상단에서 소개를 건너뛰고 목록으로 이동(모바일 강조).
12. **카드 열기 버튼 ≥44px** — 카드 하단에 큰 `사이트 열기` / `채널 열기` 버튼, 저장 버튼과 완전히 분리.
13. **용어 통일** — EBS 전용관 / 역사·사회 / 과학·자연·우주 / 수학·사고력 / 국어·독서·문해력 / 영어 / 코딩·디지털·예술을 내비·헤더·푸터·브레드크럼·제목까지 동일하게 사용.

## 원본 데이터 하나만 고치면 됩니다

- **`data/sites.json`** 이 유일한 원본입니다. 사이트 추가·삭제, 배지, 학년·유형 태그, 소개·활용 팁, 주말 코스, FAQ, 사이트 이름·도메인(`site.base_url`), 마지막 확인일(`site.last_verified`)이 모두 여기에 있습니다.
- **`tools/build.py`** 가 `data/sites.json` 을 읽어 모든 HTML·`sitemap.xml`·`robots.txt`·`404.html` 을 다시 생성합니다.

```bash
# 1) data/sites.json 수정 (사이트 추가, last_verified 갱신 등)
python3 tools/build.py          # 2) 정적 페이지 전체 재생성
python3 tools/check_links.py --report docs/link-verification-YYYY-MM-DD.md --json docs/link-verification-YYYY-MM-DD.json
python3 tools/e2e.py            # 3) 정적 검증 + Playwright E2E + 스크린샷
```

### 사이트 추가 예시 (`data/sites.json` → `sites` 배열)

```json
{
  "id": "my-new-site",
  "name": "사이트 이름",
  "url": "https://example.go.kr/",
  "cats": ["science"],
  "grades": ["초3~4", "초5~6"],
  "formats": ["영상", "읽을거리"],
  "cost": "무료",
  "login": "무가입 바로 열기",
  "official": true,
  "org": "운영 기관",
  "region": "국내",
  "ads": "광고 없음",
  "desc": "원문을 복사하지 않고 직접 쓴 1~2문장 소개.",
  "tip": "주말 15분, 아이와 무엇을 어떻게 해 볼지 구체적인 활용 팁."
}
```

- `cats`: `ebs`, `history`, `science`, `math`, `reading`, `english`, `creative` 중 하나 이상 (첫 번째가 카드의 대표 과목)
- `grades`: `유아 3~4세`, `유아 5~7세`, `초1~2`, `초3~4`, `초5~6`, `중등 확장`
- `formats`: `영상`, `퀴즈·실습`, `읽을거리`, `체험·게임`
- `cost`: `무료` | `부분 유료`
- `login`: `무가입 바로 열기` | `일부 로그인` | `무료 가입 필요`
- `region`: `국내` | `해외`
- `ads`: `광고 없음` | `일부 광고` | `유튜브 · 일반 광고 가능` (유튜브 채널은 절대 `광고 없음`으로 넣지 않습니다)
- `official`: `true` 이면 `공식·공공` 배지가 붙습니다.

### 도메인 바꾸기 (한 줄)

`data/sites.json` 의 `"base_url"` 값만 바꾸고 `python3 tools/build.py` 를 다시 실행하면
canonical·Open Graph·JSON-LD·`sitemap.xml`·`robots.txt` 가 한 번에 바뀝니다.

```json
"base_url": "https://doowoki1.github.io/baeum-map/"
```

### 매주 월요일 자동 점검 등록

.github/workflows/check-links.yml` 이 매주 월요일 00:00 UTC(한국 시간 09:00)에
`tools/check_links.py` 를 실행합니다. `docs/check-links.workflow.yml` 은 같은 내용의 사본입니다.

### 마지막 확인일 갱신

1. 모든 URL 이 살아 있는지 `python3 tools/check_links.py --report docs/link-verification-YYYY-MM-DD.md --json docs/link-verification-YYYY-MM-DD.json` 로 확인
2. `data/sites.json` 의 `site.last_verified` 를 새 날짜로 변경
3. `python3 tools/build.py` → 카드의 `마지막 확인:` 배지·JSON-LD·sitemap 이 한 번에 갱신
4. `tools/e2e.py` 의 `2026-12-26` 날짜 표기도 새 날짜로 맞춥니다.

## 라이선스

- 코드(HTML·CSS·JS·빌드·점검 도구): **MIT**
- 사이트 소개·활용 팁·과목별 안내 글: 배움지도가 직접 쓴 편집 콘텐츠 — 인용 시 출처(배움지도) 표기
- 자세한 내용은 [`LICENSE`](LICENSE) 참고. 외부 사이트 이름·상표·콘텐츠의 권리는 해당 기관에 있습니다.

## 측정 등록 방법 (GA4 · Search Console) — 자리 준비됨, 아직 꺼짐

코드에는 측정 자리가 준비돼 있지만 **측정 ID가 비어 있어 지금은 스크립트도, 전송도 없습니다.**
켜려면 사이트 소유자(위원님) 계정으로 아래 순서대로 하시면 됩니다.

1. **GA4 속성 만들기** (<https://analytics.google.com>): 계정·속성 생성 → 웹 데이터 스트림에 `https://doowoki1.github.io/baeum-map/` 입력 → 측정 ID(`G-XXXXXXXXXX`) 확인.
2. **측정 ID 전달**: ID를 알려 주시면 `tools/build.py` 맨 위 `GA_MEASUREMENT_ID = ""`에 넣고 다시 빌드·배포합니다. (직접 넣으셔도 됩니다 — 그 한 줄만 채우고 `python3 tools/build.py` 실행)
3. **Search Console 인증** (<https://search.google.com/search-console>): 속성 추가 → URL 접두어 `https://doowoki1.github.io/baeum-map/` 입력 → HTML 태그 인증 코드(`content="..."` 안의 값)를 전달. `tools/build.py`의 `SEARCH_CONSOLE_VERIFICATION`에 넣으면 인증 메타 태그가 들어갑니다. 인증 후 Sitemaps 메뉴에 `sitemap.xml` 제출.
4. **켜진 뒤 확인**: GA4 실시간 보고서에서 본인 접속이 잡히는지, 아래 이벤트가 들어오는지 확인합니다.
   - `select_age` (나이 선택 — grade, source: age_card/age_switch/grade_filter)
   - `select_subject` (과목 칩 — subject, grade, source: first3/list_filter)
   - `click_first3` (홈 결과·오늘 저녁 10분 클릭 — site_id, site_name, subject, grade, rank)
   - `select_level` (방식 칩 — level, subject, grade)
   - `share` (공유 — method: web_share/copy_link/saved_list)
   - `save_site` (저장/해제 — site_id, action: save/unsave)
5. **개인정보 문구**: GA4를 켜면 방문자 데이터가 Google로 전송되므로, 이 README 첫머리의 "추적 없음" 문구와 선별 기준 페이지 안내를 함께 고쳐야 합니다.
