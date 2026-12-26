#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""배움지도 — 정적 검증 + Playwright E2E + 스크린샷 (v4: d0cbb7b 구조 기준).

    python3 tools/e2e.py

(Playwright 브라우저가 시스템 라이브러리를 못 찾으면 LD_LIBRARY_PATH에 준비된 libs 경로를 넘겨 실행한다.)

로컬 http.server 로 사이트를 띄운 뒤
- 데이터/HTML/JSON-LD/내부 링크/외부 자산 정적 검사
- 캐시 버스팅(ASSET_VER·CACHE_NAME) 일관성, GA4 없음, 조사 오류 0, noopener 0 누락, 닫힌 서랍 inert
- index.html 경량 DOM·히어로 줄바꿈(keep-all + hero-line2)·인쇄 버튼 정렬(데스크톱 1920 / 모바일 390)
- 홈 나이 → 과목 → 방식 흐름, 6개 학년 국어·독서·문해력 상위 3곳(회귀 방지)
- list.html 초기 정적 카드 24장·hiddenArticles 0·DOM 노드 수/용량, 더 보기 지연 렌더링,
  동적 카드가 build.py의 정적 카드와 내용·구조 일치, 검색·다중 필터·URL 공유·저장함·자세히 토글
- 홈·전체 목록·과목 6종·기준·404 페이지 콘솔 오류 0, 가로 넘침 0 (데스크톱 1280·1920 / 모바일 390)
- docs/screenshots/ 최종 스크린샷 저장
"""
import functools
import html as html_lib
import http.server
import json
import re
import socketserver
import sys
import threading
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote

from playwright.sync_api import sync_playwright

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"
REPORT = ROOT / "docs" / "e2e-report-2026-12-26.txt"
YT_ADS = "유튜브 · 일반 광고 가능"
PAGE_SIZE = 24
GRADE_ORDER = ["유아 3~4세", "유아 5~7세", "초1~2", "초3~4", "초5~6", "중등 확장"]
FORMAT_ORDER = ["영상", "퀴즈·실습", "읽을거리", "체험·게임"]

PAGES = [
    ("index.html", "home", "배움지도 | 부모가 고른 유아·초등 위주 학습 사이트"),
    ("list.html", "list", "전체 목록 | 배움지도"),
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

# 이전 버전에서 검증해 둔 6개 학년 국어·독서·문해력 '먼저 열어 볼 3곳'
READING_TOP3_EXPECT = {
    "유아 3~4세": ["국립어린이청소년도서관", "EBS 키즈 (유아방송)"],
    "유아 5~7세": ["국립어린이청소년도서관", "국립한글박물관", "EBS 키즈 (유아방송)"],
    "초1~2": ["국립어린이청소년도서관", "독서로", "EBS 초등 문해력"],
    "초3~4": ["국립어린이청소년도서관", "독서로", "EBS 초등 문해력"],
    "초5~6": ["국립어린이청소년도서관", "독서로", "EBS 초등 문해력"],
    "중등 확장": ["Project Gutenberg", "한국민족문화대백과사전", "우리말샘"],
}
READING_CORE_IDS = ("nlcy", "read365", "ebs-literacy")
READING_DIRECT_IDS = ("ebs-hanja", "hangeul-museum", "ebs-kids-web", "icdl", "gutenberg")
READING_REFERENCE_IDS = ("kdict", "opendict", "korean-go", "nl-go", "encykorea")

# 조사 오류(기계적 치환 흔적)와 중복 화살표
JOSA_ERROR_PATTERNS = {
    "을(를)": r"을\(를\)", "은(는)": r"은\(는\)", "이(가)": r"이\(가\)", "(으)로": r"\(으\)로",
    "영상로": r"영상로", "실습로": r"실습로", "게임로": r"게임로", "↓ 중복": r"↓[^\n<]*↓",
}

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


def site_level(s):
    f = set(s["formats"])
    if "읽을거리" in f and "체험·게임" not in f and "퀴즈·실습" not in f:
        return "심화"
    if "체험·게임" in f or f == {"영상"}:
        return "처음"
    if "읽을거리" in f and s["official"] and "영상" not in f:
        return "심화"
    return "보통"


def base_score(s):
    b = {"무가입 바로 열기": 3, "일부 로그인": 1, "무료 가입 필요": 0}[s["login"]]
    b += 3 if s["ads"] == "광고 없음" else (1 if s["ads"] == "일부 광고" else -3)
    if s["official"]:
        b += 3
    if s["region"] == "국내":
        b += 2
    if s["cost"] != "무료":
        b -= 2
    b += max(0, 3 - len([g for g in s["grades"] if g != "중등 확장"]))
    b += min(len(s["formats"]), 3) * 0.1
    return b


def reading_adjustment(s):
    if s["id"] in READING_REFERENCE_IDS:
        return -6
    if s["id"] in READING_CORE_IDS:
        return 7
    if s["id"] in READING_DIRECT_IDS:
        return 3
    return 0


def expected_reading_top3(data):
    out = {}
    for g in GRADE_ORDER:
        pool = [s for s in data["sites"]
                if s.get("kind") not in ("부모용", "프로그램·행사")
                and not (g == "초1~2" and s["id"] == "ebs-kids-web")
                and g in s["grades"] and "reading" in s["cats"]]
        pool.sort(key=lambda s: (0 if s.get("kind") == "학습 사이트" else 1,
                                 -(base_score(s) + reading_adjustment(s))))
        out[g] = [s["name"] for s in pool[:3]]
    return out


def expected_filter_count(sites, cat=None, grade=None, level=None, fmt=None, region=None,
                           open_only=False, noads_only=False, official_only=False, korean_only=False,
                           saved=None, material_only=False, parent_only=False, yt_hidden=False,
                           skill=None):
    n = 0
    for s in sites:
        if cat and cat not in s["cats"]:
            continue
        if grade and grade not in s["grades"]:
            continue
        if level and site_level(s) != level:
            continue
        if fmt and fmt not in s["formats"]:
            continue
        if region and s["region"] != region:
            continue
        if open_only and s["login"] != "무가입 바로 열기":
            continue
        if noads_only and s["ads"] != "광고 없음":
            continue
        if official_only and not s["official"]:
            continue
        if korean_only and not (s.get("korean") or s.get("lang_level") == "한국어 지원"):
            continue
        if saved is not None and s["id"] not in saved:
            continue
        if material_only and s.get("kind", "학습 사이트") != "학습 사이트":
            continue
        if parent_only and s.get("kind") != "부모용":
            continue
        if yt_hidden and saved is None and s["ads"].startswith("유튜브"):
            continue
        if skill and skill not in s.get("skills", []):
            continue
        n += 1
    return n


# ---------------------------------------------------------------------------
# 정적 검사
# ---------------------------------------------------------------------------
def static_checks(data):
    site = data["site"]
    base = site["base_url"]
    sites = data["sites"]
    cats = data["categories"]
    ids = [s["id"] for s in sites]
    total = len(sites)

    check(total == 163, f"데이터: 수록 사이트 163곳 (실제 {total})")
    check(len(set(ids)) == len(ids), "데이터: 사이트 id 중복 없음")
    check(all(s["url"].startswith("https://") for s in sites), "데이터: 모든 URL https")
    check(all(s["region"] in ("국내", "해외") for s in sites), "데이터: region 값 유효")
    check(all(s["ads"] in ("광고 없음", "일부 광고", YT_ADS) for s in sites), "데이터: ads 값 유효")
    check(all(s["cost"] in ("무료", "부분 유료") for s in sites), "데이터: cost 값 유효")
    check(all(s["login"] in ("무가입 바로 열기", "일부 로그인", "무료 가입 필요") for s in sites), "데이터: login 값 유효")
    check(all(len(s["desc"]) >= 30 and len(s["tip"]) >= 15 and s.get("safety") for s in sites),
          "데이터: 모든 카드에 설명·활용 팁·안전 한 줄")
    check(all(s.get("org") for s in sites), "데이터: 모든 카드에 운영 기관(org)")

    for page, _, _ in PAGES:
        check((ROOT / page).exists(), f"파일 존재: {page}")
    for extra in ["sitemap.xml", "robots.txt", ".nojekyll", "manifest.json", "sw.js",
                  "assets/style.css", "assets/app.js", "assets/data.js", "assets/favicon.svg",
                  "assets/og-image.png", "assets/icon-192.png", "assets/icon-512.png",
                  "data/sites.json", "tools/build.py", "tools/check_links.py",
                  ".github/workflows/check-links.yml", "LICENSE", "README.md"]:
        check((ROOT / extra).exists(), f"파일 존재: {extra}")

    # ---- build.py 설정: GA4 없음 · 캐시 버스팅 ----
    build_py = read("tools/build.py")
    check('GA_MEASUREMENT_ID = ""' in build_py, "GA4: build.py GA_MEASUREMENT_ID 비어 있음(추적 없음)")
    check('SEARCH_CONSOLE_VERIFICATION = ""' in build_py, "GA4: build.py SEARCH_CONSOLE_VERIFICATION 비어 있음")
    m_ver = re.search(r'ASSET_VER = "([^"]+)"', build_py)
    m_cache = re.search(r'CACHE_NAME = "([^"]+)"', build_py)
    asset_ver = m_ver.group(1) if m_ver else ""
    cache_name = m_cache.group(1) if m_cache else ""
    check(asset_ver == "20261226-14", f"캐시 버스팅: ASSET_VER = 20261226-14 (실제 {asset_ver})")
    check(cache_name == "baeum-map-v14", f"캐시 버스팅: CACHE_NAME = baeum-map-v14 (실제 {cache_name})")
    sw = read("sw.js")
    check(f"const CACHE='{cache_name}'" in sw, "sw.js: 새 CACHE 이름")
    for a in ("style.css", "app.js", "data.js"):
        check(f"assets/{a}?v={asset_ver}" in sw, f"sw.js SHELL: assets/{a}?v={asset_ver}")
    check("20261226-13" not in sw and "baeum-map-v13" not in sw, "sw.js: 구버전(v13) 문자열 없음")

    # ---- assets/data.js (list.html 지연 렌더링 데이터) ----
    raw = read("assets/data.js")
    check(raw.startswith("window.BAEUM_DATA=") and raw.rstrip().endswith(";"), "assets/data.js: window.BAEUM_DATA 할당")
    payload = json.loads(raw[len("window.BAEUM_DATA="):].rstrip().rstrip(";"))
    slim = payload.get("sites", [])
    check(len(slim) == total, f"assets/data.js: 사이트 {total}곳 (실제 {len(slim)})")
    need = ("id", "name", "url", "catNames", "cost", "login", "skills", "desc", "why", "kind", "ads",
            "g", "c", "o", "r", "lv", "f", "full", "tip", "safety", "lang", "kr")
    missing = [s.get("id") for s in slim if any(k not in s for k in need)]
    check(not missing, f"assets/data.js: 카드 렌더링 필드(full·tip·safety·lang·kr 포함) 모두 있음 (누락 {missing[:3]})")
    check(all(c.get("icon") for c in payload.get("categories", [])), "assets/data.js: 카테고리 아이콘 포함")
    check(payload.get("verified") == site["last_verified"], "assets/data.js: 확인일(verified) 포함")
    check(payload.get("repo") == site["repo_url"], "assets/data.js: 저장소 주소(repo) 포함")

    # ---- 페이지별 정적 검사 ----
    for page, kind, want_title in PAGES:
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
        if kind == "list":
            check("CollectionPage" in types and "ItemList" in types, "list.html: CollectionPage + ItemList JSON-LD")
        elif kind != "404":
            check("BreadcrumbList" in types, f"{page}: BreadcrumbList JSON-LD")
        if kind in ("home", "list") or kind in [c["id"] for c in cats]:
            check("CollectionPage" in types, f"{page}: CollectionPage JSON-LD")
        if kind == "home" or kind in [c["id"] for c in cats]:
            check("FAQPage" in types, f"{page}: FAQPage JSON-LD")
        if kind == "home":
            check("WebSite" in types, "index.html: WebSite JSON-LD")
        if kind == "404":
            check('name="robots" content="noindex,follow"' in html_doc, "404.html: noindex")
        check(re.search(r'<aside class="saved-drawer"[^>]*\binert\b', html_doc) is not None, f"{page}: 닫힌 저장함 드로어 inert")
        check('<link rel="manifest" href="manifest.json">' in html_doc, f"{page}: manifest.json 연결")
        check(f'assets/style.css?v={asset_ver}' in html_doc and f'assets/app.js?v={asset_ver}' in html_doc
              and f'assets/data.js?v={asset_ver}' in html_doc, f"{page}: 자산 ?v={asset_ver} 버전 일치")
        check("20261226-13" not in html_doc, f"{page}: 구버전 자산 버전 없음")
        check("googletagmanager" not in html_doc and "gtag(" not in html_doc and not re.search(r"G-[A-Z0-9]{8,}", html_doc),
              f"{page}: GA4 추적 스크립트·측정 ID 없음")
        ext_links = re.findall(r'<a href="(https?://[^"]+)"([^>]*)>', html_doc)
        bad_rel = [u for u, attrs in ext_links if 'target="_blank"' not in attrs or "noopener" not in attrs]
        check(not bad_rel, f"{page}: 외부 링크 {len(ext_links)}개 모두 target=_blank + noopener")
        assets = re.findall(r'<(?:script|iframe)[^>]+src="(https?://[^"]+)"', html_doc) + \
                 re.findall(r'<link[^>]+rel="(?:stylesheet|preload|modulepreload|preconnect)"[^>]+href="(https?://[^"]+)"', html_doc)
        check(not assets, f"{page}: 외부 스크립트·스타일·프레임 없음 (자체 호스팅)")
        ext_imgs = [u for u in re.findall(r'<img[^>]+src="(https?://[^"]+)"', html_doc) if '/favicon.ico' not in u]
        check(not ext_imgs, f"{page}: 외부 이미지는 파비콘 핫링크뿐 (그 외 {len(ext_imgs)}개)")
        hits = {k: len(re.findall(p, html_doc)) for k, p in JOSA_ERROR_PATTERNS.items()}
        hits = {k: v for k, v in hits.items() if v}
        check(not hits, f"{page}: 조사 오류·중복 화살표 0 (발견 {hits})")

        cards = re.findall(r'<article class="card" id="site-([^"]+)"', html_doc)
        if kind == "list":
            want_cards = sites[:PAGE_SIZE]
        elif kind == "home":
            want_cards = []
        elif kind in [c["id"] for c in cats]:
            want_cards = [s for s in sites if kind in s["cats"]]
        else:
            want_cards = []
        check(len(cards) == len(want_cards), f"{page}: 초기 정적 카드 {len(want_cards)}장 (실제 {len(cards)})")
        check(cards == [s["id"] for s in want_cards], f"{page}: 정적 카드 순서가 데이터 순서와 일치")
        if want_cards:
            check(html_doc.count('class="badge b-date"') == len(want_cards), f"{page}: 카드마다 확인일 배지")
            check(html_doc.count('class="badge b-region ') == len(want_cards), f"{page}: 카드마다 국내/해외 배지")
            ads_badges = html_doc.count('class="badge b-noads"') + html_doc.count('class="badge b-adssome"') + \
                         html_doc.count('class="badge b-youtube"')
            want_ads = len(want_cards) + len([s for s in want_cards if s["ads"].startswith("유튜브")])
            check(ads_badges == want_ads, f"{page}: 카드마다 광고 배지 (유튜브는 '부모와 함께 시청' 포함 {ads_badges}/{want_ads})")
            check(html_doc.count('data-save="') == len(want_cards), f"{page}: 카드마다 저장 버튼")
            check('class="card-open"' not in html_doc, f"{page}: 카드 큰 열기 버튼 중복 없음")

    # ---- list.html: 지연 렌더링 도구·안내 ----
    list_html = read("list.html")
    for token in ('id="allGrid"', 'id="searchInput"', 'id="filterPanel"', 'id="filterToggle"',
                  'id="skillSelect"', 'id="sharePage"', 'id="resetFilters"', 'id="emptyState"',
                  'data-toggle="youtube"', 'data-toggle="parent"', 'data-toggle="material"', 'data-toggle="saved"'):
        check(token in list_html, f"list.html: {token} 포함")
    yt_n = len([s for s in sites if s["ads"].startswith("유튜브")])
    check(f"유튜브 {yt_n}곳 숨기기" in list_html, f"list.html: '유튜브 {yt_n}곳 숨기기' 필터 라벨")
    check("처음 24곳만 보여요" in list_html and "<noscript>" in list_html, "list.html: 스크립트 꺼짐 안내(noscript)")
    check(list_html.count('<article class="card"') == PAGE_SIZE == len(sites[:PAGE_SIZE]),
          f"list.html: 정적 카드 {PAGE_SIZE}장만 포함 (실제 {list_html.count('<article class=\"card\"')})")

    # ---- index.html: 히어로 줄바꿈·인쇄 버튼 구조 ----
    home = read("index.html")
    check('<h1>부모가 고른 <em>유아·초등 위주 학습 사이트</em>,<br><span class="hero-line2">한 장의 지도로</span></h1>' in home,
          "index.html: 히어로 h1이 강조 구문 뒤에서 줄바꿈(hero-line2)")
    check('class="hero-line2"' in home and "first3-bar" not in home, "index.html: 첫 3곳 바(first3-bar) 제거")
    check('id="printChecklist"' in home and 'class="action-row"' in home, "index.html: 인쇄 버튼이 action-row 안에 있음")
    css = read("assets/style.css")
    check("word-break: keep-all" in css, "style.css: 히어로 h1 keep-all")
    check(".hero-line2 { white-space: nowrap; }" in css, "style.css: hero-line2 nowrap")
    check(".action-row {" in css and ".action-row .print-checklist" in css, "style.css: action-row·인쇄 버튼 정렬 규칙")
    check(re.search(r"<div class=\"action-row\">\s*<a class=\"more-list-link\" id=\"browseLink\"", home) is not None,
          "index.html: action-row 안에서 전체 목록 링크 다음에 인쇄 버튼")
    pr_m = re.search(r'<button class="btn btn-ghost btn-sm print-checklist" type="button" id="printChecklist" hidden>', home)
    check(pr_m is not None, "index.html: 인쇄 버튼은 나이 선택 전 hidden 상태로 시작")

    # ---- criteria.html: 수동 조정 공개표에 국어 보정 반영 ----
    criteria = read("criteria.html")
    check("수동 조정" in criteria, "criteria.html: 수동 조정 공개표 섹션")
    for sid_name, delta in [("국립어린이청소년도서관", "+7"), ("독서로", "+7"), ("EBS 초등 문해력", "+7"),
                            ("표준국어대사전", "-6"), ("국립국어원", "-6"), ("국립중앙도서관", "-6")]:
        pat = rf"국어·독서·문해력</td><td>{re.escape(sid_name)}</td><td>[0-9.]+</td><td>{re.escape(delta)}</td>"
        n = len(re.findall(pat, criteria))
        check(n >= 1, f"criteria.html: {sid_name} {delta} 조정 공개 ({n}행)")
    for label, site_name, delta in [("유아 만 3~4세", "국립어린이청소년도서관", "+7"), ("유아 만 5~7세", "국립어린이청소년도서관", "+7"),
                                    ("초1~2", "국립어린이청소년도서관", "+7"), ("초3~4", "국립어린이청소년도서관", "+7"),
                                    ("초5~6", "국립어린이청소년도서관", "+7"), ("중등 확장", "Project Gutenberg", "+3"),
                                    ("중등 확장", "한국민족문화대백과사전", "-6")]:
        pat = rf"{re.escape(label)} · 국어·독서·문해력</td><td>{re.escape(site_name)}</td><td>[0-9.]+</td><td>{re.escape(delta)}</td>"
        check(re.search(pat, criteria) is not None, f"criteria.html: {label} 국어 {site_name} {delta} 행 (초5~6 한정이 아닌 전 학년 적용)")

    # ---- 국어 추천 정렬 기대값 (독립 계산) ----
    exp_top3 = expected_reading_top3(data)
    check(exp_top3 == READING_TOP3_EXPECT, f"국어 추천 기대값: 6개 학년 모두 이전 검증값과 일치 → {exp_top3}")
    for g, names in READING_TOP3_EXPECT.items():
        if g in ("초1~2", "초3~4", "초5~6"):
            check(names == ["국립어린이청소년도서관", "독서로", "EBS 초등 문해력"],
                  f"국어 추천 {g}: 국립어린이청소년도서관·독서로·EBS 초등 문해력")
    for bad in ("표준국어대사전", "국립국어원", "국립중앙도서관", "우리말샘"):
        check(all(bad not in READING_TOP3_EXPECT[g] for g in ("초1~2", "초3~4", "초5~6")),
              f"국어 추천 초등: 참고 포털 '{bad}'이 먼저 열어 볼 3곳에 없음")

    # ---- sw.js / manifest ----
    manifest = json.loads(read("manifest.json"))
    check(manifest.get("name") == "배움지도" and manifest.get("display") == "standalone", "manifest.json: 이름·standalone")
    check(len(manifest.get("icons", [])) == 3, "manifest.json: 아이콘 3종")
    check("if(e.request.mode==='navigate')" in sw, "sw.js: 내비게이션 네트워크 우선")


# ---------------------------------------------------------------------------
# 동적 카드 ↔ build.py 정적 카드 비교 도우미
# ---------------------------------------------------------------------------
def text_of(fragment):
    t = re.sub(r"<[^>]+>", " ", fragment)
    return html_lib.unescape(t)


class ShapeParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out = []

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        cls = " ".join(sorted(d.get("class", "").split()))
        extra = ""
        if tag == "span" and "badge" in cls.split():
            extra = "|" + (d.get("title") or "")
        if tag == "img":
            return
        self.out.append(f"{tag}.{cls}{extra}")


def shape_of_card_html(h):
    p = ShapeParser()
    p.feed(h)
    return p.out[1:]  # 루트 article 제외


def browser_helpers():
    return r"""
      window.__stats = () => {
        const rc = document.getElementById('resultCount');
        let visible = null, matched = null, total = null;
        if (rc) {
          const m = rc.textContent.match(/(\d+)곳 표시 · 조건에 맞는 곳 (\d+)곳 · 전체 (\d+)곳/);
          if (m) { visible = +m[1]; matched = +m[2]; total = +m[3]; }
        }
        const lm = document.querySelector('.load-more');
        const grid = document.querySelector('.cards');
        const cardArts = [...document.querySelectorAll('article.card')];
        return {
          visible, matched, total, countText: rc ? rc.textContent : '',
          gridCards: grid ? grid.querySelectorAll('.card').length : 0,
          gridVisible: grid ? grid.querySelectorAll('.card:not([hidden])').length : 0,
          gridHidden: grid ? [...grid.querySelectorAll('.card')].filter(c => c.hidden).length : 0,
          articles: cardArts.length,
          hiddenArticles: cardArts.filter(a => a.hidden || a.closest('[hidden]')).length,
          nodes: document.getElementsByTagName('*').length,
          outer: document.documentElement.outerHTML.length,
          moreHidden: lm ? lm.hidden : null, moreText: lm ? lm.textContent : '',
          emptyVisible: (() => { const e = document.getElementById('emptyState'); return !!e && !e.hidden; })(),
          emptyTitle: (() => { const e = document.getElementById('emptyTitle'); return e ? e.textContent : ''; })(),
          allSitesHidden: (() => { const e = document.getElementById('allSites'); return !!e && e.hidden; })(),
          url: decodeURIComponent(location.search),
          scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth,
          pressed: {
            grade: (document.querySelector('button[data-grade][aria-pressed="true"]') || {}).getAttribute ? document.querySelector('button[data-grade][aria-pressed="true"]').getAttribute('data-grade') : null,
            cat: (document.querySelector('button[data-cat][aria-pressed="true"]') || {}).getAttribute ? document.querySelector('button[data-cat][aria-pressed="true"]').getAttribute('data-cat') : null,
            level: (document.querySelector('button[data-level][aria-pressed="true"]') || {}).getAttribute ? document.querySelector('button[data-level][aria-pressed="true"]').getAttribute('data-level') : null
          }
        };
      };
      window.__cardIds = (onlyVisible) => [...document.querySelectorAll('.cards .card')]
        .filter(c => !onlyVisible || !c.hidden).map(c => c.getAttribute('data-id'));
      window.__noopenerBad = () => [...document.querySelectorAll('a[target="_blank"]')].filter(a => (a.getAttribute('rel') || '').indexOf('noopener') === -1).map(a => a.href);
    """


def main():
    data = json.loads(read("data/sites.json"))
    sites = data["sites"]
    cats = data["categories"]
    by_id = {s["id"]: s for s in sites}
    total = len(sites)

    static_checks(data)

    # build.py의 card_html로 모든 카드의 기대 내용·구조 계산
    sys.path.insert(0, str(ROOT / "tools"))
    import build as site_build  # noqa: E402
    site_build.VERIFIED_DATE = data["site"]["last_verified"]
    cats_by_id = {c["id"]: c for c in cats}
    expected_cards = {}
    for s in sites:
        h = site_build.card_html(s, cats_by_id)
        head = h[:h.index('<div class="card-top">')]
        attrs = dict(re.findall(r'(data-[a-z]+|id|class)="([^"]*)"', head))
        links = [html_lib.unescape(x) for x in re.findall(r'<a [^>]*href="([^"]*)"[^>]*>', h)]
        save_aria = html_lib.unescape(re.search(r'data-save="[^"]*" aria-pressed="false"\s+aria-label="([^"]*)"', h).group(1))
        expected_cards[s["id"]] = {
            "attrs": attrs,
            "text": re.sub(r"\s+", "", text_of(h)),
            "links": links,
            "saveAria": save_aria,
            "shape": shape_of_card_html(h),
        }

    SHOTS.mkdir(parents=True, exist_ok=True)
    # 이 스크립트가 저장하는 파일만 덮어쓴다. 다른 문서용 스크린샷은 건드리지 않는다.
    for name in ("desktop-home-hero.png", "desktop-first3-reading.png", "desktop-home-actions.png", "desktop-list.png",
                 "desktop-saved-drawer.png", "desktop-category-reading.png", "desktop-criteria.png",
                 "mobile-home-hero.png", "mobile-first3-reading.png", "mobile-list.png"):
        if (SHOTS / name).exists():
            (SHOTS / name).unlink()

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base_url = f"http://127.0.0.1:{port}/"
    host_only = f"127.0.0.1:{port}"

    def attach(pg, errs, failed):
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        pg.on("response", lambda r: failed.append(f"{r.status} {r.url}") if r.status >= 400 and r.url.startswith(base_url) else None)
        pg.on("requestfailed", lambda r: failed.append(f"requestfailed {r.url}") if r.url.startswith(base_url) else None)

    def ready(pg, ms=350):
        pg.wait_for_timeout(ms)
        pg.evaluate(browser_helpers())

    def stats(pg):
        return pg.evaluate("window.__stats()")

    def card_ids(pg, only_visible=False):
        return pg.evaluate("window.__cardIds(%s)" % ("true" if only_visible else "false"))

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])

        # ---------------- 1) 데스크톱 1280: 전 페이지 로드 ----------------
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        ctx.add_init_script("window.addEventListener('DOMContentLoaded', () => { document.documentElement.style.scrollBehavior = 'auto'; });")
        for page_name, kind, title in PAGES:
            pg = ctx.new_page()
            errs, failed = [], []
            attach(pg, errs, failed)
            pg.goto(base_url + page_name, wait_until="load")
            ready(pg)
            check(pg.title() == title, f"[브라우저 1280] {page_name}: title 로드")
            sw_w = pg.evaluate("document.documentElement.scrollWidth")
            vw = pg.evaluate("window.innerWidth")
            check(sw_w <= vw, f"[브라우저 1280] {page_name}: 가로 넘침 없음 ({sw_w}/{vw})")
            if kind == "list":
                st = stats(pg)
                check(st["gridCards"] == PAGE_SIZE and st["articles"] == PAGE_SIZE, f"[브라우저 1280] list.html: 초기 카드 {PAGE_SIZE}장만 DOM에 있음 (실제 {st['gridCards']})")
                check(st["hiddenArticles"] == 0, f"[브라우저 1280] list.html: 초기 hiddenArticles 0 (실제 {st['hiddenArticles']})")
                check(st["visible"] == PAGE_SIZE and st["matched"] == total and st["total"] == total,
                      f"[브라우저 1280] list.html: 결과 수 '24곳 표시 · 조건에 맞는 곳 163곳 · 전체 163곳' ({st['countText']})")
            if kind == "home":
                check(pg.locator("article.card").count() == 0, "[브라우저 1280] index.html: 정적 카드 0")
                check(pg.locator("#flow").is_hidden(), "[브라우저 1280] index.html: 첫 방문엔 흐름 접힘")
                check(pg.locator("#printChecklist").is_hidden(), "[브라우저 1280] index.html: 나이 선택 전 인쇄 버튼 숨김")
            if kind == "404":
                check("noindex" in pg.locator('meta[name="robots"]').get_attribute("content"), "[브라우저 1280] 404.html: noindex")
            check(pg.evaluate("document.getElementById('savedDrawer').inert === true"), f"[브라우저 1280] {page_name}: 닫힌 저장함 드로어 inert")
            check(not errs, f"[브라우저 1280] {page_name}: 콘솔 오류 0 (오류: {errs[:2]})")
            check(not failed, f"[브라우저 1280] {page_name}: 실패 요청 0 (실패: {failed[:2]})")
            hosts = pg.evaluate("performance.getEntriesByType('resource').filter(r => r.initiatorType !== 'img').map(r => new URL(r.name).host)")
            check(all(h == host_only for h in hosts), f"[브라우저 1280] {page_name}: 스크립트·스타일 등 리소스가 모두 로컬 (파비콘 제외)")
            pg.close()

        # ---------------- 2) index.html 데스크톱 1920: DOM·줄바꿈·인쇄 버튼·국어 추천 ----------------
        dctx = browser.new_context(viewport={"width": 1920, "height": 1080}, locale="ko-KR")
        dctx.add_init_script("""
          window.addEventListener('DOMContentLoaded', () => { document.documentElement.style.scrollBehavior = 'auto'; });
          window.__printed = 0; window.print = () => { window.__printed++; };
        """)
        pg = dctx.new_page()
        errs, failed = [], []
        attach(pg, errs, failed)
        pg.goto(base_url + "index.html", wait_until="load")
        ready(pg, 450)
        met = pg.evaluate("""() => {
          const h1 = document.querySelector('.hero h1');
          const em = h1.querySelector('em'); const l2 = h1.querySelector('.hero-line2');
          const er = [...em.getClientRects()].map(r => [Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)]);
          const l2r = l2.getBoundingClientRect(); const h1r = h1.getBoundingClientRect();
          const cs = getComputedStyle(h1); const cs2 = getComputedStyle(l2);
          return {nodes: document.getElementsByTagName('*').length, outer: document.documentElement.outerHTML.length,
            h1: [Math.round(h1r.left), Math.round(h1r.top), Math.round(h1r.right), Math.round(h1r.bottom)],
            emRects: er, l2: [Math.round(l2r.left), Math.round(l2r.top), Math.round(l2r.right), Math.round(l2r.bottom)],
            fs: parseFloat(cs.fontSize), lh: parseFloat(cs.lineHeight), wb: cs.wordBreak, l2ws: cs2.whiteSpace,
            flowHidden: document.getElementById('flow').hidden, printHidden: document.getElementById('printChecklist').hidden,
            scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth};
        }""")
        log(f"INFO index.html 1920: nodes={met['nodes']} outerHTML={met['outer']}chars h1={met['fs']}px/{met['lh']}px em={met['emRects']} l2={met['l2']}")
        check(met["nodes"] <= 800, f"DOM 경량화: index.html 노드 {met['nodes']}개 ≤ 800 (수정 전 532)")
        check(met["outer"] <= 70000, f"DOM 경량화: index.html outerHTML {met['outer']}자 ≤ 70,000")
        check(met["wb"] == "keep-all", f"줄바꿈: h1 word-break keep-all ({met['wb']})")
        check(met["l2ws"] == "nowrap", f"줄바꿈: '한 장의 지도로' nowrap ({met['l2ws']})")
        check(len(met["emRects"]) == 1, f"줄바꿈: 강조 구문이 한 줄에 통째로 (줄 수 {len(met['emRects'])})")
        check(met["emRects"][0][3] <= met["l2"][1] + 2 and met["l2"][1] >= met["emRects"][0][3] - 2,
              f"줄바꿈: '한 장의 지도로'가 다음 줄에서 시작 (em 끝 {met['emRects'][0][3]} → l2 시작 {met['l2'][1]})")
        check(abs(met["l2"][0] - met["h1"][0]) <= 2, f"줄바꿈: 둘째 줄 왼쪽 정렬 (h1 left {met['h1'][0]}, l2 left {met['l2'][0]})")
        check(met["l2"][2] <= met["h1"][2] and met["l2"][3] - met["l2"][1] <= met["lh"] + 2,
              f"줄바꿈: '한 장의 지도로'가 한 줄 안에 들어옴 ({met['l2']}, 줄 높이 {met['lh']})")
        check(met["h1"][3] - met["h1"][1] <= met["lh"] * 2 + 4, f"줄바꿈: h1은 정확히 두 줄 ({met['h1'][3]-met['h1'][1]}px ≤ {met['lh']*2}px)")
        check(met["scrollW"] <= met["innerW"] == 1920, f"1920 index.html: 가로 넘침 없음 ({met['scrollW']}/{met['innerW']})")
        check(met["flowHidden"] and met["printHidden"], "인쇄 버튼: 나이 선택 전 숨김")

        # 나이 선택 → 흐름 열림 + 인쇄 버튼이 전체 목록 링크와 한 줄에 정렬
        pg.click('[data-pick-grade="초3~4"]')
        pg.wait_for_timeout(450)
        geo = pg.evaluate("""() => {
          const pb = document.getElementById('printChecklist'); const link = document.getElementById('browseLink');
          const row = document.querySelector('.action-row');
          const pr = pb.getBoundingClientRect(); const lr = link.getBoundingClientRect(); const rr = row.getBoundingClientRect();
          return {flowHidden: document.getElementById('flow').hidden, printHidden: pb.hidden, printVisible: !!(pr.width && pr.height),
            print: [Math.round(pr.left), Math.round(pr.top), Math.round(pr.right), Math.round(pr.bottom)],
            link: [Math.round(lr.left), Math.round(lr.top), Math.round(lr.right), Math.round(lr.bottom)],
            row: [Math.round(rr.left), Math.round(rr.top), Math.round(rr.right), Math.round(rr.bottom)],
            summary: document.getElementById('browseSummary').textContent, url: decodeURIComponent(location.search)};
        }""")
        log(f"INFO 인쇄 버튼 1920: row={geo['row']} link={geo['link']} print={geo['print']}")
        check(geo["flowHidden"] is False and geo["printHidden"] is False and geo["printVisible"], "인쇄 버튼: 나이 선택 후 표시")
        check(geo["link"][2] <= geo["print"][0] + 1, f"인쇄 버튼: 전체 목록 링크 오른쪽에 있음 (link right {geo['link'][2]} ≤ print left {geo['print'][0]})")
        check(abs(geo["print"][1] - geo["link"][1]) <= 2 and abs(geo["print"][3] - geo["link"][3]) <= 2,
              f"인쇄 버튼: 링크와 같은 줄·같은 높이 (link {geo['link'][1]}-{geo['link'][3]}, print {geo['print'][1]}-{geo['print'][3]})")
        check(geo["print"][2] <= geo["row"][2] + 1 and geo["link"][0] >= geo["row"][0] - 1,
              f"인쇄 버튼: action-row 안에 정렬 ({geo['row']})")
        check(abs(geo["print"][2] - geo["row"][2]) <= 1, f"인쇄 버튼: action-row 오른쪽 끝에 맞춤 (print right {geo['print'][2]} = row right {geo['row'][2]})")
        check("초3~4 전체 113곳 더 찾아보기" in geo["summary"], f"전체 목록 링크 문구 ({geo['summary']})")
        check("grade=" in geo["url"] and "초3~4" in geo["url"], f"나이 선택 URL 동기화 ({geo['url']})")

        # 과목 선택 → 국어 첫 3곳
        pg.click('#subjectChips button:has-text("국어·독서·문해력")')
        pg.wait_for_timeout(450)
        res = pg.evaluate("""() => ({
          title: document.getElementById('resultTitle').textContent,
          top: [...document.querySelectorAll('#resultList .result-row')].map(r => {
            const sp = r.querySelector('.site-name > span:last-child');
            return sp ? sp.textContent : r.querySelector('.site-name').textContent;
          }),
          topCount: document.querySelectorAll('#resultList .result-top').length,
          today: !!document.querySelector('#todayPick:not([hidden])'),
          routines: !document.getElementById('routines').hidden,
          levelVisible: !document.getElementById('levelStep').hidden,
          url: decodeURIComponent(location.search),
          bad: window.__noopenerBad()
        })""")
        log(f"INFO 초3~4 국어 결과: {res['title']} / 상위 {res['top'][:3]}")
        check(res["top"][:3] == READING_TOP3_EXPECT["초3~4"], f"홈 초3~4 국어 먼저 열어 볼 3곳 = {READING_TOP3_EXPECT['초3~4']} (실제 {res['top'][:3]})")
        check(res["topCount"] == 3, f"홈 초3~4 국어: result-top 3줄 (실제 {res['topCount']})")
        check("13곳" in res["title"] and "먼저 열어 볼 3곳" in res["title"], f"홈 결과 제목 ({res['title']})")
        check(res["today"], "홈: '오늘 저녁 10분' 추천 표시")
        check(res["routines"] and res["levelVisible"], "홈: 방식 선택·주말 15분 코스 표시")
        check("subject=reading" in res["url"] and "grade=" in res["url"], f"과목 선택 URL 동기화 ({res['url']})")
        check(not res["bad"], f"홈 결과: 새 창 링크 noopener 누락 0 (누락 {res['bad'][:2]})")

        # 체크리스트 인쇄 버튼 동작 (window.print 호출)
        pg.click("#printChecklist")
        pg.wait_for_timeout(150)
        check(pg.evaluate("window.__printed") == 1, "인쇄 버튼: 클릭 시 window.print() 1회 호출")

        # 대표 스크린샷 (1920): 첫 화면 + 국어 첫 3곳
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-home-hero.png"))
        pg.locator("#resultTitle").scroll_into_view_if_needed()
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-first3-reading.png"))
        pg.locator(".action-row").scroll_into_view_if_needed()
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-home-actions.png"))

        # 저장함 드로어 inert 전환
        pg.locator("#resultList [data-save]").first.click()
        pg.wait_for_timeout(200)
        check(pg.inner_text("[data-saved-count]") == "1", "홈: 결과에서 저장 → 저장함 1")
        pg.click("#openSaved")
        pg.wait_for_timeout(250)
        check(pg.evaluate("document.getElementById('savedDrawer').inert === false && document.getElementById('savedDrawer').getAttribute('aria-hidden') === 'false'"),
              "저장함: 열면 inert 해제·aria-hidden=false")
        pg.screenshot(path=str(SHOTS / "desktop-saved-drawer.png"))
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(250)
        check(pg.evaluate("document.getElementById('savedDrawer').inert === true && document.getElementById('savedDrawer').getAttribute('aria-hidden') === 'true'"),
              "저장함: Escape로 닫으면 inert 복원")
        pg.evaluate("localStorage.removeItem('baeummap:saved:v1')")
        check(not errs and not failed, f"홈 1920 상호작용: 콘솔·요청 오류 0 ({errs[:2]}, {failed[:2]})")
        pg.close()

        # 6개 학년 국어 상위 3곳 (URL 직접)
        got_reading = {}
        for g in GRADE_ORDER:
            pg = dctx.new_page()
            pg.goto(base_url + "index.html?subject=reading&grade=" + quote(g), wait_until="load")
            ready(pg, 400)
            names = pg.evaluate("""() => [...document.querySelectorAll('#resultList .result-row')].slice(0, 3).map(r => {
              const sp = r.querySelector('.site-name > span:last-child');
              return sp ? sp.textContent : r.querySelector('.site-name').textContent; })""")
            got_reading[g] = names
            pg.close()
        log(f"INFO 6개 학년 국어 상위 3곳: {json.dumps(got_reading, ensure_ascii=False)}")
        for g in GRADE_ORDER:
            check(got_reading[g] == READING_TOP3_EXPECT[g], f"국어 추천 {g}: {got_reading[g]} == {READING_TOP3_EXPECT[g]}")

        # ---------------- 3) list.html 데스크톱 1920: 경량 DOM·더 보기·동적 카드 ----------------
        pg = dctx.new_page()
        errs, failed = [], []
        attach(pg, errs, failed)
        pg.goto(base_url + "list.html", wait_until="load")
        ready(pg, 450)
        st = stats(pg)
        log(f"INFO list.html 1920 초기: nodes={st['nodes']} outerHTML={st['outer']}chars gridCards={st['gridCards']} "
            f"articles={st['articles']} hiddenArticles={st['hiddenArticles']} count='{st['countText']}' more='{st['moreText']}'")
        check(st["nodes"] <= 1700, f"DOM 경량화: list.html 노드 {st['nodes']}개 ≤ 1,700 (수정 전 8,011)")
        check(st["outer"] <= 130000, f"DOM 경량화: list.html outerHTML {st['outer']}자 ≤ 130,000 (수정 전 490,074)")
        check(st["gridCards"] == PAGE_SIZE and st["articles"] == PAGE_SIZE, f"list.html: 초기 카드 {PAGE_SIZE}장 (실제 {st['gridCards']})")
        check(st["hiddenArticles"] == 0, f"list.html: 초기 hiddenArticles 0 (수정 전 139, 실제 {st['hiddenArticles']})")
        check(st["visible"] == PAGE_SIZE and st["matched"] == total and st["total"] == total,
              f"list.html: '24곳 표시 · 조건에 맞는 곳 163곳 · 전체 163곳' ({st['countText']})")
        check(st["moreHidden"] is False and f"남은 {total - PAGE_SIZE}곳" in st["moreText"],
              f"list.html: '더 보기' 버튼 (남은 {total - PAGE_SIZE}곳) — '{st['moreText']}'")
        check(st["scrollW"] <= st["innerW"] == 1920, f"list.html 1920: 가로 넘침 없음 ({st['scrollW']}/{st['innerW']})")
        check(card_ids(pg)[:3] == [s["id"] for s in sites[:3]], "list.html: 초기 카드 first 3 = 데이터 순서")
        pg.screenshot(path=str(SHOTS / "desktop-list.png"))

        # 더 보기 1회 → 48장
        pg.click(".load-more")
        pg.wait_for_timeout(250)
        st = stats(pg)
        check(st["gridCards"] == 48 and st["articles"] == 48 and st["hiddenArticles"] == 0,
              f"list.html: 더 보기 1회 → 카드 48장·hiddenArticles 0 (실제 {st['gridCards']}/{st['hiddenArticles']})")
        check(st["visible"] == 48 and f"남은 {total - 48}곳" in st["moreText"], f"list.html: 더 보기 1회 → 남은 {total - 48}곳 ({st['moreText']})")
        check(card_ids(pg) == [s["id"] for s in sites[:48]], "list.html: 더 보기 후 카드 순서가 데이터 순서와 같음")
        for _ in range(10):
            if pg.evaluate("document.querySelector('.load-more').hidden"):
                break
            pg.click(".load-more")
            pg.wait_for_timeout(200)
        st = stats(pg)
        check(st["gridCards"] == total and st["visible"] == total and st["moreHidden"] is True,
              f"list.html: 끝까지 더 보기 → {total}장·더 보기 숨김 (실제 {st['gridCards']})")
        check(st["hiddenArticles"] == 0, f"list.html: 끝까지 펼친 뒤에도 숨김 article 0 (실제 {st['hiddenArticles']})")

        # 동적 카드 = build.py 정적 카드 (속성·문구·링크·구조)
        got = pg.eval_on_selector_all("#allGrid .card", """els => els.map(c => {
          const attrs = {}; for (const a of c.attributes) attrs[a.name] = a.value;
          return {id: c.getAttribute('data-id'), attrs,
            text: c.textContent.replace(/\\s+/g, ''),
            links: [...c.querySelectorAll('a')].map(a => a.getAttribute('href')),
            saveAria: c.querySelector('[data-save]').getAttribute('aria-label'),
            shape: [...c.querySelectorAll('*')].map(e => {
              if (e.tagName === 'IMG') return null;
              const cls = [...e.classList].sort().join(' ');
              let extra = '';
              if (e.tagName === 'SPAN' && e.classList.contains('badge')) extra = '|' + (e.getAttribute('title') || '');
              return e.tagName.toLowerCase() + '.' + cls + extra;
            }).filter(Boolean)};
        })""")
        mism = {"attr": 0, "text": 0, "links": 0, "aria": 0, "shape": 0}
        for g in got:
            e = expected_cards[g["id"]]
            if any(g["attrs"].get(k) != v for k, v in e["attrs"].items()):
                mism["attr"] += 1
            if g["text"] != e["text"]:
                mism["text"] += 1
            if g["links"] != e["links"]:
                mism["links"] += 1
            if g["saveAria"] != e["saveAria"]:
                mism["aria"] += 1
            if g["shape"] != e["shape"]:
                mism["shape"] += 1
        check(len(got) == total and not any(mism.values()),
              f"list.html: 동적 카드 {len(got)}장이 build.py 정적 카드와 완전 일치 (불일치 {mism})")
        bad = pg.evaluate("window.__noopenerBad()")
        check(not bad, f"list.html: 동적 카드 포함 새 창 링크 noopener 누락 0 (누락 {bad[:2]})")

        # 필터·검색·저장함·자세히·URL (새 목록 상태에서)
        def open_list(url_suffix=""):
            pg.goto(base_url + "list.html" + url_suffix, wait_until="load")
            ready(pg, 400)

        open_list()
        pg.click('button[data-grade="초3~4"]')
        pg.wait_for_timeout(250)
        st = stats(pg)
        want = expected_filter_count(sites, grade="초3~4")
        check(st["matched"] == want and st["visible"] == min(want, PAGE_SIZE),
              f"list.html 필터: 나이 초3~4 → 조건 {want}곳 (실제 {st['matched']}) · 표시 {st['visible']}")
        check("grade=" in st["url"] and "초3~4" in st["url"], f"list.html URL: 나이 필터 동기화 ({st['url']})")
        pg.click('button[data-cat="reading"]')
        pg.wait_for_timeout(250)
        st = stats(pg)
        want = expected_filter_count(sites, grade="초3~4", cat="reading")
        check(st["matched"] == want, f"list.html 필터: 초3~4 + 국어·독서·문해력 → {want}곳 (실제 {st['matched']})")
        check("subject=reading" in st["url"], f"list.html URL: 과목 필터 동기화 ({st['url']})")
        pg.click('button[data-toggle="youtube"]')
        pg.wait_for_timeout(250)
        st = stats(pg)
        want = expected_filter_count(sites, grade="초3~4", cat="reading", yt_hidden=True)
        check(st["matched"] == want, f"list.html 필터: 유튜브 26곳 숨기기 → {want}곳 (실제 {st['matched']})")
        check("유튜브 26곳 숨김" in st["countText"] and "yt=0" in st["url"], f"list.html: 유튜브 숨김 표시·URL ({st['countText']} | {st['url']})")
        check(card_ids(pg, True) and all(not by_id[i]["ads"].startswith("유튜브") for i in card_ids(pg, True)),
              "list.html 필터: 유튜브 숨긴 뒤 표시 카드에 유튜브 없음")
        pg.click("#resetFilters")
        pg.wait_for_timeout(250)
        st = stats(pg)
        check(st["matched"] == total and st["visible"] == PAGE_SIZE and st["url"] == "" and st["pressed"]["grade"] == "all",
              f"list.html: 필터 초기화 → 전체 {total}곳·URL 비움 ({st['countText']})")

        # 검색: dlf 24장 밖(동적) 카드도 찾는다
        pg.fill("#searchInput", "desmos")
        pg.wait_for_timeout(400)
        st = stats(pg)
        want = [s["id"] for s in sites if "desmos" in s["name"].lower()]
        check(st["matched"] == len(want) and st["gridCards"] == len(want), f"list.html 검색: 'desmos' → {len(want)}곳 표시 (실제 {st['matched']})")
        check("desmos" in card_ids(pg, True), f"list.html 검색: 동적 카드(사이트 순서 {[s['id'] for s in sites].index('desmos') + 1})가 검색됨 ({card_ids(pg, True)})")
        check("q=desmos" in st["url"], f"list.html 검색 URL ({st['url']})")
        # 자세히 토글 + 저장
        card_sel = '#allGrid .card[data-id="desmos"]'
        pg.click(card_sel + " details summary")
        pg.wait_for_timeout(150)
        det = pg.evaluate("""() => { const c = document.querySelector('#allGrid .card[data-id="desmos"]');
          return {open: c.querySelector('details').open, full: c.querySelector('.desc-full').textContent,
            tip: c.querySelector('.tip-line span').textContent, safety: c.querySelector('.safety-line span').textContent}; }""")
        d = by_id["desmos"]
        check(det["open"] and det["full"] == d["desc"] and det["tip"] == d["tip"] and det["safety"] == d["safety"],
              "list.html 동적 카드: '자세히' 열림·설명·팁·안전 내용 일치")
        pg.click(card_sel + " [data-save]")
        pg.wait_for_timeout(200)
        check(pg.inner_text("[data-saved-count]") == "1" and pg.get_attribute(card_sel + " [data-save]", "aria-pressed") == "true",
              "list.html: 동적 카드 저장 → 저장함 1·aria-pressed true")
        pg.click("#searchClear")
        pg.wait_for_timeout(350)
        pg.click('button[data-toggle="saved"]')
        pg.wait_for_timeout(250)
        st = stats(pg)
        check(st["matched"] == 1 and card_ids(pg, True) == ["desmos"], f"list.html 필터: 저장함만 → 저장한 1곳만 (실제 {st['matched']} {card_ids(pg, True)[:3]})")
        pg.click('button[data-toggle="saved"]')
        pg.wait_for_timeout(200)

        # 나머지 필터 기대값
        cases = [
            ("부모용만", 'button[data-toggle="parent"]', dict(parent_only=True)),
            ("학습 자료만", 'button[data-toggle="material"]', dict(material_only=True)),
            ("무가입만", 'button[data-toggle="open"]', dict(open_only=True)),
            ("광고 없음만", 'button[data-toggle="noads"]', dict(noads_only=True)),
            ("공공·공식만", 'button[data-toggle="official"]', dict(official_only=True)),
            ("한글 지원만", 'button[data-toggle="korean"]', dict(korean_only=True)),
        ]
        for label, sel, kw in cases:
            open_list()
            pg.click(sel)
            pg.wait_for_timeout(250)
            st = stats(pg)
            want = expected_filter_count(sites, **kw)
            check(st["matched"] == want, f"list.html 필터: {label} → {want}곳 (실제 {st['matched']})")
            if label == "부모용만":
                check(card_ids(pg, True) == ["i-nuri-parents"], f"list.html 필터: 부모용만 → 동적 카드 i-nuri-parents ({card_ids(pg, True)[:2]})")
        for label, sel, kw, key, val in [
            ("지역 해외", 'button[data-region="해외"]', dict(region="해외"), "region", "해외"),
            ("유형 영상", 'button[data-format="영상"]', dict(fmt="영상"), "format", "영상"),
            ("방식 심화", 'button[data-level="심화"]', dict(level="심화"), "level", "심화"),
        ]:
            open_list()
            pg.click(sel)
            pg.wait_for_timeout(250)
            st = stats(pg)
            want = expected_filter_count(sites, **kw)
            check(st["matched"] == want, f"list.html 필터: {label} → {want}곳 (실제 {st['matched']})")
        open_list()
        pg.select_option("#skillSelect", "분수")
        pg.wait_for_timeout(300)
        st = stats(pg)
        want = expected_filter_count(sites, skill="분수")
        check(st["matched"] == want and "skill=" in st["url"], f"list.html 필터: 학습 주제 분수 → {want}곳 (실제 {st['matched']})")
        check(sum("분수" in by_id[i].get("skills", []) for i in card_ids(pg, True)) == st["visible"],
              "list.html 필터: 학습 주제 분수 표시 카드 모두 skills에 분수 포함")

        # 저장함만(0곳) 빈 상태
        pg.evaluate("localStorage.removeItem('baeummap:saved:v1')")
        open_list()
        pg.click('button[data-toggle="saved"]')
        pg.wait_for_timeout(250)
        st = stats(pg)
        check(st["matched"] == 0 and st["emptyVisible"] and "아직 저장한 사이트가 없어요" in st["emptyTitle"] and st["allSitesHidden"],
              f"list.html 필터: 저장함만(0곳) → 빈 안내 '{st['emptyTitle']}'")

        # URL 공유 링크 재현
        open_list("?grade=" + quote("초3~4") + "&subject=reading&yt=0&level=" + quote("심화"))
        pg.wait_for_timeout(300)
        st = stats(pg)
        want = expected_filter_count(sites, grade="초3~4", cat="reading", yt_hidden=True, level="심화")
        check(st["matched"] == want and st["pressed"]["grade"] == "초3~4" and st["pressed"]["cat"] == "reading" and st["pressed"]["level"] == "심화",
              f"list.html URL 공유: 초3~4·국어·유튜브 숨김·심화 → {want}곳 (실제 {st['matched']}, {st['pressed']})")
        check(card_ids(pg, True) and all("reading" in by_id[i]["cats"] and "초3~4" in by_id[i]["grades"]
                                         and site_level(by_id[i]) == "심화" and not by_id[i]["ads"].startswith("유튜브")
                                         for i in card_ids(pg, True)), "list.html URL 공유: 표시 카드가 조건과 모두 일치")

        # 기준 페이지 · 과목 페이지 간단 확인
        check(not errs and not failed, f"list.html 상호작용: 콘솔·요청 오류 0 ({errs[:2]}, {failed[:2]})")
        pg.close()

        # ---------------- 4) 과목 페이지(reading.html) 필터·검색 ----------------
        pg = dctx.new_page()
        errs, failed = [], []
        attach(pg, errs, failed)
        pg.goto(base_url + "reading.html", wait_until="load")
        ready(pg, 400)
        st = stats(pg)
        check(st["matched"] == expected_filter_count(sites, cat="reading") and st["articles"] == expected_filter_count(sites, cat="reading"),
              f"reading.html: 카드 {st['matched']}장 전부 정적 (실제 {st['articles']})")
        pg.fill("#searchInput", "독서로")
        pg.wait_for_timeout(400)
        ids_vis = card_ids(pg, True)
        check(ids_vis == ["read365"], f"reading.html 검색: '독서로' → 1곳 (실제 {ids_vis})")
        pg.click("#searchClear")
        pg.wait_for_timeout(350)
        pg.click('button[data-grade="초3~4"]')
        pg.wait_for_timeout(250)
        st = stats(pg)
        want = expected_filter_count(sites, cat="reading", grade="초3~4")
        check(st["matched"] == want, f"reading.html 필터: 초3~4 → {want}곳 (실제 {st['matched']})")
        check(st["moreHidden"] is True, "reading.html: 필터 후 24장 이하면 '더 보기' 숨김")
        check(not errs and not failed, f"reading.html 상호작용: 콘솔·요청 오류 0 ({errs[:2]}, {failed[:2]})")
        pg.screenshot(path=str(SHOTS / "desktop-category-reading.png"))
        pg.close()

        # ---------------- 5) criteria.html 수동 조정 표 ----------------
        pg = dctx.new_page()
        errs, failed = [], []
        attach(pg, errs, failed)
        pg.goto(base_url + "criteria.html", wait_until="load")
        ready(pg, 300)
        rows = pg.evaluate("""() => [...document.querySelectorAll('table tbody tr')].map(tr => tr.textContent.replace(/\\s+/g, ' ').trim())""")
        reading_rows = [r for r in rows if "국어·독서·문해력" in r]
        check(len([r for r in reading_rows if "+7" in r]) >= 9, f"criteria.html: 국어 +7 조정 행 ({len([r for r in reading_rows if '+7' in r])}) — 초등 세 학년×3곳 포함")
        check(len([r for r in reading_rows if "-6" in r]) >= 10, f"criteria.html: 국어 -6 조정 행 ({len([r for r in reading_rows if '-6' in r])})")
        check(any("초3~4 · 국어·독서·문해력" in r and "국립어린이청소년도서관" in r and "1위" in r for r in reading_rows),
              "criteria.html: 초3~4 국어 국립어린이청소년도서관 1위 공개")
        check(any("유아 만 3~4세 · 국어·독서·문해력" in r and "국립어린이청소년도서관" in r for r in reading_rows),
              "criteria.html: 유아 3~4세 국어에도 같은 보정 적용")
        pg.evaluate("""() => { const t = [...document.querySelectorAll('h3')].find(h => h.textContent.includes('수동 조정')); if (t) t.scrollIntoView(); }""")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-criteria.png"))
        check(not errs and not failed, f"criteria.html: 콘솔·요청 오류 0 ({errs[:2]}, {failed[:2]})")
        pg.close()
        dctx.close()

        # ---------------- 6) 모바일 390 ----------------
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, locale="ko-KR")
        mctx.add_init_script("window.addEventListener('DOMContentLoaded', () => { document.documentElement.style.scrollBehavior = 'auto'; });")
        for page_name, kind, title in PAGES:
            pg = mctx.new_page()
            errs, failed = [], []
            attach(pg, errs, failed)
            pg.goto(base_url + page_name, wait_until="load")
            ready(pg, 350)
            sw_w = pg.evaluate("document.documentElement.scrollWidth")
            vw = pg.evaluate("window.innerWidth")
            check(sw_w <= vw == 390, f"[모바일 390] {page_name}: 가로 넘침 없음 ({sw_w}/{vw})")
            check(not errs and not failed, f"[모바일 390] {page_name}: 콘솔·요청 오류 0 ({errs[:2]}, {failed[:2]})")
            pg.close()

        pg = mctx.new_page()
        errs, failed = [], []
        attach(pg, errs, failed)
        pg.goto(base_url + "index.html?grade=" + quote("초3~4"), wait_until="load")
        ready(pg, 450)
        mm = pg.evaluate("""() => {
          const h1 = document.querySelector('.hero h1'); const em = h1.querySelector('em'); const l2 = h1.querySelector('.hero-line2');
          const l2r = l2.getBoundingClientRect(); const h1r = h1.getBoundingClientRect();
          const pb = document.getElementById('printChecklist'); const pr = pb.getBoundingClientRect();
          const lk = document.getElementById('browseLink').getBoundingClientRect(); const rr = document.querySelector('.action-row').getBoundingClientRect();
          const cs = getComputedStyle(h1);
          return {h1: [Math.round(h1r.left), Math.round(h1r.top), Math.round(h1r.right), Math.round(h1r.bottom)],
            emLines: [...em.getClientRects()].length, l2: [Math.round(l2r.left), Math.round(l2r.top), Math.round(l2r.right), Math.round(l2r.bottom)],
            lh: parseFloat(cs.lineHeight), wb: cs.wordBreak, l2ws: getComputedStyle(l2).whiteSpace,
            printHidden: pb.hidden, print: [Math.round(pr.left), Math.round(pr.top), Math.round(pr.right), Math.round(pr.bottom)],
            link: [Math.round(lk.left), Math.round(lk.top), Math.round(lk.right), Math.round(lk.bottom)],
            row: [Math.round(rr.left), Math.round(rr.top), Math.round(rr.right), Math.round(rr.bottom)],
            scrollW: document.documentElement.scrollWidth, innerW: window.innerWidth};
        }""")
        log(f"INFO 모바일 390 index: h1={mm['h1']} emLines={mm['emLines']} l2={mm['l2']} print={mm['print']} link={mm['link']} row={mm['row']}")
        check(mm["wb"] == "keep-all" and mm["l2ws"] == "nowrap", "모바일 390: 히어로 줄바꿈 규칙 유지(keep-all·nowrap)")
        check(mm["l2"][0] >= 0 and mm["l2"][2] <= mm["innerW"] and mm["l2"][3] - mm["l2"][1] <= mm["lh"] + 2,
              f"모바일 390: '한 장의 지도로'가 화면 안·한 줄 ({mm['l2']})")
        check(mm["printHidden"] is False and mm["print"][0] >= mm["row"][0] - 1 and mm["print"][2] <= mm["row"][2] + 1,
              f"모바일 390: 인쇄 버튼이 action-row 안에 들어옴 ({mm['print']} ⊂ {mm['row']})")
        check(mm["print"][1] >= mm["link"][3] - 1, f"모바일 390: 인쇄 버튼이 링크 아래 줄에 쌓임 (link bottom {mm['link'][3]} ≤ print top {mm['print'][1]})")
        check(mm["scrollW"] <= mm["innerW"] == 390, f"모바일 390 index: 가로 넘침 없음 ({mm['scrollW']}/{mm['innerW']})")
        pg.screenshot(path=str(SHOTS / "mobile-home-hero.png"))
        pg.close()

        pg = mctx.new_page()
        errs, failed = [], []
        attach(pg, errs, failed)
        pg.goto(base_url + "index.html?subject=reading&grade=" + quote("초3~4"), wait_until="load")
        ready(pg, 450)
        names = pg.evaluate("""() => [...document.querySelectorAll('#resultList .result-row')].slice(0, 3).map(r => {
          const sp = r.querySelector('.site-name > span:last-child');
          return sp ? sp.textContent : r.querySelector('.site-name').textContent; })""")
        check(names == READING_TOP3_EXPECT["초3~4"], f"[모바일 390] 초3~4 국어 상위 3곳 = {names}")
        pg.locator("#resultTitle").scroll_into_view_if_needed()
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "mobile-first3-reading.png"))
        check(not errs and not failed, "모바일 390 홈 상호작용: 콘솔·요청 오류 0")
        pg.close()

        pg = mctx.new_page()
        errs, failed = [], []
        attach(pg, errs, failed)
        pg.goto(base_url + "list.html", wait_until="load")
        ready(pg, 400)
        st = stats(pg)
        check(st["gridCards"] == PAGE_SIZE and st["hiddenArticles"] == 0 and st["scrollW"] <= st["innerW"] == 390,
              f"[모바일 390] list.html: 초기 24장·hidden 0·넘침 없음 (카드 {st['gridCards']}, 넘침 {st['scrollW']}/{st['innerW']})")
        pg.screenshot(path=str(SHOTS / "mobile-list.png"))
        pg.click(".load-more")
        pg.wait_for_timeout(250)
        check(stats(pg)["gridCards"] == 48, f"[모바일 390] list.html: 더 보기 → 48장 (실제 {stats(pg)['gridCards']})")
        pg.click("#filterToggle")
        pg.wait_for_timeout(200)
        check(pg.locator("#filterPanel").is_visible(), "[모바일 390] list.html: 필터 열기 동작")
        pg.click('button[data-grade="초3~4"]')
        pg.wait_for_timeout(300)
        st = stats(pg)
        check(st["matched"] == expected_filter_count(sites, grade="초3~4"), f"[모바일 390] list.html: 필터 적용 초3~4 → {st['matched']}곳")
        check(not errs and not failed, f"[모바일 390] list.html 상호작용: 콘솔·요청 오류 0 ({errs[:2]}, {failed[:2]})")
        pg.close()
        mctx.close()

        browser.close()
    srv.shutdown()

    expected_shots = [
        "desktop-home-hero.png", "desktop-first3-reading.png", "desktop-home-actions.png", "desktop-list.png",
        "desktop-saved-drawer.png", "desktop-category-reading.png", "desktop-criteria.png",
        "mobile-home-hero.png", "mobile-first3-reading.png", "mobile-list.png",
    ]
    missing = [s for s in expected_shots if not (SHOTS / s).exists() or (SHOTS / s).stat().st_size < 5000]
    check(not missing, f"스크린샷 {len(expected_shots)}장 저장 완료 (누락 {missing})")

    log("")
    log(f"TOTAL: {len([l for l in lines if l.startswith('PASS ')])} passed, {len(fails)} failed")
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("report:", REPORT)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
