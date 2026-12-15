"""V11 G1 판정(scripts/research/g1_regime_readout.py) — 사전 등록 2절의 관측 선택·수익 정의·판정 규칙을 합성 자료로 고정한다."""
import json
from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from scripts.research import g1_regime_readout as g

START = "2026-11-17"


def _days(n, start=START):
    d, out = date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _scan(day, hm, cands, regime=None, sid=None):
    """원장 행 1~2개. cands={종목: (점수, 등락률)}, regime=(ok, observed, kospi, kosdaq)."""
    sid, at = sid or f"{day}-{hm}", f"{day}T{hm}:00"
    rows = [{"kind": "scan", "schema": "candidate-ledger-v1", "scan_id": sid, "at": at, "session": "regular",
             "candidates": [{"symbol": s, "score": sc, "change_pct": ch} for s, (sc, ch) in cands.items()]}]
    if regime is not None:
        ok, seen, k, q = regime
        rows.append({"kind": "gate", "gate": "regime", "scan_id": sid, "at": at, "ok": ok, "observed": seen,
                     "kospi_chg": k, "kosdaq_chg": q})
    return rows


def _ledger(tmp_path, rows):
    tmp_path.mkdir(exist_ok=True)
    by = {}
    for r in rows:
        by.setdefault(r["at"][:10], []).append(r)
    for day, rs in by.items():
        (tmp_path / f"candidates_{day.replace('-', '')}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rs))
    return str(tmp_path)


def test_first_observed_scan_at_75_decides_group(tmp_path):
    d = START
    led = _ledger(tmp_path, [
        *_scan(d, "08:10", {"A": (90, 1.0), "E": (80, 1.0)}),                                    # 장전 — G1 행 없음
        *_scan(d, "09:20", {"A": (80, -1.5), "B": (74, 0.0), "F": (88, 0.0)}, (False, True, -1.5, -1.0)),
        *_scan(d, "09:40", {"C": (95, 0.0), "F": (88, 0.0)}, (True, False, None, 0.3)),           # 등락률 조회 실패
        *_scan(d, "10:00", {"A": (99, 2.0), "B": (76, 0.5)}, (True, True, 0.2, 0.1)),
    ])
    doc = g.build_g1_obs(led, d)
    rows = {o["symbol"]: o for o in doc["rows"]}
    assert doc["window_end"] is None and set(rows) == {"A", "B", "F"}
    a = rows["A"]                                    # 먼저 차단되고 나중에 통과 → 차단. 점수·등락률은 그 스캔 것
    assert a["blocked"] is True and a["score"] == 80 and a["change_pct"] == -1.5 and a["t"].endswith("09:20:00")
    assert a["weighted"] == pytest.approx(-1.3) and "ok" not in a
    assert rows["B"]["blocked"] is False and rows["B"]["score"] == 76   # 75점 미만 스캔은 건너뛴다
    st = doc["stats"]
    assert (st["blocked"], st["passed"], st["blocked_days"]) == (2, 1, 1)
    assert st["excluded:no_gate_scan"] == 1 and st["excluded:regime_unobserved"] == 1   # E, C
    assert st["policy_mismatch"] == 0 and st["per_day"] == {d: {"blocked": 2, "passed": 1}}


def test_window_stops_at_v02_end(tmp_path):
    days = _days(17)
    cands = {f"{i:06d}": (76 + i, 0.0) for i in range(20)}        # 하루 20종목 — 15일째에 300종목-일·3분위 15일
    led = _ledger(tmp_path, [r for d in days for r in _scan(d, "09:30", cands, (True, True, 0.0, 0.0))])
    doc = g.build_g1_obs(led, days[-1])
    assert doc["window_end"] == days[14] and max(o["date"] for o in doc["rows"]) == days[14]
    assert doc["stats"]["days"] == 15 and len(doc["rows"]) == 300


def _bar(c, low=None, high=None):
    c = D(str(c))
    return (c, D(str(high)) if high is not None else c, D(str(low)) if low is not None else c, c)


def test_entry_price_from_adjusted_prev_close():
    o = {"date": "d1", "change_pct": -2.0}
    bars = {"d0": _bar(100), "d1": _bar(99, low=97, high=101)}
    assert g.entry_price(bars, "d0", o) == (D("98"), None)                                   # 원장의 price 는 쓰지 않는다
    assert g.entry_price(bars, "d0", {**o, "change_pct": None})[1] == "no_change_pct"
    assert g.entry_price({"d1": bars["d1"]}, "d0", o)[1] == "no_prev_close"
    assert g.entry_price({"d0": bars["d0"]}, "d0", o)[1] == "no_entry_bar"
    assert g.entry_price(bars, "d0", {**o, "change_pct": -5.0})[1] == "entry_out_of_range"    # 95 < 97×0.995
    assert g.entry_price(bars, "d0", {**o, "change_pct": -3.4})[0] == D("96.6")               # 허용폭 안


def test_outcome_net_excess_and_stop():
    cal = [f"d{i}" for i in range(7)]
    bars = {d: _bar(c) for d, c in zip(cal, (100, 99, 103, 100, 100, 100, 110))}
    bars["d1"] = _bar(99, low=80)                                     # 진입일 저가는 손절 클립에 쓰지 않는다
    bench = {d: _bar(c) for d, c in zip(cal, (200, 198, 200, 200, 200, 200, 202))}
    o = {"date": "d1", "kospi_chg": -2.0}
    v = g.outcome(bars, bench, cal, 1, D("100"), o, set())
    assert v["net0"] == pytest.approx(-0.01 - 0.00227) and v["net1"] == pytest.approx(0.03 - 0.00227)
    assert v["net5"] == pytest.approx(0.10 - 0.00227)
    assert v["excess5"] == pytest.approx(0.10 - 0.00227 - ((202 / 200) / 0.98 - 1)) and v["stop_hit"] is False
    assert "excess5" not in g.outcome(bars, bench, cal, 1, D("100"), o, {"d1"})                # 분배락일은 초과수익에서만 뺀다
    halted = {d: b for d, b in bars.items() if d != "d6"}
    assert "net5" not in g.outcome(halted, bench, cal, 1, D("100"), o, set())                  # 0으로 채우지 않는다
    assert g.outcome({**bars, "d6": _bar(110, low=95)}, bench, cal, 1, D("100"), o, set())["stop_hit"] is True


def _rows(blocked_mean, passed_mean, days=10, per_day=10, noise=0.0):
    out = []
    for i in range(days):
        for j in range(per_day):
            for b, m in ((True, blocked_mean), (False, passed_mean)):
                x = m + noise * (1 if i % 2 else -1)
                v = {f"{k}{h}": x for k in ("net", "excess") for h in g.HORIZONS}
                out.append(({"date": f"d{i:02d}", "blocked": b, "weighted": -1.5 if b else 0.2}, {**v, "stop_hit": j == 0}))
    return out


@pytest.mark.parametrize("blocked,passed,noise,expected", [
    (-0.02, 0.01, 0.0, "차단이 손실을 피했다"),
    (0.02, 0.01, 0.0, "차단이 기회를 잃었다"),
    (0.02, 0.03, 0.0, "미입증"),                  # 구간은 양(+)이지만 통과 집단보다 낮다
    (-0.002, 0.01, 0.05, "미입증"),               # 구간이 0을 포함
])
def test_judge_verdicts(blocked, passed, noise, expected):
    j = g.judge(_rows(blocked, passed, noise=noise))
    assert j["primary"]["verdict"] == expected and j["primary"]["blocked"]["n"] == 100
    assert j["auxiliary"]["same_day"]["diff"] == pytest.approx(blocked - passed)
    assert j["auxiliary"]["weighted_change_bins"]["-2.0% 초과 -1.0% 이하"]["n"] == 100
    assert j["auxiliary"]["stop_hit_rate"] == {"blocked": pytest.approx(0.1), "passed": pytest.approx(0.1)}


@pytest.mark.parametrize("days,per_day", [(11, 9), (7, 20)])      # 99건·11일 / 140건·7일
def test_judge_withholds_returns_below_minimum(days, per_day):
    j = g.judge(_rows(-0.02, 0.01, days=days, per_day=per_day))
    assert j["primary"]["verdict"] == "판정 불가" and "auxiliary" not in j and "mean" not in json.dumps(j)


def test_group_mean_is_symbol_day_mean():
    rows = [({"date": "a"}, {"net5": 0.1})] * 3 + [({"date": "b"}, {"net5": -0.1})]
    assert g.group_stat(rows, "net5")["mean"] == pytest.approx(0.05)   # 날짜 평균의 평균(0.0)이 아니다


@pytest.mark.parametrize("w,name", [(-0.49, 0), (-0.5, 1), (-0.99, 1), (-1.0, 2), (-1.99, 2), (-2.0, 3)])
def test_bins_are_exclusive(w, name):
    assert [i for i, (_n, fn) in enumerate(g.BINS) if fn(w)] == [name]


@pytest.fixture
def world(tmp_path):
    """차단 10종목 × 12일 + 통과 10종목. 가격은 전 종목 같고 벤치마크는 중간에 분배락이 하루 있다."""
    cal = _days(22, "2026-11-16")
    end = cal[12]
    rows = [{"date": d, "symbol": f"{s:06d}", "t": f"{d}T09:30:00", "scan_id": d, "score": 80, "change_pct": 0.0,
             "kospi_chg": -1.0, "kosdaq_chg": -1.0, "blocked": s < 10, "weighted": -1.0} for d in cal[1:13] for s in range(20)]
    doc = {"schema": "v11-g1-1", "start": START, "window_end": end, "rows": rows, "stats": {"per_day": {}}}
    pdir = tmp_path / "px"
    pdir.mkdir()

    def write(name, closes):
        (pdir / f"{name}.csv").write_text("date,open,high,low,close\n" + "".join(f"{d},{c},{c},{c},{c}\n" for d, c in closes.items()))
    for s in range(20):
        write(f"{s:06d}", {d: 100 for d in cal})
    write(g.BENCH, {d: 100 for d in cal})
    adj = tmp_path / "adj.csv"
    adj.write_text("date,close\n" + "".join(f"{d},{99.5 if i < 5 else 100}\n" for i, d in enumerate(cal)))   # cal[5] 가 분배락일
    return doc, str(pdir), str(adj), cal, write


def test_report_end_to_end(world):
    doc, pdir, adj, cal, write = world
    out = g.report(doc, pdir, adj, cal[17])
    assert out["primary"]["verdict"] == "차단이 손실을 피했다"          # 가격이 그대로라 비용만큼 손실
    assert out["primary"]["blocked"]["mean"] == pytest.approx(-0.00227) and out["primary"]["blocked"]["n"] == 120
    assert out["ex_distribution_days"] == [cal[5]]
    assert out["auxiliary"]["tables"]["excess5"]["blocked"]["n"] == 110   # 분배락일 10종목만 빠진다
    before = out["inputs"]["prices_sha256"]
    write("000000", {**{d: 100 for d in cal}, cal[21]: 500})              # 종료일 뒤 가격은 결과를 바꾸지 않는다
    assert g.report(doc, pdir, adj, cal[17])["inputs"]["prices_sha256"] == before


@pytest.mark.parametrize("idx", [16, 18])
def test_report_refuses_other_end_dates(world, idx):
    doc, pdir, adj, cal, _w = world
    with pytest.raises(SystemExit, match="5거래일"):
        g.report(doc, pdir, adj, cal[idx])


def test_report_refuses_open_window_outside_rows_and_short_cache(world):
    doc, pdir, adj, cal, write = world
    with pytest.raises(SystemExit, match="차지 않았다"):
        g.report({**doc, "window_end": None}, pdir, adj, cal[17])
    with pytest.raises(SystemExit, match="밖의 관측"):
        g.report({**doc, "window_end": cal[11]}, pdir, adj, cal[16])
    write("000003", {d: 100 for d in cal[:15]})                           # 결과일 전에 끊긴 캐시
    with pytest.raises(SystemExit, match="덮지 못하는"):
        g.report(doc, pdir, adj, cal[17])
    out = g.report(doc, pdir, adj, cal[17], allow_partial=True)
    assert out["partial_price_symbols"] == ["000003"] and out["excluded"]["blocked:h5_no_result_bar"] == 3
