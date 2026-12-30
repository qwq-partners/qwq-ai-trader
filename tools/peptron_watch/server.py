"""HTTP 서버와 수집 일정. 기본은 127.0.0.1 에만 열린다."""
from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import signal
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path

import aiohttp
from aiohttp import web

from src.utils.session import is_kr_market_holiday

from . import openapi
from . import sources as src
from .core import (ALERT_TAGS, BLOCKED, CONFIRMED, FAIL_LIMIT, KST, LABELS, OK, REPORTED, SYMBOL, UNSET, UNVERIFIED,
                   Conflict, NotFound, Store, as_day, iso, now_kst, parse_time)
from .openapi import BASE

log = logging.getLogger("peptron_watch")
TIMEOUT = 25
TICK = 2                   # 수집 일정을 확인하는 간격(초)
WAIT_MAX = 55              # 롱폴링 상한(초). 앞단(Cloudflare)이 100초에 끊으므로 그보다 짧게
POLL = 0.5                 # 롱폴링 중 새 항목을 다시 확인하는 간격(초)
PUBLIC = {f"{BASE}/docs", f"{BASE}/openapi.json"}      # 키 없이 여는 것은 사용 설명뿐이다


@dataclass
class Config:
    api_key: str = field(repr=False)
    db: str = str(Path.home() / ".local/state/peptron-watch/watch.sqlite3")
    host: str = "127.0.0.1"
    port: int = 8787
    corp_code: str = "00415868"                 # DART 고유번호(펩트론)
    baseline_until: datetime = datetime(2026, 12, 25, 23, 59, 59, tzinfo=KST)
    recipients: tuple = ()                      # 알림을 보낼 순서. 이름은 코드에 두지 않는다(공개 저장소)
    public_url: str = ""                        # 명세에 적을 주소. 비우면 문서를 연 서버만 적는다
    dart_key: str = field(default="", repr=False)
    naver_id: str = field(default="", repr=False)
    naver_secret: str = field(default="", repr=False)
    kis_key: str = field(default="", repr=False)
    kis_secret: str = field(default="", repr=False)
    kis_token_file: str = ""
    disabled: frozenset = frozenset()

    @classmethod
    def from_env(cls, env=os.environ) -> "Config":
        key = env.get("PEPTRON_API_KEY", "")
        if len(key) < 24:
            raise SystemExit("PEPTRON_API_KEY 는 24자 이상이어야 합니다 (예: openssl rand -hex 24)")
        c = cls(api_key=key, dart_key=env.get("DART_API_KEY", ""), naver_id=env.get("NAVER_CLIENT_ID", ""),
                naver_secret=env.get("NAVER_CLIENT_SECRET", ""), kis_key=env.get("KIS_APPKEY", ""),
                kis_secret=env.get("KIS_APPSECRET", ""), kis_token_file=env.get("PEPTRON_KIS_TOKEN_FILE", ""))
        c.db = env.get("PEPTRON_DB") or c.db
        c.host, c.port = env.get("PEPTRON_HOST") or c.host, int(env.get("PEPTRON_PORT") or c.port)
        if env.get("PEPTRON_BASELINE_UNTIL"):
            c.baseline_until = parse_time(env["PEPTRON_BASELINE_UNTIL"])
        if env.get("PEPTRON_RECIPIENTS"):
            c.recipients = tuple(r.strip() for r in env["PEPTRON_RECIPIENTS"].split(",") if r.strip())
        if not c.recipients or len(set(c.recipients)) != len(c.recipients):
            raise SystemExit("PEPTRON_RECIPIENTS 에 알림 수신자를 보낼 순서대로, 겹치지 않게 적어야 합니다(쉼표 구분)")
        c.public_url = env.get("PEPTRON_PUBLIC_URL", "").rstrip("/")
        c.disabled = frozenset(filter(None, (s.strip() for s in env.get("PEPTRON_DISABLED_SOURCES", "").split(","))))
        return c

    @staticmethod
    def is_trading_day(d: date) -> bool:
        return not is_kr_market_holiday(d)


# ── 수집 일정 ─────────────────────────────────────────────────────
def interval(cfg, name, now: datetime, status: dict) -> int:
    _, active, idle, when = src.SOURCES[name]
    day_ok = cfg.is_trading_day(now.date()) if when == "trading" else now.weekday() < 5
    base = active if day_ok and "07:30" <= f"{now:%H:%M}" < "20:00" else idle
    if status["status"] == BLOCKED:
        return max(base, 3600)
    extra = status["consecutive_failures"] - FAIL_LIMIT
    return base if extra < 0 else max(base, min(base * 2 ** min(extra + 1, 6), 900))


async def run_once(cfg, store, client, name):
    try:
        limit = 90 if name in ("krx_short_balance", "lilly", "ferring") else TIMEOUT * 2
        count = await asyncio.wait_for(src.SOURCES[name][0](client, store, cfg), limit)
        store.report(name, count=count)
    except src.Blocked as e:
        store.report(name, error=str(e), blocked=True)
    except src.Unset as e:
        store.report(name, error=str(e), unset=True)
    except src.SourceError as e:
        store.report(name, error=str(e))
    except asyncio.TimeoutError:
        store.report(name, error="수집 시간 초과")
    except Exception as e:                      # 한 출처의 결함이 다른 출처를 멈추지 않게 한다. 메시지는 키가 섞일 수 있어 종류만
        log.error("수집 내부 오류 source=%s type=%s", name, type(e).__name__)
        store.report(name, error=f"수집기 내부 오류({type(e).__name__})")


async def collect_forever(cfg, store, client):
    running: dict[str, asyncio.Task] = {}
    started: dict[str, datetime] = {}
    try:
        while True:
            now = store.clock()
            for name in src.SOURCES:
                if name in cfg.disabled or (name in running and not running[name].done()):
                    continue
                s = store.source(name)
                # 상태를 DB 에 못 적는 상황(디스크 부족 등)에서도 2초마다 다시 부르지 않도록 시작 시각을 메모리에도 둔다
                last = max((t for t in (started.get(name), s["last_attempt_at"] and parse_time(s["last_attempt_at"])) if t), default=None)
                if last is None or now - last >= timedelta(seconds=interval(cfg, name, now, s)):
                    started[name] = now
                    running[name] = asyncio.create_task(run_once(cfg, store, client, name))
                    await asyncio.sleep(0.2)     # 같은 순간에 몰리지 않게
            await asyncio.sleep(TICK)
    finally:
        for t in running.values():
            t.cancel()
        await asyncio.gather(*running.values(), return_exceptions=True)


# ── 응답 ─────────────────────────────────────────────────────────
def source_view(cfg, store, name) -> dict:
    s, now = store.source(name), store.clock()
    if name in cfg.disabled:
        s |= {"status": UNSET, "reason": "설정으로 끔"}
    every = interval(cfg, name, now, s)
    ok_at = s["last_success_at"]
    return {k: s[k] for k in ("name", "status", "reason", "last_attempt_at", "last_success_at", "consecutive_failures",
                              "last_count", "outage_id", "outage_at")} | {
        "interval_seconds": every,
        "stale": ok_at is None or now - parse_time(ok_at) > timedelta(seconds=every * 3 + TIMEOUT * 2)}


def reply(data, status=200):
    return web.json_response(data, status=status, dumps=lambda o: json.dumps(o, ensure_ascii=False),
                             headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})


def fail(status, code, message, **extra):
    return reply({"error": {"code": code, "message": message}, **extra}, status)


@web.middleware
async def guard(request, handler):
    if request.headers.get("X-Forwarded-Proto") == "http":       # 앞단(Cloudflare)이 붙인다. 받아 주면 키가 계속 암호화 없이 오간다
        return fail(403, "https_required", "https:// 로 시작하는 주소로 불러야 함 — http 로 보내면 키가 암호화되지 않음")
    given = request.headers.get("X-API-Key", "")
    if request.path not in PUBLIC and not hmac.compare_digest(given.encode("utf-8", "surrogateescape"), request.app["cfg"].api_key.encode()):
        return fail(401, "unauthorized", "X-API-Key 가 없거나 틀림", docs=f"{BASE}/openapi.json")
    try:
        return await handler(request)
    except web.HTTPException as e:
        return fail(e.status, "http_error", e.reason)
    except Conflict as e:
        return fail(409, "conflict", str(e))
    except NotFound as e:
        return fail(404, "not_found", f"대상 없음: {str(e)[:80]}")
    except (ValueError, TypeError, OverflowError) as e:
        return fail(400, "bad_request", str(e)[:200])
    except Exception as e:
        log.error("요청 처리 오류 path=%s type=%s", request.path, type(e).__name__)
        return fail(500, "internal", "서버 내부 오류")


def _flag(q, name, default):
    v = q.get(name)
    if v is None:
        return default
    if v.lower() not in ("0", "1", "true", "false"):
        raise ValueError(f"{name} 은 true 또는 false")
    return v.lower() in ("1", "true")


def _query(request):
    q = request.query
    try:
        since = parse_time(q["since"]) if q.get("since") else None
    except ValueError:
        raise ValueError("since 는 ISO8601 이어야 함 (예: 2026-12-26T09:00:00+09:00)") from None
    after, limit = int(q.get("after") or 0), int(q.get("limit") or 200)
    if after < 0 or not 1 <= limit <= 500:
        raise ValueError("after 는 0 이상, limit 은 1~500")
    return since, after, limit


def _wait(request, allowed) -> int:
    raw = request.query.get("wait")
    if not raw:
        return 0
    if not allowed:        # 조용히 무시하면 기다리는 줄 알고 쉬지 않고 다시 부르는 소비자가 생긴다
        raise ValueError(f"wait 는 {BASE}/events 에서만 쓸 수 있음")
    if not raw.isdigit() or int(raw) > WAIT_MAX:
        raise ValueError(f"wait 는 0~{WAIT_MAX} 사이의 정수(초)")
    return int(raw)


def listing(kinds, groups, baseline_default, vocabulary=(), waitable=False):
    async def handler(request):
        since, after, limit = _query(request)
        wait, cluster = _wait(request, waitable), request.query.get("cluster", "")
        if len(cluster) > 100:
            raise ValueError("cluster 는 항목의 cluster.id")
        loop = asyncio.get_running_loop()
        deadline = loop.time() + wait
        # ponytail: 0.5초마다 다시 조회한다(조회 약 30건). 소비자가 수십으로 늘면 Store.add 가 깨우는 방식으로 바꾼다
        while True:
            body = build(request, since, after, limit, cluster)
            left = deadline - loop.time()
            # 확인하지 못한 출처가 있으면 기다리지 않는다 — 빈 목록을 붙잡고 있으면 '새 글 없음'으로 읽힌다
            if body["items"] or not body["complete"] or left <= 0 or request.app["closing"].is_set():
                return reply(body)
            await asyncio.sleep(min(POLL, left))      # 받는 쪽이 끊으면 여기서 취소된다(__main__ 의 handler_cancellation)

    def build(request, since, after, limit, cluster):
        cfg, store = request.app["cfg"], request.app["store"]
        terms = [t.strip() for t in request.query.get("terms", "").split(",") if t.strip()]
        unknown = set(terms) - set(vocabulary)
        if unknown:
            raise ValueError(f"이 경로에서 쓸 수 없는 검색어: {', '.join(sorted(unknown))[:100]}"
                             f" (가능: {', '.join(vocabulary) or '없음'})")
        items, cursor, more = store.items(kinds, since, after, limit, _flag(request.query, "include_baseline", baseline_default), terms,
                                          cluster or None, expose=True)
        health = [source_view(cfg, store, n) for g in groups for n in src.GROUPS[g]]
        health = list({h["name"]: h for h in health}.values())
        # 처음부터 못 읽는 출처(차단·키 없음)는 not_covered 로 따로 알리고, 되다가 막힌 출처는 complete 를 깬다
        missing = [h["name"] for h in health if h["name"] in cfg.disabled or
                   h["status"] in (BLOCKED, UNSET) and not h["last_success_at"]]
        checked = [h for h in health if h["name"] not in missing]
        return {
            "server_time": iso(store.clock()), "symbol": SYMBOL, "since": iso(since), "count": len(items), "items": items,
            "next_after": cursor, "has_more": more,
            # items 가 비어도 complete=false 면 '새 글 없음'이 아니라 '확인하지 못함'이다
            # DART 는 공시의 정본이라 못 읽으면 언제나 '확인하지 못함'이다
            "complete": bool(checked) and "dart" not in missing and all(h["status"] == OK and not h["stale"] for h in checked),
            "not_covered": missing,
            "sources": [{k: h[k] for k in ("name", "status", "reason", "last_success_at", "stale")} for h in health],
            "text_is_untrusted": True}
    return handler


def _metric(row, key, unit, raw_key=None):
    raw = (row or {}).get(key)
    return {"value": src.num(raw), "raw": raw, "unit": unit, "source_field": raw_key or key}


def is_prev_day(cfg, q, seen, now):
    """현재가가 오늘 거래일의 값이 아니면 True(장 마감 뒤 시간외 값은 오늘 값으로 본다). 거래량을 못 읽으면 판단하지 않는다(null)."""
    at = parse_time(seen)
    if at.date() != now.date() or not cfg.is_trading_day(at.date()) or f"{at:%H:%M}" < "09:00":
        return True
    volume = src.num(q.get("acml_vol"))
    return None if volume is None else volume == 0


def market_view(cfg, store) -> dict:
    now, health = store.clock(), {n: source_view(cfg, store, n) for n in src.GROUPS["market"]}

    def block(name, label, body, as_of, **more):
        h = health[name]
        _, seen = store.fact(FACT.get(name, name))
        return {"source": label, "as_of": as_of, "observed_at": seen, "stale": h["stale"],
                "unavailable_reason": None if body else (h["reason"] or "아직 수집 전"), "data": body, **more}

    q, q_seen = store.fact("quote")
    state = src.trading_state(q or {})
    quote = q and {
        "price": _metric(q, "stck_prpr", "원"), "change": _metric(q, "prdy_vrss", "원"), "change_pct": _metric(q, "prdy_ctrt", "%"),
        "base_price": _metric(q, "stck_sdpr", "원"), "open": _metric(q, "stck_oprc", "원"), "high": _metric(q, "stck_hgpr", "원"),
        "low": _metric(q, "stck_lwpr", "원"), "volume": _metric(q, "acml_vol", "주"),
        "trading_halted": state["거래정지"], "administrative_issue": state["관리종목"],
        "market_warning_code": state["시장경보"], "flags": src.limit_flags(q),
        # KIS 현재가 응답에 체결 시각이 없다. 추정하지 않고 null 로 두고, 오늘 값인지만 알린다
        "trade_at": None, "is_prev_day": is_prev_day(cfg, q, q_seen, now)}
    inv, _ = store.fact("kis_investor")
    flows, flow_date = None, None
    if inv:
        filled = [r for r in inv if src.num(r.get("frgn_ntby_qty")) is not None and src.num(r.get("orgn_ntby_qty")) is not None]
        monday = now.date() - timedelta(days=now.weekday())

        def total(rows):
            return {"dates": [as_day(r["stck_bsop_date"]).isoformat() for r in rows], "unit": "주",
                    "foreign_net": sum(src.num(r["frgn_ntby_qty"]) for r in rows) if rows else None,
                    "institution_net": sum(src.num(r["orgn_ntby_qty"]) for r in rows) if rows else None}
        if filled:
            top, flow_date = filled[0], as_day(filled[0]["stck_bsop_date"]).isoformat()
            flows = {"latest_day": {"date": flow_date, "foreign_net": _metric(top, "frgn_ntby_qty", "주"),
                                    "institution_net": _metric(top, "orgn_ntby_qty", "주"),
                                    "foreign_net_amount": _metric(top, "frgn_ntby_tr_pbmn", "백만원"),
                                    "institution_net_amount": _metric(top, "orgn_ntby_tr_pbmn", "백만원")},
                     "this_week": total([r for r in filled if as_day(r["stck_bsop_date"]) >= monday]),
                     "last_5_sessions": total(filled[:5])}

    def latest(name, date_key):
        rows, _ = store.fact(name)
        return (rows[0], as_day(rows[0][date_key]).isoformat()) if rows else (None, None)
    short, short_day = latest("kis_short_sale", "stck_bsop_date")
    loan, loan_day = latest("kis_loan", "bsop_date")
    bal, bal_day = latest("krx_short_balance", "date")
    return {
        "server_time": iso(now), "symbol": SYMBOL,
        "calendar": {"is_trading_day": cfg.is_trading_day(now.date()),
                     "next_trading_day": next((now.date() + timedelta(days=i)).isoformat() for i in range(1, 15)
                                              if cfg.is_trading_day(now.date() + timedelta(days=i))),
                     "ex_dividend_or_rights": None,
                     "ex_dividend_or_rights_note": "KIS 현재가에 락 구분이 없음 — 등락률은 거래소가 조정한 기준가(base_price) 대비"},
        "quote": block("kis_quote", "KIS inquire-price(KRX)", quote, None,
                       as_of_note="KIS 현재가 응답에는 체결 시각이 없음 — observed_at 은 조회 시각. 휴장일·개장 전 값은 직전 거래일 것"),
        "investor_flow": block("kis_investor", "KIS inquire-investor", flows, flow_date, as_of_note="당일 값은 장 마감 뒤 채워짐"),
        "short_sale": block("kis_short_sale", "KIS daily-short-sale", short and {
            "short_volume": _metric(short, "ssts_cntg_qty", "주"), "short_volume_ratio": _metric(short, "ssts_vol_rlim", "%")}, short_day),
        "short_balance": block("krx_short_balance", "KRX 공매도 통계(pykrx)", bal and {
            "balance": _metric(bal, "공매도잔고", "주"), "balance_amount": _metric(bal, "공매도금액", "원"),
            "ratio_of_listed": _metric(bal, "비중", "%")}, bal_day, as_of_note="KRX 가 약 2거래일 늦게 공개함"),
        "stock_loan": block("kis_loan", "KIS daily-loan-trans(종목)", loan and {
            "balance": _metric(loan, "rmnd_stcn", "주"), "balance_change": _metric(loan, "prdy_rmnd_vrss", "주"),
            "balance_amount": _metric(loan, "rmnd_amt", "백만원")}, loan_day),
        "sources": list(health.values())}


FACT = {"kis_quote": "quote"}


async def market(request):
    return reply(market_view(request.app["cfg"], request.app["store"]))


async def health(request):
    cfg, store = request.app["cfg"], request.app["store"]
    rows = [source_view(cfg, store, n) for n in src.SOURCES]
    return reply({"server_time": iso(store.clock()), "status_values": openapi.STATUSES,
                  "summary": {s: sum(r["status"] == s for r in rows) for s in {r["status"] for r in rows}}, "sources": rows})


async def _body(request) -> dict:
    data = await request.json()
    if not isinstance(data, dict):
        raise ValueError("JSON 객체가 필요함")
    return data


def _text(data, name, limit=300, required=False):
    v = data.get(name)
    if v is None and not required:
        return None
    if not isinstance(v, str) or not v.strip() or len(v) > limit:
        raise ValueError(f"{name} 은 1~{limit}자 문자열")
    return v.strip()


async def create_alert(request):
    cfg, store, d = request.app["cfg"], request.app["store"], await _body(request)
    event_id, dedupe = _text(d, "event_id", 100), _text(d, "dedupe_key", 200)
    category, trust, url = _text(d, "category", 40), _text(d, "trust", 10), _text(d, "url", 1000)
    if not event_id and not (dedupe and d.get("title") and category and trust):
        raise ValueError("event_id 가 없으면 dedupe_key·title·category·trust 가 모두 필요함")
    if category and category not in LABELS:
        raise ValueError(f"category 는 다음 중 하나: {', '.join(LABELS)}")
    if trust and trust not in (CONFIRMED, REPORTED, UNVERIFIED):
        raise ValueError("trust 는 확인됨·보도·미확인")
    if url and not url.startswith(("https://", "http://")):
        raise ValueError("url 은 http(s) 주소")
    names = d.get("recipients", list(cfg.recipients))
    if not isinstance(names, list) or not names or set(names) - set(cfg.recipients) or len(set(names)) != len(names):
        raise ValueError(f"recipients 는 다음의 중복 없는 부분집합: {', '.join(cfg.recipients)}")
    alert, created = store.open_alert(title=_text(d, "title"), category=category, trust=trust, url=url, event_id=event_id,
                                      dedupe_key=dedupe, recipients=[r for r in cfg.recipients if r in names])
    return reply({"created": created, "alert": alert}, 201 if created else 200)


async def deliver(request):
    d, store = await _body(request), request.app["store"]
    if d.get("status") not in ("claimed", "sent", "failed"):
        raise ValueError("status 는 claimed·sent·failed")
    if not isinstance(d.get("takeover", False), bool):
        raise ValueError("takeover 는 true 또는 false")
    return reply({"alert": store.deliver(int(request.match_info["id"]), _text(d, "recipient", 40, True), d["status"],
                                         _text(d, "by", 40, True), _text(d, "note"), d.get("takeover", False))})


async def close(request):
    d = await _body(request)
    return reply({"alert": request.app["store"].close_alert(int(request.match_info["id"]), _text(d, "reason", 200, True))})


async def alerts(request):
    since, _, limit = _query(request)
    store = request.app["store"]
    return reply({"server_time": iso(store.clock()), "alerts": store.alerts(since, _flag(request.query, "open", False), limit)})


async def docs(request):
    return web.Response(text=openapi.PAGE, content_type="text/html", headers={
        "Content-Security-Policy": openapi.CSP, "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer"})


async def openapi_json(request):
    return reply(openapi.spec(request.app["cfg"].public_url))


def _collector_ended(task):
    """수집 루프가 죽은 채 묵은 자료를 계속 내주지 않는다. 프로세스를 끝내면 systemd 가 다시 띄운다."""
    if not task.cancelled():
        log.critical("수집 루프가 멈춤(%s) — 프로세스를 끝냄", type(task.exception()).__name__)
        signal.raise_signal(signal.SIGTERM)


def make_app(cfg: Config, store: Store, collect=True) -> web.Application:
    app = web.Application(middlewares=[guard], client_max_size=64 * 1024)
    app["cfg"], app["store"], app["closing"] = cfg, store, asyncio.Event()

    async def closing(app):                  # 재시작할 때 롱폴링 요청이 55초씩 붙잡지 않게 한다
        app["closing"].set()
    app.on_shutdown.append(closing)
    g, p, base = app.router.add_get, app.router.add_post, BASE
    g(f"{base}/docs", docs)
    g(f"{base}/openapi.json", openapi_json)
    g(f"{base}/disclosures", listing(["disclosure"], ["disclosure"], True))
    g(f"{base}/company-posts", listing(["company_post"], ["company_post"], True))
    g(f"{base}/news", listing(["news"], ["news"], True, src.NEWS_TERMS))
    g(f"{base}/community", listing(["community"], ["community"], True, src.COMMUNITY_TERMS))
    g(f"{base}/counterparties", listing(["counterparty"], ["counterparty"], True))
    g(f"{base}/clinical", listing(["clinical"], ["clinical"], True))
    g(f"{base}/events", listing(None, list(src.GROUPS), False, waitable=True))
    g(f"{base}/market", market)
    g(f"{base}/sources/health", health)
    g(f"{base}/alerts", alerts)
    p(f"{base}/alerts", create_alert)
    p(f"{base}/alerts/{{id:\\d+}}/deliveries", deliver)
    p(f"{base}/alerts/{{id:\\d+}}/close", close)

    async def background(app):
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=TIMEOUT), headers={"User-Agent": src.UA},
                                         connector=aiohttp.TCPConnector(limit=6, limit_per_host=2)) as s:
            task = asyncio.create_task(collect_forever(cfg, store, src.Web(s)))
            task.add_done_callback(_collector_ended)
            yield
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    if collect:
        app.cleanup_ctx.append(background)
    return app


def open_store(cfg) -> Store:
    os.umask(0o077)
    return Store(cfg.db, cfg.baseline_until, now_kst)
