#!/usr/bin/env python3
"""V11 — G1(장중 시장 방어)이 막은 후보의 사후 수익 판정(측정 전용, 오프라인).

계산 규칙의 정본은 docs/research/v11-regime-g1-preregistration-2026-11-18.md 2절이다. KIS 무접촉, 운영 잡이 아니다.
  obs    : V02 원장 → V02 창 1 종료일까지의 종목-일(그날 G1 이 관측된 스캔에서 75점 이상으로 처음 반환된 것) + 건수.
           수익은 계산하지 않는다 — 판독일 전 점검은 이 명령만 쓴다
  report : obs + 공개 일봉 → summary.json. 창이 안 찼거나 종료일의 5거래일 뒤 종가가 없으면 멈춘다.
           차단 종목-일이 100건·8거래일에 못 미치면 '판정 불가'와 건수만 적고 수익 통계를 계산하지 않는다
가격은 V02 판독의 prices 디렉터리를 그대로 쓴다(여기 종목은 V02 관측 종목의 부분집합). prices --start 는 첫 관측일의 전 거래일보다 앞이어야 한다.
"""
import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from decimal import Decimal
from statistics import mean

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from scripts.research.candidate_forward_excess import BENCH, COST, MAX_DAILY_MOVE, STOP, adjust_bench, load_bars  # noqa: E402
from scripts.research.candidate_ledger_readout import (  # noqa: E402
    ENTRY_SCORE, _digest, _num, build_obs, ledger_files, read_day, window_counts)
from scripts.research.team_rejudge import block_bootstrap, within_day, wmean  # noqa: E402

START = "2026-11-17"                    # V02 창 1 시작일(V06 배포 다음 거래일)
HORIZONS = (0, 1, 5)
PRIMARY = 5
MIN_BLOCKED, MIN_BLOCKED_DAYS = 100, 8  # 미달이면 '판정 불가'
RANGE_LO, RANGE_HI = Decimal("0.995"), Decimal("1.005")   # 진입가가 그날 보정 저가~고가를 벗어나면 기준이 어긋난 것이다
EX_DIST = Decimal("0.0005")             # 069500 보정계수가 전일과 이만큼 다르면 분배락일(분배금은 보통 0.2% 이상, 호가 반올림은 0.01% 미만)
BINS = (("> -0.5%", lambda w: w > -0.5), ("-1.0% 초과 -0.5% 이하", lambda w: -1.0 < w <= -0.5),
        ("-2.0% 초과 -1.0% 이하", lambda w: -2.0 < w <= -1.0), ("<= -2.0%", lambda w: w <= -2.0))


def build_g1_obs(ledger_dir, through, start=START):
    """원장 → {window_end, rows, stats}. 종료일은 V02 창 1의 window.end — 그 뒤 날짜는 넣지 않는다(2.2)."""
    end = window_counts(build_obs(ledger_dir, through, start)[0])["end"]
    c, rows, per_day = defaultdict(int), [], {}
    for day, path in ledger_files(ledger_dir, end if end is not None else through, start).items():
        scans, gates = read_day(path, day, c)
        chosen, missed = {}, {}
        for sid, r in scans:
            g = gates.get(sid, {}).get("regime")
            for x in r["candidates"]:
                sym, score = (x.get("symbol"), _num(x.get("score"))) if isinstance(x, dict) else (None, None)
                if not isinstance(sym, str) or score is None or score < ENTRY_SCORE or sym in chosen:
                    continue
                if g is None or g.get("observed") is not True:   # G1 이 돌지 않았거나 등락률 조회가 실패한 스캔
                    missed[sym] = "regime_unobserved" if g is not None else missed.get(sym, "no_gate_scan")
                    continue
                chosen[sym] = {"date": day, "symbol": sym, "t": r["at"], "scan_id": sid, "score": score, "ok": g.get("ok"),
                               "change_pct": _num(x.get("change_pct")),
                               "kospi_chg": _num(g.get("kospi_chg")), "kosdaq_chg": _num(g.get("kosdaq_chg"))}
        for sym, why in missed.items():
            c[f"excluded:{why}"] += sym not in chosen
        n = Counter()
        for o in chosen.values():
            k, q = o["kospi_chg"], o["kosdaq_chg"]
            if not isinstance(o["ok"], bool) or k is None or q is None:   # 기록 계약 위반 — 분류하지 않는다
                c["excluded:bad_gate_row"] += 1
                continue
            o["blocked"], o["weighted"] = not o.pop("ok"), k * 0.6 + q * 0.4   # G1 이 쓴 식 그대로
            c["policy_mismatch"] += o["blocked"] != (o["weighted"] <= -1.0 or k <= -2.5 or q <= -2.5)
            rows.append(o)
            n[o["blocked"]] += 1
        per_day[day] = {"blocked": n[True], "passed": n[False]}
    blocked = [o for o in rows if o["blocked"]]
    return {"schema": "v11-g1-1", "start": start, "window_end": end, "rows": rows, "stats": {
        "days": len(per_day), "blocked": len(blocked), "blocked_days": len({o["date"] for o in blocked}),
        "passed": len(rows) - len(blocked), "change_pct_missing": sum(o["change_pct"] is None for o in rows),
        **{k: c[k] for k in ("excluded:no_gate_scan", "excluded:regime_unobserved", "excluded:bad_gate_row", "policy_mismatch",
                             "skipped_lines", "bad_scans", "orphan_gates", "error_rows", "unknown_rows")}, "per_day": per_day}}


def entry_price(bars, prev, o):
    """진입가 = 보정 일봉 전일 종가 × (1 + 스캔 등락률) (2.3). 반환 (가격, None) 또는 (None, 제외 사유)."""
    if o["change_pct"] is None:
        return None, "no_change_pct"
    if prev not in bars:
        return None, "no_prev_close"
    if o["date"] not in bars:
        return None, "no_entry_bar"
    px = bars[prev][3] * (1 + Decimal(str(o["change_pct"])) / 100)
    _o, high, low, _c = bars[o["date"]]
    return (px, None) if low * RANGE_LO <= px <= high * RANGE_HI else (None, "entry_out_of_range")


def outcome(bars, bench, cal, i, px, o, ex_dates):
    """{net{h}, excess{h}, stop_hit}. 결과일 봉이 없는 보유 기간은 키를 넣지 않는다(0으로 채우지 않는다)."""
    v, kospi = {}, 1 + Decimal(str(o["kospi_chg"])) / 100
    for h in HORIZONS:
        d = cal[i + h]
        if d not in bars:
            continue
        net = bars[d][3] / px - 1 - COST
        v[f"net{h}"] = float(net)
        if o["date"] not in ex_dates:
            v[f"excess{h}"] = float(net - (bench[d][3] / bench[cal[i - 1]][3] / kospi - 1))
    # 손절 클립은 D+1부터의 저가만 본다 — 진입일 스캔 뒤의 저가는 일봉으로 알 수 없다
    v["stop_hit"] = any(bars[d][2] <= px * (1 - STOP) for d in cal[i + 1:i + PRIMARY + 1] if d in bars)
    return v


def group_stat(rows, key):
    """종목-일 단순 평균 + 날짜 단위 원형 블록 부트스트랩 95% 구간(날짜 평균을 건수로 가중하면 단순 평균과 같다)."""
    by = defaultdict(list)
    for o, v in rows:
        if key in v:
            by[o["date"]].append(v[key])
    parts = [(d, mean(xs), len(xs)) for d, xs in sorted(by.items())]
    return {"n": sum(p[2] for p in parts), "days": len(parts), "mean": wmean(parts), "ci95": list(block_bootstrap(parts))}


def verdict(blocked, passed):
    """2.4 판정표. 표본 미달은 judge 가 먼저 거른다."""
    (lo, hi), m = blocked["ci95"], blocked["mean"]
    if m < 0 and hi < 0:
        return "차단이 손실을 피했다"
    if m > 0 and lo > 0 and passed["mean"] is not None and m >= passed["mean"]:
        return "차단이 기회를 잃었다"
    return "미입증"


def judge(rows):
    """rows=[(obs, outcome)]. 최소 표본은 주 지표(D+5 순수익)를 실제로 잴 수 있는 차단 종목-일로 센다."""
    groups = {"blocked": [r for r in rows if r[0]["blocked"]], "passed": [r for r in rows if not r[0]["blocked"]]}
    key = f"net{PRIMARY}"
    n = {g: {"n": sum(key in v for _o, v in xs), "days": len({o["date"] for o, v in xs if key in v})} for g, xs in groups.items()}
    if n["blocked"]["n"] < MIN_BLOCKED or n["blocked"]["days"] < MIN_BLOCKED_DAYS:
        return {"primary": {**n, "verdict": "판정 불가"}}   # 여기서 멈춘다 — 창 2를 더해 다시 보므로 수익을 먼저 보지 않는다
    tables = {f"{k}{h}": {g: group_stat(xs, f"{k}{h}") for g, xs in groups.items()} for k in ("net", "excess") for h in HORIZONS}
    main_table = tables.pop(key)
    diffs = [(d, x, 1) for d, x, _w in within_day([(o["date"], o["blocked"], v) for o, v in rows], key)]   # 날짜별 차이의 단순 평균
    bins = {}
    for name, fn in BINS:
        xs = [(o, v[key]) for o, v in rows if key in v and fn(o["weighted"])]
        bins[name] = {"n": len(xs), "blocked": sum(o["blocked"] for o, _x in xs), "days": len({o["date"] for o, _x in xs}),
                      "mean": mean(x for _o, x in xs) if xs else None}
    stops = {g: [v["stop_hit"] for _o, v in xs if key in v] for g, xs in groups.items()}
    return {"primary": {**main_table, "verdict": verdict(main_table["blocked"], main_table["passed"])},
            "auxiliary": {"tables": tables, "weighted_change_bins": bins,
                          "same_day": {"days": len(diffs), "diff": wmean(diffs), "ci95": list(block_bootstrap(diffs))},
                          "stop_hit_rate": {g: mean(map(float, xs)) if xs else None for g, xs in stops.items()}}}


def report(doc, price_dir, bench_adjust, through, allow_partial=False):
    end, rows = doc["window_end"], doc["rows"]
    if end is None:
        raise SystemExit("V02 창 1이 아직 차지 않았다 — 수익을 계산하지 않는다")
    if any(not doc["start"] <= o["date"] <= end for o in rows):
        raise SystemExit(f"판독 창({doc['start']}~{end}) 밖의 관측이 있다 — obs 를 다시 만든다")
    raw = load_bars(os.path.join(price_dir, f"{BENCH}.csv"))
    bench = adjust_bench(raw, bench_adjust, through)
    cal = sorted(bench)
    pos = {d: i for i, d in enumerate(cal)}
    if end not in pos or pos[end] + PRIMARY != len(cal) - 1 or cal[-1] != through:   # 이르면 엿보기, 늦으면 등록한 종료일이 아니다
        raise SystemExit(f"--through 는 창 종료일 {end} 의 {PRIMARY}거래일 뒤여야 하고 벤치마크가 그날까지 있어야 한다"
                         f"(지금 마지막 거래일 {cal[-1]}, --through {through})")
    off = sorted({o["date"] for o in rows if pos.get(o["date"], 0) < 1})
    if off:
        raise SystemExit(f"벤치마크 달력에 없거나 전 거래일이 없는 관측일: {off[:5]}")
    first = {}
    for o in rows:
        first[o["symbol"]] = min(first.get(o["symbol"], o["date"]), o["date"])
    missing = sorted(s for s in first if not os.path.exists(os.path.join(price_dir, f"{s}.csv")))
    if missing:
        raise SystemExit(f"가격 파일 없는 종목 {len(missing)}개: {missing[:10]} — V02 판독의 prices 를 다시 실행한다")
    cache = {s: {d: v for d, v in load_bars(os.path.join(price_dir, f"{s}.csv")).items() if d <= through} for s in first}
    partial = sorted(s for s, b in cache.items() if not b or max(b) < cal[-1] or min(b) > cal[pos[first[s]] - 1])
    if partial and not allow_partial:   # 짧은 캐시를 조용히 제외 건수로 흡수하지 않는다(V01·V02 와 같은 계약)
        raise SystemExit(f"가격 캐시가 전 거래일~{through} 를 덮지 못하는 종목 {len(partial)}개: {partial[:10]} — "
                         "prices 를 새 디렉터리로 다시 받거나, 거래정지·신규상장·상장폐지가 맞으면 --allow-partial-prices 로 명시한다")
    factor = {d: bench[d][3] / raw[d][3] for d in cal}
    ex_dates = {b for a, b in zip(cal, cal[1:]) if abs(factor[b] / factor[a] - 1) > EX_DIST}
    excluded, kept, jumps = Counter(), [], 0
    for o in rows:
        b, i = cache[o["symbol"]], pos[o["date"]]
        px, why = entry_price(b, cal[i - 1], o)
        if px is None:
            excluded[f"{'blocked' if o['blocked'] else 'passed'}:{why}"] += 1
            continue
        v = outcome(b, bench, cal, i, px, o, ex_dates)
        for h in HORIZONS:
            if f"net{h}" not in v:
                excluded[f"{'blocked' if o['blocked'] else 'passed'}:h{h}_no_result_bar"] += 1
        span = [b[d][3] for d in cal[i - 1:i + PRIMARY + 1] if d in b]
        jumps += any(abs(y / x - 1) > MAX_DAILY_MOVE for x, y in zip(span, span[1:]))
        kept.append((o, v))
    return {"schema": "v11-g1-1", "window": {"start": doc["start"], "end": end}, "through": through,
            "inputs": {"obs_sha256": _digest(rows), "prices_sha256": _digest(
                {BENCH: sorted(bench.items()), **{s: sorted(b.items()) for s, b in cache.items()}})},
            "obs_stats": {k: v for k, v in doc["stats"].items() if k != "per_day"}, "excluded": dict(sorted(excluded.items())),
            "partial_price_symbols": partial, "ex_distribution_days": sorted(ex_dates & {o["date"] for o in rows}),
            "daily_move_over_35pct": jumps,   # 자료 오류 의심 건수 — 사전 등록에 없는 제외라 빼지 않고 보고만 한다
            **judge(kept)}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a, b = sub.add_parser("obs"), sub.add_parser("report")
    a.add_argument("--ledger-dir", required=True)
    b.add_argument("--obs", required=True)
    b.add_argument("--price-dir", required=True)
    b.add_argument("--bench-adjust", required=True, help="KIS 수정 종가 CSV(date, close) — 벤치마크 분배금 보정")
    b.add_argument("--allow-partial-prices", action="store_true")
    a.add_argument("--through", required=True, help="원장을 읽을 마지막 날 YYYY-MM-DD — 관측은 V02 창 1 종료일에서 끊는다")
    b.add_argument("--through", required=True, help="창 종료일의 5거래일 뒤 YYYY-MM-DD")
    for x in (a, b):
        x.add_argument("--out", required=True)
    args = p.parse_args()
    if args.cmd == "obs":
        out = build_g1_obs(args.ledger_dir, args.through)
        shown = {"window_end": out["window_end"], **out["stats"]}
    else:
        with open(args.obs) as f:
            out = report(json.load(f), args.price_dir, args.bench_adjust, args.through, args.allow_partial_prices)
        shown = {"verdict": out["primary"]["verdict"], **{g: out["primary"][g] for g in ("blocked", "passed")}}
    with open(args.out, "w") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(shown, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
