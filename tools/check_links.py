#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""배움지도 — 매주 월요일 링크 점검 스크립트 (stdlib only).

data/sites.json 의 모든 URL 을 실제로 요청해 2xx/3xx 인지 확인하고,
404·DNS 실패·시간 초과 같은 '깨진 링크'가 있으면 종료 코드 1 로 끝난다.
401/403/405 는 봇 차단으로 보고 '수동 확인 필요', 408/429/502/503/504 는 일시 오류로
구분해 경고로만 남긴다(깨진 링크로 단정하지 않는다).

사용:
    python3 tools/check_links.py                    # 콘솔 + 요약
    python3 tools/check_links.py --report out.md   # Markdown 보고서도 저장
"""
import argparse
import concurrent.futures
import datetime as dt
import gzip
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "sites.json"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HEADERS = {
    "User-Agent": UA,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
    "Accept-Encoding": "gzip",
}
BLOCKED_CODES = {401, 403, 405}  # 봇 차단(405 포함) — 사람이 브라우저로 확인
TRANSIENT_CODES = {408, 429, 502, 503, 504}  # 일시 오류 — 다음 점검에서 재확인
STALE_DAYS = 120


def fetch_once(url: str, timeout: int, ctx, ua: str = ""):
    headers = dict(HEADERS)
    if ua:
        headers["User-Agent"] = ua
        headers["Accept"] = "*/*"
        headers.pop("Accept-Language", None)
    req = urllib.request.Request(url, headers=headers)
    started = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            raw = r.read(2048)  # only need headers/status
            if r.headers.get("Content-Encoding") == "gzip":
                try:
                    gzip.decompress(raw[:0])
                except Exception:
                    pass
            return {
                "status": r.status, "final": r.geturl(), "error": "",
                "seconds": round(time.time() - started, 2),
            }
    except urllib.error.HTTPError as e:
        return {
            "status": e.code, "final": e.geturl() or url, "error": f"HTTP {e.code}",
            "seconds": round(time.time() - started, 2),
        }
    except urllib.error.URLError as e:
        reason = getattr(e, "reason", e)
        return {"status": None, "final": url, "error": str(reason)[:160],
                "seconds": round(time.time() - started, 2)}
    except Exception as e:  # timeout, ssl, connection reset ...
        return {"status": None, "final": url, "error": str(e)[:160],
                "seconds": round(time.time() - started, 2)}


def check(site: dict, timeout: int, retries: int):
    url = site["url"]
    ctx = ssl.create_default_context()
    last = None
    for attempt in range(1, retries + 1):
        last = fetch_once(url, timeout, ctx)
        code = last["status"]
        if code is None:
            # 일부 CDN(Akamai 등)은 브라우저 UA + 자동 요청을 붙잡고 응답을 끊는다.
            # 간단한 UA로 한 번 더 물어 401/403/429(자동 차단)를 구분한다.
            alt = fetch_once(url, max(8, timeout // 2), ctx, ua="curl/8.5.0")
            if alt["status"] is not None:
                alt["note_alt_ua"] = True
                last = alt
                code = alt["status"]
        if code is not None and (200 <= code < 400 or code in BLOCKED_CODES or code in TRANSIENT_CODES):
            break
        # 약한 DH 키 등 구형 SSL 서버: 보안 수준만 낮춰(인증서 검증은 유지) 재시도
        if code is None and ("DH_KEY" in last["error"] or "dh key" in last["error"].lower()
                             or "WRONG_SIGNATURE" in last["error"]):
            try:
                legacy = ssl.create_default_context()
                legacy.set_ciphers("ALL:@SECLEVEL=0")
                r2 = fetch_once(url, timeout, legacy)
                if r2["status"] is not None:
                    r2["note_legacy_ssl"] = True
                    last = r2
                    code = r2["status"]
                    break
            except Exception:
                pass
        # certificate problems: retry with relaxed verification, flagged
        if code is None and ("certificate" in last["error"].lower() or "CERTIFICATE" in last["error"]):
            try:
                relaxed = ssl.create_default_context()
                relaxed.check_hostname = False
                relaxed.verify_mode = ssl.CERT_NONE
                r2 = fetch_once(url, timeout, relaxed)
                if r2["status"] is not None:
                    r2["note_cert"] = True
                    last = r2
                    break
            except Exception:
                pass
        if attempt < retries:
            time.sleep(2)
    code = last["status"]
    if code is None:
        state = "broken"
    elif 200 <= code < 400:
        state = "ok"
    elif code in BLOCKED_CODES:
        state = "blocked"
    elif code in TRANSIENT_CODES:
        state = "transient"
    else:
        state = "broken"
    return {
        "id": site["id"], "name": site["name"], "url": url,
        "state": state, "status": code, "final": last["final"], "error": last["error"],
        "seconds": last["seconds"],
        "redirected": bool(last["final"]) and last["final"].rstrip("/") != url.rstrip("/"),
    }


def md_escape(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def render_report(results, data, started, stale_warning):
    counts = {"ok": 0, "blocked": 0, "transient": 0, "broken": 0}
    for r in results:
        counts[r["state"]] += 1
    now = started.strftime("%Y-%m-%d %H:%M UTC")
    lines = []
    lines.append("# 배움지도 링크 점검 보고서")
    lines.append("")
    lines.append(f"- 실행 시각: {now}")
    lines.append(f"- 점검 대상: {len(results)}곳 (data/sites.json)")
    lines.append(f"- 정상: {counts['ok']} · 수동 확인 필요(봇 차단): {counts['blocked']} · 일시 오류: {counts['transient']} · 깨진 링크: {counts['broken']}")
    lines.append(f"- 자동 점검 실행일: {started.date().isoformat()} (주소 응답만 확인)")
    lines.append(f"- 사람 확인일: {data['site']['last_verified']} (요금·광고·로그인 표시를 사람이 확인한 날짜, 카드 배지 기준)")
    lines.append("")

    broken = [r for r in results if r["state"] == "broken"]
    blocked = [r for r in results if r["state"] == "blocked"]
    transient = [r for r in results if r["state"] == "transient"]
    if broken:
        lines.append("## 깨진 링크 (조치 필요)")
        lines.append("")
        lines.append("| 사이트 | URL | 응답 | 오류 |")
        lines.append("| --- | --- | --- | --- |")
        for r in broken:
            lines.append(f"| {md_escape(r['name'])} | {md_escape(r['url'])} | {r['status'] or '-'} | {md_escape(r['error'])} |")
        lines.append("")
    if stale_warning:
        lines.append(f"> 오래된 확인일: 데이터의 마지막 확인일이 {STALE_DAYS}일을 넘었습니다. 사이트를 다시 확인하고 `last_verified` 를 갱신하세요.")
        lines.append("")
    if blocked:
        lines.append("## 수동 확인 필요 (자동 점검 차단)")
        lines.append("")
        lines.append("401/403/405 응답은 사이트가 해외 IP·자동 요청(봇)을 막은 경우가 많습니다. 깨진 링크로 단정하지 말고 브라우저에서 직접 열어 확인해 주세요.")
        lines.append("")
        lines.append("| 사이트 | URL | 응답 |")
        lines.append("| --- | --- | --- |")
        for r in blocked:
            lines.append(f"| {md_escape(r['name'])} | {md_escape(r['url'])} | {r['status']} |")
        lines.append("")

    if transient:
        lines.append("## 일시 오류 (다음 점검에서 재확인)")
        lines.append("")
        lines.append("408/429/502/503/504 응답은 서버가 잠시 응답하지 못한 경우입니다. 깨진 링크와 구분하고 다음 점검 결과를 보고 판단해 주세요.")
        lines.append("")
        lines.append("| 사이트 | URL | 응답 |")
        lines.append("| --- | --- | --- |")
        for r in transient:
            lines.append(f"| {md_escape(r['name'])} | {md_escape(r['url'])} | {r['status']} |")
        lines.append("")

    lines.append("## 전체 결과")
    lines.append("")
    lines.append("| 상태 | 사이트 | URL | 응답 | 최종 URL |")
    lines.append("| --- | --- | --- | --- | --- |")
    marks = {"ok": "정상", "blocked": "수동 확인", "transient": "일시 오류", "broken": "깨짐"}
    for r in results:
        lines.append(
            f"| {marks[r['state']]} | {md_escape(r['name'])} | {md_escape(r['url'])} | "
            f"{r['status'] or '-'} | {md_escape(r['final'])} |"
        )
    lines.append("")
    return "\n".join(lines), counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", default="", help="Markdown 보고서를 저장할 경로")
    ap.add_argument("--json", default="", help="결과 JSON 저장 경로")
    ap.add_argument("--timeout", type=int, default=25)
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    with open(DATA, "r", encoding="utf-8") as f:
        data = json.load(f)
    sites = data["sites"]

    started = dt.datetime.now(dt.timezone.utc)
    last_verified = dt.date.fromisoformat(data["site"]["last_verified"])
    stale_warning = (started.date() - last_verified).days > STALE_DAYS

    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(check, s, args.timeout, args.retries) for s in sites]
        for fut in concurrent.futures.as_completed(futs):
            r = fut.result()
            results.append(r)
            mark = {"ok": "OK  ", "blocked": "WARN", "transient": "WARN", "broken": "FAIL"}[r["state"]]
            print(f"{mark} {r['status'] or '---':>3}  {r['name']}  {r['url']}  {r['error']}", flush=True)
    order = {s["id"]: i for i, s in enumerate(sites)}
    results.sort(key=lambda r: order.get(r["id"], 999))

    report, counts = render_report(results, data, started, stale_warning)
    print("\n=== summary ===")
    print(f"total={len(results)} ok={counts['ok']} blocked={counts['blocked']} transient={counts['transient']} broken={counts['broken']}")
    if stale_warning:
        print(f"WARN: last_verified({data['site']['last_verified']}) is older than {STALE_DAYS} days")

    if args.report:
        Path(args.report).write_text(report, encoding="utf-8")
        print("report:", args.report)
    if args.json:
        Path(args.json).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print("json:", args.json)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as f:
            f.write(report + "\n")

    return 1 if counts["broken"] > 0 else 0


if __name__ == "__main__":
    sys.exit(main())
