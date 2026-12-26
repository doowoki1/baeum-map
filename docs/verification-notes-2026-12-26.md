# 배움지도 — v2 사이트 검증 기록 (2026-12-26)

- 대상: `data/sites.json` 수록 **114곳** — 자체 웹사이트 **88곳** + 추천 유튜브 채널 **26곳** (국내 61 · 해외 53, 페이지별 카드 127장)
- 자동 점검 보고서: [`link-verification-2026-12-26.md`](link-verification-2026-12-26.md) · 원본 JSON [`link-verification-2026-12-26.json`](link-verification-2026-12-26.json)
- 결과: **정상 112곳 · 수동 확인 2곳(British Council 2곳, 아래 별도 검증) · 깨진 링크 0곳**

## 1. HTTP 점검 방법

`python3 tools/check_links.py --report docs/link-verification-2026-12-26.md --json docs/link-verification-2026-12-26.json --workers 10 --timeout 15 --retries 1` 로 114개 주소를 하나씩 실제 GET 요청했다(브라우저와 같은 UA, 리다이렉트 추적).

- 200~399 응답 112곳 → 정상 (YouTube 채널·EBS 프로그램 페이지 포함)
- 403(자동 차단) 2곳 → British Council LearnEnglish Kids / Teens
- 404·5xx·DNS 실패·시간 초과 **0곳**

### British Council 2곳에 대한 추가 검증

Akamai 가 이 작업 환경의 자동 요청을 403(Access Denied)으로 막는다. 같은 날짜(2026-12-26) 웹 페이지 fetch 도구로 두 주소의 실제 페이지 내용을 열어 확인했다.

| 사이트 | URL | 확인된 내용 |
| --- | --- | --- |
| LearnEnglish Kids (British Council) | https://learnenglishkids.britishcouncil.org/ | 제목 `Home | LearnEnglish Kids`. "free online games, songs, stories and activities for children" 문구 확인 |
| LearnEnglish Teens (British Council) | https://learnenglishteens.britishcouncil.org/ | 제목 `British Council LearnEnglish Teens | Free resources for teens...`. 무료 학습 자료 안내 확인 |

## 2. 광고 배지 판정 (`광고 없음` / `일부 광고` / `유튜브 · 일반 광고 가능`)

| 배지 | 판정 근거 | 수 |
| --- | --- | --- |
| 광고 없음 | 페이지 HTML과 브라우저 네트워크 요청에서 제3자 광고 스크립트·배너 없음(Google Analytics·Gtag·카카오픽셀 같은 추적 태그는 광고 배너로 보지 않음) | 79곳 |
| 일부 광고 | 내용은 유용하지만 브라우저로 열었을 때 광고 네트워크 요청(googlesyndication·adsbygoogle·doubleclick·adservice·mediavine 등)이 확인됨 | 9곳 |
| 유튜브 · 일반 광고 가능 | 유튜브 채널 — 플랫폼 특성상 영상 앞뒤·중간에 일반 광고가 붙을 수 있어 `광고 없음`으로 표기하지 않음. `광고 없음만` 필터에서 제외 | 26곳 |

**일부 광고(9곳)**: Seterra(GeoGuessr), WorldAtlas, Ducksters, National Geographic Kids, Exploratorium, Math is Fun, Toy Theater, Tate Kids, Oxford Owl — Playwright Chromium 으로 페이지를 열어 광고 요청을 확인했다.

**Playwright 로 광고 없음 확인(광고 요청 없음)**: BBC Bitesize, PBS Kids, GeoGebra, ESA Kids, CK-12, Chrome Music Lab, ScratchJr, Blockly Games, ICDL(childrenslibrary.org), Project Gutenberg, Open Middle, Illuminations, Unite for Literacy, Google Earth(더블클릭 마커는 Gtag 추적만), KDI 경제교육정보센터(Gtag·전환 태그만), 국립민속박물관 어린이박물관, 국가유산포털, e뮤지엄, 국가기록포털, 어린이 법제처, 어린이국회(카카오픽셀), 통그라미, SGIS, 한국은행 경제교육(카카오픽셀), 한반도의 생물다양성(카카오픽셀).

**유튜브 채널(26곳)**: EBS 키즈·EBS 다큐·EBS Learning·EBSMath 유튜브·공부방찐천재·코코보라·최태성 초등TV·사물궁이 잡학지식·수상한생선·지니스쿨 역사·국립과천과학관·CrunchLabs·SmarterEveryDay·The Action Lab·Stuff Made Here·Science Max·Crash Course Kids·SciShow Kids·TED-Ed·Kurzgesagt·Mark Rober·Numberphile·Math Antics·Art for Kids Hub·Homeschool Pop·FreeSchool.
모두 채널 URL이 HTTP 200으로 응답했고, 채널 이름·설명·구독자 수를 검색 결과로 확인했다. 카드마다 재생목록 위주·부모 동반 시청·해부/위험 장면 주의 등 시청 팁을 넣었다.

### EBS 무료 프로그램 확인

| 프로그램 | URL | 확인 내용 |
| --- | --- | --- |
| 어린 철학자 | https://home.ebs.co.kr/littlephilo/main | EBS 공식 프로그램 페이지. 다시보기 목록 공개. 로그인 없이 재생하면 "맛보기 재생 중" 안내 → 전체 시청에는 무료 EBS 로그인 필요 |
| 초등 스토리 한국사 | https://primary.ebs.co.kr/course/view?courseId=10016271 | EBS 초등 강좌 페이지. 총 24강(완강), 무료, 학습신청(로그인) 필요 |
| 위대한 수업 그레이트 마인즈 | https://home.ebs.co.kr/greatminds/index | EBS 강연 프로그램 페이지. 다시보기 목록·자막 공개. 시청에 EBS 로그인 필요, 일부 시즌 구독 안내 가능 |
| 천하무적 한자 900 | https://primary.ebs.co.kr/course/view?courseId=10001543 | EBS 초등 강좌 페이지(총 217강, 완강), 무료, 학습신청(로그인) 필요 |
| EBS 키즈 | https://www.youtube.com/EBSKids | EBS 공식 어린이 유튜브 채널(구독자 약 505만) |

### `결제 전 무료부터 확인하세요` 안내

`ebs.html` 상단(`#free-first`)과 EBS 전용관 팁 카드에 시즌·기간 문구 없이(상시 적용) "지식채널e·위대한 수업·어린 철학자·EBS 초등 같은 무료(또는 무료 로그인) 콘텐츠를 먼저 보고, EBS Play+(오디오어학당·다큐·애니키즈 등) 유료 구독이 정말 필요한지 결정하세요"라는 안내를 넣었다.

## 3. 이번 v2에서 정리·제외한 곳

### 현장 방문·예약 안내가 중심이라 제외 (온라인 전용 콘텐츠만 유지)

| 제외한 곳 | 이유 |
| --- | --- |
| 국립중앙박물관 본관 (`museum.go.kr/MUSEUM`) | 관람 안내 중심. 온라인 유물·소장품은 e뮤지엄(전국 국립·공립·사립 박물관 소장품 통합검색)으로 대체 |
| 국립중앙박물관 어린이박물관 (`museum.go.kr/CHILD`) | 현장 체험·예약 중심 |
| 국립중앙과학관 (`science.go.kr`) | 전시·관람 안내 중심 |
| 국립과천과학관 웹 (`sciencecenter.go.kr`) | 현장 안내 중심 — 공식 유튜브 채널(`@gnsmscience`)만 온라인 영상 콘텐츠로 수록 |
| 국립어린이과학관 웹 (`sciencecenter.go.kr/csc`) | 현장 체험·예약 중심 |
| 국립국악원 웹 (`gugak.go.kr`) | 공연·관람 안내 중심 |
| 국사편찬위원회 기관 홈 (`history.go.kr`) | 우리역사넷·조선왕조실록·한국사데이터베이스와 중복되는 기관 홈 |
| 국립한글박물관 (`hangeul.go.kr`) | 공사로 휴관 안내, 온라인 학습 콘텐츠 확인 어려움 |

**유지**: e뮤지엄(전국 박물관 소장품 통합검색), 국립민속박물관 어린이박물관 온라인(`nfm.go.kr/kids`, 영상·학습자료·활동지), 국립현대미술관 디지털미술관(`mmca.go.kr/digitals/digitalMain.do`, 온라인 전시·VR·어린이 교육 영상), 독립기념관(`i815.or.kr`, 디지털기념관·교육 자료).

### 후보로 검토했지만 넣지 않은 곳 (접속 불가·차단·부적합)

| 후보 | 사유 |
| --- | --- |
| CIA World Factbook | 2026-12-26 접속 시 "Farewell" 종료 안내 페이지로 이동 → 제외 |
| Science Buddies / Science News Explores | 자동 요청 403 차단으로 페이지 내용·광고 확인 불가 → 제외 |
| CS Unplugged | HTTP 503 → 제외 |
| MetKids (Metropolitan Museum) | Vercel 보안 검문(차단)으로 확인 불가 → 제외 |
| Reading Bear | SSL 인증서 오류로 브라우저·스크립트 접속 실패 → 제외 |
| VWorld (`vworld.kr`) | 연결 종료 → 제외 |
| 국립고궁박물관 (`gogung.go.kr`) | 응답 시간 초과 → 제외 |
| 어린이 법제처 구 주소 `kids.moleg.go.kr` | 연결 거부 → 공식 `www.moleg.go.kr/child/` 로 수록 |
| 어린이국회 구 주소 `kids.assembly.go.kr` | DNS 실패 → 공식 `child.assembly.go.kr/child/main/main.do` 로 수록 |
| 통그라미 `tonggram.kr` | DNS 실패 → 공식 `tong.mods.go.kr/front/main/main.do` 로 수록 |
| 한국은행 `bok.or.kr/edu/...` | 404 → 공식 `bok.or.kr/portal/main/contents.do?menuNo=201039` 로 수록 |
| 책열매·지식의 샘 (`*.edunet.net`) | DNS 실패 → 제외 |
| e학습터 | 2026-02-28 서비스 종료 확인 → 제외 |
| e뮤지엄·국립중앙박물관 등 | e뮤지엄은 전국 박물관 소장품 통합검색 사이트로 소개문 정정 |
| 미래엔·금융감독원 등 교재·금융 일반 채널 | 초등 전용 콘텐츠 비중이 낮거나 교재 홍보 성격이 강해 제외 |
| 하나언니 동화 채널 등 개인 동화 채널 | 자체 상품 홍보가 섞여 공공·기관 중심 원칙에서 제외 |

## 4. 로그인·요금 배지 판정 기준

| 배지 | 판정 근거 |
| --- | --- |
| 무료 / 부분 유료 | 페이지의 요금·결제 안내 확인. `부분 유료`: EBS 중학(중학프리미엄 유료 강좌 혼재), Starfall(유료 membership 안내), 용선생 클래스(영상 강의는 도서 쿠폰·이용권 필요) |
| 무가입 바로 열기 | 로그인 없이 핵심 콘텐츠 열람 가능. 예약·신청·저장만 로그인인 경우 이 배지로 두고 카드 팁에 명시 |
| 일부 로그인 | 강좌 수강·진도 저장·작품 제출 등 핵심 학습 흐름 일부에 계정 필요 |
| 무료 가입 필요 | AI 펭톡 — 시작부터 무료 회원가입 필요 |
| 공식·공공 | 정부·공공기관·학교·EBS·공영방송·비영리 기관 공식 사이트. 유튜브 채널은 운영 주체가 공공·공영이면 표시(예: EBS 키즈·국립과천과학관·PBS Kids), 개인·민간 채널은 미표시 |

## 5. 재현 방법

```bash
# 1) 사이트 데이터에서 모든 주소 다시 점검
python3 tools/check_links.py --workers 10 --timeout 15 --retries 1 \
  --report docs/link-verification-2026-12-26.md --json docs/link-verification-2026-12-26.json

# 2) 페이지 다시 생성
python3 tools/build.py

# 3) 브라우저 E2E·스크린샷
python3 tools/e2e.py
```
