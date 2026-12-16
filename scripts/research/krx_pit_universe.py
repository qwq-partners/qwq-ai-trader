#!/usr/bin/env python3
"""KRX 일별매매(상장폐지 종목 포함)로 시점 정합 종목 구성을 만들어 7년 SEPA 백테스트에 넣는다. 오프라인 연구 전용.

질문·판정 규칙(자료를 받기 전에 고정): docs/research/krx-pit-sepa-preregistration-2026-12-16.md
엔진·백테스터 파일은 고치지 않는다. 셀 실행·지표는 long_window_excess.py 를 그대로 쓰고 이 파일은 입력만 바꾼다.

  collect : KRX 에서 날짜별 응답을 캐시에 받는다(네트워크·인증키는 여기만). 끊기면 다시 실행해 이어 받는다
  prep    : 캐시 → 반기별 편입 목록 2벌(pit = 당시 상장 전 종목, pit_survivor = 종료일까지 살아남은 종목만) + 수정주가
  check   : 수정주가를 기존 pykrx 캐시와 일수익률로 대조(통과해야 cell 을 돌린다)
  verdict : 셀 결과에 사전 등록 규칙 적용

수정 규칙(adjust): 기준가 = 종가 − 대비. 기준가가 전일 종가와 다른 날을 권리락·분할로 보고 그 비율로 과거를 보정한다.
예외 — 거래정지 뒤 재개일은 KRX 가 그날 시가를 기준가로 쓴다. 이 값으로 보정하면 재개 폭락이 사라져 없애려는 편향이 되살아나므로
`resume_factor` 가 주식수 변화로 보정 비율을 정하고 나머지는 실제 손익으로 남긴다.
"""
from __future__ import annotations

import argparse
import json
import math
import pickle
import re
import shutil
import sys
import time
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts.research import krx_daily  # noqa: E402

# g1 목록(backtest_t1_gate.load_universe)과 같은 조건을 그 시점 시총에 적용한다
CAP_MIN, CAP_MAX, TOP_N = 1e11, 5e12, 400
BAD_NAME = re.compile("스팩|기업인수목적|리츠")
SHARES_SAME = 0.005          # 상장주식수 변화가 이 안이면 '그대로'
RESUME_RANGE = (0.49, 2.02)       # 재개 시가의 호가 범위 50~200% + 호가 단위 반올림
AFTER_MARKET = "2026-09-14"       # KRX 애프터마켓 개장일 — 이날부터 공개 일봉의 종가가 공식 종가와 다르다(시가는 같다)
# 주식수만으로 확정할 수 없는 재개일 — 공시에서 확인한 기존 주주(일반주주) 1주 기준 비율. 1 = 인적분할·유상감자(주당 가치 유지)
DISCLOSED = {
    ("000880", "2026-08-25"): 1.0,    # 인적분할(존속 0.7563533)
    ("001230", "2023-06-16"): 1.0,    # 인적분할(존속 약 1/6)
    ("001230", "2026-05-29"): 1 / 5,  # 5:1 액면분할 + 자사주 소각
    ("003280", "2019-06-24"): 1.98,   # 차등감자: 최대주주 2.97:1, 기타주주 1.98:1
    ("006490", "2026-09-10"): 5 / 3,  # 5주를 3주로 병합
    ("007700", "2021-05-21"): 1.0,    # 인적분할(존속 약 0.5)
    ("009830", "2023-03-31"): 1.0,    # 인적분할(존속 0.8986506)
    ("014830", "2022-11-28"): 1.0,    # 인적분할(존속 0.7612733)
    ("016380", "2019-09-19"): 3.0,    # 차등감자: 채권단 8.5:1, 일반주주 3:1, 그리고 제3자배정 증자
    ("036630", "2022-05-25"): 2.0,    # 2:1 병합 + 6.77% 유상소각
    ("036630", "2025-04-04"): 1.0,    # 유상감자(강제 유상소각)
    ("036630", "2025-11-12"): 1.0,    # 유상감자(강제 유상소각)
    ("071970", "2018-12-27"): 8.0,    # 8:1 병합 + 제3자배정 증자
    ("097230", "2019-05-21"): 5.0,    # 차등감자: 최대주주 전량 소각, 일반주주 5:1
    ("097780", "2026-06-16"): 2.5,    # 1:2 액면분할 뒤 5:1 감자
    ("244460", "2024-10-30"): 10.0,   # 10:1 감자 + 정지 중 전환 신주
}
CHECK_TOL, CHECK_MAX_SHARE = 0.005, 0.001
CHECK_BIG = 0.05             # 이 이상 벌어진 날은 비율과 무관하게 하나씩 설명돼야 한다
DELIST_REASON = "상장폐지 청산"
CELLS = [f"{p}_{h}" for p in ("ladder", "channel") for h in ("current", "extended", "none")]
MAIN_CELL = "ladder_current"
BENCH_DIR = ROOT / "results" / "long_window_sepa_2026-11-rerun"
OUT_DEFAULT = ROOT / "results" / "krx_pit_sepa"
FRAMES = krx_daily.CACHE_DIR / "pit_frames.pkl"     # 원자료 파생물은 저장소 밖(KRX 자료 재배포 금지)


# ── 순수 함수 ─────────────────────────────────────────────────────────────────

def pick(rows: list, allowed: set | None = None) -> list:
    """그날 행 → 편입 종목(시총 내림차순). allowed 가 있으면 그 종목만 후보로 본다."""
    ok = [r for r in rows if r["code"][-1] == "0" and not BAD_NAME.search(r["name"] or "")
          and r["mktcap"] is not None and CAP_MIN <= r["mktcap"] <= CAP_MAX
          and (allowed is None or r["code"] in allowed)]
    return [r["code"] for r in sorted(ok, key=lambda r: (-r["mktcap"], r["code"]))[:TOP_N]]


def rebalance_days(days: list) -> list:
    """거래일(ISO) → 6월·12월 마지막 거래일. 자료가 끝나는 반기는 마지막 거래일을 확정할 수 없어 뺀다."""
    last = {}
    for d in days:
        last[(d[:4], int(d[5:7]) > 6)] = d
    return [d for d in sorted(last.values()) if d[5:7] in ("06", "12") and d != days[-1]]


def members_on(schedule: list, day: str) -> list:
    """schedule = [(편입 기준일, 종목들)] 오름차순. 기준일 **다음** 거래일부터 적용한다(당일 종가 시총은 장 마감 뒤에 안다)."""
    cur = []
    for d, codes in schedule:
        if d >= day:
            break
        cur = codes
    return cur


def resume_factor(observed: float, ratio: float | None) -> float:
    """재개일(기준가 = 시가)의 보정 비율. observed = 기준가/전일 종가, ratio = 주식수 변화 배수. 나머지 차이는 실제 손익으로 남는다.

    - 주식수가 그대로거나 모르면 1
    - 늘었으면: 0.5 단위 배수는 액면분할(1/ratio), 어중간하면 증자(1)
    - 줄었으면: 정수분의 1은 감자·병합(1/ratio), 어중간하면 인적분할(1)
    주식수만으로 확정할 수 없으면 오류로 멈춘다 — 공시에서 기존 주주 1주 기준 비율을 확인해 DISCLOSED 에 적는다:
    어중간한 감소인데 1/ratio 에 더 가까운 날(차등감자·감자+증자), 분할·병합으로 풀면 시가가 이론가의 절반 아래인 날,
    이론가의 2배를 넘는 이익이 남는 날(거래소는 재개 시가를 평가가격의 50~200% 로 제한한다, 업무규정 시행세칙 별표 1).
    주식수가 그대로거나 늘어난 날의 큰 손실은 지우지 않고 남긴다.
    """
    f, unsure = 1.0, False
    if ratio is not None and abs(ratio - 1) >= SHARES_SAME:
        inv = 1 / ratio
        if ratio > 1:
            # 기준가가 그대로면 이미 권리락으로 보정된 신주의 상장일이다 — 분할이면 기준가가 바뀐다
            whole = abs(ratio * 2 - round(ratio * 2)) < 0.01 and observed != 1
        else:
            whole = round(inv) >= 2 and abs(inv / round(inv) - 1) < 0.01
            unsure = not whole and abs(math.log(observed / inv)) < abs(math.log(observed))
        if whole:
            f, unsure = inv, observed / inv < RESUME_RANGE[0]
    if unsure or observed / f > RESUME_RANGE[1]:
        raise ValueError(f"재개일 보정을 주식수로 확정할 수 없다: 관측 {observed:.3f} 주식수 ×{ratio}")
    return f


def adjust(rows: list, days: list | None = None) -> tuple:
    """한 종목의 날짜순 행(거래정지일 포함) → (수정 봉 목록, 사건 목록). days 는 전체 거래일(행이 빠진 날도 정지로 본다).

    봉: (날짜, 시가, 고가, 저가, 종가, 거래량, 거래대금). 거래량 0 인 날(정지·무거래)은 봉을 만들지 않는다 —
    백테스터는 봉이 없는 날 체결하지 않고, 0 인 시가·저가를 그대로 두면 손절이 헛발동한다.
    """
    factors, events, shares = [1.0], [], rows[0]["shares"]
    at = {d: i for i, d in enumerate(days or [])}
    for r in rows:
        if not r["close"]:
            raise ValueError(f"종가가 없다: {r['code']} {r['date']}")
    for prev, r in zip(rows, rows[1:]):
        if prev["volume"]:
            shares = prev["shares"]           # 주식수는 정지 중에 먼저 바뀔 수 있어 마지막 거래일(또는 마지막 보정일)과 비교한다
        f = 1.0
        if r["change"] is not None:
            base = r["close"] - r["change"]
            if base <= 0:
                raise ValueError(f"기준가가 0 이하다: {r['code']} {r['date']}")
            ratio = r["shares"] / shares if r["shares"] and shares else None
            halted = not prev["volume"] or (days is not None and at[r["date"]] - at[prev["date"]] > 1)
            observed, kind = base / prev["close"], "ex"
            f = observed
            if halted and r["volume"] and r["open"] == base:
                f = DISCLOSED.get((r["code"], r["date"])) or resume_factor(observed, ratio)
                kind = "resume_gap" if ratio is not None and abs(ratio - 1) < SHARES_SAME else "resume_change"
            if base != prev["close"] or f != 1:      # 감자 뒤 기준가가 우연히 전일 종가와 같은 날도 사건이다
                events.append({"code": r["code"], "date": r["date"], "observed": observed, "applied": f,
                               "shares_ratio": ratio, "kind": kind})
                shares = r["shares"]                 # 정지 중에 이미 보정했으면 재개일에 다시 보정하지 않는다
        elif r["close"] != prev["close"]:
            raise ValueError(f"대비가 없는데 종가가 바뀌었다: {r['code']} {r['date']}")
        factors.append(f)
    bars, m = [], 1.0
    for r, f in zip(reversed(rows), reversed(factors)):
        if r["volume"] and r["open"] and r["high"] and r["low"]:
            bars.append((r["date"], r["open"] * m, r["high"] * m, r["low"] * m, r["close"] * m,
                         r["volume"] / m, float(r["value"] or 0)))
        m *= f
    return bars[::-1], events


def compare_returns(a, b) -> tuple:
    """종가 Series 둘 → ([(일수익률이 다른 날, a 수익률, b 수익률)], 비교한 일수). 저가주는 반올림 오차(1원)를 허용한다."""
    idx = a.index.intersection(b.index)
    y = b.loc[idx].astype(float)
    y = y[y > 0]
    x = a.loc[y.index].astype(float)
    rx, ry = x.pct_change(), y.pct_change()
    diff = (rx - ry).abs()
    tol = (2 / y.shift(1)).clip(lower=CHECK_TOL)
    return [(str(d)[:10], float(rx[d]), float(ry[d])) for d in diff.index[diff > tol]], max(len(y) - 1, 0)


def intended(event: dict | None, ours: float, ref: float) -> bool:
    """재개일 손익을 일부러 남긴 차이인가 — 기준 자료에 (관측/적용) 배를 곱하면 우리 값이 되는 경우만."""
    return (event is not None and event["kind"] != "ex"
            and abs((1 + ours) - (1 + ref) * event["observed"] / event["applied"]) < 0.02)


def gate(mismatches: list, days: int, explained: dict) -> dict:
    """대조 관문. 보정 오류는 사건 하루에만 나므로 비율만 보면 전부 틀려도 통과한다 — 사건 날·큰 차이는 0건이어야 한다.

    mismatches = [{code, date, diff, kind, intended}], explained = {"종목 날짜": 사유} (기준 자료 쪽 오류로 확인된 날만 사람이 적는다).
    """
    open_ = [m for m in mismatches if not m["intended"] and (m["kind"] or m["diff"] >= CHECK_BIG)
             and not str(explained.get(f"{m['code']} {m['date']}") or "").strip()]
    share = len(mismatches) / days if days else None
    return {"days": days, "mismatch_days": len(mismatches), "share": share, "unexplained": open_,
            "pass": share is not None and share <= CHECK_MAX_SHARE and not open_}


def judge(main: dict, below_ma200: dict) -> dict:
    """사전 등록 규칙. main = pit/ladder_current 의 전체 지표, below_ma200 = {셀: 'MA200↓' 지표}."""
    t, rest = main.get("t_excess"), main.get("mean_excess_excl_top3")
    if t is None:
        edge = "판정 불가"
    elif t >= 2 and rest is not None and rest > 0:
        edge = "재검토 후보"
    elif t <= -2:
        edge = "지수 열위"
    else:
        edge = "미입증 유지"
    means = {c: m.get("mean_excess") for c, m in below_ma200.items()}
    positive = sum(1 for v in means.values() if v is not None and v > 0)
    if set(means) != set(CELLS) or means[MAIN_CELL] is None:
        hypo = "판정 불가"
    else:
        hypo = "가설 유지(입증 아님)" if means[MAIN_CELL] > 0 and positive >= 4 else "가설 폐기"
    return {"edge": edge, "ma200_below_hypothesis": hypo, "ma200_below_positive_cells": positive}


# ── 백테스터 연결 ─────────────────────────────────────────────────────────────

def attach(engine, frames: dict, schedule: list, last_listed: dict, days: list):
    """엔진 **인스턴스**의 입력만 바꾼다: 그날 편입돼 있고 그날 봉이 있는 종목만 신호 대상, 상장폐지 뒤 보유분은 마지막 종가로 청산."""
    import pandas as pd
    u = engine.universe
    stamps = {c: set(df.index) for c, df in frames.items()}
    u.ohlcv = frames
    u.load_ohlcv = lambda start, end: None
    engine._get_trading_days = lambda s, e: [d for d in map(pd.Timestamp, days)
                                             if pd.Timestamp(s) <= d <= pd.Timestamp(e)]
    signals, exits = engine._generate_signals, engine._check_exits

    def generate(day):
        ts = pd.Timestamp(day)
        # 봉이 없는 종목을 넘기면 백테스터가 마지막 봉(정지·폐지 전)으로 신호를 만들어 슬롯을 차지한다
        u.tickers = [c for c in members_on(schedule, day) if ts in stamps.get(c, ())]
        signals(day)

    def check_exits(day):
        held = engine.positions
        gone = {s: p for s, p in held.items() if p.remaining_quantity > 0 and last_listed[s] < day}
        if gone:
            n = len(engine.trades)
            engine.positions = gone
            engine._close_all(day)
            for t in engine.trades[n:]:
                t.reason = DELIST_REASON
            engine.positions = {s: p for s, p in held.items() if s not in gone}
        exits(day)

    engine._generate_signals, engine._check_exits = generate, check_exits


def install(engine, meta: dict, out: Path):
    """long_window_excess.run_cell 이 부른다. 대조 관문을 통과한 자료만 받는다."""
    import backtest_strategies as bt
    require_check(out)
    with open(meta["frames"], "rb") as f:
        raw = pickle.load(f)
    need = {c for _, codes in meta["schedule"] for c in codes}
    frames = {c: bt.BTIndicators.compute(raw.pop(c)) for c in sorted(need)}
    attach(engine, frames, meta["schedule"], meta["last_listed"], meta["days"])


# ── 명령 ──────────────────────────────────────────────────────────────────────

def require_check(out: Path):
    path = Path(out) / "check.json"
    if not path.exists() or not json.loads(path.read_text(encoding="utf-8"))["pass"]:
        raise SystemExit("check 를 통과하지 않았다 — 셀·판정을 진행하지 않는다")


def window() -> tuple:
    """7년 백테스트와 같은 구간(워밍업 시작 ~ 종료)."""
    from scripts.research.long_window_excess import dates
    warm, _, end = dates()
    return tuple(date(int(s[:4]), int(s[4:6]), int(s[6:])) for s in (warm, end))


def each_day(start: date, end: date, fetch):
    """평일마다 두 시장 행을 합쳐 (ISO 날짜, 행) 을 준다. 휴장일(빈 응답)은 건너뛴다."""
    day = start
    while day <= end:
        if day.weekday() < 5:
            got = {m: fetch(day, m) for m in krx_daily.ENDPOINTS}
            rows = [r for v in got.values() for r in v]
            if rows:
                if not all(got.values()):       # 한 시장만 비면 그날 다른 시장 종목이 '상장폐지'로 보인다
                    raise ValueError(f"한 시장의 응답만 비었다: {day}")
                if len({r["code"] for r in rows}) != len(rows):
                    raise ValueError(f"같은 날 종목코드가 겹친다: {day}")
                yield day.isoformat(), rows
        day += timedelta(days=1)


def cached_only(day, market):
    def refuse(url, headers):
        raise SystemExit(f"캐시에 없는 날: {market} {day} — collect 를 먼저 끝낸다")
    return krx_daily.fetch_day(day, market, "", get=refuse)


def collect(args):
    key, calls, n = krx_daily.load_key(), [], 0

    def fetch(day, market):
        before = len(calls)
        rows = krx_daily.fetch_day(day, market, key, calls=calls)
        if len(calls) > before:
            time.sleep(0.2)
        return rows
    for d, rows in each_day(*window(), fetch):
        n += 1
        if n % 50 == 0:
            print(f"{d} {len(rows)}종목 · 새 호출 {len(calls)}건", flush=True)
    print(f"거래일 {n}일 · 새 호출 {len(calls)}건")


def build(start: date, end: date, fetch) -> dict:
    """캐시를 두 번 훑는다: ① 거래일·편입 ② 편입된 적 있는 종목의 행만 모아 수정(전 종목을 한꺼번에 올리지 않는다)."""
    import numpy as np
    import pandas as pd
    days, month_end, alive = [], {}, set()
    for d, rows in each_day(start, end, fetch):
        days.append(d)
        if d[5:7] in ("06", "12"):
            month_end[d[:7]] = rows           # 그 달의 마지막 거래일 행만 남는다
        alive = {r["code"] for r in rows}
    by_day = {rows[0]["date"]: rows for rows in month_end.values()}
    reb = rebalance_days(days)
    schedules = {"pit": [(d, pick(by_day[d])) for d in reb],
                 "pit_survivor": [(d, pick(by_day[d], alive)) for d in reb]}
    union = {c: i for i, c in enumerate(sorted({c for s in schedules.values() for _, codes in s for c in codes}))}
    print(f"거래일 {len(days)}일 · 편입된 적 있는 종목 {len(union)}", flush=True)
    # 행을 dict 로 들고 있으면 2GB 안팎이라 운영 봇과 같은 호스트에서 위험하다 → (종목, 날짜, 항목) 배열 약 0.25GB. 결측은 NaN
    keep = ("open", "high", "low", "close", "change", "volume", "value", "shares")
    box = np.full((len(union), len(days), len(keep)), np.nan)
    listed = np.zeros((len(union), len(days)), dtype=bool)
    for i, (_, rows) in enumerate(each_day(start, end, fetch)):
        for r in rows:
            j = union.get(r["code"])
            if j is not None:
                box[j, i] = [np.nan if r[k] is None else r[k] for k in keep]
                listed[j, i] = True
    frames, events, last_listed = {}, [], {}
    for c, j in union.items():
        rows = [{"code": c, "date": days[i], **{k: None if v != v else v for k, v in zip(keep, box[j, i].tolist())}}
                for i in np.flatnonzero(listed[j])]
        last_listed[c] = rows[-1]["date"]
        bars, ev = adjust(rows, days)
        events += ev
        df = pd.DataFrame(bars, columns=["날짜", "시가", "고가", "저가", "종가", "거래량", "거래대금"])
        frames[c] = df.set_index(pd.DatetimeIndex(df.pop("날짜")))
    return {"days": days, "schedules": schedules, "frames": frames, "events": events, "last_listed": last_listed}


def same_calendar(days: list, bench_days) -> None:
    """장애로 빈 응답이 온 거래일은 휴장일처럼 보이고, 그날 수익률이 전 종목에서 사라진다 — KODEX200 거래일과 같아야 한다."""
    lost, extra = sorted(set(bench_days) - set(days)), sorted(set(days) - set(bench_days))
    if lost or extra:
        raise SystemExit(f"거래일이 KODEX200 과 다르다 — KRX 에 없는 날 {lost[:10]}(빈 응답 캐시면 지우고 다시 받는다) · "
                         f"KODEX200 에 없는 날 {extra[:10]}(벤치 파일 결측)")


def prep(args):
    from scripts.research.long_window_excess import read_closes
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "check.json").unlink(missing_ok=True)          # 새 자료에는 옛 대조 결과·사유를 쓰지 않는다
    if (out / "check_explained.json").exists():
        (out / "check_explained.json").replace(out / "check_explained.prev.json")
    start, end = window()
    b = build(start, end, cached_only)
    same_calendar(b["days"], [d for d in read_closes(BENCH_DIR / "kodex200_069500_fdr.csv")
                              if start.isoformat() <= d <= end.isoformat()])
    FRAMES.parent.mkdir(parents=True, exist_ok=True)
    with FRAMES.open("wb") as f:
        pickle.dump(b["frames"], f)
    for name in ("kodex200_069500_fdr.csv", "kospi_index.csv"):     # 벤치·지수는 11/17 재실행과 같은 파일
        shutil.copy(BENCH_DIR / name, out / name)
    outliers = json.loads((BENCH_DIR / "prep_g1.json").read_text(encoding="utf-8"))["kodex200_outliers_all"]
    for name, schedule in b["schedules"].items():
        codes = sorted({c for _, cs in schedule for c in cs})
        gone = [c for c in codes if b["last_listed"][c] < b["days"][-1]]
        meta = {"universe": name, "tickers": codes, "schedule": schedule, "days": b["days"], "frames": str(FRAMES),
                "last_listed": {c: b["last_listed"][c] for c in codes}, "kodex200_outliers_all": outliers,
                "delisted": gone, "events": [e for e in b["events"] if e["code"] in set(codes)]}
        (out / f"prep_{name}.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        kinds = [e["kind"] for e in meta["events"]]
        print(f"{name}: 편입 {len(codes)}종목(그중 종료일 전 상장폐지 {len(gone)}) · 재편성 {len(schedule)}회 · "
              f"사건 {({k: kinds.count(k) for k in sorted(set(kinds))})} · "
              f"재개일 15% 이상 변화 {sum(e['kind'] != 'ex' and abs(e['observed'] / e['applied'] - 1) >= 0.15 for e in meta['events'])}")
        for e in meta["events"]:         # 주식수가 바뀐 재개일은 분할·증자·감자·인적분할을 추정한 것이라 사람이 훑어본다
            if e["kind"] == "resume_change":
                print(f"  {e['code']} {e['date']} 주식수 ×{e['shares_ratio'] or 0:.3f} 관측 {e['observed']:.3f} 적용 {e['applied']:.3f}")


def check(args):
    """기존 pykrx 수정주가 캐시(저장소 밖)와 대조. 시세 호출 없음."""
    import backtest_strategies as bt
    with FRAMES.open("rb") as f:
        frames = pickle.load(f)
    out = Path(args.out)
    events = {(e["code"], e["date"]): e for u in ("pit", "pit_survivor")
             for e in json.loads((out / f"prep_{u}.json").read_text(encoding="utf-8"))["events"]}
    note = out / "check_explained.json"
    explained = json.loads(note.read_text(encoding="utf-8")) if note.exists() else {}
    start, end = (f"{d:%Y%m%d}" for d in window())
    total, bad, seen = 0, [], 0
    for c, df in frames.items():
        p = bt.CACHE_DIR / f"ohlcv_{c}_{start}_{end}.pkl"
        if not p.exists():
            continue
        with p.open("rb") as f:
            ref = pickle.load(f)
        seen += 1
        cut = [str(d)[:10] < AFTER_MARKET for d in df.index]
        miss, n = compare_returns(df["종가"][cut], ref["종가"])
        # 공식 종가(15:30)와 정의가 달라진 뒤로는 시가로 대조한다(직전 거래일의 시가부터)
        tail = df["시가"].iloc[max(sum(cut) - 1, 0):]
        more, m = compare_returns(tail, ref["시가"])
        miss, n = miss + more, n + m
        total += n
        for d, x, y in miss:
            e = events.get((c, d))
            bad.append({"code": c, "date": d, "diff": abs(x - y), "kind": e and e["kind"], "intended": intended(e, x, y)})
    res = gate(bad, total, explained)
    (out / "check.json").write_text(json.dumps({"codes": seen, **res, "mismatches": bad, "explained": explained},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"대조 {seen}종목 {total}일 · 불일치 {len(bad)}일(의도된 재개 손익 {sum(m['intended'] for m in bad)}) · 설명 안 된 사건일·큰 차이 {len(res['unexplained'])}건 "
          f"→ {'통과' if res['pass'] else '미통과'} (check.json)")
    if not res["pass"]:
        raise SystemExit(1)


def verdict(args):
    from scripts.research.long_window_excess import metrics
    out = Path(args.out)
    require_check(out)
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    missing = [n for u in ("pit", "pit_survivor") for c in CELLS if (n := f"{u}_{c}") not in summary]
    if missing:
        raise SystemExit(f"셀이 모자란다: {missing}")
    events = {}
    for e in json.loads((out / "prep_pit.json").read_text(encoding="utf-8"))["events"]:
        if e["kind"] == "resume_change":
            events.setdefault(e["code"], []).append(e["date"])
    table = {}
    for c in CELLS:
        a, s = (summary[f"{u}_{c}"]["groups"]["전체"] for u in ("pit", "pit_survivor"))
        rows = json.loads((out / f"pit_{c}" / "positions.json").read_text(encoding="utf-8"))
        crossed = [r for r in rows
                   if any(r["entry_date"] < d <= r["last_exit_date"] for d in events.get(r["symbol"], ()))]
        table[c] = {"pit": a, "pit_survivor": s, "survivor_minus_pit": s["mean_excess"] - a["mean_excess"],
                    "delisted_exits": sum(DELIST_REASON in r["reasons"] for r in rows),
                    "crossed_resume_change": len(crossed),
                    "pit_excl_crossed": metrics([r for r in rows if r not in crossed])}
    res = {"judge": judge(table[MAIN_CELL]["pit"],
                          {c: summary[f"pit_{c}"]["groups"].get("축 MA200↓", {}) for c in CELLS}), "cells": table}
    (out / "verdict.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res["judge"], ensure_ascii=False))
    for c, v in table.items():
        print(f"{c}: 시점정합 {v['pit']['mean_excess']:+.2%} / 생존만 {v['pit_survivor']['mean_excess']:+.2%} "
              f"/ 차 {v['survivor_minus_pit']:+.2%} · 폐지 청산 {v['delisted_exits']} · 감자·분할 재개 통과 {v['crossed_resume_change']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("phase", choices=["collect", "prep", "check", "verdict"])
    ap.add_argument("--out", default=str(OUT_DEFAULT))
    args = ap.parse_args()
    {"collect": collect, "prep": prep, "check": check, "verdict": verdict}[args.phase](args)


if __name__ == "__main__":
    main()
