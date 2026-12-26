"""출처별 읽기 전용 수집기. 막힌 곳은 Blocked 로 끝내고 우회하지 않는다. 로그인·주문·글쓰기 요청이 없다."""
from __future__ import annotations

import asyncio
import json
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import quote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import aiohttp
from bs4 import BeautifulSoup

from .core import CONFIRMED, KST, REPORTED, SYMBOL, UNVERIFIED, as_day, clean, iso, normalize_url, now_kst, parse_rfc822, parse_time

BOT = "peptron-watch"
UA = f"Mozilla/5.0 (compatible; {BOT}/1.0; read-only monitor)"   # 봇임을 밝히는 표준 표기 — 브라우저로 위장하지 않는다
MAX_BYTES = 3_000_000
NEWS_TERMS = ("펩트론", "Peptron", "펩트론 릴리", "펩트론 페링", "펩트론 PT403", "펩트론 스마트데포",
              "Peptron SmartDepot", "Peptron Lilly", "Peptron Ferring")
COMMUNITY_TERMS = ("펩트론", "PT403", "스마트데포")
_NAME = re.compile(r"펩트론|peptron|pt[- ]?403|스마트\s*데포|smart\s*depot", re.I)
_PARTNER_STRICT = re.compile(r"peptron|smart\s*depot", re.I)
_PARTNER_LOOSE = re.compile(r"peptron|smart\s*depot|long[- ]acting|extended[- ]release|sustained[- ]release|once[- ]monthly|microsphere", re.I)


class SourceError(Exception):
    """메시지는 health 응답에 그대로 나간다 — URL·키·응답 본문을 넣지 않는다."""


class Blocked(SourceError):
    pass


class Unset(SourceError):
    pass


class Web:
    def __init__(self, session: aiohttp.ClientSession):
        self.s, self._robots = session, {}
        self.kis_lock, self.kis_next = asyncio.Lock(), 0.0

    async def get(self, url, *, params=None, headers=None, block_codes=(401, 403)) -> bytes:
        try:
            async with self.s.get(url, params=params, headers=headers) as r:
                if r.status in block_codes:
                    raise Blocked(f"HTTP {r.status} 접근 거부")
                if r.status != 200:
                    raise SourceError(f"HTTP {r.status}")
                if "notConnection" in r.url.path:
                    raise Blocked("출처가 이 서버의 접속을 차단함")
                body = await r.content.read(MAX_BYTES + 1)
                while len(body) <= MAX_BYTES and (more := await r.content.read(MAX_BYTES + 1 - len(body))):
                    body += more
                if len(body) > MAX_BYTES:
                    raise SourceError("응답이 너무 큼")
                return body
        except asyncio.TimeoutError:
            raise SourceError("응답 시간 초과") from None
        except aiohttp.ClientError as e:      # 예외 문자열에 인증키가 든 URL 이 섞일 수 있어 종류만 남긴다
            raise SourceError(f"연결 실패({type(e).__name__})") from None

    async def json(self, url, **kw) -> dict:
        try:
            data = json.loads(await self.get(url, **kw))
        except ValueError:
            raise SourceError("JSON 형식이 아님") from None
        if not isinstance(data, dict):
            raise SourceError("응답 형식 불일치")
        return data

    async def page(self, url) -> bytes:
        """robots.txt 가 허용할 때만 읽는다. robots 를 못 읽으면(404 제외) 이번 회차는 읽지 않는다."""
        p = urlsplit(url)
        root = f"{p.scheme}://{p.netloc}"
        cached = self._robots.get(root)
        if cached is None or time.monotonic() - cached[1] > 86400:
            rp = RobotFileParser()
            try:
                rp.parse((await self.get(root + "/robots.txt")).decode("utf-8", "replace").splitlines())
            except Blocked:
                raise
            except SourceError as e:
                if str(e) != "HTTP 404":
                    raise SourceError(f"robots.txt 확인 실패: {e}") from None
                rp.parse([])
            cached = self._robots[root] = (rp, time.monotonic())
        if not cached[0].can_fetch(BOT, url):
            raise Blocked("robots.txt 가 수집을 금지함")
        return await self.get(url)


def _xml_items(body: bytes) -> list[ET.Element]:
    if b"<!DOCTYPE" in body[:2000] or b"<!ENTITY" in body:
        raise SourceError("허용하지 않는 XML")
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        raise SourceError("RSS 형식이 아님") from None
    items = root.findall("./channel/item")
    if root.find("./channel") is None:
        raise SourceError("RSS 형식이 아님")
    return items


def relevance(title: str) -> str:
    return "title" if _NAME.search(title) else "body"


# ── 공시 ─────────────────────────────────────────────────────────
def dart_rows(data: dict) -> list[dict]:
    status = str(data.get("status"))
    if status == "013":                       # 조회된 자료 없음 — 정상
        return []
    if status in ("010", "011", "012", "901"):
        raise Unset(f"DART 인증키 문제(코드 {status})")
    if status != "000" or not isinstance(data.get("list"), list):
        raise SourceError(f"DART 오류 코드 {status}")
    return [r for r in data["list"] if re.fullmatch(r"\d{14}", str(r.get("rcept_no", "")))]


def add_disclosure(store, rcept_no, title, day, *, filer=None, remark=None, via="dart"):
    title = clean(title)
    if via != "dart" and store.has("dart", rcept_no):     # 보조 출처가 DART 원본의 제목·정정 표시를 덮어쓰지 않게 한다
        return False
    return store.add(
        kind="disclosure", source="dart", key=rcept_no, title=title, trust=CONFIRMED, day=day, cluster=False,
        url=f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcept_no}",
        time_note="DART 목록은 접수일만 제공함(시각 없음) — collected_at 이 최초 발견 시각",
        extra={k: v for k, v in {
            "rcept_no": rcept_no, "rcept_dt_raw": day.strftime("%Y%m%d") if day else None, "filer": filer,
            "is_correction": bool(re.match(r"\[(기재정정|첨부정정|첨부추가|변경등록|연장결정|발행조건확정|정정[^\]]*)\]", title)),
            "corrected_later": None if remark is None else "정" in remark, "remark_raw": remark,
            "exchange_notice": None if filer is None else "시장본부" in filer, "via": via}.items() if v is not None})


async def dart(web, store, cfg):
    if not cfg.dart_key:
        raise Unset("DART_API_KEY 없음")
    today = store.clock().date()
    last = store.source("dart")["last_success_at"]          # 오래 멈췄다 켜져도 그 사이 공시를 건너뛰지 않는다
    span = 365 if last is None else min(365, (today - as_day(last)).days + 10)
    n, page, pages = 0, 1, 1
    while page <= pages:
        data = await web.json("https://opendart.fss.or.kr/api/list.json", params={
            "crtfc_key": cfg.dart_key, "corp_code": cfg.corp_code, "bgn_de": f"{today - timedelta(days=span):%Y%m%d}",
            "end_de": f"{today:%Y%m%d}", "page_no": page, "page_count": 100})
        for r in reversed(dart_rows(data)):
            add_disclosure(store, r["rcept_no"], r.get("report_nm"), as_day(r.get("rcept_dt")),
                           filer=clean(r.get("flr_nm")), remark=str(r.get("rm") or ""))
            n += 1
        pages, page = min(int(data.get("total_page") or 1), 10), page + 1
    return n


async def _probe(request, note):
    """수집기가 없는 출처. 막혀 있는지만 보고, 일시 오류가 다른 출처의 complete 를 하루 종일 깨지 않게 한다."""
    try:
        await request
    except Blocked:
        raise
    except SourceError as e:
        raise Unset(f"수집기가 없음 — 접속 확인도 실패({e})") from None
    raise Unset(note)


async def kind(web, store, cfg):
    """KIND 는 이 서버를 403 으로 막는다. 풀렸는지만 가끔 확인하고, 막혀 있는 동안은 DART 거래소공시가 대신한다."""
    await _probe(web.get("https://kind.krx.co.kr/disclosure/details.do?method=searchDetailsMain"),
                 "접속은 되지만 수집기가 없음 — KIND 수집 방식을 새로 정해야 함")


# ── 회사 ─────────────────────────────────────────────────────────
BOARDS = {"company_news": ("ds4_1_1.html", "newsp"), "company_notice": ("ds4_2_1.html", "notice2")}


def board_rows(body: bytes, db: str) -> list[tuple[str, str, object]]:
    soup, rows = BeautifulSoup(body.decode("utf-8", "replace"), "html.parser"), {}
    for a in soup.find_all("a", href=re.compile(rf"db={db}&.*\bno=\d+")):
        tr = a.find_parent("tr")
        m = tr and re.search(r"20\d\d-\d\d-\d\d", tr.get_text(" "))
        title = clean(a.get_text(" "))
        if title and m:
            rows[re.search(r"\bno=(\d+)", a["href"])[1]] = (title, as_day(m[0]))
    if not rows:
        raise SourceError("게시판 구조 변경 의심 — 글 목록을 찾지 못함")
    return [(no, *v) for no, v in rows.items()]


def _board(name):
    path, db = BOARDS[name]

    async def run(web, store, cfg):
        base = f"https://www.peptron.co.kr/{path}"
        rows = board_rows(await web.page(base), db)
        for no, title, day in reversed(rows):
            store.add(kind="company_post", source=name, key=no, title=title, trust=CONFIRMED, day=day,
                      url=f"{base}?db={db}&no={no}&c=view", time_note="게시판은 날짜만 표시함", extra={"post_no": no})
        return len(rows)
    return run


async def company_ir(web, store, cfg):
    """IR 사이트: IR 자료실 + 공시 목록(DART API 가 죽었을 때의 보조, 같은 접수번호면 중복으로 쌓이지 않는다)."""
    soup = BeautifulSoup((await web.page("https://peptron.irupsite.co.kr/Default2.aspx")).decode("utf-8", "replace"), "html.parser")
    n = 0
    for a in soup.find_all("a", href=re.compile(r"showRcept\(\d{14}\)")):
        day = a.find("span", class_="pc_blind")
        if day is None:
            continue
        no, when = re.search(r"\d{14}", a["href"])[0], as_day(day.get_text())
        day.extract()
        add_disclosure(store, no, a.get_text(" "), when, via="company_ir")
        n += 1
    for a in soup.find_all("a", href=re.compile(r"popOpen\('IR자료실'")):
        title, when, key = a.find("strong"), a.find(class_="date"), re.findall(r"'([^']*)'", a["href"])[-1]
        if title and key:
            store.add(kind="company_post", source="company_ir", key=key, title=title.get_text(" "), trust=CONFIRMED,
                      day=as_day(when.get_text() if when else ""), url="https://peptron.irupsite.co.kr/Default2.aspx#section009",
                      time_note="IR 자료실은 날짜만 표시함", extra={"deep_link": None, "deep_link_note": "자료실은 개별 글 주소가 없음"})
            n += 1
    if not n:
        raise SourceError("IR 사이트 구조 변경 의심 — 목록을 찾지 못함")
    return n


# ── 뉴스 ─────────────────────────────────────────────────────────
async def _naver(web, cfg, kind_, term, display):
    if not (cfg.naver_id and cfg.naver_secret):
        raise Unset("NAVER_CLIENT_ID/SECRET 없음")
    data = await web.json(f"https://openapi.naver.com/v1/search/{kind_}.json", block_codes=(),
                          params={"query": term, "display": display, "sort": "date"},
                          headers={"X-Naver-Client-Id": cfg.naver_id, "X-Naver-Client-Secret": cfg.naver_secret})
    if not isinstance(data.get("items"), list):
        raise SourceError("네이버 응답 형식 불일치")
    return data["items"]


def add_news(store, source, title, link, published, term, **extra):
    url = normalize_url(link)
    title = clean(title)
    if not url or not title:
        return False
    return store.add(kind="news", source=source, key=url, title=title, trust=REPORTED, url=url, published=published,
                     relevance=relevance(title), extra={"terms": [term], **extra})


def _naver_news(terms):
    async def run(web, store, cfg):
        n = 0
        for term in terms:
            for it in reversed(await _naver(web, cfg, "news", term, 100)):
                add_news(store, "naver_news", it.get("title"), it.get("originallink") or it.get("link"),
                         parse_rfc822(it.get("pubDate")), term, naver_url=it.get("link"))
                n += 1
        return n
    return run


async def google_news(web, store, cfg):
    n = 0
    for term, loc in (("펩트론", "hl=ko&gl=KR&ceid=KR:ko"), ("Peptron", "hl=en-US&gl=US&ceid=US:en")):
        for it in reversed(_xml_items(await web.page(f"https://news.google.com/rss/search?q={quote(term)}+when:7d&{loc}"))):
            publisher = clean(it.findtext("source"))
            title = clean(it.findtext("title")).removesuffix(f" - {publisher}")
            # 구글 링크는 원문 주소가 아니라 리다이렉트라 URL 로 네이버와 맞출 수 없다 — 제목 묶음이 대신한다
            add_news(store, "google_news", title, it.findtext("link"), parse_rfc822(it.findtext("pubDate")), term, publisher=publisher)
            n += 1
    return n


# ── 커뮤니티 (제목·링크만. 작성자·본문은 저장하지 않는다) ─────────────────
def _naver_community(kind_, source):
    async def run(web, store, cfg):
        n = 0
        for term in COMMUNITY_TERMS:
            for it in reversed(await _naver(web, cfg, kind_, term, 100)):
                title, url = clean(it.get("title")), normalize_url(it.get("link"))
                if title and url:
                    store.add(kind="community", source=source, key=url, title=title, trust=UNVERIFIED, url=url,
                              day=as_day(it.get("postdate")), relevance=relevance(title), cluster=False, extra={"terms": [term]},
                              time_note="블로그 검색은 날짜만 제공함" if kind_ == "blog" else "카페 검색은 게시 시각을 제공하지 않음")
                    n += 1
        return n
    return run


def dc_rows(body: bytes) -> list[tuple]:
    soup = BeautifulSoup(body.decode("utf-8", "replace"), "html.parser")
    box = soup.select_one("ul.sch_result_list")
    if box is None:
        if "검색결과가 없습니다" in soup.get_text(" "):
            return []
        raise SourceError("디시 검색 구조 변경 의심")
    out = []
    for li in box.find_all("li"):
        a, when = li.find("a", class_="tit_txt"), li.find("span", class_="date_time")
        if a and a.get("href"):
            out.append((clean(a.get_text(" ")), a["href"], when.get_text(strip=True) if when else ""))
    return out


async def dcinside(web, store, cfg):
    n = 0
    for term in COMMUNITY_TERMS:
        for title, href, when in reversed(dc_rows(await web.page(f"https://search.dcinside.com/post/q/{quote(term)}"))):
            url = normalize_url(href)
            try:
                at = datetime.strptime(when, "%Y.%m.%d %H:%M").replace(tzinfo=KST)
            except ValueError:
                at = None
            if title and url:
                store.add(kind="community", source="dcinside", key=url, title=title, trust=UNVERIFIED, url=url, published=at,
                          relevance=relevance(title), cluster=False, extra={"terms": [term]})
                n += 1
    return n


def blind_rows(body: bytes) -> list[tuple]:
    rows = []
    for box in BeautifulSoup(body.decode("utf-8", "replace"), "html.parser").select("div.article-list-pre"):
        a = box.select_one(".tit h3 a[href]")
        if a:
            past = box.select_one("a.past")
            rows.append((clean(a.get_text(" ")), a["href"], clean(past.get_text(" ")) if past else None))
    if not rows:
        raise SourceError("블라인드 목록 구조 변경 의심")
    return rows


async def blind(web, store, cfg):
    rows = blind_rows(await web.page(f"https://www.teamblind.com/kr/topics/{quote('주식·투자')}"))
    for title, href, past in reversed(rows):
        if _NAME.search(title):
            url = normalize_url(urljoin("https://www.teamblind.com", href))
            store.add(kind="community", source="blind", key=url.rsplit("-", 1)[-1], title=title, trust=UNVERIFIED, url=url,
                      relevance="title", cluster=False, time_note="목록이 상대 시각만 표시함", extra={"relative_time_raw": past})
    return len(rows)


async def clien(web, store, cfg):
    await _probe(web.page("https://www.clien.net/service/board/cm_stock"), "접속은 되지만 수집기가 없음 — 차단이 풀렸으니 수집 방식을 정해야 함")


# ── 상대사·임상 ───────────────────────────────────────────────────
def _partner(source, feed):
    async def run(web, store, cfg):
        items, failed = _xml_items(await web.page(feed)), None
        for it in reversed(items):
            link, title = normalize_url(it.findtext("link")), clean(it.findtext("title"))
            guid = clean(it.findtext("guid")) or link
            if not link or store.is_seen(source, guid):
                continue
            # RSS 요약에는 본문이 없어 새 글만 한 번 열어 회사명을 찾는다
            try:
                page = BeautifulSoup((await web.page(link)).decode("utf-8", "replace"), "html.parser").get_text(" ")
            except SourceError as e:         # 글 하나가 안 열려도 제목·요약과 나머지 글은 확인하고, 실패는 상태로 드러낸다
                failed, page = e, None
            head = f"{title} {clean(it.findtext('description'), 2000)}"
            hits = {m.lower() for m in _PARTNER_LOOSE.findall(head)} | {m.lower() for m in _PARTNER_STRICT.findall(page or "")}
            if hits:
                strict = any(_PARTNER_STRICT.search(h) for h in hits)
                store.add(kind="counterparty", source=source, key=guid, title=title, trust=CONFIRMED, url=link,
                          published=parse_rfc822(it.findtext("pubDate")), relevance="title" if strict else "body",
                          cluster=False, extra={"matched_keywords": sorted(hits), "mentions_peptron": strict or (None if page is None else False),
                                                  **({"body_note": "본문을 열지 못해 제목·요약만 확인함"} if page is None else {})})
            if page is not None:
                store.mark_seen(source, guid)
        if failed:
            raise SourceError(f"글 본문을 열지 못함: {failed}")
        return len(items)
    return run


async def clinicaltrials(web, store, cfg):
    data = await web.json("https://clinicaltrials.gov/api/v2/studies",
                          params={"query.term": "PT403 OR Peptron OR SmartDepot", "pageSize": 100})
    if not isinstance(data.get("studies"), list):
        raise SourceError("ClinicalTrials.gov 응답 형식 불일치")
    for st in data["studies"]:
        p = st.get("protocolSection") or {}
        ident, status = p.get("identificationModule") or {}, p.get("statusModule") or {}
        nct, changed = ident.get("nctId"), (status.get("lastUpdatePostDateStruct") or {}).get("date")
        if nct:
            state = status.get("overallStatus")
            store.add(kind="clinical", source="clinicaltrials", key=f"{nct}|{changed}|{state}", trust=CONFIRMED,
                      title=f"{nct} [{state}] {ident.get('briefTitle')}", day=as_day(changed), categories=["clinical"], cluster=False,
                      url=f"https://clinicaltrials.gov/study/{nct}", time_note="등록 정보 갱신일만 제공함", relevance="title",
                      extra={"nct_id": nct, "overall_status": state, "last_update_raw": changed,
                             "sponsor": ((p.get("sponsorCollaboratorsModule") or {}).get("leadSponsor") or {}).get("name")})
    return len(data["studies"])


async def mfds(web, store, cfg):
    raise Unset("식약처 임상시험 정보는 공공데이터포털 인증키가 필요함(없음) — 회사 공지·DART 로만 확인")


async def fmkorea(web, store, cfg):
    raise Blocked("robots.txt 가 일반 수집기를 금지하고 보안 화면을 표시함 — 요청하지 않음")


async def naver_discussion(web, store, cfg):
    raise Blocked("finance.naver.com robots.txt 가 전체 수집을 금지함 — 요청하지 않음")


async def brunch(web, store, cfg):
    raise Blocked("유료 글은 로그인·결제가 필요함 — 요청하지 않음")


# ── 시세 (KIS 시세 조회 TR 만. 계좌·주문 TR 은 이 표에 없으므로 호출할 수 없다) ────────
_KIS = "https://openapi.koreainvestment.com:9443/uapi/domestic-stock/v1/quotations/"
_KIS_TR = {"inquire-price": "FHKST01010100", "inquire-investor": "FHKST01010900",
           "daily-short-sale": "FHPST04830000", "daily-loan-trans": "HHPST074500C0"}


async def kis_get(web, cfg, name, params) -> dict:
    """봇이 캐시한 토큰을 읽기만 한다. 발급·갱신은 하지 않는다(재발급하면 봇 토큰과 충돌할 수 있다)."""
    if not (cfg.kis_key and cfg.kis_secret and cfg.kis_token_file):
        raise Unset("KIS 시세 설정 없음")
    try:
        cache = json.loads(Path(cfg.kis_token_file).read_text())
        token, until = cache["token"], parse_time(cache["expires_at"])
    except (OSError, ValueError, KeyError, TypeError):
        raise SourceError("봇의 KIS 토큰 캐시를 읽지 못함") from None
    if until <= now_kst():
        raise SourceError("봇의 KIS 토큰이 만료됨 — 봇이 갱신할 때까지 호출하지 않음")
    async with web.kis_lock:                  # 초당 한도를 봇과 나눠 쓰므로 한 번에 하나, 1초 이상 띄운다
        await asyncio.sleep(max(0.0, web.kis_next - time.monotonic()))
        web.kis_next = time.monotonic() + 1.2
    try:
        async with web.s.get(_KIS + name, params=params, headers={
                "authorization": f"Bearer {token}", "appkey": cfg.kis_key, "appsecret": cfg.kis_secret,
                "tr_id": _KIS_TR[name], "custtype": "P"}) as r:
            data = await r.json(content_type=None)
    except asyncio.TimeoutError:
        raise SourceError("KIS 응답 시간 초과") from None
    except (aiohttp.ClientError, ValueError) as e:
        raise SourceError(f"KIS 연결 실패({type(e).__name__})") from None
    if not isinstance(data, dict) or str(data.get("rt_cd")) != "0":
        code = re.sub(r"[^A-Z0-9]", "", str((data or {}).get("msg_cd", "")))[:12] if isinstance(data, dict) else ""
        raise SourceError(f"KIS 거절 {code or '형식 불일치'}")       # 재시도하지 않는다 — 한도는 봇과 합산이다
    return data


_STOCK = {"FID_COND_MRKT_DIV_CODE": "J", "FID_INPUT_ISCD": SYMBOL}


async def kis_quote(web, store, cfg):
    q = (await kis_get(web, cfg, "inquire-price", _STOCK)).get("output")
    if not isinstance(q, dict) or not q.get("stck_prpr"):
        raise SourceError("KIS 현재가 형식 불일치")
    before, _ = store.fact("quote")
    store.put_fact("quote", q)
    market_events(store, cfg, q, before)
    return 1


def num(v):
    try:
        x = float(str(v).strip())
    except (TypeError, ValueError):
        return None
    return None if x != x or abs(x) == float("inf") else int(x) if x == int(x) else x


def limit_flags(q: dict) -> dict:
    """기준가(권리락이면 거래소가 조정한 값) 대비. 고가·저가로도 보므로 1분 사이에 스친 ±10% 도 잡는다."""
    base, hi, lo, pct = num(q.get("stck_sdpr")), num(q.get("stck_hgpr")), num(q.get("stck_lwpr")), num(q.get("prdy_ctrt"))
    up = None if not base or not hi else hi * 10 >= base * 11       # 실수로 곱하면 정확히 10% 에 닿은 값을 놓친다
    down = None if not base or not lo else lo * 10 <= base * 9
    return {"reached_up_10": up, "reached_down_10": down, "now_beyond_10": None if pct is None else abs(pct) >= 10}


def trading_state(q: dict) -> dict:
    yn = {"Y": True, "N": False}
    halted = yn.get(q.get("temp_stop_yn"))
    return {"거래정지": True if q.get("iscd_stat_cls_code") == "58" else halted,      # 종목상태 58 = 거래정지
            "관리종목": yn.get(q.get("mang_issu_cls_code")), "시장경보": q.get("mrkt_warn_cls_code")}


# 시장경보 코드의 뜻은 KIS 공식 문서 기준. 원문 값은 details 에 그대로 둔다
_SAY = {True: "예", False: "아니오", "00": "없음", "01": "투자주의", "02": "투자경고", "03": "투자위험"}


def market_events(store, cfg, q, before):
    now = store.clock()
    # 개장 전 응답은 전 거래일 값이라 새 날짜의 ±10% 로 잘못 읽힌다
    if cfg.is_trading_day(now.date()) and "09:01" <= f"{now:%H:%M}" < "20:00" and num(q.get("acml_vol")):
        flags = limit_flags(q)
        for side, word in (("up", "상승"), ("down", "하락")):
            if flags[f"reached_{side}_10"]:
                store.add(kind="market", source="kis_quote", key=f"{now.date()}|{side}10", cluster=False, baseline=False,
                          title=f"펩트론 기준가 대비 10% 이상 {word} 도달 (현재가 {q['stck_prpr']}원, {q.get('prdy_ctrt')}%)",
                          trust=CONFIRMED, published=now, categories=["price_move"], relevance="title",
                          extra={k: q.get(k) for k in ("stck_prpr", "prdy_ctrt", "stck_sdpr", "stck_hgpr", "stck_lwpr", "acml_vol")})
    was = trading_state(before or {})
    for word, b in trading_state(q).items():
        a = was[word]
        if a is not None and b is not None and a != b:
            store.add(kind="market", source="kis_quote", key=f"{word}|{iso(now)}", cluster=False, baseline=False,
                      title=f"펩트론 {word} 상태 변경: {_SAY.get(a, a)} → {_SAY.get(b, b)}", trust=CONFIRMED, published=now,
                      categories=["trading_state"], relevance="title", extra={"field": word, "before": a, "after": b})


def _kis_table(source, tr, key, date_field, params):
    async def run(web, store, cfg):
        today = store.clock().date()
        rows = (await kis_get(web, cfg, tr, params(today))).get(key)
        rows = [r for r in rows or [] if isinstance(r, dict) and as_day(r.get(date_field))]
        if not rows:
            raise SourceError("KIS 표가 비어 있음")
        store.put_fact(source, sorted(rows, key=lambda r: r[date_field], reverse=True)[:10])
        return len(rows)
    return run


_KRX_CHILD = """
import json, sys
from pykrx import stock
d = stock.get_shorting_balance_by_date(sys.argv[1], sys.argv[2], sys.argv[3])
print("@@" + json.dumps([{"date": i.strftime("%Y%m%d"), **{k: (v.item() if hasattr(v, "item") else v) for k, v in r.items()}} for i, r in d.iterrows()], ensure_ascii=False))
"""


async def krx_short_balance(web, store, cfg):
    """공매도 순보유잔고는 KIS 에 없다. pykrx(KRX 공개 통계)를 하루 몇 번만 별도 프로세스로 불러 상주 메모리를 늘리지 않는다."""
    today = store.clock().date()
    p = await asyncio.create_subprocess_exec(
        sys.executable, "-c", _KRX_CHILD, f"{today - timedelta(days=20):%Y%m%d}", f"{today:%Y%m%d}", SYMBOL,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL, env={"PATH": "/usr/bin:/bin", "HOME": str(Path.home())})
    try:
        out, _ = await asyncio.wait_for(p.communicate(), 60)
    except asyncio.TimeoutError:
        raise SourceError("KRX 응답 시간 초과") from None
    finally:
        if p.returncode is None:
            p.kill()
            await p.wait()
    line = next((x for x in out.decode("utf-8", "replace").splitlines() if x.startswith("@@")), None)
    rows = [r for r in json.loads(line[2:]) if r.get("공매도잔고") is not None] if line else []
    if not rows:
        raise SourceError("KRX 공매도 잔고를 받지 못함")
    store.put_fact("krx_short_balance", sorted(rows, key=lambda r: r["date"], reverse=True)[:10])
    return len(rows)


# 이름: (수집 함수, 활성 시간 간격 초, 그 외 시간 간격 초, 활성 조건)
MIN, HOUR = 60, 3600
SOURCES = {
    "dart": (dart, MIN, 3 * HOUR, "weekday"),
    "kind": (kind, 24 * HOUR, 24 * HOUR, "weekday"),
    "company_news": (_board("company_news"), MIN, 3 * HOUR, "weekday"),
    "company_notice": (_board("company_notice"), MIN, 3 * HOUR, "weekday"),
    "company_ir": (company_ir, 10 * MIN, 3 * HOUR, "weekday"),
    "naver_news": (_naver_news(NEWS_TERMS[:2]), MIN, 3 * HOUR, "weekday"),
    "naver_news_terms": (_naver_news(NEWS_TERMS[2:]), 10 * MIN, 3 * HOUR, "weekday"),
    "google_news": (google_news, 5 * MIN, 3 * HOUR, "weekday"),
    "naver_blog": (_naver_community("blog", "naver_blog"), HOUR, 3 * HOUR, "weekday"),
    "naver_cafe": (_naver_community("cafearticle", "naver_cafe"), HOUR, 3 * HOUR, "weekday"),
    "dcinside": (dcinside, HOUR, 3 * HOUR, "weekday"),
    "blind": (blind, HOUR, 3 * HOUR, "weekday"),
    "clien": (clien, 24 * HOUR, 24 * HOUR, "weekday"),
    "fmkorea": (fmkorea, 24 * HOUR, 24 * HOUR, "weekday"),
    "naver_discussion": (naver_discussion, 24 * HOUR, 24 * HOUR, "weekday"),
    "brunch": (brunch, 24 * HOUR, 24 * HOUR, "weekday"),
    "lilly": (_partner("lilly", "https://investor.lilly.com/rss/news-releases.xml"), 10 * MIN, 3 * HOUR, "weekday"),
    "ferring": (_partner("ferring", "https://www.ferring.com/feed/"), 10 * MIN, 3 * HOUR, "weekday"),
    "clinicaltrials": (clinicaltrials, 3 * HOUR, 12 * HOUR, "weekday"),
    "mfds": (mfds, 24 * HOUR, 24 * HOUR, "weekday"),
    "kis_quote": (kis_quote, MIN, 3 * HOUR, "trading"),
    "kis_investor": (_kis_table("kis_investor", "inquire-investor", "output", "stck_bsop_date", lambda d: _STOCK), 30 * MIN, 6 * HOUR, "trading"),
    "kis_short_sale": (_kis_table("kis_short_sale", "daily-short-sale", "output2", "stck_bsop_date", lambda d: {
        **_STOCK, "FID_INPUT_DATE_1": f"{d - timedelta(days=20):%Y%m%d}", "FID_INPUT_DATE_2": f"{d:%Y%m%d}"}), 3 * HOUR, 6 * HOUR, "trading"),
    # MRKT_DIV_CLS_CODE 3=종목. 1·2 는 시장 전체 값이 와서 종목 잔고로 오해하기 쉽다(12/26 실측)
    "kis_loan": (_kis_table("kis_loan", "daily-loan-trans", "output1", "bsop_date", lambda d: {
        "MRKT_DIV_CLS_CODE": "3", "MKSC_SHRN_ISCD": SYMBOL, "START_DATE": f"{d - timedelta(days=20):%Y%m%d}",
        "END_DATE": f"{d:%Y%m%d}", "CTS": ""}), 3 * HOUR, 6 * HOUR, "trading"),
    "krx_short_balance": (krx_short_balance, 6 * HOUR, 12 * HOUR, "trading"),
}
GROUPS = {
    "disclosure": ("dart", "kind", "company_ir"),
    "company_post": ("company_news", "company_notice", "company_ir"),
    "news": ("naver_news", "naver_news_terms", "google_news"),
    "market": ("kis_quote", "kis_investor", "kis_short_sale", "kis_loan", "krx_short_balance"),
    "community": ("naver_blog", "naver_cafe", "dcinside", "blind", "clien", "fmkorea", "naver_discussion", "brunch"),
    "counterparty": ("lilly", "ferring"),
    "clinical": ("clinicaltrials", "mfds"),
}
