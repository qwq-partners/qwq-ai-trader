"""펩트론 읽기 전용 수집 API — 네트워크 없이 규칙과 HTTP 계약을 확인한다."""
import asyncio
import inspect
import re
import signal
from datetime import date, datetime, timedelta

import pytest
from aiohttp.test_utils import TestClient, TestServer

from tools.peptron_watch import openapi, server
from tools.peptron_watch import sources as src
from tools.peptron_watch.__main__ import main as serve_main
from tools.peptron_watch.__main__ import seed
from tools.peptron_watch.core import (BLOCKED, CONFIRMED, DOWN, HINT_RULES, KST, OK, REPORTED, UNVERIFIED, Store, classify,
                                      normalize_url, parse_time, same_story)
from tools.peptron_watch.server import Config, interval, make_app, run_once

KEY = "k" * 32
BASE = datetime(2026, 12, 23, 23, 59, 59, tzinfo=KST)


class Clock:
    def __init__(self, text="2026-12-28T10:00:00+09:00"):
        self.now = parse_time(text)

    def __call__(self):
        return self.now

    def tick(self, **kw):
        self.now += timedelta(**kw)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def store(clock):
    s = Store(":memory:", BASE, clock)
    yield s
    s.db.close()


@pytest.fixture
def cfg(monkeypatch):
    monkeypatch.setattr(Config, "is_trading_day", staticmethod(lambda d: d.weekday() < 5))
    return Config(api_key=KEY, recipients=("수신자1", "수신자2", "수신자3"))


def news(store, title, key=None, at=None, **kw):
    kw = {"kind": "news", "source": "naver_news", "trust": REPORTED, "relevance": src.relevance(title)} | kw
    store.add(key=key or title, title=title, published=at or store.clock(), **kw)
    return next(i for i in store.items()[0] if i["source_key"] == (key or title))


def call(cfg, store, *steps):
    async def go():
        async with TestClient(TestServer(make_app(cfg, store, collect=False))) as c:
            out = []
            for method, path, body in steps:
                r = await c.request(method, path, json=body, headers={"X-API-Key": KEY})
                out.append((r.status, await r.json()))
            return out
    return asyncio.run(go())


# ── 분류·묶음 ────────────────────────────────────────────────────
@pytest.mark.parametrize("title,want", [
    ("펩트론, 페링과 스마트데포 기술평가 계약 체결", ["tech_evaluation"]),
    ("펩트론, 릴리와 기술이전 본계약 체결", ["license_deal"]),
    ("펩트론 PT403 국내 임상 1상 첫 투여", ["clinical"]),
    ("中 월 1회 비만약, 2상서 체중 9.1% 감소…펩트론 경쟁", ["clinical"]),
    ("펩트론 3 상승 마감", ["price_only"]),
    ("펩트론 주가 6%대 상승", ["price_only"]),
    ("펩트론, 대표이사 인사말 게시", ["other"]),
    ("릴리와 기술이전 전제 평가계약 체결", ["license_deal", "tech_evaluation"]),
    ("기술도입ㆍ이전ㆍ제휴계약체결(자율공시)", ["license_deal"]),
    ("단일판매ㆍ공급계약체결", ["supply"]),
    ("최대주주등소유주식변동신고서", ["ownership"]),
    ("펩트론 급등주 추천 리딩방 입장", ["ad"]),
])
def test_classify(title, want):
    assert classify(title) == want


def test_evaluation_and_license_never_share_a_cluster(store):
    a = news(store, "펩트론, 릴리와 스마트데포 기술평가 계약 체결")
    b = news(store, "펩트론, 릴리와 스마트데포 기술이전 계약 체결")
    assert a["cluster"]["id"] != b["cluster"]["id"]
    assert a["categories"] == ["tech_evaluation"] and b["categories"] == ["license_deal"]
    assert a["alert_hint"]["candidate"] and b["alert_hint"]["candidate"]
    assert not same_story("펩트론 릴리 기술평가 계약 체결", "펩트론 릴리 기술평가 계약 종료")
    assert not same_story("펩트론 PT403 임상 1상 투여", "펩트론 PT403 임상 2상 투여")
    assert not same_story("펩트론, 릴리와 기술평가 계약 체결", "펩트론, 페링과 기술평가 계약 체결")
    assert not same_story("펩트론, 가나제약과 기술평가 계약 체결", "펩트론, 다라바이오와 기술평가 계약 체결")
    assert not same_story("펩트론 PT403 임상 1상 첫 투여", "펩트론 PT403 임상 1상 투여 완료")
    mixed = news(store, "펩트론, 라이선스 옵션 포함 기술평가 계약 체결")
    assert mixed["needs_review"]
    with pytest.raises(ValueError):
        store.open_alert(title=None, category=None, trust=None, url=None, event_id=mixed["id"], dedupe_key=None, recipients=["수신자2"])


def test_duplicate_confirmation_and_unverified(store):
    first = news(store, "펩트론, 오송 제2공장 착공 시작")
    dup = news(store, "펩트론 오송 제2공장 착공 시작했다")
    official = news(store, "오송 제2공장 착공 시작", kind="company_post", source="company_news", trust=CONFIRMED)
    assert dup["cluster"]["id"] == first["cluster"]["id"] == official["cluster"]["id"]
    assert (dup["cluster"]["role"], official["cluster"]["role"]) == ("duplicate", "confirmation")
    assert not dup["alert_hint"]["candidate"] and official["alert_hint"]["candidate"]
    rumor = news(store, "펩트론 본계약 임박", kind="community", source="dcinside", trust=UNVERIFIED, cluster=False)
    assert not rumor["alert_hint"]["candidate"]
    assert not news(store, "[특징주] 펩트론, 기술이전 기대감에 강세")["alert_hint"]["candidate"]


def test_seeded_baseline_suppresses_follow_up(store):
    assert seed(store, [{"title": "펩트론, 월 1회 비만약 PT403 임상 1상 첫 투여", "date": "2026-12-23"}]) == 1
    later = news(store, "펩트론 월 1회 비만약 PT403 임상 1상 첫 투여 시작")
    assert not later["baseline"] and not later["alert_hint"]["candidate"]
    with pytest.raises(SystemExit):
        seed(store, [{"title": "날짜 없음"}])


# ── 시각·커서·원본 키 ───────────────────────────────────────────────
def test_time_key_and_cursor(store, clock):
    assert parse_time("2026-12-26T09:00:00 09:00") == parse_time("2026-12-26T00:00:00Z")
    assert normalize_url("http://A.com/x/?utm_source=q&id=1#f") == normalize_url("https://a.com/x?id=1")
    assert normalize_url("javascript:alert(1)") is None
    future = news(store, "미래 기사", at=clock() + timedelta(days=1))
    assert future["published_at"] is None and "미래" in future["published_note"] and future["details"]["published_raw"]
    news(store, "제목 하나", key="u1")
    changed = news(store, "제목 둘", key="u1")
    assert changed["title"] == "제목 둘" and changed["details"]["previous_titles"] == ["제목 하나"]
    page, cursor, more = store.items(limit=1)
    assert more and len(page) == 1
    rest, end, more = store.items(after=cursor, limit=1)
    assert not more and rest[0]["source_key"] == "u1"
    assert store.items(since=clock() + timedelta(hours=1)) == ([], end, False)      # 빈 결과도 커서는 끝으로 간다
    assert store.items(["disclosure"])[1] == end and store.items(after=end)[1] == end


def test_disclosure_has_date_only_and_reason(store):
    src.add_disclosure(store, "20261228000123", "[기재정정]주요사항보고서(유상증자결정)", date(2026, 12, 28), filer="펩트론", remark="코정")
    # 같은 접수번호가 IR 사이트에서 다시 와도 새 항목이 아니다
    assert not src.add_disclosure(store, "20261228000123", "주요사항보고서", date(2026, 12, 28), via="company_ir")
    got = store.items(["disclosure"])[0]
    assert len(got) == 1 and got[0]["published_at"] is None and got[0]["published_date"] == "2026-12-28"
    assert "접수일만" in got[0]["published_note"] and got[0]["details"]["is_correction"]
    assert got[0]["alert_hint"]["candidate"]
    src.add_disclosure(store, "20261228000124", "투자판단관련주요경영사항", date(2026, 12, 28))
    src.add_disclosure(store, "20261228000125", "주주총회소집결의", date(2026, 12, 28))
    assert [i["alert_hint"]["candidate"] for i in store.items(["disclosure"])[0]] == [True, True, False]


def test_date_only_item_on_a_partial_baseline_day_is_new(clock):
    s = Store(":memory:", parse_time("2026-12-23T15:00:00+09:00"), clock)
    src.add_disclosure(s, "20261223000001", "주요사항보고서", date(2026, 12, 23))
    src.add_disclosure(s, "20261222000001", "주요사항보고서", date(2026, 12, 22))
    assert [i["baseline"] for i in s.items()[0]] == [False, True]
    s.db.close()


def test_dart_catches_up_after_a_long_stop(store, cfg, clock):
    cfg.dart_key, seen = "x", []

    class Web:
        async def json(self, url, params):
            seen.append(params["bgn_de"])
            return {"status": "013"}
    store.report("dart", count=0)
    clock.tick(days=30)
    asyncio.run(src.dart(Web(), store, cfg))
    assert seen == ["20261218"]


# ── 출처 장애와 회복 ──────────────────────────────────────────────
def test_outage_opens_once_and_closes_on_recovery(store, clock):
    store.report("dart", count=1)
    for _ in range(5):
        store.report("dart", error="HTTP 500")
    assert store.source("dart")["status"] == DOWN
    out = store.items(["source_health"])[0]
    assert [i["categories"] for i in out] == [["source_outage"]]
    alert, created = store.open_alert(title=None, category=None, trust=None, url=None, event_id=out[0]["id"], dedupe_key=None,
                                      recipients=["수신자1"])
    assert created and alert["closed_at"] is None
    store.report("dart", count=0)
    assert store.source("dart")["status"] == OK and store.alert(alert["id"])["close_reason"] == "출처 회복"
    back = store.items(["source_health"])[0][-1]
    assert back["categories"] == ["source_recovered"] and back["alert_hint"]["candidate"]
    store.report("fmkorea", error="막힘", blocked=True)      # 처음부터 막힌 곳은 장애 이벤트가 아니다
    assert store.source("fmkorea")["status"] == BLOCKED and len(store.items(["source_health"])[0]) == 2
    clock.tick(hours=1)
    store.report("dart", error="DART 인증키 문제", unset=True)     # 되던 출처의 키가 만료된 것도 장애다
    store.report("dart", count=0)
    out = store.items(["source_health"])[0][2:]
    assert [i["categories"][0] for i in out] == ["source_outage", "source_recovered"]
    assert [i["alert_hint"]["candidate"] for i in out] == [True, False]      # 알린 적 없는 장애의 회복은 알리지 않는다
    store.report("mfds", error="키 없음", unset=True)            # 처음부터 키가 없는 것은 장애가 아니다
    assert len(store.items(["source_health"])[0]) == 4


def test_probe_failure_does_not_break_complete(store, cfg):
    class Web:
        async def get(self, url):
            raise src.SourceError("응답 시간 초과")
        page = get
    for name in ("kind", "clien"):
        with pytest.raises(src.Unset):
            asyncio.run(src.SOURCES[name][0](Web(), store, cfg))


def test_collector_errors_never_carry_secrets(store, cfg, monkeypatch, caplog):
    async def boom(web, store, cfg):
        raise RuntimeError("https://x/?crtfc_key=SECRET123")
    monkeypatch.setitem(src.SOURCES, "dart", (boom, 60, 60, "weekday"))
    asyncio.run(run_once(cfg, store, None, "dart"))
    assert "RuntimeError" in store.source("dart")["reason"]
    assert "SECRET123" not in store.source("dart")["reason"] + caplog.text
    assert KEY not in repr(cfg)


# ── 시세 ─────────────────────────────────────────────────────────
Q = {"stck_prpr": "108000", "prdy_ctrt": "8.00", "stck_sdpr": "100000", "stck_hgpr": "110500", "stck_lwpr": "99000",
     "acml_vol": "10", "temp_stop_yn": "N", "mang_issu_cls_code": "N", "mrkt_warn_cls_code": "00", "iscd_stat_cls_code": "55"}


def test_ten_percent_fires_once_and_not_before_open(store, cfg, clock):
    clock.now = parse_time("2026-12-28T08:30:00+09:00")
    src.market_events(store, cfg, Q, Q)
    clock.now = parse_time("2026-12-26T11:00:00+09:00")       # 토요일
    src.market_events(store, cfg, Q, Q)
    assert store.items()[0] == []
    clock.now = parse_time("2026-12-28T10:00:00+09:00")
    src.market_events(store, cfg, Q, Q)
    src.market_events(store, cfg, Q | {"stck_prpr": "109000"}, Q)
    got = store.items(["market"])[0]
    assert len(got) == 1 and got[0]["categories"] == ["price_move"] and got[0]["alert_hint"]["candidate"]
    src.market_events(store, cfg, Q | {"iscd_stat_cls_code": "58", "stck_hgpr": "0"}, Q)
    halted = store.items(["market"])[0][-1]
    assert halted["categories"] == ["trading_state"] and halted["title"] == "펩트론 거래정지 상태 변경: 아니오 → 예"


def test_ten_percent_boundary_is_exact():
    """100000 * 1.1 은 실수로 110000 보다 크다 — 정확히 10% 에 닿은 값도 잡아야 한다."""
    at = lambda hi, lo: src.limit_flags({"stck_sdpr": "100000", "stck_hgpr": str(hi), "stck_lwpr": str(lo), "prdy_ctrt": "0"})
    assert at(110000, 90000) == {"reached_up_10": True, "reached_down_10": True, "now_beyond_10": False}
    assert at(109900, 90100) == {"reached_up_10": False, "reached_down_10": False, "now_beyond_10": False}


def test_schedule(cfg):
    ok, bad = {"status": OK, "consecutive_failures": 0}, {"status": DOWN, "consecutive_failures": 9}
    mon, night, sat = (parse_time(t) for t in ("2026-12-28T10:00", "2026-12-28T21:00", "2026-12-26T10:00"))
    assert interval(cfg, "dart", mon, ok) == 60 and interval(cfg, "naver_blog", mon, ok) == 3600
    assert interval(cfg, "dart", night, ok) == interval(cfg, "kis_quote", sat, ok) == 10800
    assert interval(cfg, "dart", mon, bad) == 900
    assert interval(cfg, "dart", mon, {"status": BLOCKED, "consecutive_failures": 1}) == 3600


# ── 파서 ─────────────────────────────────────────────────────────
def test_parsers_fail_loudly_when_the_page_changes():
    body = '<table><tr><td>7</td><td><a href="ds4_1_1.html?db=newsp&no=127&c=view">PT403 첫 투여</a></td><td>2026-12-23</td></tr></table>'
    assert src.board_rows(body.encode(), "newsp") == [("127", "PT403 첫 투여", date(2026, 12, 23))]
    for bad in (lambda: src.board_rows(b"<html/>", "newsp"), lambda: src.dc_rows(b"<html/>"), lambda: src.blind_rows(b"<html/>"),
                lambda: src._xml_items(b"<html/>"), lambda: src._xml_items(b'<!DOCTYPE x [<!ENTITY a "b">]><rss/>'),
                lambda: src.dart_rows({"status": "020"})):
        with pytest.raises(src.SourceError):
            bad()
    assert src.dart_rows({"status": "013"}) == []
    with pytest.raises(src.Unset):
        src.dart_rows({"status": "010"})


def test_partner_skips_one_broken_page_but_reports_it(store, cfg):
    item = "<item><title>{0}</title><link>https://p.com/{0}</link><guid>{0}</guid><pubDate>Mon, 28 Dec 2026 00:00:00 GMT</pubDate></item>"

    class Web:
        async def page(self, url):
            if url.endswith("feed"):
                return self.feed()
            if url.endswith("bad"):
                raise src.Blocked("HTTP 403")
            return b"<p>agreement with Peptron</p>"

        def feed(self):
            return f"<rss><channel>{item.format('good')}{item.format('peptron-bad')}</channel></rss>".encode()
    with pytest.raises(src.SourceError) as e:
        asyncio.run(src._partner("ferring", "https://p.com/feed")(Web(), store, cfg))
    got = store.items(["counterparty"])[0]
    assert not isinstance(e.value, src.Blocked)                # 글 하나가 막힌 것이 출처 전체의 접근불가는 아니다
    assert [i["title"] for i in got] == ["peptron-bad", "good"] and all(i["details"]["mentions_peptron"] for i in got)
    assert "body_note" in got[0]["details"]


def test_kis_does_not_call_with_an_expired_token(cfg, tmp_path):
    f = tmp_path / "token.json"
    f.write_text('{"token": "t", "expires_at": "2020-01-01T00:00:00"}')
    cfg.kis_key = cfg.kis_secret = "x"
    cfg.kis_token_file = str(f)
    with pytest.raises(src.SourceError, match="만료"):
        asyncio.run(src.kis_get(None, cfg, "inquire-price", {}))


# ── HTTP ─────────────────────────────────────────────────────────
def test_http_contract(store, cfg):
    for n in src.SOURCES:
        store.report(n, error="막힘", blocked=True) if n in ("kind", "fmkorea") else store.report(n, count=0)
    event = news(store, "펩트론, 릴리와 기술이전 본계약 체결")
    b = "/v1/peptron"
    r = call(cfg, store, *[("GET", f"{b}/{p}", None) for p in ("disclosures", "company-posts", "news", "market", "community", "counterparties",
                                                       "clinical", "events", "sources/health", "alerts")])
    assert [s for s, _ in r] == [200] * 10
    assert r[0][1]["complete"] and r[0][1]["not_covered"] == ["kind"]
    assert r[3][1]["quote"]["data"] is None and r[3][1]["quote"]["unavailable_reason"]
    assert r[7][1]["items"][0]["id"] == event["id"]
    bad = call(cfg, store, *[("GET", f"{b}/{p}", None) for p in ("news?since=어제", "news?limit=9999", "news?terms=PT403", "disclosures?terms=펩트론", "none", f"news?after={10 ** 30}")],
               ("POST", f"{b}/news", {}), ("POST", f"{b}/alerts", {"title": "x"}), ("POST", f"{b}/alerts", {"event_id": "없음"}))
    assert [s for s, _ in bad] == [400, 400, 400, 400, 404, 400, 405, 400, 404] and all("error" in j for _, j in bad)
    empty = Store(":memory:", BASE, store.clock)               # 읽은 출처가 하나도 없으면 완료가 아니다
    for n in src.SOURCES:
        empty.report(n, error="막힘", blocked=True)
    assert not any(j["complete"] for _, j in call(cfg, empty, *[("GET", f"{b}/{p}", None) for p in ("news", "clinical", "disclosures")]))
    empty.db.close()
    assert call(cfg, store, ("GET", f"{b}/events?include_baseline=True", None))[0][0] == 200      # requests 는 True 를 이렇게 보낸다
    store.report("dart", error="HTTP 403", blocked=True)       # 되다가 막히면 '새 공시 없음'으로 읽히면 안 된다
    assert call(cfg, store, ("GET", f"{b}/disclosures", None))[0][1]["complete"] is False


def test_auth_is_required_everywhere(store, cfg):
    async def go():
        async with TestClient(TestServer(make_app(cfg, store, collect=False))) as c:
            return [(await c.get(p, headers=h)).status for p in ("/v1/peptron/news", "/none") for h in ({}, {"X-API-Key": "틀림"}, {"X-API-Key": "\udcff"})]
    assert asyncio.run(go()) == [401] * 6
    for env in ({"PEPTRON_API_KEY": "short"}, {"PEPTRON_API_KEY": KEY}, {"PEPTRON_API_KEY": KEY, "PEPTRON_RECIPIENTS": "가,가"}):
        with pytest.raises(SystemExit):
            Config.from_env(env)
    assert Config.from_env({"PEPTRON_API_KEY": KEY, "PEPTRON_RECIPIENTS": "가, 나"}).recipients == ("가", "나")


def test_plain_http_from_outside_is_refused(store, cfg):
    async def go():
        async with TestClient(TestServer(make_app(cfg, store, collect=False))) as c:
            return [(await c.get(f"{openapi.BASE}/{p}", headers={"X-API-Key": KEY} | h)).status
                    for p in ("events", "docs") for h in ({"X-Forwarded-Proto": "http"}, {"X-Forwarded-Proto": "https"}, {})]
    assert asyncio.run(go()) == [403, 200, 200] * 2


def test_alert_ledger_order_claim_and_dedupe(store, cfg, clock):
    b = "/v1/peptron/alerts"
    first = news(store, "펩트론, 릴리와 기술이전 본계약 체결")
    dup = news(store, "펩트론 릴리와 기술이전 본계약 체결했다")
    (s1, a), (s2, again) = call(cfg, store, ("POST", b, {"event_id": first["id"]}), ("POST", b, {"event_id": dup["id"]}))
    assert (s1, s2) == (201, 200) and a["alert"]["id"] == again["alert"]["id"]
    assert [d["recipient"] for d in a["alert"]["deliveries"]] == ["수신자1", "수신자2", "수신자3"] and a["alert"]["next_recipient"] == "수신자1"
    url = f"{b}/{a['alert']['id']}/deliveries"
    step = lambda who, status, by: ("POST", url, {"recipient": who, "status": status, "by": by})
    assert call(cfg, store, step("수신자1", "sent", "A"))[0][0] == 409      # 선점 없이 보냈다고 기록할 수 없다
    r = call(cfg, store, step("수신자1", "claimed", "A"), step("수신자1", "claimed", "B"), step("수신자1", "sent", "A"), step("수신자1", "sent", "A"),
             step("수신자2", "claimed", "A"))
    assert [s for s, _ in r] == [200, 409, 200, 409, 200] and r[2][1]["alert"]["next_recipient"] == "수신자2"
    done = r[2][1]["alert"]["deliveries"][0]                    # 선점·발송 시각이 장부에 남는다
    assert done["claimed_at"] == done["sent_at"] == "2026-12-28T10:00:00+09:00" and r[4][1]["alert"]["deliveries"][2]["claimed_at"] is None
    assert call(cfg, store, step("수신자2", "claimed", "A"))[0][0] == 409      # 이름이 같은 다른 실행도 막는다
    clock.tick(minutes=11)                                     # 결과 없이 10분이 지나면 '보냈는지 모름' — 확인했다고 밝혀야 넘겨받는다
    s, j = call(cfg, store, step("수신자2", "claimed", "B"))[0]
    assert s == 409 and "takeover" in j["error"]["message"] and "A" in j["error"]["message"]
    assert call(cfg, store, ("POST", url, {"recipient": "수신자2", "status": "claimed", "by": "B", "takeover": "yes"}))[0][0] == 400
    assert [s for s, _ in call(cfg, store, ("POST", url, {"recipient": "수신자2", "status": "claimed", "by": "B", "takeover": True}),
                                       step("수신자2", "sent", "A"), step("수신자2", "failed", "B"), step("수신자2", "claimed", "A"),
                                       step("수신자2", "sent", "A"))] == [200, 409, 200, 200, 200]


def test_closed_alert_stops_further_sending(store, cfg):
    b = "/v1/peptron/alerts"
    event = news(store, "펩트론, 릴리와 기술이전 본계약 체결")
    assert call(cfg, store, ("POST", b, {"event_id": event["id"], "dedupe_key": "x"}))[0][0] == 400      # 같은 사건이 둘로 갈리지 않게
    aid = call(cfg, store, ("POST", b, {"event_id": event["id"]}))[0][1]["alert"]["id"]
    step = lambda who, status: ("POST", f"{b}/{aid}/deliveries", {"recipient": who, "status": status, "by": "A"})
    r = call(cfg, store, step("수신자1", "claimed"), ("POST", f"{b}/{aid}/close", {"reason": "정정"}), step("수신자2", "claimed"), step("수신자1", "sent"))
    assert [s for s, _ in r] == [200, 200, 409, 200]            # 보내던 것은 기록할 수 있고, 새로 보내지는 못한다
    assert r[3][1]["alert"]["next_recipient"] is None and not r[3][1]["alert"]["complete"]
    again = call(cfg, store, ("POST", b, {"event_id": event["id"]}))[0]
    assert again[0] == 200 and again[1]["alert"]["closed_at"] and again[1]["alert"]["next_recipient"] is None


# ── 명세(OpenAPI)와 실제 응답 ─────────────────────────────────────────
def conforms(schema, value, at="$"):
    """명세에 없는 필드도, 빠진 필드도, 다른 타입도 실패시킨다."""
    if "$ref" in schema:
        schema = openapi.SCHEMAS[schema["$ref"].rsplit("/", 1)[-1]]
    kinds = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "object": dict, "array": list, "null": type(None)}
    types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
    assert any(isinstance(value, kinds[t]) and (t == "boolean" or not isinstance(value, bool)) for t in types), (at, types, value)
    assert "enum" not in schema or value in schema["enum"], (at, value)
    if isinstance(value, dict) and "properties" in schema:
        assert set(schema["required"]) <= set(value) <= set(schema["properties"]), (at, set(value) ^ set(schema["properties"]))
        for k, v in value.items():
            conforms(schema["properties"][k], v, f"{at}.{k}")
    for i, v in enumerate(value if isinstance(value, list) else ()):
        conforms(schema["items"], v, f"{at}[{i}]")


def test_openapi_describes_exactly_what_the_server_returns(store, cfg):
    spec, b = openapi.spec("https://api.example.com"), openapi.BASE
    routes = {(r.method.lower(), r.resource.canonical) for r in make_app(cfg, store, collect=False).router.routes() if r.method != "HEAD"}
    documented = {(m, p) for p, ops in spec["paths"].items() for m in ops}
    assert routes == documented | {("get", f"{b}/docs"), ("get", f"{b}/openapi.json")}
    assert spec["servers"][0]["url"] == "https://api.example.com" and [s["url"] for s in openapi.spec("")["servers"]] == ["/"]

    def check(method, path, results):
        for (status, body), url in results:
            conforms(spec["paths"][f"{b}/{path}"][method]["responses"][str(status)]["content"]["application/json"]["schema"], body, url)

    gets = [p[len(b) + 1:] for p, ops in spec["paths"].items() if "get" in ops]
    event = news(store, "펩트론, 릴리와 기술이전 본계약 체결")
    src.add_disclosure(store, "20261228000123", "주요사항보고서", date(2026, 12, 28), filer="펩트론", remark="")
    seed(store, [{"title": "기준선", "date": "2026-12-23"}])
    for _ in range(3):
        store.report("dart", error="HTTP 500") if store.source("dart")["last_success_at"] else store.report("dart", count=1)
    store.report("dart", error="HTTP 500")
    call(cfg, store, ("POST", f"{b}/alerts", {"event_id": event["id"]}))
    for filled in (False, True):                                # 값이 없을 때와 있을 때 모두 명세와 같아야 한다
        if filled:
            store.put_fact("quote", Q)
            store.put_fact("kis_investor", [{"stck_bsop_date": "20261228", "frgn_ntby_qty": "-5", "orgn_ntby_qty": "3", "frgn_ntby_tr_pbmn": "1",
                                             "orgn_ntby_tr_pbmn": "2"}])
            store.put_fact("kis_short_sale", [{"stck_bsop_date": "20261228", "ssts_cntg_qty": "1", "ssts_vol_rlim": "0.5"}])
            store.put_fact("kis_loan", [{"bsop_date": "20261228", "rmnd_stcn": "1", "prdy_rmnd_vrss": "0", "rmnd_amt": "9"}])
            store.put_fact("krx_short_balance", [{"date": "20261224", "공매도잔고": 1.0, "공매도금액": 2.0, "비중": 0.1}])
        for p in gets:
            url = f"{b}/{p}" + ("?include_baseline=1" if p == "events" else "")
            got = call(cfg, store, ("GET", url, None))
            assert got[0][0] == 200
            check("get", p, [(got[0], url)])
    assert {i["kind"] for i in store.items()[0]} >= {"news", "disclosure", "seed", "source_health"}

    post = lambda path, body, i=1: check("post", path, [(call(cfg, store, ("POST", f"{b}/" + path.replace("{id}", str(i)), body))[0], path)])
    manual = {"dedupe_key": "k", "title": "직접", "category": "other", "trust": REPORTED}
    for body in (manual, manual, {"event_id": "없음"}, {}):
        post("alerts", body)
    sent = {"recipient": "수신자1", "status": "claimed", "by": "A"}
    for body, i in ((sent, 1), (sent | {"by": "B"}, 1), (sent | {"status": "x"}, 1), (sent, 99)):
        post("alerts/{id}/deliveries", body, i)
    for body, i in (({"reason": "끝"}, 1), ({}, 1), ({"reason": "끝"}, 99)):
        post("alerts/{id}/close", body, i)


def test_docs_open_without_a_key_and_reveal_nothing(store, cfg):
    async def go():
        async with TestClient(TestServer(make_app(cfg, store, collect=False))) as c:
            page, spec, denied = [await c.get(f"{openapi.BASE}/{p}") for p in ("docs", "openapi.json", "events")]
            conforms(openapi.SCHEMAS["Error"], await denied.json())
            return page.status, spec.status, denied.status, await page.text() + await spec.text(), page.headers["Content-Security-Policy"]
    ok, ok2, denied, text, csp = asyncio.run(go())
    assert (ok, ok2, denied) == (200, 200, 401)
    assert not [x for x in (KEY, *cfg.recipients, "127.0.0.1", cfg.db) if x in text]
    assert text.count('integrity="sha384-') == 2 and "unsafe-inline" not in csp.split("script-src")[1]


# ── 상주 실행 ─────────────────────────────────────────────────────
def test_a_failing_database_does_not_hammer_the_source(store, cfg, monkeypatch):
    calls = []

    async def fake(web, store, cfg):
        calls.append(1)
        return 0

    def full(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(src, "SOURCES", {"dart": (fake, 60, 60, "weekday")})
    monkeypatch.setattr(server, "TICK", 0)
    monkeypatch.setattr(store, "report", full)

    async def go():
        t = asyncio.create_task(server.collect_forever(cfg, store, None))
        await asyncio.sleep(0.5)
        t.cancel()
        await asyncio.gather(t, return_exceptions=True)
    asyncio.run(go())
    assert len(calls) == 1


def test_a_dead_collector_ends_the_process(monkeypatch):
    sent = []
    monkeypatch.setattr(signal, "raise_signal", sent.append)

    async def go():
        async def boom():
            raise RuntimeError
        for t in (asyncio.create_task(boom()), asyncio.create_task(asyncio.sleep(9))):
            t.add_done_callback(server._collector_ended)
        t.cancel()                                              # 정상 종료(취소)는 신호를 보내지 않는다
        await asyncio.sleep(0.01)
    asyncio.run(go())
    assert sent == [signal.SIGTERM]


# ── 단계별 시각·롱폴링·묶음 조회 (2026-12-30) ─────────────────────────
def test_stage_timestamps_never_guess(store, cfg, clock):
    for n in src.SOURCES:
        store.report(n, count=0)
    timed = news(store, "펩트론, 릴리와 기술이전 본계약 체결", at=clock() - timedelta(minutes=3))
    src.add_disclosure(store, "20261228000123", "주요사항보고서", date(2026, 12, 28))
    store.add(kind="community", source="naver_cafe", key="c1", title="펩트론 글", trust=UNVERIFIED, cluster=False)
    src.market_events(store, cfg, Q, Q)
    got = {i["source"]: i for i in store.items()[0]}
    assert (timed["source_published_at"], timed["time_precision"]) == ("2026-12-28T09:57:00+09:00", "minute")
    assert (got["dart"]["source_published_at"], got["dart"]["time_precision"]) == (None, "date")
    assert (got["naver_cafe"]["source_published_at"], got["naver_cafe"]["time_precision"]) == (None, None)
    rss = news(store, "Lilly and Peptron announce", kind="counterparty", source="lilly", cluster=False)      # 시각의 정밀도를 확인하지 못한 출처
    assert rss["source_published_at"] == "2026-12-28T10:00:00+09:00" and rss["time_precision"] == "date"
    # 주가 사건의 published_at 은 감지 시각이다 — 원천이 준 시각인 것처럼 내보내지 않는다
    assert got["kis_quote"]["published_at"] and (got["kis_quote"]["source_published_at"], got["kis_quote"]["time_precision"]) == (None, None)
    assert {i["api_visible_at"] for i in got.values()} == {None}       # 아직 응답에 나간 적이 없다
    url = "/v1/peptron/events?include_baseline=true"
    first = call(cfg, store, ("GET", url, None))[0][1]["items"]
    clock.tick(minutes=5)
    assert len(first) == 5 and {i["api_visible_at"] for i in first} == {"2026-12-28T10:00:00+09:00"}
    assert call(cfg, store, ("GET", url, None))[0][1]["items"] == first       # 처음 나간 시각은 다시 불러도 바뀌지 않는다
    assert {r for i in first for r in i["alert_hint"]["matched_rules"][:1]} <= set(HINT_RULES)
    assert set(re.findall(r'return (?:True|False), "[^"]+", "(\w+)"', inspect.getsource(Store._hint))) == set(HINT_RULES)


def test_listing_survives_a_database_that_cannot_be_written(store, cfg):
    news(store, "펩트론, 릴리와 기술이전 본계약 체결")
    store.db.execute("PRAGMA query_only=ON")                    # 디스크가 찼을 때처럼 쓰기만 실패한다
    status, body = call(cfg, store, ("GET", "/v1/peptron/events", None))[0]
    store.db.execute("PRAGMA query_only=OFF")
    assert status == 200 and [i["api_visible_at"] for i in body["items"]] == [None]      # 저장하지 못한 시각은 싣지 않는다


def test_old_database_gains_the_column_without_inventing_times(tmp_path, clock):
    path = tmp_path / "watch.sqlite3"
    old = Store(path, BASE, clock)
    news(old, "펩트론, 오송 제2공장 착공 시작")
    old.db.execute("ALTER TABLE items DROP COLUMN api_visible_at")       # 2026-12-26 배포본이 만든 자료의 모양
    old.db.execute("DELETE FROM facts WHERE name='api_visible_from'")
    old.db.close()
    half = Store(path, BASE, clock)                             # 열만 생기고 기록 시작 시각이 없는 채로 멈췄어도 다음에 채운다
    half.db.execute("DELETE FROM facts WHERE name='api_visible_from'")
    half.db.close()
    clock.tick(hours=1)
    s = Store(path, BASE, clock)
    news(s, "펩트론, 릴리와 기술이전 본계약 체결")
    before, after = s.items(expose=True)[0]
    assert before["api_visible_at"] is None and after["api_visible_at"] == "2026-12-28T11:00:00+09:00"
    s.db.close()
    again = Store(path, BASE, clock)                                    # 다시 열어도 기록 시작 시각은 그대로다
    assert again.visible_from == "2026-12-28T11:00:00+09:00"
    again.db.close()


def test_long_poll_answers_on_arrival_and_never_holds_an_unchecked_list(store, cfg, monkeypatch):
    monkeypatch.setattr(server, "POLL", 0.02)
    for n in src.SOURCES:
        store.report(n, count=0)
    b, head = "/v1/peptron", {"X-API-Key": KEY}

    async def go():
        app = make_app(cfg, store, collect=False)
        async with TestClient(TestServer(app)) as c:
            loop = asyncio.get_running_loop()

            async def timed(path):
                began, r = loop.time(), await c.get(b + path, headers=head)
                return r.status, await r.json(), loop.time() - began
            known = lambda: store.add(kind="seed", source="seed", key="s1", title="이미 알려진 일", trust=CONFIRMED, baseline=True,
                                      day=date(2026, 12, 23))
            loop.call_later(0.2, known)                                 # 걸러지는 항목만 오면 계속 기다리고, 커서는 끝으로 간다
            idle = await timed("/events?wait=1")
            loop.call_later(0.2, news, store, "펩트론, 릴리와 기술이전 본계약 체결")
            hit = await timed(f"/events?after={idle[1]['next_after']}&wait=30")
            cursor = hit[1]["next_after"]
            gone = asyncio.ensure_future(c.get(f"{b}/events?after={cursor}&wait=30", headers=head))
            await asyncio.sleep(0.1)
            gone.cancel()                                               # 받는 쪽이 끊으면 그 뒤에 온 항목을 '나갔다'고 적지 않는다
            assert "handler_cancellation=True" in inspect.getsource(serve_main)      # 시험 서버는 늘 취소한다. 실제 실행도 같아야 한다
            await asyncio.sleep(0.1)
            unseen = news(store, "펩트론, 오송 제2공장 착공 시작")
            await asyncio.sleep(0.2)
            unseen = next(i for i in store.items()[0] if i["id"] == unseen["id"])
            cursor = (await timed(f"/events?after={cursor}"))[1]["next_after"]
            loop.call_later(0.2, lambda: asyncio.ensure_future(app.shutdown()))      # 재시작 때 붙잡고 있지 않는다
            closing = await timed(f"/events?after={cursor}&wait=30")
            app["closing"].clear()
            store.report("dart", error="HTTP 403", blocked=True)
            cursor = (await timed(f"/events?after={cursor}&wait=30"))[1]["next_after"]      # 장애 사건 자체는 새 항목으로 바로 온다
            unsure = await timed(f"/events?after={cursor}&wait=30")
            bad = [(await timed(p))[0] for p in ("/events?wait=56", "/events?wait=-1", "/events?wait=x", "/news?wait=1")]
            empty = (await timed("/events?wait="))[0]                   # 빈 값은 after= 처럼 기본값이다
            return idle, hit, unseen, closing, unsure, bad, empty
    idle, hit, unseen, closing, unsure, bad, empty = asyncio.run(go())
    assert idle[1]["items"] == [] and idle[1]["complete"] and 0.9 <= idle[2] < 5       # 없으면 끝까지 기다린 뒤 빈 목록
    assert idle[1]["next_after"] == 1
    assert [i["title"] for i in hit[1]["items"]] == ["펩트론, 릴리와 기술이전 본계약 체결"] and hit[2] < 5
    assert unseen["api_visible_at"] is None
    assert closing[1]["items"] == [] and closing[2] < 5
    assert unsure[1]["items"] == [] and unsure[1]["complete"] is False and unsure[2] < 5       # 확인 못 한 출처가 있으면 기다리지 않는다
    assert bad == [400, 400, 400, 400] and empty == 200


def test_cluster_lookup_keeps_every_item_and_hints_name_their_rule(store, cfg):
    first = news(store, "펩트론, 오송 제2공장 착공 시작")
    dup = news(store, "펩트론 오송 제2공장 착공 시작했다")
    other = news(store, "펩트론, 릴리와 기술이전 본계약 체결")
    assert first["alert_hint"]["matched_rules"] == ["alert_category", "category:osong_plant"]
    assert dup["alert_hint"]["matched_rules"] == ["duplicate_report", "category:osong_plant"]
    src.add_disclosure(store, "20261228000124", "투자판단관련주요경영사항", date(2026, 12, 28))
    assert store.items(["disclosure"])[0][0]["alert_hint"]["matched_rules"] == ["unclassified_disclosure"]
    b = "/v1/peptron/events?cluster="
    whole, one, none = (j["items"] for _, j in call(cfg, store, *[("GET", b + c, None) for c in (first["cluster"]["id"], other["id"], "없음")]))
    assert [(i["id"], i["cluster"]["role"], i["cluster"]["is_head"]) for i in whole] == [(first["id"], "representative", True),
                                                                                            (dup["id"], "duplicate", False)]
    assert store.items(["disclosure"])[0][0]["cluster"] == {"id": store.items(["disclosure"])[0][0]["cluster"]["id"], "role": "none", "size": 1,
                                                            "includes_baseline": False, "is_head": True}       # 공시는 묶지 않는다
    assert [i["id"] for i in one] == [other["id"]] and none == []
    assert call(cfg, store, ("GET", b + "x" * 101, None))[0][0] == 400


def test_quote_says_whether_it_is_todays_value(store, cfg):
    at = lambda seen, now, q=Q: server.is_prev_day(cfg, q, seen, parse_time(now))
    assert at("2026-12-28T10:00:00+09:00", "2026-12-28T10:00:30+09:00") is False
    assert at("2026-12-28T08:40:00+09:00", "2026-12-28T08:40:30+09:00") is True       # 개장 전
    assert at("2026-12-26T14:00:00+09:00", "2026-12-26T14:00:30+09:00") is True       # 토요일
    assert at("2026-12-28T19:00:00+09:00", "2026-12-29T07:00:00+09:00") is True       # 어제 조회한 값
    assert at("2026-12-28T10:00:00+09:00", "2026-12-28T10:00:30+09:00", Q | {"acml_vol": "0"}) is True
    assert at("2026-12-28T10:00:00+09:00", "2026-12-28T10:00:30+09:00", {}) is None
    store.put_fact("quote", Q)
    data = call(cfg, store, ("GET", "/v1/peptron/market", None))[0][1]["quote"]["data"]
    assert data["trade_at"] is None and data["is_prev_day"] is False
