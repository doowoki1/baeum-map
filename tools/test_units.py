#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""배움지도 순수 함수 단위 테스트 (stdlib unittest).

실행: python3 -m unittest tools.test_units  또는  python3 tools/test_units.py
검색·점수 규칙이 기준 페이지 공개표와 어긋나지 않게 고정한다.
"""
import datetime
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402


def site(**kw):
    base = {
        "id": "x", "name": "테스트", "url": "https://example.com/",
        "cats": ["math"], "grades": ["초3~4"], "formats": ["영상"],
        "cost": "무료", "login": "무가입 바로 열기", "official": False,
        "desc": "설명", "tip": "팁", "org": "기관", "region": "국내",
        "ads": "광고 없음", "kind": "학습 사이트", "why": "이유",
        "short": "짧은 설명", "skills": [], "safety": "안전",
    }
    base.update(kw)
    return base


class TestText(unittest.TestCase):
    def test_esc_text_no_joiner(self):
        out = build.esc_text("영상 · 놀이 <b>")
        self.assertNotIn("⁠", out)
        self.assertIn(" · ", out)
        self.assertIn("&lt;b&gt;", out)

    def test_site_icon_initial_only(self):
        html = build.site_icon_html(site(name="EBS 초등"), "ebs")
        self.assertIn(">E</span>", html)
        self.assertNotIn("<img", html)
        self.assertNotIn("favicon", html)


class TestScore(unittest.TestCase):
    def test_base_score_rules(self):
        # 무가입 +3, 광고 없음 +3, 국내 +2, 나이 1개 +2, 형식 1개 +0.1
        base, adj, final = build.score_parts(site(), "초3~4", "math")
        self.assertAlmostEqual(base, 10.1)
        self.assertEqual(adj, 0)
        self.assertAlmostEqual(final, 10.1)

    def test_youtube_penalty_not_excluded(self):
        base, _, _ = build.score_parts(site(ads="유튜브 · 일반 광고 가능"), "초3~4", "math")
        self.assertAlmostEqual(base, 4.1)  # 광고 없음 +3 대신 유튜브 -3

    def test_manual_adjustment_public_only(self):
        s = site(id="cbeebies")
        self.assertEqual(build.manual_adjustment(s, "초1~2", "math"), -5)
        self.assertEqual(build.manual_adjustment(s, "초1~2", "english"), 0)


class TestPrivacyLine(unittest.TestCase):
    def test_variants(self):
        self.assertIn("계정 없이", build.privacy_line(site()))
        self.assertIn("유튜브", build.privacy_line(site(ads="유튜브 · 일반 광고 가능")))
        self.assertIn("앱 설치", build.privacy_line(site(kind="앱")))
        self.assertIn("가입 정보", build.privacy_line(site(login="무료 가입 필요")))


class TestOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = build.load_data()
        build.VERIFIED_DATE = cls.data["site"]["last_verified"]

    def test_data_js_minified(self):
        js = build.build_data_js(self.data)
        self.assertTrue(js.startswith("window.BAEUM_DATA="))
        self.assertNotIn('", "', js)
        payload = json.loads(js[len("window.BAEUM_DATA="):].rstrip(";\n"))
        self.assertEqual(len(payload["sites"]), len(self.data["sites"]))

    def test_sitemap_lastmod_is_build_date(self):
        xml = build.build_sitemap(self.data)
        today = datetime.date.today().isoformat()
        self.assertIn(f"<lastmod>{max(today, self.data['site']['last_verified'])}</lastmod>", xml)

    def test_routine_minutes_match_subtitle(self):
        for r in self.data["routines"]:
            total = sum(s["minutes"] for s in r["steps"])
            self.assertIn(total, (15, 20), r["id"])
            if "분" in r["subtitle"]:
                self.assertTrue(
                    f"{total}분" in r["subtitle"] or "5분" in r["subtitle"],
                    f"{r['id']}: {r['subtitle']} vs {total}분")

    def test_overseas_card_has_language_badge(self):
        cats = {c["id"]: c for c in self.data["categories"]}
        overseas = [s for s in self.data["sites"] if s["region"] == "해외"]
        self.assertTrue(overseas)
        for s in overseas:
            html = build.card_html(s, cats)
            self.assertTrue(
                any(k in html for k in ("한국어 지원", "쉬운 영어", "부모 도움 권장", "해외(영어)")),
                s["id"])
            self.assertIn("privacy-line", html)


class TestStaticA11y(unittest.TestCase):
    """axe-core·Playwright가 없는 환경에서의 최소 정적 접근성 검사.
    브라우저 기반 axe/Lighthouse는 CI나 로컬 브라우저 환경에서 따로 돌린다."""

    def test_home_basics(self):
        html = (build.ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('<html lang="ko">', html)
        self.assertIn('class="skip-link"', html)
        self.assertIn('name="referrer" content="no-referrer"', html)
        self.assertNotIn("site-favicon", html)  # 제3자 파비콘 요청 없음
        for n in (1, 2, 3):
            self.assertIn(f'data-profile="{n}"', html)
        self.assertIn('aria-pressed="true"', html)

    def test_forms_page_and_entry(self):
        data = build.load_data()
        build.VERIFIED_DATE = data["site"]["last_verified"]
        self.data = data
        html = build.build_forms(data)
        for sid, name, _desc in build.FORM_SECTIONS:
            self.assertIn(f'id="{sid}"', html)
            self.assertIn(f'data-print-sheet="{sid}"', html)
            self.assertIn(f'data-share-form="{sid}"', html)
            self.assertTrue((build.ROOT / "assets" / f"og-forms-{sid}.png").exists(), sid)
            landing = build.build_form_landing(self.data, sid, name, _desc)
            self.assertIn(f"assets/og-forms-{sid}.png", landing)
            self.assertIn(f'data-form-target="{sid}"', landing)
        self.assertIn("assets/forms.js", html)
        self.assertIn("FAQPage", html)
        sitemap = build.build_sitemap(build.load_data())
        self.assertIn("forms.html", sitemap)
        for sid, _name, _desc in build.FORM_SECTIONS:
            self.assertIn(f"forms-{sid}.html", sitemap)
            self.assertIn(f"og-forms-{sid}.png", sitemap)

    def test_card_form_links(self):
        self.data = build.load_data()
        build.VERIFIED_DATE = self.data["site"]["last_verified"]
        cats = {c["id"]: c for c in self.data["categories"]}
        by_skill = {}
        for s in self.data["sites"]:
            for k in s.get("skills", []):
                by_skill.setdefault(k, s)
        for skill, href in (("연산", "forms-math.html"), ("구구단", "forms-gugudan.html"),
                            ("받아쓰기", "forms-dictation.html"), ("한자", "forms-words.html")):
            self.assertIn(skill, by_skill)
            self.assertIn(href, build.card_html(by_skill[skill], cats), skill)


if __name__ == "__main__":
    unittest.main()
