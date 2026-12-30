"""시각·분류·중복 묶음·저장소. 네트워크를 쓰지 않는다."""
from __future__ import annotations

import hashlib
import html
import json
import logging
import re
import sqlite3
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

log = logging.getLogger("peptron_watch")

KST = timezone(timedelta(hours=9))
SYMBOL = "087010"
CLUSTER_DAYS = 14          # 같은 사건의 후속 보도로 볼 최대 간격
CLUSTER_SIM = 0.45         # 회사명을 뺀 제목 글자쌍 Dice 계수 — 보조 기준(원본 키가 우선)
CLAIM_MINUTES = 10         # 선점하고 이만큼 결과가 없으면 "보냈는지 알 수 없음"으로 본다
FAIL_LIMIT = 3             # 연속 실패가 이만큼이면 '장애'

CONFIRMED, REPORTED, UNVERIFIED = "확인됨", "보도", "미확인"
OK, FLAKY, DOWN, BLOCKED, UNSET, PENDING = "정상", "일시오류", "장애", "접근불가", "미설정", "대기"


def now_kst() -> datetime:
    return datetime.now(KST)


def iso(dt: datetime | None) -> str | None:
    return dt.astimezone(KST).isoformat(timespec="seconds") if dt else None


def parse_time(text: str) -> datetime:
    """ISO8601. 시간대가 없으면 KST. 쿼리 문자열에서 '+'가 공백으로 바뀐 경우를 되돌린다."""
    text = re.sub(r" (\d\d:?\d\d)$", r"+\1", text.strip()).replace("Z", "+00:00")
    dt = datetime.fromisoformat(text)
    return (dt if dt.tzinfo else dt.replace(tzinfo=KST)).astimezone(KST)


def parse_rfc822(text: str | None) -> datetime | None:
    try:
        dt = parsedate_to_datetime(text or "")
    except (TypeError, ValueError):
        return None
    return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(KST)


def clean(text: str | None, limit: int = 300) -> str:
    text = html.unescape(re.sub(r"<[^>]*>", "", text or ""))
    return " ".join(re.sub(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e]", " ", text).split())[:limit]


def normalize_url(url: str) -> str | None:
    p = urlsplit((url or "").strip())
    if p.scheme not in ("http", "https") or not p.hostname:
        return None
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True)
         if not re.match(r"utm_|fbclid$|gclid$|sid$|from$|ref$", k, re.I)]
    host = p.hostname.lower() + (f":{p.port}" if p.port and p.port not in (80, 443) else "")
    return urlunsplit(("https", host, p.path.rstrip("/") or "/", urlencode(q), ""))


# ── 분류 ─────────────────────────────────────────────────────────
# 태그는 '무엇에 관한 글인가'이지 '그 일이 확정됐다'가 아니다. 확정 여부는 trust 와 원문으로 본다.
# tech_evaluation(기술평가)과 license_deal(기술이전 본계약)은 절대 합치지 않는다.
_TAGS = [(t, label, re.compile(p, re.I)) for t, label, p in (
    ("license_deal", "기술이전·본계약", r"기술(?:도입)?[\sㆍ·]*이전|기술\s*수출|라이[선센]스|본\s*계약|licen[cs]"),
    ("tech_evaluation", "기술평가 계약", r"기술\s*평가|평가\s*계약|적용\s*가능성\s*평가|feasibility|technology evaluation|evaluation agreement"),
    ("supply", "공급·판매 계약", r"공급\s*계약|판매\s*계약|판권"),
    ("joint_research", "공동연구", r"공동\s*(연구|개발)|collaborat|co-?develop"),
    ("clinical", "임상", r"임상|투여|투약|이상\s*(반응|사례)|\bIND\b|phase\s*[1-4]|clinical|dosing|(?<!\d)[1-3]\s*상(?=[^가-힣]|[서에을의이은도과]|$)"),
    ("approval", "품목허가", r"품목\s*허가|허가\s*(신청|획득|승인|취득)|시판\s*허가"),
    ("patent", "특허", r"특허|patent"),
    ("financing", "증자·사채", r"[유무]상\s*증자|전환\s*사채|신주\s*인수권|교환\s*사채|(?<![A-Za-z])(CB|BW|EB)(?![A-Za-z])|신주\s*(발행|배정)"),
    ("ownership", "지분 변동", r"대량\s*보유|소유\s*상황|최대\s*주주|지분|블록\s*딜|매수\s*선택권|스톡\s*옵션"),
    ("legal_regulatory", "소송·거래소 조치", r"소송|가처분|조회\s*공시|거래\s*정지|매매\s*거래|불성실\s*공시|감사\s*의견|감사\s*보고서|관리\s*종목|투자\s*(경고|위험)\s*종목|상장\s*(폐지|적격)|횡령|배임"),
    ("earnings", "실적", r"실적|영업\s*(이익|손실)|매출액|손익\s*구조|(분기|반기|사업)\s*보고서|잠정|흑자|적자"),
    ("osong_plant", "오송 제2공장", r"오송|제\s*2\s*공장|신규\s*시설\s*투자"),
    ("clarification", "해명·회사 입장", r"해명|사실\s*관계|회사\s*입장|주주.{0,10}(안내|말씀)|풍문|루머"),
)]
_INFO_TAGS = [("dividend_meeting", "배당·주총", re.compile(r"배당|주주\s*총회|주주\s*명부|기준일"))]
_PRICE = re.compile(r"특징주|급등|급락|강세|약세|상승|하락|오름|내림|반등|신고가|신저가|시총|시가총액|목표가|증시|마감|장중|"
                    r"주가|상장기업지수|관련주|테마주|공매도|순매[수도]|코스[피닥]|\d\s*%\s*(?:대|[↑↓])|jumps?\b|shares|surge", re.I)
_HOPE = re.compile(r"기대감|기대에|기대로|수혜")     # 시세 해설에 붙는 말 — 새 사실이 아니다
_AD = re.compile(r"리딩방|무료\s*(추천|체험|리딩)|급등주\s*(추천|포착)|VIP\s*방|카톡방|오픈\s*채팅|수익\s*인증|단타\s*성과")
_ACTION = re.compile(r"체결|해지|종료|변경|정정|승인|신청|중단|철회|투여|투약|획득|등록|착공|불발|무산|연기|반려|취소|기각|완료")
_ENDING = re.compile(r"해지|종료|완료|중단|철회|불발|무산|연기|반려|취소|기각|정정|변경")     # 한쪽에만 있으면 다른 단계의 소식
_DEAL = frozenset(("license_deal", "tech_evaluation", "supply", "joint_research"))
_MIXED = frozenset(("license_deal", "tech_evaluation"))
_PARTNERS = [(n, re.compile(p, re.I)) for n, p in (
    ("lilly", r"릴리|lilly"), ("ferring", r"페링|ferring"), ("novo", r"노보|novo\b"), ("novartis", r"노바티스|novartis"),
    ("pfizer", r"화이자|pfizer"), ("msd", r"머크|\bMSD\b|merck"), ("roche", r"로슈|roche"), ("sanofi", r"사노피|sanofi"),
    ("astrazeneca", r"아스트라|astrazeneca"), ("amgen", r"암젠|amgen"), ("boehringer", r"베링거|boehringer"),
    ("abbvie", r"애브비|abbvie"), ("takeda", r"다케다|takeda"), ("lg", r"LG\s*화학"), ("yuhan", r"유한양행"))]
LABELS = {t: label for t, label, _ in _TAGS + _INFO_TAGS} | {
    "price_only": "단순 시세", "ad": "광고·리딩방", "price_move": "주가 ±10%", "trading_state": "거래 상태 변경",
    "source_outage": "출처 장애", "source_recovered": "출처 회복", "other": "기타"}
ALERT_TAGS = frozenset(t for t, _, _ in _TAGS) | {"price_move", "trading_state"}
# 후보 판정을 정한 규칙의 이름. 이름은 응답(alert_hint.matched_rules)에 나가므로 바꾸지 않는다
HINT_RULES = ("baseline", "recovery_of_unalerted_outage", "source_state_change", "ad", "unverified_source", "unclassified_disclosure",
              "no_alert_category", "official_confirmation", "duplicate_report", "baseline_followup", "price_commentary",
              "body_mention_only", "alert_category")
_OWN_KINDS = ("market", "source_health")      # 수집기가 만든 사건 — published_at 은 원천의 시각이 아니라 감지 시각이다
# 게시 시각을 분 단위로 믿을 수 있다고 확인한 출처(2026-12-30 운영 자료: 네이버 뉴스 456건의 시:분이 287가지, 디시 58건이 57가지,
# 초는 모두 00). RSS 출처(릴리·페링·구글)는 표본이 1건이라 확인하지 못했다 — 날짜까지만 믿는다
_MINUTE_SOURCES = ("naver_news", "naver_news_terms", "dcinside")


def classify(title: str) -> list[str]:
    tags = [t for t, _, rx in _TAGS if rx.search(title)]
    if _AD.search(title):
        return ["ad"] + tags
    tags += [t for t, _, rx in _INFO_TAGS if rx.search(title)]
    if not tags:
        tags = ["price_only"] if _PRICE.search(title) else ["other"]
    return tags


def _bigrams(title: str) -> set[str]:
    t = re.sub(r"\[[^\]]*\]|\([^)]*\)|\s-\s[^-]{1,30}$", " ", title)
    t = re.sub(r"펩트론|peptron|[^0-9a-z가-힣]", "", t.lower())
    return {t[i:i + 2] for i in range(len(t) - 1)}


def similarity(a: str, b: str) -> float:
    x, y = _bigrams(a), _bigrams(b)
    return 2 * len(x & y) / (len(x) + len(y)) if x and y else 0.0


def partners(title: str) -> set[str]:
    named = {n for n, rx in _PARTNERS if rx.search(title)}
    return named or set(re.findall(r"([0-9A-Za-z가-힣]{2,})[와과](?=\s)", title))


def same_story(a: str, b: str) -> bool:
    """제목이 비슷해도 계약 종류·상대사·진행 단계·임상 단계가 다르면 다른 사건이다(놓치는 것보다 중복이 낫다)."""
    ta, tb = set(classify(a)), set(classify(b))
    if ta & _DEAL != tb & _DEAL or not ta & tb:
        return False
    if _MIXED <= ta:                          # 평가인지 이전인지 제목만으로 모른다 — 같은 제목의 전재만 묶는다
        return _bigrams(a) == _bigrams(b)
    ca, cb = partners(a), partners(b)
    if ca != cb and (ta & _DEAL or ca and cb):       # 계약 기사는 한쪽에만 상대사가 있어도 합치지 않는다
        return False
    if set(_ENDING.findall(a)) != set(_ENDING.findall(b)):
        return False
    aa, ab = set(_ACTION.findall(a)), set(_ACTION.findall(b))
    if aa and ab and not aa & ab:
        return False
    pa, pb = set(re.findall(r"([1-4])\s*상", a)), set(re.findall(r"([1-4])\s*상", b))
    if pa and pb and pa != pb:
        return False
    return similarity(a, b) >= CLUSTER_SIM


# ── 저장소 ────────────────────────────────────────────────────────
_SCHEMA = """
CREATE TABLE IF NOT EXISTS items(
  seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL, kind TEXT NOT NULL, source TEXT NOT NULL,
  source_key TEXT NOT NULL, title TEXT NOT NULL, url TEXT, published_at TEXT, published_date TEXT, time_note TEXT,
  collected_at TEXT NOT NULL, updated_at TEXT NOT NULL, trust TEXT NOT NULL, categories TEXT NOT NULL,
  cluster_id TEXT NOT NULL, cluster_role TEXT NOT NULL, baseline INTEGER NOT NULL, relevance TEXT, extra TEXT NOT NULL,
  UNIQUE(source, source_key));
CREATE INDEX IF NOT EXISTS items_cluster ON items(cluster_id);
CREATE TABLE IF NOT EXISTS sources(
  name TEXT PRIMARY KEY, status TEXT NOT NULL, reason TEXT, last_attempt_at TEXT, last_success_at TEXT,
  consecutive_failures INTEGER NOT NULL DEFAULT 0, last_count INTEGER, outage_id TEXT, outage_at TEXT);
CREATE TABLE IF NOT EXISTS seen(source TEXT, key TEXT, PRIMARY KEY(source, key));
CREATE TABLE IF NOT EXISTS facts(name TEXT PRIMARY KEY, observed_at TEXT NOT NULL, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS alerts(
  id INTEGER PRIMARY KEY AUTOINCREMENT, dedupe_key TEXT UNIQUE NOT NULL, event_id TEXT, title TEXT NOT NULL,
  category TEXT NOT NULL, trust TEXT NOT NULL, url TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  closed_at TEXT, close_reason TEXT);
CREATE TABLE IF NOT EXISTS deliveries(
  alert_id INTEGER NOT NULL REFERENCES alerts(id), recipient TEXT NOT NULL, position INTEGER NOT NULL,
  status TEXT NOT NULL, by_agent TEXT, claimed_at TEXT, sent_at TEXT, note TEXT, PRIMARY KEY(alert_id, recipient));
"""
_TRUST_RANK = {UNVERIFIED: 0, REPORTED: 1, CONFIRMED: 2}


class NotFound(Exception):
    """요청이 가리킨 항목·알림·수신자가 없다."""


class Conflict(Exception):
    """이미 발송했거나 다른 에이전트가 선점했다."""


class Store:
    # ponytail: 단일 프로세스·이벤트 루프 안에서 동기 sqlite. 하루 수백 행이라 충분하고, 느려지면 to_thread 로 옮긴다.
    def __init__(self, path: str | Path, baseline_until: datetime, clock=now_kst):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = sqlite3.connect(str(path), isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(_SCHEMA)
        self.baseline_until, self.clock = baseline_until, clock
        if "api_visible_at" not in {c[1] for c in self.db.execute("PRAGMA table_info(items)")}:
            self.db.execute("ALTER TABLE items ADD COLUMN api_visible_at TEXT")
        if self.fact("api_visible_from")[1] is None:
            self.put_fact("api_visible_from", True)
        # 이 시각 전에 수집된 행은 언제 처음 응답에 나갔는지 알 수 없다 — 추정하지 않고 null 로 둔다
        self.visible_from = self.fact("api_visible_from")[1]

    def _tx(self):
        store = self

        class Tx:
            def __enter__(self):
                store.db.execute("BEGIN IMMEDIATE")

            def __exit__(self, exc_type, *_):
                store.db.execute("ROLLBACK" if exc_type else "COMMIT")
        return Tx()

    # 항목 ----------------------------------------------------------
    def add(self, *, kind, source, key, title, trust, url=None, published=None, day=None, time_note=None,
            categories=None, relevance=None, extra=None, baseline=None, cluster=True) -> bool:
        """새 항목이면 True. 이미 있는 원본 키는 제목·부가 정보만 갱신하고 새 이벤트를 만들지 않는다."""
        now, title = self.clock(), clean(title)
        extra = dict(extra or {})
        if not title:
            return False
        if published and published > now + timedelta(minutes=10):
            extra["published_raw"], published, time_note = iso(published), None, "원문 시각이 미래라 사용하지 않음"
        if published:
            day = published.date()
        old = self.db.execute("SELECT * FROM items WHERE source=? AND source_key=?", (source, key)).fetchone()
        if old:
            merged = json.loads(old["extra"])
            if "terms" in extra:
                extra["terms"] = sorted(set(merged.get("terms", [])) | set(extra["terms"]))
            if title != old["title"]:
                extra["previous_titles"] = (merged.get("previous_titles", []) + [old["title"]])[-5:]
            merged |= extra
            if title != old["title"] or merged != json.loads(old["extra"]):
                self.db.execute("UPDATE items SET title=?, extra=?, updated_at=? WHERE seq=?",
                                (title, json.dumps(merged, ensure_ascii=False), iso(now), old["seq"]))
            return False
        if baseline is None:
            first_run = self.source(source)["last_success_at"] is None
            baseline = (published <= self.baseline_until if published else
                        # 날짜만 아는 글은 그날이 통째로 기준선 안일 때만 기준선이다
                        datetime(day.year, day.month, day.day, 23, 59, tzinfo=KST) <= self.baseline_until if day else first_run)
        ident = f"{source}-{hashlib.sha256(f'{source}|{key}'.encode()).hexdigest()[:16]}"
        cats = categories or classify(title)
        cluster_id, role = ident, "representative"
        if cluster:
            anchor, floor = day or now.date(), CLUSTER_DAYS
            rows = self.db.execute(
                "SELECT cluster_id, title, trust, coalesce(published_date, substr(collected_at,1,10)) d FROM items "
                "WHERE kind IN ('news','company_post','seed') AND cluster_role != 'none' AND "
                "coalesce(published_date, substr(collected_at,1,10)) BETWEEN ? AND ? ORDER BY seq",
                ((anchor - timedelta(days=floor)).isoformat(), (anchor + timedelta(days=floor)).isoformat())).fetchall()
            best = max(((similarity(title, r["title"]), r) for r in rows if same_story(title, r["title"])),
                       key=lambda p: p[0], default=None)
            if best:
                cluster_id = best[1]["cluster_id"]
                top = max(_TRUST_RANK[r["trust"]] for r in rows if r["cluster_id"] == cluster_id)
                # 언론 보도만 있던 사건에 회사 공식 글이 붙으면 중복이 아니라 '확인'이다
                role = "confirmation" if _TRUST_RANK[trust] > top else "duplicate"
        self.db.execute(
            "INSERT INTO items(id,kind,source,source_key,title,url,published_at,published_date,time_note,collected_at,"
            "updated_at,trust,categories,cluster_id,cluster_role,baseline,relevance,extra) VALUES(" + ",".join("?" * 18) + ")",
            (ident, kind, source, key, title, url, iso(published), day.isoformat() if day else None, time_note, iso(now),
             iso(now), trust, json.dumps(cats), cluster_id, role if cluster else "none", int(baseline), relevance,
             json.dumps(extra, ensure_ascii=False)))
        return True

    def items(self, kinds=None, since=None, after=0, limit=200, baseline=True, terms=None, cluster=None, expose=False):
        """expose=True 는 API 응답으로 내보낸다는 뜻이다 — 처음 나가는 항목에 api_visible_at 을 적는다."""
        sql, args = "SELECT * FROM items WHERE seq>?", [after]
        if cluster:
            sql += " AND cluster_id=?"
            args.append(cluster)
        if kinds:
            sql += f" AND kind IN ({','.join('?' * len(kinds))})"
            args += list(kinds)
        if since:
            sql += " AND collected_at>=?"
            args.append(iso(since))
        if not baseline:
            sql += " AND baseline=0"
        rows, out = self.db.execute(sql + " ORDER BY seq", args), []
        for r in rows:
            if terms and not set(terms) & set(json.loads(r["extra"]).get("terms", [])):
                continue
            out.append(r)
            if len(out) > limit:
                break
        page, more = out[:limit], len(out) > limit
        # 남은 것이 없으면 조건에 걸리지 않은 행도 모두 지나간 것이다 — 빈 결과에서도 커서를 끝까지 옮긴다
        end = page[-1]["seq"] if more else self.db.execute("SELECT max(?, coalesce(max(seq), 0)) FROM items", (after,)).fetchone()[0]
        stamp = iso(self.clock()) if expose and page else None
        if stamp:
            try:
                self.db.execute("UPDATE items SET api_visible_at=? WHERE api_visible_at IS NULL AND collected_at>=? AND seq IN "
                                f"({','.join('?' * len(page))})", (stamp, self.visible_from, *(r["seq"] for r in page)))
            except sqlite3.Error as e:        # 디스크가 차도 목록은 읽혀야 한다. 저장하지 못한 시각은 응답에도 싣지 않는다
                log.warning("api_visible_at 기록 실패(%s) — 목록은 그대로 응답", type(e).__name__)
                stamp = None
        return [self.view(r, stamp) for r in page], end, more

    def view(self, r, stamp=None) -> dict:
        cats, extra = json.loads(r["categories"]), json.loads(r["extra"])
        size, old = self.db.execute("SELECT count(*), max(baseline) FROM items WHERE cluster_id=?", (r["cluster_id"],)).fetchone()
        hint, why, rule = self._hint(r, cats, bool(old))
        own = r["kind"] in _OWN_KINDS
        return {
            "seq": r["seq"], "id": r["id"], "kind": r["kind"], "source": r["source"], "source_key": r["source_key"],
            "title": r["title"], "url": r["url"], "published_at": r["published_at"], "published_date": r["published_date"],
            "published_note": None if r["published_at"] else (r["time_note"] or "출처가 게시 시각을 제공하지 않음"),
            "source_published_at": None if own else r["published_at"],
            "time_precision": None if own else "minute" if r["published_at"] and r["source"] in _MINUTE_SOURCES
            else "date" if r["published_date"] else None,
            "collected_at": r["collected_at"], "updated_at": r["updated_at"],
            "api_visible_at": r["api_visible_at"] or (stamp if stamp and r["collected_at"] >= self.visible_from else None),
            "trust": r["trust"],
            "categories": cats, "category_labels": [LABELS[c] for c in cats],
            "needs_review": _MIXED <= set(cats),
            "cluster": {"id": r["cluster_id"], "role": r["cluster_role"], "size": size, "includes_baseline": bool(old),
                        "is_head": r["cluster_role"] in ("representative", "none")},
            "baseline": bool(r["baseline"]), "relevance": r["relevance"],
            "alert_hint": {"candidate": hint, "reason": why,
                           "matched_rules": [rule] + [f"category:{c}" for c in cats if c in ALERT_TAGS]},
            "details": extra}

    @staticmethod
    def _hint(r, cats, cluster_known):
        if r["baseline"]:
            return False, "기준선에 이미 있는 항목", "baseline"
        if r["kind"] == "source_health":
            if "source_recovered" in cats and not json.loads(r["extra"]).get("outage_alerted"):
                return False, "알린 적 없는 장애의 회복", "recovery_of_unalerted_outage"
            return True, "출처 상태 변경", "source_state_change"
        if "ad" in cats:
            return False, "광고·리딩방 의심", "ad"
        if r["trust"] == UNVERIFIED:
            return False, "미확인 출처 — 단독으로 즉시 알림 대상이 아님", "unverified_source"
        if not ALERT_TAGS & set(cats):
            if r["kind"] == "disclosure" and "dividend_meeting" not in cats:
                return True, "분류되지 않은 새 공시 — 원문 확인 필요", "unclassified_disclosure"
            return False, "즉시 알림 카테고리가 아님", "no_alert_category"
        if r["cluster_role"] == "confirmation":
            return True, "보도만 있던 사건을 공식 출처가 확인", "official_confirmation"
        if r["cluster_role"] == "duplicate":
            return False, "같은 사건의 중복 보도", "duplicate_report"
        if cluster_known:
            return False, "기준선 사건의 후속 보도", "baseline_followup"
        if r["trust"] == REPORTED and _PRICE.search(r["title"]) and _HOPE.search(r["title"]):
            return False, "기대감을 다룬 시세 기사(새 사실 없음)", "price_commentary"
        if r["relevance"] == "body":
            return False, "제목에 회사·제품명이 없음(본문 언급)", "body_mention_only"
        return True, "즉시 알림 카테고리", "alert_category"

    def has(self, source, key) -> bool:
        return self.db.execute("SELECT 1 FROM items WHERE source=? AND source_key=?", (source, key)).fetchone() is not None

    def is_seen(self, source, key) -> bool:
        return self.db.execute("SELECT 1 FROM seen WHERE source=? AND key=?", (source, key)).fetchone() is not None

    def mark_seen(self, source, key):
        self.db.execute("INSERT OR IGNORE INTO seen VALUES(?,?)", (source, key))

    def put_fact(self, name, body):
        self.db.execute("INSERT OR REPLACE INTO facts VALUES(?,?,?)",
                        (name, iso(self.clock()), json.dumps(body, ensure_ascii=False)))

    def fact(self, name):
        r = self.db.execute("SELECT * FROM facts WHERE name=?", (name,)).fetchone()
        return (json.loads(r["body"]), r["observed_at"]) if r else (None, None)

    # 출처 상태 ------------------------------------------------------
    def source(self, name) -> dict:
        r = self.db.execute("SELECT * FROM sources WHERE name=?", (name,)).fetchone()
        return dict(r) if r else {"name": name, "status": PENDING, "reason": "아직 수집 전", "last_attempt_at": None,
                                  "last_success_at": None, "consecutive_failures": 0, "last_count": None,
                                  "outage_id": None, "outage_at": None}

    def report(self, name, *, count=None, error=None, blocked=False, unset=False):
        """수집 결과 1건을 상태에 반영한다. 정상 → 장애·접근불가, 그리고 회복을 이벤트로 남긴다."""
        now, s = iso(self.clock()), self.source(name)
        known = s["last_attempt_at"] is not None or s["last_success_at"] is not None
        if error is None:
            if s["outage_id"]:
                alerted = self.db.execute("SELECT 1 FROM alerts WHERE event_id=?", (s["outage_id"],)).fetchone() is not None
                self._health_event(name, "source_recovered", f"출처 회복: {name}", s["outage_id"], outage_alerted=alerted)
                self.db.execute("UPDATE alerts SET closed_at=?, updated_at=?, close_reason='출처 회복' "
                                "WHERE event_id=? AND closed_at IS NULL", (now, now, s["outage_id"]))
            s |= dict(status=OK, reason=None, last_success_at=now, consecutive_failures=0, last_count=count,
                      outage_id=None, outage_at=None)
        else:
            s["consecutive_failures"] += 1
            s["reason"] = error
            s["status"] = UNSET if unset else BLOCKED if blocked else DOWN if s["consecutive_failures"] >= FAIL_LIMIT else FLAKY
            # 처음부터 막혀 있던 출처는 상태로만 보이고 장애 이벤트를 만들지 않는다
            broken = s["status"] in (DOWN, BLOCKED) and (s["last_success_at"] or (known and not blocked)) or unset and s["last_success_at"]
            if broken and not s["outage_id"]:         # 되던 출처의 키가 만료된 것도 장애다
                s["outage_at"] = now
                s["outage_id"] = self._health_event(name, "source_outage", f"출처 {s['status']}: {name} — {error}", now)
        s["last_attempt_at"] = now
        self.db.execute("INSERT OR REPLACE INTO sources(name,status,reason,last_attempt_at,last_success_at,"
                        "consecutive_failures,last_count,outage_id,outage_at) VALUES(:name,:status,:reason,:last_attempt_at,"
                        ":last_success_at,:consecutive_failures,:last_count,:outage_id,:outage_at)", s)

    def _health_event(self, name, tag, title, ref, **extra):
        key = f"{name}|{tag}|{ref}"
        self.add(kind="source_health", source="monitor", key=key, title=title, trust=CONFIRMED, published=self.clock(),
                 categories=[tag], baseline=False, cluster=False, extra={"source": name, "episode": ref, **extra})
        return self.db.execute("SELECT id FROM items WHERE source='monitor' AND source_key=?", (key,)).fetchone()["id"]

    # 알림 장부 ------------------------------------------------------
    def open_alert(self, *, title, category, trust, url, event_id, dedupe_key, recipients) -> tuple[dict, bool]:
        now = iso(self.clock())
        with self._tx():
            if event_id:
                if dedupe_key:
                    raise ValueError("event_id 와 dedupe_key 는 함께 쓸 수 없음 — 같은 사건의 알림이 둘로 갈린다")
                ev = self.db.execute("SELECT * FROM items WHERE id=?", (event_id,)).fetchone()
                if ev is None:
                    raise NotFound(event_id)
                # 같은 사건(묶음)은 알림 하나. 공식 확인은 신뢰도가 바뀐 새 알림으로 둔다
                dedupe_key = ev["cluster_id"] + (":confirmed" if ev["cluster_role"] == "confirmation" else "")
                title, trust, url = title or ev["title"], trust or ev["trust"], url or ev["url"]
                cats = json.loads(ev["categories"])
                if not category and _MIXED <= set(cats):
                    raise ValueError("기술평가와 기술이전이 함께 걸린 제목 — 원문을 확인해 category 를 지정해야 함")
                category = category or cats[0]
            old = self.db.execute("SELECT id FROM alerts WHERE dedupe_key=?", (dedupe_key,)).fetchone()
            if old:
                return self.alert(old["id"]), False
            aid = self.db.execute("INSERT INTO alerts(dedupe_key,event_id,title,category,trust,url,created_at,updated_at) "
                                  "VALUES(?,?,?,?,?,?,?,?)", (dedupe_key, event_id, clean(title), category, trust, url, now, now)).lastrowid
            self.db.executemany("INSERT INTO deliveries(alert_id,recipient,position,status) VALUES(?,?,?,'pending')",
                                [(aid, r, i) for i, r in enumerate(recipients)])
            return self.alert(aid), True

    def deliver(self, alert_id, recipient, status, by, note=None, takeover=False) -> dict:
        """선점(claimed)은 한 번만 통과한다. 이름이 같아도 다른 실행일 수 있어 같은 이름의 재선점도 막는다."""
        now = self.clock()
        with self._tx():
            d = self.db.execute("SELECT * FROM deliveries WHERE alert_id=? AND recipient=?", (alert_id, recipient)).fetchone()
            if d is None:
                raise NotFound(recipient)
            if d["status"] == "sent":
                raise Conflict("이미 발송 완료로 기록된 수신자")
            if status != "claimed" and (d["status"], d["by_agent"]) != ("claimed", by):
                raise Conflict("먼저 claimed 로 선점해야 함(선점이 없거나 다른 에이전트로 넘어감)")
            if status == "claimed":
                if self.alert(alert_id)["closed_at"]:
                    raise Conflict("닫힌 알림 — 더 보내지 않음")
                if d["status"] == "claimed" and parse_time(d["claimed_at"]) > now - timedelta(minutes=CLAIM_MINUTES):
                    raise Conflict("이미 선점되어 보내는 중")
                if d["status"] == "claimed" and not takeover:
                    raise Conflict(f"{d['by_agent']} 이(가) {d['claimed_at']} 에 선점한 뒤 결과를 남기지 않음 — "
                                   "실제로 갔는지 확인하고, 가지 않았을 때만 takeover 를 true 로 다시 요청")
            self.db.execute("UPDATE deliveries SET status=?, by_agent=?, note=?, claimed_at=CASE WHEN ?='claimed' THEN ? ELSE claimed_at END,"
                            " sent_at=CASE WHEN ?='sent' THEN ? ELSE sent_at END WHERE alert_id=? AND recipient=?",
                            (status, by, note, status, iso(now), status, iso(now), alert_id, recipient))
            self.db.execute("UPDATE alerts SET updated_at=? WHERE id=?", (iso(now), alert_id))
            return self.alert(alert_id)

    def close_alert(self, alert_id, reason) -> dict:
        now = iso(self.clock())
        self.db.execute("UPDATE alerts SET closed_at=?, updated_at=?, close_reason=? WHERE id=? AND closed_at IS NULL",
                        (now, now, reason, alert_id))
        return self.alert(alert_id)

    def alert(self, alert_id) -> dict:
        a = self.db.execute("SELECT * FROM alerts WHERE id=?", (alert_id,)).fetchone()
        if a is None:
            raise NotFound(alert_id)
        ds = [dict(d) for d in self.db.execute(
            "SELECT recipient,status,by_agent,claimed_at,sent_at,note FROM deliveries WHERE alert_id=? ORDER BY position", (alert_id,))]
        left = [d["recipient"] for d in ds if d["status"] != "sent"]
        return dict(a) | {"deliveries": ds, "complete": not left, "next_recipient": left[0] if left and not a["closed_at"] else None}

    def alerts(self, since=None, open_only=False, limit=200):
        sql, args = "SELECT id FROM alerts WHERE 1=1", []
        if since:
            sql += " AND updated_at>=?"
            args.append(iso(since))
        if open_only:
            sql += " AND closed_at IS NULL"
        return [self.alert(r["id"]) for r in self.db.execute(sql + " ORDER BY id DESC LIMIT ?", (*args, limit)).fetchall()]


def as_day(text: str | None) -> date | None:
    digits = re.sub(r"\D", "", text or "")
    try:
        return datetime.strptime(digits[:8], "%Y%m%d").date()
    except ValueError:
        return None
