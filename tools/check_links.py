#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""배움지도 — 매주 월요일 링크 점검 스크립트 (stdlib only).

data/sites.json 의 모든 URL 을 실제로 요청해 2xx/3xx 인지 확인하고,
404/410 처럼 주소가 확실히 없어진 '깨진 링크'가 있을 때만 종료 코드 1 로 끝난다.
401/403/405 등은 봇 차단으로 보고 '수동 확인 필요'로, 408/429/5xx 와
시간 초과·연결 끊김 같은 네트워크 오류는 '일시 오류'로 구분해 경고로만 남긴다.

GitHub Actions 해외 러너에서는 한국 공공기관 사이트가 느리게 응답하거나
해외 IP 연결을 조용히 버리는(drop) 경우가 많아 시간 초과가 자주 난다.
그래서 시간 초과는 깨진 링크로 단정하지 않고, 1차 점검에서 응답이 없던
사이트만 낮은 동시성·긴 타임아웃으로 한 번 더 확인한 뒤 판단한다.
DNS 에서 도메인 자체가 없다고 답한 경우만 네트워크 오류 중 깨진 링크로 본다.

사용:
    python3 tools/check_links.py                    # 콘솔 + 요약
    python3 tools/check_links.py --report out.md   # Markdown 보고서도 저장
"""
import argparse
import concurrent.futures
import datetime as dt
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
    # 본문은 읽지 않으므로 압축을 요구하지 않고, 연결을 바로 닫아
    # 느린 서버의 keep-alive 대기에 붙잡히지 않는다.
    "Accept-Encoding": "identity",
    "Connection": "close",
}
# 봇 차단으로 추정 — 사람이 브라우저로 확인 (400/406 도 자동 요청 거부에 흔함)
BLOCKED_CODES = {400, 401, 403, 405, 406}
# 일시 오류 — 다음 점검에서 재확인 (500 과 Cloudflare 52x 포함)
TRANSIENT_CODES = {408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524, 525, 526}
# 주소가 확실히 없어진 응답 — 이것만 깨진 링크로 실패 처리
BROKEN_CODES = {404, 410}
STALE_DAYS = 120


def error_kind(error: str) -> str:
    """네트워크 오류 문자열을 종류로 나눈다.

    timeout/reset/ssl 등은 해외 러너에서 한국 공공기관 사이트를 찌를 때
    흔한 오탐이라 일시 오류로 보고, 도메인 자체가 없다는 DNS 응답만
    깨진 링크로 본다.
    """
    e = (error or "").lower()
    if any(s in e for s in ("name or service not known", "nodename nor servname",
                            "no address associated", "name resolution",
                            "temporary failure in name resolution",
                            "getaddrinfo failed")):
        # 'temporary failure' 는 DNS 서버 일시 문제일 수 있어 구분한다.
        if "temporary" in e:
            return "dns_transient"
        return "dns_missing"
    if any(s in e for s in ("timed out", "timeout", "the read operation")):
        return "timeout"
    if any(s in e for s in ("connection reset", "remote end closed",
                            "connection aborted", "broken pipe", "eof occurred",
                            "server disconnected", "empty reply")):
        return "connection_reset"
    if any(s in e for s in ("connection refused", "network is unreachable",
                            "no route to host", "host is unreachable")):
        return "connection_refused"
    if "ssl" in e or "certificate" in e or "dh_key" in e or "handshake" in e:
        return "ssl"
    return "network"


def classify(code, error: str) -> str:
    """최종 상태 판정. 시간 초과 등 네트워크 오류는 broken 이 아니다."""
    if code is not None:
        if 200 <= code < 400:
            return "ok"
        if code in BLOCKED_CODES:
            return "blocked"
        if code in TRANSIENT_CODES:
            return "transient"
        return "broken"  # 404/410 등
    if error_kind(error) == "dns_missing":
        return "broken"
    return "transient"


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
            # 상태 코드만 필요하므로 본문은 읽지 않는다. 느린 공공기관
            # 서버는 헤더는 빨리 주고 본문을 천천히 흘려보내, 본문을 읽다
            # 시간 초과가 나면 멀쩡한 링크가 실패로 잡힌다.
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
        if code is None and error_kind(last["error"]) in ("connection_reset", "ssl"):
            # 일부 CDN(Akamai 등)은 브라우저 UA + 자동 요청을 붙잡고 응답을 끊는다.
            # 간단한 UA로 한 번 더 물어 401/403/429(자동 차단)를 구분한다.
            # 단, 시간 초과·DNS 오류는 UA를 바꿔도 같은 결과라 시간만 낭비한다.
            alt = fetch_once(url, min(10, timeout), ctx, ua="curl/8.5.0")
            if alt["status"] is not None:
                alt["note_alt_ua"] = True
                last = alt
                code = alt["status"]
        if code is not None and (200 <= code < 400 or code in BLOCKED_CODES
                                 or code in TRANSIENT_CODES or code in BROKEN_CODES):
            break
        if code is None and error_kind(last["error"]) == "dns_missing":
            break  # 도메인 자체가 없음 — 재시도해도 같음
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
            time.sleep(2 * attempt)  # 짧은 백오프 후 재시도
    code = last["status"]
    state = classify(code, last["error"])
    return {
        "id": site["id"], "name": site["name"], "url": url,
        "state": state, "status": code, "final": last["final"], "error": last["error"],
        "error_kind": "" if code is not None else error_kind(last["error"]),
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
        lines.append("400/401/403/405/406 응답은 사이트가 해외 IP·자동 요청(봇)을 막은 경우가 많습니다. 깨진 링크로 단정하지 말고 브라우저에서 직접 열어 확인해 주세요.")
        lines.append("")
        lines.append("| 사이트 | URL | 응답 |")
        lines.append("| --- | --- | --- |")
        for r in blocked:
            lines.append(f"| {md_escape(r['name'])} | {md_escape(r['url'])} | {r['status']} |")
        lines.append("")

    if transient:
        lines.append("## 일시 오류 (다음 점검에서 재확인)")
        lines.append("")
        lines.append("408/429/5xx 응답과 시간 초과·연결 끊김은 서버가 잠시 응답하지 못했거나, 해외 러너에서 한국 공공기관 사이트 접속이 느리거나 막힌 경우입니다. 긴 타임아웃으로 한 번 더 확인한 뒤에도 응답이 없던 것만 여기 남습니다. 깨진 링크와 구분하고, 몇 주 연속 같은 사이트가 반복되면 브라우저에서 직접 열어 확인해 주세요.")
        lines.append("")
        lines.append("| 사이트 | URL | 응답 | 오류 |")
        lines.append("| --- | --- | --- | --- |")
        for r in transient:
            lines.append(f"| {md_escape(r['name'])} | {md_escape(r['url'])} | {r['status'] or '-'} | {md_escape(r['error'])} |")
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
    ap.add_argument("--timeout", type=int, default=20)
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--recheck-timeout", type=int, default=45,
                    help="1차에서 일시 오류였던 사이트를 다시 확인할 때의 타임아웃(초)")
    ap.add_argument("--no-recheck", action="store_true", help="2차 재확인 생략")
    args = ap.parse_args()

    with open(DATA, "r", encoding="utf-8") as f:
        data = json.load(f)
    sites = data["sites"]

    started = dt.datetime.now(dt.timezone.utc)
    last_verified = dt.date.fromisoformat(data["site"]["last_verified"])
    stale_warning = (started.date() - last_verified).days > STALE_DAYS

    def run_pass(targets, timeout, retries, workers, label=""):
        out = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(check, s, timeout, retries) for s in targets]
            for fut in concurrent.futures.as_completed(futs):
                r = fut.result()
                out[r["id"]] = r
                mark = {"ok": "OK  ", "blocked": "WARN", "transient": "WARN", "broken": "FAIL"}[r["state"]]
                print(f"{label}{mark} {r['status'] or '---':>3}  {r['name']}  {r['url']}  {r['error']}", flush=True)
        return out

    by_id = run_pass(sites, args.timeout, args.retries, args.workers)

    if not args.no_recheck:
        # 2차 재확인: 1차에서 시간 초과·일시 오류였던 사이트만, 낮은
        # 동시성으로 길게 기다려 다시 본다. 해외 러너에서 느린 한국
        # 공공기관 사이트가 여기서 살아나는 경우가 많다. 그래도 응답이
        # 없으면 일시 오류로 남아 워크플로를 실패시키지 않는다.
        retry_sites = [s for s in sites if by_id[s["id"]]["state"] == "transient"]
        if retry_sites:
            print(f"\n--- recheck {len(retry_sites)} transient sites "
                  f"(timeout={args.recheck_timeout}s, workers=3) ---", flush=True)
            time.sleep(5)
            rechecked = run_pass(retry_sites, args.recheck_timeout, 1, 3, label="RECHECK ")
            for sid, r in rechecked.items():
                r["rechecked"] = True
                by_id[sid] = r

    order = {s["id"]: i for i, s in enumerate(sites)}
    results = sorted(by_id.values(), key=lambda r: order.get(r["id"], 999))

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
