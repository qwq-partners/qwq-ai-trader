"""
QWQ AI Trader - KR 시장 스케줄러

ai-trader-v2의 SchedulerMixin(bot_schedulers.py)에서 추출한 독립 모듈.
모든 스케줄러 루프는 async 함수로, 봇 인스턴스를 파라미터로 받습니다.

사용법:
    from src.schedulers.kr_scheduler import KRScheduler
    scheduler = KRScheduler(bot)
    tasks = scheduler.create_tasks()
"""

import asyncio
import aiohttp
import html
import inspect
import json
import math
import os
import re
import time
import traceback
from datetime import datetime, date, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Optional, Dict, List, Set, Tuple

from loguru import logger

from ..core.engine import is_kr_market_holiday, set_kr_market_holidays
from ..utils.session import KST as _KST  # 테마 탐지 창 판정 전용(호스트 시간대 무관)
from ..core import engine as _engine_mod   # 휴장일 전역의 최신 참조용 (from-import 스테일 방지)
from ..core.event import ThemeEvent, NewsEvent, FillEvent, SignalEvent, MarketDataEvent
from ..core.market_regime import (
    cap_regime_by_intraday_risk,
    classify_intraday_level,
    max_intraday_level,
)
from ..core.types import Signal, Order, OrderSide, OrderType, SignalStrength, StrategyType, MarketSession
from ..utils.logger import trading_logger, cleanup_old_logs, cleanup_old_cache
from ..utils.sizing import atr_position_multiplier
from ..risk.cash_verification import initial_holdings_match_balance
from ..utils.telegram import send_alert, record_report
from ..utils import loop_heartbeat as _hb   # 루프 하트비트 (2026-09-13)
from ..utils.kis_request_metrics import request_source, with_request_source
from ..data.storage.signal_event_storage import SignalEventStorage as _SigLog
from ..utils.fee_calculator import get_fee_calculator
from ..utils.entry_risk import confirm_initial_risk, merge_confirmed_risk
from ..analytics.entry_observation import capture_scan, capture_rest_quote, emit_with_observation
from ..analytics.entry_gate_trace import begin_gate_trace, safe_trace_call
from ..analytics import candidate_ledger
from ..data.feeds.quote_subscription import observe_screen_candidates


# ──────────────────────────────────────────────────────────────────────────────
# LLM 레짐 분류기 입력 유틸 (2026-09-14 리뷰 요청1·3)
# 원칙: 같은 시점의 유효한 자료로 판단하고, 모르는 것을 0·중립으로 포장하지 않는다.
# ──────────────────────────────────────────────────────────────────────────────

# 장중 최신 지수 재조회 구간 (정규장 09:00 ~ 15:35) — 이 시각 밖에서는 아침 캐시를 쓴다
_INTRADAY_REFRESH_FROM = (9, 0)
_INTRADAY_REFRESH_UNTIL = (15, 35)


def _now_kst() -> datetime:
    """현재 시각 — 테스트에서 교체 가능한 단일 시계 진입점."""
    return datetime.now()


# 테마 탐지(LLM) 허용 창 — 거래일 06:30~16:45 KST (2026-11-08 L01 Task 1).
# 07:00 모닝 두 장·07:40 web morning 전에 한 번 돌고, 16:40 장후 보고까지 덮는다.
# 11/8 월 예산 원장: 24시간·주말 포함 10분 주기(140회/일)가 OpenAI 청구의 절반이었다.
_THEME_WINDOW_START = (6, 30)
_THEME_WINDOW_END = (16, 45)   # 배타
_THEME_WINDOW_WAIT_CAP = 3600.0  # 휴장일(KIS 동적) 갱신을 재평가하도록 대기 상한


def _theme_gate_now() -> datetime:
    """테마 탐지 창 판정 전용 시계 — 호스트 시간대와 무관하게 KST aware(독립 리뷰 2차 P2)."""
    return datetime.now(_KST)


def _theme_window_wait_seconds(now: datetime) -> float:
    """허용 창까지 남은 초. 창 안이면 0. 15일 안에 거래일이 없으면 상한값(재평가).

    aware 시각은 KST 로 환산해 판정하고, naive 시각은 KST 벽시계로 간주한다(테스트 주입).
    """
    if now.tzinfo is not None:
        now = now.astimezone(_KST)
    for offset in range(15):
        day = now.date() + timedelta(days=offset)
        if is_kr_market_holiday(day):
            continue
        start = datetime(day.year, day.month, day.day, *_THEME_WINDOW_START, tzinfo=now.tzinfo)
        end = datetime(day.year, day.month, day.day, *_THEME_WINDOW_END, tzinfo=now.tzinfo)
        if now >= end:
            continue
        if now >= start:
            return 0.0
        return (start - now).total_seconds()
    return _THEME_WINDOW_WAIT_CAP


def _index_field(indices, *aliases: str, fields: Tuple[str, ...] = ("change_pct",)) -> Optional[float]:
    """지수 dict 에서 별칭 중 먼저 맞는 항목의 값을 float 로 반환한다.

    공급자(`us_market_data`)는 "S&P500"/"반도체(SOX)" 로 내고 소비자는 "SP500"/"SOX" 를
    찾던 불일치(2026-09-14 리뷰 ③) 때문에 값이 0.0 으로 프롬프트에 실렸다.
    두 표기를 모두 받아들이되, **없으면 0 이 아니라 None(결측)** 을 반환한다.

    Args:
        indices: get_overnight_signal()["indices"] 형태의 dict
        aliases: 찾을 키 표기들 (소비자 표기, 공급자 표기 순으로 나열)
        fields:  항목 dict 안에서 찾을 값 필드 (앞에서부터 시도)
    """
    if not isinstance(indices, dict):
        return None
    for alias in aliases:
        entry = indices.get(alias)
        if not isinstance(entry, dict):
            continue
        for field in fields:
            value = entry.get(field)
            if value is None:
                continue
            try:
                return float(value)
            except (TypeError, ValueError):
                continue
    return None


def _fmt_pct(value: Optional[float], digits: int = 2) -> str:
    """결측(None)은 '결측' 으로 — 0.00% 로 채우지 않는다."""
    if value is None:
        return "결측"
    return f"{value:+.{digits}f}%"


def _fmt_num(value: Optional[float], digits: int = 1) -> str:
    if value is None:
        return "결측"
    return f"{value:.{digits}f}"


def _pct_change(series: List[float], lookback: int) -> Optional[float]:
    """종가열의 n일 변화율(%) — 표본이 부족하면 0 이 아니라 None(결측).

    `SwingScreener.get_kospi_change()` 는 종가열이 없거나 짧으면 0.0 을 돌려준다
    (재시작 직후 08:10 = 당일 첫 스캔 이전). 그 0.0 이 프롬프트에 "+0.0%" 로 실려
    우선순위 규칙 4(c5 ≥ +1%)가 가짜 값 위에서 평가됐다 (2026-09-14 리뷰 blocking#1).
    """
    if not series or len(series) <= lookback:
        return None
    prev = series[-1 - lookback]
    if not prev:
        return None
    return round((series[-1] - prev) / prev * 100, 2)


def _prev_trading_day(d: date, max_back: int = 10) -> Optional[date]:
    """d 직전의 한국 거래일 (주말·공휴일 제외). 못 찾으면 None."""
    for i in range(1, max_back + 1):
        cand = d - timedelta(days=i)
        if not is_kr_market_holiday(cand):
            return cand
    return None


def _intraday_kospi_change(trend: Optional[dict], now: datetime, max_age_sec: float = 180) -> float:
    """장중 KOSPI 당일 등락률(%) — kr_market_trend 루프가 2분마다 채우는 risk/manager 캐시에서 읽는다.

    종목 change_pct(당일)와 같은 좌표여야 RS 비교가 성립한다(2026-09-28 — 없는 키 'c1' 대신 5일 c5 를
    당일 등락처럼 쓰던 결함). 캐시가 없거나 max_age_sec 보다 묵으면 0.0 → 호출부가 RS 보정 정렬을 생략한다.
    """
    if not trend or trend.get("ts") is None:
        return 0.0
    if (now - trend["ts"]).total_seconds() >= max_age_sec:
        return 0.0
    value = trend.get("kospi_pct")
    return float(value) if value is not None else 0.0


def _today_bar_action(last_bar: Optional[date], today: date) -> Tuple[Optional[str], str]:
    """스크리너 종가열에 당일 잠정 종가를 어떻게 반영할지 판정 (T10 F13).

    Returns:
        ("replace", "")  — 마지막 봉이 오늘: 오전에 로드된 당일 봉을 최신가로 **교체**
        ("append", "")   — 마지막 봉이 직전 거래일: 당일 잠정 봉 **추가**
        (None, 사유)     — 날짜 미상·미래·중간 거래일 누락: 재계산 금지(결측 사유 기록)

    2026-09-15 이전에는 "마지막 봉이 오늘"이면 재계산을 건너뛰면서 kr_as_of 만 now 로
    갱신해, 오전 값(+4%)이 정오 최신값(-3%)처럼 보였다.
    """
    if last_bar is None:
        return None, "마지막 봉 날짜 미상"
    if last_bar == today:
        return "replace", ""
    if last_bar > today:
        return None, f"마지막 봉({last_bar})이 미래"
    prev = _prev_trading_day(today)
    if prev is not None and last_bar == prev:
        return "append", ""
    return None, f"중간 거래일 누락(마지막 봉 {last_bar}, 직전 거래일 {prev})"


# 모닝브리프 사후 평가 훅의 최대 대기 시간 (LLM 지연이 20:30 진화 잡을 밀지 않게)
_MORNING_BRIEF_EVAL_TIMEOUT = 120.0


class KRScheduler:
    """KR 시장 백그라운드 스케줄러

    ai-trader-v2의 SchedulerMixin을 독립 클래스로 변환.
    bot(UnifiedTradingBot) 인스턴스의 모든 속성에 접근합니다.
    """

    _MAX_WATCH_SYMBOLS = 200

    # 즉시 텔레그램 발송하는 에러 타입
    _CRITICAL_ERROR_TYPES = {"CRITICAL", "ERROR"}

    def __init__(self, bot):
        """
        Args:
            bot: UnifiedTradingBot 인스턴스 (또는 동일 인터페이스를 가진 객체)
        """
        self.bot = bot

        # 수동 매수 예약 (1회성, 장 시작 시 실행)
        # 형식: [{"symbol": "123320", "name": "TIGER 레버리지", "exit_exempt": True}]
        # config kr.manual_buy_orders 에서 로드 (보유 시 자동 스킵 → 재시작 안전)
        try:
            self._manual_buy_orders = list(bot.config.get("kr", "manual_buy_orders") or [])
        except Exception:
            self._manual_buy_orders = []

        # 복합 트레일링용 캐시 (일봉 기반, 장중 불변)
        self._ma5_cache: Dict[str, float] = {}        # 종목별 5일 이동평균
        self._prev_day_low: Dict[str, float] = {}     # 종목별 전일 저가
        self._composite_cache_date: Optional[date] = None  # 캐시 갱신 날짜

        # 매수 체결 후 ExitManager 등록 실패 종목 (다음 fill_check 주기에 재시도)
        self._pending_exit_registrations: Set[str] = set()
        # 대기열 종목의 포지션 부재 연속 주기 수 — 3주기 연속이면 삭제된 것으로 보고 정리 (2026-09-14)
        self._pending_exit_registration_misses: Dict[str, int] = {}
        # exit_exempt 종목의 KIS 응답 연속 누락 횟수 (부분 응답 1회로 유령 제거하지 않기 위함)
        self._exempt_missing_count: Dict[str, int] = {}

    async def _supervised(self, coro_fn, name: str):
        """루프 슈퍼바이저 (2026-08-04 P1) — 미포착 예외로 스케줄러가 조용히
        영구 사망하던 9개 루프(outer except 패턴)를 60초 후 재기동한다.
        HealthMonitor는 태스크 생존성을 감시하지 않으므로 이 래퍼가 유일한 방어선."""
        backoff = 60
        while True:
            try:
                await coro_fn()
                return   # 루프가 정상 반환하면 종료 의도로 간주
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.error(f"[슈퍼바이저] {name} 루프 예외 사망 — {backoff}초 후 재기동: {e}")
                try:
                    await send_alert(f"⚠️ [스케줄러] {name} 예외로 재기동됨 ({backoff}초 후): {e}")
                except Exception:
                    pass
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, 1800)   # 즉시 재발 예외의 알림 스팸 방지

    def create_tasks(self):
        """모든 KR 스케줄러 태스크 생성 → 리스트 반환

        Returns:
            List[asyncio.Task]: 생성된 태스크 리스트
        """
        bot = self.bot
        tasks = []

        # 테마 탐지
        if bot.theme_detector:
            tasks.append(asyncio.create_task(
                self._supervised(self.run_theme_detection, "kr_theme_detector"), name="kr_theme_detector"
            ))

        # 체결 확인
        if bot.broker:
            tasks.append(asyncio.create_task(
                self._supervised(self.run_fill_check, "kr_fill_checker"), name="kr_fill_checker"
            ))

        # 포트폴리오 동기화
        if bot.broker:
            tasks.append(asyncio.create_task(
                self.run_portfolio_sync(), name="kr_portfolio_sync"
            ))

        # 종목 스크리닝 (inter-block 무방비 구간이 커 예외 1건에 사망 가능 → 감독)
        if bot.screener:
            tasks.append(asyncio.create_task(
                self._supervised(self.run_screening, "kr_screener"), name="kr_screener"
            ))

        # REST 시세 피드
        if bot.broker:
            tasks.append(asyncio.create_task(
                self._supervised(self.run_rest_price_feed, "kr_rest_price_feed"), name="kr_rest_price_feed"
            ))

        # 시장 추세 모니터 (사이드카 연동)
        tasks.append(asyncio.create_task(
            self._supervised(self.run_market_trend_monitor, "kr_market_trend"), name="kr_market_trend"
        ))

        # 교착 pending 정리
        tasks.append(asyncio.create_task(
            self.run_pending_cleanup(), name="kr_pending_cleanup"
        ))

        # 수급 캐시
        tasks.append(asyncio.create_task(
            self.run_supply_demand_cache(), name="kr_supply_demand_cache"
        ))

        # 일일 레포트
        tasks.append(asyncio.create_task(
            self._supervised(self.run_daily_report_scheduler, "kr_report_scheduler"), name="kr_report_scheduler"
        ))

        # 진화 (LLM 리뷰)
        tasks.append(asyncio.create_task(
            self._supervised(self.run_evolution_scheduler, "kr_evolution_scheduler"), name="kr_evolution_scheduler"
        ))

        # 주간 리밸런싱
        if bot.strategy_evolver:
            tasks.append(asyncio.create_task(
                self._supervised(self.run_weekly_rebalance_scheduler, "kr_weekly_rebalance"), name="kr_weekly_rebalance"
            ))

        from .report_scheduler import run_audience_reports
        async def _audience_reports():
            await run_audience_reports(bot)
        tasks.append(asyncio.create_task(
            self._supervised(_audience_reports, "kr_audience_reports"), name="kr_audience_reports"
        ))

        # 주간 매도 후속 복기 (토요일 09:00)
        tasks.append(asyncio.create_task(
            self._supervised(self.run_post_exit_review_scheduler, "kr_post_exit_review"), name="kr_post_exit_review"
        ))

        # 종목 단위 에이전트 팀 심의 (2026-08-02~, 장중 4회: 10:30/11:30/13:00/14:00)
        if getattr(self.bot, "trading_team", None) is not None:
            tasks.append(asyncio.create_task(
                self._supervised(self.run_team_deliberation, "kr_team_deliberation"), name="kr_team_deliberation"
            ))

        # 로그 정리
        tasks.append(asyncio.create_task(
            self._supervised(self.run_log_cleanup, "kr_log_cleanup"), name="kr_log_cleanup"
        ))

        # 종목 마스터 갱신
        if bot.stock_master:
            tasks.append(asyncio.create_task(
                self._supervised(self.run_stock_master_refresh, "kr_stock_master_refresh"), name="kr_stock_master_refresh"
            ))

        # 일봉 갱신
        if bot.broker:
            tasks.append(asyncio.create_task(
                self._supervised(self.run_daily_candle_refresh, "kr_daily_candle_refresh"), name="kr_daily_candle_refresh"
            ))

        # 배치 분석
        if bot.batch_analyzer:
            tasks.append(asyncio.create_task(
                self._supervised(self.run_batch_scheduler, "kr_batch_scheduler"), name="kr_batch_scheduler"
            ))

        # 코어홀딩 월초 리밸런싱
        if bot.batch_analyzer and getattr(bot.batch_analyzer, '_core_strategy', None):
            tasks.append(asyncio.create_task(
                self.run_core_rebalance_scheduler(), name="kr_core_rebalance"
            ))

        # 밸류코어 shadow 스캔 (2026-08-04, 주 1회 관측 전용)
        if bot.batch_analyzer and getattr(bot.batch_analyzer, '_vg_screener', None):
            tasks.append(asyncio.create_task(
                self.run_value_growth_shadow_scheduler(), name="kr_value_growth_shadow"
            ))

        # 비대칭 수확 shadow (2026-08-13 G3 — 일 1회 관측 전용, 주문 없음)
        tasks.append(asyncio.create_task(
            self.run_harvest_shadow_scheduler(), name="kr_harvest_shadow"
        ))

        # 변동성 타게팅 캐시 갱신 (2026-08-19 — 일 1회, KOSPI 실현변동성)
        tasks.append(asyncio.create_task(
            self.run_vol_targeting_scheduler(), name="kr_vol_targeting"
        ))

        # 보유 종목 DART 공시 경보 (2026-08-20 — 장중 10분 주기, 경보 전용)
        tasks.append(asyncio.create_task(
            self.run_dart_alert_scheduler(), name="kr_dart_alert"
        ))

        # 루프 하트비트 감시 (2026-09-13 — 살아 있지만 일을 못 하는 루프 탐지)
        tasks.append(asyncio.create_task(
            self._supervised(self.run_heartbeat_monitor, "kr_heartbeat_monitor"), name="kr_heartbeat_monitor"
        ))

        # 헬스 모니터
        if bot.health_monitor:
            tasks.append(asyncio.create_task(
                self._supervised(self.run_health_monitor, "kr_health_monitor"), name="kr_health_monitor"
            ))

        # 수동 매수 예약 (1회성)
        if self._manual_buy_orders:
            tasks.append(asyncio.create_task(
                self.run_manual_buy_orders(), name="kr_manual_buy"
            ))

        # 2026-05-29 추가: 전문가 시스템 (7명) 정기 브리핑
        if getattr(self.bot, "expert_orchestrator", None):
            tasks.append(asyncio.create_task(
                self.run_expert_briefing(), name="kr_expert_briefing"
            ))

        # Optional observation only. OFF does not instantiate/register anything.
        # No deployment trust object is supplied by default or derived from env.
        if os.environ.get("TOSS_API", "0") not in {"0", ""}:
            try:
                from .toss_shadow import attach_shadow
                observer_task = attach_shadow(bot)
                if observer_task is not None:
                    tasks.append(observer_task)
            except Exception:
                logger.warning("[Toss shadow] 초기화 불가 — 기존 KR 태스크는 유지")

        return tasks

    # ============================================================
    # 전문가 시스템 브리핑 (2026-05-29 추가)
    # ============================================================
    async def run_expert_briefing(self):
        """8명 전문가 정기 호출 — 5개 슬롯

        평일: 07:30 장전 / 13:00 장중 / 16:30 장후
        주말/월요일 전: 일요일 22:00 sunday_evening / 월요일 06:00 monday_premarket
          → 갭 risk 캐치 (weekend_signal_expert 활용)

        2026-05-29 추가: 첫 거래일 모니터링용 텔레그램 브리핑 전송.
        2026-06-07 추가: weekend/monday 슬롯 + BEAR 임계 완화 (주말 데이터 적음).
        """
        import asyncio as _aio
        from datetime import datetime as _dt
        logger.info("[전문가] 브리핑 스케줄러 시작 (5개 슬롯)")
        ran_today = set()
        _slot_fail_counts: dict = {}  # 슬롯별 브리핑 실패 횟수 (3회까지 재시도, 2026-08-08)
        slots = {
            "morning": "07:30",            # 평일
            "midday": "13:00",             # 평일
            "after": "16:30",              # 평일
            "sunday_evening": "22:00",     # 일요일만
            "monday_premarket": "06:00",   # 월요일만
        }
        slot_labels = {
            "morning": "🌅 장전",
            "midday": "☀️ 장중",
            "after": "🌙 장후",
            "sunday_evening": "🌃 일요일 야간 갭 점검",
            "monday_premarket": "🌄 월요일 개장 전 갭 risk",
        }
        # 주말 슬롯 한정: BEAR 합의 임계 완화 (데이터 적어 신뢰도 자연 낮음)
        # — confidence ≥0.6, BEAR 1명 이상이면 합의 인정
        relaxed_slots = {"sunday_evening", "monday_premarket"}
        # 슬롯 발화 요일 가드 (0=월, 6=일)
        slot_weekday_filter = {
            "morning": {0, 1, 2, 3, 4},
            "midday": {0, 1, 2, 3, 4},
            "after": {0, 1, 2, 3, 4},
            "sunday_evening": {6},
            "monday_premarket": {0},
        }
        while True:
            try:
                _now_dt = _dt.now()
                now = _now_dt.strftime("%H:%M")
                today = _now_dt.date().isoformat()
                weekday = _now_dt.weekday()
                for slot_name, slot_time in slots.items():
                    key = f"{today}_{slot_name}"
                    if key in ran_today:
                        continue
                    if weekday not in slot_weekday_filter[slot_name]:
                        continue
                    if now >= slot_time and now < slot_time[:2] + ":59":
                        logger.info(f"[전문가] {slot_name} 브리핑 시작 ({slot_time})")
                        try:
                            orch = self.bot.expert_orchestrator
                            ops = await orch.run_all(force=True)
                            bull = sum(1 for o in ops.values() if o.regime_bias.value == "bull")
                            bear = sum(1 for o in ops.values() if o.regime_bias.value == "bear")
                            agg = orch.aggregate_regime_score(ops)
                            bias = orch.aggregate_bias(ops).value
                            if slot_name in relaxed_slots:
                                bear_consensus = orch.bear_consensus(
                                    threshold_confidence=0.6, min_count=1,
                                    opinions=ops,
                                )
                            else:
                                bear_consensus = orch.bear_consensus(opinions=ops)
                            logger.info(
                                f"[전문가] {slot_name}: 총 {len(ops)}명, "
                                f"bull={bull}, bear={bear}, "
                                f"aggregate={agg:+d}, bear_consensus={bear_consensus}"
                            )

                            # Calculation still runs at its original times. Publishing
                            # belongs to the audience scheduler's separate slots.
                            await self._record_expert_briefing(slot_name, ops, agg)
                            # 성공 시에만 완료 처리 (2026-08-08 P1 — 일시 장애를
                            # 영구 완료로 확정하던 fail-closed 위반, 8/5 사고 패턴)
                            ran_today.add(key)
                            _slot_fail_counts.pop(key, None)
                        except Exception as e:
                            _slot_fail_counts[key] = _slot_fail_counts.get(key, 0) + 1
                            if _slot_fail_counts[key] >= 3:
                                logger.warning(
                                    f"[전문가] {slot_name} 브리핑 3회 실패 — 이 슬롯 포기: {e}"
                                )
                                ran_today.add(key)
                            else:
                                logger.warning(
                                    f"[전문가] {slot_name} 브리핑 실패 "
                                    f"({_slot_fail_counts[key]}/3) — 60초 후 재시도: {e}"
                                )
                if len(ran_today) > 10:
                    ran_today = {k for k in ran_today if k.startswith(today)}
                await _aio.sleep(60)
            except Exception as e:
                logger.error(f"[전문가] 스케줄러 오류: {e}")
                await _aio.sleep(60)

    async def _record_expert_briefing(self, slot_name, ops, agg):
        from src.utils.telegram import get_telegram_notifier
        notifier = get_telegram_notifier()
        missing = sum(getattr(op, "data_status", "unknown") != "ok" for op in ops.values())
        return await notifier.record_report(
            "expert_quality",
            f"시장 분석 자료: {slot_name} {len(ops)}개 입력 / 상태 확인 필요 {missing}개. "
            "분석 점수는 예측 정확도나 매매 승인이 아닙니다.",
        )

    async def _send_expert_briefing_telegram(
        self, label: str, ops: dict, agg: int, bias: str, bear_consensus: bool,
        use_report_channel: bool = False,
        record_dispatch: bool = False,
        threshold_confidence: float = 0.7,
        min_count: int = 2,
    ):
        """전문가 브리핑 텔레그램 전송

        use_report_channel=True → LLM 모닝브리프 채널(report_chat_id)로 발송
        use_report_channel=False → 기본 채널(chat_id, DM)
        record_dispatch=True → 07:30 morning 슬롯에서만: 발송 스냅샷을 장후 평가 아카이브에
            기록한다 (일요일 저녁·월요일 장전 슬롯은 평가 대상 kr_date 가 아니므로 제외,
            2026-09-15 T10 통합 — R-A advisory)
        """
        try:
            from src.utils.telegram import get_telegram_notifier
            notifier = get_telegram_notifier()
            if not notifier:
                return

            from src.experts.briefing import render_expert_briefing
            _orch = getattr(self.bot, "expert_orchestrator", None)
            _summary_fn = getattr(_orch, "data_status_summary", None)
            _ds = _summary_fn(ops) if callable(_summary_fn) else {}
            _ds = _ds if isinstance(_ds, dict) else {}
            _coverage_n = _ds.get("valid_n")
            lines = render_expert_briefing(
                label, ops, agg, bias, bear_consensus, _ds, now=_now_kst(),
                threshold_confidence=threshold_confidence, min_count=min_count,
            ).splitlines()

            # 최근 공시 요약 (2026-08-11 — AIK 공개 JSON, 아침 슬롯만, fail-open)
            if use_report_channel:
                try:
                    from ..data.providers.disclosure_feed import (
                        fetch_disclosure_summary,
                    )
                    # days=3: 월요일 아침에 금요일 공시가 컷오프되지 않도록
                    # (days=2면 월-2=토요일 기준이라 금요일 공시 누락 — 리뷰 P2)
                    _disc = await fetch_disclosure_summary(top_n=5, days=3)
                    if _disc:
                        lines.append("")
                        lines.append(f"━━━━━━━━━━━━━━━")
                        lines.append("<b>최근 공시 (중요도 상위)</b>")
                        lines.append(_disc)
                except Exception as _disc_e:
                    logger.debug(f"[공시피드] 브리핑 삽입 실패 (무시): {_disc_e}")

            from ..analytics.report_context import render_runtime_context
            if not use_report_channel:
                lines[2:2] = [render_runtime_context(self.bot), ""]
            msg = "\n".join(lines)

            # 2026-06-05: morning 슬롯이면 LLM 모닝브리프 캐시를 앞에 결합
            # daily_report.py 07:00이 캐시 저장 → 07:30 여기서 통합 발송
            _dispatched_brief_text = None
            _conflict = None   # 발송 기록(F19)까지 살려 쓴다 — 캐시 결합 실패 시 None
            if use_report_channel:
                try:
                    import json as _json
                    from pathlib import Path as _Path
                    cache_path = _Path.home() / ".cache" / "ai_trader" / "llm_morning_brief.json"
                    if cache_path.exists():
                        data = _json.loads(cache_path.read_text(encoding="utf-8"))
                        from ..analytics.report_context import current_morning_brief
                        llm_text = current_morning_brief(data, _now_kst())
                        if llm_text:
                            _dispatched_brief_text = llm_text
                            sep = "\n\n━━━━━━━━━━━━━━━\n\n"
                            # 브리프 톤과 전문가 종합판단이 상충하면 본문 끝에 표시
                            try:
                                from ..analytics.daily_report import (
                                    build_expert_conflict_note,
                                )
                                _conflict = build_expert_conflict_note(
                                    data.get("tone") or llm_text, {"score": agg}
                                )
                            except Exception as _cf_e:
                                _conflict = None
                                logger.debug(f"[전문가] 상충 문구 생성 실패 (무시): {_cf_e}")
                            if _conflict and not data.get("expert_conflict"):   # 브리프가 이미 붙였으면 중복 방지
                                llm_text = f"{llm_text}\n\n{_conflict}"
                            msg = llm_text + sep + msg
                            logger.info(
                                "[전문가] 같은 날짜의 유효 모닝브리프 결합"
                            )
                        else:
                            logger.warning("[전문가] 모닝브리프 날짜·유효시간 불일치 — 결합 스킵")
                except Exception as cache_err:
                    logger.warning(f"[전문가] LLM 모닝브리프 결합 실패: {cache_err}")

                ok = await notifier.send_report(msg)
                # 발송 스냅샷을 장후 평가 원장에 남긴다 (T10 F19, C→A 배선 계약).
                # C 가 아직 함수를 제공하지 않으면 조용히 건너뛴다 — 발송을 막지 않는다.
                try:
                    from ..analytics import daily_report as _dr
                    _rec = getattr(_dr, "record_morning_brief_dispatch", None)
                    if callable(_rec) and record_dispatch:
                        _rec(
                            kr_date=_now_kst().date().isoformat(),
                            sent_text=msg,
                            expert_consensus={
                                "score": agg, "bias": bias, "valid_n": _coverage_n,
                                "interpretation": "regime_adjustment_not_forecast",
                            },
                            status="sent" if ok else "failed",
                            conflict_note=_conflict,
                            dispatched_brief_text=_dispatched_brief_text,
                        )
                except Exception as _rec_e:
                    logger.warning(f"[전문가] 발송 기록 실패 (무시): {_rec_e}")
            else:
                ok = await notifier.send_message(msg)
            logger.info(
                f"[전문가] 텔레그램 전송 "
                f"{'채널' if use_report_channel else 'DM'}: {'OK' if ok else 'FAIL'}"
            )
        except Exception as e:
            logger.warning(f"[전문가] 텔레그램 전송 실패: {e}")

    # ============================================================
    # 헬퍼
    # ============================================================

    @staticmethod
    def _classify_exit_type(reason: str) -> str:
        """exit_reason 문자열 → exit_type 태그 변환 (단일 출처, 중복 방지)

        ExitManager / batch_analyzer / kr_scheduler 세 곳에서 발생하는
        모든 reason 패턴을 커버한다.

        패턴 우선순위 (위에서 아래):
          0. 긴급 청산 (킬스위치/긴급전량청산 — 손절보다 먼저 판별)
          1. 손절
          2. 트레일링
          3. 본전 이탈 (breakeven)
          4. stale 계열 (횡보·무효화·저효율·보유기간 초과·코어홀딩 조기경보)
          5. RSI2 청산 → take_profit
          6. 분할 익절 (3차→2차→1차 순서 — "2차"가 "1차" 포함 오탐 방지)
          7. 일반 익절
          8. 테마 EOD / fill_detected / 기타 → manual
        """
        r = reason or ""
        # 2026-08-05 P2: "긴급전량청산" 등이 manual로 오분류되던 데드 조건 복원.
        # risk/manager.record_exit가 ("stop_loss","emergency_stop")를 당일 손절
        # 등록 대상으로 취급하므로 emergency_stop 반환 시 재진입 강화 정책이 걸린다.
        # (소비처 확인: DB VARCHAR(30)/저널/메모리/위키 모두 자유 문자열 — 안전)
        if "긴급" in r or "emergency" in r.lower():
            return "emergency_stop"
        if "손절" in r or "stop" in r.lower():
            return "stop_loss"
        if "트레일링" in r or "trailing" in r.lower():
            return "trailing"
        if "본전 이탈" in r or "breakeven" in r.lower():
            return "breakeven"
        if ("횡보 청산" in r or "추세 무효화" in r
                or "익절후 저효율" in r
                or "보유기간 초과" in r
                or "코어홀딩 조기경보" in r):
            return "stale"
        if "RSI2 청산" in r:
            return "take_profit"
        if "3차" in r:
            return "third_take_profit"
        if "2차" in r:
            return "second_take_profit"
        if "1차" in r:
            return "first_take_profit"
        if "익절" in r or "take_profit" in r.lower():
            return "take_profit"
        return "manual"

    @classmethod
    def _journal_exit_reason(cls, fill):
        """일지 전용 근거: 브로커가 해당 주문에 결합한 사유만 사용한다.

        종목 캐시는 다른 주문·이전 판단일 수 있어 일지 근거로 빌리지 않는다.
        리스크/재진입 제한은 기존 캐시와 분류를 그대로 사용한다.
        """
        reason = getattr(fill, "reason", None)
        if not isinstance(reason, str) or not reason.strip():
            return "fill_detected", "manual"
        # LLM 본문의 '손절/긴급' 등은 판단 텍스트이지 규칙 청산 유형이 아니다.
        exit_type = ("llm_eod" if reason.lstrip().startswith("LLM 종가점검:")
                     else cls._classify_exit_type(reason))
        return reason, exit_type

    def _trim_watch_symbols(self):
        """감시 종목 리스트가 최대 수를 초과하면 오래된 비포지션 종목 제거"""
        bot = self.bot
        if len(bot._watch_symbols) <= self._MAX_WATCH_SYMBOLS:
            return
        positions = set(bot.engine.portfolio.positions.keys()) if bot.engine else set()
        config_syms = set(bot.config.get("watch_symbols") or [])
        protected = positions | config_syms
        removable = [s for s in bot._watch_symbols if s not in protected]
        excess = len(bot._watch_symbols) - self._MAX_WATCH_SYMBOLS
        if excess > 0 and removable:
            to_remove = set(removable[:excess])
            bot._watch_symbols = [s for s in bot._watch_symbols if s not in to_remove]
            logger.debug(f"[감시 종목] {len(to_remove)}개 정리 → 현재 {len(bot._watch_symbols)}개")

    def _get_current_session(self) -> MarketSession:
        """현재 세션 (봇 위임)"""
        if hasattr(self.bot, '_get_current_session'):
            return self.bot._get_current_session()
        try:
            from ..utils.session import KRSession
            return KRSession().get_current_session()
        except ImportError:
            return MarketSession.CLOSED

    async def _send_error_alert(self, error_type: str, message: str, details: str = "",
                                critical: bool = False):
        """에러 알림 — CRITICAL 에러는 즉시 텔레그램 발송"""
        log_msg = f"[알림] {error_type}: {message}" + (f" | {details[:200]}" if details else "")
        is_critical = critical or error_type in self._CRITICAL_ERROR_TYPES
        if is_critical:
            logger.error(log_msg)
            try:
                alert_text = f"🚨 <b>[{error_type}]</b> {message}"
                if details:
                    alert_text += f"\n<pre>{details[:300]}</pre>"
                await send_alert(alert_text)
            except Exception as e:
                logger.error(f"CRITICAL 알림 텔레그램 발송 실패: {e}")
        else:
            logger.warning(log_msg)

    async def _exempt_sell_still_open(self, symbol: str) -> bool:
        """자동매도 금지 종목에 미체결 SELL 이 아직 살아 있을 수 있는가 (CORE-023).

        브로커 cancel 은 실패를 예외로 올리지 않고 건수만 준다(0건 = 소멸 또는 실패). 취소에 성공한
        주문만 브로커 추적에서 빠지므로, 취소 뒤에도 남아 있으면 거래소에 살아 있다고 본다.
        면제 등록 전에 나간 지정가의 pending 을 풀어 버리면 취소 재시도 대상에서 빠진 채 체결될 수 있다.
        """
        bot = self.bot
        if not (bot.exit_manager and bot.exit_manager.is_exit_exempt(symbol)):
            return False
        try:
            return any(o.symbol == symbol and o.is_active for o in await bot.broker.get_open_orders())
        except Exception as e:
            logger.warning(f"[청산 pending] {symbol} 면제 종목 미체결 확인 실패 — 유지: {e}")
            return True

    async def _cleanup_stale_pending(self):
        """교착 pending 정리 — price event 없이도 독립 실행 가능.

        타임아웃:
          - 장전 (09:00 미만): 5분
          - 정규장 이후:       3분
        """
        bot = self.bot
        if not bot._exit_pending_timestamps:
            return

        now_time = datetime.now()
        stale_minutes = 5 if now_time.hour < 9 else 3
        stale_cutoff = now_time - timedelta(minutes=stale_minutes)
        stale = [s for s, t in bot._exit_pending_timestamps.items() if t < stale_cutoff]

        # 취소 재시도 스로틀 — 이 함수는 WS 틱마다 호출되므로, 예외-유지 상태에서
        # 매 틱 취소 API를 때리면 KIS rate limit을 스스로 소진한다 (2026-08-05 재리뷰 P1)
        if not hasattr(self, '_stale_cancel_last_try'):
            self._stale_cancel_last_try: Dict[str, datetime] = {}
        # 취소 실패 유지 표식 {종목: (그 pending 의 등록 시각, 연속 '판단 불가' 횟수, 생존 경보 발송 여부)} (2026-09-21)
        # — 등록 시각에 묶어, 체결 등 다른 경로로 끝난 이전 pending 의 표식이 새 pending 에 새지 않게 한다
        if not hasattr(self, '_stale_cancel_miss'):
            self._stale_cancel_miss: Dict[str, Tuple[datetime, int, bool]] = {}

        for s in stale:
            # KIS 미체결 주문 먼저 취소
            # 취소 0건 = 주문 이미 소멸 → 해제 진행. API 예외 = 원 주문 생존 가능
            # → 해제하면 다음 tick에 동일 물량 SELL 재발행(이중 매도) 위험이므로
            #   유지 후 다음 사이클 재시도 (engine.py 폴백 경로와 동일 정책).
            #   단 15분 초과 시 영구 교착 방지 위해 강제 해제.
            # 2026-09-21: 브로커 cancel 은 실패를 예외로 올리지 않고 0 을 돌려준다 — 0건에 섞인
            #   "취소 실패(방금 체결/거래소 생존)"는 _keep_exit_pending_after_failed_cancel 이 가린다.
            _gen = bot._exit_pending_timestamps.get(s)  # 이 pending 의 세대(등록 시각) — await 뒤 재검증용
            if bot.broker and hasattr(bot.broker, 'cancel_all_for_symbol'):
                _last_try = self._stale_cancel_last_try.get(s)
                if _last_try is not None and (now_time - _last_try).total_seconds() < 60:
                    continue  # 60초 스로틀 — pending 유지, API 재호출 억제
                self._stale_cancel_last_try[s] = now_time
                try:
                    cancelled = await bot.broker.cancel_all_for_symbol(s)
                    if cancelled:
                        logger.info(f"[청산 pending] {s} KIS 주문 {cancelled}건 취소 완료")
                    if await self._keep_exit_pending_after_failed_cancel(s, now_time, _gen):
                        continue
                    self._stale_cancel_last_try.pop(s, None)
                except Exception as e:
                    _pending_age_min = (
                        now_time - bot._exit_pending_timestamps.get(s, now_time)
                    ).total_seconds() / 60
                    if _pending_age_min < 15:
                        logger.warning(
                            f"[청산 pending] {s} KIS 주문 취소 실패 — 원 주문 생존 가능, "
                            f"pending 유지 후 재시도 ({_pending_age_min:.0f}분 경과): {e}"
                        )
                        continue
                    logger.error(
                        f"[청산 pending] {s} 취소 실패 15분 초과 — 강제 해제 "
                        f"(수동 확인 필요): {e}"
                    )
                    self._stale_cancel_last_try.pop(s, None)
            if await self._exempt_sell_still_open(s):
                self._stale_cancel_last_try[s] = now_time  # 60초 뒤 재취소 (틱마다 API 를 때리지 않게)
                logger.error(f"[청산 pending] {s} 자동매도 금지 종목 SELL 취소 미확인 — pending 유지, 60초 뒤 재시도")
                continue
            if bot._exit_pending_timestamps.get(s) != _gen:
                # await(취소·생존 조회) 사이에 이 pending 이 체결로 끝나고 같은 종목의 새 청산 pending 이
                # 등록됐다 — 옛 주문의 결과로 새 pending·stage 를 풀면 그 청산이 중복 발행된다 (2026-09-21)
                logger.warning(f"[청산 pending] {s} 정리 중 pending 이 교체됨 → 해제 건너뜀")
                continue
            bot._exit_pending_symbols.discard(s)
            bot._exit_pending_timestamps.pop(s, None)
            self._stale_cancel_miss.pop(s, None)
            self._partial_exit_marks().pop(s, None)
            # RiskManager pending도 동기화 해제
            if bot.engine.risk_manager:
                await bot.engine.risk_manager.clear_pending(s)
            # ExitManager stage 롤백
            if bot.exit_manager:
                bot.exit_manager.rollback_stage(s)
            logger.warning(
                f"[청산 pending] {s} 타임아웃 해제 ({stale_minutes}분 초과, "
                f"RiskManager+ExitManager 동기화)"
            )

        # 엔진 RiskManager에서 이미 해제된 종목 → _exit_pending_symbols 동기화
        # stale_cutoff 체크 포함: 방금 등록된 exit pending이 즉시 청소되는 것 방지
        if bot._exit_pending_symbols and bot.engine.risk_manager:
            orphaned = [s for s in list(bot._exit_pending_symbols)
                        if s not in bot.engine.risk_manager._pending_orders
                        and bot._exit_pending_timestamps.get(s, now_time) < stale_cutoff]
            for s in orphaned:
                _gen = bot._exit_pending_timestamps.get(s)
                if bot.broker and hasattr(bot.broker, 'cancel_all_for_symbol'):
                    _lt = self._stale_cancel_last_try.get(s)
                    if _lt is not None and (now_time - _lt).total_seconds() < 60:
                        continue  # 60초 스로틀 (API 해머링 방지)
                    self._stale_cancel_last_try[s] = now_time
                    try:
                        cancelled = await bot.broker.cancel_all_for_symbol(s)
                        if cancelled:
                            logger.info(f"[청산 pending] {s} 고아 KIS 주문 {cancelled}건 취소 완료")
                        if await self._keep_exit_pending_after_failed_cancel(s, now_time, _gen):
                            continue
                        self._stale_cancel_last_try.pop(s, None)
                    except Exception as e:
                        # API 예외 = 원 주문 생존 가능 → 유지 후 다음 사이클 재시도
                        logger.warning(f"[청산 pending] {s} 고아 주문 취소 실패 — 유지: {e}")
                        continue
                if await self._exempt_sell_still_open(s):
                    self._stale_cancel_last_try[s] = now_time
                    logger.error(f"[청산 pending] {s} 자동매도 금지 종목 고아 SELL 취소 미확인 — 유지, 60초 뒤 재시도")
                    continue
                if bot._exit_pending_timestamps.get(s) != _gen:
                    continue  # 정리 중 pending 이 교체됨 — 새 pending 을 옛 결과로 풀지 않는다
                bot._exit_pending_symbols.discard(s)
                bot._exit_pending_timestamps.pop(s, None)
                self._stale_cancel_miss.pop(s, None)
                self._partial_exit_marks().pop(s, None)
                if bot.exit_manager:
                    bot.exit_manager.rollback_stage(s)
                logger.warning(f"[청산 pending] {s} 동기화 해제 (RiskManager에 없음 → 고아 pending 정리)")

    _MAX_EXIT_UNKNOWN = 2  # 연속 '판단 불가' 상한: 등록 후 약 3분 첫 회 대기 → 약 4분 1회 → 약 5분 2회에서 해제 (엔진 270초와 같은 예산)

    def _partial_exit_marks(self) -> Dict[str, datetime]:
        """분할 매도로 발행한 청산 pending 의 표식 {종목: 그 pending 의 등록 시각} (지연 생성 — 초기화 생략 하네스 호환)."""
        if not hasattr(self, '_partial_exit_pending'):
            self._partial_exit_pending: Dict[str, datetime] = {}
        return self._partial_exit_pending

    async def _keep_exit_pending_after_failed_cancel(self, s: str, now_time: datetime,
                                                     pending_ts: Optional[datetime]) -> bool:
        """취소가 실패했을 수 있는 **분할** 청산 pending 을 아직 풀면 안 되는가 — True 면 호출측이 해제·롤백을 건너뛴다.

        분할 매도로 발행한 pending(`_check_exit_signal` 이 `sell_partial` 로 등록하며 남긴 표식 — 등록 시각에
        묶인다)에만 적용한다. 전량 청산(손절·트레일링·EOD, 수량상 전량인 익절)은 재발행돼도 KIS 가 주문가능수량
        초과로 거절하므로 종전대로 즉시 해제해 손절 재판단을 늦추지 않는다. ExitManager `pending_stage` 로
        추정하지 않는다 — 아래 '롤백 없는 해제' 뒤에는 옛 익절 stage 가 남은 채 새 손절 pending 이 등록된다. 브로커가 그 종목의 활성 SELL 을 추적하지 않으면(취소 성공, 또는 엔진이 SELL 신호를 거부해
        주문이 없던 고아) 역시 종전대로 해제한다. 추적 중이면 취소 실패다: 첫 회는 조회 없이 60초 스로틀만큼
        기다린다 — 방금 체결됐는데 체결 확인이 아직 장부에서 빼지 않은 경우, 먼저 롤백하면 ExitManager.on_fill 의
        stage 승격이 사라져 같은 분할 익절이 다시 나간다. 그 뒤에는 거래소 실 미체결로 가린다(엔진과 같은 함수) —
        소멸이면 해제, 생존이면 상한 없이 유지(텔레그램 경보는 pending 당 1회), 판단 불가가 **연속** 2회(등록 후
        약 5분)면 이 장부와 엔진 pending 만 풀고 **stage 는 롤백하지 않는다**: 손절·트레일링 판정은 다시 열리고,
        같은 분할 익절의 재발행은 ExitManager pending 검증자(거래소 확인 후에만 만료)가 계속 막는다.
        """
        bot = self.bot
        rm = bot.engine.risk_manager
        if rm is None or pending_ts is None or self._partial_exit_marks().get(s) != pending_ts:
            return False
        cancelled = getattr(bot.broker, 'has_unresolved_cancel', None)
        if callable(cancelled) and cancelled(s) is True:
            # Keep the stage's fill uncertainty, but release the symbol-level
            # lock so a protective full exit can be considered. New partial
            # orders remain blocked by the broker observation guard.
            order_id = getattr(rm, '_pending_order_ids', {}).get(s)
            state = bot.exit_manager.get_state(s) if bot.exit_manager else None
            if order_id and state is not None and state.pending_stage is not None:
                owners = self.__dict__.setdefault('_canceled_exit_stage_owners', {})
                owners[order_id] = (state, state.pending_generation)
            bot._exit_pending_symbols.discard(s)
            bot._exit_pending_timestamps.pop(s, None)
            self._partial_exit_marks().pop(s, None)
            self._stale_cancel_miss.pop(s, None)
            await rm.clear_pending(s)
            logger.warning(f"[청산 pending] {s} 취소 체결 미확인 — 단계 보존, 보호 청산 재판단 허용")
            return True
        miss = self._stale_cancel_miss.get(s)
        waited = miss is not None and miss[0] == pending_ts  # 표식은 등록 시각에 묶는다(이전 pending 의 표식 무시)
        unknown_streak, alerted = (miss[1], miss[2]) if waited else (0, False)
        try:
            live = await rm.stale_order_still_live(s, OrderSide.SELL, confirm=waited)
        except Exception as e:
            logger.warning(f"[청산 pending] {s} 주문 생존 확인 오류: {e}")
            live = None
        if bot._exit_pending_timestamps.get(s) != pending_ts:
            return True  # 생존 조회 await 사이에 교체됐다 — 옛 주문의 결과를 새 pending 에 적용하지 않는다
        if bot.exit_manager and bot.exit_manager.is_exit_exempt(s):
            # 조회 await 중(또는 그 전에) 자동매도 금지로 등록됐다. 아래 판단 불가 상한의 자체 해제는 호출측의
            # 면제 확인을 건너뛰어(True 반환 → continue) 살아 있을 수 있는 면제 SELL 의 취소 재시도를 끊는다 →
            # False 로 돌려 호출측이 면제 확인을 하게 한다(브로커에 남아 있으면 pending 보존·60초 뒤 재취소).
            return False
        if live is False:
            return False
        unknown_streak = unknown_streak + 1 if live is None else 0
        if unknown_streak >= self._MAX_EXIT_UNKNOWN:
            logger.error(
                f"[청산 pending] {s} 주문 생존 확인 불가 연속 {unknown_streak}회 — stage 롤백 없이 pending 해제 "
                f"(손절 판정 재개, 분할 익절 재발행은 ExitManager 검증자가 보류 — 수동 확인 필요)"
            )
            bot._exit_pending_symbols.discard(s)
            bot._exit_pending_timestamps.pop(s, None)
            self._stale_cancel_miss.pop(s, None)
            self._partial_exit_marks().pop(s, None)
            self._stale_cancel_last_try.pop(s, None)
            await rm.clear_pending(s)
            return True
        age_min = (now_time - pending_ts).total_seconds() / 60
        should_alert = live is True and waited and not alerted
        self._stale_cancel_miss[s] = (pending_ts, unknown_streak, alerted or should_alert)
        # 60초 스로틀 표식(_stale_cancel_last_try)은 호출측이 취소 전에 세웠고 유지하는 동안 지우지 않는다
        if should_alert:
            try:
                await self._send_error_alert(
                    "청산 주문 취소 불가",
                    f"{s} 매도 주문이 거래소에 살아 있으나 취소되지 않습니다 — 이 종목의 청산 판정이 보류됩니다",
                    "MTS 에서 해당 미체결 주문을 확인·취소하면 다음 정리 주기(60초)에 재판단합니다.",
                    critical=True,
                )
            except Exception as e:  # 경보 실패가 호출측의 '예외 → 15분 넘으면 강제 해제'로 번지지 않게
                logger.error(f"[청산 pending] {s} 취소 불가 경보 발송 실패: {e}")
        else:
            logger.warning(f"[청산 pending] {s} 취소 실패 가능 — 원 주문 생존 가능, pending 유지 ({age_min:.0f}분 경과)")
        return True

    async def _check_exit_signal(self, symbol: str, current_price: Decimal,
                                market_data: Optional[Dict] = None):
        """분할 익절/손절 신호 확인"""
        bot = self.bot
        if not bot.exit_manager or not bot.broker:
            return

        # 절대 자동매도 금지 종목 — 실시간 청산 체크 전면 스킵
        if bot.exit_manager.is_exit_exempt(symbol):
            return

        # 자동 재개 체크
        if bot._pause_resume_at and datetime.now() >= bot._pause_resume_at:
            bot._pause_resume_at = None
            bot.engine.resume()
            logger.info("[엔진] 자동 재개: 일시정지 타이머 만료")

        try:
            await self._cleanup_stale_pending()

            # 이미 매도 주문이 진행 중이면 중복 방지
            if symbol in bot._exit_pending_symbols:
                return
            # 취소 실패로 유지 중이던 stale BUY 가 (FillEvent 없이 잔고 동기화로라도) 포지션이 됐으면
            # pending 을 풀어 아래 검사가 이 종목의 청산을 막지 않게 한다 (2026-09-21)
            if bot.engine.risk_manager:
                await bot.engine.risk_manager.release_kept_stale_buy(symbol)
            if bot.engine.risk_manager and symbol in bot.engine.risk_manager._pending_orders:
                return

            # 청산 실패 블랙리스트 체크
            if symbol in bot._sell_blocked_symbols:
                blocked_at = bot._sell_blocked_symbols[symbol]
                now_bl = datetime.now()
                if 9 <= now_bl.hour < 16 and blocked_at.hour < 9:
                    del bot._sell_blocked_symbols[symbol]
                    logger.info(f"[청산 차단 해제] {symbol} 정규장 시작으로 블랙리스트 해제")
                elif now_bl.date() > blocked_at.date():
                    del bot._sell_blocked_symbols[symbol]
                    logger.info(f"[청산 차단 해제] {symbol} 날짜 변경으로 블랙리스트 해제")
                else:
                    return

            position = bot.engine.portfolio.positions.get(symbol)
            if not position:
                return

            # theme_chasing post-entry diffusion 체크 (2026-04-21 도입, shadow 모드)
            # 진입 +30~60분 윈도우에서 확산 부진 시 경고 로깅 (자동 청산 X)
            if position.strategy == "theme_chasing":
                _theme_strat = (
                    bot.strategy_manager.strategies.get("theme_chasing")
                    if getattr(bot, "strategy_manager", None) else None
                )
                if _theme_strat and hasattr(_theme_strat, "check_post_entry_diffusion"):
                    try:
                        _theme_strat.check_post_entry_diffusion(symbol, current_price, position)
                    except Exception as _diff_e:
                        logger.debug(f"[테마확산체크] {symbol} 평가 오류: {_diff_e}")

            # theme_chasing 장마감 전 EOD 청산 (15:10 이후, 손실 포지션 우선 정리)
            # 2026-04-23 수정: pending 등록 누락으로 1~2초 내 동일 시그널 100+회 emit 버그 수정
            #   기존에는 emit만 하고 pending 미등록 → 다음 price tick에서 line 346 체크 전에
            #   엔진 큐가 처리 못 해 여러 번 통과 → 로그/큐 스팸. 이제 emit 직전에 pending 등록.
            _now_hm = datetime.now().strftime("%H:%M")
            if position.strategy == "theme_chasing" and _now_hm >= "15:10":
                _theme_pnl_pct = float(position.unrealized_pnl_pct)
                if _theme_pnl_pct < 1.0:  # 수익 +1% 미만이면 EOD 청산
                    logger.info(
                        f"[테마EOD] {symbol} 장마감 전 청산: "
                        f"수익률={_theme_pnl_pct:+.1f}% < +1.0% (갭리스크 방지)"
                    )
                    _eod_qty = position.quantity
                    # 동기적 pending 등록 (다음 tick에서 line 344 guard 즉시 작동)
                    bot._exit_pending_symbols.add(symbol)
                    bot._exit_pending_timestamps[symbol] = datetime.now()
                    bot._exit_reasons[symbol] = f"테마EOD: 수익률 {_theme_pnl_pct:+.1f}%"
                    # 매도 시그널 발행 (engine.on_signal 경유 → 정상 주문 경로)
                    _eod_signal = Signal(
                        symbol=symbol,
                        side=OrderSide.SELL,
                        strength=SignalStrength.STRONG,
                        strategy=(StrategyType(position.strategy) if position.strategy and position.strategy in {e.value for e in StrategyType} else StrategyType.THEME_CHASING),
                        price=current_price,
                        score=100.0,
                        confidence=1.0,
                        reason=f"테마EOD: 수익률 {_theme_pnl_pct:+.1f}%",
                        metadata={"source": "theme_eod", "quantity": _eod_qty},
                    )
                    _eod_event = SignalEvent.from_signal(_eod_signal, source="theme_eod")
                    await bot.engine.emit(_eod_event)
                    return

            # gap_and_go 손실 오버나잇 가드 (2026-08-19 — 규칙 3-4 대체)
            # 6월 부검: 6/11 오버나잇 사고(-175k)의 원인은 14:30+ 진입(기존 규칙 3-4의
            # 전제)이 아니라 손실 상태로 밤을 넘긴 것. 갭하락은 손절선을 관통하므로
            # (스톱은 장중에만 유효) 손실 포지션은 장마감 전에 정리한다.
            # 수익 포지션은 오버나잇 허용 — 추세 지속 가설이 유효한 상태.
            if position.strategy == "gap_and_go" and _now_hm >= "15:10":
                _gap_pnl_pct = float(position.unrealized_pnl_pct)
                if _gap_pnl_pct < 0.0:
                    logger.info(
                        f"[갭EOD] {symbol} 장마감 전 청산: "
                        f"수익률={_gap_pnl_pct:+.1f}% < 0% (손실 오버나잇 금지)"
                    )
                    _gap_qty = position.quantity
                    bot._exit_pending_symbols.add(symbol)
                    bot._exit_pending_timestamps[symbol] = datetime.now()
                    bot._exit_reasons[symbol] = f"갭EOD: 수익률 {_gap_pnl_pct:+.1f}%"
                    _gap_signal = Signal(
                        symbol=symbol,
                        side=OrderSide.SELL,
                        strength=SignalStrength.STRONG,
                        strategy=(StrategyType(position.strategy) if position.strategy in {e.value for e in StrategyType} else StrategyType.GAP_AND_GO),
                        price=current_price,
                        score=100.0,
                        confidence=1.0,
                        reason=f"갭EOD: 수익률 {_gap_pnl_pct:+.1f}%",
                        metadata={"source": "gap_eod", "quantity": _gap_qty},
                    )
                    _gap_event = SignalEvent.from_signal(_gap_signal, source="gap_eod")
                    await bot.engine.emit(_gap_event)
                    return

            # 전략별 청산 파라미터 적용
            exit_params = bot._strategy_exit_params.get(position.strategy, {}) if position.strategy else {}

            # RSI2 전략 전용 청산 (RSI(2) > 70):
            # ScreenedStock(장중 스크리너)에는 RSI(2) 없음 → batch_analyzer.monitor_positions에서
            # FDR 일봉 데이터로 30분마다 체크 (정확한 RSI(2) 계산)

            # pending 만료 대사 (2026-08-08 P0): 5분 초과 pending은 거래소 미체결
            # 확인 후에만 해제 — 살아있는 주문 위 재발행(이중 매도) 방지
            await bot.exit_manager.maybe_expire_pending(symbol)

            # ExitManager.update_price() → Optional[Tuple[action, quantity, reason]]
            exit_result = bot.exit_manager.update_price(symbol, current_price, market_data=market_data)

            if exit_result:
                action, quantity, reason = exit_result
                if not quantity or quantity <= 0:
                    quantity = position.quantity

                logger.info(
                    f"[청산] {symbol} {reason}: {quantity}주 "
                    f"(현재가={current_price:,.0f})"
                )

                # pending 등록
                _registered_at = datetime.now()
                bot._exit_pending_symbols.add(symbol)
                bot._exit_pending_timestamps[symbol] = _registered_at
                bot._exit_reasons[symbol] = reason
                # 분할 매도 표식 — 취소 실패 시 '살아 있는 주문 위 재발행' 관문은 분할 매도에만 건다 (2026-09-21)
                if action == "sell_partial":
                    self._partial_exit_marks()[symbol] = _registered_at
                else:
                    self._partial_exit_marks().pop(symbol, None)

                # 매도 시그널 발행
                signal = Signal(
                    symbol=symbol,
                    side=OrderSide.SELL,
                    strength=SignalStrength.STRONG,
                    strategy=(StrategyType(position.strategy) if position.strategy and position.strategy in {e.value for e in StrategyType} else StrategyType.SEPA_TREND),
                    price=current_price,
                    score=100.0,
                    confidence=1.0,
                    reason=reason,
                    metadata={
                        "source": "exit_manager",
                        "quantity": quantity,
                        "exit_action": action,
                    },
                )
                event = SignalEvent.from_signal(signal, source="exit_manager")
                await bot.engine.emit(event)

        except Exception as e:
            logger.error(f"[청산] {symbol} 체크 오류: {e}", exc_info=True)
            # pending 교착 방지: 예외 시 반드시 해제
            bot._exit_pending_symbols.discard(symbol)
            bot._exit_pending_timestamps.pop(symbol, None)
            bot._exit_reasons.pop(symbol, None)
            # 엔진 RiskManager의 pending도 해제 (좀비 방지)
            if bot.engine.risk_manager:
                try:
                    await bot.engine.risk_manager.clear_pending(symbol)
                except Exception:
                    pass
            # ExitManager 단계 롤백 (실패한 매도 시도의 단계 복원)
            if bot.exit_manager:
                try:
                    bot.exit_manager.rollback_stage(symbol)
                except Exception:
                    pass

    def _resolve_registration_params(self, strategy):
        """sync 경로 ExitManager 등록 파라미터 — 우선순위 strategy → _sync → {} (복사본 반환).

        최초 sync 등록과 fill_check 재시도가 같은 청산 정책을 쓰게 하는 단일 조회점
        (2026-09-14 리뷰 F6: 재시도가 `_sync` 폴백을 잃고 빈 설정으로 등록하던 결함).
        """
        params = self.bot._strategy_exit_params
        fallback = params.get("_sync", {})
        return dict(params.get(strategy, fallback) if strategy else fallback)

    def _exit_basis_is_idle(self, symbol, state):
        """알려진 로컬 pending만 사용한다. 미지원 adapter는 평단 보정을 허용하지 않는다."""
        bot = self.bot
        orders = getattr(bot.broker, '_pending_orders', None)
        risk = getattr(bot.engine, 'risk_manager', None)
        pending = getattr(risk, '_pending_orders', None)
        quantities = getattr(risk, '_pending_quantities', None)
        return (isinstance(orders, dict) and isinstance(pending, set)
                and isinstance(quantities, dict)
                and all(getattr(order, 'symbol', None) not in (None, symbol)
                        for order in orders.values())
                and symbol not in pending and symbol not in quantities
                and symbol not in bot._exit_pending_symbols
                and state.pending_stage is None and state.pending_since is None
                and not state.pending_target_qty and not state.pending_filled_qty)

    def _capture_exit_basis(self):
        bot = self.bot
        generation = getattr(bot.engine, '_position_update_generation', None)
        captured = {}
        manager = bot.exit_manager
        if (type(generation) is not int or manager is None
                or not callable(getattr(manager, 'reconcile_entry_basis', None))):
            return generation, captured
        for symbol, pos in bot.engine.portfolio.positions.items():
            state = manager.get_state(symbol)
            if state is not None and self._exit_basis_is_idle(symbol, state):
                captured[symbol] = (pos, pos.quantity, pos.avg_price,
                                    state, state.remaining_quantity, state.entry_price)
        return generation, captured

    def _reconcile_exit_basis(self, symbol, broker_position, snapshot):
        bot = self.bot
        generation, captured = snapshot
        previous = captured.get(symbol)
        if previous is None or generation != getattr(bot.engine, '_position_update_generation', None):
            return
        pos, qty, avg, state, remaining, entry = previous
        if (bot.engine.portfolio.positions.get(symbol) is not pos
                or bot.exit_manager.get_state(symbol) is not state
                or (pos.quantity, pos.avg_price, state.remaining_quantity, state.entry_price)
                   != (qty, avg, remaining, entry)
                or not self._exit_basis_is_idle(symbol, state)):
            return
        if not (qty == broker_position.quantity == remaining and qty > 0):
            logger.warning(f"[동기화] {symbol} 청산 평단 보정 보류: 수량 대사 필요 (체결 추정 없음)")
            return
        if bot.exit_manager.reconcile_entry_basis(broker_position) and entry != state.entry_price:
            logger.info(f"[동기화] {symbol} 청산 평단 보정: {entry} → {state.entry_price} (수량·단계 보존)")

    def _reconciliation_token(self):
        """전체 계좌의 로컬 유휴 경계만 증명한다. 거래소 as-of 경계가 아니다."""
        bot = self.bot
        engine_token = getattr(bot.engine, 'reconciliation_token', None)
        broker_token = getattr(bot.broker, 'reconciliation_token', None)
        risk = getattr(bot.engine, 'risk_manager', None)
        pending = getattr(risk, '_pending_orders', None)
        quantities = getattr(risk, '_pending_quantities', None)
        if (not callable(engine_token) or not callable(broker_token)
                or not isinstance(pending, set) or not isinstance(quantities, dict)
                or pending or quantities
                or getattr(self, '_fill_handoff_active', False)
                or getattr(self, '_pending_fill_handoffs', {})):
            return None
        engine_value, broker_value = engine_token(), broker_token()
        if engine_value is None or broker_value is None:
            return None
        return (id(bot.engine), id(bot.broker), id(bot.engine.portfolio), id(risk),
                engine_value, broker_value, getattr(self, '_fill_handoff_generation', 0))

    SYNC_DEFER_ALERT_MINUTES = 15  # 보류가 이보다 길면 실패로 승격·경보 (2026-10-02 48차 P1-4)

    def _defer_portfolio_sync(self, reason):
        self._portfolio_sync_deferred_reason = reason
        now = datetime.now()
        since = getattr(self, '_portfolio_sync_deferred_since', None)
        if since is None:
            since = self._portfolio_sync_deferred_since = now
        failed = (any(item.portfolio_applied is False for item in
                      getattr(self.bot.engine, '_unapplied_fills', {}).values())
                  or any(item.get('failed') for item in
                         getattr(self, '_pending_fill_handoffs', {}).values()))
        stale = now - since >= timedelta(minutes=self.SYNC_DEFER_ALERT_MINUTES)
        if failed or stale:
            # 실패로 표시된 보류와 시한을 넘긴 보류는 둘 다 매수 건강성 검사·정체 경보로 올린다.
            if self.bot.risk_manager and hasattr(self.bot.risk_manager, 'set_sync_status'):
                self.bot.risk_manager.set_sync_status(False)
            detail = "체결 적용/후처리 실패 대사 필요" if failed else f"보류 {self.SYNC_DEFER_ALERT_MINUTES}분 초과: {reason}"
            _hb.record_failure("kr_portfolio_sync", detail)
            if not getattr(self, '_portfolio_sync_defer_alerted', False):
                self._portfolio_sync_defer_alerted = True
                logger.error(f"[동기화] 잔고 동기화 정지 — {detail} (보류 시작 {since:%H:%M:%S})")
                try:
                    asyncio.create_task(send_alert(
                        f"⚠️ 잔고 동기화 정지: {detail}\n보류 시작 {since:%m-%d %H:%M} — 수동 매매/외부 체결 미반영, 매수 건강성 차단"))
                except RuntimeError:
                    pass  # 이벤트 루프 밖(시험)에서는 로그만 남긴다
            else:
                logger.warning(f"[동기화] 잔고 동기화 정지 지속 — {detail}")
            return
        logger.info(f"[동기화] 상태 보존·다음 주기 대기: {reason}")
        _hb.record_idle("kr_portfolio_sync", reason)

    @with_request_source("portfolio_sync")
    async def _sync_portfolio(self):
        """KIS API와 포트폴리오 동기화"""
        bot = self.bot
        if not bot.broker:
            return

        _hb.record_attempt("kr_portfolio_sync")
        try:
            _sync_token = self._reconciliation_token()
            if _sync_token is None:
                self._defer_portfolio_sync("로컬 주문/체결 처리 중 또는 적용 확인 불가")
                return
            # 첫 await 전에 캡처한다. 적용 직전 재검사와 평단 쓰기 사이에는 await가 없다.
            _basis_snapshot = self._capture_exit_basis()
            # 1. KIS API에서 실제 잔고/포지션 조회 (lock 밖에서 수행 - IO 작업)
            balance = await bot.broker.get_account_balance()
            if not balance:
                logger.warning("포트폴리오 동기화: 잔고 조회 실패")
                if bot.risk_manager and hasattr(bot.risk_manager, 'set_sync_status'):
                    bot.risk_manager.set_sync_status(False)
                _hb.record_failure("kr_portfolio_sync", "잔고 조회 실패")
                return
            _cash_verified = True
            try:
                available_cash = Decimal(str(balance['available_cash']))
                if (balance.get('available_cash_verified', True) is not True
                        or not available_cash.is_finite() or available_cash < 0):
                    raise ValueError("invalid cash")
            except (KeyError, ValueError, ArithmeticError):
                # 현금만 보류한다. 포지션 대사(유령·누락·평단)는 계속 진행해 매수가능조회 일시 실패가
                # 보유 정합을 미루지 않게 한다 (48차 P2). 매수 건강성 검사는 종전대로 실패로 센다.
                _cash_verified = False
                available_cash = None
                if bot.risk_manager and hasattr(bot.risk_manager, 'set_sync_status'):
                    bot.risk_manager.set_sync_status(False)
                _hb.record_failure("kr_portfolio_sync", "가용 현금 누락/유효하지 않음 — 현금 보류, 포지션만 대사")
                logger.warning("[동기화] 가용 현금 미검증 → 현금 갱신 보류, 포지션 대사만 진행")
            kis_positions = await bot.broker.get_positions()

            # 2. API 빈 결과 방어: lock 밖에서 재시도 (lock 내 sleep 방지)
            bot_symbols = set(bot.engine.portfolio.positions.keys())
            kis_symbols = set(kis_positions.keys()) if kis_positions else set()
            # 잔고 응답의 주식평가액이 0이면 진짜 빈 계좌(수동 전량 매도 등) — 유령 정리로 진행.
            # 평가액 > 0 인데 포지션 0건일 때만 API 오류로 본다 (2026-09-03)
            _kis_stock_value = float(balance.get("stock_value") or 0)
            # 재시도 조건 두 갈래 (2026-09-14 리뷰 F3): 전체 빈 응답은 매도 pending 여부와 무관하게 방어하고,
            # 부분 누락(일부 종목만 빠짐)만 매도 pending 종목을 정상 누락으로 제외한다 (2026-09-13).
            # 기존엔 pending 제외 집합 하나로 판정해 봇 보유 전부가 매도 pending이면 빈 응답을 재조회 없이
            # 유령 루프로 넘겼고, pending 31분이면 실제 포지션을 삭제했다.
            # 기동 보유 조회가 실패하면 로컬 보유도 비어 있다. 기준자본이 미확정인
            # 첫 대사 역시 잔고상 주식평가액과 빈 보유 응답의 모순을 확인해야 한다.
            needs_initial_positions = getattr(bot, '_kr_capital_baseline_pending', False) is True
            empty_inconsistent = (bool(bot_symbols) or needs_initial_positions) and not kis_symbols and _kis_stock_value > 0
            partial_missing = (bot_symbols - kis_symbols) - bot._exit_pending_symbols
            needs_retry = empty_inconsistent or (bool(partial_missing) and _kis_stock_value > 0)
            if needs_retry:
                _why = (
                    f"KIS 포지션 0건 응답(주식평가액 {_kis_stock_value:,.0f}원, 봇 보유 {len(bot_symbols)}건)"
                    if empty_inconsistent else
                    f"KIS 포지션 응답에 봇 보유 {len(partial_missing)}/{len(bot_symbols)}건 누락"
                    f"({', '.join(sorted(partial_missing))})"
                )
                logger.warning(f"[동기화] {_why} → 5초 후 재시도")
                await asyncio.sleep(5)
                with request_source("portfolio_sync_consistency_retry"):
                    kis_positions = await bot.broker.get_positions()
                kis_symbols = set(kis_positions.keys()) if kis_positions else set()
                # 재시도에도 평가액 양수·전체 빈 응답이면 동기화 실패 기록 + 상태 보존
                # (pending 경과 시간·좀비 후보 마킹은 이 방어를 우회하지 못한다)
                if (bool(bot_symbols) or needs_initial_positions) and not kis_symbols and _kis_stock_value > 0:
                    logger.warning(
                        "[동기화] 재시도에도 KIS 포지션 0건 → API 오류로 간주, 동기화 건너뜀"
                    )
                    if bot.risk_manager and hasattr(bot.risk_manager, 'set_sync_status'):
                        bot.risk_manager.set_sync_status(False)
                    _hb.record_failure("kr_portfolio_sync", _why)
                    return

            # 메타 복원은 비동기 준비 단계다. 최종 검사 이후 상태 변경에는 await 금지.
            new_positions = {s: p for s, p in (kis_positions or {}).items()
                             if s not in bot.engine.portfolio.positions}
            if new_positions and hasattr(bot, '_restore_position_metadata'):
                await bot._restore_position_metadata(new_positions)

            # 3. 모든 await 뒤 같은 로컬 유휴 세대일 때만 일괄 수정한다.
            async with bot._portfolio_lock:
                if _sync_token != self._reconciliation_token():
                    self._defer_portfolio_sync("잔고 조회 중 로컬 주문/체결 세대 변경")
                    return
                self._portfolio_sync_deferred_reason = None
                self._portfolio_sync_deferred_since = None
                self._portfolio_sync_defer_alerted = False
                portfolio = bot.engine.portfolio
                kis_symbols = set(kis_positions.keys()) if kis_positions else set()
                bot_symbols = set(portfolio.positions.keys())

                # 유령 포지션 제거 (매도 pending 중인 종목은 보호)
                # 2026-06-09: 좀비 후보 마킹 또는 30분+ stale pending이면 강제 제거
                _zombie_candidates = getattr(
                    bot.engine.risk_manager, "_zombie_candidate_symbols", set()
                ) if hasattr(bot.engine, "risk_manager") else set()
                ghost_symbols = bot_symbols - kis_symbols
                for _s in list(self._exempt_missing_count):
                    if _s in kis_symbols:
                        del self._exempt_missing_count[_s]
                for symbol in ghost_symbols:
                    # exit_exempt(자동매도 금지) 종목은 부분 응답 1회로 제거하지 않는다 —
                    # 재시도 포함 3주기 연속 누락일 때만 실제 부재로 본다 (2026-09-13, 펩트론 사고 예방)
                    if bot.exit_manager and bot.exit_manager.is_exit_exempt(symbol):
                        _miss = self._exempt_missing_count.get(symbol, 0) + 1
                        self._exempt_missing_count[symbol] = _miss
                        if _miss < 3:
                            logger.warning(
                                f"[동기화] {symbol} KIS 응답 누락 {_miss}/3회 — exit_exempt 종목이라 유령 제거 보류"
                            )
                            continue
                        self._exempt_missing_count.pop(symbol, None)
                    # 좀비 후보 마킹된 경우 즉시 제거 (KIS 수량초과 N회 누적)
                    _forced_remove = symbol in _zombie_candidates
                    if not _forced_remove and symbol in bot._exit_pending_symbols:
                        _pts = bot._exit_pending_timestamps.get(symbol)
                        _elapsed = (datetime.now() - _pts).total_seconds() if _pts else 0
                        # 30분+ pending이면 강제 유령 처리 (stale 매도 시도 무한반복 방지)
                        if _elapsed >= 1800:
                            logger.warning(
                                f"[동기화] {symbol} 매도 pending 30분 초과 ({_elapsed:.0f}초) → 강제 유령 정리"
                            )
                            _forced_remove = True
                        else:
                            logger.info(
                                f"[동기화] {symbol} 매도 pending 중 ({_elapsed:.0f}초) → 유령 판정 보류"
                            )
                            continue
                    pos = portfolio.positions[symbol]
                    logger.warning(
                        f"[동기화] 유령 포지션 제거: {symbol} {pos.name} "
                        f"({pos.quantity}주 @ {pos.avg_price:,.0f}원)"
                        f"{' [좀비 후보]' if symbol in _zombie_candidates else ''}"
                    )
                    del portfolio.positions[symbol]
                    if bot.exit_manager:
                        bot.exit_manager.remove_position(symbol)
                    bot._exit_pending_symbols.discard(symbol)
                    bot._exit_pending_timestamps.pop(symbol, None)
                    bot._sell_blocked_symbols.pop(symbol, None)
                    # 좀비 카운터/마킹 정리
                    if hasattr(bot.engine, "risk_manager"):
                        _rm = bot.engine.risk_manager
                        if hasattr(_rm, "_zombie_candidate_symbols"):
                            _rm._zombie_candidate_symbols.discard(symbol)
                        if hasattr(_rm, "_kis_qty_mismatch_count"):
                            _rm._kis_qty_mismatch_count.pop(symbol, None)

                # 누락 포지션 추가
                new_symbols = kis_symbols - bot_symbols
                for symbol in new_symbols:
                    pos = kis_positions[symbol]
                    if not pos.strategy and symbol in bot._symbol_strategy:
                        pos.strategy = bot._symbol_strategy[symbol]
                    portfolio.positions[symbol] = pos
                    logger.info(
                        f"[동기화] 포지션 추가: {symbol} {pos.name} "
                        f"({pos.quantity}주 @ {pos.avg_price:,.0f}원, "
                        f"전략={pos.strategy or '?'})"
                    )
                    if bot.exit_manager:
                        # 전략별 청산 파라미터 (sync 포지션은 _sync 폴백) — 재시도와 같은 조회점
                        _ep = self._resolve_registration_params(pos.strategy)
                        try:
                            bot.exit_manager.register_position(
                                pos,
                                stop_loss_pct=_ep.get("stop_loss_pct"),
                                trailing_stop_pct=_ep.get("trailing_stop_pct"),
                                first_exit_pct=_ep.get("first_exit_pct"),
                                second_exit_pct=_ep.get("second_exit_pct"),
                                third_exit_pct=_ep.get("third_exit_pct"),
                                first_exit_ratio=_ep.get("first_exit_ratio"),
                                second_exit_ratio=_ep.get("second_exit_ratio"),
                                third_exit_ratio=_ep.get("third_exit_ratio"),
                                stale_high_days=_ep.get("stale_high_days"),
                                is_core=_ep.get("is_core", False),
                                max_holding_days=_ep.get("max_holding_days"),
                                trailing_activate_pct=_ep.get("trailing_activate_pct"),
                                atr_pct_hint=_ep.get("atr_pct"),
                            )
                        except Exception as _reg_e:
                            # 등록 실패해도 포지션은 유지하고 fill_check 주기에 재시도 (미등록 = 손절 부재)
                            self._pending_exit_registrations.add(symbol)
                            logger.warning(f"[동기화] {symbol} ExitManager 등록 실패 → 재시도 대기열: {_reg_e}")
                    if symbol not in bot._watch_symbols:
                        bot._watch_symbols.append(symbol)
                    # V자 반등 재진입 1회권 소진 — fill_check가 체결을 못 잡고
                    # sync로만 포지션이 반영되는 경로 보강 (2026-08-05 재리뷰 P2)
                    if bot.risk_manager and hasattr(bot.risk_manager, 'on_buy_filled'):
                        try:
                            bot.risk_manager.on_buy_filled(symbol)
                        except Exception as _obe:
                            logger.debug(f"[동기화] on_buy_filled 오류 (무시): {_obe}")

                # 기존 포지션 수량/가격 업데이트
                common_symbols = bot_symbols & kis_symbols
                for symbol in common_symbols:
                    bot_pos = portfolio.positions[symbol]
                    kis_pos = kis_positions[symbol]
                    self._reconcile_exit_basis(symbol, kis_pos, _basis_snapshot)
                    if bot_pos.quantity != kis_pos.quantity:
                        logger.warning(
                            f"[동기화] 수량 수정: {symbol} "
                            f"{bot_pos.quantity}주 → {kis_pos.quantity}주"
                        )
                        bot_pos.quantity = kis_pos.quantity
                    if (kis_pos.avg_price.is_finite() and kis_pos.avg_price > 0
                            and bot_pos.avg_price != kis_pos.avg_price):
                        logger.info(
                            f"[동기화] 평단가 수정: {symbol} "
                            f"{bot_pos.avg_price:,.0f}원 → {kis_pos.avg_price:,.0f}원"
                        )
                        bot_pos.avg_price = kis_pos.avg_price
                    if kis_pos.current_price > 0:
                        bot_pos.current_price = kis_pos.current_price

                # 최초 확정은 부분 포지션 응답도 방어한다. 조회된 보유분의 보호
                # 관리는 계속하지만 요약과 합계가 맞기 전 현금·기준자본은 보류한다.
                if (needs_initial_positions
                        and (not initial_holdings_match_balance(balance, kis_positions)
                             or not initial_holdings_match_balance(balance, portfolio.positions))):
                    _cash_verified = False
                    if bot.risk_manager and hasattr(bot.risk_manager, 'set_sync_status'):
                        bot.risk_manager.set_sync_status(False)
                    _hb.record_failure("kr_portfolio_sync", "최초 보유 평가액 불일치 — 기준자본 확정 보류")
                    logger.warning("[동기화] 최초 보유 평가액 불일치 — 현금/기준자본 보류, 보유 보호 계속")

                # 현금 동기화 (미검증이면 보류)
                old_cash = portfolio.cash
                if _cash_verified:
                    portfolio.cash = available_cash
                    confirm_cash = getattr(bot, '_confirm_kr_cash', None)
                    if callable(confirm_cash):
                        confirm_cash(available_cash)
                    if abs(old_cash - available_cash) > 1000:
                        logger.info(
                            f"[동기화] 현금 수정: {old_cash:,.0f}원 → {available_cash:,.0f}원"
                        )

                # lock 안에서 로깅 값 캡처
                _log_ghost = len(ghost_symbols)
                _log_new = len(new_symbols)
                _log_total = len(portfolio.positions)
                _log_cash = float(portfolio.cash)
                _log_equity = float(portfolio.total_equity)

            changes = _log_ghost + _log_new
            if changes > 0:
                logger.info(
                    f"[동기화] 완료: 제거={_log_ghost}, "
                    f"추가={_log_new}, "
                    f"보유={_log_total}종목"
                )
                trading_logger.log_portfolio_sync(
                    ghost_removed=_log_ghost,
                    new_added=_log_new,
                    total_positions=_log_total,
                    cash=_log_cash,
                    total_equity=_log_equity,
                )
            else:
                logger.debug(
                    f"[동기화] 확인 완료: 보유={_log_total}종목, 변경 없음"
                )

            # 동기화 성공 → 리스크 매니저에 알림
            if bot.risk_manager and hasattr(bot.risk_manager, 'set_sync_status'):
                if _cash_verified:  # 현금 미검증 동기화는 건강 복구로 세지 않는다 (48차 P2)
                    bot.risk_manager.set_sync_status(True)
            if _cash_verified:  # 현금 미검증 주기는 실패 기록을 유지해 정체 경보가 유지되게 (48차 P2 리뷰)
                _hb.record_success("kr_portfolio_sync")

        except Exception as e:
            logger.error(f"포트폴리오 동기화 오류: {e}")
            if bot.risk_manager and hasattr(bot.risk_manager, 'set_sync_status'):
                bot.risk_manager.set_sync_status(False)
            _hb.record_failure("kr_portfolio_sync", str(e))

    async def _run_strategic_prescan(self):
        """15:35 전략적 사전분석 (배치 스캔 직전 수급 추세 + VCP 탐지)"""
        logger.info("[전략적분석] ===== 사전분석 시작 =====")
        try:
            from ..signals.strategic.supply_trend import SupplyTrendDetector

            supply_detector = SupplyTrendDetector(
                kis_market_data=self.bot.kis_market_data
            )
            supply_results = await supply_detector.detect_accumulation()
            logger.info(f"[전략적분석] 수급 추세 {len(supply_results)}종목 탐지")
            logger.info("[전략적분석] 사전분석 완료 (VCP는 배치 스캔 시 통합)")

        except Exception as e:
            logger.error(f"[전략적분석] 사전분석 오류: {e}")
            logger.error(traceback.format_exc())

    async def _run_llm_regime_classifier(self, label: str = "08:10"):
        """LLM 시장 레짐 분류기 — 배치 스캔 전 또는 장중 시장 성격 판단

        Args:
            label: 프롬프트에 표시할 기준 시각 (예: "08:10", "12:00 (장중 업데이트)")
        """
        logger.info(f"[LLM레짐] ===== 시장 레짐 분류 시작 ({label}) =====")
        try:
            import json
            from pathlib import Path
            from ..utils.llm import get_llm_manager, LLMTask

            cache_dir = Path.home() / ".cache" / "ai_trader"
            cache_dir.mkdir(parents=True, exist_ok=True)

            # 1. daily_bias.json 읽기 (전날 LLM 리뷰 결과)
            bias_data = {}
            bias_path = cache_dir / "daily_bias.json"
            if bias_path.exists():
                try:
                    bias_data = json.loads(bias_path.read_text(encoding="utf-8"))
                except Exception:
                    pass
            assessment = bias_data.get("assessment", "unknown")
            top_lesson = bias_data.get("top_lesson", "")

            now = _now_kst()
            missing_fields: List[str] = []

            # 2. US 마감 데이터 — 공급자(C)의 정규화 키 우선, 없으면 표시명 별칭 폴백
            #    결측은 0 이 아니라 None — 프롬프트에 "결측" 으로 실린다 (2026-09-14 리뷰 ③)
            sp500_pct = nasdaq_pct = sox_pct = vix = None
            us_as_of = None
            us_source = "us_market_data.get_overnight_signal"
            try:
                from ..data.providers.us_market_data import get_us_market_data
                umd = get_us_market_data()
                overnight = await umd.get_overnight_signal()
                indices = overnight.get("indices", {})
                norm = overnight.get("indices_normalized") or {}

                def _norm(key: str, field: str = "change_pct") -> Optional[float]:
                    entry = norm.get(key)
                    if not isinstance(entry, dict) or entry.get("missing"):
                        return None
                    value = entry.get(field)
                    try:
                        return float(value) if value is not None else None
                    except (TypeError, ValueError):
                        return None

                sp500_pct = _norm("SP500")
                if sp500_pct is None:
                    sp500_pct = _index_field(indices, "SP500", "S&P500")
                nasdaq_pct = _norm("NASDAQ")
                if nasdaq_pct is None:
                    nasdaq_pct = _index_field(indices, "NASDAQ")
                sox_pct = _norm("SOX")
                if sox_pct is None:
                    sox_pct = _index_field(indices, "SOX", "반도체(SOX)")
                # VIX 는 레벨 지표라 price 필드를 쓴다
                vix = _norm("VIX", "price")
                if vix is None:
                    vix = _index_field(indices, "VIX", "VIX(공포지수)",
                                       fields=("value", "price"))

                # as_of(실제 체결 시각)와 fetched_at(조회 시각)을 구분 표기한다.
                # 월요일 07:00 조회한 금요일 마감치를 "신선" 으로 읽으면 안 된다.
                _ref = next(
                    (e for k in ("SP500", "NASDAQ", "SOX")
                     if isinstance((e := norm.get(k)), dict) and not e.get("missing")),
                    None,
                )
                _fetched_at = (_ref or {}).get("fetched_at") or now.isoformat(timespec="seconds")
                _market_time = (_ref or {}).get("as_of")
                us_as_of = (
                    f"마감 {_market_time}, 조회 {_fetched_at}" if _market_time
                    else f"조회 {_fetched_at} (시장 시각 미제공)"
                )
            except Exception as e:
                logger.debug(f"[LLM레짐] US 데이터 조회 실패: {e}")
                us_source = f"조회 실패({type(e).__name__})"
            for _name, _val in (("SP500", sp500_pct), ("NASDAQ", nasdaq_pct),
                                ("SOX", sox_pct), ("VIX", vix)):
                if _val is None:
                    missing_fields.append(_name)

            # 3. KR 지수 — 08:20 스크리너 메모리 + (장중이면) 최신 지수 재조회
            #    2026-09-14: 12:00 재분류가 아침 캐시만 보고 당일 -3.34% 급락을 놓쳤다.
            c5 = c20 = None
            kospi_today_pct = kosdaq_today_pct = None
            kr_as_of = "스크리너 캐시 없음"
            kr_source = "batch_analyzer._screener._kospi_closes"
            _closes: List[float] = []
            _last_bar_date = None
            _bars_source = None
            _proxy_bars = False
            try:
                _screener = getattr(self.bot.batch_analyzer, "_screener", None) \
                    if getattr(self.bot, "batch_analyzer", None) else None
                if _screener is not None:
                    _closes = [float(x) for x in (getattr(_screener, "_kospi_closes", None) or [])]
                    _last_bar_date = getattr(_screener, "_kospi_last_bar_date", None)
                    _bars_source = getattr(_screener, "_kospi_source", None)
                    _proxy_bars = _bars_source == "FDR:069500"
                    _loaded_at = getattr(_screener, "_kospi_loaded_at", None)
                    if _closes:
                        kr_as_of = (
                            f"{_loaded_at:%Y-%m-%d %H:%M} (스크리너 벤치마크 로드)"
                            if _loaded_at is not None else "로드 시각 미상 (스크리너 캐시)"
                        )
                    # 로드 시각은 봉 신선도의 증거가 아니다. 스크리너의 검증 결과와
                    # 날짜를 함께 확인하며, 호환 객체도 마지막 봉 날짜 없이 사용하지 않는다.
                    _lb = (_last_bar_date.date() if isinstance(_last_bar_date, datetime)
                           else _last_bar_date)
                    _history_action, _history_reason = _today_bar_action(_lb, now.date())
                    _status_reader = getattr(_screener, "get_benchmark_status", None)
                    if callable(_status_reader):
                        _status = _status_reader(now=now)
                        if _status.get("status") != "fresh":
                            _history_action = None
                            _history_reason = _status.get("reason") or "benchmark_missing"
                    if any(not math.isfinite(x) or x <= 0 for x in _closes):
                        _history_action, _history_reason = None, "invalid_close_history"
                    if _history_action is None:
                        _closes = []
                        missing_fields.append(f"KOSPI봉({_history_reason})")
                        kr_as_of = f"{kr_as_of} — 자료 제외({_history_reason})"
                    else:
                        c5 = _pct_change(_closes, 5)
                        c20 = _pct_change(_closes, 20)
            except Exception as e:
                _closes = []
                c5 = c20 = None
                logger.debug(f"[LLM레짐] KOSPI 캐시 조회 실패: {e}")

            # 현재 지수의 as_of(kr_as_of)와 **봉 기반 지표(c5/c20)의 as_of** 를 분리한다.
            # 장중 재조회가 성공해도 봉 계열이 갱신되지 않을 수 있다 (T10 F13).
            kr_bars_as_of = kr_as_of

            _intraday_window = (
                _INTRADAY_REFRESH_FROM <= (now.hour, now.minute) <= _INTRADAY_REFRESH_UNTIL
            )
            if _intraday_window:
                _kis_md = getattr(self.bot, "kis_market_data", None)
                _fetched = {}
                if _kis_md is not None:
                    for _code in ("0001", "1001"):
                        try:
                            _data = await _kis_md.fetch_index_price(_code)
                        except Exception as e:
                            logger.debug(f"[LLM레짐] 지수 {_code} 조회 실패: {e}")
                            _data = None
                        if isinstance(_data, dict) and _data.get("change_pct") is not None:
                            _fetched[_code] = _data
                if "0001" in _fetched:
                    kospi_today_pct = float(_fetched["0001"]["change_pct"])
                    _level = _fetched["0001"].get("price")
                    kr_as_of = now.isoformat(timespec="seconds")
                    kr_source = "kis_market_data.fetch_index_price(0001/1001)"
                    # 당일 잠정 종가를 봉 계열에 반영해 5일·20일 재계산.
                    #   오늘 봉이 이미 있으면 **교체**(오전 값이 최신처럼 남는 것 방지),
                    #   직전 거래일까지만 있으면 **추가**,
                    #   날짜 미상·중간 거래일 누락이면 재계산하지 않고 사유를 남긴다 (T10 F13).
                    # 스크리너 메모리는 변형하지 않는다 — 로컬 series 로만 계산하므로
                    # 같은 날 재실행해도 당일 봉이 중복 누적되지 않는다.
                    _lb = (_last_bar_date.date() if isinstance(_last_bar_date, datetime)
                           else _last_bar_date)
                    _bar_action, _bar_reason = _today_bar_action(_lb, now.date())
                    if _level is None:
                        _bar_action, _bar_reason = None, "당일 지수 가격 결측"
                    elif len(_closes) < 6:
                        _bar_action, _bar_reason = None, "종가열 표본 부족"
                    elif _proxy_bars:
                        # KODEX200 대용 종가(원)에 지수 레벨(pt)을 이으면 변화율이 -90% 대로 깨진다
                        _bar_action, _bar_reason = None, "KODEX200 대용 계열 — 지수와 단위 다름"
                    if _bar_action is not None:
                        try:
                            _series = (_closes[:-1] if _bar_action == "replace" else _closes)
                            _series = list(_series) + [float(_level)]
                            c5 = _pct_change(_series, 5)
                            c20 = _pct_change(_series, 20)
                            kr_bars_as_of = (
                                f"{now:%Y-%m-%d %H:%M} 당일 잠정봉 "
                                f"{'교체' if _bar_action == 'replace' else '추가'}"
                                f" (마지막 봉 {_lb})"
                            )
                        except (TypeError, ValueError, ZeroDivisionError) as e:
                            logger.debug(f"[LLM레짐] 5일/20일 재계산 실패: {e}")
                            missing_fields.append(f"KOSPI봉({type(e).__name__})")
                    else:
                        # 최신 자료로 위장하지 않는다 — 봉 기준 as_of 는 로드 시각 그대로
                        kr_bars_as_of = f"{kr_bars_as_of} — 당일 미반영({_bar_reason})"
                        missing_fields.append(f"KOSPI봉({_bar_reason})")
                        logger.warning(f"[LLM레짐] 당일 봉 반영 생략: {_bar_reason}")
                else:
                    kr_as_of = f"{kr_as_of} — 장중 갱신 실패"
                    missing_fields.append("KOSPI당일")
                    logger.warning(
                        "[LLM레짐] 장중 최신 지수 조회 실패 → 08:20 캐시 사용 (프롬프트에 명시)"
                    )
                if "1001" in _fetched:
                    kosdaq_today_pct = float(_fetched["1001"]["change_pct"])
                else:
                    missing_fields.append("KOSDAQ당일")
            for _name, _val in (("KOSPI_c5", c5), ("KOSPI_c20", c20)):
                if _val is None:
                    missing_fields.append(_name)

            # 4. 장중 급락 감지기 상태 (LLM 입력에 없어 12:00 판단이 급락을 못 봤다)
            crash_level, crash_pct, crash_as_of = self._intraday_crash_snapshot()
            if crash_level is None:
                missing_fields.append("급락감지기(당일 갱신 없음)")

            # 이번 조회의 KOSPI 등락률도 같은 규칙으로 분류해 감지기 상태와 병합한다.
            # 5분 감지기가 아직 안 돌았거나 이전 normal 을 들고 있어도, 방금 본 -3% 는
            # 사실이다 → 둘 중 **더 보수적인 쪽**이 최종 캡 입력 (T10 F14).
            # 반대로 분류기가 감지기를 완화 방향으로 덮어쓰지는 않는다(max 이므로).
            observed_level = classify_intraday_level(kospi_today_pct)
            cap_level = max_intraday_level(
                crash_level, observed_level, self._adapter_intraday_snapshot()
            )
            if observed_level is not None:
                # 어댑터(유효 레짐)에도 같은 판단을 전달 — 이번 조회가 있을 때만 보낸다
                # (조회 실패 시 감지기 값을 now 로 재각인하지 않는다).
                # 보내는 값은 병합 결과 = "오늘 위험은 최소 이 수준" — 감지기를 낮추지 않는다.
                # 역순 도착은 어댑터가 거부한다.
                self._push_intraday_risk(cap_level, kospi_today_pct, now)

            # 4. Gemini Flash 레짐 분류 요청
            # 2026-05-28 P2-D: KR 5일/20일 기술적 우선 명시 (5/28 사고 후 강화)
            llm = get_llm_manager()
            _missing_line = (
                ", ".join(missing_fields) if missing_fields else "없음"
            )
            # 과거 봉이 KODEX200 대용이면 당일 KIS 지수(source)와 구분해 표기 — KOSPI 원천이면 문구 불변
            _bars_label = (f"(KODEX200 대용 일봉 {_bars_source}, 마지막 봉 {_last_bar_date})"
                           if _proxy_bars else "")
            prompt = f"""오늘 한국 주식시장 레짐 분류 (KST {label} 기준)

※ 각 항목의 as_of 는 그 값이 실제로 관측된 시각이다. 결측 항목은 "결측" 으로 표기되며
   0 이나 중립으로 해석하지 말고, 판단 근거에서 제외하고 확신도를 낮춰라.

[미국 마감]  as_of {us_as_of or "결측"} / source {us_source}
- S&P500: {_fmt_pct(sp500_pct)}  NASDAQ: {_fmt_pct(nasdaq_pct)}
- 반도체ETF(SOX): {_fmt_pct(sox_pct)}
- VIX: {_fmt_num(vix)}

[KR 지수 ★ 최우선 판단 근거]  as_of {kr_as_of} / 봉 기준 as_of {kr_bars_as_of} / source {kr_source}
- KOSPI 당일 등락률: {_fmt_pct(kospi_today_pct)}  KOSDAQ 당일: {_fmt_pct(kosdaq_today_pct)}
- KOSPI 5일 변화율{_bars_label}: {_fmt_pct(c5, 1)}  20일: {_fmt_pct(c20, 1)}

[장중 급락 감지기]  as_of {crash_as_of or "결측"} / source batch_analyzer._intraday_state
- 감지기 상태: {crash_level or "결측"}  (감지 시 KOSPI {_fmt_pct(crash_pct)})
- 이번 조회 분류: {observed_level or "결측"}  → 적용 캡: {cap_level or "결측(캡 미적용)"}

[결측 항목]
- {_missing_line}

[전날 운영 결과]
- LLM 평가: {assessment}  교훈: {top_lesson}

★ 판단 우선순위 (반드시 준수):
1. KOSPI 5일/20일이 약세(c5 ≤ -3% OR c20 ≤ -5%)이면 미장이 강세여도 **trending_bear 또는 turning_point**로 판단
2. KOSPI c5 ≤ -1.5%이면 **turning_point 또는 ranging** (절대 trending_bull 금지)
3. 미장 상승이 한국 약세를 뒤집지 못함 — 5/28 사고 사례에서 미장 강세에도 KR 약세 지속
4. **trending_bull은 KOSPI c5 ≥ +1% AND c20 ≥ 0%일 때만** (둘 다 만족)
5. 장중 급락 감지기가 crash/severe 이면 **trending_bull 금지** (당일 지수가 최신 사실)
6. KR 지수 as_of 가 "장중 갱신 실패" 이면 그 값은 장 시작 전 자료다 — 확신도를 낮춰라

아래 JSON으로 오늘 시장 성격을 판단하세요:
{{"regime": "trending_bull | ranging | trending_bear | turning_point", "lead_strategy": "sepa | rsi2 | balanced", "sepa_min_score_today": 65, "rsi2_min_score_today": 60, "entry_start_time": "09:01", "confidence": 0.75, "reasoning": "한 줄 요약 (KOSPI c5/c20 수치 반드시 포함)"}}"""

            result = await asyncio.wait_for(
                llm.complete_json(
                    prompt=prompt,
                    system="한국 주식시장 레짐 분류 전문가. JSON만 응답.",
                    budget_priority="essential",
                    task=LLMTask.QUICK_ANALYSIS,
                    # max_tokens 미설정: gemini-3-flash-preview는 maxOutputTokens 설정 시
                    # 오히려 더 일찍 잘리는 버그 있음 (None → 모델 기본값 사용 → 정상)
                ),
                timeout=15.0,
            )

            # "error" 키가 있으면 LLM 파싱 실패 → 파일 저장 생략
            if result and isinstance(result, dict) and "error" not in result:
                regime_path = cache_dir / "llm_regime_today.json"
                # 장중 급락 중에는 LLM 이 trending_bull 을 줘도 적용하지 않는다 (원본은 보존)
                _raw_regime = result.get("regime")
                _capped = cap_regime_by_intraday_risk(_raw_regime, cap_level)
                if _capped != _raw_regime:
                    result["regime"] = _capped
                    result["llm_regime_raw"] = _raw_regime
                    result["regime_capped"] = True
                    result["regime_capped_reason"] = f"장중급락({cap_level})"
                    # 확신도는 LLM 이 낸 레짐에 대한 값이다 — 적용 레짐에 그대로 물려
                    # 쓰되(임계값 변경 없음) 원본임을 소비자가 알 수 있게 남긴다
                    result["confidence_raw"] = result.get("confidence")
                    logger.warning(
                        f"[LLM레짐] 장중급락({cap_level}: 감지기={crash_level or '결측'}, "
                        f"이번조회={observed_level or '결측'}) — LLM={_raw_regime} → {_capped} 로 제한 "
                        f"(KOSPI 당일 {_fmt_pct(kospi_today_pct)})"
                    )
                # 생성/기준일은 소비자(30분 sync·monitor)의 당일 게이트와 같은 시계를 쓴다
                result["generated_at"] = now.isoformat(timespec="seconds")
                result["date"] = now.date().isoformat()
                result["input_meta"] = {
                    "us_as_of": us_as_of,
                    "us_source": us_source,
                    "kr_as_of": kr_as_of,
                    "kospi_bars_as_of": kr_bars_as_of,
                    "kospi_bars_source": _bars_source,
                    "kospi_last_bar_date": (str(_last_bar_date)
                                            if _last_bar_date is not None else None),
                    "kr_source": kr_source,
                    "kospi_today_pct": kospi_today_pct,
                    "kosdaq_today_pct": kosdaq_today_pct,
                    "kospi_c5": c5,
                    "kospi_c20": c20,
                    "intraday_crash_level": crash_level,
                    "intraday_crash_as_of": crash_as_of,
                    # 이번 조회 실측 분류와 최종 캡 입력 (둘 중 보수적인 쪽) — T10 F14
                    "intraday_level_observed": observed_level,
                    "intraday_cap_level": cap_level,
                    "missing_fields": missing_fields,
                }
                if missing_fields:
                    logger.warning(
                        f"[LLM레짐] 입력 결측 {len(missing_fields)}건: {', '.join(missing_fields)}"
                    )
                with open(regime_path, "w", encoding="utf-8") as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
                logger.info(
                    f"[LLM레짐] 분류 완료: regime={result.get('regime')}, "
                    f"lead={result.get('lead_strategy')}, "
                    f"confidence={result.get('confidence', 0):.2f}"
                )
            else:
                raw = result.get("raw", "") if isinstance(result, dict) else ""
                logger.warning(f"[LLM레짐] LLM 응답 없음/파싱 실패 → 기본 레짐 사용 (raw={raw[:80]!r})")

        except asyncio.TimeoutError:
            logger.warning("[LLM레짐] LLM 타임아웃 → 기본 레짐 사용")
        except Exception as e:
            logger.error(f"[LLM레짐] 오류: {e}")

    # ── 레짐 충돌 해소 ──────────────────────────────────────────────
    # LLM 낙관도 캡 테이블: KOSPI 기술 레짐이 약세이면 LLM 레짐의 낙관도를 제한
    _LLM_OPTIMISM_ORDER = ["trending_bear", "ranging", "turning_point", "neutral", "trending_bull"]
    _KOSPI_CAP = {
        "bear":    "neutral",        # LLM 최대 neutral (trending_bull/turning_point 불가)
        "caution": "turning_point",  # LLM 최대 turning_point (trending_bull만 차단)
        "neutral": "trending_bull",  # 제한 없음
        "bull":    "trending_bull",  # 제한 없음
    }
    # 장중 급락 캡은 `market_regime.cap_regime_by_intraday_risk` 단일 출처를 쓴다
    # (crash/severe 에서 trending_bull → neutral — 기존 _KOSPI_CAP["bear"] 와 같은 방향)

    def _intraday_crash_snapshot(self) -> Tuple[Optional[str], Optional[float], Optional[str]]:
        """장중 급락 감지기 상태 스냅샷 → (level, KOSPI 등락률, as_of ISO8601).

        as_of 는 **감지기가 실제로 갱신된 시각**이다. 감지기 상태는 5분 루프에서만
        갱신되고 일일 리셋이 없어, 전일 15:34 의 crash 가 다음 날 08:10 까지 남는다
        — 당일 갱신이 없으면 최신 사실처럼 전달하지 않고 결측으로 둔다
        (2026-09-14 리뷰 blocking#2). 감지기에 접근할 수 없을 때도 마찬가지.
        """
        ba = getattr(self.bot, "batch_analyzer", None)
        level = getattr(ba, "_intraday_state", None) if ba is not None else None
        updated_at = getattr(ba, "_intraday_updated_at", None) if ba is not None else None
        if level is None or updated_at is None or updated_at.date() != _now_kst().date():
            return None, None, None
        pct = getattr(ba, "_intraday_kospi_pct", None)
        return (level, (float(pct) if pct is not None else None),
                updated_at.isoformat(timespec="seconds"))

    def _adapter_intraday_snapshot(self) -> Optional[str]:
        """MarketRegimeAdapter 가 들고 있는 장중 위험(당일 관측만).

        5분 감지기와 12:00 분류기가 같은 어댑터에 쓰므로 "가장 최근에 관측된 급락 수준" 의
        공통 출처다. D 재현(T10 F14): input_meta 없는 캐시 + 감지기 normal 인 상태에서는
        분류기가 어댑터에 밀어 넣은 crash 만이 남은 근거인데 그것을 읽지 않으면
        trending_bull 이 그대로 ExitManager 에 적용된다 (2026-09-15 통합 수정).
        """
        adapter = getattr(getattr(self.bot, "engine", None), "_regime_adapter", None)
        h = getattr(adapter, "_horizons", None)
        level = getattr(h, "intraday_risk", None)
        as_of = getattr(h, "intraday_risk_as_of", None)
        if level is None or as_of is None or as_of.date() != _now_kst().date():
            return None
        return level

    def _push_intraday_risk(self, level: str, change_pct: Optional[float] = None,
                            as_of: Optional[datetime] = None) -> None:
        """급락 감지기 상태를 MarketRegimeAdapter 에 전달 (유효 레짐 캡의 입력).

        어댑터·메서드가 아직 없으면 조용히 건너뛴다 — 급락 감지 루프를 막지 않는다.
        등락률이 없으면 0 이 아니라 None 으로 넘긴다.
        """
        adapter = getattr(getattr(self.bot, "engine", None), "_regime_adapter", None)
        setter = getattr(adapter, "set_intraday_risk", None)
        if not callable(setter):
            return
        try:
            setter(level, change_pct, as_of)
        except Exception as e:
            logger.debug(f"[장중급락] 레짐 어댑터 전달 실패 (무시): {e}")

    def _resolve_regime_conflict(self, kospi_regime: str, llm_regime: str,
                                 crash_level: Optional[str] = None) -> str:
        """두 레짐 시스템 충돌 시 안전한 쪽으로 조정.

        kospi_regime 은 08:20 배치 기준이므로 당일 급락을 모른다 — 장중 급락 감지기
        상태(crash_level)를 함께 받아 둘 중 더 보수적인 캡을 적용한다 (2026-09-14).
        """
        cap = self._KOSPI_CAP.get(kospi_regime, "neutral")
        cap_idx = self._LLM_OPTIMISM_ORDER.index(cap) if cap in self._LLM_OPTIMISM_ORDER else 3
        llm_idx = self._LLM_OPTIMISM_ORDER.index(llm_regime) if llm_regime in self._LLM_OPTIMISM_ORDER else 3
        # 두 캡을 차례로 적용한다 (둘 중 더 보수적인 쪽이 남는다 — 기존 min() 과 동일)
        adjusted = cap_regime_by_intraday_risk(
            cap if llm_idx > cap_idx else llm_regime, crash_level
        )
        if adjusted != llm_regime:
            logger.warning(
                f"[레짐충돌가드] KOSPI={kospi_regime} 급락={crash_level or '결측'} vs "
                f"LLM={llm_regime} → {adjusted}로 조정 (낙관도 캡 적용)"
            )
            return adjusted
        return llm_regime

    # 날짜별 1회 실행 상태 (재시작·루프 재기동 시 중복 호출 방지)
    _morning_brief_eval_date: Optional[date] = None

    @classmethod
    async def _run_morning_brief_evaluation(cls, bot, day: date) -> Optional[str]:
        """모닝브리프 사후 평가 훅 (2026-09-14 리뷰 요청5).

        07:01 모닝브리프의 갭 예측이 실제 장과 맞았는지 장 마감 후 1회 채점한다.
        평가 로직(`DailyReportGenerator.evaluate_morning_brief`)은 별도 담당이 구현 중이라
        여기서는 **있으면 호출, 없으면 스킵, 예외는 warning 만** — 저녁 잡을 막지 않는다.
        """
        if cls._morning_brief_eval_date == day:
            return None
        cls._morning_brief_eval_date = day

        reporter = getattr(bot, "report_generator", None)
        eval_fn = getattr(reporter, "evaluate_morning_brief", None) if reporter is not None else None
        if not callable(eval_fn):
            logger.debug("[모닝브리프평가] evaluate_morning_brief 미구현 → 스킵")
            return None

        try:
            outcome = eval_fn(day)
            if inspect.isawaitable(outcome):
                # 평가가 LLM 을 부르면 20:30 진화 잡 전체가 밀린다 — 상한을 둔다
                outcome = await asyncio.wait_for(
                    outcome, timeout=_MORNING_BRIEF_EVAL_TIMEOUT
                )
            logger.info(f"[모닝브리프평가] 완료: {outcome}")
            # 하트비트 note 는 반환값으로 넘겨 record_success(note=None) 에 덮이지 않게 한다
            return f"모닝브리프 평가: {outcome}"
        except asyncio.TimeoutError:
            logger.warning(
                f"[모닝브리프평가] {_MORNING_BRIEF_EVAL_TIMEOUT:.0f}초 초과 → 중단 (무시)"
            )
        except Exception as e:
            logger.warning(f"[모닝브리프평가] 실행 실패 (무시): {e}")
        return None

    async def _apply_regime_to_exit_manager(self) -> None:
        """llm_regime_today.json 에서 레짐을 읽어 ExitManager 파라미터를 실시간 갱신.

        _run_llm_regime_classifier() 완료 직후 + 30분 주기 동기화에서 호출.
        레짐이 바뀐 경우만 ExitManager.apply_regime_params() 가 실제 갱신 수행.
        KOSPI 기술 레짐과 LLM 레짐이 충돌 시 안전한 쪽으로 조정 (레짐 충돌 가드).
        """
        import json
        from pathlib import Path
        from ..strategies.exit_manager import REGIME_EXIT_PARAMS

        try:
            regime_path = Path.home() / ".cache" / "ai_trader" / "llm_regime_today.json"
            if not regime_path.exists():
                return

            data = json.loads(regime_path.read_text(encoding="utf-8"))

            # 오늘 날짜 데이터인지 확인 — 감지기 당일 게이트와 같은 시계(_now_kst)를 쓴다
            # (2026-09-15 T10 F14: date.today() vs _now_kst() 이중 시계 불일치 해소)
            if data.get("date") != _now_kst().date().isoformat():
                return

            regime = data.get("regime", "neutral")
            if regime not in REGIME_EXIT_PARAMS:
                logger.debug(f"[레짐동기화] 미지원 레짐 {regime!r} → neutral 폴백")
                regime = "neutral"

            # ── 레짐 충돌 가드: KOSPI 기술 레짐 vs LLM 레짐 ──
            llm_ops_cfg = getattr(self.bot, 'config', {})
            if isinstance(llm_ops_cfg, dict):
                kr_cfg = llm_ops_cfg.get("kr", {})
            else:
                kr_cfg = {}
            guard_enabled = kr_cfg.get("llm_ops", {}).get("regime_conflict_guard_enabled", True)

            if guard_enabled:
                kospi_regime = "neutral"
                if hasattr(self.bot, "batch_analyzer") and self.bot.batch_analyzer is not None:
                    _screener = getattr(self.bot.batch_analyzer, "_screener", None)
                    if _screener is not None and hasattr(_screener, "get_market_regime"):
                        try:
                            kospi_regime = _screener.get_market_regime()
                        except Exception:
                            pass

                # 충돌 방지 장치도 같은 최신 자료를 쓴다 — 08:20 스크리너 레짐만으로는
                # 당일 급락(09:05 감지)이 보이지 않는다 (2026-09-14 리뷰 요청1-b)
                _crash_level, _crash_pct, _ = self._intraday_crash_snapshot()
                # 분류기와 같은 병합 규칙 — 파일에 기록된 이번 조회 실측(kospi_today_pct)과
                # 감지기 당일 상태 중 더 보수적인 쪽 (T10 F14)
                _observed = classify_intraday_level(
                    (data.get("input_meta") or {}).get("kospi_today_pct")
                )
                _adapter_level = self._adapter_intraday_snapshot()
                _cap_level = max_intraday_level(_crash_level, _observed, _adapter_level)

                original_regime = regime
                regime = self._resolve_regime_conflict(kospi_regime, regime, _cap_level)
                if regime != original_regime:
                    logger.info(
                        f"[레짐동기화] 충돌 해소: LLM={original_regime} → 조정={regime} "
                        f"(KOSPI 기술={kospi_regime}, 장중급락={_cap_level or '결측'} "
                        f"— 감지기={_crash_level or '결측'}, 파일실측={_observed or '결측'}, "
                        f"어댑터={_adapter_level or '결측'})"
                    )

            exit_mgr = getattr(self.bot, "exit_manager", None)
            if exit_mgr is None:
                logger.debug("[레짐동기화] ExitManager 미발견 → 스킵")
                return

            updated = exit_mgr.apply_regime_params(regime)
            if updated > 0:
                logger.info(
                    f"[레짐동기화] 레짐={regime}, "
                    f"{updated}개 포지션 파라미터 갱신 완료"
                )
        except Exception as e:
            logger.warning(f"[레짐동기화] 오류 (무시): {e}")

    async def _run_position_eod_llm_check(self):
        """[15:00] 보유 포지션 LLM 종가 판단"""
        bot = self.bot
        logger.info("[포지션LLM] ===== 종가 포지션 점검 시작 =====")
        try:
            positions = bot.engine.portfolio.positions
            if not positions:
                logger.info("[포지션LLM] 보유 포지션 없음 → 스킵")
                return

            from ..utils.llm import get_llm_manager, LLMTask

            # 일봉 5거래일 변화율은 당일 등락이 아니다. 결측은 호환용 0을 쓰지 않는다.
            kospi_change = None
            _bench_note = ""
            try:
                if bot.batch_analyzer and hasattr(bot.batch_analyzer, '_screener'):
                    _screener = bot.batch_analyzer._screener
                    _bench = _screener.get_benchmark_status()
                    if _bench.get("status") == "fresh":
                        _value = float(_screener.get_kospi_change()["c5"])
                        if math.isfinite(_value):
                            kospi_change = _value
                            if _bench.get("source") == "FDR:069500":
                                _bench_note = (f" — KODEX200 대용 일봉 FDR:069500"
                                               f"(마지막 봉 {_bench.get('last_bar_date')})")
            except Exception:
                pass

            # 포지션 데이터 구성
            pos_lines = []
            pos_data = []
            for i, (symbol, pos) in enumerate(positions.items(), 1):
                # Position은 avg_price 사용 (entry_price 속성 없음)
                entry_price = float(pos.avg_price) if pos.avg_price is not None else 0.0
                current_price = float(pos.current_price) if pos.current_price is not None else 0.0
                highest = float(pos.highest_price) if pos.highest_price is not None else current_price

                if entry_price <= 0 or current_price <= 0:
                    continue

                pnl_pct = (current_price - entry_price) / entry_price * 100
                drawdown = (highest - current_price) / highest * 100 if highest > 0 else 0
                days = (datetime.now() - pos.entry_time).days if pos.entry_time else 0
                strategy = pos.strategy or "unknown"
                name = getattr(pos, 'name', symbol) or symbol

                pos_lines.append(
                    f"{i}. {name}({symbol}) 진입가={entry_price:,.0f}원 현재가={current_price:,.0f}원\n"
                    f"   PnL={pnl_pct:+.1f}% 고점대비={drawdown:.1f}% 보유={days}일 전략={strategy}"
                )
                pos_data.append({
                    "symbol": symbol, "name": name,
                    "pnl_pct": pnl_pct, "drawdown": drawdown,
                    "days": days, "strategy": strategy,
                })

            if not pos_lines:
                return

            prompt = f"""장 마감 전 포지션 점검 (15:00 KST)
KOSPI 최근 5거래일: {_fmt_pct(kospi_change, 1)} (당일 등락 아님){_bench_note}

보유 종목:
{chr(10).join(pos_lines)}

각 종목에 대해 아래 기준으로 판단:
- exit_today: 오늘 꼭 청산해야 할 이유가 있는가
- hold: 기존 전략(트레일링/익절)에 맡겨도 되는가
- tighten: 트레일링 스탑을 타이트하게 할 것

JSON:
{{"positions": [{{"symbol":"005930","action":"hold","reason":"추세 유효"}}]}}"""

            llm = get_llm_manager()
            # 2026-06-17: max_tokens 400 → 동적 (포지션당 150) — 6/12·6/15·6/16 6건 JSON 잘림 사고 후속
            # 8개 포지션 시 응답 ~860~900 bytes로 잘려 success=false → JSON 미완료 파싱 실패
            _max_tokens = max(600, len(pos_lines) * 150)
            result = await asyncio.wait_for(
                llm.complete_json(
                    prompt=prompt,
                    system="한국 주식 장중 포지션 관리 전문가. JSON만 응답.",
                    budget_priority="essential",
                    task=LLMTask.QUICK_ANALYSIS,
                    max_tokens=_max_tokens,
                ),
                timeout=15.0,
            )

            if not result or not isinstance(result, dict):
                logger.warning("[포지션LLM] LLM 응답 없음")
                return

            llm_positions = result.get("positions", [])
            actions_taken = []
            urgent_actions = []

            for llm_pos in llm_positions:
                symbol = llm_pos.get("symbol", "")
                action = llm_pos.get("action", "hold")
                reason = llm_pos.get("reason", "")

                # 절대 자동매도 금지 종목은 LLM 종가점검 청산 대상 제외
                if bot.exit_manager and bot.exit_manager.is_exit_exempt(symbol):
                    continue

                if action == "exit_today" and symbol in positions:
                    pos = positions[symbol]
                    current_price = pos.current_price
                    entry_price = pos.avg_price  # Position은 avg_price 사용 (entry_price 없음)

                    # 안전 검증: 가격 데이터 없으면 스킵
                    if current_price is None or entry_price is None or current_price <= 0:
                        logger.warning(f"[포지션LLM] {symbol} 가격 데이터 없음, exit_today 무시")
                        urgent_actions.append(f"⚠️ {symbol} 가격 미확인으로 청산 스킵")
                        continue

                    # 수익 중인 포지션은 LLM 청산 거부 (ExitManager에 위임)
                    pnl_pct = float((current_price - entry_price) / entry_price * 100)
                    if pnl_pct > 3:
                        logger.info(f"[포지션LLM] {symbol} 수익 {pnl_pct:.1f}% → ExitManager 위임")
                        actions_taken.append(f"🟡 {symbol} 수익중({pnl_pct:.1f}%) ExitManager 위임")
                        continue

                    signal = Signal(
                        symbol=symbol,
                        side=OrderSide.SELL,
                        strength=SignalStrength.STRONG,
                        strategy=StrategyType.SEPA_TREND,
                        price=current_price,
                        score=90,
                        confidence=0.9,
                        reason=f"LLM 종가점검: {reason}",
                    )
                    # 판단 근거만 한 줄로 제한한다. 주문/알림의 원문은 바꾸지 않는다.
                    _log_reason = " ".join(str(reason).split())[:300]
                    logger.info(
                        f"[포지션LLM] {symbol} action=exit_today reason={_log_reason}"
                    )
                    event = SignalEvent.from_signal(signal, source="position_eod_llm")
                    await bot.engine.emit(event)
                    urgent_actions.append(f"🔴 {symbol} 청산 시그널 발행({pnl_pct:+.1f}%): {html.escape(str(reason))} · 체결 확인 별도")

                elif action == "tighten" and symbol in positions:
                    # 트레일링 스탑 타이트하게
                    if bot.exit_manager:
                        try:
                            state = bot.exit_manager._states.get(symbol)
                            if state:
                                old_trail = state.trailing_stop_pct if state.trailing_stop_pct is not None else 3.0
                                state.trailing_stop_pct = max(1.5, old_trail - 0.5)
                                urgent_actions.append(
                                    f"🟡 {symbol} 트레일링 타이트: "
                                    f"{old_trail:.1f}%→{state.trailing_stop_pct:.1f}%"
                                )
                        except Exception:
                            pass

                elif action == "hold":
                    actions_taken.append(f"🟢 {symbol} 유지: {reason}")

            # 텔레그램 보고
            if actions_taken:
                lines = ["🔍 <b>15:00 포지션 LLM 점검</b>", ""]
                lines.extend(actions_taken)
                try:
                    await record_report("position_review", "\n".join(lines))
                except Exception:
                    pass

            if urgent_actions:
                await send_alert("🔍 <b>포지션 조치 필요</b>\n" + "\n".join(urgent_actions))

            logger.info(f"[포지션LLM] 점검 완료: {len(actions_taken)}건 처리")

        except asyncio.TimeoutError:
            logger.warning("[포지션LLM] LLM 타임아웃 → 스킵")
        except Exception as e:
            logger.error(f"[포지션LLM] 오류: {e}")

    async def _analyze_false_negatives(self):
        """이번 주 놓친 폭등 종목 LLM 분석 → false_negative_patterns.json"""
        logger.info("[FN분석] ===== False Negative 분석 시작 =====")
        try:
            import json
            from pathlib import Path

            cache_dir = Path.home() / ".cache" / "ai_trader"

            # 1. 스크리닝 결과에서 탈락/미포함 종목 vs 실제 상승률 비교
            # pykrx로 최근 5영업일 상위 상승 종목 조회
            try:
                from pykrx import stock as pykrx_stock
                end_date = date.today().strftime("%Y%m%d")
                start_date = (date.today() - timedelta(days=10)).strftime("%Y%m%d")

                top_gainers = await asyncio.get_running_loop().run_in_executor(
                    None,
                    lambda: pykrx_stock.get_market_price_change(start_date, end_date)
                )
            except Exception as e:
                logger.warning(f"[FN분석] pykrx 데이터 조회 실패: {e}")
                return

            if top_gainers is None or top_gainers.empty:
                logger.info("[FN분석] 상승 종목 데이터 없음")
                return

            # +8% 이상 상승 종목 추출
            big_movers = top_gainers[top_gainers["등락률"] >= 8.0].head(10)
            if big_movers.empty:
                logger.info("[FN분석] +8% 이상 상승 종목 없음")
                return

            # 배치 스캔에 포함되었는지 확인 (pending_signals 아카이브)
            pending_path = cache_dir / "pending_signals.json"
            scanned_symbols = set()
            if pending_path.exists():
                try:
                    pending = json.loads(pending_path.read_text(encoding="utf-8"))
                    scanned_symbols = {s.get("symbol", "") for s in pending}
                except Exception:
                    pass

            # 보유 종목도 확인
            held_symbols = set()
            if self.bot.engine:
                held_symbols = set(self.bot.engine.portfolio.positions.keys())

            # 놓친 종목 필터
            missed = []
            for idx, row in big_movers.iterrows():
                symbol = str(idx)
                if symbol in scanned_symbols or symbol in held_symbols:
                    continue
                missed.append({
                    "symbol": symbol,
                    "change_pct": round(float(row["등락률"]), 1),
                    "volume": int(row.get("거래량", 0)),
                })

            if not missed:
                logger.info("[FN분석] 놓친 폭등 종목 없음 (스캔 커버리지 양호)")
                return

            # LLM 분석 요청
            from ..utils.llm import get_llm_manager, LLMTask

            llm = get_llm_manager()
            missed_text = "\n".join(
                f"- {m['symbol']}: +{m['change_pct']:.1f}%, 거래량={m['volume']:,}"
                for m in missed[:10]
            )

            prompt = f"""이번 주 배치 스캔에서 놓친 폭등 종목 분석:

{missed_text}

왜 스크리닝에서 포착하지 못했을까요?
공통 패턴이 있다면 향후 스크리닝 개선 방안을 제시하세요.

JSON:
{{"patterns": ["패턴1", "패턴2"], "improvement_suggestions": ["제안1"], "summary": "요약"}}"""

            result = await asyncio.wait_for(
                llm.complete_json(
                    prompt=prompt,
                    system="한국 주식 스크리닝 개선 분석가. JSON만 응답.",
                    budget_priority="research",
                    task=LLMTask.QUICK_ANALYSIS,
                    max_tokens=300,
                ),
                timeout=15.0,
            )

            if result and isinstance(result, dict):
                # 누적 저장
                fn_path = cache_dir / "false_negative_patterns.json"
                existing = []
                if fn_path.exists():
                    try:
                        existing = json.loads(fn_path.read_text(encoding="utf-8"))
                    except Exception:
                        existing = []

                existing.append({
                    "date": date.today().isoformat(),
                    "missed_count": len(missed),
                    "missed_symbols": [m["symbol"] for m in missed],
                    "patterns": result.get("patterns", []),
                    "suggestions": result.get("improvement_suggestions", []),
                    "summary": result.get("summary", ""),
                })
                existing = existing[-20:]  # 최근 20주만 보관

                with open(fn_path, "w", encoding="utf-8") as f:
                    json.dump(existing, f, ensure_ascii=False, indent=2)

                logger.info(
                    f"[FN분석] 완료: 놓친 {len(missed)}종목, "
                    f"패턴 {len(result.get('patterns', []))}개 발견"
                )

                # 텔레그램 보고
                try:
                    lines = [
                        "📉 <b>주간 False Negative 분석</b>",
                        f"놓친 폭등(+8%↑): <b>{len(missed)}종목</b>",
                    ]
                    for p in result.get("patterns", [])[:3]:
                        lines.append(f"  • {p}")
                    await record_report("false_negative_weekly", "\n".join(lines))
                except Exception:
                    pass

        except asyncio.TimeoutError:
            logger.warning("[FN분석] LLM 타임아웃")
        except Exception as e:
            logger.error(f"[FN분석] 오류: {e}")

    async def _run_expert_panel(self):
        """일요일 21:00 주간 전문가 패널"""
        logger.info("[전문가패널] ===== 주간 분석 시작 =====")
        bot = self.bot
        try:
            from ..signals.strategic.data_collector import StrategicDataCollector
            from ..signals.strategic.expert_panel import ExpertPanel

            data_collector = StrategicDataCollector(
                kis_market_data=bot.kis_market_data,
                theme_detector=bot.theme_detector,
            )
            panel = ExpertPanel(data_collector=data_collector)
            outlook = await panel.run_weekly_analysis()

            if outlook:
                stocks = outlook.recommended_stocks
                high_conviction = [s for s in stocks if s.conviction >= 0.5]

                regime_emoji = {"bullish": "🟢", "neutral": "🟡", "bearish": "🔴"}.get(
                    outlook.market_regime, "⚪"
                )
                regime_kr = {"bullish": "강세", "neutral": "중립", "bearish": "약세"}.get(
                    outlook.market_regime, outlook.market_regime
                )

                lines = [
                    f"📊 <b>주간 전문가 패널 분석</b>",
                    f"",
                    f"{regime_emoji} 시장 레짐: <b>{regime_kr}</b>",
                    f"검토 후보: <b>{len(stocks)}개</b> (내부 선별 {len(high_conviction)}개)",
                    f"",
                    f"<b>■ 주간 검토 후보</b> — AI 제안, 사실·가격 검증 전",
                ]
                for i, s in enumerate(high_conviction[:7], 1):
                    lines.append(
                        f"  {i}. <b>{html.escape(str(s.name))}</b> <code>{html.escape(str(s.symbol))}</code>"
                    )
                    horizon_kr = {
                        "1M": "1개월", "3M": "3개월", "6M": "6개월", "1Y": "1년",
                    }.get(s.horizon, s.horizon)
                    lines.append(
                        f"      검토 기간 {html.escape(str(horizon_kr))} · 선택 가중치 {s.conviction:.2f} (성공 확률 아님)"
                    )
                    if s.reasons:
                        lines.append(f"      검증할 가설: {html.escape(str(s.reasons[0])[:180])}")

                if outlook.risk_factors:
                    lines.append(f"")
                    lines.append(f"<b>■ 주요 리스크</b>")
                    for rf in outlook.risk_factors[:4]:
                        lines.append(f"  ⚠️ {html.escape(str(rf)[:180])}")

                lines.append("다음 확인: 후보별 공시 원문·현재 가격·수급을 대조하고 진입 조건이 없는 종목은 관찰 유지")
                msg = "\n".join(lines)
                await record_report("expert_panel", msg)
                logger.info(f"[전문가패널] 완료: {len(stocks)}종목 추천")
            else:
                logger.warning("[전문가패널] 결과 없음")

        except Exception as e:
            logger.error(f"[전문가패널] 실행 오류: {e}")
            logger.error(traceback.format_exc())

    async def _llm_verify_intraday(
        self,
        stock,
        rt_price: float,
        rt_change: float,
        timeout_sec: float = 8.0,
    ) -> bool:
        """장중품질 LLM 2차 검증

        Gemini Flash를 사용해 진입 후보의 모멘텀 품질을 3-항목 체크리스트로 검증.
        응답이 없거나 LLM 오류 발생 시 True 반환 (fall-through, 신호 차단 안 함).
        """
        try:
            from ..utils.llm import get_llm_manager, LLMTask

            llm = get_llm_manager()
            reasons_text = " | ".join(stock.reasons[:5]) if stock.reasons else "없음"

            # 시장 레짐 감지
            regime = "neutral"
            try:
                from ..signals.strategic.expert_panel import ExpertPanel
                _panel = ExpertPanel()
                _outlook = _panel.load_outlook()
                if _outlook:
                    regime = _outlook.market_regime
            except Exception:
                pass

            # 레짐별 질문 및 통과 기준 설정
            if regime == "bullish":
                _q_block = """1. 수급 품질: 외국인/기관 매수 근거가 명확한가? (스마트머니 유입 신호)
2. 추세 지속성: 신고가 접근 / 섹터 상대강도 강세 근거가 있는가?
3. 리스크 부재: 과열·고점소진·공시 리스크 없는가?"""
                _pass_rule = "q1=Y이고 (q2=Y 또는 q3=Y)이면 pass"
                _sys_note = "강세장 기준: 수급+추세 또는 수급+리스크 2항목 이상 통과 시 pass."
            elif regime == "bearish":
                _q_block = """1. 하방 방어성: 약세장에서도 외국인/기관이 지속 매집 중이고, 섹터가 시장 대비 강한가?
2. 수급 지속성: 외국인 또는 기관 순매수가 3일 이상 연속이며 단발성이 아닌가?
3. 리스크 부재: "섹터쏠림감점", "섹터하위", "과열", "고점소진" 등 부정 태그가 없는가?"""
                _pass_rule = "q1=Y AND q2=Y AND q3=Y 모두 통과해야 pass (약세장 엄격 기준)"
                _sys_note = "약세장 기준: 3항목 모두 Y여야 pass. 하나라도 N이면 false."
            else:  # neutral
                _q_block = """1. 수급 품질: 선정 근거에 외국인/기관 매수 관련 내용이 있고 스마트머니 유입 근거가 있는가?
2. 추세 건전성: 지속 매집 패턴(섹터상대강도, 모멘텀지속, 신고가)이며 단기 급등 꺾임 징후가 없는가?
3. 리스크 부재: "섹터쏠림감점", "과열" 같은 부정 태그가 없고 진입 위험 요소가 없는가?"""
                _pass_rule = "q1=Y이고 q2=Y 또는 q3=Y이면 pass"
                _sys_note = "중립장 기준: 수급(q1) 필수 + 추세/리스크 중 1개 이상 통과."

            prompt = f"""장중 주식 진입 검증 (한국 주식, {datetime.now().strftime('%H:%M')} 기준, 시장레짐={regime})

종목: {stock.name} ({stock.symbol})
현재가: {rt_price:,}원 | 등락: {rt_change:+.1f}% | 스크리닝점수: {stock.score:.0f}점
선정 근거: {reasons_text}

아래 3가지 항목을 Y/N으로만 판단하세요 (선정 근거 텍스트 기반):

{_q_block}

통과 기준: {_pass_rule}

응답 형식 (JSON만):
{{"q1": "Y", "q2": "Y", "q3": "Y", "pass": true}}"""

            # 2026-06-17: max_tokens 120 → 600 (GPT-5 reasoning 토큰 보장)
            # 6/10 gpt-5-mini 빈 응답 2건 — reasoning 모델은 reasoning에 토큰 소진하므로
            # 출력 JSON이 짧아도 (~40 bytes) max_completion_tokens는 여유 필요
            result = await asyncio.wait_for(
                llm.complete_json(
                    prompt=prompt,
                    system=f"당신은 한국 주식 장중 진입 검증 전문가입니다. {_sys_note} 선정 근거 텍스트만 보고 JSON으로만 응답하세요.",
                    budget_priority="essential",
                    task=LLMTask.QUICK_ANALYSIS,
                    max_tokens=600,
                ),
                timeout=timeout_sec,
            )

            if not result or not isinstance(result, dict):
                logger.debug(f"[LLM검증] {stock.symbol} 응답 없음 → pass")
                return True

            if result.get('budget_block_reason'):
                logger.warning(
                    f"[LLM검증] {stock.symbol} 예산 검증 불가 "
                    f"({result['budget_block_reason']}) → 기존 규칙 유지; LLM 승인 아님"
                )
                return True
            if result.get('error') and not any(key in result for key in ('q1', 'q2', 'q3')):
                logger.warning(f"[LLM검증] {stock.symbol} 응답 오류로 검증 불가 → 기존 규칙 유지; LLM 승인 아님")
                return True

            q1 = result.get("q1", "Y")
            q2 = result.get("q2", "Y")
            q3 = result.get("q3", "Y")

            if regime == "bearish":
                passed = (q1 == "Y" and q2 == "Y" and q3 == "Y")
            else:
                passed = (q1 == "Y" and (q2 == "Y" or q3 == "Y"))

            logger.info(
                f"[LLM검증] {stock.symbol} {stock.name} [{regime}]: "
                f"q1={q1} q2={q2} q3={q3} → {'통과' if passed else '탈락'}"
            )
            return passed

        except asyncio.TimeoutError:
            logger.debug(f"[LLM검증] {stock.symbol} 타임아웃 → pass")
            return True
        except Exception as e:
            logger.debug(f"[LLM검증] {stock.symbol} 오류({e}) → pass")
            return True

    # ============================================================
    # 스케줄러 루프 메서드 (모두 async)
    # ============================================================

    async def run_theme_detection(self):
        """테마 탐지 루프"""
        bot = self.bot
        try:
            scan_interval = bot.theme_detector.detection_interval_minutes * 60
            waiting = False

            while bot.running:
                wait = _theme_window_wait_seconds(_theme_gate_now())
                if wait > 0:
                    if not waiting:
                        logger.info(f"[테마 탐지] 허용 창(거래일 06:30~16:45) 밖 — {wait / 60:.0f}분 뒤 재개, LLM 호출 없음")
                        waiting = True
                    await asyncio.sleep(min(wait, _THEME_WINDOW_WAIT_CAP))
                    continue
                waiting = False
                try:
                    themes = await bot.theme_detector.detect_themes(force=True)

                    if themes:
                        logger.info(f"[테마 탐지] {len(themes)}개 테마 감지")

                        for theme in themes:
                            event = ThemeEvent(
                                source="theme_detector",
                                name=theme.name,
                                score=theme.score,
                                keywords=theme.keywords,
                                symbols=theme.related_stocks,
                            )
                            await bot.engine.emit(event)

                        # 종목별 뉴스 임팩트 → NewsEvent 발행
                        sentiments = bot.theme_detector.get_all_stock_sentiments()
                        for symbol, data in sentiments.items():
                            impact = data.get("impact", 0)
                            abs_impact = abs(impact)

                            news_threshold = (bot.config.get("kr", "scheduler") or {}).get("news_impact_threshold", 5)
                            if abs_impact >= news_threshold:
                                news_event = NewsEvent(
                                    source="theme_detector",
                                    title=data.get("reason", ""),
                                    symbols=[symbol],
                                    sentiment=impact / 10.0,
                                )
                                await bot.engine.emit(news_event)

                except Exception as e:
                    logger.warning(f"테마 스캔 오류: {e}")

                self._trim_watch_symbols()
                await asyncio.sleep(scan_interval)

        except asyncio.CancelledError:
            pass

    # ── 진입 위험 확정 (계획서 T3 A 배선, 2026-09-14) ────────────────────────────
    # 전부 계측 전용이다. 어떤 실패도 매수·등록·청산 경로에 영향을 주지 않는다(경고 로그 후 생략).

    @property
    def _entry_fill_lots(self) -> Dict[str, Dict]:
        """진입 위험 확정용 매수 체결 누적 — 주문 단위 key `"<order_id>|<symbol>"`.

        값: `{"symbol", "signal"(체결 시점 시그널 메타 복사본), "fills":[{price,quantity,fee}],
        "confirmed", "em_confirmed"(ExitManager 가 이 lot 으로 분모를 처음 박았는가),
        "exit_params"(등록에 쓴 청산 설정 — 주문 취소 정리 시 확정용),
        "initial_risk_amount", "actual_stop_pct", "journal_synced"}`.
        `__init__` 을 거치지 않고 생성되는 특성화 테스트의 스케줄러와도 맞물리도록 지연 생성한다.
        """
        lots = self.__dict__.get("_entry_fill_lots_store")
        if lots is None:
            lots = self.__dict__["_entry_fill_lots_store"] = {}
        return lots

    @staticmethod
    def _entry_lot_key(fill) -> str:
        """주문 단위 키 — 같은 종목의 추가 매수 주문은 위험을 분리 기록한다."""
        return f"{getattr(fill, 'order_id', '') or ''}|{fill.symbol}"

    @staticmethod
    def _open_order_ids(orders) -> Optional[Set[str]]:
        """미체결 주문 id 집합. 하나라도 id 를 읽을 수 없으면 None = **완결 판정 불가**."""
        ids: Set[str] = set()
        for order in orders or []:
            oid = getattr(order, "id", None)
            if oid is None:
                return None
            ids.add(str(oid))
        return ids

    def _capture_entry_fill(self, fill) -> Optional[Dict]:
        """매수 체결을 주문 단위로 누적하고 첫 체결에서 시그널 메타 스냅샷을 확보한다.

        엔진 `on_fill` 이 **주문 완결 시** `_pending_signal_cache` 를 비우므로, FillEvent emit 전에
        스케줄러 소유 복사본을 만들어 둔다. 이후 저널·위험 계측 경로는 전부 이 복사본을 읽는다
        (엔진 캐시는 pop 하지 않는다 — 정리는 엔진 on_fill/clear_pending 한 곳).
        """
        try:
            key = self._entry_lot_key(fill)
            lot = self._entry_fill_lots.get(key)
            if lot is None:
                lot = {
                    "symbol": fill.symbol,
                    "signal": dict(self._fill_signal_metadata(fill)),
                    "fills": [],
                    "confirmed": False,
                    "em_confirmed": False,
                    "exit_params": None,
                    "initial_risk_amount": None,
                    "actual_stop_pct": None,
                    "journal_synced": False,
                }
                self._entry_fill_lots[key] = lot
            lot["fills"].append({
                "price": Decimal(str(fill.price)),
                "quantity": int(fill.quantity),
                "fee": Decimal(str(getattr(fill, "commission", 0) or 0)),
            })
            return lot
        except Exception as e:
            logger.warning(f"[위험계측] {getattr(fill, 'symbol', '?')} 체결 누적 실패 (계측만 생략): {e}")
            return None

    def _fill_owns_pending(self, fill) -> bool:
        rm = getattr(self.bot.engine, 'risk_manager', None)
        check = getattr(rm, 'fill_matches_pending', None)
        return check(fill) is True if callable(check) else True

    def _fill_signal_metadata(self, fill) -> Dict:
        if not self._fill_owns_pending(fill):
            return {}
        rm = getattr(self.bot.engine, 'risk_manager', None)
        return getattr(rm, '_pending_signal_cache', {}).get(fill.symbol, {})

    def _with_fill_observation_ids(self, open_ids: Optional[Set[str]]) -> Optional[Set[str]]:
        if open_ids is None:
            return None
        check = getattr(self.bot.broker, 'get_fill_observation_order_ids', None)
        if not callable(check):
            return open_ids
        ids = check()
        if not isinstance(ids, set) or not all(isinstance(oid, str) and oid for oid in ids):
            return None
        return open_ids | ids

    def _confirm_entry_risk(self, symbol: str, lot: Optional[Dict], exit_params: Dict,
                            order_complete: Optional[bool]) -> None:
        """주문 완결 시 **1회** — 실제 등록 SL 로 초기 위험금액(R 분모)을 확정한다.

        `order_complete` 가 None(판정 불가)이면 확정하지 않는다 — 위험을 과소 분모로 박아
        canary 판정을 오염시키느니 스냅샷의 `initial_risk_amount` 를 비워 둔다(로그로 남긴다).
        exporter 는 그 경우 저널 체결 × 계획 SL 로 분모를 재계산한다.
        ExitManager 등록이 성공한 직후에만 호출한다(등록 재시도 성공 경로 포함, 재호출 멱등).
        """
        if lot is None or lot.get("confirmed"):
            return
        # 등록에 쓴 청산 설정을 남긴다 — 주문 취소·일자 전환 정리(`_prune_entry_lots`)에서
        # 누적 체결로 확정할 때 같은 설정·같은 창구를 쓰기 위함
        lot["exit_params"] = exit_params
        if not order_complete:
            if order_complete is None:
                logger.warning(f"[위험계측] {symbol} 주문 완결 판정 불가 — 초기 위험금액 확정 보류")
            return
        em = self.bot.exit_manager
        if em is None:
            return
        try:
            # 등록에 쓴 것과 같은 설정·같은 창구(ExitManager.resolve_stop) — 사이징 분모와 동일 규칙
            stop_pct = em.resolve_stop(
                dynamic_stop_pct=None,
                fixed_stop_pct=exit_params.get("stop_loss_pct"),
                is_core=exit_params.get("is_core", False),
                apply_crash_cap=False,
            ).stop_pct
            amount, _cost = confirm_initial_risk(lot["fills"], stop_pct)
        except Exception as e:
            logger.warning(f"[위험계측] {symbol} 초기 위험금액 확정 생략 (손절 설정·체결 무효): {e}")
            return
        try:
            # False = 이 종목 분모는 이미 다른(먼저 온) 주문으로 확정됨 → 저널도 건드리지 않는다
            lot["em_confirmed"] = bool(em.set_initial_risk(symbol, amount, stop_pct))
        except Exception as e:
            lot["em_confirmed"] = False
            logger.warning(f"[위험계측] {symbol} ExitManager 초기 위험 기록 실패: {e}")
        lot["confirmed"] = True
        lot["initial_risk_amount"] = amount
        lot["actual_stop_pct"] = stop_pct
        logger.info(
            f"[위험계측] {symbol} 초기 위험 확정: {amount:,.0f}원 "
            f"(실제 SL {stop_pct}%, 누적 {sum(f['quantity'] for f in lot['fills'])}주)"
        )

    def _entry_risk_context(self, lot: Optional[Dict], sig_metadata: Dict) -> Optional[Dict]:
        """`market_context["entry_risk"]` 에 넣을 dict. 스냅샷이 없으면 None(키를 만들지 않는다)."""
        snapshot = (sig_metadata or {}).get("entry_risk")
        if not snapshot:
            return None
        lot = lot or {}
        try:
            return merge_confirmed_risk(snapshot, lot.get("initial_risk_amount"),
                                        lot.get("actual_stop_pct"), lot.get("fills", []))
        except Exception as e:
            logger.warning(f"[위험계측] entry_risk 병합 실패 (계획값 사용): {e}")
            return dict(snapshot)

    def _sync_journal_entry_risk(self, symbol: str, lot: Optional[Dict]) -> None:
        """첫 체결에 이미 `record_entry` 된 레코드의 `entry_risk` 를 확정값으로 갱신한다.

        단일 체결로 완결되는 일반 경로는 `record_entry` 가 확정값을 바로 넣으므로 여기서 할 일이
        없다(그 시점엔 `trade_id` 미설정). 부분체결·등록 재시도로 확정이 늦어진 경우만 동작한다.

        **완료한 진입의 초기 위험금액은 바꾸지 않는다** (계획서 T3). 같은 종목의 두 번째 매수 주문은
        자기 lot 으로 확정을 시도하지만, 기존 거래(`pos.trade_id`)의 분모를 덮어쓰면 안 되므로
        ① ExitManager 가 이 lot 으로 처음 박은 경우(`em_confirmed`)가 아니거나
        ② 저널 레코드에 이미 `initial_risk_amount` 가 있으면 갱신을 건너뛴다.
        """
        if lot is None or not lot.get("confirmed") or lot.get("journal_synced"):
            return
        if not lot.get("em_confirmed"):
            lot["journal_synced"] = True     # 분모는 먼저 온 주문이 확정 — 추가 매수는 기록하지 않는다
            return
        pos = self.bot.engine.portfolio.positions.get(symbol)
        trade_id = getattr(pos, "trade_id", None) if pos is not None else None
        journal = getattr(self.bot, "trade_journal", None)
        updater = getattr(journal, "update_market_context", None)
        if not trade_id or updater is None:
            return
        getter = getattr(journal, "get_trade", None)
        try:
            record = getter(trade_id) if getter is not None else None
        except Exception:
            record = None
        if record is not None:
            _ctx = getattr(record, "market_context", None)
            _prev = (_ctx or {}).get("entry_risk") if isinstance(_ctx, dict) else None
            if isinstance(_prev, dict) and _prev.get("initial_risk_amount") is not None:
                lot["journal_synced"] = True
                return
        merged = self._entry_risk_context(lot, (lot.get("signal") or {}).get("metadata", {}))
        if not merged:
            return
        try:
            if updater(trade_id, {"entry_risk": merged}):
                lot["journal_synced"] = True
                logger.info(f"[위험계측] {symbol} 저널 entry_risk 확정 갱신 (trade_id={trade_id})")
        except Exception as e:
            logger.warning(f"[위험계측] {symbol} 저널 entry_risk 갱신 실패: {e}")

    def _entry_lots_for(self, symbol: str) -> List[Tuple[str, Dict]]:
        return [(k, v) for k, v in self._entry_fill_lots.items() if v.get("symbol") == symbol]

    def _prune_entry_lots(self, open_ids: Optional[Set[str]]) -> None:
        """완결·취소된 주문의 체결 누적을 정리한다 (캐시 누수 방지).

        ExitManager 등록 재시도 대기 중인 종목의 미확정 lot 은 확정 기회를 남기려 보관한다.
        부분체결 뒤 잔여가 취소·만료돼도 **주문 종료 = 주문 완료**이므로, 이미 등록된 종목은
        여기서 누적 체결로 확정한다. 확정할 수 없으면 경고를 남긴다(runbook 의 '로그로 확인').
        """
        if open_ids is None:
            return
        handoff_lots = {id(item.get('_entry_lot'))
                        for item in getattr(self, '_pending_fill_handoffs', {}).values()}
        for key, lot in list(self._entry_fill_lots.items()):
            if id(lot) in handoff_lots:
                continue  # 적용 확인/후처리 전에는 초기 위험 분모와 저널 맥락을 버리지 않는다.
            if key.split("|", 1)[0] in open_ids:
                continue   # 잔여 미체결 있음 — 주문 진행 중
            if not lot.get("confirmed") and lot.get("symbol") in self._pending_exit_registrations:
                continue
            if not lot.get("confirmed"):
                _sym = lot.get("symbol") or "?"
                try:
                    if lot.get("exit_params") is not None:
                        self._confirm_entry_risk(_sym, lot, lot["exit_params"], True)
                        self._sync_journal_entry_risk(_sym, lot)
                except Exception as e:
                    logger.warning(f"[위험계측] {_sym} 주문 종료 정리 중 확정 실패 (계측만 생략): {e}")
                if not lot.get("confirmed"):
                    logger.warning(
                        f"[위험계측] {_sym} 주문 종료 — 초기 위험 미확정 "
                        f"(누적 {sum(f['quantity'] for f in lot.get('fills') or [])}주, "
                        f"원장 분모는 exporter 가 저널 체결 × 계획 SL 로 재계산)"
                    )
            self._entry_fill_lots.pop(key, None)

    @staticmethod
    def _execution_journal_kwargs(fill):
        """알려진 원주문 근거만 전달한다. 체결 관측 시각과 거래소 체결 시각은 다르다."""
        if not getattr(fill, 'execution_id', ''):
            return {}
        from ..data.storage.execution_journal import ExecutionIdentity
        from zoneinfo import ZoneInfo
        order_date = getattr(fill, 'order_date', '')
        if not isinstance(order_date, str) or not re.fullmatch(r'[0-9]{8}', order_date):
            raise ValueError('원주문 거래일 근거 부족')
        return {
            'execution_identity': ExecutionIdentity(
                account_scope=fill.account_scope, order_date=date.fromisoformat(order_date),
                kis_order_no=fill.kis_order_no, execution_id=fill.execution_id),
            'execution_time': fill.timestamp.astimezone(ZoneInfo('Asia/Seoul')),
        }

    @staticmethod
    def unattributed_executions_path():
        """장부에 귀속되지 못한 체결의 운영자 대사용 JSONL (호출 시점 Path.home — 시험 격리)."""
        return Path.home() / ".cache" / "ai_trader" / "unattributed_executions.jsonl"

    async def _record_unattributed_execution(self, handoff, reason):
        """체결은 이미 포트폴리오에 반영됐고 장부만 못 남겼다. 사실을 내구 기록하고 그 종목만 보류한다.

        기록 자체가 실패하면 예외를 올려 종전처럼 후처리 실패로 남긴다(사실 유실은 허용하지 않는다).
        """
        if handoff.get('unattributed'):
            return
        fill = handoff['fill']
        snap = handoff.get('_sell_pos_snap')
        record = {
            'recorded_at': datetime.now().isoformat(timespec='seconds'),
            'symbol': fill.symbol, 'side': fill.side.value, 'quantity': int(fill.quantity),
            'price': str(fill.price), 'order_id': fill.order_id,
            'execution_id': getattr(fill, 'execution_id', '') or '',
            'account_scope': getattr(fill, 'account_scope', None),
            'order_date': getattr(fill, 'order_date', None),
            'kis_order_no': getattr(fill, 'kis_order_no', None),
            'trade_id': getattr(snap, 'trade_id', None) if snap is not None else None,
            'reason': reason,
        }
        path = self.unattributed_executions_path()

        def _append():
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'a', encoding='utf-8') as handle:
                handle.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + '\n')
                handle.flush()
                os.fsync(handle.fileno())

        await asyncio.to_thread(_append)
        handoff['unattributed'] = True
        mark = getattr(self.bot.broker, 'mark_unattributed_execution', None)
        if callable(mark):
            mark(fill.symbol, reason)
        logger.error(f"[체결] {fill.symbol} {fill.side.value} {fill.quantity}주 장부 귀속 미확정 — {reason} "
                     f"→ unattributed_executions.jsonl 기록, 이 종목 신규 매수/분할 매도 보류")
        alerted = self.__dict__.setdefault('_unattributed_alerted', set())
        key = (fill.symbol, record['recorded_at'][:10])
        if key not in alerted:
            alerted.add(key)
            try:
                asyncio.create_task(send_alert(
                    f"⚠️ 체결 장부 귀속 미확정: {fill.symbol} {fill.side.value} {fill.quantity}주 — {reason}\n"
                    f"포트폴리오 반영 완료, 장부 commit 여부 불명/미기록 → ~/.cache/ai_trader/unattributed_executions.jsonl 대사 필요"))
            except RuntimeError:
                pass

    JOURNAL_RESOLVE_ATTEMPTS = 2  # 불명/일시 장애 영수증의 DB 확정 조회·재제출 횟수 (48차 P2)

    JOURNAL_RESOLVE_TIMEOUT_SEC = 5.0  # 체결별 DB 복구 시한; 체결 확인 루프는 기다리지 않는다.

    def _track_journal_resolver(self, task):
        tasks = self.__dict__.setdefault('_journal_resolver_tasks', set())
        tasks.add(task)

        def finished(done):
            tasks.discard(done)
            if not done.cancelled():
                done.exception()  # handoff가 먼저 반환돼도 늦은 예외를 회수한다.

        task.add_done_callback(finished)
        return task

    async def _cancel_journal_resolvers(self):
        """체결 루프 종료 시 DB 조회를 취소·회수한다. 미확정 handoff는 해제하지 않는다."""
        tasks = list(getattr(self, '_journal_resolver_tasks', ()))
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        for handoff in getattr(self, '_pending_fill_handoffs', {}).values():
            handoff.pop('journal_resolver_task', None)

    async def _retry_execution_journal(self, handoff):
        """체결별로 한 조회만 시작하고 완료된 결과만 회수한다. DB 대기는 별도 task에서 한다.

        pending은 기존 메모리 경로로 기다리고, 불명/장애 복구는 시한과 2회 예산을 적용한다.
        resolver 반환은 commit 증거가 아니며 다음 주기에 메모리 영수증을 다시 검증한다.
        """
        fill = handoff['fill']
        task = handoff.get('journal_resolver_task')
        if task is not None:
            if not task.done():
                return True
            handoff.pop('journal_resolver_task')
            try:
                receipt = task.result()
            except asyncio.CancelledError:
                logger.warning(f"[체결] {fill.symbol} 장부 영수증 확정 조회 취소")
            except Exception as exc:
                logger.warning(f"[체결] {fill.symbol} 장부 영수증 확정 조회 예외/시한: {exc}")
            else:
                status, reason = getattr(receipt, 'status', None), getattr(receipt, 'reason', '')
                logger.info(f"[체결] {fill.symbol} 장부 영수증 재확인 {handoff['journal_retries']}/{self.JOURNAL_RESOLVE_ATTEMPTS}: {status}/{reason}")
                if status in ('pending', 'committed'):
                    return True
                if not (status == 'unavailable' or (status == 'unknown' and reason == 'database_lookup_failed')):
                    return False
        attempts = handoff.get('journal_retries', 0)
        resolver = getattr(self.bot.trade_journal, 'resolve_execution_receipt', None)
        if attempts >= self.JOURNAL_RESOLVE_ATTEMPTS or not callable(resolver):
            return False
        handoff['journal_retries'] = attempts + 1

        async def resolve():
            return await asyncio.wait_for(
                resolver(fill.account_scope, fill.execution_id), self.JOURNAL_RESOLVE_TIMEOUT_SEC)

        handoff['journal_resolver_task'] = self._track_journal_resolver(
            asyncio.create_task(resolve(), name='kr_journal_resolver'))
        return True

    def _execution_journal_committed(self, fill):
        """메모리 receipt만 조회한다. DB 대기로 다른 체결의 보호 후처리를 막지 않는다."""
        from ..data.storage.execution_journal import ExecutionWriteReceipt
        self._execution_journal_kwargs(fill)  # 불완전 identity는 이미 있던 receipt로도 통과 불가
        reader = getattr(self.bot.trade_journal, 'get_execution_receipt', None)
        if not callable(reader):
            raise ValueError('장부 DB commit 확인 기능 없음')
        receipt = reader(fill.account_scope, fill.execution_id)
        if not isinstance(receipt, ExecutionWriteReceipt) or receipt.execution_id != fill.execution_id:
            raise ValueError('장부 DB commit 근거 불명')
        if receipt.status == 'pending':
            return False
        if receipt.status != 'committed':
            raise ValueError('장부 DB commit 미확정')
        return True

    async def _drain_fill_handoffs(self, *, wait):
        """적용 완료 뒤 후처리한다. 실패한 적용/후처리를 시간 경과로 해제하지 않는다."""
        pending = getattr(self, '_pending_fill_handoffs', {})
        for event_id, handoff in list(pending.items()):
            event = handoff['event']
            if handoff.get('failed'):
                continue
            if wait:
                for _ in range(10):
                    if event.portfolio_applied is not None:
                        break
                    await asyncio.sleep(0.1)
            if event.portfolio_applied is not True:
                continue
            try:
                receipt = getattr(self.bot.broker, 'record_execution_receipt', None)
                identified = bool(getattr(handoff['fill'], 'execution_id', ''))
                if not handoff.get('postprocessing_done'):
                    receipt_failed = False
                    if callable(receipt) and identified:
                        try:
                            await receipt(handoff['fill'], 'portfolio_applied')
                        except Exception:
                            # 이미 적용된 보유분의 보호 처리는 원장 저장 실패로 생략하지 않는다.
                            receipt_failed = True
                    submitted = await self._complete_fill_handoff(**handoff)
                    handoff['postprocessing_done'] = True
                    handoff['journal_submitted'] = submitted is True
                    if receipt_failed:
                        raise ValueError('메모리 적용 영수증 저장 미확정')
                if identified and not handoff['journal_submitted']:
                    # 장부에 못 남긴 식별 체결(저널 부재 포함)은 세션 전체를 묶지 않고 종목 한정 '대사 필요'로 보존한다 (48차 P1-3).
                    # 비식별 체결은 종전 레거시 경로(DB 직접 기록·warning)를 그대로 둔다.
                    await self._record_unattributed_execution(handoff, '장부 기록 미제출')
                if identified and handoff['journal_submitted']:
                    try:
                        committed = self._execution_journal_committed(handoff['fill'])
                    except Exception as exc:
                        if await self._retry_execution_journal(handoff):
                            continue  # DB 확정 조회/재제출 뒤 다음 주기에 다시 본다 (48차 P2, 유한 횟수)
                        await self._record_unattributed_execution(handoff, f'장부 DB commit 미확정: {exc}')
                    else:
                        if not committed:
                            continue  # commit 대기 중 — 다음 주기에 다시 본다
                if callable(receipt) and identified:
                    # 식별 KR 경로: commit 확인 뒤, 또는 commit 실패/불명을 귀속 미확정으로 보존한 뒤 반환한다.
                    # handoff_returned 는 원장 정의대로 호출부 반환의 증거이며 DB 저장 증거가 아니다.
                    await receipt(handoff['fill'], 'handoff_returned')
                ack = getattr(self.bot.broker, 'acknowledge_fill', None)
                if callable(ack):
                    ack(handoff['fill'].order_id, handoff['fill'].quantity)
                observed = self._with_fill_observation_ids(set())
                if observed is not None:
                    owners = getattr(self, '_canceled_exit_stage_owners', {})
                    for oid in list(owners):
                        if oid not in observed:
                            owners.pop(oid, None)
            except asyncio.CancelledError:
                handoff['failed'] = True
                raise
            except Exception:
                # 중간 부작용을 알 수 없으므로 다시 실행해 청산/PnL을 중복 반영하지 않는다.
                handoff['failed'] = True
                failed = getattr(self.bot.broker, 'record_execution_journal_failure', None)
                if callable(failed) and getattr(handoff['fill'], 'execution_id', ''):
                    failed('journal_commit_unconfirmed')
                logger.exception(f"[체결] 후처리 대사 필요: {event.symbol} ({event_id})")
            else:
                pending.pop(event_id, None)
                resolver_task = handoff.pop('journal_resolver_task', None)
                if resolver_task is not None and not resolver_task.done():
                    resolver_task.cancel()

    async def _complete_fill_handoff(self, fill, event, _sell_pos_snap,
                                     _exit_reason_snap, _entry_lot, _order_done,
                                     _exit_pending_generation=None):
        """성공적으로 적용된 체결의 청산·저널·구독 후처리. 지연 경로도 같은 코드를 쓴다."""
        bot = self.bot
        journal_submitted = False
        identified = bool(getattr(fill, 'execution_id', ''))
        if event.position_before is not None:
            _sell_pos_snap = event.position_before
            if (not getattr(_sell_pos_snap, 'trade_id', None)
                    and event.position_before_owner is not None):
                # 같은 배치의 앞선 BUY가 확정한 ID만 해당 보유 생애에 연결한다.
                # 전량 SELL 뒤 새 BUY의 현재 포지션을 종목으로 찾지 않는다.
                _sell_pos_snap.trade_id = event.position_before_owner.trade_id
        # 매도 체결 시 _exit_pending 즉시 해제 + ExitManager 상태 갱신 + trade journal 기록
        if fill.side == OrderSide.SELL:
            rm = getattr(bot.engine, 'risk_manager', None)
            current_owner = getattr(rm, '_pending_order_ids', {}).get(fill.symbol)
            owns_exit = (event.pending_order_matched is not False
                         and current_owner in (None, fill.order_id)
                         and bot._exit_pending_timestamps.get(fill.symbol) == _exit_pending_generation)
            stage_owner = getattr(self, '_canceled_exit_stage_owners', {}).get(fill.order_id)
            state = bot.exit_manager.get_state(fill.symbol) if bot.exit_manager else None
            owns_retained_stage = (stage_owner is not None and stage_owner[0] is state
                                   and stage_owner[1] == state.pending_generation)
            if owns_exit:
                bot._exit_pending_symbols.discard(fill.symbol)
                bot._exit_pending_timestamps.pop(fill.symbol, None)
                bot._exit_reasons.pop(fill.symbol, None)

            # ExitManager remaining_quantity 즉시 갱신 (30초 sync 의존 제거)
            if bot.exit_manager:
                bot.exit_manager.on_fill(
                    fill.symbol, fill.quantity,
                    Decimal(str(fill.price)), update_pending=owns_exit or owns_retained_stage
                )

            # 재진입 제한 등록 — 저널 기록과 독립 실행 (2026-08-05 P1)
            # 기존엔 저널 record_exit 성공 이후에만 도달해, 저널 예외
            # (과거 kwarg 불일치 TypeError 사고) 시 _stop_loss_today
            # 미등록 → 당일 재매수→재손절 반복이 열려 있었다.
            if bot.risk_manager and hasattr(bot.risk_manager, 'record_exit'):
                try:
                    _rr_etype = self._classify_exit_type(_exit_reason_snap)
                    _rr_sector = getattr(_sell_pos_snap, 'sector', '') if _sell_pos_snap else ''
                    # 스냅샷 부재 시 보수적으로 전량 취급 (과차단 방향)
                    _rr_full = (
                        True if _sell_pos_snap is None
                        else fill.quantity >= getattr(_sell_pos_snap, 'quantity', 0)
                    )
                    # 다중 부분체결 배치 보강: 직전 on_fill로 ExitManager
                    # 상태가 소멸했으면 전량 청산 (스냅샷 지연 오분류 방지)
                    if (not _rr_full and bot.exit_manager
                            and fill.symbol not in bot.exit_manager._states):
                        _rr_full = True
                    bot.risk_manager.record_exit(
                        fill.symbol, float(fill.price),
                        sector=_rr_sector, exit_type=_rr_etype,
                        is_full_exit=_rr_full,
                    )
                except Exception as _ree:
                    logger.error(f"[체결] {fill.symbol} 재진입 제한 등록 실패: {_ree}")

            # trade journal SELL 기록
            if bot.trade_journal and _sell_pos_snap:
                try:
                    _journal_reason, _journal_type = self._journal_exit_reason(fill)
                    # trade_id: position.trade_id 또는 journal open trades 탐색
                    _tid = getattr(_sell_pos_snap, 'trade_id', None)
                    if not _tid and not identified:
                        _open = bot.trade_journal.get_open_trades()
                        _match = [t for t in _open if t.symbol == fill.symbol]
                        if _match:
                            _tid = _match[-1].id
                    if _tid and identified:
                        # 30일 창 밖·재시작 전 거래는 메모리에 없다. 식별 경로는 종목 추정 대신 DB 복구만 쓴다 (48차 P1-3).
                        _get = getattr(bot.trade_journal, 'get_trade', None)
                        _recover = getattr(bot.trade_journal, 'recover_trade_async', None)
                        if callable(_get) and _get(_tid) is None and callable(_recover):
                            # 비동기 facade를 5초만 기다린다(동기 facade 폴백 금지).
                            # 내부 DB 작업 스레드는 읽기만 하며 취소 후 캐시를 게시하지 않는다.
                            try:
                                _recovered = await asyncio.wait_for(_recover(_tid), 5)
                            except Exception as _rexc:
                                _recovered = False
                                logger.warning(f"[체결] {fill.symbol} 식별 SELL 거래 {_tid} DB 복구 예외/시한: {_rexc}")
                            if not _recovered:
                                logger.warning(f"[체결] {fill.symbol} 식별 SELL 거래 {_tid} DB 복구 실패 → 귀속 미확정 기록")
                    if _tid:
                        # 일지·복기만 주문에 결합된 근거를 사용한다.
                        _etype = _journal_type
                        _exit_record = bot.trade_journal.record_exit(
                            trade_id=_tid,
                            exit_price=float(fill.price),
                            exit_quantity=fill.quantity,
                            exit_reason=_journal_reason,
                            exit_type=_etype,
                            exit_time=datetime.now(),
                            avg_entry_price=float(_sell_pos_snap.avg_price),
                            **self._execution_journal_kwargs(fill),
                        )
                        journal_submitted = _exit_record is not None
                        logger.info(f"[체결] {fill.symbol} SELL journal 기록 호출 반환 (type={_etype}, DB commit 별도 확인)")
                        # 재진입 제한 등록은 저널 앞 독립 블록으로 이동 (2026-08-05 P1)
                        # 거래 메모리: Layer 1 기록
                        if bot.engine and bot.engine.risk_manager and hasattr(bot.engine.risk_manager, '_trade_memory'):
                            try:
                                _entry_time = getattr(_sell_pos_snap, 'entry_time', None)
                                _holding = (datetime.now() - _entry_time).days if _entry_time else 0
                                _pnl_pct = (float(fill.price) - float(_sell_pos_snap.avg_price)) / float(_sell_pos_snap.avg_price) * 100 if _sell_pos_snap.avg_price > 0 else 0
                                _regime = getattr(bot.engine, '_market_regime', 'neutral')
                                # 진입 시점 지표 복원 (trade_journal에서)
                                _mem_indicators = {}
                                if _tid and bot.trade_journal:
                                    _tr = bot.trade_journal._trades.get(_tid)
                                    if _tr and hasattr(_tr, 'indicators_at_entry'):
                                        _mem_indicators = _tr.indicators_at_entry or {}
                                # KOSPI 레벨 구간 (시장 변곡점 학습용)
                                _kospi_level = ""
                                if hasattr(bot.engine, '_regime_adapter'):
                                    _rd = getattr(bot.engine._regime_adapter, '_regime_data', {})
                                    # _rd 비어있으면 (봇 시작 직후 미수집) 레이블 미부여
                                    if _rd:
                                        _avg_chg = _rd.get("avg_change", 0)
                                        # 등락률 구간화: -3%~+3%를 1% 단위로
                                        if _avg_chg <= -2:
                                            _kospi_level = "급락(-2%이하)"
                                        elif _avg_chg <= -1:
                                            _kospi_level = "하락(-1~-2%)"
                                        elif _avg_chg < 1:
                                            _kospi_level = "보합(-1~+1%)"
                                        elif _avg_chg < 2:
                                            _kospi_level = "상승(+1~+2%)"
                                        else:
                                            _kospi_level = "급등(+2%이상)"
                                bot.engine.risk_manager._trade_memory.record_outcome(
                                    symbol=fill.symbol,
                                    name=getattr(_sell_pos_snap, 'name', ''),
                                    strategy=_sell_pos_snap.strategy or '',
                                    sector=getattr(_sell_pos_snap, 'sector', ''),
                                    entry_date=_entry_time.strftime('%Y-%m-%d') if _entry_time else '',
                                    exit_date=datetime.now().strftime('%Y-%m-%d'),
                                    holding_days=_holding,
                                    pnl_pct=_pnl_pct,
                                    exit_type=_etype,
                                    entry_indicators=_mem_indicators,
                                    market_regime=_regime,
                                    market_level=_kospi_level,
                                )
                                # 위키 Ingest (fire-and-forget)
                                _wiki = getattr(bot.engine.risk_manager, '_trade_wiki', None)
                                if _wiki:
                                    asyncio.create_task(_wiki.ingest({
                                        "symbol": fill.symbol,
                                        "name": getattr(_sell_pos_snap, 'name', ''),
                                        "strategy": _sell_pos_snap.strategy or '',
                                        "sector": getattr(_sell_pos_snap, 'sector', ''),
                                        "pnl_pct": _pnl_pct,
                                        "exit_type": _etype,
                                        "holding_days": _holding,
                                        "market_regime": _regime,
                                    }))
                            except Exception as _mem_err:
                                logger.debug(f"[거래메모리] 기록 실패 (무시): {_mem_err}")
                    else:
                        # trade_id 없음 → trades DB 직접 조회 후 기록
                        # (sync_detected 등 journal 미등록 포지션 대응)
                        logger.warning(
                            f"[체결] {fill.symbol} SELL trade_id 없음 → "
                            + ("식별 체결 귀속 미확정" if identified else "DB 직접 기록 시도"))
                        _db_pool = None if identified else getattr(bot.trade_journal, 'pool', None)
                        if _db_pool:
                            try:
                                async with _db_pool.acquire() as _dbc:
                                    # 2026-04-22 수정: 부분매도 후 재조회 가능하도록
                                    # exit_time IS NULL 조건 완화 — 오늘 진입분 또는 미청산건 모두 허용
                                    # (1차 익절로 exit_time 세팅된 건도 잔여 수량 있으면 재사용)
                                    _db_row = await _dbc.fetchrow(
                                        """SELECT id, entry_price, entry_strategy,
                                                  entry_quantity, exit_quantity, exit_time
                                           FROM trades
                                           WHERE symbol=$1
                                             AND (exit_time IS NULL
                                                  OR COALESCE(exit_quantity, 0) < entry_quantity)
                                           ORDER BY entry_time DESC LIMIT 1""",
                                        fill.symbol,
                                    )
                                if _db_row:
                                    _db_tid = str(_db_row['id'])
                                    _db_ep = float(_db_row['entry_price'] or 0) or float(_sell_pos_snap.avg_price)
                                    _db_strat = str(_db_row['entry_strategy'] or 'sync_detected')
                                    _db_entry_qty = int(_db_row['entry_quantity'] or 0)
                                    _db_prev_exit_qty = int(_db_row['exit_quantity'] or 0)
                                    _new_exit_qty = _db_prev_exit_qty + int(fill.quantity)
                                    # 부분매도 판정: 포지션 스냅샷 기준 잔여 수량 + DB 기준 청산합계
                                    _pre_qty = int(getattr(_sell_pos_snap, 'quantity', 0) or 0)
                                    _remaining_after = _pre_qty - int(fill.quantity)
                                    _is_full_exit = (_remaining_after <= 0) and (_new_exit_qty >= _db_entry_qty)
                                    _etype2 = _journal_type
                                    _status2 = _etype2 if _is_full_exit else "partial"
                                    # PnL 계산 (FeeCalculator 사용, 수수료 포함 순손익)
                                    _fc = get_fee_calculator("KR")
                                    _this_pnl2_d, _pnl_pct2_d = _fc.calculate_net_pnl(
                                        Decimal(str(_db_ep)),
                                        Decimal(str(float(fill.price))),
                                        fill.quantity,
                                    )
                                    _this_pnl2 = int(_this_pnl2_d)
                                    _pnl_pct2 = round(float(_pnl_pct2_d), 2)
                                    _sym_name2 = getattr(_sell_pos_snap, 'name', '') or fill.symbol
                                    _now2 = datetime.now()
                                    async with _db_pool.acquire() as _dbc:
                                        await _dbc.execute(
                                            """INSERT INTO trade_events
                                               (trade_id, symbol, name,
                                                event_type, event_time, price, quantity,
                                                exit_type, exit_reason,
                                                pnl, pnl_pct, strategy, signal_score, status)
                                               VALUES ($1,$2,$3,'SELL',$4,$5,$6,$7,$8,$9,$10,$11,0.0,$12)""",
                                            _db_tid, fill.symbol, _sym_name2,
                                            _now2, float(fill.price), fill.quantity,
                                            _etype2, _journal_reason,
                                            _this_pnl2, _pnl_pct2, _db_strat, _status2,
                                        )
                                        if _is_full_exit:
                                            # 전량 청산: exit_time 세팅, 누적 pnl/pct/exit_quantity
                                            await _dbc.execute(
                                                """UPDATE trades SET
                                                   exit_time=$1, exit_price=$2,
                                                   exit_quantity=$3,
                                                   exit_reason=$4, exit_type=$5,
                                                   pnl=COALESCE(pnl,0)+$6,
                                                   pnl_pct=$7, updated_at=$8
                                                   WHERE id=$9""",
                                                _now2, float(fill.price), _new_exit_qty,
                                                _journal_reason, _etype2,
                                                _this_pnl2, _pnl_pct2, _now2, _db_tid,
                                            )
                                        else:
                                            # 부분매도: exit_time/exit_type은 건드리지 않고
                                            # exit_quantity 누적 + pnl 누적만 반영
                                            await _dbc.execute(
                                                """UPDATE trades SET
                                                   exit_quantity=$1,
                                                   pnl=COALESCE(pnl,0)+$2,
                                                   updated_at=$3
                                                   WHERE id=$4""",
                                                _new_exit_qty, _this_pnl2, _now2, _db_tid,
                                            )
                                    logger.info(
                                        f"[체결] {fill.symbol} SELL DB 직접 기록 완료 "
                                        f"(trade_id={_db_tid}, pnl={_this_pnl2:+,}원, "
                                        f"누적청산={_new_exit_qty}/{_db_entry_qty}, "
                                        f"{'전량' if _is_full_exit else '부분'})"
                                    )
                                    # 재진입 제한 등록은 저널 앞 독립 블록으로 이동 (2026-08-05 P1)
                                else:
                                    logger.warning(f"[체결] {fill.symbol} SELL DB 직접 기록 실패: 오픈 포지션 없음")
                            except Exception as _dbe:
                                logger.warning(f"[체결] {fill.symbol} SELL DB 직접 기록 실패: {_dbe}")
                        else:
                            logger.warning(f"[체결] {fill.symbol} SELL journal 미기록 (명시 거래 또는 저장 경로 없음)")
                except Exception as _je:
                    logger.warning(f"[체결] {fill.symbol} SELL journal 기록 실패: {_je}")

        # 매수 체결 시 ExitManager 등록 + WS 우선 구독 + trade journal 기록
        if fill.side == OrderSide.BUY:
            # V자 반등 재진입 1회권 소모 — 체결 확인 시점 (2026-08-05 P1)
            if bot.risk_manager and hasattr(bot.risk_manager, 'on_buy_filled'):
                try:
                    bot.risk_manager.on_buy_filled(fill.symbol)
                except Exception as _obe:
                    logger.debug(f"[재진입] on_buy_filled 오류 (무시): {_obe}")
            # 후속 SELL이 이미 적용됐어도 이 BUY 직후 수량부터 청산 상태를 순서대로 갱신한다.
            pos = event.position_after
            if pos is not None and event.position_owner is not None:
                # 같은 보유 생애의 앞선 부분체결이 만든 저널 ID를 지연 스냅샷에도 연결한다.
                pos.trade_id = event.position_owner.trade_id

            if pos and bot.exit_manager:
                exit_params = bot._strategy_exit_params.get(
                    pos.strategy, {}
                ) if pos.strategy else {}
                # 시그널 캐시에서 atr_pct hint 추출 (ATR-linked trailing용)
                # 체결 시점 스냅샷이 정본 — 엔진이 주문 완결 시 캐시를 비운다
                _atr_hint: Optional[float] = None
                try:
                    _sig_meta_h = (_entry_lot["signal"] if _entry_lot is not None
                                   else self._fill_signal_metadata(fill))
                    _atr_meta = _sig_meta_h.get("metadata", {}).get("atr_pct")
                    if _atr_meta is not None and float(_atr_meta) > 0:
                        _atr_hint = float(_atr_meta)
                except Exception:
                    _atr_hint = None
                _registered_ok = False
                try:
                    bot.exit_manager.register_position(
                        pos,
                        stop_loss_pct=exit_params.get("stop_loss_pct"),
                        trailing_stop_pct=exit_params.get("trailing_stop_pct"),
                        first_exit_pct=exit_params.get("first_exit_pct"),
                        second_exit_pct=exit_params.get("second_exit_pct"),
                        third_exit_pct=exit_params.get("third_exit_pct"),
                        first_exit_ratio=exit_params.get("first_exit_ratio"),
                        second_exit_ratio=exit_params.get("second_exit_ratio"),
                        third_exit_ratio=exit_params.get("third_exit_ratio"),
                        stale_high_days=exit_params.get("stale_high_days"),
                        is_core=exit_params.get("is_core", False),
                        max_holding_days=exit_params.get("max_holding_days"),
                        trailing_activate_pct=exit_params.get("trailing_activate_pct"),
                        atr_pct_hint=_atr_hint,
                    )
                    _registered_ok = True
                    logger.info(f"[체결] {fill.symbol} ExitManager 등록 완료 (SL={exit_params.get('stop_loss_pct', 'default')}%, ATR-hint={_atr_hint})")
                except Exception as e:
                    # 포지션은 있는데 등록만 실패 = 손절 부재 → 다음 주기 재시도 대기열 (2026-09-14)
                    self._pending_exit_registrations.add(fill.symbol)
                    logger.warning(f"[체결] {fill.symbol} ExitManager 등록 실패 → 재시도 대기열: {e}")
                # 등록 성공 직후 초기 위험 확정 (주문 완결 시 1회, 계측 전용)
                # 계측 예외가 이후 저널 기록·WS 구독을 끊지 못하게 통째로 감싼다
                if _registered_ok:
                    try:
                        self._confirm_entry_risk(fill.symbol, _entry_lot,
                                                 exit_params, _order_done)
                        self._sync_journal_entry_risk(fill.symbol, _entry_lot)
                    except Exception as _ere:
                        logger.warning(f"[위험계측] {fill.symbol} 진입 위험 확정 생략 (매매 영향 없음): {_ere}")
            else:
                # 포지션 미생성 — 다음 fill_check 주기에 재시도
                self._pending_exit_registrations.add(fill.symbol)
                logger.error(
                    f"[체결] {fill.symbol} ExitManager 등록 실패 → 재시도 대기열 추가 "
                    f"(pos={'없음' if not pos else 'OK'}, exit_manager={'없음' if not bot.exit_manager else 'OK'})"
                )

            # 식별된 모든 BUY 증분을 기록한다. 비식별 레거시의 첫 진입 규약은 유지한다.
            if pos and bot.trade_journal and (identified or not getattr(pos, 'trade_id', None)):
                try:
                    from datetime import datetime as _dt
                    _tid = getattr(pos, 'trade_id', None) or f"{fill.symbol}_{_dt.now().strftime('%Y%m%d%H%M%S%f')}"

                    # ── 시그널 캐시에서 메타데이터 추출 ──────────────
                    # 체결 시점 스냅샷이 정본. 엔진 캐시는 pop 하지 않는다 —
                    # 부분체결 잔여분·등록 재시도가 빈 메타를 쓰지 않도록 수명을
                    # 엔진 pending 정리(on_fill 완결·clear_pending)에 맞춘다 (2026-09-14 T3)
                    _sig_meta = (_entry_lot["signal"] if _entry_lot is not None
                                 else self._fill_signal_metadata(fill))
                    _sig_reason = _sig_meta.get("reason", "")
                    _sig_reasons_list = _sig_meta.get("reasons", []) or []
                    _sig_score_breakdown = _sig_meta.get("score_breakdown", {}) or {}
                    _sig_context_snapshot = _sig_meta.get("context_snapshot", {}) or {}
                    _sig_metadata = _sig_meta.get("metadata", {})
                    _sig_strategy = (
                        _sig_meta.get("strategy")
                        or str(pos.strategy or "")
                    )
                    _sig_score = _sig_meta.get("score") or float(fill.signal_score or 0.0)

                    # ── 진입근거 태그 구성 (3개 이상 의무) ──────────
                    _tags = []

                    # Tag 1: 전략명
                    _strat_label = {
                        "sepa_trend": "SEPA추세", "rsi2_reversal": "RSI2반전",
                        "theme_chasing": "테마추종", "momentum_breakout": "모멘텀돌파",
                        "strategic_swing": "전략스윙", "gap_and_go": "갭상승",
                        "core_holding": "코어홀딩",
                    }.get(_sig_strategy, _sig_strategy or "미분류")
                    _tags.append(f"전략:{_strat_label}")

                    # Tag 2: 시그널 점수
                    if _sig_score:
                        _tags.append(f"점수:{_sig_score:.0f}pt")

                    # Tag 3: 등락률 (있으면)
                    _rt_chg = _sig_metadata.get("rt_change_pct")
                    if _rt_chg is not None:
                        _tags.append(f"등락:{_rt_chg:+.1f}%")

                    # Tag 4+: 섹터
                    _sector = _sig_metadata.get("sector") or getattr(pos, 'sector', None)
                    if _sector:
                        _tags.append(f"섹터:{_sector}")

                    # Tag 5+: ATR 변동성
                    _atr = _sig_metadata.get("atr_pct")
                    if _atr:
                        _tags.append(f"ATR:{_atr:.1f}%")

                    # Tag 6+: 뉴스/테마 검증
                    _news_adj = _sig_metadata.get("news_validation")
                    if _news_adj and abs(_news_adj) > 0:
                        _tags.append(f"뉴스:{'호재' if _news_adj > 0 else '악재'}{_news_adj:+.2f}")

                    # Tag 7+: 시그널 소스
                    _source = _sig_metadata.get("source", "")
                    if _source:
                        _source_label = {
                            "live_screening": "장중스크리닝",
                            "batch_scan": "배치스캔",
                            "intraday_quality": "장중품질",
                            "core_rebalance": "코어리밸런싱",
                        }.get(_source, _source)
                        _tags.append(f"소스:{_source_label}")

                    # 3개 미달이면 reason에서 키워드 보충
                    if len(_tags) < 3 and _sig_reason:
                        _tags.append(f"근거:{_sig_reason[:30]}")

                    # ── 진입 시 시장 컨텍스트 + 지표 수집 ──────────
                    _indicators = {}
                    _market_ctx = {}
                    _theme = {}
                    try:
                        # 지표: 시그널 캐시 + 실시간 데이터
                        _atr_v = _sig_metadata.get("atr_pct")
                        if _atr_v is not None:
                            _indicators["atr_pct"] = float(_atr_v)
                        _rsi_v = _sig_metadata.get("rsi")
                        if _rsi_v is not None:
                            _indicators["rsi"] = float(_rsi_v)
                        _vol_r = _sig_metadata.get("volume_ratio")
                        if _vol_r is not None:
                            _indicators["volume_ratio"] = float(_vol_r)
                        _chg = _sig_metadata.get("rt_change_pct")
                        if _chg is not None:
                            _indicators["change_pct"] = float(_chg)
                        # 2026-05-11 P0-1 계측: 수급 델타 영속화
                        # candidate.indicators → signal.metadata['indicators'] 경로
                        _nested_ind = _sig_metadata.get("indicators") or {}
                        _dr = _nested_ind.get("supply_delta_ratio")
                        if _dr is not None:
                            try:
                                _indicators["supply_delta_ratio"] = float(_dr)
                            except (TypeError, ValueError):
                                pass

                        # 시장 컨텍스트: 레짐 + 세션
                        _regime_path = Path.home() / ".cache" / "ai_trader" / "llm_regime_today.json"
                        if _regime_path.exists():
                            _rd = json.loads(_regime_path.read_text(encoding="utf-8"))
                            if _rd.get("date") == date.today().isoformat():
                                # 캐시 원본(raw, 설명용)과 게이트·사이징이 실제로 쓴
                                # 유효 레짐(effective)을 구분해 남긴다 (T10 F15)
                                _market_ctx["regime"] = _rd.get("regime", "unknown")
                                _market_ctx["regime_confidence"] = _rd.get("confidence", 0)
                        _adapter = getattr(
                            getattr(self.bot, "engine", None), "_regime_adapter", None
                        )
                        _eff = getattr(_adapter, "regime", None)
                        if _eff is not None:
                            _market_ctx["regime_effective"] = _eff
                        _market_ctx["session"] = self._get_current_session().value
                        _market_ctx["source"] = _sig_metadata.get("source", "")

                        # 테마 정보 (있으면)
                        _theme_name = _sig_metadata.get("theme_name")
                        if _theme_name:
                            _theme["name"] = _theme_name
                            _theme["score"] = _sig_metadata.get("theme_score", 0)
                    except Exception:
                        pass  # 메타데이터 수집 실패 시 빈 dict로 진행

                    # 진입근거: 구조화 reasons 우선, 없으면 _sig_reason 폴백
                    # context_snapshot은 market_context에 병합
                    if _sig_context_snapshot:
                        _market_ctx = {**(_market_ctx or {}), **_sig_context_snapshot}

                    # 진입 위험 스냅샷 (T3) — 스냅샷이 있을 때만 키를 만든다.
                    # 계획 SL ≠ 실제 SL 이면 stop_pct 는 그대로 두고 actual_stop_pct 에
                    # 실제값이 들어간다 → canary technical check(stop_pct_mismatch) 발화
                    _er_ctx = self._entry_risk_context(_entry_lot, _sig_metadata)
                    if _er_ctx:
                        _market_ctx["entry_risk"] = _er_ctx

                    _rec = bot.trade_journal.record_entry(
                        trade_id=_tid,
                        symbol=fill.symbol,
                        name=getattr(pos, 'name', fill.symbol),
                        entry_price=float(fill.price),
                        entry_quantity=fill.quantity,
                        entry_reason=_sig_reason or "buy_signal",
                        entry_reasons=_sig_reasons_list,
                        entry_strategy=_sig_strategy or "unclassified",
                        signal_score=_sig_score,
                        score_breakdown=_sig_score_breakdown,
                        indicators=_indicators or None,
                        market_context=_market_ctx or None,
                        theme_info=_theme or None,
                        entry_tags=_tags,
                        market="KR",
                        **self._execution_journal_kwargs(fill),
                    )
                    journal_submitted = _rec is not None
                    pos.trade_id = _rec.id
                    if event.position_owner is not None:
                        event.position_owner.trade_id = _rec.id
                    if _entry_lot is not None and _entry_lot.get("confirmed"):
                        _entry_lot["journal_synced"] = True   # 확정값이 이미 레코드에 들어감
                    logger.info(
                        f"[체결] {fill.symbol} BUY journal 기록 호출 반환 (DB commit 별도 확인) "
                        f"(id={_rec.id}, 전략={_sig_strategy}, 태그={len(_tags)}개)"
                    )
                except Exception as _je:
                    logger.warning(f"[체결] {fill.symbol} BUY journal 기록 실패: {_je}")

            # WS 보유 종목 우선 구독 갱신
            if bot.ws_feed:
                try:
                    pos_symbols = list(bot.engine.portfolio.positions.keys())
                    bot.ws_feed.set_priority_symbols(pos_symbols)
                    await bot.ws_feed.subscribe([fill.symbol])
                    logger.debug(f"[체결] {fill.symbol} WS 우선 구독 추가")
                except Exception as e:
                    logger.debug(f"[체결] {fill.symbol} WS 구독 갱신 실패: {e}")

        return journal_submitted


    @with_request_source("fill_check")
    async def run_fill_check(self):
        """체결 확인 루프 (적응형 폴링: 미체결 유무에 따라 2초/5초)"""
        bot = self.bot
        check_interval = 5
        _fill_check_errors = 0

        try:
            while bot.running:
                _hb.record_attempt("kr_fill_checker")
                if not hasattr(self, '_pending_fill_handoffs'):
                    self._pending_fill_handoffs = {}
                try:
                    await self._drain_fill_handoffs(wait=False)
                    open_orders = await bot.broker.get_open_orders()
                    # 재시도 대상은 이전 주기까지 쌓인 것만 — 이번 주기에 "포지션 미생성"으로 막 넣은 종목을
                    # 같은 주기 아래 재시도 블록이 '포지션 없음 = 삭제됨'으로 즉시 버리던 결함 방지 (2026-09-14)
                    _retry_syms = list(self._pending_exit_registrations)
                    # 미체결 주문이 하나도 없으면 진행 중인 진입 주문도 없다 → 전부 완결로 본다
                    _open_ids = self._with_fill_observation_ids(set())

                    _observe = getattr(bot.broker, 'has_pending_fill_observations', None)
                    _cancel_observation = callable(_observe) and _observe() is True
                    if open_orders or _cancel_observation:
                        self._fill_handoff_active = True
                        self._fill_handoff_generation = getattr(self, '_fill_handoff_generation', 0) + 1
                        fills = await bot.broker.check_fills()
                        # 브로커가 완결 주문을 지운 직후부터 다음 await 전에 보호한다.
                        # emit 실패도 적용 확인으로 바꾸지 않는다(미해결 체결은 엔진에 남는다).
                        fill_events = [FillEvent.from_fill(fill, source="kis_broker") for fill in fills]
                        for _event in fill_events:
                            bot.engine.track_fill(_event)
                        # 주문 완결 판정 (진입 위험 확정용) — check_fills 가 완결 주문을 지운 뒤의
                        # 인메모리 미체결 목록. 조회 실패·id 식별 불가는 None(확정 보류).
                        try:
                            _open_ids = self._with_fill_observation_ids(
                                self._open_order_ids(await bot.broker.get_open_orders()))
                        except Exception as _ooe:
                            logger.warning(f"[위험계측] 미체결 주문 조회 실패 — 완결 판정 보류: {_ooe}")
                            _open_ids = None

                        for fill, event in zip(fills, fill_events):
                            if event.duplicate_execution or event.portfolio_applied is False:
                                continue
                            logger.info(
                                f"[체결] {fill.symbol} {fill.side.value} "
                                f"{fill.quantity}주 @ {fill.price:,.0f}원"
                            )

                            # ── SELL 전처리: 포지션 스냅샷 + exit reason 캡처 ──
                            _sell_pos_snap = None
                            _exit_reason_snap = ""
                            if fill.side == OrderSide.SELL:
                                _sell_pos_snap = bot.engine.portfolio.positions.get(fill.symbol)
                                _owns_pending = self._fill_owns_pending(fill)
                                _exit_reason_snap = (bot._exit_reasons.get(fill.symbol, "")
                                                     if _owns_pending else "")
                                # batch_analyzer 경로 폴백: _pending_exit_reasons 확인
                                if not _exit_reason_snap and _owns_pending:
                                    _rm = getattr(bot.engine, 'risk_manager', None)
                                    _per = getattr(_rm, '_pending_exit_reasons', {}) if _rm else {}
                                    _exit_reason_snap = _per.pop(fill.symbol, "")
                                if not _owns_pending and isinstance(fill.reason, str):
                                    _exit_reason_snap = fill.reason.strip()

                            # ── BUY: 진입 위험 계측용 체결 누적 + 시그널 메타 스냅샷 ──
                            # 엔진 on_fill 이 주문 완결 시 _pending_signal_cache 를 비우므로 emit 전에 복사
                            _entry_lot = None
                            _order_done: Optional[bool] = None
                            if fill.side == OrderSide.BUY:
                                _entry_lot = self._capture_entry_fill(fill)
                                _order_done = (None if _open_ids is None else
                                               str(getattr(fill, 'order_id', '') or '') not in _open_ids)

                            self._pending_fill_handoffs[event.id] = {
                                'fill': fill, 'event': event, '_sell_pos_snap': _sell_pos_snap,
                                '_exit_reason_snap': _exit_reason_snap, '_entry_lot': _entry_lot,
                                '_order_done': _order_done,
                                '_exit_pending_generation': bot._exit_pending_timestamps.get(fill.symbol),
                            }
                            await bot.engine.emit(event)

                            await self._drain_fill_handoffs(wait=True)

                    # 미등록 종목 재시도 (이전 주기에서 포지션 미생성·등록 예외로 실패한 종목)
                    # 성공한 등록만 완료 처리, 실패 중에는 대기열 유지, 포지션이 사라진 종목만 정리
                    if _retry_syms and bot.exit_manager:
                        _retry_done = set()
                        for _retry_sym in _retry_syms:
                            _retry_pos = bot.engine.portfolio.positions.get(_retry_sym)
                            if _retry_pos:
                                self._pending_exit_registration_misses.pop(_retry_sym, None)
                                # 최초 sync 등록과 동일 조회점 (strategy → _sync → {}) — 리뷰 F6
                                _retry_params = self._resolve_registration_params(_retry_pos.strategy)
                                # 시그널 캐시에서 atr_pct hint 추출 (ATR-linked trailing용)
                                _retry_atr_hint: Optional[float] = None
                                try:
                                    _rm_r = getattr(bot.engine, 'risk_manager', None)
                                    _sig_cache_r = getattr(_rm_r, '_pending_signal_cache', {}) if _rm_r else {}
                                    _sig_meta_r = _sig_cache_r.get(_retry_sym, {})
                                    _atr_meta_r = _sig_meta_r.get("metadata", {}).get("atr_pct")
                                    if _atr_meta_r is not None and float(_atr_meta_r) > 0:
                                        _retry_atr_hint = float(_atr_meta_r)
                                except Exception:
                                    _retry_atr_hint = None
                                try:
                                    bot.exit_manager.register_position(
                                        _retry_pos,
                                        stop_loss_pct=_retry_params.get("stop_loss_pct"),
                                        trailing_stop_pct=_retry_params.get("trailing_stop_pct"),
                                        first_exit_pct=_retry_params.get("first_exit_pct"),
                                        second_exit_pct=_retry_params.get("second_exit_pct"),
                                        third_exit_pct=_retry_params.get("third_exit_pct"),
                                        first_exit_ratio=_retry_params.get("first_exit_ratio"),
                                        second_exit_ratio=_retry_params.get("second_exit_ratio"),
                                        third_exit_ratio=_retry_params.get("third_exit_ratio"),
                                        stale_high_days=_retry_params.get("stale_high_days"),
                                        is_core=_retry_params.get("is_core", False),
                                        max_holding_days=_retry_params.get("max_holding_days"),
                                        trailing_activate_pct=_retry_params.get("trailing_activate_pct"),
                                        atr_pct_hint=_retry_atr_hint,
                                    )
                                    _retry_done.add(_retry_sym)
                                    logger.info(f"[체결] {_retry_sym} ExitManager 재시도 등록 성공")
                                    # 등록이 늦어 미뤄둔 초기 위험 확정 (멱등 — 이미 확정분은 건너뜀).
                                    # 계측 예외가 재시도 처리·나머지 종목을 끊지 못하게 감싼다.
                                    try:
                                        for _lot_key, _lot in self._entry_lots_for(_retry_sym):
                                            _lot_done = (None if _open_ids is None else
                                                         _lot_key.split("|", 1)[0] not in _open_ids)
                                            self._confirm_entry_risk(_retry_sym, _lot, _retry_params, _lot_done)
                                            self._sync_journal_entry_risk(_retry_sym, _lot)
                                    except Exception as _ere:
                                        logger.warning(f"[위험계측] {_retry_sym} 진입 위험 확정 생략 (매매 영향 없음): {_ere}")
                                except Exception as _re:
                                    logger.warning(f"[체결] {_retry_sym} ExitManager 재시도 등록 실패: {_re}")
                            elif _retry_sym not in bot.engine.portfolio.positions:
                                # 포지션 부재가 3주기 연속이면 삭제된 것(수동 매도 등)으로 보고 정리 — 엔진 핸들러
                                # 지연으로 체결 후 포지션 생성이 한 주기를 넘길 수 있어 즉시 버리지 않는다 (2026-09-14 리뷰)
                                _miss = self._pending_exit_registration_misses.get(_retry_sym, 0) + 1
                                self._pending_exit_registration_misses[_retry_sym] = _miss
                                if _miss >= 3:
                                    _retry_done.add(_retry_sym)
                                    logger.info(f"[체결] {_retry_sym} 포지션 {_miss}주기 연속 부재 → ExitManager 등록 대기열 정리")
                        self._pending_exit_registrations -= _retry_done
                        for _done_sym in _retry_done:
                            self._pending_exit_registration_misses.pop(_done_sym, None)

                    # 완결·취소된 주문의 체결 누적 정리 (등록 재시도 대기분은 보관)
                    self._prune_entry_lots(_open_ids)

                    # 유휴(미체결 없음) 시 15초 — 5초 폴링이 개장 직후 원장 TR 트래픽의 대부분이라
                    # EGW00215 충돌을 키웠다 (2026-09-07). 포지션 변화는 30초 동기화가 커버한다.
                    check_interval = 2 if open_orders else 15
                    _hb.record_success("kr_fill_checker")

                    if _fill_check_errors > 0:
                        _fill_check_errors = 0

                except (aiohttp.ClientError, asyncio.TimeoutError) as e:
                    logger.warning(f"체결 확인 네트워크 오류: {e}")
                    _fill_check_errors += 1
                    _hb.record_failure("kr_fill_checker", str(e))
                    if _fill_check_errors >= 3:
                        if bot.broker:
                            await bot.broker._ensure_token()
                        await self._send_error_alert(
                            "ERROR",
                            f"체결 확인 연속 네트워크 오류 ({_fill_check_errors}회)",
                            str(e)
                        )
                        _fill_check_errors = 0
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    logger.warning(f"체결 확인 오류: {e}")
                    _fill_check_errors += 1
                    _hb.record_failure("kr_fill_checker", str(e))
                    if _fill_check_errors >= 5:
                        await self._send_error_alert(
                            "ERROR",
                            f"체결 확인 연속 오류 ({_fill_check_errors}회)",
                            str(e)
                        )
                        _fill_check_errors = 0

                finally:
                    if getattr(self, '_fill_handoff_active', False):
                        self._fill_handoff_active = False
                        self._fill_handoff_generation += 1

                await asyncio.sleep(check_interval)

        except asyncio.CancelledError:
            pass
        finally:
            await self._cancel_journal_resolvers()

    SYNC_INTERVAL_SEC = 30
    SYNC_INTERVAL_CLOSED_SEC = 300

    def _portfolio_sync_interval(self, closed: bool, prev_closed: bool,
                                 now: Optional[datetime] = None) -> float:
        """다음 동기화까지 대기 — 300초는 '연속 CLOSED' 이면서 KRX 주문 접수 시간대 밖일 때만.

        KRSession 은 08:50~09:00·15:20~15:40 도 CLOSED 로 보지만 그 구간엔 동시호가 체결
        (정규장 미체결 지정가 이월)이 있고 브로커 세션 맵은 지정가를 접수한다(kis_kr 15:20~15:30
        "closing"). 그래서 08:00~15:40(거래일)은 세션과 무관하게 30초를 유지하고, 300초는
        15:40 이후 CLOSED(NXT 20:00 종료 뒤)·08:00 이전·휴장일에만 쓴다. 거래일 장전에는
        08:00까지 남은 초로 장외 수면을 제한해 프리장 주문 접수 경계를 넘지 않는다.
        시각은 기존 KRSession과 같은 로컬 KST 기준이다(리뷰 2026-09-15).
        """
        now = now or datetime.now()
        hhmm = now.hour * 100 + now.minute
        trading_day = not is_kr_market_holiday(now.date())
        orderable = trading_day and 800 <= hhmm < 1540
        if closed and prev_closed and not orderable:
            if trading_day and hhmm < 800:
                orderable_start = now.replace(hour=8, minute=0, second=0, microsecond=0)
                return min(self.SYNC_INTERVAL_CLOSED_SEC, (orderable_start - now).total_seconds())
            return self.SYNC_INTERVAL_CLOSED_SEC
        return self.SYNC_INTERVAL_SEC

    async def run_portfolio_sync(self):
        """주기적 포트폴리오 동기화 루프 — 거래 가능 시간대 30초, 장외 CLOSED 300초.

        CLOSED 로 바뀐 직후 1회는 30초를 유지하고, 300초 적용 조건은 `_portfolio_sync_interval`
        참조. 장외 CLOSED 에서는 engine.is_trading_hours() 가 신호 주문을 차단하고 직접 호출
        경로(미체결 폴백)는 시장가라 브로커가 거부하므로 재정합할 신규 체결이 없다.
        15:30 동시호가 체결은 08:00~15:40 30초 유지 구간이라 기존과 같이 정합된다
        (2026-09-15 원장 한도 조사: 24시간 30초 주기가 야간·주말 8434R 1,440건/일을 만들던 낭비).
        """
        await asyncio.sleep(self.SYNC_INTERVAL_SEC)
        prev_closed = False
        while self.bot.running:
            try:
                await self._sync_portfolio()
            except Exception as e:
                logger.error(f"동기화 루프 오류: {e}")
                if self.bot.risk_manager and hasattr(self.bot.risk_manager, 'set_sync_status'):
                    self.bot.risk_manager.set_sync_status(False)
            try:
                closed = self._get_current_session() == MarketSession.CLOSED
            except Exception:
                closed = False  # 세션 판정 실패는 거래 가능으로 보고 30초 유지(보수적)
            await asyncio.sleep(self._portfolio_sync_interval(closed, prev_closed))
            prev_closed = closed

    async def run_screening(self):
        """주기적 종목 스크리닝 루프"""
        bot = self.bot
        _gate_trace = None
        try:
            # 초기 대기 (다른 컴포넌트 초기화 후)
            await asyncio.sleep(60)

            while bot.running:
                screened = []
                _entry_observer = getattr(bot, "_entry_price_observer", None)
                _entry_scan_id = None
                _ledger_scan_id = None   # V02 후보 전수 원장(기록 전용)
                _overnight_sentiment = None
                _overnight_volatility = None
                try:
                    _hb.record_attempt("kr_screener")
                    # 세션 확인
                    current_session = self._get_current_session()
                    if current_session == MarketSession.CLOSED:
                        _hb.record_idle("kr_screener", "장외 세션")
                        await asyncio.sleep(bot._screening_interval)
                        continue

                    logger.info(f"[스크리닝] 동적 종목 스캔 시작... (세션: {current_session.value})")

                    # US 오버나이트 시그널 조회
                    try:
                        _us_md = getattr(bot, 'us_market_data', None)
                        if _us_md:
                            _ov_signal = await _us_md.get_overnight_signal()
                            if _ov_signal:
                                _overnight_sentiment = _ov_signal.get("sentiment")
                                # 주요지수 변동률 중 최대값 (절대값)
                                _indices = _ov_signal.get("indices", {})
                                if _indices:
                                    _overnight_volatility = max(
                                        abs(info.get("change_pct", 0))
                                        for info in _indices.values()
                                    )
                                if _overnight_volatility is not None:
                                    logger.info(
                                        f"[스크리닝] US 오버나이트: {_overnight_sentiment}, "
                                        f"최대변동={_overnight_volatility:.1f}%"
                                    )
                                else:
                                    logger.info(f"[스크리닝] US 오버나이트: {_overnight_sentiment}")
                    except Exception as _ov_err:
                        logger.debug(f"[스크리닝] US 오버나이트 조회 실패 (무시): {_ov_err}")

                    # KOSPI200 야간선물 시세 조회 (US 지수보다 직접적인 선행지표)
                    try:
                        _kis_md = getattr(bot, 'kis_market_data', None)
                        if _kis_md is None:
                            _kis_md = getattr(bot, 'screener', None)
                            if _kis_md and hasattr(_kis_md, '_kis_md'):
                                _kis_md = _kis_md._kis_md
                        if _kis_md is None:
                            from src.data.providers.kis_market_data import get_kis_market_data
                            _kis_md = get_kis_market_data()

                        _ngt_quote = await _kis_md.get_night_futures_quote()
                        # 2026-08-08 P2-4: 야간(CM) 세션 결과만 오버나이트 신호로 사용.
                        # F(주간) 폴백은 정규장 중 당일 움직임이라 "밤사이 신호"가 아님.
                        if _ngt_quote and _ngt_quote.get("session") != "night":
                            logger.info(
                                f"[스크리닝] 야간선물 주간(F) 폴백 감지 — 오버나이트 신호 미적용"
                            )
                            _ngt_quote = None
                        if _ngt_quote:
                            _ngt_sentiment = _ngt_quote.get("sentiment")
                            _ngt_change = _ngt_quote.get("change_pct", 0)
                            # 야간선물이 US 지수보다 정확 → sentiment 덮어쓰기
                            if _ngt_sentiment and _ngt_sentiment != "neutral":
                                _overnight_sentiment = _ngt_sentiment
                                logger.info(
                                    f"[스크리닝] KOSPI200 야간선물: {_ngt_quote['price']:.2f} "
                                    f"({_ngt_change:+.2f}%) → 레짐={_ngt_sentiment}"
                                )
                            # 변동률 업데이트 (더 큰 값 사용)
                            _ngt_vol = abs(_ngt_change)
                            if _overnight_volatility is None or _ngt_vol > _overnight_volatility:
                                _overnight_volatility = _ngt_vol
                    except Exception as _ngt_err:
                        logger.debug(f"[스크리닝] KOSPI200 야간선물 조회 실패 (무시): {_ngt_err}")

                    # 통합 스크리닝 실행
                    screened = await bot.screener.screen_all(
                        theme_detector=bot.theme_detector,
                        overnight_sentiment=_overnight_sentiment,
                        overnight_volatility=_overnight_volatility,
                        # V02: 후보 원장이 켜져 있으면 점수 구성(원천별 가중 점수)을 후보에 붙인다 — 점수·순위는 그대로다
                        **({'capture_selection': True}
                           if getattr(_entry_observer, 'selection_capture_enabled', False) is True
                           or candidate_ledger.enabled() else {}),
                        **({'capture_selection_sources': True}
                           if getattr(_entry_observer, 'selection_sources_capture_enabled', False) is True else {}),
                        **({'capture_selection_modifiers': True}
                           if getattr(_entry_observer, 'selection_modifiers_capture_enabled', False) is True else {}),
                        **({'capture_selection_supply_policy': True}
                           if getattr(_entry_observer, 'selection_supply_policy_capture_enabled', False) is True else {}),
                    )
                    # 반환 후보 전체를 포트폴리오/진입 게이트 전에 복사한다. 기본 관측기는 없다.
                    _entry_scan_id = capture_scan(_entry_observer, screened, current_session.value)
                    # V02: 반환 후보 전체를 현금·레짐·점수 게이트 전에 원장 대기열에 넣는다(파일 I/O·대기 없음, 실패해도 흐름 유지)
                    _ledger_scan_id = candidate_ledger.record_scan(screened, current_session.value)
                    _gate_trace = begin_gate_trace(_entry_observer, _entry_scan_id, screened)
                    observe_screen_candidates(getattr(bot, "ws_feed", None), _entry_observer,
                                              _entry_scan_id, screened)

                    # 점수 맵 생성
                    scores = {s.symbol: s.score for s in screened}

                    new_symbols = []
                    async with bot._watch_symbols_lock:
                        for stock in screened:
                            if stock.score >= 70 and stock.symbol not in bot._watch_symbols:
                                new_symbols.append(stock.symbol)
                                bot._watch_symbols.append(stock.symbol)
                                logger.info(
                                    f"  [NEW] {stock.symbol} {stock.name}: "
                                    f"점수={stock.score:.0f}, {', '.join(stock.reasons[:2])}"
                                )

                    if new_symbols:
                        logger.info(
                            f"[스크리닝] {len(new_symbols)}개 발굴 (복기용, 장중 WS/REST 구독 제외)"
                        )

                    # 스크리닝 결과 로그 기록
                    if screened:
                        trading_logger.log_screening(
                            source=f"periodic_{current_session.value}",
                            total_stocks=len(screened),
                            top_stocks=[{
                                "symbol": s.symbol,
                                "name": s.name,
                                "score": s.score,
                                "price": s.price,
                                "change_pct": s.change_pct,
                                "reasons": s.reasons,
                            } for s in screened[:20]]
                        )

                    logger.info(f"[스크리닝] 완료 - 총 {len(screened)}개 후보, 신규 {len(new_symbols)}개")

                    # REST 피드용 캐시
                    bot._last_screened = screened
                    # 스크리닝 시각 — 팀 심의가 지표 신선도를 판단하는 데 쓴다
                    bot._last_screened_at = datetime.now()
                    _hb.record_success("kr_screener")
                    observer = getattr(bot, "_toss_shadow_supervisor", None)
                    if observer is not None:
                        try:
                            observer.publish_candidates(screened)
                        except Exception:
                            # Observation failure must not reclassify screening.
                            logger.warning("[Toss shadow] 후보 snapshot 복사 실패")

                except Exception as e:
                    logger.warning(f"스크리닝 오류: {e}", exc_info=True)
                    screened = []
                    _hb.record_failure("kr_screener", str(e))

                # === 장중 자동 시그널 발행 (스크리닝과 별도 예외 처리) ===
                _enabled = set()
                if hasattr(bot, 'strategy_manager') and bot.strategy_manager:
                    _enabled = set(bot.strategy_manager.enabled_strategies)
                elif hasattr(bot, 'engine') and bot.engine and hasattr(bot.engine, 'strategy_manager'):
                    _enabled = set(bot.engine.strategy_manager.enabled_strategies)
                _screening_allowed = bool(_enabled)
                _idx_change = None   # 아래 레짐 블록에서 가중 등락률로 채움 (2026-08-04 P1)

                # Copy each actually reached result; observer return values never control trading.
                _entry_allowed = bool(screened)
                if _entry_allowed:
                    _entry_allowed = _screening_allowed
                    safe_trace_call(_gate_trace, "check", "enabled", _entry_allowed)
                if _entry_allowed:
                    _entry_allowed = current_session == MarketSession.REGULAR
                    safe_trace_call(_gate_trace, "check", "session", _entry_allowed,
                                    value=current_session.value, threshold=MarketSession.REGULAR.value)
                if _entry_allowed:
                    _entry_allowed = bool(bot.engine)
                    safe_trace_call(_gate_trace, "check", "engine", _entry_allowed)
                if _entry_allowed:
                    _entry_allowed = bool(bot.broker)
                    safe_trace_call(_gate_trace, "check", "broker", _entry_allowed)
                if _entry_allowed:
                    _entry_time = datetime.now().strftime("%H:%M")
                    _entry_allowed = "09:15" <= _entry_time <= "15:00"
                    safe_trace_call(_gate_trace, "check", "entry_time", _entry_allowed,
                                    value=_entry_time, threshold="09:15..15:00")
                if _entry_allowed:
                    try:
                        # === 마켓 레짐 필터 (약세장 진입 차단) — KOSPI+KOSDAQ 종합 판단 ===
                        _market_regime_ok = True
                        _regime_observed = True
                        _kospi_chg = 0.0
                        _kosdaq_chg = 0.0
                        _weighted_chg = 0.0
                        _regime_block_reason = ""
                        _kospi_q = _kosdaq_q = None   # 조회 전 예외에도 아래 근거 검사·원장 기록이 같은 '미관측'을 본다
                        try:
                            # KODEX200/KOSDAQ150 시세로 판정 (병렬). 2026-09-28: 예전 'RiskManager 캐시 우선' 분기는 캐시가
                            # 없는 engine.risk_manager 를 읽어 한 번도 동작하지 않았다. 그 캐시(bot.risk_manager)는 한쪽
                            # 지수 조회 실패도 0% 로 채워 차단을 놓칠 수 있어 되살리지 않고 지웠다 — 실제 동작은 그대로.
                            _kospi_q, _kosdaq_q = await asyncio.gather(
                                bot.broker.get_quote("069500"),  # KODEX 200 (KOSPI)
                                bot.broker.get_quote("229200"),  # KODEX KOSDAQ150
                                return_exceptions=True,
                            )
                            _regime_observed = isinstance(_kospi_q, dict) and isinstance(_kosdaq_q, dict)
                            _kospi_chg = _kospi_q.get("change_pct", 0.0) if isinstance(_kospi_q, dict) else 0.0
                            _kosdaq_chg = _kosdaq_q.get("change_pct", 0.0) if isinstance(_kosdaq_q, dict) else 0.0

                            # 가중 평균: KOSPI 60% + KOSDAQ 40%
                            _weighted_chg = _kospi_chg * 0.6 + _kosdaq_chg * 0.4
                            # 주의구간(-0.5~-1.0%) 점수 상향 판정용 (2026-08-04 P1 —
                            # 미대입으로 "85점 컷 강화"가 데드코드였다)
                            _idx_change = _weighted_chg

                            # 차단 조건: 가중 평균 ≤ -1.0% 또는 어느 한쪽 ≤ -2.5%
                            if _weighted_chg <= -1.0 or _kospi_chg <= -2.5 or _kosdaq_chg <= -2.5:
                                _market_regime_ok = False
                                _regime_block_reason = (
                                    f"약세장 진입 차단: KOSPI {_kospi_chg:+.1f}% / "
                                    f"KOSDAQ {_kosdaq_chg:+.1f}% (가중 {_weighted_chg:+.1f}%)"
                                )
                                logger.info(f"[스크리닝] 마켓 레짐 필터: {_regime_block_reason}")
                            elif _weighted_chg <= -0.5:
                                logger.info(
                                    f"[스크리닝] 마켓 레짐 주의: KOSPI {_kospi_chg:+.1f}% / "
                                    f"KOSDAQ {_kosdaq_chg:+.1f}% (가중 {_weighted_chg:+.1f}%) → "
                                    f"보수적 진입 (점수 85+ 만)"
                                )
                        except Exception as _mre:
                            _regime_observed = False
                            logger.debug(f"[스크리닝] 마켓 레짐 조회 실패 (무시): {_mre}")

                        # Evidence validation runs after policy evaluation and cannot alter its fallback.
                        _regime_value = None
                        try:
                            _regime_observed = _regime_observed and all(
                                isinstance(_q, dict) and type(_q.get("change_pct")) in (int, float)
                                and math.isfinite(_q["change_pct"])
                                for _q in (_kospi_q, _kosdaq_q)
                            )
                            if all(type(_v) in (int, float) and math.isfinite(_v)
                                   for _v in (_kospi_chg, _kosdaq_chg, _weighted_chg)):
                                _regime_value = (f"kospi={_kospi_chg!r};kosdaq={_kosdaq_chg!r};"
                                                 f"weighted={_weighted_chg!r}")
                        except Exception:
                            _regime_observed = False
                        if _regime_observed or not _market_regime_ok:
                            safe_trace_call(_gate_trace, "check", "regime", _market_regime_ok,
                                            value=_regime_value, threshold="weighted<=-1.0 or either_index<=-2.5",
                                            reason=("weighted_or_index_floor" if _regime_observed
                                                    else "partial_quote_index_floor"))
                        else:
                            safe_trace_call(_gate_trace, "note", "regime", "unknown",
                                            value=_regime_value, reason="quote_error_fallback")
                        # 원장에는 관측된 등락률만 남긴다 — 조회 실패 시 정책이 쓰는 0.0 대체값은 적지 않는다(null)
                        candidate_ledger.record_regime(_ledger_scan_id, _market_regime_ok, _kospi_q, _kosdaq_q)
                        if not _market_regime_ok:
                            # G1_regime: 약세장 차단 → 상위 후보 기록
                            _top_cands = sorted(
                                [s for s in screened if s.score >= 70],
                                key=lambda x: x.score, reverse=True
                            )[:5]
                            for _bc in _top_cands:
                                asyncio.create_task(_SigLog.get().log(
                                    symbol=_bc.symbol,
                                    name=getattr(_bc, "name", ""),
                                    strategy="intraday_screening",
                                    score=float(_bc.score),
                                    side="buy",
                                    event_type="blocked",
                                    block_gate="G1_regime",
                                    block_reason=_regime_block_reason or f"약세장 진입 차단: 가중 {_weighted_chg:+.1f}%",
                                    market_regime="bear",
                                    sector=getattr(_bc, "sector", ""),
                                    metadata={
                                        "kospi_chg": _kospi_chg,
                                        "kosdaq_chg": _kosdaq_chg,
                                        "weighted_chg": _weighted_chg,
                                    },
                                ))
                        else:
                            # 만료된 쿨다운 정리 (30분) + 크기 방어
                            now = datetime.now()
                            expired = [s for s, t in bot._screening_signal_cooldown.items()
                                       if (now - t).total_seconds() > 1800]
                            for s in expired:
                                del bot._screening_signal_cooldown[s]
                            # 크기 방어: 500 초과 시 가장 오래된 항목부터 정리
                            if len(bot._screening_signal_cooldown) > 500:
                                sorted_items = sorted(bot._screening_signal_cooldown.items(), key=lambda x: x[1])
                                bot._screening_signal_cooldown = dict(sorted_items[-300:])
                                logger.warning(f"[스크리닝] 쿨다운 dict 크기 방어: 500 초과 → 300건으로 축소")

                            # 기보유 + pending + 당일 손절 종목
                            held = set(bot.engine.portfolio.positions.keys())
                            rm = bot.engine.risk_manager
                            pending = set(rm._pending_orders) if rm else set()
                            # 당일 손절 목록은 bot.risk_manager 소유 (2026-08-04 P0 —
                            # engine.risk_manager 쪽 동명 set은 항상 비어 있던 오참조)
                            stopped_today = (set(bot.risk_manager._stop_loss_today)
                                             if bot.risk_manager else set())
                            exclude = held | pending | stopped_today

                            # 가용 현금 확인
                            available_cash = float(bot.engine.get_available_cash())
                            min_pos_value = bot.engine.config.risk.min_position_value

                            logger.info(
                                f"[스크리닝] 자동진입 체크: 가용현금={available_cash:,.0f} "
                                f"(보유={len(held)}, pending={len(pending - held)}, 손절차단={len(stopped_today)}), "
                                f"75+후보={sum(1 for s in screened if s.score >= 75)}, "
                                f"제외={len(exclude)}, 쿨다운={len(bot._screening_signal_cooldown)}"
                            )

                            _cash_ok = available_cash >= min_pos_value
                            candidate_ledger.record_gate(_ledger_scan_id, gate="cash", ok=_cash_ok)   # 금액은 남기지 않는다
                            safe_trace_call(_gate_trace, "check", "cash", _cash_ok,
                                            value=available_cash, threshold=min_pos_value)
                            if _cash_ok:
                                # 시간대별 등락률 상한 (과열 방지)
                                hour_min = now.strftime("%H:%M")
                                if hour_min < "10:00":
                                    overheating_cap = 12.0
                                elif hour_min >= "13:30":
                                    overheating_cap = 10.0
                                else:
                                    overheating_cap = 15.0

                                max_daily_entries = 2
                                _min_score = 85 if (_idx_change is not None and -1.0 < _idx_change <= -0.5) else 75

                                # US 오버나이트 변동성 기반 동적 조정
                                if _overnight_sentiment == "bearish":
                                    _min_score = max(_min_score, 85)
                                    max_daily_entries = 1
                                    logger.debug(
                                        f"[스크리닝] US 약세장 → 최소점수={_min_score}, "
                                        f"일일진입={max_daily_entries}회"
                                    )
                                if _overnight_volatility is not None and _overnight_volatility >= 2.0:
                                    # 고변동성: 진입 기준 추가 상향
                                    _vol_boost = 5 if _overnight_volatility >= 3.0 else 3
                                    _min_score = min(_min_score + _vol_boost, 95)
                                    logger.debug(
                                        f"[스크리닝] US 고변동({_overnight_volatility:.1f}%) "
                                        f"→ 최소점수 +{_vol_boost} = {_min_score}"
                                    )
                                # 시간대별 등락률 상한 (장초반 추격 방지)
                                _max_rt_change = 10.0 if now.hour >= 11 else 7.0 if now.hour >= 10 else 5.0
                                candidates = []
                                for s in screened:
                                    _score_ok = s.score >= _min_score
                                    safe_trace_call(_gate_trace, "check", "score", _score_ok,
                                                    symbol=s.symbol, value=s.score, threshold=_min_score)
                                    if not _score_ok:
                                        continue
                                    _excluded_ok = s.symbol not in exclude
                                    safe_trace_call(_gate_trace, "check", "excluded", _excluded_ok, symbol=s.symbol)
                                    if not _excluded_ok:
                                        continue
                                    _cooldown_ok = s.symbol not in bot._screening_signal_cooldown
                                    safe_trace_call(_gate_trace, "check", "cooldown", _cooldown_ok, symbol=s.symbol)
                                    if not _cooldown_ok:
                                        continue
                                    _daily_count = bot._daily_entry_count.get(s.symbol, 0)
                                    _count_ok = _daily_count < max_daily_entries
                                    safe_trace_call(_gate_trace, "check", "daily_count", _count_ok,
                                                    symbol=s.symbol, value=_daily_count, threshold=max_daily_entries)
                                    if not _count_ok:
                                        continue
                                    _change_ok = s.change_pct <= _max_rt_change
                                    safe_trace_call(_gate_trace, "check", "scan_change", _change_ok,
                                                    symbol=s.symbol, value=s.change_pct, threshold=_max_rt_change)
                                    if not _change_ok:
                                        continue
                                    candidates.append(s)
                                # V02: 후보 필터(점수 하한·제외·쿨다운·일일 횟수·등락 상한)를 모두 통과한 종목과 그 스캔의 기준값
                                candidate_ledger.record_gate(
                                    _ledger_scan_id, gate="entry_filter", min_score=_min_score,
                                    max_change=_max_rt_change, eligible=[c.symbol for c in candidates])

                                # 장중 전략 사전 체크
                                # momentum_breakout/theme_chasing/gap_and_go 우선,
                                # 비활성 시 sepa_trend 허용 (rsi2_reversal만 단독 활성인 경우 스킵)
                                _strategy_ok = True
                                _strategy_candidates = candidates
                                _strategy_type = StrategyType.SEPA_TREND  # 기본값
                                _sched_cfg = bot.config.get("kr", "strategies", "momentum_breakout") or {}
                                _momentum_start = _sched_cfg.get("trading_start_time", "09:15")
                                if "momentum_breakout" in _enabled and hour_min >= _momentum_start:
                                    _strategy_type = StrategyType.MOMENTUM_BREAKOUT
                                elif "theme_chasing" in _enabled:
                                    _strategy_type = StrategyType.THEME_CHASING
                                elif "gap_and_go" in _enabled:
                                    _strategy_type = StrategyType.GAP_AND_GO
                                elif "sepa_trend" in _enabled:
                                    # sepa_trend 활성이면 장중 자동진입 허용
                                    _strategy_type = StrategyType.SEPA_TREND
                                elif "momentum_breakout" in _enabled and hour_min < _momentum_start:
                                    logger.debug(f"[스크리닝] 모멘텀 시작시간({_momentum_start}) 전 → 자동진입 스킵")
                                    _strategy_ok = False
                                    candidates = []
                                else:
                                    logger.debug("[스크리닝] 장중 전략 미활성 → 자동진입 스킵")
                                    _strategy_ok = False
                                    candidates = []

                                for _candidate in _strategy_candidates:
                                    safe_trace_call(_gate_trace, "check", "strategy", _strategy_ok,
                                                    symbol=_candidate.symbol, value=_strategy_type.value,
                                                    threshold=_momentum_start,
                                                    reason="selected" if _strategy_ok else "strategy_unavailable")
                                signals_emitted = 0
                                # RSI2 장중 진입은 run_screening에서 ScreenedStock 데이터로는
                                # RSI(2) 계산 불가 → 08:20 + 12:30 배치 스캔(SwingScreener)으로만 처리
                                # (ScreenedStock은 RSI-14만 있고 indicators 속성 없음)

                                # 2026-04-23 추가: 수급 캐시 로드 (cross_validator R2 활성화용)
                                # supply_demand_YYYYMMDD.json: {symbol: {foreign_net_buy, inst_net_buy}}
                                _supply_cache: Dict[str, Dict[str, int]] = {}
                                try:
                                    _sd_path = (
                                        Path.home() / ".cache" / "ai_trader" /
                                        f"supply_demand_{datetime.now().strftime('%Y%m%d')}.json"
                                    )
                                    if _sd_path.exists():
                                        _supply_cache = json.loads(_sd_path.read_text())
                                except Exception as _sd_err:
                                    logger.debug(f"[스크리닝] 수급 캐시 로드 실패: {_sd_err}")

                                # 2026-04-25 추가: 외국인 5일 누적 매수 상위 섹터 계산
                                # supply_daily_YYYYMMDD.json (foreign/inst 합산 ×5일) → 섹터 집계 → top 3
                                # cross_validator R5-2가 metadata["foreign_top_sectors"] 참조하여 +5점 overlay
                                _foreign_top_sectors: list = []
                                try:
                                    _cache_dir = Path.home() / ".cache" / "ai_trader"
                                    _today = datetime.now().date()
                                    _sym_5d_foreign: Dict[str, int] = {}
                                    for _i in range(5):
                                        _d = _today - timedelta(days=_i)
                                        _f = _cache_dir / f"supply_daily_{_d.strftime('%Y%m%d')}.json"
                                        if _f.exists():
                                            _data = json.loads(_f.read_text())
                                            for _sym, _v in _data.items():
                                                _sym_5d_foreign[_sym] = (
                                                    _sym_5d_foreign.get(_sym, 0) + int(_v.get("foreign", 0))
                                                )
                                    # 양수만 (순매수) + 섹터 집계
                                    _sector_score: Dict[str, int] = {}
                                    for _sym, _net in _sym_5d_foreign.items():
                                        if _net <= 0:
                                            continue
                                        _sec = None
                                        if hasattr(bot, '_get_sector'):
                                            try:
                                                _sec = await bot._get_sector(_sym)
                                            except Exception:
                                                _sec = None
                                        if not _sec:
                                            continue
                                        _sector_score[_sec] = _sector_score.get(_sec, 0) + _net
                                    # top 3 섹터
                                    _foreign_top_sectors = [
                                        s for s, _ in sorted(
                                            _sector_score.items(), key=lambda x: x[1], reverse=True
                                        )[:3]
                                    ]
                                    if _foreign_top_sectors:
                                        logger.info(
                                            f"[스크리닝] 외국인 5일 매수 상위 섹터 (overlay +5): "
                                            f"{_foreign_top_sectors}"
                                        )
                                except Exception as _fts_err:
                                    logger.debug(f"[스크리닝] foreign_top_sectors 계산 실패: {_fts_err}")

                                for _candidate_index, _candidate in enumerate(candidates):
                                    if _candidate_index < 8:
                                        safe_trace_call(_gate_trace, "check", "batch_limit", True,
                                                        symbol=_candidate.symbol, value=_candidate_index, threshold=8)
                                    else:
                                        safe_trace_call(_gate_trace, "stop", _candidate.symbol, "batch_limit",
                                                        stage="batch_limit")
                                for _candidate_index, stock in enumerate(candidates[:8]):
                                    _signal_limit_reached = signals_emitted >= 5
                                    if _signal_limit_reached:
                                        for _remaining in candidates[_candidate_index:8]:
                                            safe_trace_call(_gate_trace, "stop", _remaining.symbol, "signal_limit",
                                                            stage="signal_limit")
                                        break
                                    safe_trace_call(_gate_trace, "check", "signal_limit", True,
                                                    symbol=stock.symbol, value=signals_emitted, threshold=5)

                                    # 섹터 사전 체크
                                    _sector = None
                                    _sector_observed = True
                                    if hasattr(bot, '_get_sector'):
                                        try:
                                            _sector = await bot._get_sector(stock.symbol)
                                        except Exception:
                                            _sector_observed = False
                                    if _sector:
                                        max_per_sector = bot.engine.config.risk.max_positions_per_sector
                                        if max_per_sector > 0:
                                            same_sector = sum(1 for p in bot.engine.portfolio.positions.values()
                                                             if p.sector == _sector)
                                            _sector_blocked = same_sector >= max_per_sector
                                            safe_trace_call(_gate_trace, "check", "sector", not _sector_blocked,
                                                            symbol=stock.symbol, value=same_sector, threshold=max_per_sector)
                                            if _sector_blocked:
                                                logger.debug(
                                                    f"[스크리닝] {stock.symbol} 탈락: 섹터 한도 "
                                                    f"({_sector}: {same_sector}/{max_per_sector})"
                                                )
                                                continue

                                        else:
                                            safe_trace_call(_gate_trace, "note", "sector", "not_applicable",
                                                            symbol=stock.symbol, reason="limit_disabled")
                                    else:
                                        safe_trace_call(_gate_trace, "note", "sector",
                                                        "not_applicable" if _sector_observed else "unknown",
                                                        symbol=stock.symbol, reason="sector_unavailable")

                                    # 실시간 가격 검증
                                    try:
                                        _entry_quote_requested_at = (datetime.now(timezone.utc).isoformat()
                                                                     if _entry_observer is not None else None)
                                        quote = await bot.broker.get_quote(stock.symbol)
                                    except Exception as e:
                                        safe_trace_call(_gate_trace, "note", "quote_fetch", "unknown",
                                                        symbol=stock.symbol, reason="quote_error")
                                        safe_trace_call(_gate_trace, "stop", stock.symbol, "quote_error", outcome="unknown")
                                        logger.debug(f"[스크리닝] {stock.symbol} 호가 조회 실패: {e}")
                                        continue
                                    safe_trace_call(_gate_trace, "check", "quote_fetch", True, symbol=stock.symbol)
                                    capture_rest_quote(_entry_observer, _entry_scan_id, stock.symbol, quote,
                                                       requested_at=_entry_quote_requested_at)
                                    _gate_blocked = not quote
                                    _quote_price = None
                                    if not _gate_blocked:
                                        _quote_price = quote.get("price", 0)
                                        _gate_blocked = _quote_price <= 0
                                    safe_trace_call(_gate_trace, "check", "quote_price", not _gate_blocked,
                                                    symbol=stock.symbol, value=_quote_price, threshold=0)
                                    if _gate_blocked:
                                        continue

                                    rt_price = quote["price"]
                                    rt_change = quote.get("change_pct", 0)
                                    rt_open = quote.get("open", 0)
                                    rt_volume = quote.get("volume", 0)

                                    # 검증 조건
                                    _gate_blocked = rt_change < 1.0
                                    safe_trace_call(_gate_trace, "check", "rt_min_change", not _gate_blocked,
                                                    symbol=stock.symbol, value=rt_change, threshold=1.0)
                                    if _gate_blocked:
                                        logger.debug(f"[스크리닝] {stock.symbol} 탈락: 등락률 {rt_change:+.1f}% < 1%")
                                        continue
                                    _gate_blocked = rt_change > overheating_cap
                                    safe_trace_call(_gate_trace, "check", "rt_max_change", not _gate_blocked,
                                                    symbol=stock.symbol, value=rt_change, threshold=overheating_cap)
                                    if _gate_blocked:
                                        logger.debug(f"[스크리닝] {stock.symbol} 탈락: 과열 {rt_change:+.1f}% > {overheating_cap}%")
                                        continue
                                    _open_available = rt_open > 0
                                    _gate_blocked = _open_available and rt_price < rt_open
                                    if _open_available:
                                        safe_trace_call(_gate_trace, "check", "open_price", not _gate_blocked,
                                                        symbol=stock.symbol, value=rt_price, threshold=rt_open)
                                    else:
                                        safe_trace_call(_gate_trace, "note", "open_price", "not_applicable",
                                                        symbol=stock.symbol, reason="open_unavailable")
                                    if _gate_blocked:
                                        logger.debug(f"[스크리닝] {stock.symbol} 탈락: 현재가 {rt_price:,.0f} < 시가 {rt_open:,.0f}")
                                        continue
                                    _gate_blocked = rt_volume <= 0
                                    safe_trace_call(_gate_trace, "check", "volume", not _gate_blocked,
                                                    symbol=stock.symbol, value=rt_volume, threshold=0)
                                    if _gate_blocked:
                                        logger.debug(f"[스크리닝] {stock.symbol} 탈락: 거래량 0")
                                        continue

                                    # 전략 핵심 필터
                                    if _strategy_type == StrategyType.MOMENTUM_BREAKOUT:
                                        # 1) vol_ratio 체크
                                        _vol_ratio = 0.0
                                        _vol_match = None
                                        for reason in stock.reasons:
                                            _vol_match = re.search(r"거래량\s*([\d.]+)배", reason)
                                            if _vol_match:
                                                _vol_ratio = float(_vol_match.group(1))
                                                break
                                        if _vol_ratio == 0.0 and stock.volume_ratio > 0:
                                            _vol_ratio = stock.volume_ratio
                                        _has_supply = any(
                                            ("기관" in r or "외국인" in r) and "매도" not in r
                                            for r in stock.reasons
                                        )
                                        _vol_threshold = 1.5 if _has_supply else 2.5
                                        _volume_missing = _vol_ratio <= 0
                                        if _volume_missing:
                                            safe_trace_call(_gate_trace, "check", "momentum_volume", False,
                                                            symbol=stock.symbol, value=_vol_ratio, threshold=0,
                                                            reason="ratio_unavailable")
                                            logger.debug(f"[스크리닝] {stock.symbol} 탈락: 거래량 비율 미확인")
                                            continue
                                        _gate_blocked = _vol_ratio < _vol_threshold
                                        safe_trace_call(_gate_trace, "check", "momentum_volume", not _gate_blocked,
                                                        symbol=stock.symbol, value=_vol_ratio, threshold=_vol_threshold)
                                        if _gate_blocked:
                                            logger.debug(
                                                f"[스크리닝] {stock.symbol} 탈락: 거래량 부족 "
                                                f"({_vol_ratio:.1f}배 < {_vol_threshold}배, 수급={'있음' if _has_supply else '없음'})"
                                            )
                                            continue

                                        # 2) MA20 모멘텀 체크
                                        _has_momentum = False
                                        _ma_match = re.search(r"MA20[+]?([\d.]+)%", " ".join(stock.reasons))
                                        if _ma_match:
                                            if float(_ma_match.group(1)) >= 2.0:
                                                _has_momentum = True
                                        _gate_blocked = not _has_momentum and rt_change < 3.0
                                        safe_trace_call(_gate_trace, "check", "momentum_strength", not _gate_blocked,
                                                        symbol=stock.symbol, value=rt_change, threshold=3.0,
                                                        reason="ma20_evidence" if _has_momentum else "rt_change_fallback")
                                        if _gate_blocked:
                                            logger.debug(f"[스크리닝] {stock.symbol} 탈락: 모멘텀 부족 (등락률 {rt_change:+.1f}%)")
                                            continue

                                        # 3) 과열 RSI 체크
                                        _rsi_blocked = False
                                        _rsi_match = re.search(r"RSI[:\s]*([\d.]+)", " ".join(stock.reasons))
                                        if _rsi_match:
                                            _rsi_val = float(_rsi_match.group(1))
                                            if _rsi_val > 75:
                                                _rsi_blocked = True
                                        if _rsi_match:
                                            safe_trace_call(_gate_trace, "check", "rsi", not _rsi_blocked,
                                                            symbol=stock.symbol, value=_rsi_val, threshold=75)
                                        else:
                                            safe_trace_call(_gate_trace, "note", "rsi", "not_applicable",
                                                            symbol=stock.symbol, reason="rsi_unavailable")
                                        if _rsi_blocked:
                                            logger.debug(f"[스크리닝] {stock.symbol} 탈락: RSI 과열 (> 75)")
                                            continue

                                        # 4) 장초반 수급 필터
                                        if now.hour < 11 and not _has_supply:
                                            _gate_blocked = stock.score < 85
                                            safe_trace_call(_gate_trace, "check", "early_supply", not _gate_blocked,
                                                            symbol=stock.symbol, value=stock.score, threshold=85)
                                            if _gate_blocked:
                                                logger.debug(
                                                    f"[스크리닝] {stock.symbol} 탈락: 장초반 수급부재 "
                                                    f"(점수 {stock.score:.0f} < 85)"
                                                )
                                                continue

                                        else:
                                            safe_trace_call(_gate_trace, "note", "early_supply", "not_applicable",
                                                            symbol=stock.symbol, reason="time_or_supply_exempt")
                                    else:
                                        for _stage in ("momentum_volume", "momentum_strength", "rsi", "early_supply"):
                                            safe_trace_call(_gate_trace, "note", _stage, "not_applicable",
                                                            symbol=stock.symbol, reason="other_strategy")

                                    # === 뉴스/공시 검증 ===
                                    _confidence_adj = 0.0
                                    _news_checked = False
                                    if bot._stock_validator:
                                        try:
                                            validation = await bot._stock_validator.validate(
                                                symbol=stock.symbol,
                                                stock_name=stock.name,
                                            )
                                            _gate_blocked = not validation.approved
                                            _news_checked = True
                                            safe_trace_call(_gate_trace, "check", "news", not _gate_blocked,
                                                            symbol=stock.symbol, value=None, threshold=None)
                                            if _gate_blocked:
                                                logger.info(
                                                    f"[스크리닝] {stock.symbol} {stock.name} 탈락: "
                                                    f"{validation.block_reason}"
                                                )
                                                continue
                                            _confidence_adj = validation.confidence_adjustment
                                        except Exception as e:
                                            if not _news_checked:
                                                safe_trace_call(_gate_trace, "note", "news", "unknown",
                                                                symbol=stock.symbol, reason="validation_error_fallback")
                                            logger.debug(f"[스크리닝] {stock.symbol} 검증 오류 (무시): {e}")
                                    else:
                                        safe_trace_call(_gate_trace, "note", "news", "not_applicable",
                                                        symbol=stock.symbol, reason="validator_disabled")

                                    # ATR 기반 stop/target 계산 (stock.atr_pct 직접 접근, reason 파싱 폴백)
                                    _atr_input = stock.atr_pct
                                    atr_pct = _atr_input if _atr_input is not None else 4.0
                                    _atr_reason = "screened_atr" if _atr_input is not None else "default_fallback"
                                    if atr_pct <= 0:
                                        # atr_pct=0 폴백: reason에서 재시도
                                        for reason in stock.reasons:
                                            if "ATR:" in reason:
                                                try:
                                                    atr_pct = float(reason.split("ATR:")[1].replace("%)", "").strip())
                                                    _atr_reason = "reason_fallback"
                                                except Exception:
                                                    pass
                                        if atr_pct <= 0:
                                            atr_pct = 4.0
                                            _atr_reason = "default_fallback"

                                    # ATR > 10% 초고변동 종목 제외
                                    _gate_blocked = atr_pct > 10.0
                                    safe_trace_call(_gate_trace, "check", "atr", not _gate_blocked,
                                                    symbol=stock.symbol, value=atr_pct, threshold=10.0,
                                                    reason=_atr_reason)
                                    if _gate_blocked:
                                        logger.info(f"[스크리닝] {stock.symbol} 탈락: ATR 초과 ({atr_pct:.1f}% > 10%)")
                                        continue

                                    stop_pct = min(max(atr_pct * 1.5, 2.0), 8.0)
                                    target_pct = min(max(stop_pct * 2.0, 4.0), 15.0)

                                    # R/R 비율 검증 (장중 자동진입도 기대수익 체크)
                                    _rr = target_pct / stop_pct if stop_pct > 0 else 0
                                    _gate_blocked = _rr < 1.5
                                    safe_trace_call(_gate_trace, "check", "risk_reward", not _gate_blocked,
                                                    symbol=stock.symbol, value=_rr, threshold=1.5)
                                    if _gate_blocked:
                                        logger.debug(f"[스크리닝] {stock.symbol} 탈락: R/R 부족 ({_rr:.1f} < 1.5)")
                                        continue

                                    # 고점 확장 후 눌림 없이 매수 방지
                                    # 당일 등락률이 높은데 ATR 대비 이미 많이 올랐으면 추격
                                    if rt_change > 0 and atr_pct > 0:
                                        _surge_ratio = rt_change / atr_pct
                                        _gate_blocked = _surge_ratio > 1.2
                                        safe_trace_call(_gate_trace, "check", "chase", not _gate_blocked,
                                                        symbol=stock.symbol, value=_surge_ratio, threshold=1.2)
                                        if _gate_blocked:
                                            logger.info(
                                                f"[스크리닝] {stock.symbol} 탈락: 고점 추격 "
                                                f"(등락 {rt_change:+.1f}% / ATR {atr_pct:.1f}% = {_surge_ratio:.1f}x)"
                                            )
                                            continue

                                    else:
                                        safe_trace_call(_gate_trace, "note", "chase", "not_applicable",
                                                        symbol=stock.symbol, reason="nonpositive_change_or_atr")

                                    stop_price = rt_price * (1 - stop_pct / 100)
                                    target_price = rt_price * (1 + target_pct / 100)

                                    # 오버나이트 변동성 기반 포지션 배율
                                    _pos_mult = 1.0
                                    if _overnight_volatility is not None and _overnight_volatility >= 2.0:
                                        # 변동성 2%~3% → 0.7배, 3%+ → 0.5배
                                        _pos_mult = 0.5 if _overnight_volatility >= 3.0 else 0.7
                                    if _overnight_sentiment == "bearish":
                                        _pos_mult = min(_pos_mult, 0.7)

                                    # ATR 기반 포지션 사이징 (고변동 → 비중 축소)
                                    # 장중 시그널: 오버나이트 변동성과 ATR 중 더 보수적인 값 적용
                                    _atr_mult = atr_position_multiplier(atr_pct)
                                    _pos_mult = max(0.4, min(_pos_mult, _atr_mult))

                                    signal = Signal(
                                        symbol=stock.symbol,
                                        side=OrderSide.BUY,
                                        strength=SignalStrength.STRONG,
                                        strategy=_strategy_type,
                                        price=Decimal(str(rt_price)),
                                        target_price=Decimal(str(target_price)),
                                        stop_price=Decimal(str(stop_price)),
                                        score=stock.score,
                                        confidence=min(1.0, max(0.0, (stock.score / 100.0) + _confidence_adj)),
                                        reason=f"스크리닝 자동진입: {stock.name} 점수={stock.score:.0f} 등락={rt_change:+.1f}%",
                                        metadata={
                                            "source": "live_screening",
                                            "name": stock.name,
                                            "screening_score": stock.score,
                                            "rt_change_pct": rt_change,
                                            "atr_pct": atr_pct,
                                            "sector": _sector,
                                            "news_validation": _confidence_adj,
                                            "position_multiplier": _pos_mult,
                                            # 2026-04-25 추가: cross_validator R5-2 활성화 (외국인 매수 섹터 +5)
                                            "foreign_top_sectors": _foreign_top_sectors,
                                            # 2026-04-23 추가: cross_validator R2 활성화 (수급 체크)
                                            # indicators dict 하위에 foreign/inst net_buy 주입
                                            "indicators": {
                                                "atr_pct": atr_pct,
                                                "foreign_net_buy": (
                                                    _supply_cache.get(stock.symbol, {}).get("foreign_net_buy")
                                                    if _supply_cache else None
                                                ),
                                                "inst_net_buy": (
                                                    _supply_cache.get(stock.symbol, {}).get("inst_net_buy")
                                                    if _supply_cache else None
                                                ),
                                                # 2026-04-23 추가: PER/PBR 전달 (R8 활성화)
                                                "per": getattr(stock, "per", None),
                                                "pbr": getattr(stock, "pbr", None),
                                            },
                                        },
                                    )

                                    # 종목명 캐시에 저장
                                    name_cache = getattr(bot.engine, '_stock_name_cache', None)
                                    if name_cache is not None and stock.name and stock.name != stock.symbol:
                                        name_cache[stock.symbol] = stock.name

                                    try:
                                        event = SignalEvent.from_signal(signal, source="live_screening")
                                        safe_trace_call(_gate_trace, "signal", stock.symbol, event.id)
                                        await emit_with_observation(bot.engine, event, _entry_observer, _entry_scan_id)
                                    except Exception as e:
                                        for _remaining in candidates[_candidate_index + 1:8]:
                                            safe_trace_call(_gate_trace, "stop", _remaining.symbol, "emit_break")
                                        logger.error(f"[스크리닝] {stock.symbol} 시그널 발행 실패: {e}", exc_info=True)
                                        break

                                    bot._screening_signal_cooldown[stock.symbol] = now
                                    bot._daily_entry_count[stock.symbol] = bot._daily_entry_count.get(stock.symbol, 0) + 1
                                    signals_emitted += 1
                                    # 재시작 생존: 파일에 즉시 저장
                                    try:
                                        _ec_path = Path.home() / ".cache" / "ai_trader" / f"daily_entry_count_{now.date().isoformat()}.json"
                                        _ec_path.parent.mkdir(parents=True, exist_ok=True)
                                        _ec_path.write_text(json.dumps(bot._daily_entry_count))
                                    except Exception as _ec_err:
                                        logger.debug(f"[스크리닝] 진입 카운터 저장 실패: {_ec_err}")

                                    logger.info(
                                        f"[스크리닝] 시그널 발행: {stock.symbol} {stock.name} "
                                        f"점수={stock.score:.0f} 현재가={rt_price:,.0f} 등락={rt_change:+.1f}%"
                                    )

                                    await asyncio.sleep(0.3)

                                if signals_emitted > 0:
                                    logger.info(f"[스크리닝] 장중 시그널 {signals_emitted}개 발행 완료")

                    except Exception as e:
                        logger.error(f"[스크리닝] 자동진입 오류: {e}", exc_info=True)

                safe_trace_call(_gate_trace, "finish")
                _gate_trace = None

                # ── 장중 품질 진입 (intraday_buy Option C) ───────────────────
                _ib_cfg = bot.config.get("kr", "intraday_buy") or {}
                _ib_enabled = _ib_cfg.get("enabled", False)
                _ib_start = _ib_cfg.get("trading_start_time", "10:00")
                _ib_end = _ib_cfg.get("trading_end_time", "14:30")
                _ib_min_score = float(_ib_cfg.get("min_score", 90))
                _ib_max_change = float(_ib_cfg.get("max_change_pct", 3.0))
                _ib_min_cash_ratio = float(_ib_cfg.get("min_cash_ratio", 0.20))
                _ib_max_entries = int(_ib_cfg.get("max_daily_entries", 3))

                if (screened
                        and _ib_enabled
                        and current_session == MarketSession.REGULAR
                        and bot.engine and bot.broker
                        and _ib_start <= datetime.now().strftime("%H:%M") <= _ib_end):
                    try:
                        _ib_now = datetime.now()
                        _ib_total = float(bot.engine.portfolio.total_equity)
                        _ib_cash = float(bot.engine.get_available_cash())
                        _ib_cash_ratio = _ib_cash / _ib_total if _ib_total > 0 else 0

                        if _ib_cash_ratio < _ib_min_cash_ratio:
                            logger.debug(
                                f"[장중품질] 현금 부족: {_ib_cash_ratio:.1%} "
                                f"< {_ib_min_cash_ratio:.1%} → 스킵"
                            )
                        else:
                            _ib_held = set(bot.engine.portfolio.positions.keys())
                            _ib_rm = bot.engine.risk_manager
                            # 당일 손절 목록은 bot.risk_manager 소유 (2026-08-04 P0)
                            _ib_stopped = (set(bot.risk_manager._stop_loss_today)
                                           if bot.risk_manager else set())
                            _ib_pending = set(_ib_rm._pending_orders) if _ib_rm and hasattr(_ib_rm, '_pending_orders') else set()
                            _ib_exclude = _ib_held | _ib_stopped | _ib_pending

                            # 장중품질 일일 진입 카운터 — 재시작 생존을 위해 파일 기반
                            _ib_today_key = _ib_now.date().isoformat()
                            _ib_count_path = Path.home() / ".cache" / "ai_trader" / f"ib_entries_{_ib_today_key}.json"
                            if not hasattr(self, '_ib_daily_count') or _ib_today_key not in self._ib_daily_count:
                                try:
                                    self._ib_daily_count = json.loads(_ib_count_path.read_text()) if _ib_count_path.exists() else {}
                                except Exception:
                                    self._ib_daily_count = {}
                            _ib_today_cnt = self._ib_daily_count.get(_ib_today_key, 0)

                            # ── Step3: KOSPI 오늘 등락 조회 (RS 정렬 기준) ──
                            # update_market_trend 캐시는 bot.risk_manager(risk/manager.py) 소유 — engine 쪽 아님
                            _ib_kospi_chg = _intraday_kospi_change(
                                getattr(bot.risk_manager, "_market_trend", None), datetime.now()
                            )

                            # ATR 기반 동적 변동률 상한 계산
                            # ATR의 70% 수준까지 허용 (최소 config값, 최대 8%)
                            # ATR 없으면 config 기본값 사용
                            def _ib_get_cap(s) -> float:
                                if s.atr_pct is not None and s.atr_pct > 0:
                                    return min(s.atr_pct * 0.7, 8.0)
                                return _ib_max_change

                            _ib_candidates = [
                                s for s in screened
                                if s.score >= _ib_min_score
                                and 0.0 <= s.change_pct <= _ib_get_cap(s)
                                and s.symbol not in _ib_exclude
                                and s.symbol not in bot._screening_signal_cooldown
                            ]

                            # ── Step3: KOSPI RS 기반 정렬 보정 ──────────────
                            # KOSPI 상승장에서 지수 대비 RS > 1.0인 종목 우선
                            # RS_bonus: 지수 이기면 +5점 (소프트 우선순위)
                            if _ib_kospi_chg > 0.3 and _ib_candidates:
                                def _rs_sort_key(s):
                                    rs = s.change_pct / _ib_kospi_chg if _ib_kospi_chg else 1.0
                                    rs_bonus = 5.0 if rs >= 1.0 else 0.0
                                    return s.score + rs_bonus

                                _ib_candidates.sort(key=_rs_sort_key, reverse=True)
                                logger.debug(
                                    f"[장중품질] KOSPI={_ib_kospi_chg:+.2f}% → RS 보정 정렬 적용"
                                )

                            # 후보 진단 로그 (상위 5개, cap 이유 포함)
                            for _dbg in sorted(screened, key=lambda x: x.score, reverse=True)[:5]:
                                _cap = _ib_get_cap(_dbg)
                                _pass = (
                                    _dbg.score >= _ib_min_score
                                    and 0.0 <= _dbg.change_pct <= _cap
                                    and _dbg.symbol not in _ib_exclude
                                    and _dbg.symbol not in bot._screening_signal_cooldown
                                )
                                _atr_str = f"{_dbg.atr_pct:.1f}%" if _dbg.atr_pct else "N/A"
                                logger.debug(
                                    f"[장중품질/진단] {_dbg.symbol} {_dbg.name} "
                                    f"score={_dbg.score:.0f} change={_dbg.change_pct:+.1f}% "
                                    f"ATR={_atr_str} cap={_cap:.1f}% "
                                    f"→ {'✅통과' if _pass else '❌탈락'}"
                                )

                            logger.info(
                                f"[장중품질] 후보 {len(_ib_candidates)}개 | "
                                f"현금={_ib_cash_ratio:.1%} ({_ib_cash:,.0f}) | "
                                f"오늘진입={_ib_today_cnt}/{_ib_max_entries}"
                            )

                            _ib_llm_verify_on = _ib_cfg.get("llm_verify_enabled", False)

                            for _ib_stock in _ib_candidates[:5]:
                                if _ib_today_cnt >= _ib_max_entries:
                                    break

                                # RSI 과열 체크
                                _ib_rsi = _ib_stock.rsi
                                if _ib_rsi is not None and _ib_rsi > 75:
                                    logger.info(f"[장중품질] {_ib_stock.symbol} 탈락: RSI 과열 ({_ib_rsi:.1f})")
                                    continue
                                if _ib_rsi is None:
                                    logger.debug(f"[장중품질] {_ib_stock.symbol} RSI 데이터 없음 → 과열 체크 스킵")

                                # 수급 확인
                                if not (_ib_stock.has_foreign_buying or _ib_stock.has_inst_buying):
                                    logger.info(f"[장중품질] {_ib_stock.symbol} 탈락: 수급 미확인")
                                    continue

                                # 실시간 가격 재확인
                                try:
                                    _ib_quote = await bot.broker.get_quote(_ib_stock.symbol)
                                except Exception as _qe:
                                    logger.debug(f"[장중품질] {_ib_stock.symbol} 호가 조회 실패: {_qe}")
                                    continue
                                if not _ib_quote or _ib_quote.get("price", 0) <= 0:
                                    continue

                                _ib_rt_price = _ib_quote["price"]
                                _ib_rt_change = _ib_quote.get("change_pct", 0)

                                # 2026-08-05 P2: 후보 필터와 동일하게 ATR 동적 상한 적용
                                # (기존 고정 _ib_max_change는 ATR cap으로 통과한 후보를
                                #  재확인 단계에서 다시 떨어뜨려 동적 상한을 무효화했다)
                                _ib_rt_cap = _ib_get_cap(_ib_stock)
                                if not (0.0 <= _ib_rt_change <= _ib_rt_cap):
                                    logger.info(
                                        f"[장중품질] {_ib_stock.symbol} 탈락: "
                                        f"실시간 등락 {_ib_rt_change:+.1f}% ≠ 0~{_ib_rt_cap:.1f}%"
                                    )
                                    continue

                                # 뉴스/공시 검증
                                if bot._stock_validator:
                                    try:
                                        _ib_val = await bot._stock_validator.validate(
                                            symbol=_ib_stock.symbol,
                                            stock_name=_ib_stock.name,
                                        )
                                        if not _ib_val.approved:
                                            logger.info(
                                                f"[장중품질] {_ib_stock.symbol} 탈락: {_ib_val.block_reason}"
                                            )
                                            continue
                                    except Exception:
                                        pass

                                # LLM 2차 검증 (score 구간별 차등 적용)
                                if _ib_llm_verify_on:
                                    _ib_should_verify = False
                                    if _ib_stock.score >= 90:
                                        _ib_should_verify = True
                                    elif _ib_stock.score >= 75:
                                        _ib_vol_ratio = getattr(_ib_stock, 'volume_ratio', 0)
                                        if _ib_vol_ratio is None:
                                            _ib_vol_ratio = 0
                                        _ib_has_foreign = any(
                                            "외국인" in r or "외인" in r
                                            for r in (_ib_stock.reasons or [])
                                        )
                                        _ib_should_verify = (_ib_vol_ratio >= 2.0 or _ib_has_foreign)

                                    if _ib_should_verify:
                                        try:
                                            _ib_llm_ok = await self._llm_verify_intraday(
                                                stock=_ib_stock,
                                                rt_price=_ib_rt_price,
                                                rt_change=_ib_rt_change,
                                            )
                                            if not _ib_llm_ok:
                                                logger.info(
                                                    f"[장중품질] {_ib_stock.symbol} LLM 2차검증 탈락"
                                                )
                                                continue
                                        except Exception as _llm_e:
                                            logger.debug(f"[장중품질] LLM 검증 오류 → 스킵: {_llm_e}")

                                # ATR 기반 손절/목표가
                                _ib_atr = 4.0
                                for _r in _ib_stock.reasons:
                                    if "ATR:" in _r:
                                        try:
                                            _ib_atr = float(_r.split("ATR:")[1].replace("%)", "").strip())
                                        except Exception:
                                            pass
                                _ib_stop_pct = min(max(_ib_atr * 1.5, 2.0), 8.0)
                                _ib_target_pct = min(max(_ib_stop_pct * 2.0, 4.0), 15.0)
                                _ib_stop = _ib_rt_price * (1 - _ib_stop_pct / 100)
                                _ib_target = _ib_rt_price * (1 + _ib_target_pct / 100)

                                _ib_signal = Signal(
                                    symbol=_ib_stock.symbol,
                                    side=OrderSide.BUY,
                                    strength=SignalStrength.STRONG,
                                    strategy=StrategyType.SEPA_TREND,
                                    price=Decimal(str(_ib_rt_price)),
                                    target_price=Decimal(str(_ib_target)),
                                    stop_price=Decimal(str(_ib_stop)),
                                    score=_ib_stock.score,
                                    confidence=min(1.0, _ib_stock.score / 100.0),
                                    reason=(
                                        f"장중품질진입: {_ib_stock.name} "
                                        f"점수={_ib_stock.score:.0f} 등락={_ib_rt_change:+.1f}%"
                                    ),
                                    metadata={
                                        "source": "intraday_quality",
                                        "name": _ib_stock.name,
                                        "screening_score": _ib_stock.score,
                                        "rt_change_pct": _ib_rt_change,
                                        "atr_pct": _ib_atr,
                                    },
                                )

                                # 종목명 캐시
                                _nc = getattr(bot.engine, '_stock_name_cache', None)
                                if _nc is not None and _ib_stock.name:
                                    _nc[_ib_stock.symbol] = _ib_stock.name

                                _ib_event = SignalEvent.from_signal(_ib_signal, source="intraday_quality")
                                await bot.engine.emit(_ib_event)

                                bot._screening_signal_cooldown[_ib_stock.symbol] = _ib_now
                                _ib_today_cnt += 1
                                self._ib_daily_count[_ib_today_key] = _ib_today_cnt
                                # 재시작 생존: 파일에 즉시 저장
                                try:
                                    _ib_count_path.parent.mkdir(parents=True, exist_ok=True)
                                    _ib_count_path.write_text(json.dumps(self._ib_daily_count))
                                except Exception as _ib_save_err:
                                    logger.debug(f"[장중품질] 진입 카운터 저장 실패: {_ib_save_err}")

                                logger.info(
                                    f"[장중품질] 신호 발행: {_ib_stock.symbol} {_ib_stock.name} "
                                    f"점수={_ib_stock.score:.0f} 등락={_ib_rt_change:+.1f}% "
                                    f"가격={_ib_rt_price:,} ({_ib_today_cnt}/{_ib_max_entries})"
                                )
                                await asyncio.sleep(0.3)

                            # ── 섹터 서지 리더 (Sector Surge Leader) ──────────
                            # 급등 섹터에서 RS 비율이 낮은(덜 오른) 종목 포착
                            if (
                                _ib_today_cnt < _ib_max_entries
                                and bot.batch_analyzer
                                and hasattr(bot.batch_analyzer, "_sector_momentum")
                                and bot.batch_analyzer._sector_momentum
                            ):
                                try:
                                    from ..data.providers.sector_momentum import SECTOR_ETF_MAP as _SSL_ETF_MAP

                                    _ssl_cfg = bot.config.get("kr", "sector_surge") or {}
                                    _ssl_enabled = _ssl_cfg.get("enabled", True)
                                    _ssl_sector_min = float(_ssl_cfg.get("sector_min_change_pct", 2.0))
                                    _ssl_min_score = float(_ssl_cfg.get("min_score", 80.0))
                                    _ssl_max_rs = float(_ssl_cfg.get("max_rs_ratio", 1.0))

                                    if _ssl_enabled:
                                        # 1) 오늘 급등 섹터 탐색 (ETF 현재가 조회)
                                        _ssl_surging: dict = {}
                                        for _ssl_sector, _ssl_etf in _SSL_ETF_MAP.items():
                                            try:
                                                _ssl_eq = await bot.broker.get_quote(_ssl_etf)
                                                if _ssl_eq:
                                                    _ssl_ec = float(_ssl_eq.get("change_pct", 0) or 0)
                                                    if _ssl_ec >= _ssl_sector_min:
                                                        _ssl_surging[_ssl_sector] = _ssl_ec
                                            except Exception:
                                                pass

                                        if _ssl_surging:
                                            logger.info(
                                                f"[섹터서지] 급등 섹터 {len(_ssl_surging)}개: "
                                                + ", ".join(
                                                    f"{s}(+{v:.1f}%)"
                                                    for s, v in sorted(_ssl_surging.items(), key=lambda x: -x[1])
                                                )
                                            )
                                            # 2) 스크리닝 종목 섹터 매핑
                                            _ssl_pool = [s for s in screened if s.score >= _ssl_min_score]
                                            _ssl_syms = [s.symbol for s in _ssl_pool]
                                            _ssl_smap: dict = {}
                                            if _ssl_syms:
                                                _ssl_smap = await bot.batch_analyzer._sector_momentum.get_sector_map_batch(_ssl_syms)

                                            # 3) RS 비율 기반 후보 선별
                                            _ssl_hits = []
                                            for _ssl_s in _ssl_pool:
                                                if _ssl_s.symbol in _ib_exclude:
                                                    continue
                                                if _ssl_s.symbol in bot._screening_signal_cooldown:
                                                    continue
                                                _ssl_sec = _ssl_smap.get(_ssl_s.symbol)
                                                if not _ssl_sec or _ssl_sec not in _ssl_surging:
                                                    continue
                                                _ssl_sc = _ssl_surging[_ssl_sec]
                                                _ssl_rs = _ssl_s.change_pct / _ssl_sc if _ssl_sc > 0 else 0
                                                # RS 0.2~1.0: 섹터 방향은 따라가되, 아직 덜 반영된 종목
                                                if not (0.2 <= _ssl_rs <= _ssl_max_rs):
                                                    continue
                                                _ssl_hits.append((_ssl_s, _ssl_sec, _ssl_sc, _ssl_rs))

                                            _ssl_hits.sort(key=lambda x: x[0].score, reverse=True)
                                            logger.info(
                                                f"[섹터서지] 후보 {len(_ssl_hits)}개"
                                                + (f": {', '.join(f'{x[0].name}({x[3]:.2f}x)' for x in _ssl_hits[:3])}" if _ssl_hits else "")
                                            )

                                            for _ssl_stk, _ssl_sec2, _ssl_sc2, _ssl_rs2 in _ssl_hits[:3]:
                                                if _ib_today_cnt >= _ib_max_entries:
                                                    break
                                                # RSI 과열 체크
                                                if _ssl_stk.rsi is not None and _ssl_stk.rsi > 75:
                                                    logger.info(f"[섹터서지] {_ssl_stk.symbol} RSI 과열 ({_ssl_stk.rsi:.1f})")
                                                    continue
                                                # 수급 확인
                                                if not (_ssl_stk.has_foreign_buying or _ssl_stk.has_inst_buying):
                                                    logger.info(f"[섹터서지] {_ssl_stk.symbol} 수급 미확인 → 탈락")
                                                    continue
                                                # 실시간 가격 재확인
                                                try:
                                                    _ssl_q = await bot.broker.get_quote(_ssl_stk.symbol)
                                                    if not _ssl_q:
                                                        continue
                                                    _ssl_rtp = float(_ssl_q.get("price", 0) or 0)
                                                    _ssl_rtc = float(_ssl_q.get("change_pct", _ssl_stk.change_pct) or 0)
                                                    if _ssl_rtp <= 0:
                                                        continue
                                                    # RT 기준 재검증
                                                    _ssl_rs_rt = _ssl_rtc / _ssl_sc2 if _ssl_sc2 > 0 else 0
                                                    if not (0.2 <= _ssl_rs_rt <= _ssl_max_rs):
                                                        logger.info(
                                                            f"[섹터서지] {_ssl_stk.symbol} RT 재검증 탈락 "
                                                            f"rtchange={_ssl_rtc:.1f}% sector={_ssl_sc2:.1f}%"
                                                        )
                                                        continue
                                                except Exception as _ssl_qe:
                                                    logger.debug(f"[섹터서지] 호가 실패 {_ssl_stk.symbol}: {_ssl_qe}")
                                                    continue

                                                # 손절/목표가 (ATR 기반)
                                                _ssl_atr = _ssl_stk.atr_pct if _ssl_stk.atr_pct is not None else 4.0
                                                _ssl_stp = min(max(_ssl_atr * 1.5, 2.0), 8.0)
                                                _ssl_tgt = min(max(_ssl_stp * 2.0, 4.0), 12.0)

                                                _ssl_sig = Signal(
                                                    symbol=_ssl_stk.symbol,
                                                    side=OrderSide.BUY,
                                                    strength=SignalStrength.STRONG,
                                                    strategy=StrategyType.SEPA_TREND,
                                                    price=Decimal(str(_ssl_rtp)),
                                                    target_price=Decimal(str(_ssl_rtp * (1 + _ssl_tgt / 100))),
                                                    stop_price=Decimal(str(_ssl_rtp * (1 - _ssl_stp / 100))),
                                                    score=_ssl_stk.score,
                                                    confidence=min(1.0, _ssl_stk.score / 100.0),
                                                    reason=(
                                                        f"섹터서지: {_ssl_stk.name} "
                                                        f"[{_ssl_sec2}+{_ssl_sc2:.1f}%] RS={_ssl_rs_rt:.2f}"
                                                    ),
                                                    metadata={
                                                        "source": "sector_surge",
                                                        "name": _ssl_stk.name,
                                                        "sector": _ssl_sec2,
                                                        "sector_change": _ssl_sc2,
                                                        "rs_ratio": _ssl_rs_rt,
                                                        "atr_pct": _ssl_atr,
                                                    },
                                                )
                                                _nc2 = getattr(bot.engine, "_stock_name_cache", None)
                                                if _nc2 is not None and _ssl_stk.name:
                                                    _nc2[_ssl_stk.symbol] = _ssl_stk.name

                                                _ssl_ev = SignalEvent.from_signal(_ssl_sig, source="sector_surge")
                                                await bot.engine.emit(_ssl_ev)

                                                bot._screening_signal_cooldown[_ssl_stk.symbol] = _ib_now
                                                _ib_today_cnt += 1
                                                self._ib_daily_count[_ib_today_key] = _ib_today_cnt
                                                try:
                                                    _ib_count_path.parent.mkdir(parents=True, exist_ok=True)
                                                    _ib_count_path.write_text(json.dumps(self._ib_daily_count))
                                                except Exception:
                                                    pass
                                                logger.info(
                                                    f"[섹터서지] 신호 발행: {_ssl_stk.symbol} {_ssl_stk.name} "
                                                    f"점수={_ssl_stk.score:.0f} 등락={_ssl_rtc:+.1f}% "
                                                    f"섹터=[{_ssl_sec2}]+{_ssl_sc2:.1f}% RS={_ssl_rs_rt:.2f} "
                                                    f"({_ib_today_cnt}/{_ib_max_entries})"
                                                )
                                                await asyncio.sleep(0.3)
                                        else:
                                            logger.debug(f"[섹터서지] 급등 섹터 없음 (기준 +{_ssl_sector_min:.1f}%)")
                                except Exception as _ssl_e:
                                    logger.warning(f"[섹터서지] 오류: {_ssl_e}", exc_info=True)

                    except Exception as _ib_e:
                        logger.warning(f"[장중품질] 오류: {_ib_e}", exc_info=True)

                # 다음 스캔까지 대기
                await asyncio.sleep(bot._screening_interval)

        except asyncio.CancelledError:
            pass
        finally:
            safe_trace_call(_gate_trace, "finish", "scope_interrupted")

    async def run_market_trend_monitor(self):
        """KOSPI/KOSDAQ 장중 추세 모니터 (2분 주기) → RiskManager 사이드카 연동

        일일 손실 경고 구간(-3%~-5%)에서 시장 전체가 하락인지 개별 종목 문제인지 구분.
        시장 회복세면 매수 허용, 하락세면 차단.
        """
        bot = self.bot
        try:
            await asyncio.sleep(60)  # 초기 대기 (장 시작 안정화)

            while bot.running:
                try:
                    _hb.record_attempt("kr_market_trend")
                    current_session = self._get_current_session()
                    if current_session not in (MarketSession.REGULAR, MarketSession.PRE_MARKET):
                        _hb.record_idle("kr_market_trend", "장외 세션")
                        await asyncio.sleep(120)
                        continue

                    # bot.engine.risk_manager는 engine.py의 신호 관리자 — update_market_trend는
                    # risk/manager.py의 RiskManager(bot.risk_manager)에 있음 (동명 클래스 혼동 주의)
                    rm = getattr(bot, 'risk_manager', None)
                    kis_md = getattr(bot, 'kis_market_data', None)
                    if not rm or not kis_md:
                        _hb.record_failure("kr_market_trend", "risk_manager/kis_market_data 미초기화")
                        await asyncio.sleep(120)
                        continue

                    # KOSPI + KOSDAQ 동시 조회 (시가/고가/저가 포함)
                    kospi, kosdaq = await asyncio.gather(
                        kis_md.fetch_index_price("0001"),
                        kis_md.fetch_index_price("1001"),
                        return_exceptions=True,
                    )

                    kospi_data = kospi if isinstance(kospi, dict) else {}
                    kosdaq_data = kosdaq if isinstance(kosdaq, dict) else {}

                    if kospi_data or kosdaq_data:
                        rm.update_market_trend(kospi_data, kosdaq_data)
                        _hb.record_success("kr_market_trend")

                        # 시장 체제 갱신 (크로스 검증 게이트에서 참조)
                        if bot.engine:
                            from ..core.market_regime import MarketRegimeAdapter
                            if not hasattr(bot.engine, '_regime_adapter'):
                                bot.engine._regime_adapter = MarketRegimeAdapter()
                            bot.engine._regime_adapter.update_regime(kospi_data, kosdaq_data)
                            # 2026-05-29: 전문가 의견으로 체제 보정
                            _exp_orch = getattr(bot, "expert_orchestrator", None)
                            if _exp_orch is not None:
                                bot.engine._regime_adapter.apply_expert_adjustment(_exp_orch)
                            bot.engine._market_regime = bot.engine._regime_adapter.regime

                            # 08:50 LLM 장 시작 전 시장 진단 (1회/일)
                            # ⚠️ 2026-08-03: `now` 미정의 NameError 수정 (e92e829가 도입).
                            #    바깥 except가 debug 레벨로 삼켜 4개월간 이 진단이
                            #    한 번도 실행되지 않았다 (로그 grep 실측 0건).
                            now = datetime.now()
                            _now_hm = now.strftime("%H:%M")
                            if "08:48" <= _now_hm <= "08:55":
                                _ra = bot.engine._regime_adapter
                                # LLM 장전 진단 전에는 속성이 없다 — 매일 08:49 AttributeError(무시)로 갱신 1회 누락 (2026-09-04)
                                if getattr(_ra, "_llm_assessment_date", None) != now.date():
                                    try:
                                        from ..utils.llm import get_llm_manager

                                        # 테마 요약
                                        _theme_summary = ""
                                        if bot.theme_detector:
                                            _active = bot.theme_detector.get_active_themes()
                                            if _active:
                                                _theme_summary = ", ".join(
                                                    f"{t.name}({t.score:.0f})" if hasattr(t, 'name') else str(t)
                                                    for t in _active[:5]
                                                )

                                        # 넥스트장 시세 수집 (보유 종목, 실패 시 빈 dict)
                                        _pm_data = {}
                                        if bot.broker and hasattr(bot.broker, 'get_overtime_price'):
                                            for _pm_sym in list(bot.engine.portfolio.positions.keys())[:5]:
                                                try:
                                                    _pm_quote = await bot.broker.get_overtime_price(_pm_sym)
                                                    if _pm_quote and _pm_quote.get("price", 0) > 0:
                                                        _pm_data[_pm_sym] = _pm_quote
                                                except Exception:
                                                    pass  # 넥스트장 조회 실패는 조용히 무시
                                            if _pm_data:
                                                logger.info(f"[시장체제] 넥스트장 시세 {len(_pm_data)}종목 수집")

                                        # 최신 뉴스 헤드라인
                                        _news_headlines = ""
                                        if bot.theme_detector and hasattr(bot.theme_detector, '_recent_news'):
                                            _recent = getattr(bot.theme_detector, '_recent_news', [])
                                            if _recent:
                                                _news_headlines = "\n".join(
                                                    f"- {n.title}" if hasattr(n, 'title') else f"- {n}"
                                                    for n in _recent[:5]
                                                )

                                        await _ra.llm_morning_diagnosis(
                                            get_llm_manager(),
                                            theme_summary=_theme_summary,
                                            premarket_data=_pm_data,
                                            news_headlines=_news_headlines,
                                        )

                                        # 텔레그램 전송 (장전 진단 결과)
                                        if _ra._llm_assessment and bot.telegram:
                                            try:
                                                _tg_lines = [
                                                    "🌅 <b>장전 시장 진단</b>",
                                                    "",
                                                    f"<b>■ AI 판단</b>",
                                                    f"{_ra._llm_assessment}",
                                                    "",
                                                    f"<b>■ 시장 체제</b>: {_ra._current_regime}",
                                                    f"KOSPI {kospi_data.get('change_pct', 0):+.1f}% / KOSDAQ {kosdaq_data.get('change_pct', 0):+.1f}%",
                                                ]
                                                if _pm_data:
                                                    _tg_lines.append("")
                                                    _tg_lines.append("<b>■ 넥스트장</b>")
                                                    for _ps, _pv in list(_pm_data.items())[:5]:
                                                        _pn = ""
                                                        _pos = bot.engine.portfolio.positions.get(_ps)
                                                        if _pos:
                                                            _pn = f" {_pos.name}" if getattr(_pos, 'name', '') else ""
                                                        _tg_lines.append(
                                                            f"  {_ps}{_pn}: {_pv.get('change_pct', 0):+.1f}%"
                                                        )
                                                if _theme_summary:
                                                    _tg_lines.append("")
                                                    _tg_lines.append(f"<b>■ 테마</b>: {_theme_summary}")
                                                if _news_headlines:
                                                    _tg_lines.append("")
                                                    _tg_lines.append("<b>■ 뉴스</b>")
                                                    for _nl in _news_headlines.split("\n")[:3]:
                                                        _tg_lines.append(f"  {_nl}")

                                                await record_report("market_diagnosis",
                                                    "\n".join(_tg_lines),
                                                )
                                                logger.info("[시장체제] 일일 요약용 장전 진단 기록 요청 완료")
                                            except Exception as _tg_e:
                                                logger.debug(f"[시장체제] 텔레그램 전송 실패 (무시): {_tg_e}")

                                    except Exception as _lmd_e:
                                        logger.debug(f"[시장체제] LLM 장전 진단 실패 (무시): {_lmd_e}")
                    else:
                        _hb.record_failure("kr_market_trend", "KOSPI/KOSDAQ 지수 조회 실패")

                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    # debug 레벨은 NameError를 4개월 숨겼다 — 타입까지 warning으로 노출
                    logger.warning(f"[시장추세] 갱신 오류 (무시): {type(e).__name__}: {e}")
                    _hb.record_failure("kr_market_trend", f"{type(e).__name__}: {e}")

                await asyncio.sleep(120)  # 2분 주기

        except asyncio.CancelledError:
            pass

    async def _refresh_composite_cache(self):
        """복합 트레일링용 MA5/전일저가 캐시 갱신 (일 1회, 장 시작 전)"""
        today = date.today()
        if self._composite_cache_date == today:
            return  # 이미 갱신됨

        # 날짜 변경 시 이전 캐시 정리 (메모리 누수 방지)
        self._ma5_cache.clear()
        self._prev_day_low.clear()

        bot = self.bot
        symbols = list(bot.engine.portfolio.positions.keys())
        if not symbols:
            return

        try:
            from pykrx import stock as pykrx_stock

            end_date = today.strftime("%Y%m%d")
            # 10일치 조회 (MA5 계산 + 전일저가)
            start_date = (today - timedelta(days=20)).strftime("%Y%m%d")

            for symbol in symbols:
                try:
                    padded = symbol.zfill(6)
                    df = await asyncio.to_thread(
                        pykrx_stock.get_market_ohlcv_by_date,
                        start_date, end_date, padded,
                    )
                    if df is None or df.empty or len(df) < 2:
                        continue

                    # 전일저가: 마지막에서 두 번째 행 (전일)의 저가
                    prev_low = float(df["저가"].iloc[-2]) if len(df) >= 2 else 0
                    if prev_low > 0:
                        self._prev_day_low[symbol] = prev_low

                    # MA5: 최근 5일 종가 평균
                    if len(df) >= 5:
                        ma5 = float(df["종가"].iloc[-5:].mean())
                        if ma5 > 0:
                            self._ma5_cache[symbol] = ma5

                except Exception as e:
                    logger.debug(f"[복합캐시] {symbol} 데이터 조회 실패: {e}")

                await asyncio.sleep(0.1)  # pykrx rate limit

            self._composite_cache_date = today
            logger.info(
                f"[복합캐시] MA5 {len(self._ma5_cache)}종목, "
                f"전일저가 {len(self._prev_day_low)}종목 갱신 완료"
            )
        except Exception as e:
            logger.warning(f"[복합캐시] 갱신 실패 (무시): {e}")

    async def _fill_composite_single(self, symbol: str):
        """단일 종목 MA5/전일저가 즉시 갱신 (장중 신규 매수 종목용)"""
        try:
            from pykrx import stock as pykrx_stock
            today = date.today()
            end_date = today.strftime("%Y%m%d")
            start_date = (today - timedelta(days=20)).strftime("%Y%m%d")
            padded = symbol.zfill(6)
            df = await asyncio.to_thread(
                pykrx_stock.get_market_ohlcv_by_date,
                start_date, end_date, padded,
            )
            if df is None or df.empty or len(df) < 2:
                # 데이터 없음 — sentinel 등록으로 재시도 방지
                self._ma5_cache.setdefault(symbol, None)
                logger.debug(f"[복합캐시] {symbol} 데이터 없음 (재시도 방지 등록)")
                return
            prev_low = float(df["저가"].iloc[-2])
            if prev_low > 0:
                self._prev_day_low[symbol] = prev_low
            if len(df) >= 5:
                ma5 = float(df["종가"].iloc[-5:].mean())
                if ma5 > 0:
                    self._ma5_cache[symbol] = ma5
            # 데이터는 있지만 MA5 미산출(5일 미만) → sentinel 등록
            if symbol not in self._ma5_cache:
                self._ma5_cache[symbol] = None
            logger.info(f"[복합캐시] {symbol} 즉시 갱신: MA5={self._ma5_cache.get(symbol, 'N/A')}, 전일저가={self._prev_day_low.get(symbol, 'N/A')}")
        except Exception as e:
            # 예외 시에도 sentinel 등록 — pykrx 폭주 방지
            self._ma5_cache.setdefault(symbol, None)
            logger.debug(f"[복합캐시] {symbol} 즉시 갱신 실패 (재시도 방지): {e}")

    async def run_rest_price_feed(self):
        """REST 폴링 시세 피드 (WebSocket 미사용 시 전략/청산 활성화)

        - 보유종목: 20초 주기, 모든 세션 (WS 비활성 구간 커버)
        - 프리장 전광판: 30초 주기, PRE_MARKET 전용
          NXT 대상 종목(watch_symbols + pending_signals) 시세 수집 → 대시보드 표시용
        """
        bot = self.bot
        try:
            # 초기 대기 (스크리닝과 시간 분산)
            await asyncio.sleep(90)

            _premarket_watch_tick = 0   # 프리장 전광판 폴링 주기 카운터
            _nxt_symbols: set = set()   # NXT 대상 종목 캐시

            while bot.running:
                _rest_classified = False   # 분류(record_success/idle/failure) 완료 여부
                try:
                    _hb.record_attempt("kr_rest_price_feed")
                    current_session = self._get_current_session()
                    if current_session == MarketSession.CLOSED:
                        _hb.record_idle("kr_rest_price_feed", "장외 세션")
                        await asyncio.sleep(20)
                        continue

                    # ── 복합 트레일링 캐시 갱신 (일 1회) ──────────────────────
                    await self._refresh_composite_cache()

                    # ── 보유종목 시세 (항상 실행) ─────────────────────────────
                    ws_covered = set()
                    if bot.ws_feed and bot.ws_feed._connected:
                        ws_covered = bot.ws_feed._subscribed_symbols

                    holding_symbols = [
                        s for s in bot.engine.portfolio.positions.keys()
                        if s.zfill(6) not in ws_covered
                    ]

                    success_count = 0
                    for symbol in holding_symbols:
                        try:
                            # 세션별 가격 조회
                            if current_session == MarketSession.NEXT:
                                # FHPST02300000: 시간외단일가 전용 API (NX 마켓)
                                ovtm_q = await bot.broker.get_overtime_quote(symbol)
                                ovtm_price = ovtm_q.get("price", 0) if ovtm_q else 0

                                if ovtm_price > 0:
                                    price = ovtm_price
                                    source = "overtime_polling"
                                    logger.info(
                                        f"[넥스트장] {symbol} 시간외단일가={price:,.0f}원 "
                                        f"({ovtm_q.get('change_pct', 0):+.2f}%) [FHPST02300000]"
                                    )
                                    # ovtm_q로 이벤트 구성 (prev_close는 get_quote에서 보완)
                                    quote = {
                                        "price": price,
                                        "open": ovtm_q.get("open", price),
                                        "high": ovtm_q.get("high", price),
                                        "low": ovtm_q.get("low", price),
                                        "volume": ovtm_q.get("volume", 0),
                                        "change_pct": ovtm_q.get("change_pct", 0.0),
                                        "prev_close": None,
                                    }
                                else:
                                    # FHPST02300000 미거래 → 정규 종가 폴백
                                    quote = await bot.broker.get_quote(symbol)
                                    price = quote.get("price", 0) if quote else 0
                                    source = "rest_polling"
                                    if price > 0:
                                        logger.debug(
                                            f"[넥스트장] {symbol} 시간외단일가 없음 → 정규종가 {price:,.0f}원"
                                        )
                            else:
                                quote = await bot.broker.get_quote(symbol)
                                price = quote.get("price", 0) if quote else 0
                                source = "rest_polling"

                            if not quote or price <= 0:
                                continue

                            event = MarketDataEvent(
                                symbol=symbol,
                                open=Decimal(str(quote.get("open", price))),
                                high=Decimal(str(quote.get("high", price))),
                                low=Decimal(str(quote.get("low", price))),
                                close=Decimal(str(price)),
                                volume=quote.get("volume", 0),
                                change_pct=quote.get("change_pct", 0.0),
                                prev_close=Decimal(str(quote["prev_close"])) if quote.get("prev_close") else None,
                                source=source,
                            )
                            await bot.engine.emit(event)

                            # 보유 종목 ExitManager 청산 체크 (복합 트레일링 데이터 포함)
                            if bot.exit_manager and symbol in bot.engine.portfolio.positions:
                                # 장중 신규 매수 종목: 캐시 미스 시 즉시 갱신
                                if symbol not in self._ma5_cache and self._composite_cache_date is not None:
                                    await self._fill_composite_single(symbol)
                                _md = {
                                    "ma5": self._ma5_cache.get(symbol),
                                    "prev_low": self._prev_day_low.get(symbol),
                                    "high": quote.get("high"),
                                    "low": quote.get("low"),
                                }
                                await self._check_exit_signal(symbol, Decimal(str(price)), market_data=_md)

                            success_count += 1
                        except Exception as e:
                            logger.debug(f"[REST피드] {symbol} 시세 조회 실패: {e}")

                        await asyncio.sleep(0.15)

                    # 하트비트 분류 (2026-09-14 리뷰 F5): 조회 대상이 있는데 성공 0건은 실패,
                    # 대상 0건(포지션 없음 또는 WS 전량 커버)은 사유 있는 유휴 — 실패를 유휴로 위장하지 않는다.
                    if not holding_symbols:
                        _hb.record_idle("kr_rest_price_feed", "보유종목 0건 또는 WS 전량 커버")
                    elif success_count == 0:
                        _hb.record_failure(
                            "kr_rest_price_feed",
                            f"보유종목 시세조회 {len(holding_symbols)}종목 전부 실패",
                        )
                    else:
                        _hb.record_success(
                            "kr_rest_price_feed",
                            note=(
                                f"{len(holding_symbols) - success_count}/{len(holding_symbols)} 실패"
                                if success_count < len(holding_symbols) else None
                            ),
                        )
                    # 이후 블록(프리장 전광판 폴링 등)의 예외는 이미 확정한 분류를
                    # 덮어쓰지 않는다 — 아래 except에서 note로만 남긴다 (리뷰 advisory (e))
                    _rest_classified = True

                    if success_count > 0:
                        ws_info = f", WS={len(ws_covered)}종목" if ws_covered else ""
                        logger.info(
                            f"[REST피드] 보유종목 WS백업 {success_count}/{len(holding_symbols)}개 갱신 "
                            f"(세션={current_session.value}{ws_info})"
                        )

                    # ── 프리장 전광판 시세 (PRE_MARKET 전용, 30초 주기) ────────
                    # NXT 대상 종목 중 watch_symbols + pending_signals 폴링
                    # WS가 프리장에서 비활성이므로 REST로 대시보드 표시용 시세 수집
                    _premarket_watch_tick += 1
                    _is_ext_session = current_session in (MarketSession.PRE_MARKET, MarketSession.NEXT)
                    if _is_ext_session and _premarket_watch_tick >= 2:
                        _premarket_watch_tick = 0
                        _session_label = "프리장피드" if current_session == MarketSession.PRE_MARKET else "넥스트장피드"

                        # NXT 대상 종목 캐시 (시작 시 1회 + 30분마다 갱신)
                        try:
                            if not _nxt_symbols:
                                _nxt_symbols = set(await bot.broker.get_nxt_symbols())
                        except Exception:
                            pass

                        # 전광판 대상: watch_symbols + 오늘 pending_signals
                        watch_candidates: set = set(getattr(bot, "_watch_symbols", []))
                        if bot.batch_analyzer:
                            try:
                                pending = bot.batch_analyzer._pending or []
                                watch_candidates.update(p.symbol for p in pending)
                            except Exception:
                                pass

                        # 이미 보유종목으로 처리된 것 제외 + NXT 대상만
                        holdings_set = set(bot.engine.portfolio.positions.keys())
                        premarket_targets = [
                            s for s in watch_candidates
                            if s not in holdings_set
                            and (not _nxt_symbols or s.zfill(6) in _nxt_symbols)
                        ][:20]  # 최대 20종목

                        if premarket_targets:
                            pm_ok = 0
                            for symbol in premarket_targets:
                                try:
                                    # 넥스트장: FHPST02300000 전용 API 우선
                                    if current_session == MarketSession.NEXT:
                                        ovtm_q = await bot.broker.get_overtime_quote(symbol)
                                        ovtm_price = ovtm_q.get("price", 0) if ovtm_q else 0
                                        if ovtm_price > 0:
                                            quote = {
                                                "price": ovtm_price,
                                                "open": ovtm_q.get("open", ovtm_price),
                                                "high": ovtm_q.get("high", ovtm_price),
                                                "low": ovtm_q.get("low", ovtm_price),
                                                "volume": ovtm_q.get("volume", 0),
                                                "change_pct": ovtm_q.get("change_pct", 0.0),
                                                "prev_close": None,
                                            }
                                            price = ovtm_price
                                        else:
                                            quote = await bot.broker.get_quote(symbol)
                                            price = quote.get("price", 0) if quote else 0
                                    else:
                                        quote = await bot.broker.get_quote(symbol)
                                        price = quote.get("price", 0) if quote else 0

                                    if not quote or price <= 0:
                                        continue
                                    event = MarketDataEvent(
                                        symbol=symbol,
                                        open=Decimal(str(quote.get("open", price))),
                                        high=Decimal(str(quote.get("high", price))),
                                        low=Decimal(str(quote.get("low", price))),
                                        close=Decimal(str(price)),
                                        volume=quote.get("volume", 0),
                                        change_pct=quote.get("change_pct", 0.0),
                                        prev_close=Decimal(str(quote["prev_close"])) if quote.get("prev_close") else None,
                                        source=f"{current_session.value}_polling",
                                    )
                                    await bot.engine.emit(event)
                                    pm_ok += 1
                                except Exception as e:
                                    logger.debug(f"[{_session_label}] {symbol} 조회 실패: {e}")
                                await asyncio.sleep(0.2)

                            if pm_ok > 0:
                                logger.info(
                                    f"[{_session_label}] 전광판 {pm_ok}/{len(premarket_targets)}개 갱신 "
                                    f"(NXT대상, watch+pending)"
                                )

                except Exception as e:
                    logger.warning(f"[REST피드] 오류: {e}", exc_info=True)
                    if _rest_classified:
                        # 보유종목 시세 분류는 이미 성공/유휴/실패로 확정됐다 — 프리장
                        # 전광판 등 후속 블록의 예외로 그 판정을 실패로 덮어쓰지 않는다.
                        _hb.annotate("kr_rest_price_feed", f"후속 블록 오류: {e}")
                    else:
                        _hb.record_failure("kr_rest_price_feed", str(e))

                await asyncio.sleep(20)

        except asyncio.CancelledError:
            pass

    async def run_pending_cleanup(self):
        """교착 pending 독립 정리 루프 (60초 주기)"""
        bot = self.bot
        await asyncio.sleep(30)
        while bot.running:
            try:
                session = self._get_current_session()
                if session != MarketSession.CLOSED:
                    await self._cleanup_stale_pending()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.debug(f"[pending 정리] 오류: {e}")
            await asyncio.sleep(60)

    async def run_supply_demand_cache(self):
        """수급 데이터 캐시 저장 루프 — 장중 30분마다 갱신."""
        bot = self.bot
        _MIN_SYMBOLS = 20
        _last_save_ts: float = 0.0
        _INTERVAL_SEC = 1800  # 30분

        while bot.running:
            try:
                now = datetime.now()
                today_str = now.strftime("%Y%m%d")

                # 공휴일 체크
                if is_kr_market_holiday(now.date()):
                    await asyncio.sleep(3600)
                    continue

                in_market = (
                    (now.hour == 9 and now.minute >= 1)
                    or (9 < now.hour < 15)
                    or (now.hour == 15 and now.minute <= 30)
                )
                elapsed = time.time() - _last_save_ts

                if in_market and elapsed >= _INTERVAL_SEC and bot.kis_market_data:
                    try:
                        fi_results = await asyncio.gather(
                            bot.kis_market_data.fetch_foreign_institution(market="0001", investor="1"),
                            bot.kis_market_data.fetch_foreign_institution(market="0002", investor="1"),
                            bot.kis_market_data.fetch_foreign_institution(market="0001", investor="2"),
                            bot.kis_market_data.fetch_foreign_institution(market="0002", investor="2"),
                            return_exceptions=True,
                        )
                        sd: dict = {}
                        for res in fi_results[:2]:
                            if isinstance(res, list):
                                for item in res:
                                    s = item.get("symbol", "")
                                    if s not in sd:
                                        sd[s] = {"foreign_net_buy": 0, "inst_net_buy": 0}
                                    sd[s]["foreign_net_buy"] += item.get("net_buy_qty", 0)
                        for res in fi_results[2:]:
                            if isinstance(res, list):
                                for item in res:
                                    s = item.get("symbol", "")
                                    if s not in sd:
                                        sd[s] = {"foreign_net_buy": 0, "inst_net_buy": 0}
                                    sd[s]["inst_net_buy"] += item.get("net_buy_qty", 0)

                        if len(sd) >= _MIN_SYMBOLS:
                            cache_dir = Path.home() / ".cache" / "ai_trader"
                            cache_dir.mkdir(parents=True, exist_ok=True)
                            # supply_demand 저장 (swing_screener LCI 폴백용)
                            (cache_dir / f"supply_demand_{today_str}.json").write_text(json.dumps(sd))
                            # supply_daily 저장 (SupplyScoreProvider 5일 누적용)
                            # 스키마 변환: foreign_net_buy→foreign, inst_net_buy→inst
                            sd_daily = {
                                sym: {"foreign": v.get("foreign_net_buy", 0), "inst": v.get("inst_net_buy", 0)}
                                for sym, v in sd.items()
                            }
                            (cache_dir / f"supply_daily_{today_str}.json").write_text(json.dumps(sd_daily))
                            _last_save_ts = time.time()
                            logger.info(
                                f"[수급캐시] 저장: {today_str} ({len(sd)}종목) "
                                f"— supply_demand + supply_daily 동시 저장"
                            )
                        else:
                            logger.debug(f"[수급캐시] {len(sd)}종목 < {_MIN_SYMBOLS} 기준 미달, 저장 스킵")
                    except Exception as e:
                        logger.warning(f"[수급캐시] 수집/저장 오류: {e}")
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.debug(f"[수급캐시] 루프 오류: {e}")
            await asyncio.sleep(60)

    async def run_daily_report_scheduler(self):
        """일일 레포트 스케줄러

        - 00:00: 일일 통계 초기화
        - 아침: 오늘의 추천 종목 레포트
        - 오후: 추천 종목 결과 레포트
        """
        bot = self.bot
        from ..analytics.daily_report import get_report_generator

        if not bot.report_generator:
            bot.report_generator = get_report_generator()

        from ..analytics.report_context import render_runtime_context
        bot.report_generator.runtime_context_provider = lambda: render_runtime_context(bot)
        report_helper = None
        if os.environ.get("TOSS_REPORT_API") == "1":
            # _supervised may enter this coroutine again after an error. A helper owns
            # one child/receipt attempt for the bot lifetime, so a closed instance is
            # deliberately rebound rather than silently replaced.
            if not hasattr(bot, "_toss_report_helper_client"):
                from ..data.providers.toss.report_helper import ReportHelperClient
                report_helper = ReportHelperClient(
                    enabled=lambda: bool(getattr(bot, "running", False))
                    and os.environ.get("TOSS_REPORT_API") == "1",
                )
                bot._toss_report_helper_client = report_helper
            else:
                report_helper = bot._toss_report_helper_client
            bot.report_generator.toss_report_prepare = report_helper.prepare_report

            def _report_quote(symbol):
                current = bot.report_generator._valid_report_cohort(date.today())
                if current is None:
                    return None
                return report_helper.get_report_quote(symbol, cohort=current)

            bot.report_generator.toss_quote_provider = _report_quote
        else:
            if hasattr(bot, "_toss_report_helper_client"):
                # 한 번이라도 helper 경로를 선택했다면 OFF 뒤에도 과거 supervisor
                # 주기 가격으로 되돌아가면 안 된다. close는 idempotent이며 실패해도
                # 아래 finally가 경계를 유지한다.
                report_helper = bot._toss_report_helper_client
                bot.report_generator.toss_report_prepare = None
                bot.report_generator.toss_quote_provider = lambda _symbol: None
            else:
                # helper를 한 번도 요청하지 않은 기존 설치만 supervisor를 호환용으로 쓴다.
                bot.report_generator.toss_quote_provider = lambda symbol: getattr(
                    getattr(bot, "_toss_shadow_supervisor", None),
                    "get_report_quote", lambda _symbol: None,
                )(symbol)

        sched_cfg = bot.config.get("kr", "scheduler") or {}
        morning_time_str = sched_cfg.get("morning_report_time", "08:00")
        evening_time_str = sched_cfg.get("evening_report_time", "17:00")
        morning_hour, morning_min = (int(x) for x in morning_time_str.split(":"))
        evening_hour, evening_min = (int(x) for x in evening_time_str.split(":"))

        # 이중 발송 방지
        _report_state_path = Path.home() / ".cache" / "ai_trader" / "report_state.json"

        def _load_report_state() -> dict:
            try:
                if _report_state_path.exists():
                    return json.loads(_report_state_path.read_text())
            except Exception:
                pass
            return {}

        def _save_report_state(state: dict):
            try:
                _report_state_path.parent.mkdir(parents=True, exist_ok=True)
                _report_state_path.write_text(json.dumps(state))
            except Exception:
                pass

        _rs = _load_report_state()
        _today_str = date.today().isoformat()

        last_us_market_report: Optional[date] = (
            date.fromisoformat(_rs.get("us_market_report", ""))
            if _rs.get("us_market_report") == _today_str else None
        )
        last_morning_report: Optional[date] = (
            date.fromisoformat(_rs.get("morning_report", ""))
            if _rs.get("morning_report") == _today_str else None
        )
        last_evening_report: Optional[date] = (
            date.fromisoformat(_rs.get("evening_report", ""))
            if _rs.get("evening_report") == _today_str else None
        )
        last_holiday_refresh_month: Optional[str] = None
        last_daily_reset: Optional[date] = None

        try:
            while bot.running:
                now = datetime.now()
                today = now.date()

                # 매월 25일 이후: 익월 휴장일 자동 갱신
                if now.day >= 25 and bot.kis_market_data:
                    next_month = (now.replace(day=1) + timedelta(days=32)).strftime("%Y%m")
                    if last_holiday_refresh_month != next_month:
                        try:
                            h = await bot.kis_market_data.fetch_holidays(next_month)
                            if h:
                                # 모듈 속성으로 최신 전역을 읽는다 (2026-08-04 P1 —
                                # from-import 스냅샷과 병합하면 직전 갱신분이 유실됐다)
                                set_kr_market_holidays(_engine_mod._kr_market_holidays | h)
                                logger.info(f"[휴장일] 익월({next_month}) 휴장일 {len(h)}일 추가 로드")
                            last_holiday_refresh_month = next_month
                        except Exception as e:
                            logger.warning(f"[휴장일] 익월 휴장일 갱신 실패: {e}")

                # 자정: 일일 통계 + 전략 상태 초기화
                if last_daily_reset != today:
                    if last_daily_reset is None:
                        try:
                            _stats = json.loads(bot.engine._DAILY_STATS_PATH.read_text())
                            if _stats.get("date") == today.isoformat():
                                logger.info(
                                    f"[DailyStats] 재시작 감지: 오늘 통계 복원 완료 "
                                    f"(daily_pnl={bot.engine.portfolio.daily_pnl:+,.0f}원) → 리셋 생략"
                                )
                                last_daily_reset = today
                        except Exception:
                            pass
                        # 장중 재시작 + 통계 파일 미복원(파손/유실) → 풀 리셋 강행 금지
                        # (2026-08-04 P0: 리셋이 일일손실 기준선을 0으로 만들고
                        #  진행 중이던 청산 주문까지 전량 취소하던 fail-open 경로)
                        _hm = datetime.now().hour * 100 + datetime.now().minute
                        if (last_daily_reset != today
                                and 850 <= _hm <= 1540
                                and today.weekday() < 5
                                and not is_kr_market_holiday(today)):
                            logger.critical(
                                "[DailyStats] 장중 재시작인데 오늘 통계 파일 복원 실패 — "
                                "풀 리셋/미체결 취소 생략 (fail-safe). daily_pnl은 "
                                "run_trader 기동 시 DB 백필값 유지"
                            )
                            # 미실현 기준선 보정 (2026-08-04 재리뷰 P1-1): 파일 미복원 시
                            # daily_start_unrealized_pnl=0으로 남아 보유 포지션의 누적
                            # 미실현 전체가 "오늘 손익"으로 계산 → 일일손실 한도 오발동.
                            # 새 거래일 장중 첫 기동(전일 파일)도 이 경로로 오므로 필수.
                            try:
                                _pf = bot.engine.portfolio
                                if _pf.daily_start_unrealized_pnl == 0 and _pf.positions:
                                    _pf.mark_daily_start()
                                    bot.engine._save_daily_stats()
                                    logger.warning(
                                        f"[DailyStats] 미실현 기준선 재설정: "
                                        f"{_pf.daily_start_unrealized_pnl:+,.0f}원 (기동 시점 기준)"
                                    )
                            except Exception as _ble:
                                logger.warning(f"[DailyStats] 기준선 보정 실패: {_ble}")
                            try:
                                await send_alert(
                                    "⚠️ [DailyStats] 오늘 통계 파일 미복원(전일 정지 또는 파손) — "
                                    "장중 리셋을 생략하고 미실현 기준선만 재설정했습니다. "
                                    "일일손실 집계 확인 필요"
                                )
                            except Exception:
                                pass
                            last_daily_reset = today

                if last_daily_reset != today:
                    try:
                        bot.engine.reset_daily_stats()
                        if bot.risk_manager:
                            bot.risk_manager.reset_daily_stats()

                        # 엔진 RiskManager 일일 상태 초기화
                        if bot.engine.risk_manager and hasattr(bot.engine.risk_manager, '_stop_loss_today'):
                            bot.engine.risk_manager._stop_loss_today.clear()

                        # 전략별 일일 상태 초기화
                        if bot.strategy_manager:
                            for name, strat in bot.strategy_manager.strategies.items():
                                if hasattr(strat, 'clear_gap_stocks'):
                                    strat.clear_gap_stocks()
                                if hasattr(strat, 'clear_oversold_stocks'):
                                    strat.clear_oversold_stocks()
                                if hasattr(strat, '_theme_entries'):
                                    strat._theme_entries.clear()
                                if hasattr(strat, '_active_themes'):
                                    strat._active_themes.clear()

                        # 전일 미체결 pending 주문 정리
                        if bot.broker:
                            try:
                                pending = await bot.broker.get_open_orders()
                                if pending:
                                    logger.info(f"[스케줄러] 전일 미체결 주문 {len(pending)}건 정리")
                                    for order in pending:
                                        try:
                                            await bot.broker.cancel_order(order.id)
                                        except Exception as cancel_err:
                                            logger.debug(f"주문 취소 실패 (무시): {cancel_err}")
                            except Exception as e:
                                logger.warning(f"[스케줄러] 미체결 주문 조회 실패 (무시): {e}")
                            # 브로커 내부 pending dict 정리
                            bot.broker._pending_orders.clear()
                            bot.broker._order_id_to_kis_no.clear()
                            bot.broker._order_id_to_orgno.clear()

                        # ExitManager 매도 pending 및 엔진 RiskManager pending 정리
                        bot._exit_pending_symbols.clear()
                        bot._exit_pending_timestamps.clear()
                        if bot.engine.risk_manager:
                            bot.engine.risk_manager._pending_orders.clear()
                            bot.engine.risk_manager._pending_quantities.clear()
                            bot.engine.risk_manager._pending_timestamps.clear()
                            bot.engine.risk_manager._pending_sides.clear()

                        # 엔진 주문 예약 현금 및 폴백 횟수 초기화
                        if hasattr(bot.engine, '_reserved_by_order'):
                            bot.engine._reserved_by_order.clear()
                        if hasattr(bot.engine, '_pending_fallback_count'):
                            bot.engine._pending_fallback_count.clear()
                        # 섹터 임시 맵 정리 (2026-08-04 P1 — 누수 잔여분 일일 청소)
                        if hasattr(bot.engine, '_pending_sector_map'):
                            bot.engine._pending_sector_map.clear()
                        if bot.engine.risk_manager:
                            if hasattr(bot.engine.risk_manager, '_reserved_by_order'):
                                bot.engine.risk_manager._reserved_by_order.clear()
                            if hasattr(bot.engine.risk_manager, '_pending_fallback_count'):
                                bot.engine.risk_manager._pending_fallback_count.clear()
                            if hasattr(bot.engine.risk_manager, '_pending_cancel_keep'):
                                bot.engine.risk_manager._pending_cancel_keep.clear()

                        # 거래 로거 일일 기록 플러시 및 초기화
                        trading_logger.flush()
                        trading_logger._daily_records.clear()

                        # 종목별 당일 진입 횟수 초기화
                        bot._daily_entry_count.clear()

                        # 청산 상태 로그 타임스탬프 초기화
                        if hasattr(bot, '_last_exit_status_log'):
                            bot._last_exit_status_log.clear()

                        # 주문 실패 알림 초기화
                        if hasattr(bot, '_order_fail_alerted'):
                            bot._order_fail_alerted.clear()

                        # 매도 차단 종목 + 스크리닝 쿨다운 초기화
                        bot._sell_blocked_symbols.clear()
                        bot._screening_signal_cooldown.clear()

                        last_daily_reset = today
                        logger.info("[스케줄러] 일일 통계 + 전략 상태 + pending 주문 + 거래로그 초기화 완료")
                    except Exception as e:
                        logger.error(f"[스케줄러] 일일 초기화 실패: {e}")

                # 공휴일(주말 포함)이면 레포트 스킵
                if is_kr_market_holiday(today):
                    await asyncio.sleep(60)
                    continue

                # 미국증시 마감 레포트 (07:00 ~ 07:15)
                if now.hour == 7 and 0 <= now.minute < 15:
                    if last_us_market_report != today:
                        logger.info("[레포트] 미국증시 마감 레포트 자료 준비 시작")
                        try:
                            await bot.report_generator.generate_us_market_report(
                                send_telegram=False, prepare_brief=True,
                            )
                            last_us_market_report = today
                            _save_report_state({
                                **_load_report_state(),
                                "us_market_report": today.isoformat(),
                            })
                        except Exception as e:
                            logger.error(f"[레포트] 미국증시 레포트 자료 준비 실패: {e}")

                # 아침 레포트
                if now.hour == morning_hour and morning_min <= now.minute < morning_min + 15:
                    if last_morning_report != today:
                        # US 오버나이트 시그널 사전 조회 (아침 레포트 전)
                        try:
                            us_md = getattr(bot, 'us_market_data', None)
                            if us_md:
                                signal = await us_md.get_overnight_signal()
                                if signal:
                                    sentiment = signal.get("sentiment", "neutral")
                                    indices = signal.get("indices", {})
                                    logger.info(f"[US 시그널] 시장 심리: {sentiment}")
                                    for name, info in indices.items():
                                        logger.info(f"[US 시그널]   {name}: {info.get('change_pct', 0):+.1f}%")
                                    sector_signals = signal.get("sector_signals", {})
                                    if sector_signals:
                                        boosted = [f"{t}({s.get('boost',0):+d})" for t, s in sector_signals.items()]
                                        logger.info(f"[US 시그널] 한국 테마 영향: {', '.join(boosted)}")
                        except Exception as e:
                            logger.warning(f"[US 시그널] 오버나이트 조회 실패: {e}")

                        logger.info("[레포트] 아침 추천 종목 레포트 자료 준비 시작")
                        try:
                            _routine_text = await bot.report_generator.generate_morning_report(
                                max_stocks=10,
                                send_telegram=False,
                            )
                            if _routine_text:
                                await record_report("morning_candidates", _routine_text)
                            last_morning_report = today
                            _save_report_state({
                                **_load_report_state(),
                                "morning_report": today.isoformat(),
                            })
                        except Exception as e:
                            logger.error(f"[레포트] 아침 레포트 자료 준비 실패: {e}")

                # 오후 결과 레포트
                if now.hour == evening_hour and evening_min <= now.minute < evening_min + 15:
                    if last_evening_report != today:
                        logger.info("[레포트] 오후 결과 레포트 자료 준비 시작")
                        try:
                            _routine_text = await bot.report_generator.generate_evening_report(
                                send_telegram=False,
                            )
                            if _routine_text:
                                await record_report("evening_candidates", _routine_text)
                            last_evening_report = today
                            _save_report_state({
                                **_load_report_state(),
                                "evening_report": today.isoformat(),
                            })
                        except Exception as e:
                            logger.error(f"[레포트] 오후 레포트 자료 준비 실패: {e}")

                        # 자산 스냅샷 저장
                        equity_tracker = bot.equity_tracker
                        if equity_tracker and not getattr(bot, '_last_equity_snapshot_date', None) == today:
                            try:
                                name_cache = {}
                                if hasattr(bot, 'dashboard') and bot.dashboard:
                                    name_cache = bot.dashboard.data_collector._build_name_cache()

                                db_stats = None
                                tj = bot.trade_journal
                                if tj and hasattr(tj, 'pool') and tj.pool:
                                    try:
                                        row = await tj.pool.fetchrow(
                                            "SELECT COUNT(*) as cnt, "
                                            "COALESCE(SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END), 0) as wins, "
                                            "COALESCE(SUM(pnl), 0) as total_pnl "
                                            "FROM trade_events WHERE event_type='SELL' AND event_time::date=$1",
                                            date.today(),
                                        )
                                        if row and row['cnt'] > 0:
                                            cnt = row['cnt']
                                            db_stats = {
                                                'trades_count': cnt,
                                                'win_rate': round(row['wins'] / cnt * 100, 1),
                                                'realized_pnl': float(row['total_pnl']),
                                            }
                                    except Exception as e:
                                        logger.debug(f"[자산추적] DB 통계 조회 실패: {e}")

                                equity_tracker.save_snapshot(
                                    bot.engine.portfolio, bot.trade_journal, name_cache, db_stats=db_stats
                                )
                                bot._last_equity_snapshot_date = today
                                logger.info("[자산추적] 일일 스냅샷 저장 완료")
                            except Exception as e:
                                logger.error(f"[자산추적] 스냅샷 저장 실패: {e}")

                        # 5일 누적 수급 스코어 갱신
                        if not getattr(bot, '_last_supply5d_date', None) == today:
                            try:
                                from ..data.providers.supply_score import SupplyScoreProvider
                                sp = SupplyScoreProvider()
                                await sp.ensure_loaded(force_refresh_today=True)
                                bot._last_supply5d_date = today
                                logger.info(
                                    f"[수급5일] 갱신 완료: "
                                    f"{len(sp._loaded_dates)}일치 데이터"
                                )
                            except Exception as _sp_e:
                                logger.warning(f"[수급5일] 갱신 실패: {_sp_e}")

                        # KIS 체결 기반 PnL 보정
                        if not getattr(bot, '_last_kis_sync_date', None) == today:
                            try:
                                from ..data.storage.trade_storage import sync_kis_journal
                                await sync_kis_journal(bot, close_day=True)
                            except Exception as e:
                                logger.error(f"[KIS동기화] 장 마감 후 동기화 실패: {e}")

                        # 거래 복기 리포트 생성
                        daily_reviewer = bot.daily_reviewer
                        if daily_reviewer and not getattr(bot, '_last_trade_report_date', None) == today:
                            try:
                                await daily_reviewer.generate_trade_report(bot.trade_journal)
                                bot._last_trade_report_date = today
                                logger.info("[거래리뷰] 일일 거래 복기 리포트 생성 완료")
                            except Exception as e:
                                logger.error(f"[거래리뷰] 거래 복기 리포트 생성 실패: {e}")

                await asyncio.sleep(60)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            # 삼키면 _supervised가 "정상 종료"로 간주해 재기동 불능 (2026-08-05 P1)
            logger.error(f"레포트 스케줄러 오류: {e}")
            raise
        finally:
            if report_helper is not None:
                try:
                    await report_helper.close()
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    logger.warning(f"[레포트] Toss helper 종료 실패: {e}")

    async def run_evolution_scheduler(self):
        """LLM 거래 리뷰 스케줄러 — 매일 20:30 LLM 종합평가 생성"""
        bot = self.bot
        # 실행 이력 영속화 (2026-08-04 P2) — 20:30~20:44 윈도우 내 재시작 시
        # LLM 종합평가·evolve() 중복 실행 방지 (weekly/post-exit과 동일 패턴)
        _evo_state_path = Path.home() / ".cache" / "ai_trader" / "evolution_state.json"
        last_review_date: Optional[date] = None
        try:
            if _evo_state_path.exists():
                _d = json.loads(_evo_state_path.read_text()).get("last_review_date")
                if _d:
                    last_review_date = date.fromisoformat(_d)
        except Exception:
            pass
        if last_review_date == date.today():
            # 재시작 전 오늘 이미 완료 — 정체 오탐 방지 (2026-09-14 리뷰 T4)
            _hb.record_success("kr_evolution_scheduler", note="재시작 전 완료 복원")

        def _persist_evo_date(d: date):
            try:
                _evo_state_path.write_text(json.dumps({"last_review_date": d.isoformat()}))
            except Exception:
                pass

        sched_cfg = bot.config.get("kr", "scheduler") or {}
        evo_time_str = sched_cfg.get("evolution_time", "20:30")
        evo_hour, evo_min = (int(x) for x in evo_time_str.split(":"))
        # 설정이 스케줄 시각의 단일 출처 — 하트비트 grace 판정도 같은 값을 쓴다 (2026-09-14 리뷰 T4)
        _hb.DAILY_SCHEDULE["kr_evolution_scheduler"] = (evo_hour, evo_min)

        try:
            while bot.running:
                now = datetime.now()
                today = now.date()

                if is_kr_market_holiday(today):
                    await asyncio.sleep(60)
                    continue

                if now.hour == evo_hour and evo_min <= now.minute < evo_min + 15:
                    if last_review_date != today:
                        _hb.record_attempt("kr_evolution_scheduler")
                        # 품질 검증 (evolve 직전)
                        try:
                            from ..core.evolution.quality_validator import QualityValidator
                            _qv_memory = None
                            if bot.engine and bot.engine.risk_manager and hasattr(bot.engine.risk_manager, '_trade_memory'):
                                _qv_memory = bot.engine.risk_manager._trade_memory
                            _qv = QualityValidator(trade_memory=_qv_memory)
                            _qv_stats = bot.risk_manager.get_risk_summary() if bot.risk_manager else {}
                            _qv_cv = None
                            if bot.engine and bot.engine.risk_manager and hasattr(bot.engine.risk_manager, '_cross_validator'):
                                _qv_cv = bot.engine.risk_manager._cross_validator.get_stats()
                            # portfolio_summary: 포지션 집중도 검증용
                            _qv_portfolio = None
                            if bot.engine and bot.engine.portfolio:
                                _pf = bot.engine.portfolio
                                _qv_portfolio = {
                                    "positions": [
                                        {
                                            "symbol": sym,
                                            "sector": pos.sector or "unknown",
                                            "pnl_pct": float(getattr(pos, "unrealized_pnl_pct", 0)),
                                        }
                                        for sym, pos in _pf.positions.items()
                                    ],
                                    "total_equity": float(getattr(_pf, "total_equity", 0)),
                                }
                            _qv_result = await _qv.run_daily_validation(
                                daily_stats=_qv_stats,
                                cross_validator_stats=_qv_cv,
                                portfolio_summary=_qv_portfolio,
                            )

                            # 2026-05-29: 전문가 출력 결과 텔레그램 알림
                            try:
                                _exp_block = _qv_result.get("expert_output", {})
                                if isinstance(_exp_block, dict) and _exp_block.get("today_count"):
                                    from src.utils.telegram import get_telegram_notifier
                                    _notifier = get_telegram_notifier()
                                    if _notifier:
                                        _level = _exp_block.get("level", "ok")
                                        _emoji = "✅" if _level == "ok" else ("⚠️" if _level == "warning" else "❌")
                                        _msg = (
                                            f"{_emoji} 일일 품질검증 — 전문가 시스템\n"
                                            f"━━━━━━━━━━━━━━━\n"
                                            f"현재 유효 의견: {_exp_block.get('today_count')}개\n"
                                            f"의견 평가값 평균: {_exp_block.get('avg_confidence', 0):.0%} (예측 정확도 아님)\n"
                                            f"BULL: {_exp_block.get('bull_count', 0)}명 / "
                                            f"BEAR: {_exp_block.get('bear_count', 0)}명\n"
                                            f"주간 발행: {_exp_block.get('weekly_total', 0)}건"
                                        )
                                        await record_report("expert_quality_daily", _msg)
                            except Exception as _exp_err:
                                logger.debug(f"[품질검증] 텔레그램 전송 실패: {_exp_err}")
                        except Exception as _qv_err:
                            logger.warning(f"[품질검증] 실행 실패 (무시): {_qv_err}")

                        # 모닝브리프 사후 평가 (2026-09-14 리뷰 요청5 — 낙관 브리프와
                        # 실제 장 결과의 대조를 누적 표본으로 남긴다)
                        _brief_eval_note = await self._run_morning_brief_evaluation(bot, today)

                        # counterfactual 추적 갱신 (2026-08-08 과제① — AI 게이트가
                        # 차단한 후보의 "만약 거래했다면" 수익률을 일일 추적)
                        try:
                            from ..analytics.counterfactual_tracker import (
                                get_counterfactual_tracker,
                            )
                            _cf = get_counterfactual_tracker()
                            await _cf.update(bot.broker)
                            # 주간 성적표는 토요일 후속복기 루프에서 발송 —
                            # 이 루프는 is_kr_market_holiday 게이트로 주말에 돌지 않음
                            # (최종 리뷰 P0: 여기 두면 영원히 미발송)
                        except Exception as _cf_err:
                            logger.debug(f"[CF추적] 갱신 실패 (무시): {_cf_err}")

                        # 팩터 버킷 노출 일일 스냅샷 (2026-08-19 —
                        # 초과 이벤트만으로는 캡 적정성 판단 불가, enforce 승격 근거용)
                        try:
                            if bot.engine and bot.engine.risk_manager:
                                bot.engine.risk_manager.log_factor_exposure_snapshot()
                        except Exception as _fx_err:
                            logger.debug(f"[리스크] 팩터 스냅샷 실패 (무시): {_fx_err}")

                        # 손절선 초과 방치 워치독 (2026-08-19 — 6월 부검 T2)
                        # 6월 sync_detected 청산 13건(코어 2건은 5~13일 방치) 재발 감시.
                        # 원인 계열(재시작 등록 누락·코어 파라미터 소실)은 8월 초 보강으로
                        # 해소됐으나, 청산 경로가 또 침묵할 경우를 잡는 최후 감시망.
                        # -12%는 최대 명목 손절(코어 10%, ATR 상한 8%)에 여유를 더한 값.
                        try:
                            _pf_wd = bot.engine.portfolio if bot.engine else None
                            if _pf_wd is not None:
                                # exit_exempt(자동매도 금지) 종목은 침묵이 사용자 지시 — 제외 (2026-09-03)
                                _breaches = [
                                    (s, p) for s, p in _pf_wd.positions.items()
                                    if float(getattr(p, "unrealized_pnl_pct", 0)) < -12.0
                                    and not (bot.exit_manager and bot.exit_manager.is_exit_exempt(s))
                                ]
                                if _breaches:
                                    _wd_lines = [
                                        f"  {s} {getattr(p, 'strategy', '?')} "
                                        f"{float(p.unrealized_pnl_pct):+.1f}%"
                                        for s, p in _breaches
                                    ]
                                    logger.warning(
                                        "[워치독] 손절선 초과 방치 의심 포지션 "
                                        f"{len(_breaches)}건:\n" + "\n".join(_wd_lines)
                                    )
                                    from src.utils.telegram import get_telegram_notifier
                                    _wd_notifier = get_telegram_notifier()
                                    if _wd_notifier:
                                        await _wd_notifier.send_message(
                                            "🚨 손절선 초과 방치 의심 (-12% 미만)\n"
                                            + "\n".join(_wd_lines)
                                            + "\n청산 경로 점검 필요 (exit_manager 등록 여부)"
                                        )
                        except Exception as _wd_err:
                            logger.debug(f"[워치독] 검사 실패 (무시): {_wd_err}")

                        daily_reviewer = bot.daily_reviewer
                        if daily_reviewer:
                            logger.info("[거래리뷰] LLM 종합평가 생성 시작...")

                            try:
                                result = await daily_reviewer.generate_llm_review(
                                    bot.trade_journal
                                )

                                assessment = result.get("assessment", "unknown")
                                trade_count = len(result.get("trade_reviews", []))
                                logger.info(
                                    f"[거래리뷰] LLM 평가 완료: "
                                    f"assessment={assessment}, "
                                    f"거래 {trade_count}건 복기"
                                )

                                last_review_date = today
                                _persist_evo_date(today)

                            except Exception as e:
                                logger.error(f"[거래리뷰] LLM 평가 생성 실패: {e}")
                                await self._send_error_alert(
                                    "ERROR",
                                    "LLM 거래 리뷰 생성 오류",
                                    traceback.format_exc()
                                )
                                last_review_date = today
                                _persist_evo_date(today)
                        else:
                            last_review_date = today
                            _persist_evo_date(today)

                        # 전략 진화 실행 (LLM 복기 직후)
                        # 가드레일: 1개 파라미터/5영업일+10건 평가/악화 시 즉시 롤백
                        if bot.strategy_evolver:
                            try:
                                evo_result = await bot.strategy_evolver.evolve(days=7)
                                evo_status = evo_result.get("status", "unknown")
                                if evo_status == "applied":
                                    _change = evo_result.get("change", {})
                                    logger.info(
                                        f"[진화] 파라미터 변경 적용: "
                                        f"{_change.get('strategy', '?')}.{_change.get('parameter', '?')} "
                                        f"{_change.get('old_value', '?')} → {_change.get('new_value', '?')}"
                                    )
                                elif evo_status == "rollback":
                                    logger.warning(f"[진화] 이전 변경 롤백: {evo_result.get('change', {})}")
                                elif evo_status == "keep":
                                    logger.info(f"[진화] 이전 변경 유지 확정")
                                elif evo_status == "waiting":
                                    logger.debug(f"[진화] 평가 대기 중: {evo_result.get('reason', '')}")
                                else:
                                    logger.debug(f"[진화] {evo_status}: {evo_result.get('reason', '')}")
                                # waiting/keep/applied/rollback/기타 상태 전부 정상 완료 — evolve() 자체가
                                # 성공적으로 반환했다는 뜻 (2026-09-14 리뷰 F5: 예외를 삼킨 뒤 무조건 beat 하던
                                # 경로 제거 — 아래 except 에서만 실패로 기록한다)
                                _hb.record_success("kr_evolution_scheduler", note=_brief_eval_note)
                            except Exception as evo_err:
                                logger.warning(f"[진화] 실행 실패 (무시): {evo_err}")
                                _hb.record_failure("kr_evolution_scheduler", str(evo_err))
                        else:
                            # strategy_evolver 미배선(설정으로 진화 비활성 또는 컴포넌트 미초기화)이어도
                            # 이 블록의 나머지(품질검증·CF추적·일일복기)는 정상 완료했다 — evolve() 부재
                            # 자체를 하트비트 실패로 확대하지 않는다 (F5 범위: 예외 삼킴만 제거)
                            _hb.record_success("kr_evolution_scheduler", note=_brief_eval_note)

                        # 실거래 KODEX200 초과수익 원장 (설계 A §4) — evolve 성공·실패·부재 모두 뒤, 자체 시한·예외 삼킴
                        await self._run_excess_return_step(bot, now)

                await asyncio.sleep(60)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            # 삼키면 _supervised가 "정상 종료"로 간주해 재기동 불능 (2026-08-05 P1)
            logger.error(f"거래 리뷰 스케줄러 오류: {e}")
            raise

    # 실거래 초과수익 원장 단계 시한 (설계 A §4 — 진화 뒤라 진화를 늦추지 않는다)
    _EXCESS_RETURN_TIMEOUT_SEC = 90   # 대사(쓰기 큐 대기 20초·체결 조회) + 원장 갱신

    async def _run_excess_return_step(self, bot, now: datetime) -> None:
        """[초과수익] 20:30 일일 갱신 — 측정 전용. 어떤 실패도 로그만 남기고 바깥 루프로 올리지 않는다.

        봇 TradeStorage 의 pool·브로커를 그대로 쓴다(별도 KIS 호출 주체·DB 연결을 만들지 않는다).
        pool 이 없거나 DB 가 비활성이면 디스크를 건드리기 전에 그날은 건너뛴다.
        """
        tj = getattr(bot, "trade_journal", None)
        pool = getattr(tj, "pool", None)
        broker = getattr(bot, "broker", None)
        if pool is None or getattr(tj, "_db_available", False) is not True or broker is None:
            logger.info("[초과수익] DB pool·브로커 없음 — 오늘 원장 갱신 건너뜀")
            return
        try:
            from ..analytics import excess_return as _er
            from ..utils.entry_risk import applied_sha
            await asyncio.wait_for(
                _er.run_daily_update(
                    broker=broker, fetch=pool.fetch,
                    out_dir=Path.home() / ".cache" / "ai_trader" / "excess_return",
                    root=Path(__file__).resolve().parents[2],
                    now=now, code_sha=applied_sha(),
                    # 기록 대사(§5-1) — execute 가 없는 pool 이면 대사 없이 1단계 경로로 돈다
                    execute=getattr(pool, "execute", None),
                    write_queue=getattr(tj, "_write_queue", None),
                ),
                self._EXCESS_RETURN_TIMEOUT_SEC,
            )
        except Exception as e:   # asyncio.TimeoutError 포함 — 바깥 raise 규칙에 닿지 않게
            logger.warning(f"[초과수익] 원장 갱신 실패 (무시): {type(e).__name__}: {e}")

    async def _send_excess_return_weekly_line(self) -> None:
        """[초과수익] 토요일 요약 한 줄 — summary.json 이 없으면 보내지 않는다(계산일이 줄에 들어가 옛 값이 드러난다)."""
        try:
            from ..analytics import excess_return as _er
            path = Path.home() / ".cache" / "ai_trader" / "excess_return" / "summary.json"
            if not path.is_file():
                logger.info("[초과수익] 요약 파일 없음 — 주간 한 줄 생략")
                return
            summary = json.loads(path.read_text(encoding="utf-8"))
            await record_report("excess_return_weekly", html.escape(_er.format_weekly_line(summary)))
        except Exception as e:
            logger.warning(f"[초과수익] 주간 한 줄 실패 (무시): {type(e).__name__}: {e}")

    async def run_weekly_rebalance_scheduler(self):
        """매주 토요일 00:00 전략 예산 리밸런싱

        last_rebalance_week를 디스크에 영속화 — 재시작 시 같은 주에 중복 실행되어
        한 밤에 3회 동방향 변경(rsi2 15→40%) 같은 과적합 사고 방지.
        """
        bot = self.bot
        rebalance_state_file = Path.home() / ".cache" / "ai_trader" / "last_rebalance.json"

        def _load_last_week() -> Optional[int]:
            try:
                if rebalance_state_file.exists():
                    with open(rebalance_state_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        return data.get("iso_week")
            except Exception as e:
                logger.warning(f"[리밸런싱] 상태 로드 실패: {e}")
            return None

        def _save_last_week(iso_year: int, iso_week: int):
            try:
                rebalance_state_file.parent.mkdir(parents=True, exist_ok=True)
                with open(rebalance_state_file, "w", encoding="utf-8") as f:
                    json.dump({
                        "iso_year": iso_year,
                        "iso_week": iso_week,
                        "saved_at": datetime.now().isoformat(),
                    }, f, ensure_ascii=False, indent=2)
            except Exception as e:
                logger.error(f"[리밸런싱] 상태 저장 실패: {e}")

        last_rebalance_week: Optional[int] = _load_last_week()
        if last_rebalance_week is not None:
            logger.info(f"[리밸런싱] 직전 실행 주차 복원: ISO week {last_rebalance_week}")

        try:
            while bot.running:
                now = datetime.now()

                if (now.weekday() == 5 and now.hour == 0
                        and 0 <= now.minute < 15):
                    iso_year, iso_week, _ = now.isocalendar()
                    if last_rebalance_week != iso_week:
                        logger.info("[리밸런싱] 주간 전략 예산 리밸런싱 실행")
                        try:
                            result = await bot.strategy_evolver.rebalance_strategy_allocation()
                            last_rebalance_week = iso_week
                            _save_last_week(iso_year, iso_week)

                            status = result.get("status", "unknown")
                            if status == "applied":
                                before = result.get("before", {})
                                after = result.get("after", {})
                                reasoning = result.get("reasoning", "")

                                lines = [
                                    "📊 <b>주간 전략 예산 리밸런싱</b>",
                                    "",
                                    "<b>■ 변경 내역</b>",
                                ]
                                all_keys = set(list(before.keys()) + list(after.keys()))
                                strat_names = {
                                    "momentum_breakout": "모멘텀",
                                    "sepa_trend": "SEPA",
                                    "rsi2_reversal": "RSI2",
                                    "strategic_swing": "전략스윙",
                                    "theme_chasing": "테마",
                                    "gap_and_go": "갭상승",
                                }
                                for k in sorted(all_keys):
                                    old_v = before.get(k, 0)
                                    new_v = after.get(k, 0)
                                    diff = new_v - old_v
                                    arrow = "🔼" if diff > 0 else "🔽" if diff < 0 else "➡️"
                                    display_name = strat_names.get(k, k)
                                    lines.append(
                                        f"  {arrow} {display_name}: "
                                        f"<b>{old_v:.0f}%</b> → <b>{new_v:.0f}%</b> "
                                        f"({diff:+.1f}%p)"
                                    )
                                if reasoning:
                                    lines.append(f"")
                                    lines.append(f"💡 <b>사유:</b> {reasoning}")

                                await record_report("weekly_allocation", "\n".join(lines))
                                logger.info(f"[리밸런싱] 완료: {status}")
                            elif status == "skipped":
                                reason = result.get("reason", "")
                                logger.info(f"[리밸런싱] 스킵: {reason}")
                            else:
                                reason = result.get("reason", "")
                                logger.warning(f"[리밸런싱] 결과: {status} - {reason}")

                        except Exception as e:
                            logger.error(f"[리밸런싱] 실행 오류: {e}")
                            await self._send_error_alert(
                                "ERROR", "주간 리밸런싱 오류",
                                traceback.format_exc()
                            )
                            last_rebalance_week = iso_week
                            _save_last_week(iso_year, iso_week)

                        # False Negative 분석 (주간 리밸런싱 후)
                        _fn_cfg = (bot.config.get("kr") or {}).get("llm_ops") or {}
                        if _fn_cfg.get("false_negative_analysis_enabled", True):
                            try:
                                await self._analyze_false_negatives()
                            except Exception as _fn_e:
                                logger.error(f"[FN분석] 오류: {_fn_e}")

                        # Wiki Lint (주간 헬스체크)
                        try:
                            _wiki = getattr(bot.engine.risk_manager, '_trade_wiki', None)
                            if _wiki:
                                _lint = await _wiki.lint()
                                logger.info(f"[Wiki Lint] 완료: {_lint.get('total_pages',0)}p, stale={len(_lint.get('stale_pages',[]))}")
                        except Exception as _wl_e:
                            logger.debug(f"[Wiki Lint] 오류 (무시): {_wl_e}")

                await asyncio.sleep(60)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            # 삼키면 _supervised가 "정상 종료"로 간주해 재기동 불능 (2026-08-05 P1)
            logger.error(f"주간 리밸런싱 스케줄러 오류: {e}")
            raise

    async def run_team_deliberation(self):
        """
        종목 단위 에이전트 팀 심의 — 장중 4회 (10:30 / 11:30 / 13:00 / 14:00).

        대상:
          - 매수 후보: 최근 스크리닝 상위 5
          - 보유 종목: 전체 재평가

        ⚠️ **shadow 단계** — 심의 결과를 기록·알림만 하고 주문은 내지 않는다.
        팀은 2026-08-02 신설이라 실전 데이터가 없고, 첫 통합 테스트에서
        P0 결함이 3건 나왔다. 규칙 #11을 shadow_mode로 시작했던 것과 같은 방식으로,
        며칠 관측해 판정 품질을 확인한 뒤 주문 경로에 연결한다.
        (2026-08-20 부분 승격: BUY 승인 + 고conviction verdicts는
        utils/team_conviction.py를 통해 신규 매수 사이징 부스트로만 소프트 반영 —
        주문 발행·차단 권한은 여전히 없음)

        결과: ~/.cache/ai_trader/team_verdicts/ + 대시보드 /engine + 텔레그램 요약
        """
        bot = self.bot
        team = getattr(bot, "trading_team", None)
        if team is None:
            return

        # 실행 시각 (분 단위 창으로 중복 방지)
        # 2026-08-03 슬롯 2→4 확대: 승격 기준 200표본까지 ~17영업일이 걸려
        #   관측 기간 단축 목적. ~12건/일 → ~24건/일, 200표본까지 ~8영업일.
        #   13:00은 13:50 자본활용률 체크·13:30 빈슬롯 윈도우와 겹치지 않는다
        #   (심의는 shadow라 주문 경로와 무관하지만, 로그 해석 혼선을 피한다).
        SLOTS = [(10, 30), (11, 30), (13, 0), (14, 0)]
        done_today: set = set()
        last_date = None

        try:
            while bot.running:
                now = datetime.now()

                if last_date != now.date():
                    done_today = set()
                    last_date = now.date()

                slot = next(
                    (s for s in SLOTS
                     if s[0] == now.hour and s[1] <= now.minute < s[1] + 10),
                    None,
                )
                if slot is None or slot in done_today:
                    await asyncio.sleep(60)
                    continue

                # 휴장일/장 마감이면 건너뛴다
                try:
                    if self._get_current_session() == MarketSession.CLOSED:
                        done_today.add(slot)
                        await asyncio.sleep(60)
                        continue
                except Exception:
                    pass

                done_today.add(slot)
                logger.info(f"[팀심의] {slot[0]:02d}:{slot[1]:02d} 슬롯 시작")

                try:
                    await self._run_team_deliberation_once(
                        slot=f"{slot[0]:02d}:{slot[1]:02d}"
                    )
                except Exception as e:
                    logger.error(f"[팀심의] 실행 오류: {e}", exc_info=True)

                await asyncio.sleep(60)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            # 삼키면 _supervised가 "정상 종료"로 간주해 재기동 불능 (2026-08-05 P1)
            logger.error(f"[팀심의] 스케줄러 오류: {e}", exc_info=True)
            raise

    async def _run_team_deliberation_once(self, slot: str = ""):
        """팀 심의 1회 실행 (후보 + 보유)

        slot: 심의 슬롯 라벨("10:30" 등). 같은 날 같은 종목이 여러 번 심의되므로
              원장·CF 소비자가 회차를 구분하려면 필요하다 (T11 계약 2.4).
        """
        bot = self.bot
        team = bot.trading_team

        # 오늘 대기 중인 조건부 진입계획 (종목당 1건) — 팀이 "지금 진입 가능한가"를
        # 실행 검증기와 **같은 계획**으로 판단하게 한다. 없으면 None (생성 금지).
        _plans_by_symbol = {}
        try:
            for _p in (getattr(getattr(bot, "batch_analyzer", None), "_pending", None) or []):
                _plans_by_symbol[_p.symbol] = _p.to_dict()
        except Exception as e:
            logger.warning(f"[팀심의] 대기 계획 수집 실패 (계획 없이 진행): {e}")

        # ── 1) 매수 후보 상위 5 ──
        # 스크리닝은 5분 주기라 심의 시점엔 지표가 이미 몇 분~수십 분 지난 값이다.
        # 그 시각을 함께 넘겨야 분석가가 신선도를 반영해 가중치를 낮출 수 있다.
        screened_at = getattr(bot, "_last_screened_at", None)

        # 지표 캐시 — 스크리너가 계산해 둔 값을 재사용한다 (추가 조회 없음).
        # 후보 객체에 indicators가 비어 있거나 보유 종목처럼 애초에 없는 경우의 보루.
        def _cached_indicators(sym: str):
            for holder in (getattr(bot, "batch_analyzer", None), bot):
                scr = getattr(holder, "_screener", None) or getattr(holder, "screener", None)
                cache = getattr(getattr(scr, "_indicators", None), "_cache", None)
                if isinstance(cache, dict):
                    got = cache.get(sym)
                    if got:
                        return dict(got)
            return None

        def _cached_indicators_at(sym: str):
            """지표 캐시의 **실제 계산 시각** (TechnicalIndicators._cache_ts).

            보유 재평가는 스크리닝 후보와 달리 `_last_screened_at` 이 자기 자료의 시각이
            아니다. 출처를 못 찾으면 now 로 채우지 않고 None 을 넘긴다 — 수집 시각으로
            신선도를 세탁하면 분석가가 오래된 지표를 새 자료로 오인한다 (C3).
            """
            for holder in (getattr(bot, "batch_analyzer", None), bot):
                scr = getattr(holder, "_screener", None) or getattr(holder, "screener", None)
                ts_map = getattr(getattr(scr, "_indicators", None), "_cache_ts", None)
                if isinstance(ts_map, dict):
                    got = ts_map.get(sym)
                    if got is not None:
                        return got
            return None

        def _indicators_of(obj, sym: str):
            """지표 추출 — 객체 → metadata → 스크리너 캐시 순

            ⚠️ 예전 코드는 `A or B if hasattr(s,'metadata') else None`이었다.
               파이썬은 이를 `(A or B) if hasattr(...) else None`으로 묶는다.
               SwingCandidate에는 metadata가 없으므로 **indicators를 갖고 있어도
               항상 None**이 됐고, 기술적 분석가가 "지표 없음"으로 전량 실패했다
               (2026-08-03 심의 9건 중 9건). 근거가 비면 Bull이 반대로 돌아서
               토론이 만장일치 반대(-40점)가 되고 매수가 원천 차단된다.
            """
            direct = getattr(obj, "indicators", None)
            if direct:
                return dict(direct)
            meta = getattr(obj, "metadata", None)
            if isinstance(meta, dict) and meta.get("indicators"):
                return dict(meta["indicators"])
            return _cached_indicators(sym)

        candidates = []
        screened = getattr(bot, "_last_screened", None) or []
        # 당일 갱신된 급락 감지기 상태만 넘긴다(전일 상태는 결측) — 팀 심의의 EntryPlan shadow
        # 검증이 주문 직전 검증기와 같은 급락 입력을 보게 한다 (T11 통합)
        try:
            _team_intraday_level = self._intraday_crash_snapshot()[0]
        except Exception:
            _team_intraday_level = None
        for s in screened[:5]:
            _sym = getattr(s, "symbol", "")
            _meta = getattr(s, "metadata", None)
            # 후보의 최신 가격은 스크리닝 시점 값이다 — 그 시각을 같이 넘긴다.
            # 가격 필드는 타입마다 다르다: ScreenedStock=price, SwingCandidate=entry_price.
            # (예전엔 운영에 없는 current_price/entry_price 만 봐서 항상 None 이었다)
            _price = None
            try:
                for _attr in ("current_price", "price", "entry_price"):
                    _raw_price = getattr(s, _attr, None)
                    if _raw_price is None:
                        continue
                    _price = float(_raw_price)
                    if _price <= 0:
                        _price = None
                    break
            except (TypeError, ValueError):
                _price = None
            # 시각은 종목별 실측(ScreenedStock.screened_at)이 우선, 없으면 사이클 시각.
            # 둘 다 없으면 None (now 로 채우지 않는다 — 신선도 세탁 금지).
            _price_at = getattr(s, "screened_at", None)
            if _price_at is None:
                _price_at = screened_at
            candidates.append({
                "symbol": _sym,
                "name": getattr(s, "name", ""),
                "indicators": _indicators_of(s, _sym),
                "indicators_as_of": screened_at,
                # ── T11: 팀 심의도 실행 검증기와 같은 계획·같은 호가를 본다 ──
                "slot": slot,
                "entry_plan": _plans_by_symbol.get(_sym),
                "current_price": _price,
                "quote_as_of": _price_at if _price is not None else None,
                # 급락 감지기 당일 상태 — 실행 검증기(INTRADAY_BLOCK)와 같은 입력 (통합 담당, R-B advisory)
                "intraday_level": _team_intraday_level,
                # 섹터를 반드시 넘겨야 한다 — cross_validator 규칙4(동일 섹터 과집중)는
                # `metadata.get("sector")`로만 동작해서, 없으면 집중 검사가 통째로 스킵된다.
                "sector": (getattr(s, "sector", None)
                           or (_meta.get("sector") if isinstance(_meta, dict) else None)),
            })
        candidates = [c for c in candidates if c["symbol"]]

        # ── 2) 보유 종목 전체(자동매도 금지 종목 제외) ──
        holdings = []
        _exempt_skipped = 0
        try:
            # bot에는 portfolio 속성이 없다 — engine.portfolio가 정본 (2026-08-04 P1)
            positions = bot.engine.portfolio.positions
            for sym, pos in list(positions.items()):
                # 자동매도 금지 종목은 심의 결과가 실행될 수 없다 — 하루 4번 토론만 돌리게 된다(2026-11-14 입력 진단)
                _em = getattr(bot, "exit_manager", None)
                if _em is not None and _em.is_exit_exempt(sym) is True:
                    _exempt_skipped += 1
                    continue
                pnl_pct = None
                try:
                    if pos.avg_price and float(pos.avg_price) > 0 and pos.current_price:
                        pnl_pct = ((float(pos.current_price) - float(pos.avg_price))
                                   / float(pos.avg_price) * 100)
                except (TypeError, ValueError, ZeroDivisionError):
                    pnl_pct = None
                holdings.append({
                    "symbol": sym,
                    "name": getattr(pos, "name", "") or sym,
                    # 보유 종목도 근거 없이 재평가하면 토론이 "정보 부족 → 반대"로
                    # 기울어 청산 쪽 판단이 왜곡된다. 캐시된 지표라도 실어 보낸다.
                    "indicators": _cached_indicators(sym),
                    # 지표의 실제 계산 시각 — 모르면 None (C3 / 인수 조건 §4 #3)
                    "indicators_as_of": _cached_indicators_at(sym),
                    "pnl_pct": pnl_pct,
                    "slot": slot,
                })
        except Exception as e:
            logger.warning(f"[팀심의] 보유 종목 수집 실패: {e}")

        if _exempt_skipped > 0:
            logger.info(f"[팀심의] 자동매도 금지 보유 {_exempt_skipped}종목은 재평가하지 않는다")
        if not candidates and not holdings:
            logger.info("[팀심의] 심의 대상 없음")
            return

        # 게이트 조회 — 기존 cross_validator 결과를 그대로 쓴다
        #   ⚠️ metadata를 비워 보내면 섹터 집중(규칙4)·지표 기반 규칙이 전부 스킵된다.
        #      후보별 섹터/지표를 실어 보내야 게이트가 실제로 동작한다.
        _meta_by_symbol = {
            c["symbol"]: {
                "sector": c.get("sector"),
                "indicators": c.get("indicators") or {},
            }
            for c in candidates
        }

        async def gate_checker(symbol: str, stance: str):
            # _cross_validator는 engine이 아니라 engine.risk_manager 소유 (2026-08-04 P1
            # — 오참조로 모든 후보가 gate_unavailable 차단 기록되어 shadow 표본이 무효였다)
            _rm = getattr(getattr(bot, "engine", None), "risk_manager", None)
            cv = getattr(_rm, "_cross_validator", None)
            if cv is None:
                # 게이트를 확인할 수 없으면 보수적으로 차단 (PM이 미분류로 거부)
                return (False, ["gate_unavailable"], "cross_validator 미연결")
            try:
                regime = getattr(bot.engine, "_market_regime", "neutral")
                meta = _meta_by_symbol.get(symbol) or {}
                passed, adj_score, reason = cv.validate(
                    symbol=symbol, side="buy", strategy="team",
                    score=70.0, metadata=meta, market_regime=regime,
                    # 팀 심의는 shadow 조회 — 실거래 일일 통계(_stats) 오염 방지
                    count_stats=False,
                )
                return (bool(passed), [] if passed else ["G2_cross"], reason or "")
            except Exception as e:
                return (False, ["gate_error"], str(e))

        results = []
        if candidates:
            logger.info(f"[팀심의] 매수 후보 {len(candidates)}종목 심의")
            results += await team.deliberate_many(
                candidates, holding=False, gate_checker=gate_checker
            )
        if holdings:
            logger.info(f"[팀심의] 보유 {len(holdings)}종목 재평가")
            results += await team.deliberate_many(holdings, holding=True)

        # ── 2.5) 포트폴리오 배분 ──────────────────────────────
        # 종목별 심의는 서로를 보지 못한다. 같은 배치에서 동시에 승인된 건들의
        # 섹터 집중·총 익스포저·잔여 슬롯을 여기서 한 번에 적용한다.
        # (cross_validator의 섹터 규칙은 '이미 보유 중'만 세므로 동시 승인분을 못 막는다)
        alloc_plan = None
        try:
            from ..agents.allocator import get_allocator
            allocator = get_allocator(
                risk_manager=getattr(bot, "risk_manager", None),
                portfolio=getattr(getattr(bot, "engine", None), "portfolio", None),
            )
            _daily_used = 0
            try:
                _rm = getattr(bot, "risk_manager", None)
                _daily_used = int(getattr(_rm, "_daily_new_buys", 0) or 0)
            except (TypeError, ValueError):
                _daily_used = 0

            alloc_plan = allocator.allocate(results, daily_buys_used=_daily_used)
            for note in alloc_plan.notes:
                logger.info(f"[팀심의] 배분 상태: {note}")
        except Exception as e:
            logger.error(f"[팀심의] 포트폴리오 배분 실패: {e}", exc_info=True)

        # ── 3) 요약 알림 ──
        buys = [v for v in results
                if v.decision and v.decision.approved
                and v.decision.stance.value == "buy"]
        sells = [v for v in results
                 if v.decision and v.decision.approved
                 and v.decision.stance.value == "sell"]
        overrides = [v for v in results if v.decision and v.decision.overrode_gate]

        logger.info(
            f"[팀심의] 완료 — 총 {len(results)}건 "
            f"(매수판정 {len(buys)}, 매도판정 {len(sells)}, 오버라이드 {len(overrides)})"
        )

        try:
            lines = [f"🧑‍💼 에이전트 팀 심의 ({datetime.now():%H:%M}) — shadow"]
            lines.append(f"심의 {len(results)}건 / 매수판정 {len(buys)} / 매도판정 {len(sells)}")
            for v in (buys + sells)[:6]:
                d = v.decision
                lines.append(
                    f"· {html.escape(v.name or v.symbol)} {d.stance.value.upper()} "
                    f"×{d.size_multiplier} — {html.escape((v.debate.summary if v.debate else '')[:60])}"
                )
            if overrides:
                lines.append(f"⚠️ 게이트 오버라이드 {len(overrides)}건")

            # 배분 결과 — 팀이 승인해도 포트폴리오 제약에 걸리면 여기서 잘린다
            if alloc_plan is not None:
                lines.append(
                    f"— 배분: 승인 {len(alloc_plan.approved)} / "
                    f"거부 {len(alloc_plan.rejected)} "
                    f"(예산 {alloc_plan.total_budget_krw:,.0f}원)"
                )
                for a in alloc_plan.approved[:5]:
                    lines.append(f"  ✅ {html.escape(a.name or a.symbol)} {a.budget_krw:,.0f}원 ×{a.size_multiplier:.2f}")
                for r in alloc_plan.rejected[:5]:
                    # 거부 사유에 '0 < 200,000' 등 원시 '<' 포함 가능 — HTML 파싱 깨짐 방지
                    lines.append(f"  ⛔ {html.escape(r.name or r.symbol)} — {html.escape(r.reason[:50])}")

            lines.append("※ shadow 단계 — 주문 미실행, 기록·검증 목적")
            await record_report("team_shadow", "\n".join(lines))
        except Exception as e:
            logger.warning(f"[팀심의] 알림 실패: {e}")

    async def run_post_exit_review_scheduler(self):
        """매주 토요일 09:30~09:44 KST 매도 후속 복기

        최근 30일 매도 거래의 매도 후 추세를 추적해 전략 개선 인사이트 추출.
        - 표본별 현재가 조회 → 매도후 변동률 계산
        - 전략 × exit_type 매트릭스 집계
        - GPT-5.4(STRATEGY_ANALYSIS)로 인과 분석
        - Wiki 페이지 작성 (다음 weekly rebalance LLM 컨텍스트로 흡수)
        - 텔레그램 리포트
        """
        bot = self.bot
        state_file = Path.home() / ".cache" / "ai_trader" / "last_post_exit_review.json"

        def _load_last_week() -> Optional[int]:
            try:
                if state_file.exists():
                    with open(state_file, "r", encoding="utf-8") as f:
                        return json.load(f).get("iso_week")
            except Exception as e:
                logger.warning(f"[후속복기] 상태 로드 실패: {e}")
            return None

        def _save_last_week(iso_year: int, iso_week: int):
            try:
                state_file.parent.mkdir(parents=True, exist_ok=True)
                with open(state_file, "w", encoding="utf-8") as f:
                    json.dump({
                        "iso_year": iso_year,
                        "iso_week": iso_week,
                        "saved_at": datetime.now().isoformat(),
                    }, f, ensure_ascii=False, indent=2)
            except Exception as e:
                logger.error(f"[후속복기] 상태 저장 실패: {e}")

        last_run_week: Optional[int] = _load_last_week()
        if last_run_week is not None:
            logger.info(f"[후속복기] 직전 실행 주차 복원: ISO week {last_run_week}")

        try:
            while bot.running:
                now = datetime.now()

                # 토요일 09:30~09:44 (weekly_rebalance 00:00 + KIS API 폭주 회피 위해 09:30 이후)
                if (now.weekday() == 5 and now.hour == 9
                        and 30 <= now.minute < 45):
                    iso_year, iso_week, _ = now.isocalendar()
                    if last_run_week != iso_week:
                        logger.info("[후속복기] 주간 매도 후속 복기 실행")
                        try:
                            from ..analytics.post_exit_review import PostExitReviewer
                            reviewer = PostExitReviewer(
                                trade_journal=bot.trade_journal,
                                broker=bot.broker,
                            )
                            report = await reviewer.run_weekly()
                            last_run_week = iso_week
                            _save_last_week(iso_year, iso_week)

                            # AI 게이트 counterfactual 주간 성적표 (2026-08-08 —
                            # 토요일에 도는 이 루프에서 발송; 저녁 잡은 주말 미동작)
                            try:
                                from ..analytics.counterfactual_tracker import (
                                    get_counterfactual_tracker,
                                )
                                _cf = get_counterfactual_tracker()
                                await _cf.update(bot.broker)
                                _cf_summary = _cf.summary()
                                from src.utils.telegram import get_telegram_notifier
                                _cf_notifier = get_telegram_notifier()
                                if _cf_notifier and _cf_summary:
                                    await record_report("counterfactual_weekly",
                                        "📐 AI 게이트 counterfactual 주간 성적표\n"
                                        "━━━━━━━━━━━━━━━\n"
                                        f"{_cf_summary}\n"
                                        "※ '5일 뒤 하락 적중' = 차단이 손실을 막은 비율"
                                    )
                            except Exception as _cf_err:
                                logger.debug(f"[CF추적] 주간 성적표 실패 (무시): {_cf_err}")

                            # 주간 TCA 체결 비용 요약 (2026-08-08 후속 과제② —
                            # 결정가 대비 슬리피지, tca.jsonl 기반)
                            try:
                                from ..analytics.tca import tca_summary
                                _tca_msg = tca_summary(days=7, market="KR")
                                from src.utils.telegram import get_telegram_notifier
                                _tca_notifier = get_telegram_notifier()
                                if _tca_notifier and _tca_msg:
                                    await record_report("tca_weekly",
                                        "🧾 주간 TCA 체결 비용 (전략/방향, +bps = 불리)\n"
                                        "━━━━━━━━━━━━━━━\n"
                                        f"{_tca_msg}\n"
                                        "※ SELL 지정가는 0 근처가 정상 (음수 = 가격 개선)"
                                    )
                            except Exception as _tca_err:
                                logger.debug(f"[TCA] 주간 요약 실패 (무시): {_tca_err}")

                            # 주간 약점 마이닝 + 게이트 반사실 재생 (2026-08-10
                            # 하네스 Phase 1 — 원장 기반 실패 군집 + calibration)
                            _wm_failures = []
                            try:
                                from ..analytics.weakness_miner import (
                                    format_summary, mine,
                                )
                                _wm_failures = mine(days=30)
                                _wm_msg = format_summary(_wm_failures)
                                from src.utils.telegram import get_telegram_notifier
                                _wm_notifier = get_telegram_notifier()
                                if _wm_notifier and _wm_msg:
                                    await record_report("weakness_weekly",
                                        "🔍 주간 약점 마이닝 (원장 검증자 기반)\n"
                                        "━━━━━━━━━━━━━━━\n"
                                        f"{_wm_msg}\n"
                                        "※ 표본 5+ & 최근 14일 패턴은 진화 트리거 후보"
                                    )
                            except Exception as _wm_err:
                                logger.debug(f"[약점마이너] 주간 실행 실패 (무시): {_wm_err}")

                            # ACE Reflector+Curator (2026-08-10 Phase 2):
                            # 주간 실패 집계 → 교훈 통계 갱신 + 상태 전이
                            try:
                                from ..core.evolution.lesson_store import get_lesson_store
                                _ls = get_lesson_store()
                                for _f in (_wm_failures or []):
                                    _ls.upsert(
                                        pattern=_f["pattern"],
                                        mechanism=_f["mechanism"],
                                        strategy=_f["strategy"],
                                        regime=_f["regime"],
                                        sample_size=_f["sample_size"],
                                        effect_size=_f["effect_size"],
                                    )
                                _moved = _ls.curate()
                                if _moved.get("activated") or _moved.get("deprecated"):
                                    logger.info(f"[교훈스토어] curate: {_moved}")
                            except Exception as _ls_err:
                                logger.debug(f"[교훈스토어] 주간 갱신 실패 (무시): {_ls_err}")

                            try:
                                from ..core.evolution.gate_replay import run_due_replays
                                _gr_msg = await run_due_replays()
                                if _gr_msg:
                                    from src.utils.telegram import get_telegram_notifier
                                    _gr_notifier = get_telegram_notifier()
                                    if _gr_notifier:
                                        await record_report("gate_replay_weekly",
                                            "🎯 게이트 반사실 재생 (예측력 검증)\n"
                                            "━━━━━━━━━━━━━━━\n"
                                            f"{_gr_msg}"
                                        )
                            except Exception as _gr_err:
                                logger.debug(f"[게이트재생] 주간 실행 실패 (무시): {_gr_err}")

                            # Phase 3 shadow 리포트 3종 (2026-08-10 — 관측 전용,
                            # 주문·설정 불변): 전문가 calibration / bandit 배분 제안 /
                            # REGIME_EXIT shadow 제안
                            try:
                                from ..analytics.shadow_lab import (
                                    bandit_shadow_report, expert_calibration_report,
                                )
                                _sl_parts = []
                                _ec = await expert_calibration_report(bot.broker)
                                if _ec:
                                    _sl_parts.append(
                                        "👥 전문가 bias 5일 적중률 (KODEX200 기준)\n" + _ec
                                    )
                                _bs = bandit_shadow_report()
                                if _bs:
                                    _sl_parts.append(
                                        "🎰 bandit shadow 배분 제안 (적용 없음)\n" + _bs
                                    )
                                # REGIME_EXIT shadow: 체제별 이익 반납 패턴 → 제안만
                                _re_lines = [
                                    f"· REGIME_EXIT[{_f['regime']}] trailing 축소 검토 "
                                    f"(이익반납 n={_f['sample_size']}, "
                                    f"손실합 {_f['loss_sum']:+,.0f}원)"
                                    for _f in (_wm_failures or [])
                                    if _f.get("pattern") == "exit_profit_giveback"
                                    and _f.get("sample_size", 0) >= 5
                                ]
                                if _re_lines:
                                    _sl_parts.append(
                                        "⚙️ REGIME_EXIT shadow 제안 (적용 없음)\n"
                                        + "\n".join(_re_lines)
                                    )
                                # 2026-09-05: 발송/미저장/실패를 INFO·WARNING으로 — 승격점검(8/30)과 동일.
                                # calibration의 KIS 가격 조회가 거절되면 리포트 전체가 조용히 빠졌다.
                                if _sl_parts:
                                    from src.utils.telegram import get_telegram_notifier
                                    _sl_notifier = get_telegram_notifier()
                                    if _sl_notifier:
                                        _sl_sent = await record_report("shadow_lab_weekly",
                                            "🧪 주간 shadow 리포트 (하네스 Phase 3)\n"
                                            "━━━━━━━━━━━━━━━\n"
                                            + "\n\n".join(_sl_parts)
                                        )
                                        logger.info(
                                            f"[shadow-lab] 주간 리포트 저장 {'완료' if _sl_sent else '실패'}: "
                                            f"{len(_sl_parts)}개 섹션 ({', '.join(_p.split(chr(10))[0][:12] for _p in _sl_parts)})"
                                        )
                                    else:
                                        logger.warning("[shadow-lab] notifier 없음 — 미저장")
                                else:
                                    logger.info("[shadow-lab] 주간 리포트 표본 없음 — 미저장")
                            except Exception as _sl_err:
                                logger.warning(f"[shadow-lab] 주간 리포트 실패 (무시): {_sl_err}")

                            # 섀도우 승격 기준 주간 점검 (2026-08-20 — 기준 충족 시
                            # 🚀 마커로 통보, 승격 실행은 사용자 지시로 진행)
                            # 2026-08-30: 실행/발송 로그를 INFO로 — 텔레그램 성공이
                            # DEBUG뿐이라 "발송됐는지"를 저널로 확인 불가했던 문제
                            try:
                                from ..analytics.shadow_lab import promotion_readiness_report
                                _pr = await promotion_readiness_report()
                                if _pr:
                                    from src.utils.telegram import get_telegram_notifier
                                    _pr_notifier = get_telegram_notifier()
                                    if _pr_notifier:
                                        _pr_sent = await record_report("promotion_weekly",
                                            "📋 주간 승격 기준 점검\n"
                                            "━━━━━━━━━━━━━━━\n" + _pr
                                        )
                                        logger.info(
                                            f"[승격점검] 주간 리포트 저장 "
                                            f"{'완료' if _pr_sent else '실패'}: "
                                            + _pr.replace("\n", " | ")
                                        )
                                    else:
                                        logger.warning("[승격점검] notifier 없음 — 미저장")
                            except Exception as _pr_err:
                                logger.warning(f"[승격점검] 주간 실행 실패 (무시): {_pr_err}")

                            # 수확 shadow 주간 성과 (2026-08-13 G4 관측 — 가상 원장)
                            # 2026-08-16: 청산 0건이어도 항상 발송한다 — 무소식이면
                            # "표본 미도달"인지 "스캐너 정지"인지 구분할 수 없었다.
                            try:
                                from ..strategies.harvest_shadow import weekly_progress
                                from src.utils.telegram import get_telegram_notifier
                                _hs_notifier = get_telegram_notifier()
                                _hs_text = weekly_progress()
                                if _hs_notifier:
                                    _hs_sent = await record_report("harvest_weekly", _hs_text)
                                    logger.info(
                                        f"[수확shadow] 주간 요약 저장 {'완료' if _hs_sent else '실패'}: "
                                        + " | ".join(_hs_text.splitlines()[2:5])
                                    )
                                else:
                                    logger.warning("[수확shadow] notifier 없음 — 주간 요약 미저장")
                            except Exception as _hs_err:
                                logger.warning(f"[수확shadow] 주간 요약 실패 (무시): {_hs_err}")

                            if report.get("status") in {"ok", "no_quotes"}:
                                msg = report.get("telegram_message", "")
                                if msg:
                                    sent = await record_report("post_exit_weekly", msg)
                                    if sent:
                                        logger.info(
                                            f"[후속복기] 보고 요약 입력 저장 완료: "
                                            f"상태={report.get('status')}, 표본={report.get('samples')}"
                                        )
                                    else:
                                        logger.warning(
                                            f"[후속복기] 보고 요약 입력 저장 실패: "
                                            f"상태={report.get('status')}, 표본={report.get('samples')}"
                                        )
                                else:
                                    logger.warning(
                                        f"[후속복기] 발송할 보고 본문 없음: {report.get('status')}"
                                    )
                                logger.info(
                                    f"[후속복기] 완료: 상태={report.get('status')}, 표본={report.get('samples')}, "
                                    f"저장={report.get('saved_path')}"
                                )
                            else:
                                logger.warning(
                                    f"[후속복기] 결과: {report.get('status')} "
                                    f"({report.get('error') or report.get('reason') or ''})"
                                )

                            # Phase 2: 모니터링 체크포인트 자동 검증 (post-exit 직후)
                            try:
                                from ..analytics.monitoring_runner import MonitoringRunner
                                _mr = MonitoringRunner()
                                _mr_result = await _mr.run_weekly()
                                if _mr_result.get("status") == "ok":
                                    _mr_msg = _mr.format_telegram(_mr_result)
                                    if _mr_msg:
                                        await record_report("monitoring_weekly", _mr_msg)
                                    logger.info(
                                        f"[모니터링] 완료: 체크포인트={_mr_result.get('checkpoints_count')}, "
                                        f"SQL={_mr_result.get('sql_executed')}"
                                    )
                                else:
                                    logger.info(f"[모니터링] 결과: {_mr_result.get('status')}")
                            except Exception as _mr_e:
                                logger.error(f"[모니터링] 자동 검증 실패: {_mr_e}")
                                try:
                                    await self._send_error_alert(
                                        "WARN", "주간 모니터링 자동 검증 실패",
                                        traceback.format_exc()
                                    )
                                except Exception:
                                    pass

                            # 게이트 성능 분석 (2026-08-02~)
                            # post-exit가 "판 뒤 올랐나"를 본다면, 이건 "막은 게 옳았나"를 본다.
                            # 차단 신호의 20영업일 사후 수익률로 게이트별 유효성을 측정한다.
                            try:
                                from ..analytics.gate_performance import (
                                    get_gate_analyzer, GatePerformanceAnalyzer,
                                )
                                _ga = get_gate_analyzer()
                                _ga_result = await _ga.analyze()
                                if not _ga_result.get("error"):
                                    _ga_msg = GatePerformanceAnalyzer.format_report(_ga_result)
                                    if _ga_msg:
                                        await record_report("gate_weekly", _ga_msg)
                                    logger.info(
                                        f"[게이트분석] 완료: 분석={_ga_result.get('total_analyzed')}건, "
                                        f"게이트={len(_ga_result.get('gates', {}))}종"
                                    )
                                else:
                                    logger.info(f"[게이트분석] 결과: {_ga_result.get('error')}")
                            except Exception as _ga_e:
                                logger.error(f"[게이트분석] 실행 실패: {_ga_e}")

                            # 실거래 KODEX200 초과수익 한 줄 (설계 A §7) — 자체 try, 실패는 로그만
                            await self._send_excess_return_weekly_line()
                        except Exception as e:
                            logger.error(f"[후속복기] 실행 오류: {e}")
                            await self._send_error_alert(
                                "ERROR", "주간 매도 후속 복기 오류",
                                traceback.format_exc()
                            )
                            last_run_week = iso_week
                            _save_last_week(iso_year, iso_week)

                await asyncio.sleep(60)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            # 삼키면 _supervised가 "정상 종료"로 간주해 재기동 불능 (2026-08-05 P1)
            logger.error(f"매도 후속 복기 스케줄러 오류: {e}")
            raise

    async def _send_weekly_principles_report(self):
        """주차별 시도 기록 이후에만 호출한다."""
        bot = self.bot
        from ..core.evolution.trading_principles import TradingPrinciplesManager
        _tp_memory = None
        _tp_llm = None
        if bot.engine and bot.engine.risk_manager:
            _tp_memory = getattr(bot.engine.risk_manager, '_trade_memory', None)
        from ..utils.llm import get_llm_manager
        _tp_llm = get_llm_manager()
        _tpm = TradingPrinciplesManager(trade_memory=_tp_memory, llm_manager=_tp_llm)
        _tp_report = await _tpm.generate_weekly_report()
        _tpm.save_report(_tp_report)
        await record_report("principles_weekly", _tp_report)
        logger.info("[거래원칙] 주간 리포트 생성 + 텔레그램 전송 완료")

    async def run_log_cleanup(self):
        """로그/캐시 정리 스케줄러 — 매일 00:05"""
        bot = self.bot
        try:
            while bot.running:
                now = datetime.now()

                if now.hour == 0 and 5 <= now.minute < 10:
                    # 주간 보고만 토요일·주차당 한 번 시도. 로그 정리는 매일 수행.
                    try:
                        from ..analytics.report_context import claim_weekly_report
                        claimed = claim_weekly_report(now, Path.home() / ".cache" / "ai_trader" / "report_attempts")
                        if claimed:
                            await self._send_weekly_principles_report()
                    except Exception as _tp_e:
                        logger.warning(f"[거래원칙] 주간 리포트 실패 (무시): {_tp_e}")

                    try:
                        log_base = Path(__file__).parent.parent.parent / "logs"
                        cleanup_old_logs(str(log_base), max_days=7)
                        cleanup_old_cache(max_days=7)
                        logger.info("[스케줄러] 로그/캐시 정리 완료")
                    except Exception as e:
                        logger.error(f"[스케줄러] 로그 정리 오류: {e}")

                    await asyncio.sleep(600)
                else:
                    await asyncio.sleep(60)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            # 삼키면 _supervised가 "정상 종료"로 간주해 재기동 불능 (2026-08-05 P1)
            logger.error(f"로그 정리 스케줄러 오류: {e}")
            raise

    async def run_stock_master_refresh(self):
        """종목 마스터 갱신 스케줄러 — 매일 18:00"""
        bot = self.bot
        kr_cfg = bot.config.get("kr") or {}
        sm_cfg = kr_cfg.get("stock_master", bot.config.get("stock_master") or {})
        if not sm_cfg.get("enabled", True):
            logger.info("[종목마스터] 비활성화됨 (stock_master.enabled=false)")
            return

        refresh_time_str = sm_cfg.get("refresh_time", "18:00")
        skip_weekends = sm_cfg.get("skip_weekends", True)
        refresh_hour, refresh_min = (int(x) for x in refresh_time_str.split(":"))
        alert_threshold = sm_cfg.get("alert_on_consecutive_failures", 3)

        last_refresh_date: Optional[date] = None
        consecutive_failures = 0

        try:
            while bot.running:
                now = datetime.now()
                today = now.date()

                if skip_weekends and now.weekday() >= 5:
                    await asyncio.sleep(60)
                    continue

                if (now.hour == refresh_hour
                        and refresh_min <= now.minute < refresh_min + 15
                        and last_refresh_date != today):
                    try:
                        logger.info("[종목마스터] 일일 갱신 시작...")
                        stats = await bot.stock_master.refresh_master()
                        if stats and stats.get("stale"):   # 기존 목록으로 버티는 중 — 연속되면 아래에서 알린다
                            raise RuntimeError(f"편입 자료 부족, 기존 값 유지: {stats['stale']}")
                        if stats:
                            logger.info(
                                f"[종목마스터] 갱신 완료: "
                                f"전체={stats.get('total', 0)}, "
                                f"KOSPI200={stats.get('KOSPI200', 0)}, "
                                f"KOSPI500={stats.get('KOSPI500', 0)}, "
                                f"KOSDAQ150={stats.get('KOSDAQ150', 0)}"
                            )
                            consecutive_failures = 0
                        last_refresh_date = today
                    except Exception as e:
                        logger.error(f"[종목마스터] 갱신 오류: {e}")
                        consecutive_failures += 1
                        last_refresh_date = today

                        if consecutive_failures >= alert_threshold:
                            await self._send_error_alert(
                                "WARNING",
                                f"종목 마스터 {consecutive_failures}일 연속 갱신 실패",
                                f"마지막 오류: {str(e)}\n"
                                f"임계값: {alert_threshold}일\n"
                                f"종목 데이터가 오래되었을 수 있습니다."
                            )

                await asyncio.sleep(60)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            # 삼키면 _supervised가 "정상 종료"로 간주해 재기동 불능 (2026-08-05 P1)
            logger.error(f"[종목마스터] 스케줄러 오류: {e}")
            raise

    async def run_daily_candle_refresh(self):
        """일봉 데이터 갱신 스케줄러 — 장 마감 후(15:40, 20:40)"""
        bot = self.bot
        sched_cfg = bot.config.get("kr", "scheduler") or {}
        refresh_times = sched_cfg.get("candle_refresh_times", ["15:40", "20:40"])
        max_symbols_per_run = sched_cfg.get("candle_refresh_max_symbols", 50)
        skip_weekends = sched_cfg.get("candle_refresh_skip_weekends", True)

        refresh_schedule = []
        for time_str in refresh_times:
            hour, minute = (int(x) for x in time_str.split(":"))
            refresh_schedule.append((hour, minute))

        last_refresh_date: Optional[date] = None
        last_refresh_hour: Optional[int] = None

        try:
            while bot.running:
                now = datetime.now()
                today = now.date()

                if is_kr_market_holiday(today):
                    await asyncio.sleep(60)
                    continue

                if skip_weekends and now.weekday() >= 5:
                    await asyncio.sleep(60)
                    continue

                for refresh_hour, refresh_min in refresh_schedule:
                    if (now.hour == refresh_hour
                            and refresh_min <= now.minute < refresh_min + 10
                            and (last_refresh_date != today or last_refresh_hour != refresh_hour)):
                        try:
                            logger.info(f"[일봉갱신] {refresh_hour:02d}:{refresh_min:02d} 스케줄 시작...")

                            symbols_to_refresh = []

                            # 1. 보유 종목 (최우선)
                            if bot.engine and bot.engine.portfolio:
                                position_symbols = list(bot.engine.portfolio.positions.keys())
                                symbols_to_refresh.extend(position_symbols)
                                logger.info(f"[일봉갱신] 보유 종목 {len(position_symbols)}개 추가")

                            # 2. 감시 종목 중 상위 점수
                            if bot.ws_feed and hasattr(bot.ws_feed, '_symbol_scores'):
                                scored_symbols = sorted(
                                    bot.ws_feed._symbol_scores.items(),
                                    key=lambda x: x[1],
                                    reverse=True
                                )
                                position_set = set(symbols_to_refresh)
                                candidate_count = 0
                                for symbol, score in scored_symbols:
                                    if symbol not in position_set:
                                        if score >= 70:
                                            symbols_to_refresh.append(symbol)
                                            candidate_count += 1
                                            if len(symbols_to_refresh) >= max_symbols_per_run:
                                                break
                                logger.info(f"[일봉갱신] 후보 종목 {candidate_count}개 추가 (점수 70+)")

                            symbols_to_refresh = list(dict.fromkeys(symbols_to_refresh))
                            total_symbols = len(symbols_to_refresh)

                            if total_symbols == 0:
                                logger.info("[일봉갱신] 갱신 대상 종목 없음")
                                last_refresh_date = today
                                last_refresh_hour = refresh_hour
                                break

                            if total_symbols > max_symbols_per_run:
                                symbols_to_refresh = symbols_to_refresh[:max_symbols_per_run]
                                logger.info(
                                    f"[일봉갱신] 대상 종목 {total_symbols}개 → {max_symbols_per_run}개로 제한"
                                )

                            success_count = 0
                            fail_count = 0

                            for symbol in symbols_to_refresh:
                                try:
                                    daily_prices = await bot.broker.get_daily_prices(symbol, days=60)
                                    if daily_prices is not None and len(daily_prices) > 0:
                                        success_count += 1
                                        logger.debug(f"[일봉갱신] {symbol}: {len(daily_prices)}일 갱신 완료")
                                    else:
                                        fail_count += 1
                                        logger.debug(f"[일봉갱신] {symbol}: 데이터 없음")

                                    await asyncio.sleep(0.1)

                                except Exception as e:
                                    fail_count += 1
                                    logger.debug(f"[일봉갱신] {symbol} 오류: {e}")
                                    await asyncio.sleep(0.1)

                            logger.info(
                                f"[일봉갱신] 완료: 성공={success_count}/{total_symbols}, "
                                f"실패={fail_count}"
                            )

                            last_refresh_date = today
                            last_refresh_hour = refresh_hour

                        except Exception as e:
                            logger.error(f"[일봉갱신] 스케줄 실행 오류: {e}")
                            last_refresh_date = today
                            last_refresh_hour = refresh_hour

                        break

                await asyncio.sleep(60)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            # 삼키면 _supervised가 "정상 종료"로 간주해 재기동 불능 (2026-08-05 P1)
            logger.error(f"[일봉갱신] 스케줄러 오류: {e}")
            raise

    async def run_batch_scheduler(self):
        """스윙 모멘텀 배치 스케줄러

        [아침 스캔 모드 - morning_scan_enabled=true (기본)]
        - 08:15 전략적 사전분석 (수급 추세 + VCP)
        - 08:20 아침 스캔
        - 09:01 시그널 실행
        - 09:30~15:20 매 30분 포지션 모니터링
        - 일요일 21:00 전문가 패널

        [전일 마감 후 스캔 모드 - morning_scan_enabled=false]
        - 15:35 전략적 사전분석
        - 15:40 일일 스캔
        - 19:30 저녁 스캔
        - 09:01 시그널 실행
        """
        bot = self.bot
        if not bot.batch_analyzer:
            logger.info("[배치스케줄러] batch_analyzer 없음, 스킵")
            return

        # evolved_overrides.batch (전역) + kr.batch (default.yml) 병합
        # → evolved_overrides가 기본, kr.batch가 우선순위 높음
        _ov_batch = bot.config.get("batch") or {}
        _kr_batch = (bot.config.get("kr") or {}).get("batch") or {}
        batch_cfg = {**_ov_batch, **_kr_batch}   # kr 설정이 evolved 설정 덮어씀
        scan_time_str = batch_cfg.get("daily_scan_time", "15:40")
        execute_time_str = batch_cfg.get("execute_time", "09:01")
        monitor_interval = batch_cfg.get("position_update_interval", 10)
        evening_scan_enabled = batch_cfg.get("evening_scan_enabled", True)
        evening_scan_time_str = batch_cfg.get("evening_scan_time", "19:30")

        morning_scan_enabled = batch_cfg.get("morning_scan_enabled", False)
        morning_scan_time_str = batch_cfg.get("morning_scan_time", "08:20")
        morning_hour, morning_min = (int(x) for x in morning_scan_time_str.split(":"))

        scan_hour, scan_min = (int(x) for x in scan_time_str.split(":"))
        exec_hour, exec_min = (int(x) for x in execute_time_str.split(":"))
        evening_hour, evening_min = (int(x) for x in evening_scan_time_str.split(":"))

        # 전략적 사전분석: 배치 스캔 5분 전
        if morning_scan_enabled:
            prescan_hour = morning_hour
            prescan_min = max(morning_min - 5, 0)
        else:
            prescan_hour, prescan_min = scan_hour, max(scan_min - 5, 0)
            if scan_min < 5:
                prescan_hour = scan_hour - 1 if scan_hour > 0 else 23
                prescan_min = 60 + scan_min - 5

        last_scan_date = None
        last_morning_scan_date = None
        last_execute_date = None
        last_lunchtime_scan_date = None   # 낮 추가 스캔/실행 추적
        last_capital_check_date = None    # F-3 14:00 자본활용률 체크 추적 (2026-05-06)
        last_evening_scan_date = None
        last_monitor_time = None
        last_prescan_date = None
        last_expert_panel_week = None
        last_regime_date = None           # LLM 레짐 분류기 중복 실행 방지
        last_regime_noon_date = None      # 12:00 장중 레짐 재분류 중복 실행 방지
        last_regime_sync_ts = 0.0         # 레짐 파라미터 30분 주기 동기화 마지막 실행 timestamp
        last_crash_check_ts = 0.0         # 장중 KOSPI 급락 감지 5분 주기
        last_pos_eod_llm_date = None      # 15:00 포지션 LLM 점검 중복 방지

        # LLM 운영 루프 config 플래그
        _llm_ops_cfg = (bot.config.get("kr") or {}).get("llm_ops") or {}
        _llm_regime_enabled = _llm_ops_cfg.get("regime_classifier_enabled", True)
        _llm_pos_eod_enabled = _llm_ops_cfg.get("position_eod_check_enabled", True)
        _llm_fn_enabled = _llm_ops_cfg.get("false_negative_analysis_enabled", True)

        # 낮 추가 스캔 설정 읽기
        _lunchtime_cfg = batch_cfg.get("lunchtime_scan", {})
        lunchtime_scan_enabled = _lunchtime_cfg.get("enabled", True)
        lunchtime_scan_time_str = _lunchtime_cfg.get("time", "12:30")
        _lt_h, _lt_m = (int(x) for x in lunchtime_scan_time_str.split(":"))

        pending_signals_path = Path.home() / ".cache" / "ai_trader" / "pending_signals.json"

        # 실행 플래그 파일 기반 영속화 (재시작 시 중복 매수 방지)
        _flag_dir = Path.home() / ".cache" / "ai_trader"
        _flag_dir.mkdir(parents=True, exist_ok=True)
        _today_flag = _flag_dir / f"executed_{date.today().isoformat()}.flag"
        if _today_flag.exists():
            last_execute_date = date.today()
            logger.info(f"[배치스케줄러] 실행 플래그 감지: 오늘({date.today()}) 이미 실행됨 → 중복 방지")

        try:
            while bot.running:
                now = datetime.now()
                today = now.date()

                # 일요일 21:00 전문가 패널 (주 1회)
                if now.weekday() == 6 and now.hour == 21 and 0 <= now.minute < 15:
                    iso_week = now.isocalendar()[1]
                    if last_expert_panel_week != iso_week:
                        await self._run_expert_panel()
                        last_expert_panel_week = iso_week

                # 날짜 변경 시 플래그 파일 경로 갱신 + 오래된 플래그 정리
                _today_flag_cur = _flag_dir / f"executed_{today.isoformat()}.flag"
                if _today_flag_cur != _today_flag:
                    _today_flag = _today_flag_cur
                    for _old_flag in _flag_dir.glob("executed_*.flag"):
                        try:
                            _flag_date_str = _old_flag.stem.replace("executed_", "")
                            if _flag_date_str != today.isoformat():
                                _old_flag.unlink()
                        except Exception:
                            pass

                if is_kr_market_holiday(today):
                    await asyncio.sleep(60)
                    continue

                # ── catch-up 로직 (exec_hour 이전: 스캔만) ───────────────────
                if (morning_scan_enabled
                        and last_morning_scan_date != today
                        and (now.hour > morning_hour
                             or (now.hour == morning_hour and now.minute >= morning_min))
                        and now.hour < exec_hour):
                    has_valid = False
                    if pending_signals_path.exists():
                        try:
                            _sigs = json.loads(pending_signals_path.read_text())
                            has_valid = any(
                                datetime.fromisoformat(s.get("expires_at", "2000-01-01")) > now
                                and datetime.fromisoformat(s.get("created_at", "2000-01-01")).date() == today
                                for s in _sigs
                            )
                        except Exception:
                            has_valid = False

                    if not has_valid:
                        logger.info("[배치스케줄러] catch-up: 아침 스캔 즉시 실행")
                        try:
                            await self._run_strategic_prescan()
                            await bot.batch_analyzer.run_morning_scan()
                            last_morning_scan_date = today
                            last_prescan_date = today
                        except Exception as e:
                            logger.error(f"[배치] catch-up 아침 스캔 오류: {e}")
                            last_morning_scan_date = today
                    else:
                        last_morning_scan_date = today

                # ── 풀백: exec_hour 이후에도 미스캔 감지 → 즉시 스캔+실행 ──
                if (morning_scan_enabled
                        and last_morning_scan_date != today
                        and now.hour >= exec_hour
                        and now.hour < 15):
                    has_valid = False
                    if pending_signals_path.exists():
                        try:
                            _sigs = json.loads(pending_signals_path.read_text())
                            has_valid = any(
                                datetime.fromisoformat(s.get("expires_at", "2000-01-01")) > now
                                and datetime.fromisoformat(s.get("created_at", "2000-01-01")).date() == today
                                for s in _sigs
                            )
                        except Exception:
                            has_valid = False

                    if not has_valid:
                        logger.info("[배치스케줄러] 풀백: 장 시작 후 스캔 미실행 감지 → 즉시 스캔+실행")
                        try:
                            await self._run_strategic_prescan()
                            await bot.batch_analyzer.run_morning_scan()
                            last_morning_scan_date = today
                            last_prescan_date = today
                            # 스캔 직후 즉시 실행
                            if last_execute_date != today:
                                result = await bot.batch_analyzer.execute_pending_signals()
                                last_execute_date = today
                                (_flag_dir / f"executed_{today.isoformat()}.flag").touch()
                                logger.info(f"[배치] 풀백 실행: {result}")
                        except Exception as e:
                            logger.error(f"[배치] 풀백 오류: {e}")
                            last_morning_scan_date = today
                    else:
                        last_morning_scan_date = today

                # [공통] 시그널 있고 실행 시간(execute_time) 이후면 즉시 실행
                if (last_execute_date != today
                        and (now.hour > exec_hour or (now.hour == exec_hour and now.minute >= exec_min))
                        and now.hour < 15
                        and pending_signals_path.exists()):
                    try:
                        result = await bot.batch_analyzer.execute_pending_signals()
                        last_execute_date = today
                        (_flag_dir / f"executed_{today.isoformat()}.flag").touch()
                        logger.info(f"[배치] catch-up 실행: {result}")
                    except Exception as e:
                        logger.error(f"[배치] catch-up 실행 오류: {e}")
                        last_execute_date = today

                # ── 08:10 LLM 레짐 분류 (아침 스캔 모드, 사전분석 전) ────
                if (_llm_regime_enabled
                        and morning_scan_enabled
                        and now.hour == 8 and 10 <= now.minute < 15
                        and last_regime_date != today):
                    await self._run_llm_regime_classifier(label="08:10")
                    await self._apply_regime_to_exit_manager()  # ★ 기존 포지션 파라미터 즉시 갱신
                    last_regime_date = today

                # ── 12:00 장중 레짐 재분류 (오전 흐름 반영, 오후 전략 조정) ──
                if (_llm_regime_enabled
                        and now.hour == 12 and 0 <= now.minute < 5
                        and last_regime_noon_date != today):
                    await self._run_llm_regime_classifier(label="12:00 (장중 업데이트)")
                    await self._apply_regime_to_exit_manager()  # ★ 기존 포지션 파라미터 즉시 갱신
                    last_regime_noon_date = today
                    logger.info("[LLM레짐] 장중 레짐 재분류 완료 — 오후 전략에 즉시 반영")

                # ── 레짐 파라미터 30분 주기 동기화 (기존 포지션 실시간 반영) ──
                if time.time() - last_regime_sync_ts >= 1800:
                    await self._apply_regime_to_exit_manager()
                    last_regime_sync_ts = time.time()

                # ── 장중 KOSPI 급락 감지 (5분 주기, 09:00~15:35) ─────────────
                # 오늘 장중 폭락 → 손절 강화 + 신규 매수 차단/상향
                _crash_interval = 300  # 5분
                if (9 <= now.hour < 16
                        and not (now.hour == 15 and now.minute >= 35)
                        and time.time() - last_crash_check_ts >= _crash_interval):
                    try:
                        _kis_md = getattr(bot, "kis_market_data", None)
                        if _kis_md:
                            kospi_data = await _kis_md.fetch_index_price("0001")
                            if kospi_data and "change_pct" in kospi_data:
                                _pct = float(kospi_data["change_pct"])
                                _level = await bot.batch_analyzer.update_intraday_state(_pct)
                                # 유효 레짐(MarketRegimeAdapter)도 같은 급락 상태를 본다.
                                # 등락률이 NaN 등 결측이면 감지기는 이전 상태를 돌려주므로
                                # 그것을 '지금 관측' 으로 재각인하지 않는다 (T10 통합 리뷰 advisory)
                                if classify_intraday_level(_pct) is not None:
                                    self._push_intraday_risk(_level, _pct, _now_kst())
                                else:
                                    logger.warning(f"[장중급락] KOSPI 등락률 결측/비정상({_pct!r}) — 어댑터 갱신 생략")
                    except Exception as _e:
                        logger.debug(f"[장중급락] KOSPI 조회 실패 (무시): {_e}")
                    last_crash_check_ts = time.time()

                # ── 사전분석 ──────────────────────────────────────────
                if (now.hour == prescan_hour
                        and prescan_min <= now.minute < prescan_min + 4
                        and last_prescan_date != today):
                    await self._run_strategic_prescan()
                    last_prescan_date = today

                # ── 08:20 아침 스캔 (morning_scan_enabled=true 시) ───────────
                if (morning_scan_enabled
                        and now.hour == morning_hour
                        and morning_min <= now.minute < morning_min + 5
                        and last_morning_scan_date != today):
                    logger.info("[배치스케줄러] 아침 스캔 시작")
                    try:
                        await bot.batch_analyzer.run_morning_scan()
                    except Exception as e:
                        logger.error(f"[배치스케줄러] 아침 스캔 오류: {e}")
                    last_morning_scan_date = today

                # ── 15:40 일일 스캔 (morning_scan_enabled=false 시만) ─────────
                if (not morning_scan_enabled
                        and now.hour == scan_hour
                        and scan_min <= now.minute < scan_min + 5
                        and last_scan_date != today):
                    logger.info("[배치스케줄러] 일일 스캔 시작")
                    try:
                        await bot.batch_analyzer.run_daily_scan()
                    except Exception as e:
                        logger.error(f"[배치스케줄러] 일일 스캔 오류: {e}")
                    last_scan_date = today

                # ── 19:30 저녁 스캔 (morning_scan_enabled=false 시만) ─────────
                if (not morning_scan_enabled
                        and evening_scan_enabled
                        and now.hour == evening_hour
                        and evening_min <= now.minute < evening_min + 5
                        and last_evening_scan_date != today
                        and last_scan_date == today):
                    logger.info("[배치스케줄러] 저녁 스캔 시작 (넥스트장 보정)")
                    try:
                        await bot.batch_analyzer.run_evening_scan()
                    except Exception as e:
                        logger.error(f"[배치스케줄러] 저녁 스캔 오류: {e}")
                    last_evening_scan_date = today

                # ── 09:01 시그널 실행 ─────────────────────────────────────────
                if (now.hour == exec_hour
                        and exec_min <= now.minute < exec_min + 4
                        and last_execute_date != today):
                    logger.info("[배치스케줄러] 시그널 실행 시작")
                    try:
                        await bot.batch_analyzer.execute_pending_signals()
                    except Exception as e:
                        logger.error(f"[배치스케줄러] 시그널 실행 오류: {e}")
                    last_execute_date = today
                    (_flag_dir / f"executed_{today.isoformat()}.flag").touch()

                # ── 12:30 낮 추가 스캔 + 즉시 실행 (추가 진입 기회 확보) ─────
                # 아침 스캔으로 포착 못한 종목 or 현금 부족으로 건너뛴 종목 재확인
                if (lunchtime_scan_enabled
                        and morning_scan_enabled
                        and now.hour == _lt_h
                        and _lt_m <= now.minute < _lt_m + 5
                        and last_lunchtime_scan_date != today
                        and not is_kr_market_holiday(today)):
                    logger.info("[배치스케줄러] 낮 추가 스캔 시작 (12:30 윈도우)")
                    try:
                        # 현재가 기반 재스캔 → pending_signals.json 갱신
                        await bot.batch_analyzer.run_morning_scan()
                        last_morning_scan_date = today   # 스캔 완료 표시
                        # 갱신된 시그널 즉시 실행 (오늘 플래그 무관하게 재실행)
                        result = await bot.batch_analyzer.execute_pending_signals()
                        logger.info(f"[배치스케줄러] 낮 스캔 실행 완료: {result}")
                        # 낮 실행 후에도 플래그 갱신 (09:01 catch-up 중복 방지)
                        last_execute_date = today
                        (_flag_dir / f"executed_{today.isoformat()}.flag").touch()
                    except Exception as e:
                        logger.error(f"[배치스케줄러] 낮 스캔 오류: {e}")
                    last_lunchtime_scan_date = today

                # ── 13:50 자본활용률 체크 + 추가 진입 (F-3, 2026-05-06) ─
                # lunchtime_scan(13:30) 후 자본 미활용 시 추가 진입 트리거
                # 13:50으로 당김: 14:30 sepa 진입 차단까지 40분 윈도우 + 14:30 안전망 정렬
                # 추격매수 4중 안전망 그대로 (cross_validator -15, max_positions, daily_max_new_buys 7)
                # P0-2: .flag 파일로 재시작 시 중복 실행 방지
                _capital_flag = _flag_dir / f"capital_checked_{today.isoformat()}.flag"
                if (now.hour == 13 and 50 <= now.minute < 55
                        and last_capital_check_date != today
                        and not _capital_flag.exists()
                        and not is_kr_market_holiday(today)):
                    try:
                        portfolio = bot.engine.portfolio
                        # P1-4: None/Decimal 방어
                        equity_raw = getattr(portfolio, "total_equity", None)
                        cash_raw = getattr(portfolio, "cash", None)
                        if equity_raw is None or cash_raw is None:
                            logger.warning(
                                "[배치스케줄러] 13:50 자본활용률 체크 스킵 (portfolio 미동기화)"
                            )
                        else:
                            equity = float(equity_raw)
                            cash = float(cash_raw)
                            cash_ratio = cash / equity if equity > 0 else 0.0
                            if cash_ratio > 0.25:
                                logger.info(
                                    f"[배치스케줄러] 13:50 자본활용률 체크: "
                                    f"현금 {cash_ratio:.1%} > 25% — 추가 진입 실행"
                                )
                                result = await bot.batch_analyzer.execute_pending_signals()
                                logger.info(
                                    f"[배치스케줄러] 13:50 추가 실행 완료: {result}"
                                )
                            else:
                                logger.debug(
                                    f"[배치스케줄러] 13:50 자본활용률 체크: "
                                    f"현금 {cash_ratio:.1%} ≤ 25% — 추가 진입 스킵"
                                )
                            # 성공 분기에서만 플래그 (예외 시 다음 분에 재시도 가능)
                            last_capital_check_date = today
                            _capital_flag.touch()
                    except Exception as e:
                        logger.error(f"[배치스케줄러] 13:50 자본활용률 체크 오류: {e}")

                # ── 15:00 LLM 포지션 종가 점검 ─────────────────────────
                if (_llm_pos_eod_enabled
                        and now.hour == 15 and 0 <= now.minute < 10
                        and last_pos_eod_llm_date != today):
                    try:
                        await self._run_position_eod_llm_check()
                    except Exception as _peod_e:
                        logger.error(f"[포지션LLM] 종가점검 오류: {_peod_e}")
                    last_pos_eod_llm_date = today

                # 09:30~15:20 매 30분 포지션 모니터링
                if 9 <= now.hour <= 15:
                    should_monitor = False
                    if last_monitor_time is None:
                        should_monitor = (now.hour == 9 and now.minute >= 30) or now.hour >= 10
                    else:
                        elapsed = (now - last_monitor_time).total_seconds() / 60
                        should_monitor = elapsed >= monitor_interval

                    if now.hour == 15 and now.minute >= 20:
                        should_monitor = False

                    if should_monitor:
                        try:
                            await bot.batch_analyzer.monitor_positions()
                        except Exception as e:
                            logger.error(f"[배치스케줄러] 포지션 모니터링 오류: {e}")
                        last_monitor_time = now

                await asyncio.sleep(30)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            # 삼키면 _supervised가 "정상 종료"로 간주해 재기동 불능 (2026-08-05 P1)
            logger.error(f"[배치스케줄러] 스케줄러 오류: {e}")
            raise

    async def run_heartbeat_monitor(self):
        """루프 하트비트 감시 (2026-09-13) — 살아 있지만 성공 반복이 없는 루프를 60초마다 점검.
        판정 규칙은 utils/loop_heartbeat.check (장중 루프는 정규장에만, 일 1회 잡은 거래일 종일).
        정체 시 WARNING + 루프별 시간당 1회 텔레그램. 재기동은 하지 않는다 (원인 확인이 먼저)."""
        last_alert: Dict[str, float] = {}
        while self.bot.running:
            await asyncio.sleep(60)
            try:
                stale = _hb.check()
            except Exception as e:
                logger.warning(f"[하트비트] 점검 오류 (무시): {e}")
                continue
            now = time.time()
            for name, age in stale.items():
                logger.warning(f"[하트비트] {name} {int(age)}초 정체")
                if now - last_alert.get(name, 0.0) >= 3600:
                    last_alert[name] = now
                    try:
                        await send_alert(f"⚠️ [하트비트] {name} 루프 {int(age // 60)}분 정체 — 살아 있으나 성공 반복 없음")
                    except Exception:
                        pass

    async def run_health_monitor(self):
        """헬스 모니터링 루프"""
        bot = self.bot
        try:
            if bot.health_monitor:
                await bot.health_monitor.run_loop()
        except asyncio.CancelledError:
            pass
        except Exception as e:
            # 삼키면 _supervised가 "정상 종료"로 간주해 재기동 불능 (2026-08-05 P1)
            logger.error(f"[HealthMonitor] 루프 종료: {e}")
            raise

    async def run_manual_buy_orders(self):
        """수동 매수 예약 실행 (장 시작 09:00 이후 1회성)"""
        bot = self.bot
        today = date.today()

        try:
            # 공휴일/주말 체크
            if is_kr_market_holiday(today):
                logger.info("[수동매수] 오늘은 휴장일 — 스킵")
                return

            # 09:00까지 대기
            # 2026-08-05 P2: 15:30 장 마감 이후 기동 시 기존 로직은 now >= target이라
            # 대기 없이 즉시 주문 제출(장외 시간 주문) → 다음 영업일 09:00:05로 이월
            now = datetime.now()
            target = now.replace(hour=9, minute=0, second=5, microsecond=0)
            if now >= now.replace(hour=15, minute=30, second=0, microsecond=0):
                next_day = today + timedelta(days=1)
                # 주말/공휴일 순연 (is_kr_market_holiday가 주말 포함 판정)
                while is_kr_market_holiday(next_day):
                    next_day += timedelta(days=1)
                target = datetime(next_day.year, next_day.month, next_day.day, 9, 0, 5)
                logger.info(f"[수동매수] 장 마감 후 기동 — {next_day} 09:00:05로 이월")
            if now < target:
                wait_secs = (target - now).total_seconds()
                logger.info(f"[수동매수] 09:00:05까지 {wait_secs:.0f}초 대기")
                await asyncio.sleep(wait_secs)

            for order_spec in self._manual_buy_orders:
                symbol = order_spec["symbol"]
                name = order_spec.get("name", symbol)
                exit_exempt = order_spec.get("exit_exempt", False)

                try:
                    # 이미 보유 중이면 재매수 스킵 (재시작 안전) — 단 청산예외는 재확인
                    if symbol in bot.engine.portfolio.positions:
                        logger.info(f"[수동매수] {name}({symbol}) 이미 보유 — 매수 스킵")
                        if exit_exempt and bot.exit_manager:
                            bot.exit_manager.add_exit_exempt(
                                symbol, reason=f"수동매수 청산예외(보유중): {name}"
                            )
                        continue

                    # 현재가 조회
                    quote = await bot.broker.get_quote(symbol)
                    price = quote.get("price", 0)
                    if not price or price <= 0:
                        logger.error(f"[수동매수] {name}({symbol}) 현재가 조회 실패")
                        continue

                    price_d = Decimal(str(price))

                    # KIS 시장가 매수는 주문가능금액을 '상한가' 기준으로 계산 → 전액 매수 불가.
                    # 현재가 +0.6%의 marketable 지정가로 전액에 가깝게 즉시 체결.
                    def _kr_tick(p: float) -> int:
                        if p < 2000: return 1
                        if p < 5000: return 5
                        if p < 20000: return 10
                        if p < 50000: return 50
                        if p < 200000: return 100
                        if p < 500000: return 500
                        return 1000
                    _raw_limit = int(float(price_d) * 1.006)
                    _tick = _kr_tick(float(price_d))
                    limit_price = Decimal(str(((_raw_limit // _tick) + 1) * _tick))  # tick 올림

                    # 가용 현금의 99.5%로 지정가 기준 최대 수량 계산
                    available = bot.engine.get_available_cash() * Decimal("0.995")
                    if available <= 0:
                        logger.warning(f"[수동매수] 가용 현금 부족: {available}")
                        continue

                    qty = int(available / limit_price)
                    if qty <= 0:
                        logger.warning(
                            f"[수동매수] {name}({symbol}) 수량 0 "
                            f"(가용={available}, 지정가={limit_price})"
                        )
                        continue

                    total_amount = limit_price * qty
                    logger.info(
                        f"[수동매수] {name}({symbol}) 지정가 매수 "
                        f"수량={qty}주, 지정가={limit_price:,.0f}원(현재가 {price_d:,.0f}), "
                        f"총액≈{total_amount:,.0f}원"
                    )

                    # marketable 지정가 매수 주문 (현재가 +0.6%)
                    order = Order(
                        symbol=symbol,
                        side=OrderSide.BUY,
                        order_type=OrderType.LIMIT,
                        quantity=qty,
                        price=limit_price,
                        strategy="manual",
                        reason=f"수동 풀매수: {name}",
                    )

                    success, order_id = await bot.broker.submit_order(order)

                    if success:
                        logger.info(
                            f"[수동매수] ✓ {name}({symbol}) 주문 성공 "
                            f"(주문번호={order_id}, {qty}주)"
                        )
                        # 텔레그램 알림
                        await send_alert(
                            f"📌 수동 매수 주문\n"
                            f"{name}({symbol})\n"
                            f"수량: {qty}주\n"
                            f"예상 금액: {total_amount:,.0f}원",
                        )

                        # 청산 예외 등록
                        if exit_exempt and bot.exit_manager:
                            bot.exit_manager.add_exit_exempt(
                                symbol, reason=f"수동매수 청산예외: {name}"
                            )
                    else:
                        logger.error(
                            f"[수동매수] ✗ {name}({symbol}) 주문 실패: {order_id}"
                        )
                        await send_alert(
                            f"⚠️ 수동 매수 실패\n{name}({symbol}): {order_id}",
                        )
                except Exception as e:
                    logger.error(f"[수동매수] {name}({symbol}) 오류: {e}")

            # 1회성이므로 리스트 비우기
            self._manual_buy_orders.clear()

        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"[수동매수] 오류: {e}")

    async def run_harvest_shadow_scheduler(self):
        """비대칭 수확 shadow — 매 거래일 08:40 1회, 전일 확정 일봉 기준 (G3)

        실전 경로 완전 분리 (Codex 협의): 엔진·원장·리스크 무접촉, 가상 원장 전용.
        설계: docs/strategies/asymmetric-harvest-strategy.md
        """
        state_path = Path.home() / ".cache" / "ai_trader" / "harvest_shadow" / "last_run.json"
        last_run_date: Optional[str] = None
        try:
            if state_path.exists():
                last_run_date = json.loads(state_path.read_text()).get("date")
        except Exception:
            pass
        if last_run_date == date.today().isoformat():
            # 재시작 전 오늘 이미 완료 — 다음 예정시각까지 정체로 오탐하지 않도록 복원 (2026-09-14 리뷰 T4)
            _hb.record_success("kr_harvest_shadow", note="재시작 전 완료 복원")
        logger.info("[수확shadow] 스케줄러 시작 (매 거래일 08:40, 주문 없음)")
        while True:
            try:
                await asyncio.sleep(60)
                now = datetime.now()
                today = now.date()
                if today.weekday() >= 5 or is_kr_market_holiday(today):
                    continue
                # 예정시각(loop_heartbeat.DAILY_SCHEDULE 과 동일 출처) 이후면 언제든
                # (창 놓친 날 catch-up — Codex 리뷰), dedup이 1일 1회를 보장
                _sched_h, _sched_m = _hb.DAILY_SCHEDULE["kr_harvest_shadow"]
                if (now.hour, now.minute) < (_sched_h, _sched_m):
                    continue
                if last_run_date == today.isoformat():
                    continue
                _hb.record_attempt("kr_harvest_shadow")
                from ..strategies.harvest_shadow import run_daily_shadow_scan
                ok, summary = await run_daily_shadow_scan()
                if not ok:
                    # 실패 — dedup 날짜는 기록하지 않고 10분 후 재시도
                    _hb.record_failure("kr_harvest_shadow", summary or "run_daily_shadow_scan 실패")
                    await asyncio.sleep(600)
                    continue
                last_run_date = today.isoformat()
                _hb.record_success("kr_harvest_shadow")
                try:
                    state_path.parent.mkdir(parents=True, exist_ok=True)
                    state_path.write_text(json.dumps({"date": last_run_date}))
                except Exception:
                    pass
                if summary:
                    await record_report("harvest_shadow", summary)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.warning(f"[수확shadow] 루프 오류 (계속): {e}")
                _hb.record_failure("kr_harvest_shadow", str(e))
                await asyncio.sleep(300)

    async def run_vol_targeting_scheduler(self):
        """조건부 변동성 타게팅 캐시 갱신 — 매 거래일 08:30 이후 1회 (2026-08-19)

        KOSPI 20일 실현변동성을 계산해 ~/.cache/ai_trader/vol_targeting.json에 저장.
        사이징 핫패스(engine.calculate_position_size)는 이 캐시만 읽는다.
        상세: src/utils/volatility_targeting.py + docs/research/ai-trading-research-2026-08.md
        """
        last_run_date: Optional[str] = None
        _cache_file = Path.home() / ".cache" / "ai_trader" / "vol_targeting.json"
        try:
            if _cache_file.exists():
                _cached = json.loads(_cache_file.read_text())
                if _cached.get("date") == date.today().isoformat():
                    # 재시작 전 오늘 이미 완료 — 정체 오탐 방지 (2026-09-14 리뷰 T4)
                    last_run_date = _cached["date"]
                    _hb.record_success("kr_vol_targeting", note="재시작 전 완료 복원")
        except Exception:
            pass
        logger.info("[변동성타게팅] 스케줄러 시작 (매 거래일 08:30 이후 1회)")
        while True:
            try:
                await asyncio.sleep(60)
                # VOL_TARGETING=0 이면 refresh_vol_state()가 항상 실패로 보이는 None을
                # 반환해 영구 정체로 잡혔다 — 설정으로 꺼진 상태는 enabled=False로 구분 (F5 후속)
                if os.getenv("VOL_TARGETING", "1") == "0":
                    _hb.set_enabled("kr_vol_targeting", False, "VOL_TARGETING=0")
                    continue
                _hb.set_enabled("kr_vol_targeting", True)
                now = datetime.now()
                today = now.date()
                if today.weekday() >= 5 or is_kr_market_holiday(today):
                    continue
                _sched_h, _sched_m = _hb.DAILY_SCHEDULE["kr_vol_targeting"]
                if (now.hour, now.minute) < (_sched_h, _sched_m):
                    continue
                if last_run_date == today.isoformat():
                    continue
                _hb.record_attempt("kr_vol_targeting")
                from ..utils.volatility_targeting import refresh_vol_state
                if await refresh_vol_state():
                    last_run_date = today.isoformat()
                    _hb.record_success("kr_vol_targeting")
                else:
                    _hb.record_failure("kr_vol_targeting", "refresh_vol_state 실패")
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.warning(f"[변동성타게팅] 루프 오류 (계속): {e}")
                _hb.record_failure("kr_vol_targeting", str(e))
                await asyncio.sleep(300)

    async def run_dart_alert_scheduler(self):
        """보유 종목 DART 공시 경보 — 장중 10분 주기, 경보 전용 (2026-08-20)

        리서치 #3 (docs/research/ai-trading-research-2026-08.md): 텍스트 이벤트
        해석이 LLM/자동화 엣지의 가장 강한 실증 영역. 1단계는 기존 DartChecker의
        키워드 분류(BLOCK/WARNING)를 재사용해 **보유 종목의 신규 위험 공시**를
        텔레그램으로 즉시 경보한다. 주문·청산 자동화 없음 (사용자 판단 보조) —
        LLM 정성 해석·자동 대응은 경보 정확도 관측 후 별도 승격.

        비용: 최대 8포지션 × 6회/시 = 시간당 48콜 (DART 한도 20,000/일 대비 미미)
        """
        from ..signals.fundamentals.dart_checker import DartChecker
        checker = DartChecker()
        try:
            await checker.ensure_corp_code_map()
        except Exception as e:
            logger.warning(f"[공시경보] corp_code 맵 로드 실패 — 비활성: {e}")
            return
        if not getattr(checker, "_enabled", False):
            logger.info("[공시경보] DART_API_KEY 미설정 — 스케줄러 종료")
            _hb.set_enabled("kr_dart_alert", False, "DART_API_KEY 미설정")
            return

        bot = self.bot
        # (symbol, 공시제목) → 최초 감지일. days=1 조회창이 전일~당일을 포함하므로
        # 일일 리셋이 아니라 3일 보존으로 익일 재경보를 막는다 (리뷰 P1).
        # 재시작 시 전일~당일 공시가 전부 "신규"로 재경보되지 않도록 파일 영속화 (2026-09-03)
        _alerted_path = Path.home() / ".cache" / "ai_trader" / "dart_alerted.json"
        alerted: Dict[tuple, str] = {}
        try:
            if _alerted_path.exists():
                for _k, _d in json.loads(_alerted_path.read_text(encoding="utf-8")).items():
                    _sym, _, _title = _k.partition("|")
                    alerted[(_sym, _title)] = str(_d)
        except Exception as _le:
            logger.debug(f"[공시경보] dedup 상태 로드 실패 (무시): {_le}")

        def _save_alerted() -> None:
            try:
                _alerted_path.write_text(
                    json.dumps({f"{k[0]}|{k[1]}": d for k, d in alerted.items()}, ensure_ascii=False),
                    encoding="utf-8",
                )
            except Exception as _se:
                logger.debug(f"[공시경보] dedup 상태 저장 실패 (무시): {_se}")

        last_poll_key: Optional[str] = None
        _map_retry_hour: Optional[str] = None
        logger.info(f"[공시경보] 스케줄러 시작 (장중 10분 주기, 보유 종목 위험 공시, dedup {len(alerted)}건 복원)")
        while True:
            try:
                await asyncio.sleep(60)
                now = datetime.now()
                today = now.date()
                if today.weekday() >= 5 or is_kr_market_holiday(today):
                    continue
                # 장전 08:00 ~ 장후 16:00 (공시는 장후에도 나온다)
                if not ("08:00" <= now.strftime("%H:%M") <= "16:00"):
                    continue
                poll_key = f"{today.isoformat()}:{now.hour:02d}{now.minute // 10}"
                if poll_key == last_poll_key:
                    continue
                last_poll_key = poll_key

                # corp_code 맵이 비면 매시 1회 재시도 (리뷰 P2 — 조용한 무동작 방지)
                if not getattr(checker, "_corp_code_map", None):
                    _hour_key = f"{today.isoformat()}:{now.hour}"
                    if _map_retry_hour != _hour_key:
                        _map_retry_hour = _hour_key
                        logger.warning("[공시경보] corp_code 맵 비어있음 — 재로드 시도")
                        try:
                            await checker.ensure_corp_code_map()
                        except Exception:
                            pass
                    if not getattr(checker, "_corp_code_map", None):
                        continue

                # 3일 지난 dedup 엔트리 정리
                _cutoff = (today - timedelta(days=3)).isoformat()
                for _k in [k for k, d in alerted.items() if d < _cutoff]:
                    alerted.pop(_k, None)

                _hb.record_attempt("kr_dart_alert")
                portfolio = bot.engine.portfolio if bot.engine else None
                if portfolio is None or not portfolio.positions:
                    _hb.record_idle("kr_dart_alert", "보유 종목 없음")
                    continue

                # 하트비트 분류 (2026-09-14 리뷰 F5): 조회 전에 beat 하면 보유 종목 전부가
                # 실패해도 정체로 안 잡힌다 — 전부 성공/일부 실패(degraded)/전부 실패를 구분한다.
                _dart_ok = 0
                _dart_fail = 0
                for symbol, pos in list(portfolio.positions.items()):
                    try:
                        result = await checker.check_disclosures(
                            symbol, days=1, use_cache=False
                        )
                        _dart_ok += 1
                    except Exception as _dc_err:
                        logger.debug(f"[공시경보] {symbol} 조회 실패 (무시): {_dc_err}")
                        _dart_fail += 1
                        continue
                    if not result.risk_disclosures:
                        continue
                    fresh = [
                        t for t in result.risk_disclosures
                        if (symbol, t) not in alerted
                    ]
                    if not fresh:
                        continue
                    _pos_name = getattr(pos, "name", "") or symbol
                    _lvl = "🚨 위험" if result.risk_level == "block" else "⚠️ 주의"
                    logger.warning(
                        f"[공시경보] {_pos_name}({symbol}) 신규 위험 공시 "
                        f"{len(fresh)}건 ({result.risk_level}): {fresh}"
                    )
                    _sent = await send_alert(
                        f"{_lvl} 보유 종목 공시 경보\n"
                        f"{_pos_name}({symbol}) — 미실현 "
                        f"{float(getattr(pos, 'unrealized_pnl_pct', 0)):+.1f}%\n"
                        + "\n".join(f"· {t}" for t in fresh[:5])
                        + "\n(자동 매도 없음 — 확인 후 판단)"
                    )
                    # 발송 성공 시에만 dedup 마킹 — 실패 시 다음 폴에서 재시도 (리뷰 P1)
                    if _sent is not False:
                        for t in fresh:
                            alerted[(symbol, t)] = today.isoformat()
                            _save_alerted()

                if _dart_fail and _dart_ok == 0:
                    _hb.record_failure(
                        "kr_dart_alert", f"공시 조회 {_dart_fail}종목 전부 실패"
                    )
                elif _dart_fail:
                    _hb.record_success(
                        "kr_dart_alert", note=f"{_dart_fail}/{_dart_ok + _dart_fail} 실패"
                    )
                else:
                    _hb.record_success("kr_dart_alert")
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.warning(f"[공시경보] 루프 오류 (계속): {e}")
                _hb.record_failure("kr_dart_alert", str(e))
                await asyncio.sleep(300)

    async def run_value_growth_shadow_scheduler(self):
        """밸류코어(가치·성장 장기보유) shadow 스캔 — 주 1회, 주문 없음 (2026-08-04)

        설계: docs/strategies/value-growth-core-design.md §8 Phase 4 (shadow 관측)
        퀀트 스크리닝 → LLM 정성 검증 → 결과 영속화 + 텔레그램 보고만 수행한다.
        실배분 전환(shadow_mode: false + 주문 배선)은 관측 2~4주 후 별도 결정.
        """
        bot = self.bot
        state_path = Path.home() / ".cache" / "ai_trader" / "value_growth_shadow.json"
        last_scan_week: Optional[str] = None
        try:
            if state_path.exists():
                last_scan_week = json.loads(state_path.read_text()).get("scan_week")
        except Exception:
            pass

        logger.info("[밸류코어] shadow 스케줄러 시작 (주 1회 스캔, 주문 없음)")

        while True:
            try:
                await asyncio.sleep(60)
                now = datetime.now()
                today = now.date()
                if today.weekday() >= 5 or is_kr_market_holiday(today):
                    continue

                cfg = bot.batch_analyzer._config.get("value_growth_core", {})
                # 주 1회: 기본 월요일, 공휴일이면 그 주 다음 영업일로 폴백 (ISO 주 기준)
                iso = today.isocalendar()
                this_week = f"{iso[0]}-W{iso[1]:02d}"
                if last_scan_week == this_week:
                    continue
                if today.weekday() < int(cfg.get("scan_weekday", 0)):
                    continue
                # 16:10~16:19 윈도우 — 장 마감 후 (장중 KIS rate limit 경합 회피,
                # 수급 5일 데이터도 당일 확정치 사용)
                if not (now.hour == 16 and 10 <= now.minute <= 19):
                    continue

                screener = getattr(bot.batch_analyzer, "_vg_screener", None)
                if screener is None:
                    continue
                # 주당 1회 시도 (실패해도 당주 재시도 안 함 — 풀스캔 반복 방지)
                last_scan_week = this_week

                candidates = await screener.run_full_scan()
                min_score = float(cfg.get("min_score", 70))
                passed = [c for c in candidates if c.score >= min_score]
                # LLM 검증 대상: 버킷별 top N/2 (한 버킷 독식 방지 — 리뷰 P1-3)
                _top_n = int(cfg.get("llm_top_n", 8))
                _per_bucket = max(1, _top_n // 2)
                _by_bucket = {"value": [], "growth": []}
                for c in passed:
                    _by_bucket.setdefault(
                        c.indicators.get("bucket", "value"), []).append(c)
                top = (_by_bucket["value"][:_per_bucket]
                       + _by_bucket["growth"][:_per_bucket])
                logger.info(
                    f"[밸류코어] 퀀트 통과 {len(passed)}개 (컷 {min_score:.0f}) "
                    f"→ LLM 검증 대상 {len(top)}개 "
                    f"(가치 {min(len(_by_bucket['value']), _per_bucket)} · "
                    f"성장 {min(len(_by_bucket['growth']), _per_bucket)})"
                )

                verdicts = {}
                if top:
                    try:
                        from ..signals.fundamentals.value_qualitative import (
                            ValueQualitativeValidator,
                        )
                        from ..utils.llm import get_llm_manager
                        validator = ValueQualitativeValidator(get_llm_manager(), cfg)
                        verdicts = await validator.validate(top)
                    except Exception as e:
                        logger.warning(f"[밸류코어] LLM 검증 실패 — 전 종목 보류: {e}")

                final = [
                    c for c in top
                    if c.symbol in verdicts and verdicts[c.symbol].passed
                ]

                # 결과 영속화 (대시보드/다음 스캔 참조용)
                try:
                    state_path.parent.mkdir(parents=True, exist_ok=True)
                    _vg_payload = json.dumps({
                        "scan_date": today.isoformat(),
                        "scan_week": this_week,
                        "quant_passed": [
                            {"symbol": c.symbol, "name": c.name,
                             "score": round(c.score, 1),
                             "bucket": c.indicators.get("bucket"),
                             "reasons": c.reasons[:5]}
                            for c in passed
                        ],
                        "llm_verdicts": {
                            s: {"total": v.total, "passed": v.passed,
                                "one_line": v.detail.get("one_line", "")}
                            for s, v in verdicts.items()
                        },
                        "final": [c.symbol for c in final],
                    }, ensure_ascii=False, indent=1)
                    state_path.write_text(_vg_payload)
                    # 주간 이력 보존 (2026-08-20 — 승격 판단 데이터)
                    # 최신 파일만 덮어쓰면 과거 픽의 포워드 성과를 평가할 수 없어
                    # 실배분 승격 기준(관측 8주+ & 픽 성과 벤치마크 우위)을
                    # 영원히 검증 못 한다. 주차별 스냅샷을 별도 보존한다.
                    _hist_dir = state_path.parent / "value_growth_history"
                    _hist_dir.mkdir(parents=True, exist_ok=True)
                    (_hist_dir / f"{this_week}.json").write_text(_vg_payload)
                except Exception as e:
                    logger.warning(f"[밸류코어] 결과 저장 실패: {e}")

                # 텔레그램 보고
                if final:
                    lines = [
                        f"• {c.name}({c.symbol}) [{c.indicators.get('bucket')}] "
                        f"{c.score:.0f}점 / LLM {verdicts[c.symbol].total:.0f}점"
                        for c in final
                    ]
                    body = "\n".join(lines)
                else:
                    body = "최종 후보 없음"
                await record_report("value_shadow",
                    f"🔍 [밸류코어 shadow] 주간 스캔 완료\n"
                    f"퀀트 통과 {len(passed)} → LLM 통과 {len(final)}\n{body}\n"
                    f"(관측 전용 — 매수 없음)"
                )

            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.error(f"[밸류코어] shadow 스케줄러 오류: {e}\n{traceback.format_exc()}")

    async def run_core_rebalance_scheduler(self):
        """코어홀딩 리밸런싱 + 빈 슬롯 즉시 매수 스케줄러

        1) 매월 첫 영업일: 풀 리밸런싱 (교체/매도/매수 판단)
        2) 매일 장중: 코어 포지션이 비었거나 예산 여유 시 즉시 매수
        """
        from datetime import date, timedelta
        from src.core.engine import is_kr_market_holiday

        bot = self.bot
        last_rebalance_month: Optional[str] = None
        last_rebalance_date: Optional[date] = None  # 2026-05-11 A안: 격주 트리거용
        last_fill_date: Optional[str] = None  # 일일 빈 슬롯 매수 추적

        # 상태 파일에서 마지막 리밸런싱 월/날짜 로드
        try:
            core_state = bot.batch_analyzer.get_core_state()
            last_rb = core_state.get("last_rebalance", "")
            if last_rb:
                last_rebalance_month = last_rb[:7]  # "YYYY-MM"
                try:
                    last_rebalance_date = date.fromisoformat(last_rb[:10])
                except ValueError:
                    last_rebalance_date = None
            last_fill_date = core_state.get("last_fill_date")
        except Exception:
            pass

        logger.info("[코어홀딩스케줄러] 시작 (주기 리밸런싱 + 빈슬롯 즉시매수)")

        # 리밸런싱 실행 윈도우 (시, 분시작, 분끝)
        # 09:05 시작: 기존 배치 실행(09:01)과 충돌 방지
        rebalance_windows = [(9, 5, 9), (9, 30, 34), (10, 0, 4), (13, 0, 4)]

        # 빈 슬롯 매수 윈도우 (월초가 아닌 날에도 실행)
        # 2026-08-19: 15:00~15:10 윈도우 제거 — 6월 부검에서 종가매수 3건이
        # 익일 갭하락으로 명목 손절선(10%)을 관통(-15.9%~-19.2%, 합계 -772k).
        # 종가 진입은 장중 검증 시간 없이 오버나잇 갭에 전면 노출되므로 금지.
        # 빈 슬롯은 다음 영업일 오전 윈도우(09:10~)에서 채운다.
        fill_windows = [(9, 10, 14), (10, 0, 4), (13, 30, 34)]

        # 윈도우당 1회 시도 제한 (2026-08-03)
        # 각 윈도우는 4~10분 구간인데 루프는 1분 주기라, 매수가 성사되지 않으면
        # (현금 부족 등) last_fill_date가 설정되지 않아 윈도우 내내 매분
        # execute_core_rebalance() → run_full_scan(유니버스 ~146종목 FDR)이 반복됐다.
        # 실측: 7/31 15:00~15:09 구간에서 풀스캔 7회. 시도 자체를 윈도우 단위로 묶는다.
        # 리밸런싱과 빈슬롯은 같은 루프에서 연달아 평가될 수 있어 키를 공유하면
        # 뒤에 실행된 쪽이 앞의 "이미 시도함" 상태를 지워버린다 → 각각 분리
        last_rb_attempt_key: Optional[str] = None
        last_fill_attempt_key: Optional[str] = None

        while True:
            try:
                await asyncio.sleep(60)  # 1분 주기

                now = datetime.now()
                today = now.date()
                today_str = today.isoformat()
                current_month = today.strftime("%Y-%m")

                # 영업일/공휴일 체크
                if today.weekday() >= 5 or is_kr_market_holiday(today):
                    continue

                # 코어홀딩 설정
                core_cfg = bot.batch_analyzer._config.get("core_holding", {})
                max_core_positions = core_cfg.get("max_positions", 3)
                rebalance_day = core_cfg.get("rebalance_day", 1)
                # 2026-05-11 A안: 격주(2주) 리밸런싱 옵션 (기본 4주 = 월 1회)
                rebalance_interval_weeks = int(core_cfg.get("rebalance_interval_weeks", 4))
                rebalance_interval_days = rebalance_interval_weeks * 7

                # 현재 코어 포지션 수 확인
                portfolio = bot.engine.portfolio if hasattr(bot, 'engine') else None
                if portfolio is None:
                    continue
                core_count = sum(
                    1 for p in portfolio.positions.values()
                    if p.strategy == "core_holding"
                )

                # ── 1) 풀 리밸런싱 (월 1회 OR rebalance_interval_weeks 경과 시) ──
                is_monthly_rebalance = False
                # 격주 트리거: last_rebalance_date 기준 N일 경과
                _interval_due = (
                    rebalance_interval_weeks < 4
                    and last_rebalance_date is not None
                    and (today - last_rebalance_date).days >= rebalance_interval_days
                )
                if last_rebalance_month != current_month or _interval_due:
                    if _interval_due:
                        # 격주 모드: 다음 영업일 첫 윈도우에서 실행
                        first_biz_day = today
                    else:
                        check_date = date(today.year, today.month, min(rebalance_day, 28))
                        first_biz_day = None
                        for delta in range(0, 7):
                            candidate_date = check_date + timedelta(days=delta)
                            if candidate_date.month != today.month:
                                break
                            if candidate_date.weekday() < 5 and not is_kr_market_holiday(candidate_date):
                                first_biz_day = candidate_date
                                break

                    if first_biz_day is not None and today == first_biz_day:
                        # 리밸런싱도 동일하게 윈도우당 1회만 시도 (실패 시 다음 윈도우 재시도)
                        rb_key = None
                        for wh, wm_start, wm_end in rebalance_windows:
                            if now.hour == wh and wm_start <= now.minute < wm_end:
                                rb_key = f"{today_str}:rb:{wh:02d}{wm_start:02d}"
                                break
                        in_window = rb_key is not None and last_rb_attempt_key != rb_key
                        if rb_key is not None:
                            last_rb_attempt_key = rb_key

                        if in_window:
                            is_monthly_rebalance = True
                            _trigger_label = "격주" if _interval_due else "월초"
                            logger.info(
                                f"[코어홀딩스케줄러] {_trigger_label} 리밸런싱 실행 "
                                f"({now.hour}:{now.minute:02d}, "
                                f"interval={rebalance_interval_weeks}주)"
                            )
                            try:
                                success = await bot.batch_analyzer.execute_core_rebalance()
                                if success:
                                    last_rebalance_month = current_month
                                    last_rebalance_date = today  # A안: 격주 트리거 기준 갱신
                                    last_fill_date = today_str  # 리밸런싱 날은 추가 매수 불필요
                                    logger.info("[코어홀딩스케줄러] 리밸런싱 성공 완료")
                                else:
                                    logger.warning("[코어홀딩스케줄러] 리밸런싱 실패 → 다음 윈도우 재시도")
                            except Exception as e:
                                logger.error(f"[코어홀딩스케줄러] 리밸런싱 오류 (다음 윈도우 재시도): {e}", exc_info=True)

                # ── 2) 코어 초과 비중 감지 + 트림 ──
                # 2026-08-05 P2: 기존엔 섹션 3(빈슬롯 매수)보다 뒤에 있어 빈슬롯 매수의
                # continue 5곳(윈도우 밖/이미 시도/예산 부족 등)이 매번 이 섹션을 스킵
                # → 초과비중 경고·금요 14:00 트림이 사실상 실행 불가였다. 순서만 교체
                # (양쪽 로직 무변경 — 빈슬롯 매수의 continue는 이제 루프 말미로만 이동).
                core_cfg_ow = bot.batch_analyzer._config.get("core_holding", {})
                _ow_alert_pct = core_cfg_ow.get("overweight_alert_pct", 35.0)
                _trim_threshold_pct = core_cfg_ow.get("trim_threshold_pct", 40.0)
                _trim_ratio = core_cfg_ow.get("trim_ratio", 0.5)
                _trim_min_value = core_cfg_ow.get("trim_min_value", 200000)
                _individual_max_pct = core_cfg_ow.get("individual_max_pct", 20.0)
                _rebalance_exclude = set(str(s) for s in core_cfg_ow.get("rebalance_exclude", []))
                # 자동매도 금지 종목은 트림 대상에서 제외 (CORE-023) — 엔진이 SELL 을 막으면
                # 트림 잔여액(_remaining)만 깎여 다른 코어 종목 트림이 모자라게 된다
                if bot.exit_manager:
                    _rebalance_exclude |= {s for s in portfolio.positions
                                           if bot.exit_manager.is_exit_exempt(s)}

                equity = portfolio.total_equity
                if equity > 0:
                    current_core_value = portfolio.get_strategy_allocation("core_holding")
                    core_pct = float(current_core_value / equity * 100)

                    # P0: 초과 비중 경고 (35%+, 쿨다운 24시간)
                    if core_pct >= _ow_alert_pct:
                        _last_ow_alert = getattr(self, '_last_core_ow_alert', None)
                        _now_ts = datetime.now()
                        if _last_ow_alert is None or (_now_ts - _last_ow_alert).total_seconds() > 86400:
                            self._last_core_ow_alert = _now_ts
                            # 종목별 상세
                            _core_details = []
                            for sym, pos in portfolio.positions.items():
                                if pos.strategy == "core_holding":
                                    _sym_pct = float(pos.market_value / equity * 100)
                                    _core_details.append(
                                        f"  {sym} {pos.name}: {float(pos.market_value):,.0f}원 "
                                        f"({_sym_pct:.1f}%, {float(pos.unrealized_pnl_pct):+.1f}%)"
                                    )
                            _alert_msg = (
                                f"⚠️ [코어홀딩] 초과 비중 경고\n"
                                f"코어 비중: {core_pct:.1f}% (예산 30%)\n"
                                f"코어 평가: {float(current_core_value):,.0f}원\n"
                                f"총 자산: {float(equity):,.0f}원\n"
                                + "\n".join(_core_details)
                            )
                            logger.warning(f"[코어홀딩] 초과 비중 {core_pct:.1f}% >= {_ow_alert_pct:.0f}%")
                            try:
                                await send_alert(_alert_msg)
                            except Exception:
                                pass

                    # P1-2: 주간 트림 (금요일 14:00~14:15, 40%+)
                    if (now.weekday() == 4 and now.hour == 14 and 0 <= now.minute < 15
                            and core_pct >= _trim_threshold_pct):
                        _last_trim = getattr(self, '_last_core_trim_date', None)
                        if _last_trim != today_str:
                            self._last_core_trim_date = today_str
                            # 설정에서 비율 읽기 (하드코딩 방지)
                            _core_alloc_pct = 30.0
                            _risk_alloc = getattr(bot.engine.config, 'risk', None)
                            if _risk_alloc and hasattr(_risk_alloc, 'strategy_allocation'):
                                _core_alloc_pct = _risk_alloc.strategy_allocation.get("core_holding", 30.0)
                            _position_pct = core_cfg_ow.get("position_pct", 10.0)
                            _max_position_pct = core_cfg_ow.get("max_position_pct", 15.0)

                            core_budget = equity * Decimal(str(_core_alloc_pct / 100))
                            excess = current_core_value - core_budget
                            trim_target = excess * Decimal(str(_trim_ratio))

                            # 코어 포지션 평가금 높은 순 정렬
                            _core_positions = sorted(
                                [(s, p) for s, p in portfolio.positions.items()
                                 if p.strategy == "core_holding" and s not in _rebalance_exclude],
                                key=lambda x: x[1].market_value, reverse=True
                            )

                            _trimmed = []
                            _remaining = trim_target
                            for sym, pos in _core_positions:
                                if _remaining <= Decimal(str(_trim_min_value)):
                                    break

                                # 개별 종목 상한 체크
                                sym_pct = float(pos.market_value / equity * 100)
                                target_value = equity * Decimal(str(_position_pct / 100))
                                sym_excess = pos.market_value - target_value

                                # 개별 상한 초과 또는 전체 트림 대상
                                if sym_pct >= _individual_max_pct:
                                    # max_position_pct까지 축소
                                    sym_trim = pos.market_value - equity * Decimal(str(_max_position_pct / 100))
                                elif sym_excess > 0:
                                    sym_trim = min(sym_excess, _remaining)
                                else:
                                    continue

                                sym_trim = min(sym_trim, _remaining)
                                if sym_trim < Decimal(str(_trim_min_value)):
                                    continue

                                trim_qty = int(sym_trim / pos.current_price)
                                if trim_qty <= 0:
                                    continue

                                # 부분 매도 시그널 발행 (quantity 키로 수량 전달 → on_signal에서 인식)
                                event = SignalEvent.from_signal(
                                    Signal(
                                        symbol=sym,
                                        side=OrderSide.SELL,
                                        strength=SignalStrength.NORMAL,
                                        strategy=StrategyType.CORE_HOLDING,
                                        price=pos.current_price,
                                        score=0,
                                        reason=f"코어 초과 비중 트림: {core_pct:.1f}% > {_trim_threshold_pct:.0f}%, {trim_qty}주 매도",
                                        metadata={
                                            "is_core": True,
                                            "trim": True,
                                            "quantity": trim_qty,
                                        },
                                    ),
                                    source="core_trim",
                                )
                                await bot.engine.emit(event)

                                actual_trim_value = pos.current_price * trim_qty
                                _remaining -= actual_trim_value
                                _trimmed.append(f"{sym} {pos.name}: {trim_qty}주 ({float(actual_trim_value):,.0f}원)")
                                logger.info(
                                    f"[코어홀딩] 트림: {sym} {trim_qty}주 "
                                    f"(비중 {sym_pct:.1f}% → ~{sym_pct - float(actual_trim_value/equity*100):.1f}%)"
                                )

                            if _trimmed:
                                _trim_msg = (
                                    f"✂️ [코어홀딩] 초과 비중 트림 실행\n"
                                    f"코어 비중: {core_pct:.1f}% → 목표 30%\n"
                                    f"초과분: {float(excess):,.0f}원, 트림 목표: {float(trim_target):,.0f}원\n"
                                    + "\n".join(_trimmed)
                                )
                                try:
                                    await send_alert(_trim_msg)
                                except Exception:
                                    pass

                # ── 3) 빈 슬롯 즉시 매수 (코어 미보유 또는 슬롯 여유 시) ──
                # (2026-08-05 P2: 구 섹션 2 — 트림 섹션 뒤로 이동, 내부 continue는 이제 안전)
                if not is_monthly_rebalance and core_count < max_core_positions:
                    # 오늘 이미 빈슬롯 매수 시도했으면 스킵
                    if last_fill_date == today_str:
                        continue

                    # 매수 윈도우 체크 (윈도우당 1회만 시도)
                    attempt_key = None
                    for wh, wm_start, wm_end in fill_windows:
                        if now.hour == wh and wm_start <= now.minute < wm_end:
                            attempt_key = f"{today_str}:fill:{wh:02d}{wm_start:02d}"
                            break
                    if attempt_key is None:
                        continue
                    if last_fill_attempt_key == attempt_key:
                        # 이 윈도우에서 이미 시도함 → 다음 윈도우까지 재스캔하지 않는다
                        continue
                    last_fill_attempt_key = attempt_key

                    # 코어 예산 여유 확인
                    equity = portfolio.total_equity
                    if equity <= 0:
                        continue
                    alloc = getattr(bot.engine.config, 'risk', None)
                    core_alloc_pct = 30.0  # 기본값
                    if alloc and hasattr(alloc, 'strategy_allocation'):
                        core_alloc_pct = alloc.strategy_allocation.get("core_holding", 30.0)
                    core_budget = equity * Decimal(str(core_alloc_pct / 100))
                    current_core_value = portfolio.get_strategy_allocation("core_holding")
                    # equity 기준 예산뿐 아니라 실제 가용현금(5% 예비금 반영)도 봐야 한다 —
                    # 현금 0원인데 매일 3회 풀스캔+"미체결" 경고를 내던 잡음 (2026-09-03)
                    remaining_budget = min(
                        core_budget - current_core_value, bot.engine.get_available_cash()
                    )
                    min_position_value = Decimal(str(core_cfg.get("min_position_value", 200000)))

                    if remaining_budget < min_position_value:
                        logger.debug(
                            f"[코어홀딩스케줄러] 빈슬롯 매수 생략: 가용 {remaining_budget:,.0f}원 "
                            f"< 최소 {min_position_value:,.0f}원"
                        )
                        continue

                    empty_slots = max_core_positions - core_count
                    logger.info(
                        f"[코어홀딩스케줄러] 빈슬롯 매수 시도: {empty_slots}슬롯 비어있음, "
                        f"예산 잔여 {remaining_budget:,.0f}원 ({now.hour}:{now.minute:02d})"
                    )
                    try:
                        # allow_replace=False: 빈슬롯 채우기만, 기존 코어 종목 교체 없음
                        # 교체(replace_threshold)는 월초 풀 리밸런싱에서만 허용
                        success = await bot.batch_analyzer.execute_core_rebalance(allow_replace=False)
                        if success:
                            # ── 실제 주문 제출 여부 검증 ──
                            # 포지션 수 재확인 + pending 코어 주문 확인
                            await asyncio.sleep(0.5)  # 이벤트 루프 처리 대기
                            new_core_count = sum(
                                1 for p in portfolio.positions.values()
                                if p.strategy == "core_holding"
                            )
                            # 2026-08-05 P2: bot.engine._pending_orders는 존재하지 않는
                            # 속성(항상 {})이라 pending 검증이 데드코드였다. 실제 pending은
                            # engine.risk_manager._pending_orders(Set[str])이고, 매수 시그널
                            # 메타(전략 포함)는 _pending_signal_cache(Dict[sym, {strategy,...}])에
                            # 있으므로 둘을 결합해 코어 pending 매수를 판별한다.
                            _rm_core = getattr(bot.engine, 'risk_manager', None)
                            _pending_syms = set(getattr(_rm_core, '_pending_orders', None) or set())
                            _sig_cache_core = getattr(_rm_core, '_pending_signal_cache', None) or {}
                            pending_core = sum(
                                1 for sym in _pending_syms
                                if _sig_cache_core.get(sym, {}).get('strategy') == 'core_holding'
                            )
                            actually_filled = (new_core_count > core_count) or (pending_core > 0)
                            if actually_filled:
                                last_fill_date = today_str
                                logger.info(
                                    f"[코어홀딩스케줄러] 빈슬롯 매수 성공 "
                                    f"(포지션 {core_count}→{new_core_count}, pending={pending_core})"
                                )
                                bot.batch_analyzer._save_core_state({"last_fill_date": today_str})
                            else:
                                # 시그널 발행됐지만 실제 주문 미제출 (현금 부족 등)
                                # → last_fill_date 미설정, 다음 윈도우에서 재시도
                                logger.warning(
                                    f"[코어홀딩스케줄러] 빈슬롯 매수 미체결 "
                                    f"(포지션 변화 없음, pending=0) → 다음 윈도우 재시도"
                                )
                        else:
                            # 실패 시 last_fill_date 미설정 → 다음 윈도우에서 재시도
                            logger.info("[코어홀딩스케줄러] 빈슬롯 매수 실패 (후보 없음 등) → 다음 윈도우 재시도")
                    except Exception as e:
                        # 예외 시에도 재시도 허용 (last_fill_date 미설정)
                        logger.error(f"[코어홀딩스케줄러] 빈슬롯 매수 오류: {e}", exc_info=True)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"[코어홀딩스케줄러] 루프 오류: {e}")
                await asyncio.sleep(60)
