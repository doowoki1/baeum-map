# 배움지도 — 부모가 고른 초등 무료 학습 사이트

부모님이 아이에게 열어 줄 **초등 무료 학습 사이트 57곳**(EBS 전용관 8곳 포함)을
무료·가입 여부·광고 없음·공식·공공 여부와 **마지막 확인일(2026-12-26)** 로 정리한
정적 한국어 가이드 사이트입니다.

- 사이트 주소(예정): <https://doowoki1.github.io/baeum-map/>
- 저장소: <https://github.com/doowoki1/baeum-map>
- 서버 없음 · 회원가입 없음 · 추적 없음 · 외부 폰트/스크립트 없음 (HTML/CSS/JS 100% 자체 호스팅)

## 페이지 구성

| 파일 | 내용 |
| --- | --- |
| `index.html` | 홈 — 히어로, **EBS 전용관 섹션(`#ebs-hub`)**, 주말 15분 코스, 검색·다중 필터, FAQ |
| `ebs.html` | **EBS 전용관** — EBS 초등·EBSMath·EBSe·AI 펭톡·AI이솦·지식채널e·다큐프라임·EBS 중학 (8곳) + 비교표 |
| `history.html` | 역사·사회 (11곳) |
| `science.html` | 과학·자연·우주 (12곳) |
| `math.html` | 수학·사고력 (9곳) |
| `reading.html` | 국어·독서·문해력 (8곳) |
| `english.html` | 영어 (6곳) |
| `creative.html` | 코딩·디지털·예술 (10곳) |
| `criteria.html` | 선별·확인 기준 — 배지 뜻, 확인 방법, 분기 자동 점검, 정정 요청 |
| `404.html` | 없는 주소 안내 (GitHub Pages 가 자동 사용) |
| `sitemap.xml`, `robots.txt` | 검색엔진용 |

> 페이지별 카드 수 합계는 64장입니다. EBSMath·EBSe·AI 펭톡·AI이솦·PhET·VlabON·한국민족문화대백과사전 7곳은 두 페이지에 교차 수록되어 **고유 사이트는 57곳**입니다.

## 원본 데이터 하나만 고치면 됩니다

- **`data/sites.json`** 이 유일한 원본입니다. 사이트 추가·삭제, 배지(무료/로그인/공식), 학년·유형 태그, 소개·활용 팁, 주말 코스, FAQ, 사이트 이름·도메인(`site.base_url`), 마지막 확인일(`site.last_verified`)이 모두 여기에 있습니다.
- **`tools/build.py`** 가 `data/sites.json` 을 읽어 모든 HTML·`sitemap.xml`·`robots.txt`·`404.html` 을 다시 생성합니다.

```bash
# 1) data/sites.json 수정 (사이트 추가, last_verified 갱신 등)
python3 tools/build.py          # 2) 정적 페이지 전체 재생성
python3 tools/check_links.py    # 3) 모든 URL HTTP 점검 (선택)
python3 tools/e2e.py            # 4) 정적 검증 + Playwright E2E + 스크린샷 (선택)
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
  "desc": "원문을 복사하지 않고 직접 쓴 1~2문장 소개.",
  "tip": "주말 15분, 아이와 무엇을 어떻게 해 볼지 구체적인 활용 팁."
}
```

- `cats`: `ebs`, `history`, `science`, `math`, `reading`, `english`, `creative` 중 하나 이상 (첫 번째가 카드의 대표 과목)
- `grades`: `초1~2`, `초3~4`, `초5~6`, `중등 확장`
- `formats`: `영상`, `퀴즈·실습`, `읽을거리`, `체험·게임`
- `cost`: `무료` | `부분 유료`
- `login`: `무가입 바로 열기` | `일부 로그인` | `무료 가입 필요`
- `official`: `true` 이면 `공식·공공` 배지가 붙습니다.

### 도메인 바꾸기 (한 줄)

`data/sites.json` 의 `"base_url"` 값만 바꾸고 `python3 tools/build.py` 를 다시 실행하면
canonical·Open Graph·JSON-LD·`sitemap.xml`·`robots.txt` 가 한 번에 바뀝니다.

```json
"base_url": "https://doowoki1.github.io/baeum-map/"
```

### 마지막 확인일 갱신

1. 모든 URL 이 살아 있는지 `python3 tools/check_links.py --report docs/link-verification-YYYY-MM-DD.md` 로 확인
2. `data/sites.json` 의 `site.last_verified` 를 새 날짜(예: `2027-01-05`)로 변경
3. `python3 tools/build.py` → 카드의 `마지막 확인:` 배지·JSON-LD·sitemap 이 한 번에 갱신

## 기능

- **검색**: 사이트 이름·주소·소개·활용 팁·과목·학년·유형·배지 문구를 클라이언트에서 즉시 검색 (여러 단어 AND)
- **다중 필터**: 과목(홈) · 학년 · 유형 · `무가입만` · `광고 없음만` · `공공·공식만` · `저장함만` — 동시에 조합 가능, `필터 초기화`, 결과 수 표시
- **우리 아이 저장함**: 카드의 [저장] → 헤더 저장함(개수) → 오른쪽 드로어 목록 → `저장함만` 필터.
  `localStorage` 키 `baeummap:saved:v1` 에만 저장되며 서버로 전송되지 않습니다. 새로고침·재방문에도 유지, 다른 탭과 동기화.
- **주말 15분 코스**: 초1~2 호기심 / 초3~4 역사·과학 첫걸음 / 초5~6 자기주도 / 주말 영어 말하기 — 각 3단계, 실제 검증된 사이트로 연결
- **반응형**: 390px 모바일(1열, 메뉴 토글, 드로어) ↔ 1280px 데스크톱. 모든 페이지에서 가로 넘침 없음
- **접근성**: 건너뛰기 링크, `aria-pressed` 필터·저장 버튼, `aria-live` 결과 수, 드로어 `role=dialog`+포커스 트랩+ESC 닫기, `prefers-reduced-motion`

## SEO 기반

- 페이지별 `<title>` ≤ 40자, `<meta name="description">` ≤ 80자 (`tools/build.py` 가 빌드 시 자동 검증)
- `<link rel="canonical">`, Open Graph(`assets/og-image.png` 1200×630), Twitter 카드
- JSON-LD: 홈 `WebSite` + `CollectionPage`(ItemList 57) + `BreadcrumbList` + `FAQPage`
  / 과목 페이지 `CollectionPage`(ItemList) + `BreadcrumbList` + `FAQPage` / 기준 `WebPage` + `BreadcrumbList`
- `sitemap.xml`, `robots.txt`, `.nojekyll`
- 카드 HTML 을 빌드 시점에 서버 렌더링 → JavaScript 없이도 전체 콘텐츠가 검색엔진에 노출됨

## 링크 점검

### 로컬·수동

```bash
python3 tools/check_links.py --report docs/link-verification-YYYY-MM-DD.md --json docs/link-verification-YYYY-MM-DD.json
```

- 200~399 → 정상 / 401·403·429 → **수동 확인 필요**(자동 차단 경고, 실패 아님) / 404·410·5xx·DNS 실패·시간 초과 → **깨진 링크**(실패)
- 실패 시 재시도(기본 2회), 브라우저 UA 가 막히면 간단한 UA 로 한 번 더 확인
- `last_verified` 가 120일을 넘으면 '갱신 필요' 경고
- 결과는 콘솔 + Markdown/JSON + GitHub Actions 작업 요약(`$GITHUB_STEP_SUMMARY`)

### 분기별 자동 점검 — `.github/workflows/check-links.yml`

- 일정: `cron: '0 0 1 1,4,7,10 *'` — 매 분기 첫날 00:00 UTC(한국 09:00), 수동 실행(`workflow_dispatch`)도 가능
- Python 3.12 표준 라이브러리만 사용, `data/sites.json` 전체 URL 확인
- 보고서를 `link-check-report` artifact 로 업로드, 깨진 링크가 있으면 워크플로 실패로 알림
- 2026-12-26 기준 실행 결과: **정상 55 · 수동 확인 2(British Council 403 자동 차단, 웹 fetch 로 내용 확인) · 깨진 링크 0** → [`docs/link-verification-2026-12-26.md`](docs/link-verification-2026-12-26.md)

> **워크플로 파일 등록 안내** — GitHub App 토큰에는 `workflows` 권한이 없어 `.github/workflows/check-links.yml` 은 자동 push 되지 않았습니다. 저장소 웹 화면에서 **Add file → Create new file** 로 `.github/workflows/check-links.yml` 을 만들고, 같은 내용이 들어 있는 [`docs/check-links.workflow.yml`](docs/check-links.workflow.yml) 을 붙여 넣어 commit 하면 됩니다. (Actions 탭에서 `Quarterly link check` → Run workflow 로 바로 한 번 시험 실행할 수 있습니다.)

## 검증 기록

- `docs/link-verification-2026-12-26.md` / `.json` — 57개 URL HTTP 점검 원본
- `docs/verification-notes-2026-12-26.md` — 브라우저로 확인한 동적 페이지, 배지 판정 근거, 제외한 후보
- `docs/e2e-report-2026-12-26.txt` — 정적 검사 + Playwright E2E 전체 PASS/FAIL 로그
- `docs/screenshots/` — 데스크톱(홈 히어로·EBS 섹션·과목/필터·ebs.html·역사 페이지·기준)과 모바일 390px 스크린샷

### E2E 검사 항목 (`tools/e2e.py`)

- 데이터 57곳·EBS 8곳, title/description 길이, canonical, OG, h1, JSON-LD, sitemap/robots
- 모든 카드의 배지·활용 팁·마지막 확인일·저장 버튼, 외부 링크 `target=_blank rel=noopener`, 외부 리소스 0
- 내부 링크·앵커·에셋 존재, 카드 수(홈 57 / ebs 8 / history 11 / science 12 / math 9 / reading 8 / english 6 / creative 10)
- 10개 페이지 브라우저 로드: 콘솔 오류 0 · 실패 요청 0 · 가로 넘침 없음
- 검색(분수/역사/주말/없는 검색어→빈 상태→초기화), 다중 필터(과목+학년+무가입+유형), 토글(광고 없음/공공·공식/저장함), 과목 칩 EBS
- 저장 → 새로고침 유지 → 드로어 표시 → ESC 닫기 → 저장함만 필터 → 저장 취소 → 새로고침 후에도 0
- 모바일 390px: 10개 페이지 overflow 없음, 메뉴 토글, 저장함 드로어 화면 안 표시
- 최종 스크린샷 18장 자동 캡처

## 디자인·저작권 원칙

- 부모용 편집 디자인: 따뜻한 미색 배경 `#fafaf7`, 깊은 숲색 `#1e3a34`, 세이지·앰버 배지
- **제3자 로고·스크린샷 사용 안 함** — 모든 아이콘·지도 일러스트·OG 이미지는 직접 제작한 SVG/PNG
- 사이트 소개문과 활용 팁은 원문 복사 없이 직접 작성
- 아동용 만화 UI가 아닌 부모용 안내서 → 아동 대상 광고 정책과 무관한 읽을거리 사이트로 포지셔닝

## GitHub Pages 배포

1. 저장소 `main` 브랜치 루트에 이 폴더 내용이 push 되어 있습니다(commit `ee6d8c7` 이후).
2. GitHub → **Settings → Pages → Build and deployment** 에서
   **Source: Deploy from a branch**, **Branch: `main` / `/ (root)`** 선택 → Save
   (Pickle 의 GitHub App 토큰에는 Pages 설정 권한이 없어 `POST /pages` API 는 403 을 반환하므로, 이 한 번의 설정은 저장소 소유자가 웹에서 해 주어야 합니다.)
3. 1~2분 뒤 <https://doowoki1.github.io/baeum-map/> 에서 확인합니다. `.nojekyll` 파일이 있어 Jekyll 처리 없이 그대로 배포됩니다.
4. 배포 후 Google Search Console·네이버 서치어드바이저에 `sitemap.xml` 을 제출하면 됩니다.

## 면책

- 외부 사이트의 내용·요금·로그인 정책은 예고 없이 바뀔 수 있습니다. 결제·가입 전에는 해당 사이트에서 한 번 더 확인하세요.
- 배움지도는 어떤 학습 사이트와도 제휴·광고·후원 관계가 없습니다.
- 어린이 이용은 부모와 함께, 시간을 정해 두고 하도록 안내합니다.
