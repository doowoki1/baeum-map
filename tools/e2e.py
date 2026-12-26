#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""배움지도 — 정적 검증 + Playwright E2E + 스크린샷 (v3: DOM 경량화·국어 추천 정렬).

    python3 tools/e2e.py

로컬 http.server 로 사이트를 띄운 뒤
- 데이터/HTML/JSON-LD/내부 링크/외부 자산 정적 검사 (첫 화면 정적 카드 슬라이스 포함)
- 초기 index.html DOM 노드·HTML 크기·숨김 article 수 (경량화 회귀 방지)
- 홈·EBS·과목 6종·기준·404 페이지 브라우저 검사 (콘솔 오류 0, 실패 요청 0, 가로 넘침 0)
- 기능 검사: '더 보기' 지연 렌더링, 검색(활용 팁 제외), 다중 필터·URL 공유, 저장함·드로어 inert,
  첫 3곳 지연 렌더링(나이별·과목별, 국어 추천 정렬 포함), 체크리스트 인쇄, 카드 44px 열기 버튼
- 모바일 390px 오버플로 0
- docs/screenshots/ 최종 스크린샷 캡처
"""
import functools
import http.server
import json
import re
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"
REPORT = ROOT / "docs" / "e2e-report-2026-12-26.txt"
YT_ADS = "유튜브 · 일반 광고 가능"
PAGE_SIZE = 24

PAGES = [
    ("index.html", "home", "배움지도 | 부모가 고른 유아·초등 무료 학습 사이트"),
    ("ebs.html", "ebs", "EBS 전용관 초등·수학·영어·교양 | 배움지도"),
    ("history.html", "history", "역사·사회 초등 무료 학습 사이트 모음 | 배움지도"),
    ("science.html", "science", "과학·자연·우주 초등 무료 학습 사이트 | 배움지도"),
    ("math.html", "math", "수학·사고력 초등 무료 학습 사이트 | 배움지도"),
    ("reading.html", "reading", "국어·독서·문해력 초등 무료 사이트 모음 | 배움지도"),
    ("english.html", "english", "영어 초등 무료 학습 사이트 모음 | 배움지도"),
    ("creative.html", "creative", "코딩·디지털·예술 초등 무료 사이트 모음 | 배움지도"),
    ("criteria.html", "criteria", "선별·확인 기준 | 배움지도"),
    ("404.html", "404", "페이지를 찾을 수 없어요 | 배움지도"),
]
GRADE_NAMES = ["유아 3~4세", "유아 5~7세", "초1~2", "초3~4", "초5~6", "중등 확장"]
READING_TOP3_EXPECT = {
    "유아 3~4세": ["국립어린이청소년도서관", "EBS 키즈 (유아방송)"],
    "유아 5~7세": ["국립어린이청소년도서관", "국립한글박물관", "EBS 키즈 (유아방송)"],
    "초1~2": ["국립어린이청소년도서관", "독서로", "EBS 초등 문해력"],
    "초3~4": ["국립어린이청소년도서관", "독서로", "EBS 초등 문해력"],
    "초5~6": ["국립어린이청소년도서관", "독서로", "EBS 초등 문해력"],
    "중등 확장": ["Project Gutenberg", "한국민족문화대백과사전", "우리말샘"],
}
READING_REFERENCE_NAMES = ["표준국어대사전", "우리말샘", "국립국어원", "국립중앙도서관"]
SCIENCE_34_EXPECT = ["사이언스올", "국가환경교육통합플랫폼", "천문우주지식정보"]

fails = []
lines = []


def log(msg):
    print(msg, flush=True)
    lines.append(msg)


def check(cond, msg):
    log(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def ld_types(html_doc):
    out = []
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', html_doc, re.S):
        obj = json.loads(m.group(1))
        stack = [obj]
        while stack:
            cur = stack.pop()
            if isinstance(cur, dict):
                if "@type" in cur:
                    t = cur["@type"]
                    out.extend(t if isinstance(t, list) else [t])
                stack.extend(cur.values())
            elif isinstance(cur, list):
                stack.extend(cur)
    return out


def page_sites(data, kind):
    sites = data["sites"]
    if kind == "home":
        return list(sites)
    if kind in [c["id"] for c in data["categories"]]:
        return [s for s in sites if kind in s["cats"]]
    return []


def static_slice(data, kind):
    sites = data["sites"]
    if kind == "home":
        ebs = [s for s in sites if "ebs" in s["cats"]]
        subj = [s for s in sites if "ebs" not in s["cats"]]
        return subj[:PAGE_SIZE] + ebs[:PAGE_SIZE]
    if kind in [c["id"] for c in data["categories"]]:
        return page_sites(data, kind)[:PAGE_SIZE]
    return []


def counts_from_data(data):
    sites = data["sites"]
    cats = data["categories"]
    c = {
        "total": len(sites),
        "ebs": len([s for s in sites if "ebs" in s["cats"]]),
        "kr": len([s for s in sites if s["region"] == "국내"]),
        "gl": len([s for s in sites if s["region"] == "해외"]),
        "noads": len([s for s in sites if s["ads"] == "광고 없음"]),
        "yt": len([s for s in sites if s["ads"] == YT_ADS]),
        "open": len([s for s in sites if s["login"] == "무가입 바로 열기"]),
        "official": len([s for s in sites if s["official"]]),
    }
    c["adssome"] = c["total"] - c["noads"] - c["yt"]
    c["cards"] = {"home": len(sites)}
    for cat in cats:
        c["cards"][cat["id"]] = len([s for s in sites if cat["id"] in s["cats"]])
    return c


# ---------------------------------------------------------------------------
# static checks
# ---------------------------------------------------------------------------
def static_checks(data, c):
    site = data["site"]
    base = site["base_url"]
    sites = data["sites"]
    cats = data["categories"]
    ids = [s["id"] for s in sites]
    check(c["total"] == 164, f"데이터: 수록 사이트 164곳 (실제 {c['total']})")
    check(c["ebs"] == 18, f"데이터: EBS 전용관 18곳 (실제 {c['ebs']})")
    check(len(set(ids)) == len(ids), "데이터: 사이트 id 중복 없음")
    check(all(s["url"].startswith("https://") for s in sites), "데이터: 모든 URL https")
    check(all(s["region"] in ("국내", "해외") for s in sites), "데이터: 모든 카드 region 값 유효")
    check(all(s["ads"] in ("광고 없음", "일부 광고", YT_ADS) for s in sites), "데이터: 모든 카드 ads 값 유효")
    check(all(s.get("org") for s in sites), "데이터: 모든 카드에 운영 기관(org)")
    check(all(s["cost"] in ("무료", "부분 유료") for s in sites), "데이터: 요금 값 유효")
    check(all(s["login"] in ("무가입 바로 열기", "일부 로그인", "무료 가입 필요") for s in sites), "데이터: 로그인 값 유효")
    check(all(len(s["desc"]) >= 30 and len(s["tip"]) >= 15 for s in sites), "데이터: 모든 카드에 직접 쓴 설명·활용 팁")
    check(c["kr"] + c["gl"] == c["total"], f"데이터: 국내 {c['kr']} + 해외 {c['gl']} = 전체")
    check(c["noads"] + c["adssome"] + c["yt"] == c["total"],
          f"데이터: 광고 없음 {c['noads']} + 일부 광고 {c['adssome']} + 유튜브 {c['yt']} = 전체")

    for page, _, _ in PAGES:
        check((ROOT / page).exists(), f"파일 존재: {page}")
    for extra in ["sitemap.xml", "robots.txt", "assets/style.css", "assets/app.js", "assets/favicon.svg",
                  "assets/og-image.png", "data/sites.json", "tools/build.py", "tools/check_links.py",
                  "docs/check-links.workflow.yml", "LICENSE", "README.md"]:
        check((ROOT / extra).exists(), f"파일 존재: {extra}")

    w = read("docs/check-links.workflow.yml")
    check("cron: '0 0 * * 1'" in w and "Quarterly" not in w, "docs/check-links.workflow.yml: 매주 월요일 cron")
    if (ROOT / ".github/workflows/check-links.yml").exists():
        w2 = read(".github/workflows/check-links.yml")
        check("cron: '0 0 * * 1'" in w2, ".github/workflows/check-links.yml: 매주 월요일 cron")
        check(w2 == w, "check-links.yml 두 사본 내용 일치")

    # GA4: ID가 비어 있어 어떤 추적 스크립트도 없어야 한다
    build_py = read("tools/build.py")
    check('GA_MEASUREMENT_ID = ""' in build_py, "GA4: build.py GA_MEASUREMENT_ID 비어 있음(추적 없음)")
    check('SEARCH_CONSOLE_VERIFICATION = ""' in build_py, "GA4: build.py SEARCH_CONSOLE_VERIFICATION 비어 있음")

    for page, kind, want_title in PAGES:
        scope = page_sites(data, kind)
        want_scope = len(scope)
        sl = static_slice(data, kind)
        html_doc = read(page)
        m = re.search(r"<title>(.*?)</title>", html_doc, re.S)
        title = m.group(1) if m else ""
        check(title == want_title, f"{page}: title 일치 ({title})")
        check(len(title) <= 40, f"{page}: title 40자 이하 ({len(title)})")
        d = re.search(r'<meta name="description" content="(.*?)">', html_doc)
        desc = d.group(1) if d else ""
        check(0 < len(desc) <= 80, f"{page}: meta description 80자 이하 ({len(desc)})")
        can = re.search(r'<link rel="canonical" href="(.*?)">', html_doc)
        want_can = base if page == "index.html" else base + page
        check(can is not None and can.group(1) == want_can, f"{page}: canonical = {want_can}")
        check('property="og:title"' in html_doc and 'property="og:image"' in html_doc and 'name="twitter:card"' in html_doc,
              f"{page}: Open Graph / Twitter 카드")
        check(len(re.findall(r"<h1[\s>]", html_doc)) == 1, f"{page}: h1 정확히 1개")
        types = ld_types(html_doc)
        if kind != "404":
            check("BreadcrumbList" in types, f"{page}: BreadcrumbList JSON-LD")
        if kind == "home" or kind not in ("criteria", "404"):
            check("CollectionPage" in types, f"{page}: CollectionPage JSON-LD")
            check("FAQPage" in types, f"{page}: FAQPage JSON-LD")
        if kind == "home":
            check("WebSite" in types, "index.html: WebSite JSON-LD")
        if kind in ("criteria", "404"):
            check("WebPage" in types, f"{page}: WebPage JSON-LD")
        if kind == "404":
            check('name="robots" content="noindex,follow"' in html_doc, "404.html: noindex")
        check(re.search(r'<aside class="saved-drawer"[^>]*\binert\b', html_doc) is not None, f"{page}: 닫힌 저장함 드로어 inert")
        check("googletagmanager" not in html_doc and "gtag(" not in html_doc and not re.search(r"G-[A-Z0-9]{8,}", html_doc),
              f"{page}: GA4 추적 스크립트·측정 ID 없음")
        check('id="siteData"' not in html_doc, f"{page}: 인라인 siteData 제거(외부 JSON 사용)")

        cards = re.findall(r'<article class="card" id="site-([^"]+)"', html_doc)
        want_static = len(sl)
        check(len(cards) == want_static, f"{page}: 초기 정적 카드 {want_static}장 (실제 {len(cards)})")
        check(cards == [s["id"] for s in sl], f"{page}: 정적 카드 순서가 데이터 순서와 일치")
        if want_static:
            check(len(set(cards)) == len(cards), f"{page}: 정적 카드 id 중복 없음")
            check(all(x in ids for x in cards), f"{page}: 모든 정적 카드 id가 데이터에 존재")
            check(html_doc.count('data-search="') == want_static, f"{page}: 카드마다 검색 색인(data-search)")
            check(html_doc.count("</svg>마지막 확인: 2026-12-26</span>") == want_static, f"{page}: 카드마다 확인일 배지")
            check(html_doc.count('data-save="') == want_static, f"{page}: 카드마다 저장 버튼")
            check(html_doc.count('class="badge b-date"') == want_static, f"{page}: 카드마다 확인일 배지")
            check(html_doc.count('class="badge b-region ') == want_static, f"{page}: 카드마다 국내/해외 배지")
            ads_badges = html_doc.count('class="badge b-noads"') + html_doc.count('class="badge b-adssome"') + \
                         html_doc.count('class="badge b-youtube"')
            check(ads_badges == want_static, f"{page}: 카드마다 광고 배지(광고 없음/일부 광고/유튜브)")
            check(html_doc.count('class="card-open"') == want_static, f"{page}: 카드마다 큰 '사이트/채널 열기' 버튼")
            # empty filter chips must not exist on this page (scope = all page cards)
            scope_ids = [s["id"] for s in scope]
            by_id = {s["id"]: s for s in sites}
            bad_chips = []
            for g in ["유아 3~4세", "유아 5~7세", "초1~2", "초3~4", "초5~6", "중등 확장"]:
                if f'data-grade="{g}"' in html_doc and not any(g in by_id[x]["grades"] for x in scope_ids):
                    bad_chips.append("grade:" + g)
            for f in ["영상", "퀴즈·실습", "읽을거리", "체험·게임"]:
                if f'data-format="{f}"' in html_doc and not any(f in by_id[x]["formats"] for x in scope_ids):
                    bad_chips.append("format:" + f)
            for r in ["국내", "해외"]:
                if f'data-region="{r}"' in html_doc and not any(by_id[x]["region"] == r for x in scope_ids):
                    bad_chips.append("region:" + r)
            check(not bad_chips, f"{page}: 결과 0곳인 학년/유형/지역 필터 칩 없음 (문제: {bad_chips})")
            if kind == "home":
                want_ph = data["site"]["search_placeholder"]
            else:
                want_ph = next(cc["search_placeholder"] for cc in cats if cc["id"] == kind)
            check(f'placeholder="{want_ph}"' in html_doc, f"{page}: 검색 예시 '{want_ph}'")
            if kind == "home":
                check('class="section-link" href="#browse"' in html_doc and "목록 보기" in html_doc, "index.html: 히어로 '목록 보기' 링크")
            else:
                check('id="jumpToBrowse"' in html_doc and "바로 목록 보기" in html_doc, f"{page}: '바로 목록 보기 ↓' 버튼")
        # external site links safe (static HTML)
        ext_links = re.findall(r'<a href="(https?://[^"]+)"([^>]*)>', html_doc)
        bad_rel = [u for u, attrs in ext_links if 'target="_blank"' not in attrs or "noopener" not in attrs]
        check(not bad_rel, f"{page}: 외부 링크 {len(ext_links)}개 모두 target=_blank + noopener")
        assets = re.findall(r'<(?:script|img|iframe)[^>]+src="(https?://[^"]+)"', html_doc) + \
                 re.findall(r'<link[^>]+rel="(?:stylesheet|preload|modulepreload|preconnect)"[^>]+href="(https?://[^"]+)"', html_doc)
        check(not assets, f"{page}: 외부 스크립트·이미지·폰트 없음 (자체 호스팅)")
        check("data-page-size=\"24\"" in html_doc, f"{page}: body data-page-size=24")

    # EBS compare table + free-first box
    ebs_html = read("ebs.html")
    check(ebs_html.count('<tr><td><a href=') == c["ebs"], f"ebs.html: EBS 비교표 {c['ebs']}행")
    check("EBS 서비스 한눈에 비교" in ebs_html, "ebs.html: 'EBS 서비스 한눈에 비교' 섹션")
    check("AI 펭톡" in ebs_html and "EBSMath" in ebs_html and "EBSe" in ebs_html, "ebs.html: 핵심 EBS 서비스 포함")
    check("어린 철학자" in ebs_html and "초등 스토리 한국사" in ebs_html and "위대한 수업" in ebs_html,
          "ebs.html: 어린 철학자·초등 스토리 한국사·위대한 수업 포함")
    check("결제 전 무료부터 확인하세요" in ebs_html and 'id="free-first"' in ebs_html, "ebs.html: '결제 전 무료부터 확인하세요' 팁 박스")
    check("EBS Play+" in ebs_html, "ebs.html: EBS Play+ 유료 구독 언급")

    # home sections & order
    home = read("index.html")
    for sec_id in ['id="grade-picker"', 'id="browse"', 'id="ebs-hub"', 'id="routines"', 'id="faq"', 'id="ebsHubGrid"',
                   'id="allGrid"', 'id="first3Panels"', 'id="first3Data"']:
        check(sec_id in home, f"index.html: {sec_id} 존재")
    check(home.count('<article class="first3-card') == 0, "index.html: 첫 3곳 카드는 초기 HTML에 없음(지연 렌더링)")
    payload_m = re.search(r'<script type="application/json" id="first3Data">(.*?)</script>', home, re.S)
    first3 = json.loads(payload_m.group(1)) if payload_m else {}
    check(sorted(first3.keys()) == sorted(GRADE_NAMES), "index.html: first3Data에 6개 학년 모두 있음")
    check(len(first3.get("초3~4", [])) == 7, f"first3Data: 초3~4 7개 과목 (실제 {len(first3.get('초3~4', []))})")
    pos_grade = home.find('id="grade-picker"')
    pos_browse = home.find('id="browse"')
    pos_ebs = home.find('id="ebs-hub"')
    check(0 < pos_grade < pos_browse < pos_ebs, "index.html: 순서 = 학년 빠른 선택 → 목록(검색/필터) → EBS 전용관(아래쪽)")
    check(home.count('class="grade-card"') == 6, f"index.html: 학년 빠른 선택 카드 6개 (실제 {home.count('class=\"grade-card\"')})")
    for g in GRADE_NAMES:
        check(f'data-pick-grade="{g}"' in home, f"index.html: 학년 카드 '{g}'")
    check(home.count('class="routine"') == len(data["routines"]), f"index.html: 주말 15분 코스 {len(data['routines'])}개")
    for kw in ["무가입만", "광고 없음만", "공공·공식만", "저장함만", "국내", "해외"]:
        check(kw in home, f"index.html: 필터/배지 '{kw}' 존재")
    check("유튜브 · 일반 광고 가능" in home, "index.html: 유튜브 채널 배지 안내")
    check("매주 링크를 다시 확인합니다" in home, "index.html: 매주 링크 점검 안내")
    check("25곳만" not in home and "처음 24곳" in home, "index.html: noscript에 처음 24곳 안내")

    # criteria
    crit = read("criteria.html")
    for sid in ['id="badges"', 'id="check"', 'id="automation"', 'id="contact"', 'id="include"', 'id="exclude"', 'id="log"']:
        check(sid in crit, f"criteria.html: {sid} 존재")
    check("check-links.workflow.yml" in crit and "매주 링크를 다시 확인합니다" in crit, "criteria.html: 자동 점검 방식 안내")
    check(crit.count("<tr><td><span class=\"badge") == 13, f"criteria.html: 배지 표 13행 (실제 {crit.count('<tr><td><span class=\"badge')})")
    check("유튜브 · 일반 광고 가능" in crit and "웹사이트(광고 없음)와 추천 유튜브 채널의 차이" in crit,
          "criteria.html: 웹사이트(광고 없음) vs 유튜브 채널 구분 설명")
    check("MIT" in crit and "LICENSE" in crit, "criteria.html: 라이선스 안내")
    check("분기" not in crit and "분기" not in home, "criteria/index: '분기' 표현 제거")
    check("어렵게 느껴지기 쉬운" in read("history.html") and "어렵게 느끼기" not in read("history.html"),
          "history.html: '어렵게 느껴지기 쉬운' 오타 수정")
    check("겨울방학" not in "".join(read(p) for p, _, _ in PAGES), "전 페이지: 계절 문구('겨울방학') 없음")
    for gone in ["museum-child", "science-go", "sciencecenter", "csc", "gugak"]:
        check(f'id="site-{gone}"' not in "".join(read(p) for p, _, _ in PAGES),
              f"전 페이지: 현장방문 전용 카드 제거 ({gone})")

    # internal links & anchors
    files = [p for p, _, _ in PAGES]
    id_cache = {f: set(re.findall(r'\sid="([^"]+)"', read(f))) for f in files}
    internal_bad = []
    for f in files:
        html_doc = read(f)
        refs = re.findall(r'<a [^>]*href="([^"]+)"', html_doc) + \
               re.findall(r'<link [^>]*href="([^"]+)"', html_doc) + \
               re.findall(r'<script [^>]*src="([^"]+)"', html_doc) + \
               re.findall(r'<use href="([^"]+)"', html_doc)
        for ref in refs:
            if ref.startswith(("http://", "https://", "mailto:", "tel:", "data:")):
                continue
            path, _, frag = ref.partition("#")
            if path == "" or path.startswith("?"):
                target = f
            else:
                target = path.split("?")[0]
            if target not in files and not (ROOT / target).exists():
                internal_bad.append((f, ref, "file missing"))
                continue
            if frag and target in files and frag not in id_cache[target]:
                internal_bad.append((f, ref, "anchor missing"))
    check(not internal_bad, f"내부 링크·앵커·에셋 모두 존재 (문제 {len(internal_bad)}: {internal_bad[:3]})")

    # sitemap & robots
    sm = read("sitemap.xml")
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    want_locs = [base] + [x["page"] for x in cats] + [base + "criteria.html"]
    check([l.replace("https://doowoki1.github.io/baeum-map/", "") for l in locs] ==
          [w.replace("https://doowoki1.github.io/baeum-map/", "") for w in want_locs],
          f"sitemap.xml: URL {len(locs)}개가 페이지와 일치")
    check(f"Sitemap: {base}sitemap.xml" in read("robots.txt"), "robots.txt: sitemap 주소")
    check("doowoki1.github.io/baeum-map" in base, "base_url 이 배움지도 GitHub Pages 주소")
    return base


# ---------------------------------------------------------------------------
# browser checks
# ---------------------------------------------------------------------------
def attach_listeners(page, errs, failed_reqs):
    page.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:160]))
    page.on("requestfailed", lambda r: failed_reqs.append(r.url[:160]))
    page.on("response", lambda r: failed_reqs.append(f"{r.status} {r.url[:120]}") if r.status >= 400 else None)


def wait_ready(pg):
    pg.wait_for_function("document.body && document.body.getAttribute('data-ready') === '1'", timeout=6000)
    pg.wait_for_timeout(120)


def visible_count(page):
    return page.locator(".card:visible").count()


def visible_ids(page):
    return page.eval_on_selector_all(".card", "els => els.map(e => e.dataset.id)")


def main():
    data = json.loads(read("data/sites.json"))
    c = counts_from_data(data)
    base = static_checks(data, c)

    SHOTS.mkdir(parents=True, exist_ok=True)
    for old in SHOTS.glob("*.png"):
        old.unlink()

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base_url = f"http://127.0.0.1:{port}/"
    by_id = {s["id"]: s for s in data["sites"]}

    def want_cards(kind):
        if kind == "home":
            return c["total"]
        return c["cards"].get(kind, 0)

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])

        # ---------------- desktop: every page loads cleanly ----------------
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        ctx.add_init_script("window.addEventListener('DOMContentLoaded', () => { document.documentElement.style.scrollBehavior = 'auto'; });")
        for page_name, kind, title in PAGES:
            pg = ctx.new_page()
            errs, failed = [], []
            attach_listeners(pg, errs, failed)
            pg.goto(base_url + page_name, wait_until="load")
            wait_ready(pg)
            check(pg.title() == title, f"[브라우저] {page_name}: title 로드")
            sw = pg.evaluate("document.documentElement.scrollWidth")
            vw = pg.evaluate("window.innerWidth")
            check(sw <= vw, f"[브라우저] {page_name}: 1280px 가로 넘침 없음 ({sw}/{vw})")
            wc = want_cards(kind)
            if wc:
                sl = static_slice(data, kind)
                check(visible_count(pg) == min(len(sl), wc), f"[브라우저] {page_name}: 첫 화면 카드 {len(sl)}장 표시 (실제 {visible_count(pg)})")
            check(not errs, f"[브라우저] {page_name}: 콘솔 오류 0 (오류: {errs[:2]})")
            check(not failed, f"[브라우저] {page_name}: 실패 요청 0 (실패: {failed[:2]})")
            hosts = pg.evaluate("performance.getEntriesByType('resource').map(r => new URL(r.name).host)")
            check(all(h == f"127.0.0.1:{port}" for h in hosts), f"[브라우저] {page_name}: 모든 리소스가 로컬")
            pg.close()

        # ---------------- DOM 경량화 수치 ----------------
        pg = ctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "index.html", wait_until="load")
        wait_ready(pg)
        met = pg.evaluate("""() => ({
            all: document.getElementsByTagName('*').length,
            outer: document.documentElement.outerHTML.length,
            cards: document.querySelectorAll('article.card').length,
            hiddenArticles: Array.from(document.querySelectorAll('article')).filter(e => e.hidden || e.closest('[hidden]')).length,
            first3Cards: document.querySelectorAll('#first3Panels article').length,
            browseNodes: document.getElementById('browse').getElementsByTagName('*').length,
            first3Nodes: document.getElementById('first3').getElementsByTagName('*').length,
            ebsNodes: document.getElementById('ebs-hub').getElementsByTagName('*').length
        })""")
        log(f"INFO DOM index.html: nodes={met['all']} outerHTML={met['outer']}chars cards={met['cards']} "
            f"hiddenArticles={met['hiddenArticles']} first3Cards={met['first3Cards']} "
            f"browse={met['browseNodes']} first3={met['first3Nodes']} ebs={met['ebsNodes']}")
        check(met["all"] <= 3000, f"DOM 경량화: index.html 노드 {met['all']}개 ≤ 3000 (수정 전 9,510)")
        check(met["outer"] <= 180000, f"DOM 경량화: outerHTML {met['outer']}자 ≤ 180,000 (수정 전 564,435)")
        check(met["cards"] == 42, f"DOM 경량화: 초기 카드 42장(과목 24 + EBS 18) (실제 {met['cards']})")
        check(met["hiddenArticles"] == 0, f"DOM 경량화: 숨김 article 0 (수정 전 160, 실제 {met['hiddenArticles']})")
        check(met["first3Cards"] == 0, "DOM 경량화: 나이 선택 전 첫 3곳 카드 0")
        check(met["browseNodes"] <= 1300, f"DOM 경량화: browse 섹션 {met['browseNodes']}노드 ≤ 1300 (수정 전 6,374)")
        check(met["first3Nodes"] <= 200, f"DOM 경량화: first3 섹션 {met['first3Nodes']}노드 ≤ 200 (수정 전 1,698)")
        check(pg.locator("[data-first3-panel]").count() == 0, "첫 3곳: 초기에는 패널 없음")
        check(pg.locator("#first3Empty").is_visible(), "첫 3곳: 나이 선택 전 안내 문구")

        # ---------------- homepage initial & load more ----------------
        check(pg.locator("#allGrid .card").count() == 24, "홈: 과목별 그리드 첫 24장")
        check(pg.locator("#ebsHubGrid .card").count() == c["ebs"], f"홈: EBS 전용관 그리드 {c['ebs']}장")
        check("42" in pg.inner_text("#resultCount") and f"전체 {c['total']}곳" in pg.inner_text("#resultCount"),
              f"홈: 결과 수 '42곳 표시 · 전체 {c['total']}곳' ({pg.inner_text('#resultCount')})")
        lm = pg.locator(".load-more:visible")
        check(lm.count() == 1 and "남은 122곳" in lm.first.inner_text(), f"홈: '더 보기' 버튼 (남은 122곳) — {lm.first.inner_text() if lm.count() else '없음'}")
        lm.first.click()
        pg.wait_for_timeout(150)
        check(pg.locator("#allGrid .card").count() == 48, f"홈: '더 보기' 1회 → 과목 48장 (실제 {pg.locator('#allGrid .card').count()})")
        check("남은 98곳" in pg.locator(".load-more:visible").first.inner_text(), "홈: '더 보기' 1회 후 남은 98곳")
        for _ in range(8):
            b = pg.locator(".load-more:visible")
            if b.count() == 0:
                break
            b.first.click()
            pg.wait_for_timeout(80)
        check(pg.locator("#allGrid .card").count() == c["total"] - c["ebs"], f"홈: 끝까지 '더 보기' → 과목 {c['total'] - c['ebs']}장")
        check(visible_count(pg) == c["total"] and pg.locator(".load-more:visible").count() == 0, f"홈: 전체 {c['total']}장 표시·더 보기 사라짐")
        pg.click("#resetFilters")
        pg.wait_for_timeout(200)
        check(visible_count(pg) == 42 and pg.locator("#allGrid .card").count() == 24, "홈: 필터 초기화 → 첫 24+18장")
        check("?" not in pg.url, f"홈: 필터 초기화 후 URL 쿼리 제거 ({pg.url.split('/')[-1]})")

        # v2 layout: grade picker on first screen, EBS hub lower
        y_grade = pg.evaluate("document.getElementById('grade-picker').getBoundingClientRect().top + window.scrollY")
        y_browse = pg.evaluate("document.getElementById('browse').getBoundingClientRect().top + window.scrollY")
        y_ebs = pg.evaluate("document.getElementById('ebs-hub').getBoundingClientRect().top + window.scrollY")
        check(0 < y_grade < y_browse < y_ebs, f"홈: 위치 순서 학년선택({int(y_grade)}) < 목록({int(y_browse)}) < EBS({int(y_ebs)})")
        check(y_grade < 1200, f"홈: 학년 카드가 첫 화면 근처에 위치 (y={int(y_grade)})")
        check(pg.locator(".grade-card").count() == 6, "홈: 학년 카드 6개")
        hero_link = pg.locator('.hero-actions a[href="#browse"]')
        check(hero_link.is_visible(), "홈: 히어로 '목록 보기' 링크 표시")
        hero_link.click()
        pg.wait_for_timeout(500)
        sy = pg.evaluate("window.scrollY")
        yb2 = pg.evaluate("document.getElementById('browse').getBoundingClientRect().top")
        check(sy > 200 and abs(yb2) < 260, f"홈: '목록 보기' 클릭 → 목록으로 이동 (scrollY={int(sy)}, browse top={int(yb2)})")
        pg.evaluate("window.scrollTo(0,0)")
        pg.wait_for_timeout(150)

        # grade picker click filters by grade (lazy slice)
        pg.click('[data-pick-grade="초1~2"]')
        pg.wait_for_timeout(500)
        vids = visible_ids(pg)
        want_grade = [s for s in data["sites"] if "초1~2" in s["grades"]]
        want_non_ebs = [s for s in want_grade if "ebs" not in s["cats"]]
        want_ebs = [s for s in want_grade if "ebs" in s["cats"]]
        want_vis_ids = [s["id"] for s in want_non_ebs[:PAGE_SIZE]] + [s["id"] for s in want_ebs[:PAGE_SIZE]]
        check(sorted(vids) == sorted(want_vis_ids), f"홈: 학년 카드 '초1~2' 클릭 → {len(want_vis_ids)}장(조건 {len(want_grade)}곳 중 첫 슬라이스) ({len(vids)})")
        check(all("초1~2" in by_id[i]["grades"] for i in vids), "홈: 학년 필터 결과 모두 '초1~2' 대상")
        check(f"조건에 맞는 곳 {len(want_grade)}곳" in pg.inner_text("#resultCount"), f"홈: 초1~2 조건에 맞는 곳 {len(want_grade)}곳")
        qdec = pg.evaluate("decodeURIComponent(window.location.search)")
        check("grade=초1~2" in qdec, f"홈: 학년 카드 클릭 시 URL grade 반영 ({qdec[:80]})")
        check(pg.locator("#ebs-hub").is_visible(), "홈: 학년 필터에서도 EBS 섹션 표시")
        check(pg.locator('[data-first3-panel="초1~2"]').count() == 1 and "초1~2" in pg.inner_text("#first3Heading"),
              "홈: 학년 카드 클릭 → 첫 3곳 패널 초1~2 표시")
        pg.click("#resetFilters")
        pg.wait_for_timeout(200)
        check(visible_count(pg) == 42, "홈: 필터 초기화 → 42장 복귀")

        # ---------------- 첫 3곳 (지연 렌더링) & 국어 추천 정렬 ----------------
        pg.click('[data-pick-grade="초3~4"]')
        pg.wait_for_timeout(500)
        check(pg.locator("[data-first3-panel]").count() == 1, "첫 3곳: 초3~4 패널 1개만 DOM에 생성")
        check(pg.locator("[data-first3-panel] .first3-card").count() == 1, "첫 3곳: 기본은 선택 과목 1장만 렌더링")
        check(pg.get_attribute("[data-first3-panel] .first3-card", "data-first3-cat") == "history", "첫 3곳: 초3~4 기본 과목은 역사·사회")
        pg.click('[data-first3-subj="reading"]')
        pg.wait_for_timeout(150)
        names = pg.eval_on_selector_all("[data-first3-panel] .first3-card.active ol a", "els => els.map(e => e.textContent)")
        check(names == READING_TOP3_EXPECT["초3~4"], f"국어 추천 초3~4: {names} == {READING_TOP3_EXPECT['초3~4']}")
        check(not any(n in READING_REFERENCE_NAMES for n in names), "국어 추천 초3~4: 사전·국어원·국립중앙도서관이 먼저 볼 3곳에 없음")
        f3links = pg.eval_on_selector_all("[data-first3-panel] .first3-card.active ol a",
                                          "els => els.map(e => [e.target, e.rel, e.getAttribute('data-grade'), e.getAttribute('data-rank')])")
        check(all(x[0] == "_blank" and "noopener" in x[1] and x[2] == "초3~4" for x in f3links) and [x[3] for x in f3links] == ["1", "2", "3"],
              "첫 3곳: 링크 새 창+noopener·순위 1·2·3")
        more_href = pg.get_attribute("[data-first3-panel] .first3-card.active .first3-more", "href")
        check(more_href == "reading.html?grade=%EC%B4%883~4#browse", f"첫 3곳: '이 과목 전체 보기' 링크 ({more_href})")
        # save from first3
        pg.click("[data-first3-panel] .first3-card.active [data-save]")
        pg.wait_for_timeout(150)
        check(pg.inner_text("[data-saved-count]") == "1", "첫 3곳: 저장 버튼 → 저장함 1")
        check(pg.get_attribute("[data-first3-panel] .first3-card.active [data-save]", "aria-pressed") == "true", "첫 3곳: 저장 버튼 pressed 유지")
        pg.click("[data-first3-panel] .first3-card.active [data-save]")
        pg.wait_for_timeout(150)
        check(pg.inner_text("[data-saved-count]") == "0", "첫 3곳: 저장 해제 → 저장함 0")
        # all subjects
        pg.click("[data-first3-all]")
        pg.wait_for_timeout(150)
        check(pg.locator("[data-first3-panel] .first3-card").count() == 7, f"첫 3곳: '전 과목 보기' → 초3~4 7과목 카드 (실제 {pg.locator('[data-first3-panel] .first3-card').count()})")
        check("single" not in (pg.get_attribute("[data-first3-panel] .first3-grid", "class") or ""), "첫 3곳: '전 과목 보기' 그리드 펼침")
        pg.click('[data-first3-subj="science"]')
        pg.wait_for_timeout(150)
        sci = pg.eval_on_selector_all("[data-first3-panel] .first3-card.active ol a", "els => els.map(e => e.textContent)")
        check(sci == SCIENCE_34_EXPECT, f"과학 추천 초3~4: {sci} == {SCIENCE_34_EXPECT}")
        # 6개 학년 국어 결과 (나이 전환 메뉴로 직접)
        got_reading = {}
        for g in GRADE_NAMES:
            pg.click("#ageSwitchBtn")
            pg.wait_for_timeout(70)
            pg.click(f'[data-switch-grade="{g}"]')
            pg.wait_for_timeout(220)
            if pg.locator('[data-first3-subj="reading"]').count() == 0:
                got_reading[g] = None
                continue
            pg.click('[data-first3-subj="reading"]')
            pg.wait_for_timeout(100)
            got_reading[g] = pg.eval_on_selector_all("[data-first3-panel] .first3-card.active ol a", "els => els.map(e => e.textContent)")
        check(got_reading == READING_TOP3_EXPECT, f"국어 추천 6개 학년 모두 기대와 일치: {got_reading}")
        check(all(got_reading.get(g) == READING_TOP3_EXPECT[g] for g in ["초3~4", "초5~6"]),
              "국어 추천 초3~4·초5~6: 국립어린이청소년도서관·독서로·EBS 초등 문해력 순서")
        # 중등 확장은 4곳뿐이라 Project Gutenberg가 1번, 참고 포털이 3곳을 독식하지 않음
        check(got_reading.get("중등 확장", [""])[0] == "Project Gutenberg", "국어 추천 중등 확장: Project Gutenberg 1번")
        pg.click("#resetFilters")
        pg.wait_for_timeout(150)

        # ---------------- 체크리스트 인쇄 ----------------
        pg.click('[data-pick-grade="초3~4"]')
        pg.wait_for_timeout(400)
        pg.click('[data-first3-subj="reading"]')
        pg.wait_for_timeout(120)
        pg.evaluate("(() => { window.__printed = 0; window.print = () => { window.__printed++; }; })()")
        pg.click("#printChecklist")
        pg.wait_for_timeout(120)
        check(pg.evaluate("document.body.classList.contains('printing-checklist')"), "체크리스트 인쇄: printing-checklist 클래스")
        check(pg.evaluate("window.__printed") == 1, "체크리스트 인쇄: window.print() 1회 호출")
        check(pg.locator("[data-first3-panel] .first3-card").count() == 7, "체크리스트 인쇄: 인쇄 중 초3~4 전 과목 카드 7장 렌더링")
        pg.wait_for_timeout(600)
        check(not pg.evaluate("document.body.classList.contains('printing-checklist')"), "체크리스트 인쇄: 인쇄 후 클래스 제거")
        check(pg.locator("[data-first3-panel] .first3-card").count() == 1, "체크리스트 인쇄: 인쇄 후 선택 과목 1장으로 복원")
        check(pg.get_attribute("[data-first3-panel] .first3-card.active", "data-first3-cat") == "reading", "체크리스트 인쇄 후 읽던 과목(국어) 유지")
        pg.click("#resetFilters")
        pg.wait_for_timeout(150)

        # ---------------- search ----------------
        pg.fill("#searchInput", "분수")
        pg.wait_for_timeout(260)
        n = visible_count(pg)
        vids = visible_ids(pg)
        want_search = [s["id"] for s in data["sites"] if "분수" in (s["name"] + " " + s.get("org", "") + " " + s["url"] + " " + s["desc"] + " " + " ".join(s["grades"]) + " " + " ".join(s["formats"]) + " " + " ".join(s.get("skills", []))).lower()]
        check(n > 0, f"검색 '분수': 결과 있음 ({n}곳)")
        check("phet-ko" in vids and "mathigon" in vids, "검색 '분수': PhET·Mathigon 포함")
        check(all("분수" in (pg.get_attribute(f"#site-{i}", "data-search") or "") for i in vids), "검색 '분수': 모든 결과에 검색어 포함")
        check(f"조건에 맞는 곳 {len(want_search)}곳" in pg.inner_text("#resultCount"), f"검색 '분수': 조건에 맞는 곳 {len(want_search)}곳")
        pg.fill("#searchInput", "약수")
        pg.wait_for_timeout(260)
        check(visible_ids(pg) == ["ebsmath"], f"검색 '약수': EBSMath 포함 ({visible_ids(pg)})")
        pg.fill("#searchInput", "펭톡")
        pg.wait_for_timeout(260)
        check(visible_ids(pg) == ["ebs-pengtalk"], "검색 '펭톡': AI 펭톡 1곳")
        pg.fill("#searchInput", "역사")
        pg.wait_for_timeout(260)
        vids = visible_ids(pg)
        check("ourhistory" in vids, "검색 '역사': 우리역사넷 포함")

        # search scope: tip is NOT searched
        pg.fill("#searchInput", "한국사데이터베이스")
        pg.wait_for_timeout(260)
        check("db-history" in visible_ids(pg), "검색 '한국사데이터베이스': db-history 표시")
        dbh = pg.get_attribute("#site-db-history", "data-search") if pg.locator("#site-db-history").count() else None
        check(dbh is not None and "저학년" not in dbh, "검색 범위: 한국사데이터베이스 data-search에 '저학년'(활용 팁 단어) 없음")
        pg.fill("#searchInput", "저학년")
        pg.wait_for_timeout(260)
        vids = visible_ids(pg)
        check("db-history" not in vids, f"검색 '저학년': 활용 팁만 가진 한국사데이터베이스 미포함 ({len(vids)}곳)")
        check(all("저학년" in (pg.get_attribute(f"#site-{i}", "data-search") or "") for i in vids), "검색 '저학년': 결과 모두 실제 검색 대상에 포함")

        pg.fill("#searchInput", "zzzz없는검색어")
        pg.wait_for_timeout(260)
        check(visible_count(pg) == 0, "검색 결과 없음: 0곳")
        check(pg.locator("#emptyState").is_visible(), "검색 결과 없음: 빈 상태 안내 표시")
        check(pg.locator("#emptyOpenSaved").is_hidden(), "일반 빈 상태: '저장함 열기' 버튼 숨김")
        pg.click("#emptyReset")
        pg.wait_for_timeout(200)
        check(visible_count(pg) == 42, "빈 상태 [필터 초기화]: 42장 복귀")
        check(pg.input_value("#searchInput") == "", "초기화: 검색창 비움")

        pg.fill("#searchInput", "수학")
        pg.wait_for_timeout(260)
        pg.click("#searchClear")
        pg.wait_for_timeout(200)
        check(visible_count(pg) == 42, "검색어 지우기 버튼: 42장 복귀")

        # ---------------- region filter ----------------
        pg.click('button[data-region="국내"]')
        pg.wait_for_timeout(180)
        vids = visible_ids(pg)
        want_kr_non = [s for s in data["sites"] if s["region"] == "국내" and "ebs" not in s["cats"]]
        want_kr_ebs = [s for s in data["sites"] if s["region"] == "국내" and "ebs" in s["cats"]]
        check(f"조건에 맞는 곳 {c['kr']}곳" in pg.inner_text("#resultCount"), f"지역 필터 '국내': 조건에 맞는 곳 {c['kr']}곳")
        check(len(vids) == min(PAGE_SIZE, len(want_kr_non)) + min(PAGE_SIZE, len(want_kr_ebs)), f"지역 필터 '국내': 첫 슬라이스 {len(vids)}장")
        check(all(pg.get_attribute(f"#site-{i}", "data-region") == "국내" for i in vids), "지역 필터 '국내': 모든 카드 국내")
        qdec = pg.evaluate("decodeURIComponent(window.location.search)")
        check("region=국내" in qdec, f"지역 필터: URL region 반영 ({qdec[:80]})")
        pg.click('button[data-region="해외"]')
        pg.wait_for_timeout(180)
        vids = visible_ids(pg)
        want_gl_non = [s for s in data["sites"] if s["region"] == "해외" and "ebs" not in s["cats"]]
        want_gl_ebs = [s for s in data["sites"] if s["region"] == "해외" and "ebs" in s["cats"]]
        check(f"조건에 맞는 곳 {c['gl']}곳" in pg.inner_text("#resultCount"), f"지역 필터 '해외': 조건에 맞는 곳 {c['gl']}곳")
        check(len(vids) == min(PAGE_SIZE, len(want_gl_non)) + min(PAGE_SIZE, len(want_gl_ebs)) and
              all(pg.get_attribute(f"#site-{i}", "data-region") == "해외" for i in vids),
              f"지역 필터 '해외': 첫 슬라이스 {len(vids)}장 모두 해외")
        pg.click('button[data-region="all"]')
        pg.wait_for_timeout(150)

        # ---------------- combined filter + URL query persistence ----------------
        pg.click('[data-cat="history"]')
        pg.wait_for_timeout(150)
        want_ebs_hist = [s["id"] for s in data["sites"] if "ebs" in s["cats"] and "history" in s["cats"]]
        check(pg.locator("#ebsHubGrid .card").count() == len(want_ebs_hist), f"과목 필터 '역사·사회': EBS 섹션은 역사 과목 EBS {len(want_ebs_hist)}곳만 표시")
        check(all("history" in (pg.get_attribute(f"#site-{i}", "data-cats") or "").split() for i in pg.eval_on_selector_all("#ebsHubGrid .card", "els => els.map(e => e.dataset.id)")),
              "과목 필터 '역사·사회': EBS 섹션 카드도 모두 역사 조건")
        check(pg.locator("#allSites").is_visible(), "과목 필터 '역사·사회': 과목 그리드 표시")
        pg.click('[data-grade="초5~6"]')
        pg.click('[data-toggle="open"]')
        pg.wait_for_timeout(200)
        vids = visible_ids(pg)
        want_hist = [s for s in data["sites"] if "history" in s["cats"] and "초5~6" in s["grades"] and s["login"] == "무가입 바로 열기"]
        check(len(vids) == min(PAGE_SIZE, len(want_hist)), f"다중 필터(역사·초5~6·무가입): 첫 {len(vids)}장 (조건 {len(want_hist)}곳)")
        ok_all = True
        for i in vids:
            el = pg.locator(f"#site-{i}")
            if ("history" not in (el.get_attribute("data-cats") or "").split()
                    or "초5~6" not in (el.get_attribute("data-grades") or "").split("|")
                    or el.get_attribute("data-login") != "무가입 바로 열기"):
                ok_all = False
        check(ok_all, "다중 필터: 표시된 모든 카드가 세 조건을 모두 만족")
        check(f"조건에 맞는 곳 {len(want_hist)}곳" in pg.inner_text("#resultCount"), "다중 필터: 결과 수 일치")
        pg.click('[data-format="영상"]')
        pg.click('button[data-region="국내"]')
        pg.wait_for_timeout(200)
        vids2 = visible_ids(pg)
        want2 = [s for s in want_hist if "영상" in s["formats"] and s["region"] == "국내"]
        check(sorted(vids2) == sorted([s["id"] for s in want2]), f"다중 필터+유형(영상)+국내: {len(vids2)}곳 = 기대 {len(want2)}")
        check(all("영상" in (pg.get_attribute(f"#site-{i}", "data-formats") or "").split("|") for i in vids2),
              "다중 필터+유형: 모든 카드에 '영상' 태그")
        qs = pg.evaluate("decodeURIComponent(window.location.search)")
        check(all(k in qs for k in ["subject=history", "grade=초5~6", "format=영상", "region=국내", "no_login=1"]),
              f"URL 쿼리 동기화: subject·grade·format·region·no_login 포함 ({qs[:120]})")
        shared_url = pg.url
        pg2 = ctx.new_page()
        pg2.goto(shared_url, wait_until="load")
        wait_ready(pg2)
        check(visible_ids(pg2) == vids2, f"공유한 필터 URL 재현: 같은 {len(vids2)}곳 표시")
        check(pg2.get_attribute('button[data-grade="초5~6"]', "aria-pressed") == "true", "공유 URL 복원: 학년 칩 선택 상태")
        check(pg2.get_attribute('button[data-region="국내"]', "aria-pressed") == "true", "공유 URL 복원: 지역 칩 선택 상태")
        pg2.close()
        pg.click("#resetFilters")
        pg.wait_for_timeout(200)
        check(visible_count(pg) == 42 and pg.locator("#ebs-hub").is_visible(), "필터 초기화: 전체 복귀·EBS 섹션 복귀")

        # ---------------- toggles ----------------
        pg.click('[data-toggle="noads"]')
        pg.wait_for_timeout(180)
        check(f"조건에 맞는 곳 {c['noads']}곳" in pg.inner_text("#resultCount"), f"토글 '광고 없음만': 조건에 맞는 곳 {c['noads']}곳")
        for _ in range(8):
            b = pg.locator(".load-more:visible")
            if b.count() == 0:
                break
            b.first.click()
            pg.wait_for_timeout(70)
        vids = visible_ids(pg)
        check(len(vids) == c["noads"], f"토글 '광고 없음만': 끝까지 보이면 {len(vids)}곳 = 광고 없음 {c['noads']}곳")
        check(all(by_id[i]["ads"] == "광고 없음" for i in vids), "토글 '광고 없음만': 유튜브·일부 광고 채널 제외")
        check("ebs-kids" not in vids and "yt-crunchlabs" not in vids and "seterra" not in vids,
              "토글 '광고 없음만': 유튜브 채널(EBS 키즈·CrunchLabs)과 일부 광고(Seterra) 제외")
        pg.click('[data-toggle="noads"]')
        pg.click('[data-toggle="official"]')
        pg.wait_for_timeout(180)
        vids = visible_ids(pg)
        check(f"조건에 맞는 곳 {c['official']}곳" in pg.inner_text("#resultCount"), f"토글 '공공·공식만': 조건에 맞는 곳 {c['official']}곳")
        check(all(pg.get_attribute(f"#site-{i}", "data-official") == "1" for i in vids), "토글 '공공·공식만': 모든 카드 official")
        pg.click('[data-toggle="official"]')
        pg.click('[data-toggle="saved"]')
        pg.wait_for_timeout(180)
        check(visible_count(pg) == 0 and pg.locator("#emptyState").is_visible(), "토글 '저장함만'(비어 있음): 0곳 + 빈 상태")
        check("아직 저장한 사이트가 없어요" in pg.inner_text("#emptyTitle"), "토글 '저장함만'(비어 있음): 안내 문구")
        check(pg.locator("#emptyOpenSaved").is_hidden(), "저장 0곳: '저장함 열기' 버튼 숨김")
        pg.click('[data-toggle="saved"]')
        pg.wait_for_timeout(150)

        # closed drawer: inert + visibility hidden + focus cannot enter
        check(pg.locator("#savedDrawer").get_attribute("inert") is not None, "닫힌 드로어: inert 속성 존재")
        check(pg.evaluate("document.getElementById('savedDrawer').inert === true"), "닫힌 드로어: inert=true")
        check(pg.evaluate("getComputedStyle(document.getElementById('savedDrawer')).visibility") == "hidden", "닫힌 드로어: visibility hidden")
        check(pg.evaluate("(() => { document.getElementById('closeDrawer').focus(); return !document.getElementById('savedDrawer').contains(document.activeElement); })()"),
              "닫힌 드로어: 스크립트로도 내부 버튼에 포커스 안 됨(inert)")

        # ---------------- bookmarks: save -> reload -> drawer -> saved-only -> remove ----------------
        pg.evaluate("window.scrollTo(0, document.getElementById('ebs-hub').offsetTop)")
        pg.wait_for_timeout(150)
        pg.click('#site-ebs-primary [data-save]')
        pg.wait_for_timeout(150)
        check(pg.locator('[data-saved-count]').inner_text() == "1", "저장: 헤더 저장함 개수 1")
        check(pg.get_attribute('#site-ebs-primary [data-save]', "aria-pressed") == "true", "저장: 버튼 aria-pressed=true")
        check("EBS 초등" in pg.locator("#toast").inner_text(), "저장: 토스트 안내")
        stored = pg.evaluate("localStorage.getItem('baeummap:saved:v1')")
        check(stored == '["ebs-primary"]', f"저장: localStorage 값 ({stored})")

        pg.reload(wait_until="load")
        wait_ready(pg)
        check(pg.locator('[data-saved-count]').inner_text() == "1", "저장 유지: 새로고침 후에도 1")
        check(pg.get_attribute('#site-ebs-primary [data-save]', "aria-pressed") == "true", "저장 유지: 카드 버튼 pressed 유지")

        pg.click("#openSaved")
        pg.wait_for_timeout(250)
        check(pg.locator("#savedDrawer").get_attribute("aria-hidden") == "false", "드로어: 열림")
        check(pg.evaluate("document.getElementById('savedDrawer').inert === false") and pg.locator("#savedDrawer").get_attribute("inert") is None,
              "드로어: 열림 시 inert 제거")
        check(pg.locator("#savedDrawer .drawer-item").count() == 1, "드로어: 저장한 1곳 표시")
        check("EBS 초등" in pg.locator("#savedDrawer .drawer-item").inner_text(), "드로어: 'EBS 초등' 표시")
        drel = pg.get_attribute("#savedDrawer .drawer-item a", "rel") or ""
        check("noopener" in drel, f"드로어: 링크 noopener ({drel})")
        pg.screenshot(path=str(SHOTS / "desktop-saved-drawer.png"))
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        check(pg.locator("#savedDrawer").get_attribute("aria-hidden") == "true", "드로어: ESC로 닫힘")
        check(pg.locator("#savedDrawer").get_attribute("inert") is not None, "드로어: 닫힘 후 inert 복원")
        check(pg.evaluate("document.activeElement && document.activeElement.id") == "openSaved", "드로어: 닫힌 뒤 포커스 복원(저장함 버튼)")

        pg.click('[data-toggle="saved"]')
        pg.wait_for_timeout(200)
        vids = visible_ids(pg)
        check(vids == ["ebs-primary"], f"저장함만 필터: 저장한 1곳만 표시 ({vids})")
        pg.click('[data-toggle="saved"]')
        pg.wait_for_timeout(150)

        # ---------------- category page: lazy list + saved-only empty state ----------------
        pg.goto(base_url + "science.html", wait_until="load")
        wait_ready(pg)
        check(pg.locator("#categoryGrid .card").count() == 24, "science.html: 첫 24장")
        check("남은 14곳" in pg.locator(".load-more:visible").inner_text(), "science.html: '더 보기 (남은 14곳)'")
        pg.locator(".load-more:visible").click()
        pg.wait_for_timeout(150)
        check(pg.locator("#categoryGrid .card").count() == c["cards"]["science"], f"science.html: 더 보기 후 {c['cards']['science']}장")
        check(pg.locator(".load-more:visible").count() == 0, "science.html: 더 보기 후 더 보기 버튼 사라짐")
        # reset for empty-state check: only saved ebs-primary (not science)
        pg.reload(wait_until="load")
        wait_ready(pg)
        pg.click('[data-toggle="saved"]')
        pg.wait_for_timeout(200)
        check(visible_count(pg) == 0, "science.html 저장함만: 이 과목 저장 0곳 → 카드 0장")
        check(pg.locator("#emptyState").is_visible(), "science.html 저장함만: 빈 상태 표시")
        et = pg.inner_text("#emptyTitle")
        check("이 과목에 저장한 곳이 없어요" in et and "전체 저장함 1곳" in et, f"science.html 저장함만: 안내 문구 '{et}'")
        check(pg.locator("#emptyOpenSaved").is_visible(), "science.html 저장함만: '저장함 열기' 버튼 표시")
        pg.screenshot(path=str(SHOTS / "desktop-category-saved-empty.png"))
        pg.click("#emptyOpenSaved")
        pg.wait_for_timeout(300)
        check(pg.locator("#savedDrawer").get_attribute("aria-hidden") == "false", "빈 상태 '저장함 열기': 드로어 열림")
        check("EBS 초등" in pg.inner_text("#drawerBody"), "빈 상태 '저장함 열기': 저장한 EBS 초등 표시")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(250)
        pg.click("#resetFilters")
        pg.wait_for_timeout(150)

        # ---------------- card open target (≥44px) + save separate ----------------
        box_open = pg.locator("#site-species .card-open").bounding_box()
        check(box_open is not None and box_open["height"] >= 44, f"카드 '사이트 열기' 버튼 높이 ≥44px ({box_open['height'] if box_open else None})")
        check(pg.get_attribute("#site-species .card-open", "target") == "_blank" and
              "noopener" in (pg.get_attribute("#site-species .card-open", "rel") or ""),
              "카드 '사이트 열기': 새 창 + noopener")
        check(pg.locator("#site-species .card-open [data-save], #site-species .save-btn.card-open").count() == 0,
              "카드 '사이트 열기'와 저장 버튼 분리")
        yt_badge = pg.inner_text("#site-yt-cocobora .b-youtube") if pg.locator("#site-yt-cocobora .b-youtube").count() else ""
        check("유튜브 · 일반 광고 가능" in yt_badge, f"유튜브 채널 배지 표시 ('{yt_badge}')")
        check("채널 열기" in pg.inner_text("#site-yt-cocobora .card-open"), "유튜브 카드 버튼 문구: '채널 열기'")

        # ---------------- history page filter + screenshot ----------------
        pg.goto(base_url + "history.html", wait_until="load")
        wait_ready(pg)
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "desktop-history-cards.png"))
        pg.click('[data-grade="초3~4"]')
        pg.click('[data-toggle="open"]')
        pg.wait_for_timeout(200)
        vids = visible_ids(pg)
        check(len(vids) > 0 and all(
            "초3~4" in (pg.get_attribute(f"#site-{i}", "data-grades") or "").split("|") and
            pg.get_attribute(f"#site-{i}", "data-login") == "무가입 바로 열기" for i in vids),
            "history.html: 학년+무가입 필터 동작")
        pg.click("#resetFilters")
        pg.wait_for_timeout(150)
        check(pg.locator("#jumpToBrowse").is_visible(), "history.html: '바로 목록 보기 ↓' 버튼")

        # ---------------- ebs page ----------------
        pg.goto(base_url + "ebs.html", wait_until="load")
        wait_ready(pg)
        check(pg.locator("#categoryGrid .card").count() == c["ebs"], f"ebs.html: 카드 {c['ebs']}장")
        check(pg.locator(".compare-table tbody tr").count() == c["ebs"], f"ebs.html: 비교표 {c['ebs']}행")
        ebs_faqs = next(cc["faqs"] for cc in data["categories"] if cc["id"] == "ebs")
        check(pg.locator(".faq-item").count() == len(ebs_faqs), f"ebs.html: FAQ {len(ebs_faqs)}개 (실제 {pg.locator('.faq-item').count()})")
        check("결제 전 무료부터 확인하세요" in pg.inner_text("#free-first"), "ebs.html: '결제 전 무료부터 확인하세요' 안내 박스")
        check("EBS 초등·수학·영어·교양 한눈에" == pg.inner_text("h1"), "ebs.html: h1 문구")
        pg.screenshot(path=str(SHOTS / "desktop-ebs-page.png"))
        pg.evaluate("document.getElementById('free-first').scrollIntoView()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "desktop-ebs-free-first.png"))
        pg.evaluate("document.getElementById('ebs-compare').scrollIntoView()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "desktop-ebs-compare.png"))
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.click('[data-toggle="open"]')
        pg.wait_for_timeout(200)
        vids = visible_ids(pg)
        want_open_ebs = [s["id"] for s in data["sites"] if "ebs" in s["cats"] and s["login"] == "무가입 바로 열기"]
        check(vids == want_open_ebs, f"ebs.html: '무가입만' 필터 → {want_open_ebs} (실제 {vids})")
        pg.click('[data-toggle="open"]')
        pg.click('[data-toggle="noads"]')
        pg.wait_for_timeout(200)
        vids = visible_ids(pg)
        want_noads_ebs = [s["id"] for s in data["sites"] if "ebs" in s["cats"] and s["ads"] == "광고 없음"]
        check(vids == want_noads_ebs, f"ebs.html: '광고 없음만' 필터 → 유튜브 제외 {len(vids)}곳 (기대 {len(want_noads_ebs)})")
        pg.click("#resetFilters")
        pg.wait_for_timeout(150)

        # ---------------- criteria page ----------------
        pg.goto(base_url + "criteria.html", wait_until="load")
        wait_ready(pg)
        check(pg.locator(".legend-table tbody tr").count() == 13, f"criteria.html: 배지 표 13행 (실제 {pg.locator('.legend-table tbody tr').count()})")
        pg.locator("#badges").scroll_into_view_if_needed()
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "desktop-criteria.png"))
        check(not errs and not failed, "criteria.html: 콘솔·요청 오류 0")
        pg.close()

        # ---------------- desktop home screenshots + first3 reading ----------------
        pg = ctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "index.html", wait_until="load")
        wait_ready(pg)
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "desktop-home-hero.png"))
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-home-browse.png"))
        pg.evaluate("document.getElementById('ebs-hub').scrollIntoView()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-home-ebs.png"))
        pg.locator("#ebs-hub").screenshot(path=str(SHOTS / "desktop-home-ebs-full.png"))
        pg.evaluate("document.getElementById('routines').scrollIntoView()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-home-routines.png"))
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.click('[data-cat="history"]')
        pg.click('[data-grade="초5~6"]')
        pg.click('[data-toggle="open"]')
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-home-filtered.png"))
        pg.click("#resetFilters")
        pg.wait_for_timeout(150)
        pg.click('[data-pick-grade="초3~4"]')
        pg.wait_for_timeout(400)
        pg.click('[data-first3-subj="reading"]')
        pg.wait_for_timeout(150)
        pg.locator("#first3").scroll_into_view_if_needed()
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "desktop-first3-reading.png"))
        check(not errs, f"홈 상호작용: 콘솔 오류 0 ({errs[:2]})")
        check(not failed, f"홈 상호작용: 실패 요청 0 ({failed[:2]})")
        pg.close()
        ctx.close()

        # ---------------- mobile 390px ----------------
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, locale="ko-KR")
        mctx.add_init_script("window.addEventListener('DOMContentLoaded', () => { document.documentElement.style.scrollBehavior = 'auto'; });")
        for page_name, kind, title in PAGES:
            pg = mctx.new_page()
            errs, failed = [], []
            attach_listeners(pg, errs, failed)
            pg.goto(base_url + page_name, wait_until="load")
            wait_ready(pg)
            sw = pg.evaluate("document.documentElement.scrollWidth")
            vw = pg.evaluate("window.innerWidth")
            check(sw <= vw == 390, f"[모바일 390] {page_name}: 가로 넘침 없음 ({sw}/{vw})")
            check(not errs and not failed, f"[모바일 390] {page_name}: 콘솔·요청 오류 0")
            if want_cards(kind):
                if kind == "home":
                    check(pg.locator('.hero-actions a[href="#browse"]').is_visible(), "[모바일 390] index.html: '목록 보기' 링크 표시")
                else:
                    check(pg.locator("#jumpToBrowse").is_visible(), f"[모바일 390] {page_name}: '바로 목록 보기 ↓' 버튼 표시")
            pg.close()

        pg = mctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "index.html", wait_until="load")
        wait_ready(pg)
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "mobile-home-hero.png"))
        check(pg.locator(".grade-card").count() == 6 and pg.locator(".grade-card").first.is_visible(), "모바일: 학년 카드 6개 첫 화면에 표시")
        m_hero_link = pg.locator('.hero-actions a[href="#browse"]')
        check(m_hero_link.is_visible(), "모바일: 히어로 '목록 보기' 링크 표시")
        m_hero_link.click()
        pg.wait_for_timeout(500)
        yb = pg.evaluate("document.getElementById('browse').getBoundingClientRect().top")
        check(abs(yb) < 260 and pg.evaluate("window.scrollY") > 200, f"모바일: '목록 보기' 클릭 → 목록으로 이동 (browse top={int(yb)})")
        pg.evaluate("document.getElementById('ebs-hub').scrollIntoView()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "mobile-home-ebs.png"))
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "mobile-home-browse.png"))
        pg.evaluate("window.scrollTo(0, document.querySelector('#allGrid .card').getBoundingClientRect().top + window.scrollY - 80)")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "mobile-home-cards.png"))
        box_open_m = pg.locator("#allGrid .card .card-open").first.bounding_box()
        check(box_open_m is not None and box_open_m["height"] >= 44, f"모바일: 카드 '사이트/채널 열기' 버튼 높이 ≥44px ({box_open_m['height'] if box_open_m else None})")
        pg.evaluate("window.scrollTo(0,0)")
        pg.click("#navToggle")
        pg.wait_for_timeout(200)
        check(pg.locator(".site-header").evaluate("el => el.classList.contains('nav-open')"), "모바일: 메뉴 토글 열림")
        check(pg.locator(".main-nav").is_visible(), "모바일: 메뉴 링크 표시")
        pg.screenshot(path=str(SHOTS / "mobile-nav-open.png"))
        pg.click("#navToggle")
        pg.wait_for_timeout(150)
        pg.evaluate("document.getElementById('site-ebsmath').scrollIntoView()")
        pg.wait_for_timeout(200)
        pg.click('#site-ebsmath [data-save]')
        pg.wait_for_timeout(150)
        pg.evaluate("window.scrollTo(0,0)")
        pg.click("#openSaved")
        pg.wait_for_timeout(300)
        box = pg.locator("#savedDrawer").bounding_box()
        check(box is not None and box["x"] >= -1 and box["x"] + box["width"] <= 391, f"모바일: 저장함 드로어가 화면 안에 ({box})")
        check("EBSMath" in pg.inner_text("#drawerBody"), "모바일: 드로어에 저장한 EBSMath 표시")
        pg.screenshot(path=str(SHOTS / "mobile-saved-drawer.png"))
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)
        # mobile first3 reading
        pg.click('[data-pick-grade="초3~4"]')
        pg.wait_for_timeout(400)
        pg.click('[data-first3-subj="reading"]')
        pg.wait_for_timeout(150)
        pg.locator("#first3").scroll_into_view_if_needed()
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "mobile-first3-reading.png"))
        check(not errs and not failed, f"모바일 상호작용: 콘솔·요청 오류 0 ({errs[:2]}, {failed[:2]})")
        pg.close()

        pg = mctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "ebs.html", wait_until="load")
        wait_ready(pg)
        pg.screenshot(path=str(SHOTS / "mobile-ebs-page.png"))
        pg.evaluate("document.getElementById('ebs-compare').scrollIntoView()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "mobile-ebs-compare.png"))
        check(not errs and not failed, "모바일 ebs.html: 콘솔·요청 오류 0")
        pg.close()

        pg = mctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "history.html", wait_until="load")
        wait_ready(pg)
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "mobile-history-cards.png"))
        check(not errs and not failed, "모바일 history.html: 콘솔·요청 오류 0")
        pg.close()
        mctx.close()

        browser.close()
    srv.shutdown()

    expected_shots = [
        "desktop-home-hero.png", "desktop-home-browse.png", "desktop-home-ebs.png", "desktop-home-ebs-full.png",
        "desktop-home-routines.png", "desktop-home-filtered.png", "desktop-first3-reading.png",
        "desktop-saved-drawer.png", "desktop-category-saved-empty.png",
        "desktop-ebs-page.png", "desktop-ebs-free-first.png", "desktop-ebs-compare.png", "desktop-history-cards.png", "desktop-criteria.png",
        "mobile-home-hero.png", "mobile-home-ebs.png", "mobile-home-browse.png", "mobile-home-cards.png", "mobile-nav-open.png",
        "mobile-saved-drawer.png", "mobile-first3-reading.png", "mobile-ebs-page.png", "mobile-ebs-compare.png", "mobile-history-cards.png",
    ]
    missing = [s for s in expected_shots if not (SHOTS / s).exists() or (SHOTS / s).stat().st_size < 5000]
    check(not missing, f"스크린샷 {len(expected_shots)}장 저장 완료 (누락 {missing})")

    log("")
    log(f"TOTAL: {len([l for l in lines if l.startswith('PASS ')])} passed, {len(fails)} failed")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("report:", REPORT)
    return 1 if fails else 0


def kind_matches(s, grade):
    return grade in s["grades"]


if __name__ == "__main__":
    sys.exit(main())
