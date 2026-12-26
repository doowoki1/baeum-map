# 배움지도 — 사이트 검증 기록 (2026-12-26)

- 대상: `data/sites.json` 수록 **57곳** (EBS 전용관 8곳 포함, 페이지별 카드는 중복 수록 7곳 포함 64장)
- 자동 점검 보고서: [`link-verification-2026-12-26.md`](link-verification-2026-12-26.md) · 원본 JSON [`link-verification-2026-12-26.json`](link-verification-2026-12-26.json)
- 결과: **정상 55곳 · 수동 확인 2곳(British Council, 아래 별도 검증) · 깨진 링크 0곳**

## 1. HTTP 점검 방법

`python3 tools/check_links.py --report ...` 로 57개 주소를 하나씩 실제 GET 요청했다(브라우저와 같은 UA, 리다이렉트 추적, 실패 시 1회 재시도).

- 200~399 응답 55곳 → 정상
- 403(자동 차단) 2곳 → British Council LearnEnglish Kids / Teens
- 404·5xx·DNS 실패·시간 초과 0곳

### British Council 2곳에 대한 추가 검증

Akamai 가 이 작업 환경의 자동 요청을 403(Access Denied)으로 막아 HTTP 스크립트에서는 '수동 확인 필요'로 남는다. 같은 날짜(2026-12-26) 웹 페이지 fetch 도구로 두 주소의 실제 페이지 내용을 열어 확인했다.

| 사이트 | URL | 확인된 내용 |
| --- | --- | --- |
| LearnEnglish Kids (British Council) | https://learnenglishkids.britishcouncil.org/ | 페이지 제목 `Home | LearnEnglish Kids`. "free online games, songs, stories and activities for children", 부모용 안내 글 존재 확인 |
| LearnEnglish Teens (British Council) | https://learnenglishteens.britishcouncil.org/ | 페이지 제목 `British Council LearnEnglish Teens | Free resources for teens...`. reading·writing·listening·grammar·vocabulary·games 무료 제공 문구 확인 |

두 사이트 모두 로그인 없이 핵심 콘텐츠를 볼 수 있고 광고 배너는 확인되지 않아 `무가입 바로 열기 · 무료 · 광고 없음 · 공식·공공`으로 분류했다. 분기 자동 점검에서 403이 나오면 워크플로는 실패하지 않고 '수동 확인 필요' 경고만 남긴다.

## 2. 브라우저(Playwright Chromium)로 별도 확인한 동적 페이지

JavaScript로 화면이 그려지는 곳은 headless Chromium으로 직접 열어 제목·본문·로그인 표시를 확인했다.

| 사이트 | 최종 주소 | 화면 제목 | 확인 메모 |
| --- | --- | --- | --- |
| EBSe | https://www.ebse.co.kr/apps/main/main.do | EBS English | 편성표·학년별 강좌 목록·로그인/회원가입 표시 확인 |
| 칸아카데미 한국어 | https://ko.khanacademy.org/ | 칸아카데미 \| 무료 온라인 강의, 수업 및 연습문제 | 무료 표시 확인, 연습·진도 저장은 로그인 |
| e뮤지엄 | https://www.emuseum.go.kr/m/main | 국립중앙박물관 e뮤지엄 | 유물 감상 가능, 로그인 메뉴 존재 |
| 국가유산포털 | https://www.heritage.go.kr/main/ | 국가유산포털 | 유산 검색·정보 열람 |
| 국가유산청 | https://www.khs.go.kr/main.html | 국가유산청 | 공식 기관 페이지 |
| 국립중앙과학관 | https://www.science.go.kr/mps/index.do | 국립중앙과학관 | 전시·교육 안내, 예약은 로그인 |
| 국립과천과학관 | https://www.sciencecenter.go.kr/gnsm/ | 국립과천과학관 | 전시·체험 안내 |
| 국립어린이과학관 | https://www.sciencecenter.go.kr/csc/ | 국립어린이과학관 | 어린이 체험관 안내 |
| 독서로 | https://read365.edunet.net/ | 독서로 | 독후활동·퀴즈는 에듀넷 로그인, 도서 검색·추천은 열람 |
| 스크래치 | https://scratch.mit.edu/ | Scratch - Imagine, Program, Share | 작품 감상 무가입, 만들기·공유는 가입 |
| 에듀넷 티-클리어 | https://www.edunet.net/main | 에듀넷 | 학습자료 열람, 자료 이용·개인화는 로그인 |
| AskMath | https://askmath.kosac.re.kr/main.do | ASKMATH | 수학 진단·수학놀이 무료, 결과 저장은 로그인 |
| 문화포털 | https://www.culture.go.kr/portal/main/main.do | 문화포털 | 공공 문화 정보(참고 확인) |

## 3. 로그인·요금·광고 배지 판정 기준

| 배지 | 판정 근거 |
| --- | --- |
| 무료 / 부분 유료 | 페이지의 요금·결제 안내 확인. `부분 유료` 2곳: EBS 중학(중학프리미엄 유료 강좌 혼재), Starfall(유료 membership 안내 존재) |
| 무가입 바로 열기 (42곳) | 로그인 없이 핵심 콘텐츠 열람 가능. 예약·신청·저장만 로그인인 경우 이 배지로 두고 카드 팁에 명시 |
| 일부 로그인 (14곳) | 강좌 수강·진도 저장·작품 제출 등 핵심 학습 흐름 일부에 계정 필요 (EBS 초등·EBSMath·EBSe·AI이솦·VlabON·칸아카데미·알지오매스·독서로·엔트리·스크래치·에듀넷·Code.org·비버챌린지·EBS 중학) |
| 무료 가입 필요 (1곳) | AI 펭톡 — 페이지에서 '로그인이 필요한 서비스' 안내 확인 |
| 광고 없음 (57곳) | 페이지 HTML에서 adsbygoogle·googlesyndication·adfit(배너)·doubleclick 광고 슬롯 등 제3자 광고 스크립트가 발견되지 않음. EBS 일부 페이지의 KakaoPixel·Cambridge의 리마케팅 태그는 추적 픽셀이며 광고 배너가 아니어서 Cambridge는 목록에서 제외하고 EBS는 유지 |
| 공식·공공 (51곳) | 정부·공공기관·EBS·학교/도서관·박물관·과학관·비영리/대학 기관 공식 사이트 여부 확인 |

## 4. 제외한 후보 (실패·부적합)

| 후보 | 사유 |
| --- | --- |
| e학습터 (`cls.edunet.net`, `cls4.edunet.net`) | 2026-02-28 서비스 종료 확인, DNS 미응답 → 제외 |
| EBS 클립뱅크 (`clipbank.ebs.co.kr`) | DNS 미응답 → 제외 |
| 독서교육종합지원시스템 (`reading.kedi.re.kr`) | 2024년 '독서로'로 통합·종료, DNS 미응답 → 제외 |
| EBS AI 펭톡 구 주소 (`pengtalk.ebs.co.kr`) | DNS 미응답 → 공식 `pengtalk-student.ebse.co.kr` 로 수록 |
| 기상교육포털 (`edu.kma.go.kr`) | DNS 미응답 → 제외 |
| 국립민속박물관 어린이 구 주소 (`kids.nfm.go.kr`) | DNS 미응답 → 공식 `www.nfm.go.kr/kids/` 로 수록 |
| 국가유산청 구 주소 (`cha.go.kr`) | DNS 미응답 → 공식 `www.khs.go.kr` 로 수록 |
| 소프트웨어야 놀자 (`softwareya.co.kr`) | DNS 미응답 → 제외 |
| EBSi (`ebsi.co.kr`) | 고등학생 전용이라 초등 가이드에서 제외 |
| Cambridge English (`cambridgeenglish.org`) | 페이지에 Google 리마케팅·전환 픽셀 존재, 상업 시험 홍보 성격 → 제외 |

## 5. 재현 방법

```bash
# 1) 사이트 데이터에서 모든 주소 다시 점검
python3 tools/check_links.py --report docs/link-verification-YYYY-MM-DD.md --json docs/link-verification-YYYY-MM-DD.json

# 2) 페이지 다시 생성
python3 tools/build.py

# 3) 브라우저 E2E·스크린샷
python3 tools/e2e.py
```
