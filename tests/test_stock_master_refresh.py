"""종목마스터 갱신: 못 받은 편입·시총이 기존 값을 덮어쓰지 않는다 (2026-12-03·04 유니버스 소실)."""
import asyncio
import sys
import types

import pandas as pd

from src.data.storage.stock_master import StockMaster


def _listing(n_kospi=600, n_kosdaq=300, nan=()):
    rows = [(f"{i:06d}", "STK", (n_kospi - i) * 1e11) for i in range(n_kospi)]
    rows += [(f"{100000 + i}", "KSQ", (n_kosdaq - i) * 1e10) for i in range(n_kosdaq)]
    return pd.DataFrame([(c, m, float("nan") if c in nan else cap) for c, m, cap in rows],
                        columns=["Code", "MarketId", "Marcap"])


def _load(monkeypatch, df):
    """pykrx 는 운영처럼 전부 실패하고 FDR 폴백만 응답한다."""
    def fail(*a, **k):
        raise IndexError("index -1 is out of bounds")
    stock = types.SimpleNamespace(get_index_portfolio_deposit_file=fail, get_market_cap_by_ticker=fail)
    monkeypatch.setitem(sys.modules, "pykrx", types.SimpleNamespace(stock=stock))
    monkeypatch.setitem(sys.modules, "FinanceDataReader", types.SimpleNamespace(StockListing=lambda m: df))
    return StockMaster._sync_load_index_members()


def test_one_empty_market_cap_does_not_fail_the_fallback(monkeypatch):
    _, kospi500, kosdaq150, caps = _load(monkeypatch, _listing(nan=("000003",)))
    assert (len(kospi500), len(kosdaq150)) == (500, 150)
    assert "000003" not in caps and "000003" not in kospi500 and caps["000000"] == 600_000


def test_mostly_empty_market_caps_are_a_failed_load(monkeypatch):
    """남은 종목으로 정원을 채우면 엉뚱한 목록이 통과한다 → 실패로 보고 기존 값을 유지하게 한다."""
    _, kospi500, kosdaq150, caps = _load(monkeypatch, _listing(nan=[f"{i:06d}" for i in range(80)]))
    assert (kospi500, kosdaq150, caps) == (set(), set(), {})


class _Conn:
    def __init__(self):
        self.sql, self.rows = None, None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    def transaction(self):
        return self

    async def executemany(self, sql, rows):
        self.sql, self.rows = sql, {r[0]: r for r in rows}


def _refresh(monkeypatch, members):
    sm, conn = StockMaster("postgresql://unused"), _Conn()
    sm.pool = types.SimpleNamespace(acquire=lambda: conn)
    stocks = [{"ticker": t, "corp_name": t, "market": "KOSPI", "corp_cls": ""} for t in ("000001", "000599")]
    monkeypatch.setattr(StockMaster, "_sync_load_fdr", staticmethod(lambda: stocks))
    monkeypatch.setattr(StockMaster, "_sync_load_index_members", staticmethod(lambda: members))

    async def noop():
        return {}
    monkeypatch.setattr(sm, "_load_cache", noop)
    monkeypatch.setattr(sm, "get_stats", noop)
    conn.stats = asyncio.run(sm.refresh_master())
    return conn


def test_failed_or_partial_load_keeps_existing_values(monkeypatch):
    for members in ((set(), set(), set(), {}), (set(), {"000001"}, {"100000"}, {})):
        conn = _refresh(monkeypatch, members)
        assert conn.rows["000001"][4:8] == (None, None, None, None)      # None → UPSERT 가 기존 값을 쓴다
        assert conn.stats["stale"] == ["kospi500", "kosdaq150"]
        for col in ("kospi200_yn", "kosdaq150_yn", "kospi500_yn", "market_cap"):
            assert f"kr_stock_master.{col})" in conn.sql


def test_complete_load_updates_membership_and_caps(monkeypatch):
    kospi500 = {f"{i:06d}" for i in range(500)}
    conn = _refresh(monkeypatch, (set(), kospi500, {f"{100000 + i}" for i in range(150)}, {"000001": 7}))
    assert conn.rows["000001"][4:8] == (None, "N", "Y", 7)               # KOSPI200 은 원천이 없어 기존 값 유지
    assert conn.rows["000599"][4:8] == (None, "N", "N", None)
    assert "stale" not in conn.stats


def test_scheduler_alerts_after_three_days_on_kept_values(monkeypatch):
    from datetime import datetime, timedelta

    from src.schedulers import kr_scheduler as ks
    clock = [datetime(2026, 12, 14, 18, 0)]
    bot = types.SimpleNamespace(running=True, config={"kr": {"stock_master": {}}})

    async def refresh():
        return {"total": 3800, "stale": ["kospi500"]}
    bot.stock_master = types.SimpleNamespace(refresh_master=refresh)
    sched, alerts = object.__new__(ks.KRScheduler), []
    sched.bot = bot

    async def alert(*a):
        alerts.append((clock[0].day, a[0]))

    async def sleep(_):
        clock[0] += timedelta(days=1)
        bot.running = clock[0].day < 17
    sched._send_error_alert = alert
    monkeypatch.setattr(ks, "datetime", types.SimpleNamespace(now=lambda: clock[0]))
    monkeypatch.setattr(ks, "asyncio", types.SimpleNamespace(sleep=sleep, CancelledError=asyncio.CancelledError))
    asyncio.run(sched.run_stock_master_refresh())
    assert alerts == [(16, "WARNING")]
