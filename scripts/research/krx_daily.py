#!/usr/bin/env python3
"""KRX Open API 일별매매정보 로더 — 그날 상장돼 있던 전 종목(지금은 상장폐지된 종목 포함). 오프라인 연구 전용.

엔진 런타임·후보 선정 경로에서 부르지 않는다(연구 스크립트만 쓴다).
호출: GET https://data-dbg.krx.co.kr/svc/apis/sto/stk_bydd_trd?basDd=YYYYMMDD (유가증권), sto/ksq_bydd_trd (코스닥).
키는 AUTH_KEY 헤더. 환경변수 KRX_API_KEY → 없으면 ~/.config/qwq-ai-trader/krx_api_key 파일(저장소 밖, 권한 600)에서 읽고
어디에도 쓰지 않는다. 키가 갱신되면 그 파일만 덮어쓴다.
캐시: ~/.cache/ai_trader/krx_daily/<시장>_<YYYYMMDD>.json.gz (응답 원문, 압축). 캐시에 있는 날은 호출하지 않는다.

한계(쓰기 전에 읽을 것):
- 가격은 수정주가가 아니다. 보정은 `krx_pit_universe.adjust` 가 한다(대비 change 는 조정된 기준가 대비라 종가 − 대비 = 기준가).
- 종가는 KRX 정규장 종가다(NXT 통합 종가와 다를 수 있다).
- 전일 자료는 다음 거래일 08:00 무렵 올라온다. 최근 7일 안의 빈 응답은 캐시하지 않는다.
- 하루 호출 한도는 키당 10,000건(KRX 안내). 한 번 실행의 새 호출은 CALL_BUDGET 로 막는다.

실행:
  venv/bin/python scripts/research/krx_daily.py --from 20190102 --to 20190104            # 날짜별 종목 수만 출력
  venv/bin/python scripts/research/krx_daily.py --from 20190102 --to 20190104 --out a.csv
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import os
import time
from datetime import date, datetime, timedelta
from pathlib import Path

BASE = "https://data-dbg.krx.co.kr/svc/apis/sto/"
ENDPOINTS = {"KOSPI": "stk_bydd_trd", "KOSDAQ": "ksq_bydd_trd"}
KEY_FILE = Path.home() / ".config" / "qwq-ai-trader" / "krx_api_key"
CACHE_DIR = Path.home() / ".cache" / "ai_trader" / "krx_daily"
CALL_BUDGET = 9000          # 키당 하루 10,000건 아래
EMPTY_CACHE_AFTER_DAYS = 7  # 이보다 오래된 날의 빈 응답(휴장일)만 캐시한다
FIELDS = {"open": "TDD_OPNPRC", "high": "TDD_HGPRC", "low": "TDD_LWPRC", "close": "TDD_CLSPRC",
          "change": "CMPPREVDD_PRC", "rate": "FLUC_RT",
          "volume": "ACC_TRDVOL", "value": "ACC_TRDVAL", "mktcap": "MKTCAP", "shares": "LIST_SHRS"}
COLUMNS = ["date", "market", "code", "name", *FIELDS]


class KrxAuthError(RuntimeError):
    """인증키 거절(401/403) — 키 갱신·서비스 이용신청 승인 여부를 확인한다."""


def load_key(key_file: Path = KEY_FILE) -> str:
    key = os.environ.get("KRX_API_KEY", "").strip()
    if not key and key_file.exists():
        key = key_file.read_text(encoding="utf-8").strip()
    if not key:
        raise SystemExit(f"KRX 인증키 없음 — 환경변수 KRX_API_KEY 또는 {key_file}")
    return key


def _num(v):
    """'1,234' → 1234, '-'·빈 값 → None."""
    s = str(v if v is not None else "").replace(",", "").strip()
    if s in ("", "-"):
        return None
    try:
        return int(s)
    except ValueError:
        return float(s)


def parse_rows(doc: dict, market: str, day: date) -> list:
    rows = doc.get("OutBlock_1") if isinstance(doc, dict) else None
    if not isinstance(rows, list):
        raise ValueError(f"KRX 응답 형식이 다르다({market} {day:%Y%m%d}): {str(doc)[:120]}")
    out = []
    for r in rows:
        code = str(r.get("ISU_CD") or "").strip()
        if not code or "TDD_CLSPRC" not in r:
            raise ValueError(f"KRX 행에 필수 필드가 없다({market} {day:%Y%m%d}): {sorted(r)[:8]}")
        row = {"date": day.isoformat(), "market": market, "code": code, "name": r.get("ISU_NM"),
               **{k: _num(r.get(f)) for k, f in FIELDS.items()}}
        if (row["change"] or 0) * (row["rate"] or 0) < 0:     # 부호가 빠진 대비로 기준가를 만들면 전부 틀린다
            raise ValueError(f"KRX 대비·등락률 부호가 다르다({market} {day:%Y%m%d} {code})")
        out.append(row)
    return out


def _http_get(url: str, headers: dict):
    import requests
    resp = requests.get(url, headers=headers, timeout=30)
    return resp.status_code, resp.text


def fetch_day(day: date, market: str, key: str, *, cache_dir: Path = CACHE_DIR, get=_http_get,
              today: date | None = None, calls: list | None = None) -> list:
    """그날 그 시장의 전 종목 행. 캐시에 있으면 호출하지 않는다."""
    path = Path(cache_dir) / f"{market}_{day:%Y%m%d}.json.gz"
    if path.exists():
        return parse_rows(json.loads(gzip.decompress(path.read_bytes())), market, day)
    if calls is not None:
        if len(calls) >= CALL_BUDGET:
            raise RuntimeError(f"이번 실행의 호출 한도 {CALL_BUDGET}건 도달 — 다시 실행하면 캐시 뒤부터 이어 받는다")
        calls.append((market, day))
    status, text = get(f"{BASE}{ENDPOINTS[market]}?basDd={day:%Y%m%d}", {"AUTH_KEY": key})
    if status in (401, 403):
        raise KrxAuthError(f"KRX 인증키 거절(HTTP {status}) — 키가 갱신됐으면 {KEY_FILE} 를 덮어쓰고, "
                           "서비스 이용신청 승인 여부를 확인한다")
    if status != 200:
        raise RuntimeError(f"KRX HTTP {status} ({market} {day:%Y%m%d}): {text[:120]}")
    doc = json.loads(text)
    rows = parse_rows(doc, market, day)
    today = today if today is not None else date.today()
    if rows or (today - day).days > EMPTY_CACHE_AFTER_DAYS:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(gzip.compress(json.dumps(doc, ensure_ascii=False).encode("utf-8")))
        tmp.replace(path)
    return rows


def load_range(start: date, end: date, markets=("KOSPI", "KOSDAQ"), *, key: str, pause: float = 0.2, **kw) -> list:
    """start~end(양 끝 포함) 평일의 전 종목 행. 휴장일은 빈 응답이라 행이 없다."""
    calls = kw.pop("calls", [])
    out, day = [], start
    while day <= end:
        if day.weekday() < 5:
            for m in markets:
                before = len(calls)
                out.extend(fetch_day(day, m, key, calls=calls, **kw))
                if len(calls) > before and pause:
                    time.sleep(pause)
        day += timedelta(days=1)
    return out


def main():
    ap = argparse.ArgumentParser(description="KRX Open API 일별매매정보(상장폐지 종목 포함) 수집 — 오프라인 연구 전용")
    ap.add_argument("--from", dest="start", required=True, help="YYYYMMDD")
    ap.add_argument("--to", dest="end", required=True, help="YYYYMMDD")
    ap.add_argument("--markets", default="KOSPI,KOSDAQ")
    ap.add_argument("--out", help="CSV 경로(없으면 날짜별 종목 수만 출력)")
    a = ap.parse_args()
    start, end = (datetime.strptime(s, "%Y%m%d").date() for s in (a.start, a.end))
    calls = []
    rows = load_range(start, end, tuple(a.markets.split(",")), key=load_key(), calls=calls)
    counts = {}
    for r in rows:
        counts[(r["date"], r["market"])] = counts.get((r["date"], r["market"]), 0) + 1
    for (d, m), n in sorted(counts.items()):
        print(f"{d} {m} {n}종목")
    print(f"합계 {len(rows)}행 · 새 호출 {len(calls)}건")
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS)
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
