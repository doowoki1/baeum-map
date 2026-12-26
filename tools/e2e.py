#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""배움지도 — 정적 검증 + Playwright E2E + 스크린샷.

    python3 tools/e2e.py

로컬 http.server 로 사이트를 띄운 뒤
- 데이터/HTML/JSON-LD/내부 링크/외부 자산 정적 검사
- 홈·EBS·과목 6종·기준·404 페이지 브라우저 검사 (콘솔 오류 0, 콘솔/네트워크 실패 0)
- 검색·다중 필터·저장함(localStorage 유지)·드로어·모바일 390px 오버플로 검사
- docs/screenshots/ 최종 스크린샷 캡처
를 수행한다.
"""
import functools
import http.server
import json
import re
import socketserver
import sys
import threading
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SHOTS = ROOT / "docs" / "screenshots"
REPORT = ROOT / "docs" / "e2e-report-2026-12-26.txt"

PAGES = [
    ("index.html", "home", "배움지도 | 부모가 고른 초등 무료 학습 사이트", 57),
    ("ebs.html", "ebs", "EBS 초등·수학·영어·교양 한눈에 | 배움지도", 8),
    ("history.html", "history", "초등 역사·사회 무료 학습 사이트 모음 | 배움지도", 11),
    ("science.html", "science", "초등 과학·자연·우주 무료 학습 사이트 | 배움지도", 12),
    ("math.html", "math", "초등 수학·사고력 무료 학습 사이트 | 배움지도", 9),
    ("reading.html", "reading", "초등 국어·독서·문해력 사이트 모음 | 배움지도", 8),
    ("english.html", "english", "초등 영어 무료 학습 사이트 모음 | 배움지도", 6),
    ("creative.html", "creative", "초등 코딩·디지털·예술 사이트 모음 | 배움지도", 10),
    ("criteria.html", "criteria", "선별·확인 기준 | 배움지도", 0),
    ("404.html", "404", "페이지를 찾을 수 없어요 | 배움지도", 0),
]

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


# ---------------------------------------------------------------------------
# static checks
# ---------------------------------------------------------------------------
def static_checks(data):
    site = data["site"]
    base = site["base_url"]
    sites = data["sites"]
    cats = data["categories"]
    ids = [s["id"] for s in sites]
    check(len(sites) == 57, f"데이터: 수록 사이트 57곳 (실제 {len(sites)})")
    check(len(set(ids)) == len(ids), "데이터: 사이트 id 중복 없음")
    ebs_n = len([s for s in sites if "ebs" in s["cats"]])
    check(ebs_n == 8, f"데이터: EBS 전용관 8곳 (실제 {ebs_n})")
    check(all(s["url"].startswith("https://") for s in sites), "데이터: 모든 URL https")
    check(all(s["ads"] == "광고 없음" if "ads" in s else True for s in sites), "데이터: ads 필드(선택)")
    check(all(s["cost"] in ("무료", "부분 유료") for s in sites), "데이터: 요금 값 유효")
    check(all(s["login"] in ("무가입 바로 열기", "일부 로그인", "무료 가입 필요") for s in sites), "데이터: 로그인 값 유효")
    check(all(s["verified"] if "verified" in s else True for s in sites), "데이터: verified(선택)")
    check(all(len(s["desc"]) >= 20 and len(s["tip"]) >= 20 for s in sites), "데이터: 모든 카드에 직접 쓴 설명·활용 팁")

    # pages exist
    for page, _, _, _ in PAGES:
        check((ROOT / page).exists(), f"파일 존재: {page}")
    for extra in ["sitemap.xml", "robots.txt", "assets/style.css", "assets/app.js", "assets/favicon.svg",
                  "assets/og-image.png", "data/sites.json", "tools/build.py", "tools/check_links.py",
                  ".github/workflows/check-links.yml", "README.md"]:
        check((ROOT / extra).exists(), f"파일 존재: {extra}")

    # per-page static checks
    for page, kind, want_title, want_cards in PAGES:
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
        if kind in ("home",) or (kind not in ("criteria", "404")):
            check("CollectionPage" in types, f"{page}: CollectionPage JSON-LD")
            check("FAQPage" in types, f"{page}: FAQPage JSON-LD")
        if kind == "home":
            check("WebSite" in types, "index.html: WebSite JSON-LD")
        if kind in ("criteria", "404"):
            check("WebPage" in types, f"{page}: WebPage JSON-LD")
        if kind == "404":
            check('name="robots" content="noindex,follow"' in html_doc, "404.html: noindex")

        cards = re.findall(r'<article class="card" id="site-([^"]+)"', html_doc)
        check(len(cards) == want_cards, f"{page}: 카드 {want_cards}장 (실제 {len(cards)})")
        if want_cards:
            check(len(set(cards)) == len(cards), f"{page}: 카드 id 중복 없음")
            check(all(c in ids for c in cards), f"{page}: 모든 카드 id가 데이터에 존재")
            check(html_doc.count("부모님 활용 팁") == want_cards, f"{page}: 카드마다 '부모님 활용 팁'")
            check(html_doc.count("</svg>마지막 확인: 2026-12-26</span>") == want_cards, f"{page}: 카드마다 '마지막 확인: 2026-12-26' 배지")
            check(html_doc.count('data-save="') == want_cards, f"{page}: 카드마다 저장 버튼")
            check(html_doc.count('class="badge b-date"') == want_cards, f"{page}: 카드마다 확인일 배지")
            check(html_doc.count('class="badge b-noads"') == want_cards, f"{page}: 카드마다 '광고 없음' 배지")
        # external site links safe
        ext_links = re.findall(r'<a href="(https?://[^"]+)"([^>]*)>', html_doc)
        bad_rel = [u for u, attrs in ext_links if "target=\"_blank\"" not in attrs or "noopener" not in attrs]
        check(not bad_rel, f"{page}: 외부 링크 {len(ext_links)}개 모두 target=_blank + noopener")
        # no third-party assets
        assets = re.findall(r'<(?:script|img|iframe)[^>]+src="(https?://[^"]+)"', html_doc) + \
                 re.findall(r'<link[^>]+rel="(?:stylesheet|preload|modulepreload|preconnect)"[^>]+href="(https?://[^"]+)"', html_doc)
        check(not assets, f"{page}: 외부 스크립트·이미지·폰트 없음 (자체 호스팅)")

    # EBS compare table
    ebs_html = read("ebs.html")
    check(ebs_html.count('<tr><td><a href="https://') >= 8 or ebs_html.count('<tr><td><a href=') >= 8, "ebs.html: EBS 비교표 8행")
    check("EBS 서비스 한눈에 비교" in ebs_html, "ebs.html: 'EBS 서비스 한눈에 비교' 섹션")
    check("AI 펭톡" in ebs_html and "EBSMath" in ebs_html and "EBSe" in ebs_html, "ebs.html: 핵심 EBS 서비스 포함")

    # home sections
    home = read("index.html")
    for sec_id in ['id="ebs-hub"', 'id="routines"', 'id="browse"', 'id="faq"', 'id="ebsHubGrid"', 'id="allGrid"']:
        check(sec_id in home, f"index.html: {sec_id} 존재")
    check(home.count("class=\"routine\"") == 4, "index.html: 주말 15분 코스 4개")
    check("주말 15분 코스" in home, "index.html: '주말 15분 코스' 문구")
    for kw in ["무가입만", "광고 없음만", "공공·공식만", "저장함만"]:
        check(kw in home, f"index.html: 필터 '{kw}' 존재")

    # criteria
    crit = read("criteria.html")
    for sid in ['id="badges"', 'id="check"', 'id="automation"', 'id="contact"', 'id="include"', 'id="exclude"']:
        check(sid in crit, f"criteria.html: {sid} 존재")
    check("check-links.yml" in crit and "check_links.py" in crit, "criteria.html: 자동 점검 방식 안내")

    # internal links & anchors
    files = [p for p, _, _, _ in PAGES]
    id_cache = {}
    for f in files:
        id_cache[f] = set(re.findall(r'\sid="([^"]+)"', read(f)))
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
            target = f if path == "" else path
            if target not in files and not (ROOT / target).exists():
                internal_bad.append((f, ref, "file missing"))
                continue
            if frag:
                cache_key = target if target in files else None
                if cache_key and frag not in id_cache[cache_key]:
                    internal_bad.append((f, ref, "anchor missing"))
    check(not internal_bad, f"내부 링크·앵커·에셋 모두 존재 (문제 {len(internal_bad)}: {internal_bad[:3]})")

    # sitemap & robots
    sm = read("sitemap.xml")
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    want_locs = [base] + [base + c["page"] for c in cats] + [base + "criteria.html"]
    check(locs == want_locs, f"sitemap.xml: URL {len(locs)}개가 페이지와 일치")
    check(f"Sitemap: {base}sitemap.xml" in read("robots.txt"), "robots.txt: sitemap 주소")
    check("doowoki1.github.io/baeum-map" in base, "base_url 이 배움지도 GitHub Pages 주소")

    # link verification log cross-check
    lv = ROOT / "docs" / "link-verification-2026-12-26.json"
    if lv.exists():
        res = json.loads(lv.read_text(encoding="utf-8"))
        bad = [r["name"] for r in res if r["state"] == "broken"]
        check(len(res) == 57 and not bad, f"링크 점검 로그: 57곳 · 깨진 링크 0 (broken={bad})")
    else:
        check(False, "링크 점검 로그 파일 존재")
    return base


# ---------------------------------------------------------------------------
# browser checks
# ---------------------------------------------------------------------------
def attach_listeners(page, errs, failed_reqs):
    page.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:160]))
    page.on("requestfailed", lambda r: failed_reqs.append(r.url[:160]))
    page.on("response", lambda r: failed_reqs.append(f"{r.status} {r.url[:120]}") if r.status >= 400 else None)


def visible_count(page):
    return page.locator(".card:visible").count()


def visible_ids(page):
    return page.eval_on_selector_all(".card:not([hidden])", "els => els.map(e => e.dataset.id)")


def main():
    data = json.loads(read("data/sites.json"))
    site = data["site"]
    ids = [s["id"] for s in data["sites"]]
    base = static_checks(data)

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

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])

        # ---------------- desktop: every page loads cleanly ----------------
        ctx = browser.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        ctx.add_init_script("window.addEventListener('DOMContentLoaded', () => { document.documentElement.style.scrollBehavior = 'auto'; });")
        for page_name, kind, title, want_cards in PAGES:
            pg = ctx.new_page()
            errs, failed = [], []
            attach_listeners(pg, errs, failed)
            pg.goto(base_url + page_name, wait_until="load")
            pg.wait_for_timeout(350)
            ok_title = pg.title() == title
            check(ok_title, f"[브라우저] {page_name}: title 로드")
            sw = pg.evaluate("document.documentElement.scrollWidth")
            vw = pg.evaluate("window.innerWidth")
            check(sw <= vw, f"[브라우저] {page_name}: 1280px 가로 넘침 없음 ({sw}/{vw})")
            if want_cards:
                check(visible_count(pg) == want_cards, f"[브라우저] {page_name}: 카드 {want_cards}장 표시 (실제 {visible_count(pg)})")
            check(not errs, f"[브라우저] {page_name}: 콘솔 오류 0 (오류: {errs[:2]})")
            check(not failed, f"[브라우저] {page_name}: 실패 요청 0 (실패: {failed[:2]})")
            # local assets only
            hosts = pg.evaluate("performance.getEntriesByType('resource').map(r => new URL(r.name).host)")
            check(all(h == f"127.0.0.1:{port}" for h in hosts), f"[브라우저] {page_name}: 모든 리소스가 로컬")
            pg.close()

        # ---------------- homepage interactions ----------------
        pg = ctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "index.html", wait_until="load")
        pg.wait_for_timeout(300)

        check(pg.locator("#ebsHubGrid .card").count() == 8, "홈: EBS 전용관 그리드 8장")
        check(pg.locator("#allGrid .card").count() == 49, "홈: 과목별 그리드 49장")
        check("57" in pg.inner_text("#resultCount"), "홈: 결과 수 57곳 표시")

        # search
        pg.fill("#searchInput", "분수")
        pg.wait_for_timeout(260)
        n = visible_count(pg)
        vids = visible_ids(pg)
        check(n > 0, f"검색 '분수': 결과 있음 ({n}곳)")
        check("phet-ko" in vids and "mathigon" in vids, "검색 '분수': PhET·Mathigon 포함")
        check(all("분수" in (pg.get_attribute(f"#site-{i}", "data-search") or "") for i in vids), "검색 '분수': 모든 결과에 검색어 포함")
        check(f"{n}" in pg.inner_text("#resultCount"), f"검색 '분수': 결과 수 표시 일치 ({n})")
        pg.fill("#searchInput", "약수")
        pg.wait_for_timeout(260)
        vids = visible_ids(pg)
        check("ebsmath" in vids, f"검색 '약수': EBSMath 포함 ({vids})")
        pg.fill("#searchInput", "펭톡")
        pg.wait_for_timeout(260)
        check(visible_ids(pg) == ["ebs-pengtalk"], "검색 '펭톡': AI 펭톡 1곳")
        pg.fill("#searchInput", "역사")
        pg.wait_for_timeout(260)
        vids = visible_ids(pg)
        check("ourhistory" in vids and "museum" in vids, "검색 '역사': 우리역사넷·국립중앙박물관 포함")
        pg.fill("#searchInput", "주말")
        pg.wait_for_timeout(260)
        check(visible_count(pg) > 0, f"검색 '주말'(활용 팁 본문 검색): {visible_count(pg)}곳")
        pg.fill("#searchInput", "zzzz없는검색어")
        pg.wait_for_timeout(260)
        check(visible_count(pg) == 0, "검색 결과 없음: 0곳")
        check(pg.locator("#emptyState").is_visible(), "검색 결과 없음: 빈 상태 안내 표시")
        pg.click("#emptyReset")
        pg.wait_for_timeout(200)
        check(visible_count(pg) == 57, "빈 상태 [필터 초기화]: 57곳 복귀")
        check(pg.input_value("#searchInput") == "", "초기화: 검색창 비움")

        # search clear button
        pg.fill("#searchInput", "수학")
        pg.wait_for_timeout(260)
        pg.click("#searchClear")
        pg.wait_for_timeout(200)
        check(visible_count(pg) == 57, "검색어 지우기 버튼: 57곳 복귀")

        # combined filter: history + 초5~6 + 무가입만
        pg.click('[data-cat="history"]')
        pg.wait_for_timeout(150)
        check(pg.locator("#ebs-hub").is_hidden(), "과목 필터 '역사·사회': EBS 섹션 숨김")
        check(pg.locator("#allSites").is_visible(), "과목 필터 '역사·사회': 과목 그리드 표시")
        pg.click('[data-grade="초5~6"]')
        pg.click('[data-toggle="open"]')
        pg.wait_for_timeout(200)
        vids = visible_ids(pg)
        check(len(vids) > 0, f"다중 필터(역사·초5~6·무가입): {len(vids)}곳")
        ok_all = True
        for i in vids:
            el = pg.locator(f"#site-{i}")
            if ("history" not in (el.get_attribute("data-cats") or "").split()
                    or "초5~6" not in (el.get_attribute("data-grades") or "").split("|")
                    or el.get_attribute("data-login") != "무가입 바로 열기"):
                ok_all = False
        check(ok_all, "다중 필터: 표시된 모든 카드가 세 조건을 모두 만족")
        check(f"{len(vids)}" in pg.inner_text("#resultCount"), "다중 필터: 결과 수 일치")
        pg.click('[data-format="영상"]')
        pg.wait_for_timeout(150)
        vids2 = visible_ids(pg)
        check(len(vids2) <= len(vids) and len(vids2) > 0, f"다중 필터+유형(영상): {len(vids2)}곳")
        check(all("영상" in (pg.get_attribute(f"#site-{i}", "data-formats") or "").split("|") for i in vids2),
              "다중 필터+유형: 모든 카드에 '영상' 태그")
        pg.click("#resetFilters")
        pg.wait_for_timeout(200)
        check(visible_count(pg) == 57 and pg.locator("#ebs-hub").is_visible(), "필터 초기화: 57곳·EBS 섹션 복귀")

        # category chip -> EBS
        pg.click('[data-cat="ebs"]')
        pg.wait_for_timeout(500)
        check(pg.locator("#allSites").is_hidden(), "과목 필터 'EBS 전용관': 과목 그리드 숨김")
        check(pg.locator("#ebs-hub").is_visible(), "과목 필터 'EBS 전용관': EBS 섹션 표시")
        vids = visible_ids(pg)
        check(len(vids) == 8 and all("ebs" in (pg.get_attribute(f"#site-{i}", "data-cats") or "").split() for i in vids),
              "과목 필터 'EBS 전용관': 8곳 모두 EBS")
        pg.click('[data-cat="all"]')
        pg.wait_for_timeout(300)

        # toggles: 광고없음 / 공공·공식 / 저장함
        pg.click('[data-toggle="noads"]')
        pg.wait_for_timeout(150)
        check(visible_count(pg) == 57, "토글 '광고 없음만': 57곳 모두 광고 없음")
        pg.click('[data-toggle="noads"]')
        pg.click('[data-toggle="official"]')
        pg.wait_for_timeout(150)
        vids = visible_ids(pg)
        check(len(vids) == 51, f"토글 '공공·공식만': 51곳 (실제 {len(vids)})")
        check(all(pg.get_attribute(f"#site-{i}", "data-official") == "1" for i in vids), "토글 '공공·공식만': 모든 카드 official")
        pg.click('[data-toggle="official"]')
        pg.click('[data-toggle="saved"]')
        pg.wait_for_timeout(150)
        check(visible_count(pg) == 0 and pg.locator("#emptyState").is_visible(), "토글 '저장함만'(비어 있음): 0곳 + 빈 상태")
        pg.click('[data-toggle="saved"]')
        pg.wait_for_timeout(150)

        # ---------------- bookmarks: save -> reload -> drawer -> saved-only -> remove ----------------
        pg.evaluate("window.scrollTo(0, document.getElementById('ebs-hub').offsetTop)")
        pg.wait_for_timeout(150)
        pg.click('#site-ebs-primary [data-save]')
        pg.wait_for_timeout(150)
        check(pg.locator('[data-saved-count]').inner_text() == "1", "저장: 헤더 저장함 개수 1")
        check(pg.get_attribute('#site-ebs-primary [data-save]', "aria-pressed") == "true", "저장: 버튼 aria-pressed=true")
        check(pg.locator("#toast").inner_text().find("EBS 초등") >= 0, "저장: 토스트 안내")
        stored = pg.evaluate("localStorage.getItem('baeummap:saved:v1')")
        check(stored == '["ebs-primary"]', f"저장: localStorage 값 ({stored})")

        pg.reload(wait_until="load")
        pg.wait_for_timeout(350)
        check(pg.locator('[data-saved-count]').inner_text() == "1", "저장 유지: 새로고침 후에도 1")
        check(pg.get_attribute('#site-ebs-primary [data-save]', "aria-pressed") == "true", "저장 유지: 카드 버튼 pressed 유지")

        pg.click("#openSaved")
        pg.wait_for_timeout(250)
        check(pg.locator("#savedDrawer").get_attribute("aria-hidden") == "false", "드로어: 열림")
        check(pg.locator("#savedDrawer .drawer-item").count() == 1, "드로어: 저장한 1곳 표시")
        check("EBS 초등" in pg.locator("#savedDrawer .drawer-item").inner_text(), "드로어: 'EBS 초등' 표시")
        check(pg.evaluate("getComputedStyle(document.getElementById('savedDrawer')).transform") != "none", "드로어: 슬라이드 패널")
        pg.screenshot(path=str(SHOTS / "desktop-saved-drawer.png"))
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(300)
        check(pg.locator("#savedDrawer").get_attribute("aria-hidden") == "true", "드로어: ESC로 닫힘")

        pg.click('[data-toggle="saved"]')
        pg.wait_for_timeout(200)
        vids = visible_ids(pg)
        check(vids == ["ebs-primary"], f"저장함만 필터: 저장한 1곳만 표시 ({vids})")
        pg.reload(wait_until="load")
        pg.wait_for_timeout(300)
        check(pg.locator('[data-saved-count]').inner_text() == "1", "저장 유지: 두 번째 새로고침에도 1")
        pg.click('[data-toggle="saved"]')
        pg.wait_for_timeout(150)
        check(visible_count(pg) == 1, "저장함만 필터(새로고침 후): 1곳")
        pg.click('#site-ebs-primary [data-save]')
        pg.wait_for_timeout(150)
        check(pg.locator('[data-saved-count]').inner_text() == "0", "저장 취소: 헤더 0")
        check(pg.locator("#emptyState").is_visible(), "저장 취소: 저장함만 필터 빈 상태")
        pg.reload(wait_until="load")
        pg.wait_for_timeout(300)
        check(pg.locator('[data-saved-count]').inner_text() == "0", "저장 취소 유지: 새로고침 후 0")
        pg.click("#openSaved")
        pg.wait_for_timeout(250)
        check("아직 저장한 사이트가 없어요" in pg.inner_text("#drawerBody"), "드로어: 빈 상태 안내")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(200)

        # ---------------- screenshots: desktop home ----------------
        pg.evaluate("window.scrollTo(0, 0)")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "desktop-home-hero.png"))
        pg.locator("#ebs-hub").scroll_into_view_if_needed()
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-home-ebs.png"))
        pg.locator("#ebs-hub").screenshot(path=str(SHOTS / "desktop-home-ebs-full.png"))
        pg.evaluate("document.getElementById('routines').scrollIntoView()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-home-routines.png"))
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-home-browse.png"))

        # filtered search result screenshot (category cards + filters active)
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.click('[data-cat="history"]')
        pg.wait_for_timeout(250)
        pg.click('[data-grade="초5~6"]')
        pg.click('[data-toggle="open"]')
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "desktop-home-filtered.png"))
        pg.click("#resetFilters")
        pg.wait_for_timeout(200)
        check(not errs, f"홈 상호작용: 콘솔 오류 0 ({errs[:2]})")
        check(not failed, f"홈 상호작용: 실패 요청 0 ({failed[:2]})")
        pg.close()

        # ---------------- EBS page & category page screenshots ----------------
        pg = ctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "ebs.html", wait_until="load")
        pg.wait_for_timeout(300)
        check(pg.locator("#categoryGrid .card").count() == 8, "ebs.html: 카드 8장")
        check(pg.locator(".compare-table tbody tr").count() == 8, "ebs.html: 비교표 8행")
        check(pg.locator(".faq-item").count() == 5, "ebs.html: FAQ 5개")
        check("EBS 초등·수학·영어·교양 한눈에" == pg.inner_text("h1"), "ebs.html: h1 문구")
        pg.screenshot(path=str(SHOTS / "desktop-ebs-page.png"))
        pg.evaluate("document.getElementById('ebs-compare').scrollIntoView()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "desktop-ebs-compare.png"))
        # ebs page filter: 무가입만 => 2곳 (지식채널e, 다큐프라임)
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.click('[data-toggle="open"]')
        pg.wait_for_timeout(200)
        vids = visible_ids(pg)
        check(vids == ["ebs-jisike", "ebs-docuprime"], f"ebs.html: '무가입만' 필터 → 지식채널e·다큐프라임 ({vids})")
        pg.click("#resetFilters")
        pg.wait_for_timeout(150)
        check(not errs and not failed, f"ebs.html: 콘솔·요청 오류 0 ({errs[:2]}, {failed[:2]})")
        pg.close()

        pg = ctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "history.html", wait_until="load")
        pg.wait_for_timeout(300)
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "desktop-history-cards.png"))
        pg.click('[data-grade="초3~4"]')
        pg.click('[data-toggle="open"]')
        pg.wait_for_timeout(200)
        vids = visible_ids(pg)
        check(len(vids) > 0 and all(
            "초3~4" in (pg.get_attribute(f"#site-{i}", "data-grades") or "").split("|") and
            pg.get_attribute(f"#site-{i}", "data-login") == "무가입 바로 열기" for i in vids), "history.html: 학년+무가입 필터 동작")
        pg.close()

        pg = ctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "criteria.html", wait_until="load")
        pg.wait_for_timeout(300)
        check(pg.locator(".legend-table tbody tr").count() == 8, "criteria.html: 배지 표 8행")
        pg.locator("#badges").scroll_into_view_if_needed()
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "desktop-criteria.png"))
        check(not errs and not failed, "criteria.html: 콘솔·요청 오류 0")
        pg.close()
        ctx.close()

        # ---------------- mobile 390px ----------------
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                   is_mobile=True, has_touch=True, locale="ko-KR")
        mctx.add_init_script("window.addEventListener('DOMContentLoaded', () => { document.documentElement.style.scrollBehavior = 'auto'; });")
        for page_name, kind, title, want_cards in PAGES:
            pg = mctx.new_page()
            errs, failed = [], []
            attach_listeners(pg, errs, failed)
            pg.goto(base_url + page_name, wait_until="load")
            pg.wait_for_timeout(300)
            sw = pg.evaluate("document.documentElement.scrollWidth")
            vw = pg.evaluate("window.innerWidth")
            check(sw <= vw == 390, f"[모바일 390] {page_name}: 가로 넘침 없음 ({sw}/{vw})")
            check(not errs and not failed, f"[모바일 390] {page_name}: 콘솔·요청 오류 0")
            pg.close()

        pg = mctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "index.html", wait_until="load")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / "mobile-home-hero.png"))
        pg.evaluate("document.getElementById('ebs-hub').scrollIntoView()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "mobile-home-ebs.png"))
        pg.evaluate("document.getElementById('browse').scrollIntoView()")
        pg.wait_for_timeout(250)
        pg.screenshot(path=str(SHOTS / "mobile-home-browse.png"))
        pg.evaluate("window.scrollTo(0, document.querySelector('#allGrid .card').getBoundingClientRect().top + window.scrollY - 80)")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "mobile-home-cards.png"))
        # mobile nav toggle
        pg.evaluate("window.scrollTo(0,0)")
        pg.click("#navToggle")
        pg.wait_for_timeout(200)
        check(pg.locator(".site-header").evaluate("el => el.classList.contains('nav-open')"), "모바일: 메뉴 토글 열림")
        check(pg.locator(".main-nav").is_visible(), "모바일: 메뉴 링크 표시")
        pg.screenshot(path=str(SHOTS / "mobile-nav-open.png"))
        pg.click("#navToggle")
        pg.wait_for_timeout(150)
        # mobile save + drawer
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
        check(not errs and not failed, f"모바일 상호작용: 콘솔·요청 오류 0 ({errs[:2]}, {failed[:2]})")
        pg.close()

        pg = mctx.new_page()
        errs, failed = [], []
        attach_listeners(pg, errs, failed)
        pg.goto(base_url + "ebs.html", wait_until="load")
        pg.wait_for_timeout(300)
        pg.screenshot(path=str(SHOTS / "mobile-ebs-page.png"))
        pg.evaluate("document.getElementById('ebs-compare').scrollIntoView()")
        pg.wait_for_timeout(200)
        pg.screenshot(path=str(SHOTS / "mobile-ebs-compare.png"))
        check(not errs and not failed, "모바일 ebs.html: 콘솔·요청 오류 0")
        pg.close()
        mctx.close()

        browser.close()
    srv.shutdown()

    # screenshot inventory
    expected_shots = [
        "desktop-home-hero.png", "desktop-home-ebs.png", "desktop-home-ebs-full.png", "desktop-home-routines.png",
        "desktop-home-browse.png", "desktop-home-filtered.png", "desktop-saved-drawer.png",
        "desktop-ebs-page.png", "desktop-ebs-compare.png", "desktop-history-cards.png", "desktop-criteria.png",
        "mobile-home-hero.png", "mobile-home-ebs.png", "mobile-home-browse.png", "mobile-home-cards.png", "mobile-nav-open.png",
        "mobile-saved-drawer.png", "mobile-ebs-page.png", "mobile-ebs-compare.png",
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
