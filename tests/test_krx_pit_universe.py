"""KRX 시점 정합 종목 구성 — 편입 규칙·수정주가·재개 갭·상장폐지 청산·판정 규칙. 합성 자료만 쓴다(네트워크·운영 캐시 무접촉)."""
import importlib.util
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from scripts.research import krx_pit_universe as u

ROOT = Path(__file__).resolve().parent.parent


def _load_bt():
    spec = importlib.util.spec_from_file_location("_bt_for_krx_pit_test", ROOT / "scripts" / "backtest_strategies.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def row(day, close, change=0, *, open_=None, volume=1000, shares=100, code="000010", name="가나", mktcap=2e11):
    o = close if open_ is None else open_
    return {"date": day, "code": code, "name": name, "open": o, "high": max(o, close), "low": min(o, close),
            "close": close, "change": change, "volume": volume, "value": close * volume, "shares": shares,
            "mktcap": mktcap}


# ── 편입 ──────────────────────────────────────────────────────────────────────

def test_pick_applies_listing_rule_of_that_day():
    rows = [row("d", 1, code="000010", mktcap=3e11), row("d", 1, code="000020", mktcap=4e11),
            row("d", 1, code="000025", mktcap=4e11),                          # 우선주
            row("d", 1, code="000030", name="가나스팩3호"), row("d", 1, code="000040", name="가나리츠"),
            row("d", 1, code="000050", mktcap=9e10), row("d", 1, code="000060", mktcap=6e12),
            row("d", 1, code="000070", mktcap=None), row("d", 1, code="0001A0", mktcap=5e12)]
    assert u.pick(rows) == ["0001A0", "000020", "000010"]
    assert u.pick(rows, {"000010", "000050"}) == ["000010"]                    # 생존 종목만: 순위를 매기기 전에 거른다


def test_membership_starts_the_day_after_rebalance():
    days = ["2024-06-27", "2024-06-28", "2024-07-01", "2024-12-30", "2025-01-02", "2025-06-27", "2025-09-26"]
    assert u.rebalance_days(days) == ["2024-06-28", "2024-12-30", "2025-06-27"]
    assert u.rebalance_days(days[:-1]) == ["2024-06-28", "2024-12-30"]         # 자료가 끝난 날은 반기 마지막이라 확정 못 한다
    sched = [("2024-06-28", ["A"]), ("2024-12-30", ["B"])]
    assert [u.members_on(sched, d) for d in ("2024-06-28", "2024-07-01", "2024-12-30", "2025-01-02")] == [
        [], ["A"], ["A"], ["B"]]


# ── 수정주가 ──────────────────────────────────────────────────────────────────

def closes(rows, days=None):
    bars, events = u.adjust(rows, days)
    return [b[4] for b in bars], [e["kind"] for e in events]


def test_split_after_halt_is_adjusted_and_halt_days_have_no_bar():
    # 50:1 분할(정지 3일 뒤 재개, 주식수는 정지 중에 먼저 바뀜). 실제 움직임은 −2%
    rows = [row("2018-04-27", 50000, shares=100), row("2018-04-30", 50000, open_=0, volume=0, shares=100),
            row("2018-05-03", 50000, open_=0, volume=0, shares=5000),
            row("2018-05-04", 980, -20, open_=1000, shares=5000)]
    got, kinds = closes(rows)
    assert got == pytest.approx([1000, 980]) and kinds == ["resume_change"]
    bars, _ = u.adjust(rows)
    assert bars[0][5] == pytest.approx(1000 * 50)                              # 거래량은 반대로 늘린다


def test_rights_issue_ex_date_is_adjusted():
    got, kinds = closes([row("a", 10000), row("b", 9000, -500, open_=9300)])   # 기준가 9,500
    assert got == pytest.approx([9500, 9000]) and kinds == ["ex"]


def test_resumption_crash_is_a_real_loss_not_an_adjustment():
    # 정지 뒤 재개일: KRX 기준가 = 그날 시가(4,000) → 대비 +100. 실제로는 10,000 → 4,100
    rows = [row("a", 10000), row("b", 10000, open_=0, volume=0), row("c", 4100, 100, open_=4000)]
    got, kinds = closes(rows)
    assert got == pytest.approx([10000, 4100]) and kinds == ["resume_gap"]


def test_crash_survives_when_krx_omits_halted_rows():
    rows = [row("a", 10000), row("c", 4100, 100, open_=4000)]
    got, kinds = closes(rows, ["a", "b", "c"])
    assert got == pytest.approx([10000, 4100]) and kinds == ["resume_gap"]


def test_half_value_after_two_to_one_reduction_is_a_loss_even_if_price_is_unchanged():
    rows = [row("a", 1000, shares=200), row("b", 1000, open_=0, volume=0, shares=200), row("c", 1000, 0, shares=100)]
    got, kinds = closes(rows)
    assert got == pytest.approx([2000, 1000]) and kinds == ["resume_change"]


def test_split_already_adjusted_during_halt_is_not_adjusted_twice():
    rows = [row("a", 5000, shares=100), row("b", 1000, 0, open_=0, volume=0, shares=500), row("c", 1010, 10, open_=1000, shares=500)]
    got, kinds = closes(rows)
    assert got == pytest.approx([1000, 1010]) and kinds == ["ex"]


@pytest.mark.parametrize("observed,ratio,want", [
    (0.4, 1.0, 1), (0.4, None, 1),          # 주식수 그대로·모름 → 폭락은 손익
    (0.4, 1.2, 1), (0.4, 3.17, 1),          # 정지 중 증자 → 폭락은 손익
    (0.21, 5.0, 0.2), (0.45, 2.5, 0.4),     # 액면분할
    (1.0, 2.0, 1),                          # 무상증자 신주가 정지 중 상장(권리락은 이미 보정) → 유령 +100% 금지
    (6.0, 0.1, 10), (1.0, 0.5, 2), (1.65, 1 / 3, 3),      # 감자: 이론가보다 낮게 재개한 만큼 손실이 남는다
    (0.95, 0.7, 1), (1.2, 0.37, 1),         # 인적분할(주당 가치 유지)
])
def test_resume_factor(observed, ratio, want):
    assert u.resume_factor(observed, ratio) == pytest.approx(want)


@pytest.mark.parametrize("observed,ratio", [
    (2.4, 0.4), (6.05, 0.137),              # 어중간한 감소 + 기준가 상승: 2.5:1 감자인지 차등감자인지 모른다
    (0.851, 1 / 5.992), (0.5, 0.503),       # 정수분의 1이지만 병합이면 불가능한 가격: 인적분할·유상감자
    (0.2, 2.0), (7.7, 1.131), (2.5, None),  # 2배 출자전환 폭락 / 감자+증자 / 주식수 결측
])
def test_unresolvable_resume_day_stops(observed, ratio):
    with pytest.raises(ValueError, match="확정할 수 없다"):
        u.resume_factor(observed, ratio)


def test_disclosed_ratio_is_used_for_unresolvable_day(monkeypatch):
    rows = [row("a", 1000, shares=1000), row("b", 1000, open_=0, volume=0, shares=1131), row("c", 7000, -700, open_=7700, shares=1131)]
    with pytest.raises(ValueError, match="확정할 수 없다"):
        u.adjust(rows)
    monkeypatch.setitem(u.DISCLOSED, (rows[0]["code"], "c"), 8.0)
    assert closes(rows)[0] == pytest.approx([8000, 7000])


def test_normal_days_are_untouched_and_unknown_base_is_refused():
    assert closes([row("a", 100), row("b", 110, 10), row("c", 99, -11)]) == ([100, 110, 99], [])
    assert closes([row("a", 100), row("b", 100, None, open_=None, volume=0)])[0] == [100]
    with pytest.raises(ValueError):
        u.adjust([row("a", 100), row("b", 110, None)])
    with pytest.raises(ValueError):
        u.adjust([row("a", 100), {**row("b", 100), "close": None}])


def test_compare_returns_flags_unadjusted_split_only():
    idx = pd.bdate_range("2024-01-01", periods=4)
    ref = pd.Series([1000, 1010, 1000, 1020], index=idx)
    assert u.compare_returns(ref * 1.0003, ref) == ([], 3)
    bad, n = u.compare_returns(pd.Series([2000, 2020, 1000, 1020], index=idx), ref)
    assert [d for d, *_ in bad] == ["2024-01-03"] and n == 3


def test_gate_needs_every_event_day_and_big_gap_explained():
    small = {"code": "A", "date": "d1", "diff": 0.006, "kind": None, "intended": False}
    event = {"code": "B", "date": "d2", "diff": 0.02, "kind": "ex", "intended": False}
    big = {"code": "C", "date": "d3", "diff": 0.98, "kind": None, "intended": False}
    assert u.gate([small], 10000, {})["pass"] and not u.gate([small], 500, {})["pass"]
    assert not u.gate([event], 700000, {})["pass"] and not u.gate([big], 700000, {})["pass"]
    assert not u.gate([big], 700000, {"C d3": " "})["pass"]
    assert u.gate([event, big], 700000, {"B d2": "기준 자료 누락", "C d3": "기준 자료 누락"})["pass"]
    assert not u.gate([], 0, {})["pass"]
    # 재개 시가 4,000(전일 10,000)·종가 4,100: 우리 −59%, 기준 자료 +2.5% → 일부러 남긴 차이
    e = {"kind": "resume_gap", "observed": 0.4, "applied": 1.0}
    assert u.intended(e, -0.59, 0.025) and not u.intended(e, -0.2, 0.025)
    assert not u.intended({**e, "kind": "ex"}, -0.59, 0.025) and not u.intended(None, 0.1, 0.0)
    assert u.gate([{**big, "kind": "resume_gap", "intended": True}], 700000, {})["pass"]


def test_cells_need_a_passed_check_and_full_calendar(tmp_path):
    with pytest.raises(SystemExit):
        u.require_check(tmp_path)
    (tmp_path / "check.json").write_text('{"pass": false}', encoding="utf-8")
    with pytest.raises(SystemExit):
        u.require_check(tmp_path)
    (tmp_path / "check.json").write_text('{"pass": true}', encoding="utf-8")
    u.require_check(tmp_path)
    u.same_calendar(["a", "b"], ["a", "b"])
    with pytest.raises(SystemExit):
        u.same_calendar(["a"], ["a", "b"])


# ── 자료 → 백테스터 ───────────────────────────────────────────────────────────

DEAD, LIVE, LATE = "000010", "000020", "000030"
DEAD_LAST = "2025-09-12"


def fake_fetch(day, market):
    """DEAD: 꾸준히 오르다 9/1 부터 정지, 9/12 마지막 상장. LIVE: 계속 오름. LATE: 2025-06-30 재편성에서야 시총 조건 충족."""
    if market == "KOSDAQ":
        return [row(day.isoformat(), 5000, code="900010", mktcap=5e10)]
    i = len(pd.bdate_range("2024-03-01", day)) - 1
    price = lambda k: round(5000 * 1.004 ** k)                                  # noqa: E731
    out = []
    for code in (DEAD, LIVE, LATE):
        d = day.isoformat()
        if code == DEAD and d > DEAD_LAST:
            continue
        cap = 2e11 if code != LATE or d >= "2025-06-30" else 5e10
        if code == DEAD and d >= "2025-09-01":
            halted = len(pd.bdate_range("2024-03-01", "2025-08-29")) - 1
            out.append(row(d, price(halted), 0, open_=0, volume=0, code=code, mktcap=cap))
            continue
        c, p = price(i), price(i - 1) if i else 5000
        out.append(row(d, c, c - p, open_=p, volume=3_000_000 if i % 5 == 0 else 1_000_000, code=code, mktcap=cap))
    return out


@pytest.fixture(scope="module")
def built():
    return u.build(date(2024, 3, 1), date(2025, 12, 31), fake_fetch)


def test_build_keeps_delisted_only_in_point_in_time_arm(built):
    pit, surv = (dict(built["schedules"][k]) for k in ("pit", "pit_survivor"))
    assert list(pit) == ["2024-06-28", "2024-12-31", "2025-06-30"]
    assert pit["2024-12-31"] == [DEAD, LIVE] and surv["2024-12-31"] == [LIVE]
    assert pit["2025-06-30"] == [DEAD, LIVE, LATE]
    assert built["last_listed"][DEAD] == DEAD_LAST and built["events"] == []
    assert str(built["frames"][DEAD].index[-1])[:10] == "2025-08-29"           # 정지일은 봉이 없다


def run(built, arm):
    bt = _load_bt()
    eng = bt.BacktestEngine(bt.BacktestConfig(strategies=["sepa"], months=10, end_date="2025-12-31", offline=True,
                                              sepa_min_score=50))
    eng.universe.build_universe = lambda ref: None
    eng.regime.load = lambda s, e: None
    frames = {c: bt.BTIndicators.compute(df.copy()) for c, df in built["frames"].items()}
    u.attach(eng, frames, built["schedules"][arm], built["last_listed"], built["days"])
    eng.run(save_results=False)
    return eng


def test_delisted_holding_is_closed_and_only_members_are_bought(built, capsys):
    eng = run(built, "pit")
    buys = [t for t in eng.trades if t.side == "BUY"]
    assert {t.symbol for t in buys} == {DEAD, LIVE, LATE}
    assert min(t.date for t in buys if t.symbol == LATE) > "2025-07-01"         # 편입(6/30) 다음 날 신호 → 그다음 날 체결
    gone = [t for t in eng.trades if t.reason == u.DELIST_REASON]
    assert [(t.symbol, t.date) for t in gone] == [(DEAD, "2025-09-15")]         # 마지막 상장일 다음 거래일, 마지막 종가
    assert gone[0].price == pytest.approx(built["frames"][DEAD]["종가"].iloc[-1])
    assert not [t for t in eng.trades if t.symbol == DEAD and "2025-09-01" <= t.date < "2025-09-15"]
    assert DEAD not in eng.positions
    assert {t.symbol for t in run(built, "pit_survivor").trades} <= {LIVE, LATE}


def test_one_empty_market_and_missing_cache_stop(tmp_path, monkeypatch):
    with pytest.raises(ValueError):
        list(u.each_day(date(2024, 3, 4), date(2024, 3, 4), lambda d, m: [] if m == "KOSDAQ" else fake_fetch(d, m)))
    assert list(u.each_day(date(2024, 3, 1), date(2024, 3, 1), lambda d, m: [])) == []      # 휴장일
    monkeypatch.setattr(u.krx_daily.fetch_day, "__kwdefaults__",
                        {**u.krx_daily.fetch_day.__kwdefaults__, "cache_dir": tmp_path})
    with pytest.raises(SystemExit):
        u.cached_only(date(2024, 3, 4), "KOSPI")


# ── 판정 ──────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("t,rest,want", [(2.1, 0.001, "재검토 후보"), (2.1, -0.001, "미입증 유지"),
                                         (-2.0, -0.01, "지수 열위"), (0.3, 0.0, "미입증 유지"), (None, None, "판정 불가")])
def test_edge_rule(t, rest, want):
    assert u.judge({"t_excess": t, "mean_excess_excl_top3": rest}, {})["edge"] == want


def test_ma200_hypothesis_rule():
    def go(**over):
        return u.judge({}, {c: {"mean_excess": over.get(c, 0.01)} for c in u.CELLS})["ma200_below_hypothesis"]
    assert go() == "가설 유지(입증 아님)"
    assert go(ladder_current=-0.001) == "가설 폐기"
    assert go(channel_none=-1, channel_current=-1, channel_extended=-1) == "가설 폐기"
    assert u.judge({}, {"ladder_current": {"mean_excess": 0.1}})["ma200_below_hypothesis"] == "판정 불가"
