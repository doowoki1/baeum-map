#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""배움지도 정적 사이트 빌더.

data/sites.json 하나만 고치고 `python3 tools/build.py` 를 실행하면
홈·EBS 전용관·과목 페이지 6종·선별 기준·404·sitemap.xml·robots.txt 가 모두 다시 생성된다.
"""
import datetime
import html
import json
import re
from pathlib import Path
from urllib.parse import urlparse, quote

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "sites.json"
OUT = ROOT

LAST_CHECKED_TEXT = "마지막 확인"
# 방문 분석 자리: 위원님이 GA4 측정 ID(G-XXXX)와 Search Console 인증 코드를 주면
# 아래 두 값만 채우고 다시 빌드하면 켜진다. 비어 있으면 스크립트도, 전송도 없다.
GA_MEASUREMENT_ID = "G-KWEP69QCN1"
SEARCH_CONSOLE_VERIFICATION = ""
VERIFIED_DATE = ""
# 자산 버전·서비스워커 캐시 이름은 여기서만 고친다 (CSS/JS/data 쿼리와 sw.js가 함께 바뀐다)
ASSET_VERSION = "20261230-26"
CACHE_NAME = "baeum-map-" + ASSET_VERSION


def esc(s: str) -> str:
    return html.escape(str(s), quote=True)


def esc_text(s: str) -> str:
    """보이는 설명 문장용: 가운뎃점(·)이 줄 맨 앞에 오지 않게 앞 공백만
    줄바꿈 없는 공백으로 바꾼다. 보이지 않는 조인 문자(U+2060)는 Ctrl+F·복사에
    섞이므로 쓰지 않는다. 공백 없는 '영상·놀이'는 CSS keep-all이 한 단어로 지킨다."""
    return esc(s).replace(" · ", "\u00a0· ")


def load_data():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def fill_counts(text, **counts):
    """제목·설명·H1·리드의 {total}·{count}·{no_login}·{no_ads}를 실제 데이터
    개수로 채운다. 주간 업데이트로 수록 수가 바뀌어도 제목 숫자가 따라간다."""
    out = str(text)
    for key, value in counts.items():
        out = out.replace("{" + key + "}", str(value))
    return out


def cat_counts(data, cat_id):
    sub = [s for s in data["sites"] if cat_id in s["cats"]]
    return {
        "count": len(sub),
        "no_login": len([s for s in sub if s["login"] == "무가입 바로 열기"]),
        "no_ads": len([s for s in sub if s["ads"] == "광고 없음"]),
    }


# ---------------------------------------------------------------------------
# SVG sprite (custom, original icons — no third-party logos)
# ---------------------------------------------------------------------------
ICONS = {
    "map": '<path d="M3 6.5 9 4l6 2.5L21 4v13.5L15 20l-6-2.5L3 20V6.5Z"/><path d="M9 4v13.5M15 6.5V20"/><circle cx="12" cy="11" r="2.1"/><path d="m12 8.9.65 1.45L14.1 11l-1.45.65L12 13.1l-.65-1.45L9.9 11l1.45-.65L12 8.9Z" fill="currentColor" stroke="none"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/>',
    "star": '<path d="m12 3.6 2.6 5.3 5.8.85-4.2 4.1 1 5.75L12 16.9l-5.2 2.7 1-5.75-4.2-4.1 5.8-.85L12 3.6Z"/>',
    "external": '<path d="M14 4h6v6"/><path d="M20 4 11 13"/><path d="M18 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4"/>',
    "calendar": '<rect x="3.5" y="5" width="17" height="15" rx="2.5"/><path d="M8 3v4M16 3v4M3.5 10h17"/>',
    "check": '<path d="m5 12.5 4.2 4.2L19 7"/>',
    "tv": '<rect x="3" y="6" width="18" height="13" rx="2.5"/><path d="m9.5 3.5 2.5 2.5 2.5-2.5"/><path d="m10.5 10.3 4 2.2-4 2.2v-4.4Z" fill="currentColor" stroke="none"/>',
    "landmark": '<path d="M3 10 12 4l9 6"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8"/><path d="M3 20h18"/><path d="M12 4v6"/>',
    "flask": '<path d="M9 3h6"/><path d="M10 3v6.2L4.8 18a2 2 0 0 0 1.7 3h11a2 2 0 0 0 1.7-3L14 9.2V3"/><path d="M7.5 15h9"/>',
    "calculator": '<rect x="5" y="3" width="14" height="18" rx="2.5"/><path d="M8.5 7.5h7"/><path d="M8.8 12h.01M12 12h.01M15.2 12h.01M8.8 15.5h.01M12 15.5h.01M15.2 15.5h.01"/>',
    "book": '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5v-15Z"/><path d="M4 20.5A2.5 2.5 0 0 1 6.5 18H20v3H6.5A2.5 2.5 0 0 1 4 20.5Z"/><path d="M8 7.5h8M8 11h5"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3c2.6 2.6 3.8 5.6 3.8 9s-1.2 6.4-3.8 9c-2.6-2.6-3.8-5.6-3.8-9S9.4 5.6 12 3Z"/>',
    "code": '<path d="m8.5 7-5 5 5 5"/><path d="m15.5 7 5 5-5 5"/><path d="m13.5 4-3 16"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "close": '<path d="m6 6 12 12M18 6 6 18"/>',
    "arrow-up": '<path d="M12 19V5"/><path d="m6 11 6-6 6 6"/>',
    "arrow-down": '<path d="M12 5v14"/><path d="m6 13 6 6 6-6"/>',
    "arrow-right": '<path d="M5 12h14"/><path d="m13 6 6 6-6 6"/>',
    "shield": '<path d="M12 3 5 6v5.5c0 4.3 2.8 7.6 7 9.5 4.2-1.9 7-5.2 7-9.5V6l-7-3Z"/><path d="m9 12 2.2 2.2L15.5 10"/>',
    "sparkle": '<path d="m12 3 1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9L12 3Z"/><path d="m19 15 .8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8L19 15Z"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 1.9"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5"/><path d="M12 7.6h.01"/>',
}


def sprite():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" style="display:none" aria-hidden="true">']
    for name, body in ICONS.items():
        parts.append(
            f'<symbol id="i-{name}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{body}</symbol>'
        )
    parts.append("</svg>")
    return "".join(parts)


def icon(name: str, cls: str = "icon") -> str:
    return f'<svg class="{cls}" aria-hidden="true"><use href="#i-{name}"/></svg>'


def name_with_external(name: str) -> str:
    """외부 링크 아이콘이 제목 마지막 단어와 떨어져 다음 줄로 넘어가지 않게 묶는다."""
    head, sep, tail = str(name).rpartition(" ")
    tail_html = f'<span class="name-tail">{esc(tail)}{icon("external")}</span>'
    inner = f'{esc(head)} {tail_html}' if sep else tail_html
    return f'<span class="site-name-text">{inner}</span>'


# ---------------------------------------------------------------------------
# Shared slices
# ---------------------------------------------------------------------------
def site_host(url: str) -> str:
    return urlparse(url).netloc.lower()


# 채널·앱마다 그림이 달라야 하는데 파비콘이 플랫폼 공용인 곳은 이니셜로 구분
GENERIC_HOSTS = {"www.youtube.com", "youtube.com", "play.google.com", "apps.apple.com"}
# 2026-12-26 점검에서 /favicon.ico가 404/403/빈 응답이던 도메인 — 요청 없이 이니셜 고정
NO_FAVICON_HOSTS = {'jisike.ebs.co.kr', 'www.emuseum.go.kr', 'astro.kasi.re.kr', 'www.keep.go.kr', 'www.ducksters.com', 'www.mathlearningcenter.org', 'www.eorinibook.org', 'species.nibr.go.kr', 'ssec.si.edu', 'bookstart.org', 'opendict.korean.go.kr', 'pengtalk-student.ebse.co.kr', 'nrich.maths.org', 'artsandculture.google.com', 'www.gogung.go.kr', 'mmca.go.kr', 'learnenglishkids.britishcouncil.org', 'www.lightbot.com', 'www.noaa.gov', 'www.warmemo.or.kr', 'www.worldatlas.com', 'www.nie.re.kr', 'www.sciencebuddies.org', 'www.ebsai.co.kr', 'quickdraw.withgoogle.com', 'tong.mods.go.kr', 'www.moleg.go.kr', 'docuprime.ebs.co.kr', 'www.ngii.go.kr', 'bedtimemath.org', 'korearf.kpipa.or.kr', 'code.org', 'www.scienceall.com', 'learnenglishteens.britishcouncil.org', 'i815.or.kr', 'www.bebras.kr', 'storylineonline.net', 'askmath.kosac.re.kr', 'kdict.korean.go.kr', 'www.ilovesea.or.kr', 'www.nlcy.go.kr', 'www.isafe.go.kr', 'www.ck12.org', 'www.teachyourmonster.org', 'www.childbook.org', 'www.archives.go.kr', 'musiclab.chromeexperiments.com', 'www.nl.go.kr'}


def site_icon_html(s, cat_id: str) -> str:
    """이름 옆 작은 아이콘. 외부 파비콘을 불러오지 않고(제3자 요청 0건)
    과목 색 배경에 첫 글자를 넣은 이니셜 아이콘만 쓴다."""
    initial = next((ch for ch in s["name"] if ch.isalnum()), "배")
    return f'<span class="site-icon c-{esc(cat_id)}" aria-hidden="true">{esc(initial)}</span>'


def privacy_line(s) -> str:
    """카드 '자세히'용 개인정보 한 줄. 확인한 가입·플랫폼 조건에서 도출한
    일반 안내이며, 사이트별 수집 항목을 단정한 것이 아니다."""
    if s["ads"].startswith("유튜브"):
        return "개인정보: 유튜브에서 열리며, 시청 기록·추천은 구글 계정 설정에 따라 남을 수 있어요. 부모 계정으로 함께 보세요."
    if s.get("kind") == "앱":
        return "개인정보: 앱 설치가 필요해요. 설치 전에 스토어의 데이터 수집·연령 등급 표시를 확인하세요."
    if s["login"] == "무가입 바로 열기":
        return "개인정보: 계정 없이 핵심 콘텐츠를 볼 수 있어, 개인정보 입력 없이 시작할 수 있어요."
    if s["login"] == "일부 로그인":
        return "개인정보: 둘러보기는 계정 없이 되지만, 일부 기능은 가입 정보가 필요할 수 있어요."
    return "개인정보: 시작하려면 무료 계정이 필요해 이메일 등 가입 정보를 입력하게 돼요."


def search_text(s, cats_by_id):
    """검색 범위: 이름, 운영 기관, 주소(도메인), 소개, 과목, 학년, 유형, 지역, 배지.
    활용 팁은 data-search-tip으로 따로 넣어, 이름·설명 일치를 위에 정렬한다."""
    names = [cats_by_id[c]["name"] for c in s["cats"]]
    pieces = [
        s["name"], s.get("org", ""), s["url"], site_host(s["url"]), s["desc"],
        " ".join(names), " ".join(s["grades"]), " ".join(s["formats"]),
        "해외(영어) 영어" if s["region"] == "해외" else s["region"],
        s["cost"] if s["cost"] != "무료" else "", s["login"], s["ads"],
        "공식 공공" if s["official"] else "",
        s.get("kind", ""), " ".join(s.get("skills", [])),
    ]
    return " ".join(pieces).lower()


BADGE_TITLES = {
    "무가입 바로 열기": "로그인 없이 핵심 콘텐츠를 볼 수 있어요",
    "일부 로그인": "둘러보기는 되지만 일부 기능은 계정이 필요해요",
    "무료 가입 필요": "시작부터 무료 계정이 필요해요",
    "광고 없음": "배너 등 제3자 광고가 없어요",
    "일부 광고": "화면에 광고 배너가 일부 있어요",
    "유튜브 · 일반 광고 가능": "유튜브 플랫폼 광고가 붙을 수 있어요. 부모와 함께 보세요",
    "국내": "운영 주체가 국내 기관·단체예요",
    "해외(영어)": "운영 주체가 해외 기관·단체예요 (대부분 영어)",
    "무료": "핵심 콘텐츠를 요금 없이 쓸 수 있어요",
    "부분 유료": "무료와 유료 강좌·회원이 섞여 있어요",
    "공식·공공": "정부·공공기관·EBS·비영리 기관의 공식 사이트예요",
    "한글 지원": "한국어 화면·콘텐츠를 지원해요",
    "한국어 지원": "한국어 화면·콘텐츠를 지원해요",
    "쉬운 영어": "짧고 쉬운 영어 문장 위주로 확인됐어요",
    "부모 도움 권장": "영어 안내가 있어 부모가 먼저 열어 보고 함께 쓰는 편이 좋아요",
    "부모와 함께 시청": "댓글·추천 영상이 보일 수 있어 부모와 함께 보세요",
}
def badge(cls, label):
    t = BADGE_TITLES.get(label, "")
    return f'<span class="badge {cls}"' + (f' title="{esc(t)}"' if t else "") + f'>{esc(label)}</span>'

# 인쇄 양식 섹션: id, 검색 제목, 설명. forms.html 앵커와 양식별 공유 페이지(forms-<id>.html),
# 양식별 OG 이미지(assets/og-forms-<id>.png), 사이트맵이 모두 이 목록을 따른다.
FORM_SECTIONS = [
    ("sets", "학년별 양식 세트", "초1~2·초3~4·초5~6에 맞는 받아쓰기·연산·독서록을 묶어 한 번에 인쇄하는 무료 양식 세트입니다.", "학년별 무료 인쇄 양식 세트 — 초1~6 | 배움지도"),
    ("gugudan", "구구단 프린트", "구구단 빈칸 완성표, 2단부터 9단까지 단표, 30문제 속도 연습, 정답지와 외운 단 스티커표를 인쇄합니다.", "구구단 프린트 — 빈칸·단표·문제지 무료 | 배움지도"),
    ("dictation", "받아쓰기 급수표", "초1~6 받아쓰기 급수별 연습지, 낱말 미리보기, 부모가 넣는 낱말과 학교 받아쓰기 모의 문항을 인쇄합니다.", "받아쓰기 급수표 프린트 — 초1~6 | 배움지도"),
    ("hangul", "한글 따라쓰기", "자음 14자·모음 10자 따라쓰기, 이름 넣어 쓰기와 획순 방향 안내를 인쇄합니다.", "한글 따라쓰기 프린트 — 자음·모음 무료 | 배움지도"),
    ("math", "연산 학습지", "학년·문제 수·난이도·덧셈 뺄셈 곱셈 나눗셈 종류를 골라 연산 문제와 정답지를 인쇄합니다.", "연산 학습지 프린트 — 학년·난이도 선택 | 배움지도"),
    ("words", "한자·영단어 연습지", "한자 8·7·6급 따라쓰기와 주제별 영단어 연습지를 인쇄합니다.", "한자·영단어 연습지 프린트 무료 | 배움지도"),
    ("book", "독서록 양식", "저학년 그림 독서록, 고학년 줄글 독후감, 읽은 책을 쌓는 누적 독서 목록표를 인쇄합니다.", "독서록 양식 프린트 — 저학년·고학년 | 배움지도"),
    ("plan", "생활·학습 계획표", "하루 생활계획표, 주간 학습 계획표와 방학 계획표를 인쇄합니다.", "생활계획표·주간 학습계획표 프린트 | 배움지도"),
    ("record", "학습 기록·칭찬판", "일일 학습 기록표, 칭찬 스티커판과 오답 노트 양식을 인쇄합니다.", "학습 기록표·칭찬 스티커판 프린트 | 배움지도"),
    ("life", "시계·화폐·모눈종이", "시계 바늘 그리기, 화폐 계산 연습과 모눈종이·칸종이를 인쇄합니다.", "시계·화폐·모눈종이 프린트 무료 | 배움지도"),
    ("season", "개학·시험 준비표", "개학 준비 체크리스트, 방학 계획 확장과 중간·기말 2주 준비표를 인쇄합니다.", "개학·시험 준비 체크리스트 프린트 | 배움지도"),
]


def _form_grade(s, lo=1, hi=6):
    """카드 학년 표기에서 양식 프리셋 학년 하나를 고른다."""
    for g in s.get("grades", []):
        m = re.search(r"초(\d)", g)
        if m:
            return str(max(lo, min(hi, int(m.group(1)))))
    return str(lo)


def form_links_html(s):
    """학습 주제 태그가 있는 카드에서 같은 주제 양식으로 바로 잇는 버튼."""
    skills = s.get("skills", [])
    links = []
    if "구구단" in skills:
        links.append(("forms-gugudan.html", "구구단 양식 만들기"))
    if "연산" in skills or "분수" in skills:
        links.append((f"forms-math.html?mathGrade={_form_grade(s)}#math", "연산 양식 만들기"))
    if "받아쓰기" in skills:
        links.append((f"forms-dictation.html?dictGrade={_form_grade(s)}#dictation", "받아쓰기 양식 만들기"))
    if "한글" in skills:
        links.append(("forms-hangul.html", "한글 양식 만들기"))
    if "한자" in skills:
        links.append(("forms-words.html?wordKind=hanja#words", "한자 양식 만들기"))
    if "파닉스" in skills or "영어듣기" in skills:
        links.append(("forms-words.html?wordKind=eng#words", "영단어 양식 만들기"))
    if "독서록" in skills:
        links.append(("forms-book.html", "독서록 양식 만들기"))
    # 같은 양식으로 가는 버튼이 겹치지 않게 최대 2개까지만
    seen, out = set(), []
    for href, label in links:
        key = href.split("?")[0]
        if key in seen:
            continue
        seen.add(key)
        out.append(f'<a class="form-make-btn" href="{esc(href)}">{esc(label)}</a>')
        if len(out) == 2:
            break
    return f'<p class="form-link-line">{"".join(out)}</p>' if out else ""


def card_html(s, cats_by_id):
    primary = cats_by_id[s["cats"][0]]
    login_cls = {"무가입 바로 열기": "b-open", "일부 로그인": "b-some", "무료 가입 필요": "b-needed"}[s["login"]]
    cost_cls = "b-free" if s["cost"] == "무료" else "b-paid"
    region_cls = "b-region-kr" if s["region"] == "국내" else "b-region-global"
    is_yt = s["ads"].startswith("유튜브")
    ads_cls = "b-noads" if s["ads"] == "광고 없음" else ("b-youtube" if is_yt else "b-adssome")
    region_label = "해외(영어)" if s["region"] == "해외" else s["region"]
    # 무가입·광고 배지는 카드에서 빼고 '자세히' 안에만 둔다 (필터·선정 이유는 유지)
    core_badges = []
    if s.get("kind") and s["kind"] != "학습 사이트":
        core_badges.append(f'<span class="badge b-kind">{esc(s["kind"])}</span>')
    if is_yt:
        core_badges.append(badge("b-youtube", "부모와 함께 시청"))
    if s.get("lang_level"):
        core_badges.append(badge("b-korean", s["lang_level"]))
    elif s.get("korean"):
        core_badges.append(badge("b-korean", "한국어 지원"))
    elif s["region"] == "해외":
        core_badges.append(badge("b-region-global", "해외(영어)"))
    rest_badges = [
        badge(login_cls, s["login"]),
        badge(ads_cls, s["ads"]),
        badge(f"b-region {region_cls}", region_label),
        badge(cost_cls, s["cost"]),
    ]
    if s["official"]:
        rest_badges.append(badge("b-official", "공식·공공"))
    rest_badges.append(f'<span class="badge b-date">{icon("calendar")}{esc(LAST_CHECKED_TEXT)}: {esc(s.get("checked", VERIFIED_DATE))}</span>')

    tags = [f'<span class="tag level">방식 {esc(LEVEL_LABEL[site_level(s)])}</span>'] + [f'<span class="tag grade">{esc(g)}</span>' for g in s["grades"]] + \
           [f'<span class="tag format">{esc(f)}</span>' for f in s["formats"]] + \
           [f'<span class="tag skill">{esc(k)}</span>' for k in s.get("skills", [])]

    return f'''<article class="card" id="site-{esc(s["id"])}" data-id="{esc(s["id"])}"
  data-cats="{esc(" ".join(s["cats"]))}" data-grades="{esc("|".join(s["grades"]))}"
  data-formats="{esc("|".join(s["formats"]))}" data-region="{esc(s["region"])}"
  data-cost="{esc(s["cost"])}" data-login="{esc(s["login"])}" data-ads="{esc(s["ads"])}"
  data-level="{esc(site_level(s))}" data-official="{"1" if s["official"] else "0"}" data-korean="{"1" if s.get("korean") or s.get("lang_level") == "한국어 지원" else "0"}" data-lang="{esc(s.get("lang_level", ""))}" data-kind="{esc(s.get("kind", "학습 사이트"))}" data-skills="{esc("|".join(s.get("skills", [])))}"
>
  <div class="card-top">
    <span class="cat-tag">{icon(primary["icon"])}{esc(primary["name"])}</span>
    <button class="save-btn" type="button" data-save="{esc(s["id"])}" aria-pressed="false"
      aria-label="우리 아이 저장함에 담기: {esc(s["name"])}">
      {icon("star")}<span class="save-label">저장</span>
    </button>
  </div>
  <h3><a class="site-name" href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer" aria-label="{esc(s["name"])} (새 창에서 열기)">{site_icon_html(s, primary["id"])}{name_with_external(s["name"])}</a></h3>
  <p class="host">{esc(site_host(s["url"]))}</p>
  <p class="desc">{esc_text(short_desc(s))}</p>
  {f'<div class="badges">{"".join(core_badges)}</div>' if core_badges else ''}
  {form_links_html(s)}
  <details class="card-more"><summary>자세히</summary>
    <p class="desc-full">{esc_text(s["desc"])}</p>
    <p class="tip-line">{icon("sparkle")}<span>{esc_text(s["tip"])}</span></p>
    {f'<p class="app-info-line">{icon("info")}<span>{esc_text(s["app_info"])}</span></p>' if s.get("app_info") else ''}
    <p class="safety-line">{icon("shield")}<span>{esc_text(s.get("safety", ""))}</span></p>
    <p class="privacy-line">{icon("info")}<span>{esc_text(privacy_line(s))}</span></p>
    <div class="badges">{"".join(rest_badges)}</div><div class="tags">{"".join(tags)}</div>
  </details>
  <p class="report-line"><a href="https://github.com/doowoki1/baeum-map/issues/new?title={quote("[정보 제보] " + s["name"])}" target="_blank" rel="noopener noreferrer">정보가 바뀌었어요 (제보)</a></p>
</article>'''


def header_html(active: str, data, categories):
    base = data["site"]["base_url"]
    # 첫 화면 결정은 나이 하나 — 헤더는 전체 목록·선별 기준만 (과목은 본문·푸터에서)
    list_cur = ' aria-current="page"' if active == "list" else ""
    links = [f'<a href="list.html"{list_cur}>전체 목록</a>']
    forms_cur = ' aria-current="page"' if active == "forms" else ""
    links.append(f'<a href="forms.html"{forms_cur}>인쇄 양식</a>')
    cur = ' aria-current="page"' if active == "criteria" else ""
    links.append(f'<a href="criteria.html"{cur}>선별 기준</a>')

    home_cur = ' aria-current="page"' if active == "home" else ""
    return f'''<header class="site-header">
  <div class="wrap header-in">
    <a class="brand" href="index.html?reset=1" data-reset-home{home_cur} aria-label="배움지도 홈 (처음 화면으로 초기화)">
      <span class="brand-mark">{icon("map", "")}</span>
      <span class="brand-text"><span class="brand-name">{esc(data["site"]["name"])}</span><span class="brand-sub">{esc(data["site"]["tagline"])}</span></span>
    </a>
    <nav class="main-nav" id="mainNav" aria-label="주요 메뉴">{"".join(links)}</nav>
    <div class="header-actions">
      <button class="saved-btn" type="button" id="openSaved" aria-haspopup="dialog" aria-controls="savedDrawer" aria-label="우리 아이 저장함 열기">
        {icon("star")}<span class="saved-label">우리 아이 저장함</span><span class="saved-count" data-saved-count data-zero="true">0</span>
      </button>
      <button class="nav-toggle" type="button" id="navToggle" aria-label="메뉴 열기" aria-expanded="false" aria-controls="mainNav">{icon("menu")}</button>
    </div>
  </div>
</header>'''


def footer_html(data, categories):
    last = data["site"]["last_verified"]
    total = len(data["sites"])
    kr = len([s for s in data["sites"] if s["region"] == "국내"])
    gl = total - kr
    cat_links = "".join(f'<li><a href="{c["page"]}">{esc(c["name"])}</a></li>' for c in categories)
    return f'''<footer class="site-footer">
  <div class="wrap">
    <div class="footer-grid">
      <div>
        <div class="footer-brand"><span class="brand-mark">{icon("map", "")}</span><b>{esc(data["site"]["name"])}</b></div>
        <p>유아·초등 위주(중등 일부 확장) 무료 핵심 콘텐츠 사이트를 나이·과목으로 정리한 부모용 지도입니다. 일부 유료·가입·앱이 필요한 곳은 카드에 표시했습니다.</p>
        <p>마지막 확인: {esc(last)} · 배움지도는 회원가입 없이 무료</p>
      </div>
      <div>
        <h3>과목별 지도</h3>
        <ul class="footer-links">{cat_links}</ul>
      </div>
      <div>
        <h3>안내</h3>
        <ul class="footer-links">
          <li><a href="list.html">전체 목록</a></li>
          <li><a href="forms.html">인쇄 양식</a></li>
          <li><a href="criteria.html">선별·확인 기준</a></li>
          <li><a href="criteria.html#badges">배지 읽는 법</a></li>
          <li><a href="criteria.html#check">링크 점검 방식</a></li>
          <li><a href="criteria.html#contact">정정 요청</a></li>
          <li><a href="{esc(data["site"]["repo_url"])}" target="_blank" rel="noopener noreferrer">GitHub 저장소</a></li>
          <li><a href="{esc(data["site"]["repo_url"])}/blob/main/LICENSE" target="_blank" rel="noopener noreferrer">라이선스 (코드 MIT)</a></li>
        </ul>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© 2026 {esc(data["site"]["name"])} · {esc(data["site"]["tagline"])}</span>
      <span>외부 사이트의 내용·정책은 변경될 수 있습니다. 어린이는 부모와 함께 이용해 주세요.</span>
    </div>
  </div>
</footer>'''


def drawer_html(data):
    slim = []
    for s in data["sites"]:
        slim.append({
            "id": s["id"], "name": s["name"], "url": s["url"],
            "catNames": [c["name"] for c in data["categories"] if c["id"] in s["cats"]],
            "cost": s["cost"], "login": s["login"], "skills": s.get("skills", []), "desc": short_desc(s), "why": s.get("why", ""),
            "kind": s.get("kind", "학습 사이트"), "ads": s["ads"],
            "g": [GRADE_ORDER.index(x) for x in s["grades"]],
            "c": [next(i for i, c in enumerate(data["categories"]) if c["id"] == x) for x in s["cats"]],
            "o": 1 if s["official"] else 0, "r": s["region"],
            "f": [FORMAT_ORDER.index(x) for x in s["formats"]],
        })

    return f'''<div class="drawer-overlay" id="drawerOverlay" hidden></div>
<aside class="saved-drawer" id="savedDrawer" role="dialog" aria-modal="true" aria-labelledby="drawerTitle" aria-hidden="true" inert>
  <div class="drawer-head">
    <div>
      <h2 id="drawerTitle">우리 아이 저장함</h2>
      <p>저장한 사이트 <span id="drawerCount">0</span>곳 · 이 브라우저에만 저장됩니다</p>
      <div class="profile-switch" role="group" aria-label="아이별 저장함 고르기">
        <span>아이별 저장함</span>
        <button type="button" data-profile="1" aria-pressed="true">아이 1</button>
        <button type="button" data-profile="2" aria-pressed="false">아이 2</button>
        <button type="button" data-profile="3" aria-pressed="false">아이 3</button>
      </div>
    </div>
    <button type="button" class="drawer-close" id="closeDrawer" aria-label="저장함 닫기">{icon("close")}</button>
  </div>
  <div class="drawer-body" id="drawerBody"></div>
  <div class="drawer-foot">
    저장한 목록은 서버로 전송되지 않고 이 기기의 브라우저에만 보관됩니다. 공유 링크에는 저장한 사이트 목록이 주소(URL)에 담기므로, 보내기 전에 목록을 확인해 주세요. 아이 이름·학교 같은 개인정보는 저장함에 적지 마세요.
    <p class="drawer-warn" id="drawerWarn" hidden>이 브라우저에서는 저장함이 유지되지 않을 수 있어요(시크릿 모드 등). 공유 링크나 내보내기로 목록을 옮겨 주세요.</p><div class="drawer-actions"><button type="button" id="copySaved">목록 복사</button><button type="button" id="shareSaved">공유 링크 복사</button><button type="button" id="exportSaved">내보내기</button><button type="button" id="importSaved">가져오기</button><button type="button" id="printSaved">인쇄</button><button type="button" id="clearSaved" hidden>저장함 비우기</button></div><input type="file" id="importSavedFile" accept=".json,.txt,application/json,text/plain" hidden>
  </div>
</aside>
<div class="toast" id="toast" role="status" aria-live="polite"></div>
<button type="button" class="to-top" id="toTop" aria-label="맨 위로">{icon("arrow-up")}</button>
<script src="assets/data.js?v={ASSET_VERSION}" defer></script>
<script src="assets/app.js?v={ASSET_VERSION}" defer></script>'''


GRADE_ORDER = ["유아 3~4세", "유아 5~7세", "초1~2", "초3~4", "초5~6", "중등 확장"]
# 내부 키(URL·저장값)는 그대로 두고, 화면 표기만 만 나이로 보여 준다 (초1과 겹치지 않게)
GRADE_LABEL = {"유아 3~4세": "유아 만 3~4세", "유아 5~7세": "유아 만 5~7세"}
def grade_label(g):
    return GRADE_LABEL.get(g, g)
FORMAT_ORDER = ["영상", "퀴즈·실습", "읽을거리", "체험·게임"]
REGION_ORDER = ["국내", "해외"]
LEVEL_ORDER = ["처음", "보통", "심화"]
LEVEL_LABEL = {"처음": "처음(영상·놀이)", "보통": "보통(강좌·퀴즈)", "심화": "심화(읽을거리·자료)"}
def site_level(s):
    """방식은 사이트가 제공하는 방식 기준: 처음=영상·놀이로 가볍게,
    보통=강좌·퀴즈로 따라 배우기, 심화=읽을거리·자료로 깊이 파보기."""
    f = set(s["formats"])
    if "읽을거리" in f and "체험·게임" not in f and "퀴즈·실습" not in f:
        return "심화"
    if "체험·게임" in f or f == {"영상"}:
        return "처음"
    if "읽을거리" in f and s["official"] and "영상" not in f:
        return "심화"
    return "보통"


SKILL_ORDER = ["받아쓰기","구구단","연산","도형","분수","한자","파닉스","영어듣기","독서록","한글","타자","블록코딩","역사인물","지도","날씨","우주","공룡","명화","악기","체험학습"]

def toolbar_html(show_categories: bool, categories, total: int, source_sites, placeholder: str) -> str:
    skill_options = "".join(
        f'<option value="{esc(k)}">{esc(k)} ({len([s for s in source_sites if k in s.get("skills", [])])})</option>'
        for k in SKILL_ORDER if any(k in s.get("skills", []) for s in source_sites))
    # 필터 순서도 홈 흐름과 같게: 1 나이 → 2 과목 → 3 방식 (검색은 상단 별도 영역)
    grade_chips = ['<button class="chip" type="button" data-grade="all" aria-pressed="true">전체</button>']
    for g in GRADE_ORDER:
        if any(g in s["grades"] for s in source_sites):
            grade_chips.append(f'<button class="chip" type="button" data-grade="{esc(g)}" aria-pressed="false">{esc(grade_label(g))}</button>')

    cat_row = ""
    if show_categories:
        chips = [f'<button class="chip" type="button" data-cat="all" aria-pressed="true">전체 <span class="chip-count">{len(source_sites)}</span></button>']
        for c in categories:
            cnt = len([s for s in source_sites if c["id"] in s["cats"]])
            chips.append(f'<button class="chip" type="button" data-cat="{c["id"]}" aria-pressed="false">{esc(c["name"])} <span class="chip-count">{cnt}</span></button>')
        cat_row = f'<div class="filter-row"><span class="filter-label">2 과목</span><div class="chip-group" role="group" aria-label="과목 선택">{"".join(chips)}</div></div><p class="chip-note">과목별 숫자는 두 과목에 걸친 사이트를 중복으로 센 값이라, 합치면 전체 {len(source_sites)}곳보다 많아요.</p>'

    level_chips = ['<button class="chip" type="button" data-level="all" aria-pressed="true">전체</button>']
    for lv in LEVEL_ORDER:
        cnt = len([s for s in source_sites if site_level(s) == lv])
        if cnt:
            level_chips.append(f'<button class="chip" type="button" data-level="{esc(lv)}" aria-pressed="false">{esc(LEVEL_LABEL[lv])} <span class="chip-count">{cnt}</span></button>')

    format_chips = ['<button class="chip" type="button" data-format="all" aria-pressed="true">전체</button>']
    for f in FORMAT_ORDER:
        if any(f in s["formats"] for s in source_sites):
            format_chips.append(f'<button class="chip" type="button" data-format="{esc(f)}" aria-pressed="false">{esc(f)}</button>')

    region_chips = ['<button class="chip" type="button" data-region="all" aria-pressed="true">전체</button>']
    for r in REGION_ORDER:
        if any(s["region"] == r for s in source_sites):
            label = "해외(영어)" if r == "해외" else r
            region_chips.append(f'<button class="chip" type="button" data-region="{esc(r)}" aria-pressed="false">{esc(label)}</button>')

    return f'''<div class="toolbar">
  <div class="search-block" role="search" aria-label="사이트 검색">
    <div class="search-row">
      <div class="search-box">
        {icon("search")}
        <label class="sr-only" for="searchInput">사이트 검색</label>
        <input id="searchInput" type="search" placeholder="{esc(placeholder)}" aria-label="사이트 검색" autocomplete="off" enterkeyhint="search">
        <button class="search-clear" type="button" id="searchClear" aria-label="검색어 지우기">×</button>
      </div>
      <p class="result-count" id="resultCount" aria-live="polite">{"<b>" + str(min(total, 24)) + "</b>곳 먼저 표시 · 전체 " + str(total) + "곳" if total > 24 else "<b>" + str(total) + "</b>곳"}</p>
    </div>
  </div>
  <button class="filter-toggle" type="button" id="filterToggle" aria-expanded="false" aria-controls="filterPanel">필터 열기</button>
  <div class="filter-panel" id="filterPanel">
  <div class="filter-row">
    <span class="filter-label">1 나이</span><div class="chip-group" role="group" aria-label="나이·학년 필터">{"".join(grade_chips)}</div>
  </div>
  {cat_row}
  <div class="filter-row">
    <span class="filter-label">3 어떤 방식으로?</span><div class="chip-group" role="group" aria-label="방식 필터">{"".join(level_chips)}</div>
    <span class="level-note">아이 난이도가 아니라 사이트가 제공하는 방식이에요.</span>
  </div>
  <div class="filter-row">
    <span class="filter-label">지역</span><div class="chip-group" role="group" aria-label="지역 필터">{"".join(region_chips)}</div>
    <span class="filter-divider" aria-hidden="true"></span>
    <span class="filter-label">유형</span><div class="chip-group" role="group" aria-label="유형 필터">{"".join(format_chips)}</div>
  </div>
  <div class="filter-row">
    <span class="filter-label">조건</span>
    <div class="chip-group" role="group" aria-label="조건 필터">
      <button class="chip toggle-chip" type="button" data-toggle="open" aria-pressed="false">무가입만</button>
      <button class="chip toggle-chip" type="button" data-toggle="noads" aria-pressed="false">광고 없음만</button>
      <button class="chip toggle-chip" type="button" data-toggle="official" aria-pressed="false">공공·공식만</button>
      <button class="chip toggle-chip" type="button" data-toggle="korean" aria-pressed="false">한글 지원만</button>
      <button class="chip toggle-chip" type="button" data-toggle="saved" aria-pressed="false">저장함만</button>
      <button class="chip toggle-chip" type="button" data-toggle="material" aria-pressed="false">학습 자료만 (앱·행사·부모용 제외)</button>
      <button class="chip toggle-chip" type="button" data-toggle="parent" aria-pressed="false">부모용만</button>
      <button class="chip toggle-chip" type="button" data-toggle="youtube" aria-pressed="false" data-yt-count="{len([s for s in source_sites if s["ads"].startswith("유튜브")])}">유튜브 {len([s for s in source_sites if s["ads"].startswith("유튜브")])}곳 숨기기</button>
    </div>
    <label class="skill-label">학습 주제 <select id="skillSelect" aria-label="학습 주제(분수·도형·연산 등)로 찾기"><option value="all">전체 학습 주제</option>{skill_options}</select></label>
    <button class="reset-btn" type="button" id="sharePage">이 화면 공유</button>
    <button class="reset-btn" type="button" id="resetFilters">필터 초기화</button>
  </div>
  </div>
  <p class="badge-legend">배지 뜻: <b>무가입 바로 열기</b> 로그인 없이 핵심 콘텐츠 · <b>일부 로그인</b> 일부 기능만 계정 필요 · <b>광고 없음/일부 광고</b> 배너 유무 · <b>부분 유료</b> 무료·유료 섞임 · <b>공식·공공</b> 공공기관·EBS 등 · <b>한국어 지원/쉬운 영어/부모 도움 권장</b> 확인된 해외 사이트만 표시 · 유튜브는 <b>부모와 함께 시청</b>. 목록은 아이 학습 자료를 먼저 보여 줍니다. <a href="criteria.html#badges">자세히</a></p>
</div>'''


def empty_state_html() -> str:
    return '''<div class="empty-state" id="emptyState" hidden>
  <strong id="emptyTitle">조건에 맞는 사이트가 없어요</strong>
  <p id="emptyDesc">검색어를 짧게 줄이거나 필터를 풀어 다시 찾아보세요.</p>
  <div class="empty-actions">
    <button type="button" class="btn btn-sm" id="emptyOpenSaved" hidden>저장함 열기</button>
    <button type="button" class="btn btn-sm btn-ghost" id="emptyReset">필터 초기화</button>
  </div>
</div>'''


def faq_html(faqs) -> str:
    items = []
    for f in faqs:
        items.append(
            f'<details class="faq-item"><summary>{esc(f["q"])}</summary>'
            f'<div class="faq-a"><p>{esc(f["a"])}</p></div></details>'
        )
    return f'<div class="faq-list">{"".join(items)}</div>'


def hero_map_svg() -> str:
    nodes = [
        (52, 206, "독서"), (120, 172, "EBS"), (196, 206, "역사"), (272, 146, "과학"),
        (342, 158, "수학"), (410, 202, "영어"), (470, 128, "예술"),
    ]
    circles = "".join(
        f'<g><circle cx="{x}" cy="{y}" r="8" fill="#ffffff" stroke="#2c554a" stroke-width="2"/>'
        f'<circle cx="{x}" cy="{y}" r="3" fill="#2c554a"/>'
        f'<text x="{x}" y="{y - 14}" text-anchor="middle" font-size="11.5" font-weight="700" fill="#1e3a34">{label}</text></g>'
        for x, y, label in nodes
    )
    return f'''<svg class="map-svg" viewBox="0 0 520 280" role="img" aria-label="EBS·역사·과학·수학·독서·영어·예술로 이어지는 배움지도 그림">
  <defs>
    <linearGradient id="mapBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#f6faf6"/><stop offset="1" stop-color="#e9f2ec"/>
    </linearGradient>
  </defs>
  <rect width="520" height="280" fill="url(#mapBg)"/>
  <g fill="none" stroke="#cfe0d5" stroke-width="1.2" opacity=".8">
    <path d="M-20 60 C 90 20, 170 110, 300 64 S 470 30, 560 74"/>
    <path d="M-20 104 C 80 66, 190 150, 310 108 S 470 76, 560 116"/>
    <path d="M-20 246 C 110 214, 210 268, 330 232 S 480 206, 560 246"/>
  </g>
  <g fill="none" stroke="#b9d2c2" stroke-width="1" opacity=".6">
    <circle cx="452" cy="52" r="34"/><circle cx="452" cy="52" r="22"/><circle cx="452" cy="52" r="10"/>
  </g>
  <path d="M52 206 C 86 182, 96 164, 120 172 S 168 214, 196 206 S 244 138, 272 146 S 314 168, 342 158 S 384 212, 410 202 S 444 140, 470 128"
        fill="none" stroke="#3f6f61" stroke-width="2.4" stroke-linecap="round" stroke-dasharray="1 9"/>
  {circles}
  <g transform="translate(446 34)">
    <circle r="16" fill="#ffffff" stroke="#2c554a" stroke-width="1.4"/>
    <path d="M0 -10 3 0 0 10 -3 0 Z" fill="#2c554a"/>
    <text x="0" y="-22" text-anchor="middle" font-size="9.5" font-weight="700" fill="#5d6b66">N</text>
  </g>
</svg>'''


# ---------------------------------------------------------------------------
# JSON-LD
# ---------------------------------------------------------------------------
def item_list(urls_names):
    return {
        "@type": "ItemList",
        "numberOfItems": len(urls_names),
        "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "url": u}
            for i, (u, n) in enumerate(urls_names)
        ],
    }


def faq_ld(faqs):
    return {
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
            for f in faqs
        ],
    }


def first_sentence(text: str) -> str:
    m = re.match(r"^.*?[.!?](?=\s|$)", text.strip())
    return m.group(0) if m else text.strip()[:90]


def short_desc(s) -> str:
    """카드용 한 문장: desc 특징 + why 장점을 합친 short 필드."""
    return s.get("short") or first_sentence(s["desc"])


def analytics_head() -> str:
    """GA4·Search Console 자리. ID가 비어 있으면 아무것도 넣지 않는다(전송 없음)."""
    parts = []
    if SEARCH_CONSOLE_VERIFICATION:
        parts.append(f'\n<meta name="google-site-verification" content="{esc(SEARCH_CONSOLE_VERIFICATION)}">')
    if GA_MEASUREMENT_ID:
        gid = esc(GA_MEASUREMENT_ID)
        parts.append(
            f'\n<script async src="https://www.googletagmanager.com/gtag/js?id={gid}"></script>'
            f'\n<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}'
            f'gtag("js",new Date());gtag("config","{gid}");</script>')
    return "".join(parts)


def page_shell(data, active, title, desc, canonical, jsonld, body_main, page_kind, cat_id="", og_image="assets/og-image.png", og_alt="배움지도 — 유아·초등 위주(중등 일부 확장) 학습 사이트 지도"):
    base = data["site"]["base_url"]
    full_title = title
    assert len(full_title) <= 40, f"title too long ({len(full_title)}): {full_title}"
    assert len(desc) <= 80, f"meta description too long ({len(desc)}): {desc}"
    ld = json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/")
    # 메타 CSP: 인라인 이벤트 핸들러 없이 동작하므로 script는 자체 파일만 허용.
    # GA를 켜면 인라인 gtag 설정이 필요해 그때만 unsafe-inline과 GA 도메인을 연다.
    ga_script = " 'unsafe-inline' https://www.googletagmanager.com" if GA_MEASUREMENT_ID else ""
    csp = ("default-src 'self'; script-src 'self'" + ga_script +
           "; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
           "connect-src 'self' https://www.google-analytics.com https://www.googletagmanager.com; "
           "font-src 'self'; object-src 'none'; base-uri 'self'; form-action 'self'")
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{esc(csp)}">
<meta name="referrer" content="no-referrer">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<meta name="robots" content="index,follow">
<meta name="theme-color" content="#1e3a34">
<meta name="author" content="배움지도">
<meta property="og:type" content="website">
<meta property="og:site_name" content="배움지도">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(base)}{esc(og_image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(base)}{esc(og_image)}">
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
<link rel="manifest" href="manifest.json">
<link rel="stylesheet" href="assets/style.css?v={ASSET_VERSION}">{analytics_head()}
<script type="application/ld+json">{ld}</script>
</head>
<body data-page="{esc(page_kind)}" data-page-cat="{esc(cat_id)}">
<a class="skip-link" href="#main">본문 바로가기</a>
{sprite()}
{header_html(active, data, data["categories"])}
<main id="main">
<noscript><div class="noscript-note" role="note">자바스크립트가 꺼져 있어 추천·필터는 스크립트가 필요합니다. 검색·저장함도 동작하지 않습니다. <a href="list.html">전체 목록에서 바로 찾아보세요</a>.</div></noscript>
{body_main}
</main>
{footer_html(data, data["categories"])}
{drawer_html(data)}
</body>
</html>'''



# ---------------------------------------------------------------------------
# 학년 x 과목 첫 3곳 (선택을 대신해 주기)
# ---------------------------------------------------------------------------
# 수동 조정 목록 — assets/app.js의 manualAdjustment()와 같은 규칙을 유지한다.
# (적용 나이, 과목, 사이트 id 목록, 조정 점수, 이유)  나이 "*"는 해당 과목 전 나이.
MANUAL_ADJUSTMENTS = [
    ("*", "math", ("cbeebies",), -5, "영어·놀이 채널이라 수학 전용 놀이(Topmarks 등)가 먼저 오게 내림"),
    ("*", "math", ("pbskids",), -3, "캐릭터 놀이 채널이라 수학 전용 곳이 먼저 오게 내림"),
    ("유아", "math", ("topmarks-counting", "mlc-apps", "abcya", "ict-games"), 3, "유아 수학은 수 세기·수 감각 전용 놀이를 먼저 올림"),
    ("유아 5~7세", "english", ("cbeebies",), -2, "그림책·파닉스 전용 곳이 먼저 오게 내림"),
    ("초5~6", "reading", ("encykorea", "opendict", "kdict", "korean-go", "nl-go"), -6, "사전·기관보다 아이가 바로 틀 수 있는 독서·문해력 곳을 먼저 둠"),
    ("초5~6", "reading", ("read365", "ebs-literacy", "nlcy", "childbook"), 3, "바로 읽고 활동할 수 있는 독서·문해력 곳을 먼저 올림"),
]


def manual_adjustment(s, grade, cat_id=""):
    total = 0
    for ages, cat, ids, delta, _reason in MANUAL_ADJUSTMENTS:
        if cat != cat_id or s["id"] not in ids:
            continue
        if ages == "*" or grade == ages or (ages == "유아" and grade.startswith("유아")):
            total += delta
    return total


def score_parts(s, grade, cat_id=""):
    """(기본 점수, 수동 조정, 최종 점수). 기본 점수는 아래 기준표 그대로다."""
    base = {"무가입 바로 열기": 3, "일부 로그인": 1, "무료 가입 필요": 0}[s["login"]]
    base += 3 if s["ads"] == "광고 없음" else (1 if s["ads"] == "일부 광고" else -3)
    if s["official"]:
        base += 3
    if s["region"] == "국내":
        base += 2
    if s["cost"] != "무료":
        base -= 2
    # 학년 범위가 좁을수록 그 학년에 더 맞춘 곳으로 본다
    base += max(0, 3 - len([g for g in s["grades"] if g != "중등 확장"]))
    base += min(len(s["formats"]), 3) * 0.1
    adj = manual_adjustment(s, grade, cat_id)
    return base, adj, base + adj


def first3_score(s, grade, cat_id=""):
    return score_parts(s, grade, cat_id)[2]


def result_rank(data, site_id, grade, cat_id):
    """홈 결과(나이·과목, 수준 전체)에서의 최종 순위와 전체 곳수. app.js resultPool과 같은 규칙."""
    pool = [s for s in data["sites"]
            if s.get("kind") not in ("부모용", "프로그램·행사")
            and not (grade == "초1~2" and s["id"] == "ebs-kids-web")
            and grade in s["grades"] and cat_id in s["cats"]]
    pool.sort(key=lambda s: (0 if s.get("kind") == "학습 사이트" else 1,
                             -first3_score(s, grade, cat_id)))
    for i, s in enumerate(pool, 1):
        if s["id"] == site_id:
            return i, len(pool)
    return None, len(pool)


def manual_adjustment_rows(data):
    """기준 페이지 공개표: 맥락별 기본 점수·수동 조정·이유·최종 점수/순위."""
    idx = {s["id"]: s for s in data["sites"]}
    cat_name = {c["id"]: c["name"] for c in data["categories"]}
    rows = []
    for ages, cat, ids, delta, reason in MANUAL_ADJUSTMENTS:
        if ages == "*":
            grades = GRADE_ORDER
        elif ages == "유아":
            grades = ["유아 3~4세", "유아 5~7세"]
        else:
            grades = [ages]
        for grade in grades:
            for sid in ids:
                s = idx.get(sid)
                if not s or grade not in s["grades"] or cat not in s["cats"]:
                    continue
                base, adj, total = score_parts(s, grade, cat)
                rank, pool_n = result_rank(data, sid, grade, cat)
                fmt = lambda v: f"{v:g}"
                rows.append(
                    f"<tr><td>{esc(grade_label(grade))} · {esc(cat_name[cat])}</td>"
                    f"<td>{esc(s['name'])}</td><td>{fmt(base)}</td>"
                    f"<td>{adj:+d}</td><td>{esc(reason)}</td>"
                    f"<td>{fmt(total)}점 · {rank}위 / {pool_n}곳</td></tr>")
    return "".join(rows)

def first3_reason(s):
    bits = [s["login"], s["ads"]]
    if s["official"]:
        bits.append("공공·공식")
    return " · ".join(bits)


def first3_tags(s):
    bits = []
    if s.get("skills"):
        bits.append("·".join(s["skills"][:3]))
    bits.append("·".join(s["formats"][:2]))
    return " · ".join(bits)


def picker_section(data, routines_block=""):
    """나이 → 과목 → 수준 → 결과. 과목·수준·결과는 app.js가 나이 기준으로 채운다."""
    return f"""<div class="flow-block" id="picker" aria-label="과목과 방식 고르기">
    <div class="step-head"><h2 class="step-title"><span class="step-num">2</span> 과목은?</h2>
    <button class="chip age-change-chip" type="button" id="ageChangeBtn" aria-expanded="false" aria-controls="ageChangeMenu">나이 바꾸기 ▾</button></div>
    <div class="chip-group picker-chips age-change-menu" id="ageChangeMenu" role="group" aria-label="나이 바꾸기" hidden></div>
    <div class="chip-group picker-chips" id="subjectChips" role="group" aria-label="과목 선택"></div>
    <div id="levelStep" hidden>
      <h2 class="step-title"><span class="step-num">3</span> 어떤 방식으로?</h2>
      <div class="chip-group picker-chips" id="levelChips" role="group" aria-label="방식 선택"></div>
      <p class="level-note">아이 난이도가 아니라 사이트가 제공하는 방식이에요. 처음은 영상·놀이로 가볍게, 보통은 강좌·퀴즈로 따라 배우기, 심화는 읽을거리·자료로 깊이 파보기예요.</p>
    </div>
    <div id="resultStep" hidden>
      <div class="today-pick" id="todayPick" hidden></div>
      <h3 class="result-title" id="resultTitle"></h3>
      <div class="result-list" id="resultList"></div>
      <p class="result-empty" id="resultEmpty" hidden>이 나이·과목·방식에 맞는 곳이 없어요. 방식을 전체로 바꿔 보세요.</p>
      <button class="btn btn-ghost load-more" type="button" id="resultMore" hidden>더 보기</button>
    </div>
    {routines_block}
  </div>"""


# ---------------------------------------------------------------------------
# Home page
# ---------------------------------------------------------------------------
def build_home(data):
    site = data["site"]
    base = site["base_url"]
    cats = data["categories"]
    cats_by_id = {c["id"]: c for c in cats}
    sites = data["sites"]
    title = f"초등 무료 학습 사이트 {len(sites)}곳 — 과목별 모음 | 배움지도"
    desc = fill_counts(site["description"], total=len(sites))
    canonical = base


    # 주말 코스: app.js가 고른 나이·과목으로 그 자리에서 짜서 결과 아래에 채운다.
    # 예전 연령별 정적 패널은 JS가 덮어쓰기만 해 제거했다.
    routines_block = '<div class="flow-block" id="routines" aria-label="주말 15분 코스" hidden></div>'

    # 히어로 자체가 나이 선택기 — 누르면 바로 아래 흐름이 그 나이로 펼쳐진다
    age_btns = "".join(
        f'<a class="age-btn" href="?grade={quote(g["id"])}#flow" data-pick-grade="{esc(g["id"])}">'
        f'<strong>{esc(g["label"])}</strong><span>{esc(g["title"])}</span></a>'
        for g in site.get("grade_picker", []))
    hero = f'''<section class="hero hero-age">
  <div class="wrap">
    <h1>초등 무료 학습 사이트 <em>{len(sites)}곳</em>, <span class="title-tail">과목별 한 장의 지도로</span></h1>
    <p class="hero-lead">초등 무료 학습 사이트 {len(sites)}곳을 과목별로 모았습니다. 유아·초등 위주, 중등 일부 확장까지, 무료 핵심 콘텐츠가 있는 곳만 골랐고, 일부 유료·가입·앱은 카드에 표시했습니다. 나이 → 과목 → 방식 순서로 고르면 맞는 곳만 나옵니다.</p>
    <h2 class="age-question" id="gradeHeading">우리 아이 나이는?</h2>
    <div class="age-grid" role="group" aria-labelledby="gradeHeading">{age_btns}</div>
  </div>
</section>'''

    flow = f'''<section class="flow" id="flow" hidden aria-label="나이별 추천">
  <div class="wrap">
    <noscript><style>#flow{{display:block!important}}</style><p>과목·방식 선택은 자바스크립트가 켜져 있을 때 동작합니다. 아래 전체 목록에서 바로 찾아보세요.</p></noscript>
    {picker_section(data, routines_block)}
    <div class="first3-bar"><button class="btn btn-ghost btn-sm" type="button" id="printChecklist">이번 주 체크리스트 인쇄</button></div>
  </div>
</section>'''

    browse = f'''<section class="more-list" id="browse" aria-label="전체 목록">
  <div class="wrap">
    <a class="more-list-link" id="browseLink" href="list.html"><span id="browseSummary">전체 {len(sites)}곳 더 찾아보기</span> {icon("arrow-right")}</a>
  </div>
</section>'''

    criteria_cta = f'''<section class="section" id="criteriaTeaser" aria-labelledby="criteriaHeading">
  <div class="wrap">
    <div class="note-box criteria-cta">
      <div>
        <span class="kicker">선별·확인 기준</span>
        <h2 id="criteriaHeading">어떻게 고르고, 무엇을 확인했나요?</h2>
        <p>광고·가입·결제 여부와 국내·해외 구분을 페이지에서 직접 확인하고, {len(sites)}개 링크를 {esc(site["last_verified"])}에 하나씩 접속해 점검했습니다. 현장 방문 안내만 있는 곳은 넣지 않았고, 어떤 배지가 무슨 뜻인지 모두 공개합니다.</p>
        <p class="workflow-note">자동 점검은 매주 링크 응답만 확인하고, 요금·광고·로그인은 사람이 다시 확인합니다.</p>
      </div>
      <a class="btn btn-ghost" href="criteria.html">선별 기준 자세히 보기 {icon("arrow-right")}</a>
    </div>
  </div>
</section>'''

    faq_section = f'''<section class="section" id="faq" aria-labelledby="faqHeading">
  <div class="wrap">
    <div class="section-head"><div><span class="kicker">자주 묻는 질문</span><h2 id="faqHeading">부모님이 자주 묻는 것</h2></div></div>
    {faq_html(data["home_faqs"])}
  </div>
</section>'''

    forms_teaser = f'''<section class="section" id="formsTeaser" aria-labelledby="formsHeading">
  <div class="wrap">
    <div class="section-head"><div><span class="kicker">인쇄 양식</span>
    <h2 id="formsHeading">초등 무료 인쇄 양식 모음</h2>
    <p class="section-desc">구구단·받아쓰기·한글·연산 학습지부터 독서록·계획표·칭찬판까지, 브라우저에서 만들어 인쇄하거나 PDF로 저장할 수 있어요. 가입 없이 무료입니다.</p></div>
    <a class="section-link" href="forms.html">양식 모두 보기 {icon("arrow-right")}</a></div>
    <div class="forms-teaser-grid">
      <a class="forms-teaser-card" href="forms-sets.html"><strong>학년별 양식 세트</strong><span>학년을 고르면 하루 10분 묶음을 한 번에 뽑아요.</span></a>
      <a class="forms-teaser-card" href="forms-gugudan.html"><strong>구구단 프린트</strong><span>빈칸 완성표·속도 연습·스티커표와 정답지예요.</span></a>
      <a class="forms-teaser-card" href="forms-dictation.html"><strong>받아쓰기 급수표</strong><span>초1~6 급수별 문장과 부모가 넣는 낱말까지 돼요.</span></a>
      <a class="forms-teaser-card" href="forms-hangul.html"><strong>한글 따라쓰기</strong><span>자음·모음과 내 이름 쓰기, 획순 안내예요.</span></a>
      <a class="forms-teaser-card" href="forms-math.html"><strong>연산 학습지</strong><span>문제 수·난이도·종류를 골라 새로 만들어요.</span></a>
      <a class="forms-teaser-card" href="forms-words.html"><strong>한자·영단어 연습지</strong><span>한자 8·7·6급과 주제별 영단어를 따라 써요.</span></a>
      <a class="forms-teaser-card" href="forms-book.html"><strong>독서록 양식</strong><span>그림 독서록부터 누적 책 목록표까지예요.</span></a>
      <a class="forms-teaser-card" href="forms-plan.html"><strong>생활·학습 계획표</strong><span>하루·주간·방학 계획을 한 장에 적어요.</span></a>
    </div>
  </div>
</section>'''
    body = hero + flow + browse + forms_teaser + criteria_cta + faq_section

    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": base + "#website", "name": site["name"], "url": base,
             "description": desc, "inLanguage": "ko-KR"},
            {"@type": "CollectionPage", "@id": base + "#webpage", "url": base, "name": title,
             "description": desc, "inLanguage": "ko-KR", "isPartOf": {"@id": base + "#website"},
             "about": {"@type": "Thing", "name": "유아·초등 위주(중등 일부 확장) 무료 핵심 콘텐츠 학습 사이트"},
             "mainEntity": item_list([(s["url"], s["name"]) for s in sites])},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "배움지도", "item": base}]},
            faq_ld(data["home_faqs"]),
        ],
    }
    return page_shell(data, "home", title, desc, canonical, graph, body, "home")


# ---------------------------------------------------------------------------
# Category pages
# ---------------------------------------------------------------------------
def build_category(data, cat):
    site = data["site"]
    base = site["base_url"]
    cats = data["categories"]
    cats_by_id = {c["id"]: c for c in cats}
    sites = data["sites"]
    page_url = base + cat["page"]
    cat_sites = [s for s in sites if cat["id"] in s["cats"]]
    n = len(cat_sites)
    open_n = len([s for s in cat_sites if s["login"] == "무가입 바로 열기"])
    noads_n = len([s for s in cat_sites if s["ads"] == "광고 없음"])
    yt_n = len([s for s in cat_sites if s["ads"].startswith("유튜브")])
    ads_n = n - noads_n - yt_n
    kr_n = len([s for s in cat_sites if s["region"] == "국내"])
    gl_n = n - kr_n
    title = fill_counts(cat["seo_title"], **cat_counts(data, cat["id"]))
    desc = fill_counts(cat["meta_description"], **cat_counts(data, cat["id"]))

    cat_nav = "".join(
        f'<a href="{c["page"]}"{" aria-current=\"page\"" if c["id"] == cat["id"] else ""}>{esc(c["name"])}</a>'
        for c in cats
    )

    intro_ps = "".join(f"<p>{esc(p)}</p>" for p in cat["intro"])
    guide_cards = "".join(
        f'<div class="guide-card"><span class="n">{i}</span><p>{esc(g)}</p></div>'
        for i, g in enumerate(cat["guide"], 1)
    )
    tip_cards = "".join(
        f'<article class="tip-card"><h3>{esc(t["title"])}</h3><p>{esc(t["body"])}</p></article>'
        for t in cat["tips"]
    )
    cards = "".join(card_html(s, cats_by_id) for s in cat_sites)

    extra = ""
    if cat["id"] == "ebs":
        rows = "".join(
            f'<tr><td><a href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(s["name"])}</a></td>'
            f'<td>{esc(", ".join(s["grades"]))}</td>'
            f'<td>{esc(s["desc"])}</td>'
            f'<td>{esc(s["login"])}</td>'
            f'<td>{esc(s["cost"])}</td></tr>'
            for s in cat_sites
        )
        extra += f'''<section class="content-section" id="free-first" aria-labelledby="freeFirstHeading">
  <div class="wrap">
    <div class="note-box free-first">
      <span class="kicker">부모님 안내</span>
      <h2 id="freeFirstHeading">결제 전 무료부터 확인하세요</h2>
      <p><b>지식채널e</b>·<b>위대한 수업</b>·<b>어린 철학자</b>·<b>EBS 초등</b> 같은 무료(또는 무료 로그인) 콘텐츠와 공식 유튜브 채널을 먼저 충분히 보고 나서, 유료 구독(<b>EBS Play+</b> 등 — 오디오어학당·다큐·애니키즈 등)이 정말 필요한지 결정하세요. 무료만으로도 초등 학습에는 충분한 경우가 많습니다.</p>
    </div>
  </div>
</section>'''
        extra += f'''<section class="content-section" id="ebs-compare" aria-labelledby="ebsCompareHeading">
  <div class="wrap">
    <div class="prose"><h2 id="ebsCompareHeading">EBS 서비스 한눈에 비교</h2>
    <p>학년, 무엇을 배우는지, 로그인이 필요한지, 요금은 어떤지 표로 먼저 비교해 보세요. 표의 서비스 이름을 누르면 해당 EBS 사이트가 새 창에서 열립니다.</p></div>
    <div class="table-wrap">
      <table class="compare-table">
        <thead><tr><th>서비스</th><th>학년</th><th>무엇을</th><th>로그인</th><th>요금</th></tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
  </div>
</section>'''

    related_cards = "".join(
        f'<a class="related-card" href="{cats_by_id[rid]["page"]}"><span>{esc(cats_by_id[rid]["name"])}<small>{esc(fill_counts(cats_by_id[rid]["lead"], **cat_counts(data, rid)))}</small></span>{icon("arrow-right")}</a>'
        for rid in cat["related"] if rid in cats_by_id
    )

    ads_pill = f'<span class="pill">{icon("info")} 일부 광고 {ads_n}곳</span>' if ads_n else ""
    yt_pill = f'<span class="pill">{icon("info")} 유튜브 채널 {yt_n}곳</span>' if yt_n else ""
    body = f'''<section class="page-hero">
  <div class="wrap">
    <nav aria-label="breadcrumb"><ol class="breadcrumb">
      <li><a href="index.html">홈</a></li><li class="sep" aria-hidden="true">/</li><li aria-current="page">{esc(cat["name"])}</li>
    </ol></nav>
    <span class="eyebrow"><span class="dot"></span>{esc(cat["name"])} · {n}곳 · {esc(site["last_verified"])} 확인</span>
    <h1>{esc(fill_counts(cat["h1"], **cat_counts(data, cat["id"])))}</h1>
    <p class="page-lead">{esc(fill_counts(cat["lead"], **cat_counts(data, cat["id"])))}</p>
    <div class="page-actions"><a class="btn btn-jump jump-btn" href="#browse" id="jumpToBrowse">{icon("arrow-down")} 바로 목록 보기</a></div>
    <div class="page-meta">
      <span class="pill">{icon("check")} 무가입 바로 열기 {open_n}곳</span>
      <span class="pill">{icon("shield")} 광고 없음 {noads_n}곳</span>
      {ads_pill}
      {yt_pill}
      <span class="pill">{icon("globe")} 국내 {kr_n}곳 · 해외 {gl_n}곳</span>
      <span class="pill">{icon("calendar")} 마지막 확인 {esc(site["last_verified"])}</span>
    </div>
    <nav class="cat-nav" aria-label="과목별 페이지">{cat_nav}</nav>
  </div>
</section>

<section class="content-section">
  <div class="wrap"><div class="prose">{intro_ps}</div></div>
</section>

{extra}

<section class="content-section" id="guide">
  <div class="wrap">
    <div class="prose"><h2>이 과목, 이렇게 고르세요</h2></div>
    <div class="guide-grid">{guide_cards}</div>
  </div>
</section>

<section class="content-section" id="tips">
  <div class="wrap">
    <div class="prose"><h2>부모님을 위한 15분 아이디어</h2></div>
    <div class="tips-grid">{tip_cards}</div>
  </div>
</section>

<section class="section" id="browse" aria-labelledby="browseHeading">
  <div class="wrap">
    <div class="section-head browse-head">
      <div>
        <span class="kicker">{esc(cat["name"])} 사이트 {n}곳</span>
        <h2 id="browseHeading">{esc(cat["name"])} 무료 사이트 둘러보기</h2>
        <p class="section-desc">검색어, 나이·학년, 지역(국내·해외), 유형, 무가입·광고 없음·공공·공식 여부를 함께 걸러 볼 수 있습니다. 카드의 [저장]을 누르면 '우리 아이 저장함'에 모여요.</p>
      </div>
    </div>
    {toolbar_html(False, cats, n, cat_sites, cat["search_placeholder"])}
    <p class="filter-note">사이트 이름을 누르면 새 창으로 열립니다. ※ 자체 웹사이트는 '광고 없음'과 '일부 광고'로, 유튜브 추천 채널은 '유튜브 · 일반 광고 가능'으로 따로 표시합니다. '광고 없음만' 필터는 광고 없는 자체 웹사이트만 보여 줍니다.</p>
    <div class="cards" id="categoryGrid">{cards}</div>
    {empty_state_html()}
  </div>
</section>

<section class="content-section" id="faq">
  <div class="wrap">
    <div class="prose"><h2>자주 묻는 질문</h2></div>
    {faq_html(cat["faqs"])}
  </div>
</section>

<section class="content-section" id="related">
  <div class="wrap">
    <div class="prose"><h2>다른 과목도 둘러보기</h2></div>
    <div class="related-grid">{related_cards}</div>
  </div>
</section>'''

    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "CollectionPage", "@id": page_url + "#webpage", "url": page_url, "name": title,
             "description": desc, "inLanguage": "ko-KR", "isPartOf": {"@id": base + "#website"},
             "mainEntity": item_list([(s["url"], s["name"]) for s in cat_sites])},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "배움지도", "item": base},
                {"@type": "ListItem", "position": 2, "name": cat["name"], "item": page_url}]},
            faq_ld(cat["faqs"]),
        ],
    }
    return page_shell(data, cat["id"], title, desc, page_url, graph, body, "category", cat["id"])


# ---------------------------------------------------------------------------
# Criteria page
# ---------------------------------------------------------------------------
def build_list(data):
    site = data["site"]
    base = site["base_url"]
    cats = data["categories"]
    cats_by_id = {c["id"]: c for c in cats}
    sites = data["sites"]
    cards = "".join(card_html(x, cats_by_id) for x in sites)
    body = f'''<section class="page-hero page-hero-compact">
  <div class="wrap">
    <nav aria-label="breadcrumb"><ol class="breadcrumb">
      <li><a href="index.html">홈</a></li><li class="sep" aria-hidden="true">/</li><li aria-current="page">전체 목록</li>
    </ol></nav>
    <h1>초등 무료 학습 사이트 목록 {len(sites)}곳</h1>
    <p class="page-lead">초등 무료 학습 사이트 {len(sites)}곳 전체 목록입니다. 유아·초등 위주(중등 일부 확장)까지 담았고, 아이 학습 자료를 먼저 보여 주고, 앱·행사·부모용은 뒤에 둡니다. 나이 → 과목 → 방식 순서로 고르고, 검색·학습 주제·조건으로 더 좁혀 보세요.</p>
  </div>
</section>
<section class="section" id="browse" aria-label="전체 목록">
  <div class="wrap">
    {toolbar_html(True, cats, len(sites), sites, site["search_placeholder"])}
    <p class="filter-note">사이트 이름을 누르면 새 창으로 열립니다. ※ 자체 웹사이트는 '광고 없음'과 '일부 광고'로, 유튜브 추천 채널은 '유튜브 · 일반 광고 가능'으로 따로 표시합니다. '광고 없음만' 필터는 광고 없는 자체 웹사이트만 보여 줍니다.</p>
    <div id="allSites"><div class="cards" id="allGrid">{cards}</div></div>
    {empty_state_html()}
  </div>
</section>'''
    title = f"초등 무료 학습 사이트 목록 {len(sites)}곳 | 배움지도"
    desc = f"초등 무료 학습 사이트 {len(sites)}곳 전체 목록. 나이·과목·방식·검색으로 골라 보세요."
    graph = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "@id": base + "list.html#collection", "name": title,
         "url": base + "list.html", "description": desc, "inLanguage": "ko-KR"},
        item_list([(x["url"], x["name"]) for x in sites]),
    ]}
    return page_shell(data, "list", title, desc, base + "list.html", graph, body, "list")


def build_criteria(data):
    site = data["site"]
    base = site["base_url"]
    total = len(data["sites"])
    ebs_n = len([s for s in data["sites"] if "ebs" in s["cats"]])
    open_n = len([s for s in data["sites"] if s["login"] == "무가입 바로 열기"])
    official_n = len([s for s in data["sites"] if s["official"]])
    noads_n = len([s for s in data["sites"] if s["ads"] == "광고 없음"])
    yt_n = len([s for s in data["sites"] if s["ads"].startswith("유튜브")])
    ads_n = total - noads_n - yt_n
    kr_n = len([s for s in data["sites"] if s["region"] == "국내"])
    gl_n = total - kr_n
    canonical = base + "criteria.html"
    title = "학습 사이트 선별 기준 — 무가입·광고 없음 | 배움지도"
    desc = site["criteria_meta"]

    crit_items = {
        "in": [
            ("무료 핵심 콘텐츠", "요금을 내지 않아도 핵심 학습 콘텐츠를 쓸 수 있는 곳. 무료와 유료가 섞여 있으면 카드에 '부분 유료'라고 표시합니다."),
            ("광고 여부를 정직하게 표시", f"배너 광고가 없는 공공·공식·비영리·교육 기관 웹사이트를 우선하되({noads_n}곳), 내용이 좋아 함께 넣은 웹사이트는 '일부 광고'({ads_n}곳) 배지로 정확히 표시합니다."),
            ("유튜브 채널은 따로 구분", f"추천 유튜브 채널({yt_n}곳)은 유튜브 플랫폼 특성상 일반 광고가 붙을 수 있어 '유튜브 · 일반 광고 가능' 배지로 웹사이트와 분리했습니다. '광고 없음만' 필터에서는 빠지고, 목록에서는 기본으로 함께 보여 주고, 원하면 '유튜브 숨기기'로 접을 수 있습니다. 재생목록 위주·부모 동반 시청 팁을 카드에 적었습니다."),
            ("공식·공공 중심", f"정부·공공기관, EBS, 공공 도서관·박물관, 비영리 교육단체와 NASA·ESA·BBC·PBS 같은 해외 공공·비영리 기관을 우선했습니다. ({official_n}곳)"),
            ("온라인에서 바로 쓰는 곳", "관람 예약·오시는 길 안내만 있는 박물관·과학관 누리집은 넣지 않고, 집에서 유물·영상·활동 자료를 직접 볼 수 있는 곳만 담았습니다."),
            ("앱·행사는 따로 표시", "앱으로만 쓰는 곳은 '앱', 신청·행사 일정이 중심인 곳은 '프로그램·행사', 학부모 포털처럼 부모가 쓰는 곳은 '부모용' 배지로 분리했습니다. 홈 추천 결과에서는 빼고, 필터의 '학습 자료만'을 켜면 목록에서도 빠집니다."),
            ("나이·학년 연결", "유아 만 3~4세, 유아 만 5~7세, 초1~2, 초3~4, 초5~6, 중등 확장 태그로 아이 나이에 맞는 곳을 고를 수 있게 했습니다."),
            ("무가입 바로 열기 우선", f"로그인 없이 핵심 콘텐츠를 볼 수 있는 곳을 우선했고, {open_n}곳이 해당합니다. 로그인이 필요한 곳은 이유를 배지로 밝힙니다."),
            ("국내·해외 구분", f"운영 주체가 국내 기관이면 '국내'({kr_n}곳), 해외 기관·단체이면 '해외'({gl_n}곳) 배지를 붙여 첫 화면과 과목 페이지의 지역 필터로 고를 수 있게 했습니다."),
            ("직접 쓴 설명과 팁", "사이트 소개와 활용 팁은 원문을 복사하지 않고 직접 썼습니다. 로고·스크린샷은 사용하지 않았습니다."),
        ],
        "out": [
            "결제나 상담을 유도하는 상업 학습지·학원 홍보 사이트",
            "광고 배너·팝업이 많거나 도박성·성인 광고가 섞인 곳",
            "회원가입·앱 설치 없이는 아무것도 볼 수 없는 곳",
            "현장 관람·예약 안내만 있고 온라인에서 할 수 있는 콘텐츠가 없는 박물관·과학관·공연장 누리집",
            "유아·초등 위주 범위(중등 일부 확장)와 거리가 먼 사이트",
            "공식성·안정성이 낮은 개인 블로그·링크 모음",
            "서비스가 종료되었거나 접속되지 않는 주소 (예: e학습터는 2026년 2월 서비스 종료를 확인해 제외)",
        ],
    }
    in_cards = "".join(
        f'<div class="criteria-card"><h3>{icon("check")}{esc(t)}</h3><p>{esc(b)}</p></div>' for t, b in crit_items["in"]
    )
    out_list = "".join(f"<li>{esc(t)}</li>" for t in crit_items["out"])

    body = f'''<section class="page-hero">
  <div class="wrap">
    <nav aria-label="breadcrumb"><ol class="breadcrumb">
      <li><a href="index.html">홈</a></li><li class="sep" aria-hidden="true">/</li><li aria-current="page">선별·확인 기준</li>
    </ol></nav>
    <span class="eyebrow"><span class="dot"></span>투명한 선별 기준 · {esc(site["last_verified"])} 확인</span>
    <h1>학습 사이트 선별 기준 — 무가입·광고 없음</h1>
    <p class="page-lead">무가입·광고 없음 여부를 기준으로 학습 사이트를 선별합니다. 어떤 사이트를 왜 넣었고, 어떤 곳은 넣지 않았는지 투명하게 공개합니다. 배지의 뜻과 링크를 점검하는 방법도 함께 안내합니다.</p>
    <div class="page-meta">
      <span class="pill">{icon("check")} 수록 {total}곳 (EBS {ebs_n}곳 · 국내 {kr_n} · 해외 {gl_n} · 유튜브 {yt_n}곳)</span>
      <span class="pill">{icon("calendar")} 마지막 확인 {esc(site["last_verified"])}</span>
      <span class="pill">{icon("shield")} 광고·제휴 없음</span>
    </div>
  </div>
</section>

<section class="content-section" id="include">
  <div class="wrap">
    <div class="prose">
      <h2>1. 어떤 사이트를 넣나요?</h2>
      <p>부모님이 아이 학습 사이트를 고를 때 가장 먼저 확인하고 싶은 것은 '정말 무료인지, 가입해야 하는지, 광고가 있는지'입니다. 배움지도는 이 세 가지를 페이지에서 직접 확인한 뒤, 아래 기준에 맞는 곳만 담았습니다.</p>
    </div>
    <div class="criteria-grid">{in_cards}</div>
  </div>
</section>

<section class="content-section" id="exclude">
  <div class="wrap">
    <div class="prose"><h2>2. 어떤 사이트는 넣지 않았나요?</h2>
    <p>목록의 양을 늘리기보다, 부모님이 안심하고 아이에게 열어 줄 수 있는 곳만 남기려고 다음 유형은 제외했습니다.</p></div>
    <div class="note-box"><ul style="margin:0;padding-left:20px;color:var(--ink-soft);font-size:14.5px;display:grid;gap:6px">{out_list}</ul></div>
  </div>
</section>

<section class="content-section" id="badges">
  <div class="wrap">
    <div class="prose">
      <h2>3. 배지 읽는 법</h2>
      <p>모든 카드에는 같은 순서로 배지가 붙습니다. 배지의 뜻은 아래와 같습니다.</p>
    </div>
    <div class="table-wrap" style="margin-bottom:14px">
      <table class="legend-table" style="min-width:640px">
        <thead><tr><th>배지</th><th>뜻</th><th>확인 방법</th></tr></thead>
        <tbody>
          <tr><td><span class="badge b-region b-region-kr">국내</span></td><td>운영 주체가 국내 기관·단체인 사이트</td><td>운영 주체·도메인 확인</td></tr>
          <tr><td><span class="badge b-region b-region-global">해외(영어)</span></td><td>운영 주체가 해외 기관·단체인 사이트 (대부분 영어)</td><td>운영 주체·도메인 확인</td></tr>
          <tr><td><span class="badge b-free">무료</span></td><td>핵심 학습 콘텐츠를 요금 없이 이용할 수 있음</td><td>페이지의 요금·결제 안내 확인</td></tr>
          <tr><td><span class="badge b-paid">부분 유료</span></td><td>무료 콘텐츠와 유료 강좌·회원이 섞여 있음</td><td>결제 전에 무료 범위 확인</td></tr>
          <tr><td><span class="badge b-open">무가입 바로 열기</span></td><td>로그인 없이 핵심 콘텐츠를 볼 수 있음</td><td>로그아웃 상태에서 페이지 열람 확인</td></tr>
          <tr><td><span class="badge b-some">일부 로그인</span></td><td>강좌 수강·진도 저장·예약 같은 일부 기능만 계정 필요</td><td>로그인 안내 문구 확인</td></tr>
          <tr><td><span class="badge b-needed">무료 가입 필요</span></td><td>시작부터 무료 계정이 필요함</td><td>로그인 페이지·회원가입 안내 확인</td></tr>
          <tr><td><span class="badge b-noads">광고 없음</span></td><td>배너·검색 광고 등 제3자 광고가 없음</td><td>페이지의 광고 스크립트·배너 확인</td></tr>
          <tr><td><span class="badge b-adssome">일부 광고</span></td><td>내용은 유용하지만 화면에 광고 배너가 일부 있음</td><td>브라우저로 열어 광고 네트워크 요청 확인</td></tr>
          <tr><td><span class="badge b-youtube">유튜브 · 일반 광고 가능</span></td><td>추천 유튜브 채널 — 유튜브 플랫폼의 일반 광고가 붙을 수 있음 ('광고 없음' 필터에서 제외)</td><td>유튜브 페이지·채널 주소 확인, 부모 동반 시청 권장</td></tr>
          <tr><td><span class="badge b-korean">한국어 지원 · 쉬운 영어 · 부모 도움 권장</span></td><td>해외 사이트는 카드에 모두 표시 — 한국어 지원·쉬운 영어·부모 도움 권장 중 확인된 것, 나머지는 '해외(영어)'</td><td>한국어 화면·짧은 영어 문장·부모 동반 안내 확인</td></tr>
          <tr><td><span class="badge b-kind">앱 / 프로그램·행사 / 부모용</span></td><td>앱 설치가 필요하거나 신청·행사 일정이 중심인 곳 (홈 추천에서 제외)</td><td>앱 스토어·신청 안내 확인</td></tr>
          <tr><td><span class="badge b-official">공식·공공</span></td><td>정부·공공기관·학교·EBS·공영방송·비영리 기관의 공식 사이트</td><td>기관·운영 주체 확인</td></tr>
          <tr><td><span class="badge b-date">마지막 확인: {esc(site["last_verified"])}</span></td><td>그 날짜에 링크와 배지 내용을 실제로 확인함</td><td>확인 기록 + 매주 점검</td></tr>
        </tbody>
      </table>
    </div>
    <p style="font-size:13px;color:var(--muted);margin:0 0 10px">※ '일부 로그인'은 둘러보기·영상 시청은 로그인 없이 되지만, 강좌 수강·학습 기록·예약 등에 계정이 필요하다는 뜻입니다. 카드 설명과 활용 팁에 어디에서 로그인이 필요한지 적었습니다.</p>
    <div class="note-box" style="margin-top:4px">
      <p style="margin:0 0 6px;font-size:14px;color:var(--ink-soft)"><b>웹사이트(광고 없음)와 추천 유튜브 채널의 차이</b></p>
      <ul style="margin:0;padding-left:20px;color:var(--ink-soft);font-size:14px;display:grid;gap:5px">
        <li><b>자체 웹사이트 ({noads_n}곳 광고 없음 · {ads_n}곳 일부 광고)</b>: 페이지에서 직접 광고 스크립트·배너 유무를 확인했습니다.</li>
        <li><b>추천 유튜브 채널 ({yt_n}곳)</b>: 영상 내용은 유용하지만 유튜브 플랫폼이 영상 앞뒤·중간에 일반 광고를 넣을 수 있어 '광고 없음'으로 표기하지 않았습니다. '<b>광고 없음만</b>' 필터를 켜면 유튜브 채널은 자동으로 빠집니다.</li>
        <li>유튜브는 광고·알고리즘 추천·쇼츠·댓글이 이어질 수 있고 정책도 달라질 수 있어, 아이에게 보여 주기 전에 <b>부모가 먼저 확인</b>하고 재생목록 위주로 함께 보시길 권합니다.</li>
        <li><b>제한 시청 설정 팁</b>: 유튜브 프로필 → 설정 → 일반 → '제한 모드'를 켜고(기기·계정마다 따로 설정), 자동재생을 끈 뒤 카드의 채널·재생목록 링크로 바로 여세요. 제한 모드가 모든 영상을 걸러 주는 것은 아니니 부모 동반이 기본입니다.</li>
      </ul>
    </div>
  </div>
</section>

<section class="content-section" id="score">
  <div class="wrap">
    <div class="prose">
      <h2>4. 나이·과목·방식 결과는 어떤 순서로 나오나요?</h2>
      <p>나이·과목·방식에 맞는 곳을 모두 보여 주되, 먼저 9곳만 펼치고 상위 3곳은 "먼저 열어 볼 곳"으로 표시합니다. 나머지는 더 보기로 엽니다. 방식은 아이 난이도가 아니라 사이트가 제공하는 방식 기준입니다(처음=영상·놀이, 보통=강좌·퀴즈, 심화=읽을거리·자료). 순서는 아래 점수가 높은 순서입니다.</p>
    </div>
    <div class="table-wrap" style="margin-bottom:14px">
      <table class="legend-table" style="min-width:640px">
        <thead><tr><th>항목</th><th>점수</th></tr></thead>
        <tbody>
          <tr><td>가입 조건</td><td>무가입 바로 열기 +3 · 일부 로그인 +1 · 무료 가입 필요 0</td></tr>
          <tr><td>광고</td><td>광고 없음 +3 · 일부 광고 +1 · 유튜브 채널 −3 (후보에는 남지만 뒤로 밀림)</td></tr>
          <tr><td>공식·공공</td><td>공식·공공이면 +3</td></tr>
          <tr><td>지역</td><td>국내면 +2 (해외는 0)</td></tr>
          <tr><td>요금</td><td>무료가 아니면(부분 유료 등) −2</td></tr>
          <tr><td>나이 적합도</td><td>대상 나이 범위가 좁을수록 최대 +3 (중등 확장 태그는 세지 않음)</td></tr>
          <tr><td>형식 다양성</td><td>영상·퀴즈·읽을거리·체험 중 갖춘 형식 수 × 0.1 (최대 +0.3)</td></tr>
          <tr><td>수동 조정</td><td>기본 점수만으로 부모 눈에 어긋나는 곳은 아래 공개표의 사이트만 올리거나 내립니다. 표에 없는 사이트는 수동 조정이 없습니다.</td></tr>
          <tr><td>동점 처리</td><td>점수가 같으면 데이터에 먼저 실린 순서대로 둡니다. 인기순이 아닙니다.</td></tr>
        </tbody>
      </table>
    </div>
    <h3 style="margin:18px 0 8px;color:var(--forest)">수동 조정이 있는 곳 전부 공개합니다</h3>
    <p style="font-size:14px;color:var(--ink-soft);margin:0 0 10px">아래 표가 수동 조정의 전부입니다. 기본 점수에 조정 점수를 더한 최종 점수로 줄을 세우고, 최종 순위는 홈에서 그 나이·과목(방식 전체)을 골랐을 때의 자리입니다. 방식을 고르면 그 방식 안에서 다시 줄을 세웁니다.</p>
    <div class="table-wrap" style="margin-bottom:14px">
      <table class="legend-table" style="min-width:760px">
        <thead><tr><th>적용 맥락</th><th>사이트</th><th>기본 점수</th><th>수동 조정</th><th>조정 이유</th><th>최종 점수·순위</th></tr></thead>
        <tbody>{manual_adjustment_rows(data)}</tbody>
      </table>
    </div>
    <p style="font-size:13px;color:var(--muted);margin:0">점수는 고르기 쉽게 줄 세운 기준일 뿐, 아이에게 맞는지는 카드 설명과 활용 팁을 보고 부모가 마지막으로 정해 주세요.</p>
  </div>
</section>

<section class="content-section" id="check">
  <div class="wrap">
    <div class="prose">
      <h2>5. 어떻게 확인했나요?</h2>
      <p>{esc(site["last_verified"])} 기준으로 {total}개 사이트 주소를 하나씩 실제로 접속해 확인했습니다. 일부 해외 사이트는 자동 요청을 차단해 브라우저(Playwright)로 직접 열어 제목·본문·광고 요청을 확인했습니다.</p>
    </div>
    <ol class="steps-list">
      <li><span class="n">1</span><span><b>후보 고르기</b><span>학부모·교사가 자주 찾는 공공·공식 사이트와 무료 교육 서비스를 먼저 모았습니다.</span></span></li>
      <li><span class="n">2</span><span><b>실제 접속 확인</b><span>모든 주소를 HTTP로 열어 응답 코드와 최종 도착 주소를 확인하고, 깨진 링크·종료된 서비스·불안정한 주소는 뺐습니다.</span></span></li>
      <li><span class="n">3</span><span><b>페이지 내용 확인</b><span>로그인 필요 여부, 요금 안내, 광고 스크립트 유무를 페이지에서 직접 확인해 배지에 반영했습니다. 동적 페이지는 브라우저로 열어 확인했습니다.</span></span></li>
      <li><span class="n">4</span><span><b>설명·팁 직접 작성</b><span>소개문과 '부모님 활용 팁'은 어느 사이트에서도 복사하지 않고 직접 썼으며, 로고·스크린샷 없이 직접 만든 아이콘만 사용합니다.</span></span></li>
      <li><span class="n">5</span><span><b>점검 주기 분리</b><span>자동 점검은 매주 링크 응답만 확인합니다. 요금·광고·로그인 정책은 자동 점검으로 알 수 없어, 제보가 있거나 확인일이 오래됐을 때 사람이 다시 확인합니다.</span></span></li>
    </ol>
  </div>
</section>

<section class="content-section" id="automation">
  <div class="wrap">
    <div class="prose">
      <h2>6. 점검 주기 — 자동과 수동을 나눕니다</h2>
      <p><b>자동 링크 점검(매주)</b>은 주소가 열리는지(응답 코드·최종 도착 주소)만 확인합니다. 무료 범위·광고·로그인 정책까지 매주 자동으로 검증하는 것은 아닙니다.<br>
      <b>수동 재확인</b>은 요금·광고·로그인 표시를 사람이 페이지에서 다시 보는 일로, 정보 제보가 들어오거나 마지막 확인일이 120일을 넘으면 우선합니다. 표시가 실제와 다르면 카드의 제보 링크로 알려 주세요.</p>
    </div>
    <div class="note-box">
      
      
      <ul style="margin:0;padding-left:20px;color:var(--ink-soft);font-size:14.5px;display:grid;gap:6px">
        <li><b>정상</b>: 200~399 응답(리다이렉트 포함)</li>
        <li><b>수동 확인 필요(봇 차단)</b>: 401·403 — 사이트가 자동 점검을 막은 경우로, 깨진 링크로 단정하지 않고 사람이 브라우저로 열어 확인합니다.</li>
        <li><b>일시 오류</b>: 408·429·502·503·504 — 서버가 잠시 응답하지 못한 경우로, 다음 점검에서 다시 확인하고 깨진 링크와 구분합니다.</li>
        <li><b>깨진 링크</b>: 404·410·그 밖의 4xx·DNS 실패·시간 초과 — 재시도 후에도 실패하면 워크플로를 실패 처리해 알립니다.</li>
        <li><b>오래된 확인일</b>: 마지막 확인일이 120일을 넘으면 '갱신 필요' 경고를 남깁니다.</li>
        <li>결과는 Actions 작업 요약과 <code>link-check-report</code> artifact(Markdown)로 남습니다. 보고서에는 <b>자동 점검 실행일</b>과 카드 배지의 <b>사람 확인일</b>을 따로 적어, 자동 응답 확인을 내용 확인으로 오해하지 않게 합니다.</li>
      </ul>
    </div>
  </div>
</section>

<section class="content-section" id="contact">
  <div class="wrap">
    <div class="prose">
      <h2>7. 정정 요청과 책임 고지</h2>
      <p>잘못된 정보나 깨진 링크, 새로 추천할 사이트가 있다면 <a href="{esc(site["repo_url"])}/issues" target="_blank" rel="noopener noreferrer">GitHub 저장소의 Issues</a>로 알려 주세요. 확인 후 다음 갱신에 반영합니다.</p>
      <p>GitHub 계정이 없어도 카드 아래 '정보가 바뀌었어요 (제보)' 링크를 열면 제목이 채워진 양식이 나옵니다. 아래 제보 양식을 복사해 붙여넣으면 됩니다. 아이 이름·학교 같은 개인정보는 적지 마세요.</p>
      <p><button type="button" class="btn btn-ghost" id="copyFeedbackTemplate">제보 양식 복사</button></p>
      <pre class="feedback-template" id="feedbackTemplate">사이트 이름:
바뀐 내용 (링크·요금·가입·광고 중 무엇이 어떻게 바뀌었나요):
확인한 날짜:
추천하는 새 사이트가 있다면 주소와 무료 범위:</pre>
      <h3>운영 원칙</h3>
      <ul>
        <li>배움지도는 어떤 학습 사이트와도 제휴·광고·후원 관계가 없습니다. 수록 사이트로 이동해도 배움지도가 수수료를 받지 않습니다.</li>
        <li>'우리 아이 저장함'은 서버가 아니라 지금 쓰는 브라우저의 저장소(localStorage)에만 보관되며, 어디에도 전송되지 않습니다. 다만 공유 링크를 복사하면 저장한 사이트 목록이 주소(URL)에 담기므로, 보내기 전에 목록을 확인하고 아이 이름·학교 같은 개인정보는 저장함에 적지 마세요.</li>
        <li>외부 사이트의 내용·요금·로그인 정책은 예고 없이 바뀔 수 있습니다. 카드의 마지막 확인일을 참고하고, 결제·가입 전에는 해당 사이트에서 한 번 더 확인해 주세요.</li>
        <li>외부 서비스의 광고·추천·댓글·결제 안내는 확인 뒤에도 달라질 수 있습니다. 처음 여는 사이트와 유튜브 채널은 부모가 먼저 확인하고, 저학년은 함께, 모든 사이트는 이용 시간을 정해 두고 쓰게 해 주세요.</li>
      </ul>
      <h3>라이선스</h3>
      <ul>
        <li>사이트 코드(HTML·CSS·JS·빌드 도구)는 MIT 라이선스로 자유롭게 쓸 수 있습니다. 저장소 루트의 <a href="{esc(site["repo_url"])}/blob/main/LICENSE" target="_blank" rel="noopener noreferrer">LICENSE</a> 파일을 확인하세요.</li>
        <li>사이트 소개·활용 팁·과목별 안내 글은 배움지도가 직접 쓴 편집 내용이며, 인용할 때는 출처(배움지도, 저장소 주소)를 표기해 주세요. 각 외부 사이트의 이름·내용에 대한 권리는 해당 기관에 있습니다.</li>
      </ul>
    </div>
  </div>
</section>

<section class="content-section" id="log">
  <div class="wrap">
    <div class="prose"><h2>업데이트 기록</h2></div>
    <div class="table-wrap" style="max-width:780px">
      <table class="log-table">
        <thead><tr><th>날짜</th><th>내용</th></tr></thead>
        <tbody>
          <tr><td>{esc(site["last_verified"])}</td><td>v2.1 추가 — EBS 무료 프로그램(어린 철학자·초등 스토리 한국사·위대한 수업)과 공식 채널, 국내외 추천 유튜브 채널을 '유튜브 · 일반 광고 가능' 배지로 추가. 수록 {total}곳(국내 {kr_n}·해외 {gl_n} / 웹사이트 {total - yt_n}곳·유튜브 {yt_n}곳), '결제 전 무료부터 확인하세요' 안내 추가</td></tr>
          <tr><td>{esc(site["last_verified"])}</td><td>v2 개편 — 이용자 검토 23개 반영. 국내·해외 배지와 지역 필터 추가, 첫 화면에 학년 빠른 선택 배치·EBS 전용관 섹션을 아래로 이동, 저장함 빈 상태 안내·드로어 키보드 접근성(inert)·필터 URL 공유·빈 필터 칩 숨김·페이지별 검색 예시·'바로 목록 보기'·카드 44px 열기 버튼 추가, 현장 방문 안내만 있는 곳 정리, 매주 월요일 점검 워크플로 준비(docs/check-links.workflow.yml), MIT 라이선스 추가</td></tr>
          <tr><td>2026-12-26</td><td>최초 공개 — 57곳 검증(EBS 8곳 포함), 전 페이지 링크·배지 확인</td></tr>
        </tbody>
      </table>
    </div>
  </div>
</section>'''

    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "@id": canonical + "#webpage", "url": canonical, "name": title,
             "description": desc, "inLanguage": "ko-KR", "isPartOf": {"@id": base + "#website"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "배움지도", "item": base},
                {"@type": "ListItem", "position": 2, "name": "선별·확인 기준", "item": canonical}]},
        ],
    }
    return page_shell(data, "criteria", title, desc, canonical, graph, body, "criteria")


# ---------------------------------------------------------------------------
# 인쇄 양식 페이지 (받아쓰기·연산·한자/영단어·독서록·계획표)
# 문제 생성과 인쇄는 assets/forms.js가 브라우저에서 처리한다.
# ---------------------------------------------------------------------------
def _sheet_head(title_id: str) -> str:
    return (f'<div class="sheet-head"><h3 id="{title_id}"></h3>'
            '<div class="sheet-meta"><span>이름 <span class="sheet-name"></span></span>'
            '<span>날짜 <span class="sheet-date"></span></span></div></div>')


_SHEET_FOOT = ('<div class="sheet-foot"><span>배움지도 인쇄 양식</span>'
               '<span>baeumjido.com</span></div>')


FORM_FAQS = [
    {"q": "인쇄 양식은 무료인가요? 가입이 필요한가요?",
     "a": "가입 없이 무료입니다. 양식은 브라우저에서 만들어지고, 이름과 설정은 이 기기의 브라우저에만 저장되어 서버로 전송되지 않습니다."},
    {"q": "PDF로 저장하려면 어떻게 하나요?",
     "a": "양식의 인쇄·PDF 저장 버튼을 누른 뒤 인쇄 창에서 대상을 PDF로 저장으로 바꾸면 됩니다. 그 양식 한 장만 인쇄됩니다."},
    {"q": "받아쓰기 문장을 학교 급수에 맞게 바꿀 수 있나요?",
     "a": "받아쓰기 양식에서 부모가 직접 낱말·문장 10개를 넣을 수 있습니다. 학년·급수별 기본 문장과 학교 받아쓰기 모의 문항도 함께 제공합니다."},
    {"q": "연산 학습지 정답지는 어디 있나요?",
     "a": "연산 학습지와 구구단 양식에서 정답지 함께 인쇄를 켜면 양식 아래에 정답이 함께 나옵니다."},
    {"q": "고른 학년·급수 설정을 다른 사람과 공유할 수 있나요?",
     "a": "각 양식의 공유·링크 복사 버튼을 누르면 학년·급수·종류 설정이 주소에 담긴 링크가 복사됩니다. 이름은 링크에 담기지 않습니다."},
]


def _form_section(sid, kicker, heading, desc, controls, sheet_id, title_id, body_html, guide=""):
    guide_html = (f'<details class="parent-guide"><summary>부모 가이드</summary><div>{guide}</div></details>'
                  if guide else "")
    return f'''<section class="form-section" id="{sid}" aria-labelledby="{sid}Heading">
  <div class="wrap">
    <div class="form-section-head"><span class="kicker">{kicker}</span>
      <h2 id="{sid}Heading">{heading}</h2>
      <p>{desc}</p>{guide_html}</div>
    <div class="form-controls">{controls}
      <button class="btn btn-ghost btn-sm" type="button" data-share-form="{sid}">공유 · 링크 복사</button>
      <button class="btn btn-sm" type="button" data-print-sheet="{sid}">인쇄 · PDF 저장</button>
    </div>
    <div class="form-sheet" id="{sheet_id}">{_sheet_head(title_id)}{body_html}{_SHEET_FOOT}</div>
  </div>
</section>'''


def build_forms(data):
    base = data["site"]["base_url"]
    title = "초등 무료 인쇄 양식 모음 — 구구단·받아쓰기 | 배움지도"
    desc = "구구단·받아쓰기·한글·연산·독서록·계획표를 브라우저에서 만들어 인쇄하는 무료 양식 모음입니다."
    canonical = base + "forms.html"
    nav = "".join(f'<a href="#{sid}">{esc(name)}</a>' for sid, name, _d, _seo in FORM_SECTIONS)

    hero = f'''<section class="forms-hero">
  <div class="wrap">
    <span class="kicker">인쇄 양식</span>
    <h1>초등 무료 인쇄 양식 모음</h1>
    <p class="section-desc">구구단·받아쓰기·한글·연산·독서록·계획표를 무료로 인쇄하는 양식 모음입니다. 학년과 급수를 고르면 양식이 그 자리에서 만들어져요. 문제는 배움지도에서 직접 만들었고, 이름은 이 브라우저에만 머물러 서버로 전송되지 않아요. 고른 설정은 이 브라우저에 저장되고, 공유 링크에는 학년·급수 설정만 담깁니다.</p>
    <ol class="print-steps" aria-label="인쇄와 PDF 저장 방법">
      <li><b>1</b> 양식과 학년을 고르세요.</li>
      <li><b>2</b> 인쇄 · PDF 저장 버튼을 누르세요.</li>
      <li><b>3</b> 인쇄 창에서 프린터를 고르거나 대상을 PDF로 저장으로 바꾸세요.</li>
    </ol>
    <div class="forms-namebar">
      <label>이름 <input id="formName" type="text" autocomplete="off" placeholder="양식에 넣을 이름"></label>
      <label>날짜 <input id="formDate" type="text" autocomplete="off"></label>
      <button class="chip toggle-chip" type="button" id="inkSaveToggle" aria-pressed="false">잉크 절약 모드</button>
      <button class="btn btn-ghost btn-sm" type="button" data-share-form="forms">양식 모음 공유 · 링크 복사</button>
    </div>
    <nav class="forms-nav" aria-label="양식 바로가기">{nav}</nav>
  </div>
</section>'''

    sets = _form_section(
        "sets", "학년 세트", "학년별 양식 세트",
        "학년을 고르면 그 학년에 맞는 양식 묶음이 아래에 모입니다. 세트 인쇄를 누르면 묶음 전체가 차례로 인쇄돼요.",
        '''<span class="control-label">세트</span><span class="chip-group" id="setGradeChips" role="group" aria-label="학년 세트"></span>
      <button class="btn btn-ghost btn-sm" type="button" id="setRefreshBtn">세트 다시 모으기</button>''',
        "setSheet", "setSheetTitle", '<div id="setSheetBody"></div>',
        "<p>하루 10분 루틴은 짧게 자주가 핵심이에요. 받아쓰기나 연산 한 장, 읽기 한 장이면 충분하고, 다 못 해도 다음 날 이어서 하면 됩니다.</p>")

    gugudan = _form_section(
        "gugudan", "구구단", "구구단 프린트 — 빈칸 완성표·속도 연습·스티커표",
        "빈칸 완성표로 외우고, 단표로 확인하고, 30문제 속도 연습으로 익숙해지세요. 외운 단은 스티커표에 색칠해요.",
        '''<span class="chip-group" id="guguKindChips" role="group" aria-label="구구단 양식 종류"></span>
      <span class="control-label">단</span><span class="chip-group" id="guguDanChips" role="group" aria-label="구구단 단 선택"></span>
      <button class="btn btn-ghost btn-sm" type="button" id="guguNewBtn">새 문제 만들기</button>
      <button class="chip toggle-chip" type="button" id="guguAnswerToggle" aria-pressed="false">정답지 함께 인쇄</button>''',
        "guguSheet", "guguSheetTitle",
        '<div id="guguSheetBody"></div><div class="answer-key" id="guguAnswerKey"></div>',
        "<p>암기 순서는 2·5·3·6·4·7·8·9단이 무난해요. 한 단을 외우면 거꾸로 묻기(12는 몇 단?)와 섞어 묻기를 번갈아 해 보세요. 속도 연습은 틀린 문제만 다시 풀면 됩니다.</p>")

    dictation = _form_section(
        "dictation", "받아쓰기", "받아쓰기 급수표 — 초1~6 급수별 연습지",
        "학년과 급수를 고르세요. 불러줄 문장을 부모님이 읽어 주면 아이가 빈줄에 받아 써요. 학교 급수 낱말을 직접 넣거나 모의 문항으로 연습할 수도 있어요.",
        '''<span class="control-label">학년</span><span class="chip-group" id="dictGradeChips" role="group" aria-label="받아쓰기 학년"></span>
      <span class="control-label">급수</span><span class="chip-group" id="dictLevelChips" role="group" aria-label="받아쓰기 급수"></span>
      <span class="chip-group" id="dictModeChips" role="group" aria-label="받아쓰기 방식"></span>
      <button class="chip toggle-chip" type="button" id="dictTraceToggle" aria-pressed="false">연한 글씨로 따라 쓰기</button>
      <button class="chip toggle-chip" type="button" id="dictReadToggle" aria-pressed="true">불러줄 문장 보기</button>
      <span class="dict-custom" id="dictCustomBox" hidden>
        <label for="dictCustomInput">직접 넣을 낱말·문장 10개 (줄마다 하나)</label>
        <textarea id="dictCustomInput" rows="5" placeholder="예: 학교에 가요."></textarea>
        <button class="btn btn-ghost btn-sm" type="button" id="dictCustomApply">이 문장으로 만들기</button>
      </span>''',
        "dictSheet", "dictSheetTitle",
        '<div class="dict-preview" id="dictPreview"></div><div id="dictSheetBody"></div>',
        "<p>지도 순서는 낱말 미리보기로 먼저 읽고, 불러줄 문장을 천천히 두 번 읽어 준 뒤, 틀린 낱말만 골라 다시 쓰는 순서가 좋아요. 한 번에 다 맞히는 것보다 틀린 받침을 스스로 찾는 연습이 중요합니다.</p>")
    # 불러줄 문장 상자는 인쇄되지 않으므로 양식 밖에 둔다
    dictation = dictation.replace(
        '    <div class="form-sheet" id="dictSheet">',
        '    <div class="dict-read-box" id="dictReadBox"><h3>불러줄 문장 (인쇄되지 않아요)</h3><ol id="dictReadList"></ol></div>\n'
        '    <div class="form-sheet" id="dictSheet">')

    hangul = _form_section(
        "hangul", "한글 기초", "한글 따라쓰기 — 자음·모음·이름 쓰기",
        "자음 14자와 모음 10자를 따라 쓰고, 자기 이름을 넣어 써 보세요. 획순 방향 안내도 함께 나와요.",
        '''<span class="chip-group" id="hangulKindChips" role="group" aria-label="한글 양식 종류"></span>''',
        "hangulSheet", "hangulSheetTitle", '<div id="hangulSheetBody"></div>',
        "<p>획순은 위에서 아래로, 왼쪽에서 오른쪽으로가 기본이에요. 연필을 바르게 잡고 큰 칸에 천천히 쓰는 것부터 시작하세요.</p>")

    math = _form_section(
        "math", "연산", "연산 학습지 — 학년·종류·난이도별 문제",
        "학년, 문제 수, 난이도와 연산 종류를 고르면 문제가 새로 만들어져요. 세로셈 칸으로도 뽑을 수 있고 정답지도 붙어요.",
        '''<span class="control-label">학년</span><span class="chip-group" id="mathGradeChips" role="group" aria-label="연산 학년"></span>
      <span class="control-label">문제 수</span><span class="chip-group" id="mathCountChips" role="group" aria-label="문제 수"></span>
      <span class="control-label">난이도</span><span class="chip-group" id="mathLevelChips" role="group" aria-label="난이도"></span>
      <span class="control-label">종류</span><span class="chip-group" id="mathTypeChips" role="group" aria-label="연산 종류"></span>
      <span class="control-label">모양</span><span class="chip-group" id="mathLayoutChips" role="group" aria-label="문제 모양"></span>
      <button class="btn btn-ghost btn-sm" type="button" id="mathNewBtn">새 문제 만들기</button>
      <button class="chip toggle-chip" type="button" id="mathAnswerToggle" aria-pressed="false">정답지 함께 인쇄</button>''',
        "mathSheet", "mathSheetTitle",
        '<div class="math-grid" id="mathSheetBody"></div><div class="answer-key" id="mathAnswerKey"></div>',
        "<p>저학년 데일리 연습은 10문제부터가 적당해요. 자주 하는 실수는 받아올림·받아내림을 건너뛰는 것이니, 틀린 문제는 세로셈으로 다시 풀어 보게 하세요.</p>")

    words = _form_section(
        "words", "한자 · 영단어", "한자 급수·영단어 연습지",
        "한자는 급수별 기초 한자 12자를 골라 따라 쓰는 칸과 함께 나와요. 영단어는 주제를 고르고, 뜻만 보고 단어를 쓰는 연습도 할 수 있습니다.",
        '''<span class="chip-group" id="wordKindChips" role="group" aria-label="한자 또는 영단어"></span>
      <span id="hanjaControls"><span class="control-label">급수</span> <span class="chip-group" id="hanjaLevelChips" role="group" aria-label="한자 급수"></span></span>
      <span id="engControls" hidden><span class="control-label">주제</span> <span class="chip-group" id="engTopicChips" role="group" aria-label="영단어 주제"></span></span>
      <button class="chip toggle-chip" type="button" id="wordRandomToggle" aria-pressed="false">무작위로 섞기</button>
      <button class="chip toggle-chip" type="button" id="wordHideToggle" aria-pressed="false">영단어 가리고 쓰기</button>
      <button class="btn btn-ghost btn-sm" type="button" id="wordNewBtn">새로 뽑기</button>''',
        "wordSheet", "wordSheetTitle", '<div id="wordSheetBody"></div>')

    book = _form_section(
        "book", "독서록", "독서록 양식 — 그림 독서록부터 누적 목록표까지",
        "저학년은 그림과 한 줄, 고학년은 줄거리와 느낀 점, 누적 목록표는 읽은 책을 한 장에 쌓는 양식이에요. 빈칸을 눌러 화면에서 바로 적고 인쇄해도 됩니다.",
        '''<span class="chip-group" id="bookKindChips" role="group" aria-label="독서록 종류"></span>''',
        "bookSheet", "bookSheetTitle", '<div id="bookSheetBody"></div>')

    plan = _form_section(
        "plan", "계획표", "생활·학습 계획표 — 하루·주간·방학",
        "하루 시간표, 요일별 주간 학습 계획표, 방학 목표와 매일 약속 체크표 중에서 고르세요. 칸을 눌러 화면에서 바로 적을 수 있습니다.",
        '''<span class="chip-group" id="planKindChips" role="group" aria-label="계획표 종류"></span>''',
        "planSheet", "planSheetTitle", '<div id="planSheetBody"></div>')

    record = _form_section(
        "record", "기록", "학습 기록표·칭찬 스티커판·오답 노트",
        "날짜·과목·문제 수·걸린 시간을 적는 일일 기록표, 칭찬 스티커판, 틀린 문제를 다시 푸는 오답 노트예요.",
        '''<span class="chip-group" id="recordKindChips" role="group" aria-label="기록 양식 종류"></span>''',
        "recordSheet", "recordSheetTitle", '<div id="recordSheetBody"></div>')

    life = _form_section(
        "life", "실생활 수학", "시계 보기·화폐 계산·모눈종이",
        "시계 바늘 그리기, 동전과 지폐로 금액 만들기, 모눈종이와 칸종이를 인쇄해요.",
        '''<span class="chip-group" id="lifeKindChips" role="group" aria-label="실생활 양식 종류"></span>
      <button class="btn btn-ghost btn-sm" type="button" id="lifeNewBtn">새 문제 만들기</button>
      <button class="chip toggle-chip" type="button" id="lifeAnswerToggle" aria-pressed="false">정답지 함께 인쇄</button>''',
        "lifeSheet", "lifeSheetTitle",
        '<div id="lifeSheetBody"></div><div class="answer-key" id="lifeAnswerKey"></div>')

    season = _form_section(
        "season", "시즌", "개학 준비 체크리스트·시험 2주 준비표",
        "개학 준비물 체크리스트, 방학 계획 확장표, 중간·기말 2주 준비표를 시즌에 맞춰 인쇄해요.",
        '''<span class="chip-group" id="seasonKindChips" role="group" aria-label="시즌 양식 종류"></span>''',
        "seasonSheet", "seasonSheetTitle", '<div id="seasonSheetBody"></div>')

    faq = f'''<section class="form-section" id="formsFaq" aria-labelledby="formsFaqHeading">
  <div class="wrap">
    <div class="form-section-head"><span class="kicker">자주 묻는 질문</span>
      <h2 id="formsFaqHeading">인쇄 양식, 이렇게 쓰세요</h2></div>
    {faq_html(FORM_FAQS)}
  </div>
</section>'''

    body = ('<div id="formsPage">' + hero + sets + gugudan + dictation + hangul + math
            + words + book + plan + record + life + season + faq + '</div>'
            f'<script src="assets/forms.js?v={ASSET_VERSION}" defer></script>')
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "@id": canonical + "#webpage", "name": title,
             "url": canonical, "description": desc, "inLanguage": "ko-KR",
             "isPartOf": {"@id": base + "#website"}},
            {"@type": "ItemList", "name": "초등 무료 인쇄 양식 모음",
             "numberOfItems": len(FORM_SECTIONS),
             "itemListElement": [
                 {"@type": "ListItem", "position": i + 1, "name": name,
                  "url": base + f"forms-{sid}.html"}
                 for i, (sid, name, _d, _seo) in enumerate(FORM_SECTIONS)]},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "배움지도", "item": base},
                {"@type": "ListItem", "position": 2, "name": "인쇄 양식", "item": canonical}]},
            faq_ld(FORM_FAQS),
        ],
    }
    return page_shell(data, "forms", title, desc, canonical, graph, body, "forms",
                      og_image="assets/og-forms-sets.png",
                      og_alt="배움지도 인쇄 양식 — 구구단·받아쓰기·연산 학습지")


def build_form_landing(data, sid, name, desc, seo_title):
    """양식별 공유·검색 진입 페이지. OG 이미지가 양식마다 다르고,
    열면 설정 쿼리를 그대로 들고 forms.html의 해당 양식으로 이동한다."""
    base = data["site"]["base_url"]
    title = seo_title
    canonical = base + f"forms.html#{sid}"
    target = f"forms.html#{sid}"
    body = f'''<section class="page-hero"><div class="wrap">
    <span class="kicker">인쇄 양식</span>
    <h1>{esc(seo_title.split(" | ")[0])}</h1>
    <p class="page-lead">{esc(desc)}</p>
    <p><a class="btn" href="{esc(target)}">양식 열기</a>
    <a class="btn btn-ghost" href="forms.html">양식 모두 보기</a></p>
    <p class="section-desc">가입 없이 무료이고, 양식은 브라우저에서 만들어져 이름이 서버로 전송되지 않아요.</p>
  </div></section>
<meta http-equiv="refresh" content="1;url={esc(target)}">
<script src="assets/form-redirect.js?v={ASSET_VERSION}" data-form-target="{esc(sid)}"></script>'''
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebPage", "@id": base + f"forms-{sid}.html#webpage", "name": title,
             "url": base + f"forms-{sid}.html", "description": desc, "inLanguage": "ko-KR",
             "isPartOf": {"@id": base + "#website"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "배움지도", "item": base},
                {"@type": "ListItem", "position": 2, "name": "인쇄 양식", "item": base + "forms.html"},
                {"@type": "ListItem", "position": 3, "name": name,
                 "item": base + f"forms-{sid}.html"}]},
        ],
    }
    return page_shell(data, "forms", title, desc, canonical, graph, body, "forms",
                      og_image=f"assets/og-forms-{sid}.png",
                      og_alt=f"배움지도 인쇄 양식 — {name}")



# ---------------------------------------------------------------------------
# 404 page
# ---------------------------------------------------------------------------
def build_404(data):
    cats = data["categories"]
    links = "".join(f'<a class="related-card" href="{c["page"]}"><span>{esc(c["name"])}</span>{icon("arrow-right")}</a>' for c in cats)
    body = f'''<section class="page-hero">
  <div class="wrap">
    <span class="eyebrow"><span class="dot"></span>404 · 길을 잃었어요</span>
    <h1>찾으시는 페이지가 없어요</h1>
    <p class="page-lead">주소가 바뀌었거나 잘못 입력되었을 수 있습니다. 아래 과목 지도나 홈에서 다시 찾아보세요.</p>
    <div class="hero-actions"><a class="btn" href="index.html">배움지도 홈으로</a><a class="btn btn-ghost" href="ebs.html">EBS 전용관 보기</a></div>
  </div>
</section>
<section class="content-section"><div class="wrap"><div class="related-grid">{links}</div></div></section>'''
    graph = {"@context": "https://schema.org", "@type": "WebPage", "name": "페이지를 찾을 수 없어요",
             "description": "요청한 페이지를 찾을 수 없습니다.", "inLanguage": "ko-KR"}
    html_doc = page_shell(data, "", "페이지를 찾을 수 없어요 | 배움지도", "요청한 페이지를 찾을 수 없습니다. 배움지도 홈에서 유아·초등 위주 학습 사이트를 찾아보세요.",
                          data["site"]["base_url"] + "404.html", graph, body, "404")
    html_doc = html_doc.replace('<meta name="robots" content="index,follow">', '<meta name="robots" content="noindex,follow">')
    # 중첩 주소(/a/b/c)로 들어와도 CSS·링크가 깨지지 않게 기준 경로 고정
    return html_doc.replace("<head>\n", '<head>\n<base href="/">\n', 1)


# ---------------------------------------------------------------------------
# sitemap / robots / extras
# ---------------------------------------------------------------------------
def build_sitemap(data):
    base = data["site"]["base_url"]
    # lastmod는 콘텐츠가 바뀐 빌드 날짜, 카드의 마지막 확인일과는 별개다.
    # 제목·메타만 바뀐 빌드에서도 바뀐 URL의 lastmod가 그 날짜로 오른다.
    last = max(data["site"]["last_verified"], datetime.date.today().isoformat())
    urls = [(base, "1.0", "weekly"), (base + "list.html", "0.9", "weekly")]
    for c in data["categories"]:
        urls.append((base + c["page"], "0.8", "monthly"))
    urls.append((base + "forms.html", "0.8", "monthly"))
    for sid, _name, _d, _seo in FORM_SECTIONS:
        urls.append((base + f"forms-{sid}.html", "0.7", "monthly"))
    urls.append((base + "criteria.html", "0.4", "monthly"))
    def url_xml(u, prio, freq):
        img = ""
        m = re.search(r"forms-([a-z]+)\.html$", u)
        if m:
            img = (f"<image:image><image:loc>{esc(base)}assets/og-forms-{m.group(1)}.png</image:loc></image:image>")
        return (f"  <url><loc>{esc(u)}</loc><lastmod>{last}</lastmod>"
                f"<changefreq>{freq}</changefreq><priority>{prio}</priority>{img}</url>")
    body = "\n".join(url_xml(u, prio, freq) for u, prio, freq in urls)
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">
{body}
</urlset>
'''


def build_robots(data):
    base = data["site"]["base_url"]
    return f"""User-agent: *
Allow: /

Sitemap: {base}sitemap.xml
"""


FAVICON = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="15" fill="#1e3a34"/>
  <g fill="none" stroke="#f6f2e6" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
    <path d="M13 20 26 15l12 5 13-5v28l-13 5-12-5-13 5V20Z"/>
    <path d="M26 15v28M38 20v28"/>
  </g>
  <circle cx="32" cy="30" r="5" fill="#f6f2e6"/>
  <path d="m32 24 1.6 4.4L38 30l-4.4 1.6L32 36l-1.6-4.4L26 30l4.4-1.6L32 24Z" fill="#1e3a34"/>
</svg>
'''



def build_data_js(data):
    slim = []
    for s in data["sites"]:
        slim.append({
            "id": s["id"], "name": s["name"], "url": s["url"],
            "catNames": [c["name"] for c in data["categories"] if c["id"] in s["cats"]],
            "cost": s["cost"], "login": s["login"], "skills": s.get("skills", []), "desc": short_desc(s), "why": s.get("why", ""),
            "kind": s.get("kind", "학습 사이트"), "ads": s["ads"],
            "g": [GRADE_ORDER.index(x) for x in s["grades"]],
            "c": [next(i for i, c in enumerate(data["categories"]) if c["id"] == x) for x in s["cats"]],
            "o": 1 if s["official"] else 0, "r": s["region"], "lv": site_level(s),
            "f": [FORMAT_ORDER.index(x) for x in s["formats"]],
        })
    payload = {"sites": slim, "categories": [{"id": c["id"], "name": c["name"], "page": c["page"]} for c in data["categories"]]}
    return "window.BAEUM_DATA=" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";\n"


def build_manifest(data):
    return json.dumps({
        "name": "배움지도", "short_name": "배움지도",
        "description": fill_counts(data["site"]["description"], total=len(data["sites"])),
        "lang": "ko-KR", "start_url": ".", "scope": ".", "display": "standalone",
        "background_color": "#f6f2e6", "theme_color": "#1e3a34",
        "icons": [
            {"src": "assets/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
            {"src": "assets/favicon.svg", "sizes": "any", "type": "image/svg+xml", "purpose": "any"},
        ],
    }, ensure_ascii=False, indent=2) + "\n"



SERVICE_WORKER = """const CACHE='__CACHE_NAME__';
const SHELL=['./','index.html','list.html','criteria.html','forms.html','forms-sets.html','forms-gugudan.html','forms-dictation.html','forms-hangul.html','forms-math.html','forms-words.html','forms-book.html','forms-plan.html','forms-record.html','forms-life.html','forms-season.html','404.html','ebs.html','english.html','math.html','science.html','reading.html','history.html','creative.html','manifest.json','assets/style.css?v=__ASSET_VERSION__','assets/app.js?v=__ASSET_VERSION__','assets/forms.js?v=__ASSET_VERSION__','assets/form-redirect.js?v=__ASSET_VERSION__','assets/data.js?v=__ASSET_VERSION__','assets/favicon.svg','assets/icon-192.png','assets/icon-512.png','assets/apple-touch-icon.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()));});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()));});
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET')return;
  const url=new URL(e.request.url);
  if(url.origin!==self.location.origin)return;
  if(e.request.mode==='navigate'){
    e.respondWith(fetch(e.request).then(r=>{if(r.ok){const c=r.clone();caches.open(CACHE).then(x=>x.put(e.request,c));}return r;}).catch(()=>caches.match(e.request).then(r=>r||caches.match((url.pathname.endsWith('/')||url.pathname.endsWith('/index.html'))?'index.html':'404.html')).then(r=>r||caches.match('index.html'))));
    return;
  }
  e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).then(res=>{if(res.ok){const c=res.clone();caches.open(CACHE).then(x=>x.put(e.request,c));}return res;})));
});
""".replace("__CACHE_NAME__", CACHE_NAME).replace("__ASSET_VERSION__", ASSET_VERSION)

def main():
    global VERIFIED_DATE
    data = load_data()
    VERIFIED_DATE = data["site"]["last_verified"]
    written = []
    pages = {"index.html": build_home(data), "list.html": build_list(data)}
    for c in data["categories"]:
        pages[c["page"]] = build_category(data, c)
    pages["criteria.html"] = build_criteria(data)
    pages["forms.html"] = build_forms(data)
    for sid, name, fdesc, seo_title in FORM_SECTIONS:
        pages[f"forms-{sid}.html"] = build_form_landing(data, sid, name, fdesc, seo_title)
    pages["404.html"] = build_404(data)
    for name, content in pages.items():
        (OUT / name).write_text(content, encoding="utf-8")
        written.append(name)
    (OUT / "sitemap.xml").write_text(build_sitemap(data), encoding="utf-8")
    (OUT / "robots.txt").write_text(build_robots(data), encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    assets = OUT / "assets"
    assets.mkdir(exist_ok=True)
    (assets / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    (assets / "data.js").write_text(build_data_js(data), encoding="utf-8")
    (OUT / "manifest.json").write_text(build_manifest(data), encoding="utf-8")
    (OUT / "sw.js").write_text(SERVICE_WORKER, encoding="utf-8")
    print("built:", ", ".join(written + ["sitemap.xml", "robots.txt", ".nojekyll", "assets/favicon.svg", "assets/data.js", "manifest.json", "sw.js"]))
    print("sites:", len(data["sites"]), "| categories:", len(data["categories"]))


if __name__ == "__main__":
    main()
