"""KRX 일별매매 로더 — 숫자 해석·캐시(호출 생략)·인증 거절·최근 빈 응답 미캐시·형식 이탈 거부·키 원천. 합성 응답만 쓴다."""
import json
from datetime import date

import pytest

from scripts.research import krx_daily as k

DAY = date(2019, 1, 2)
DOC = {"OutBlock_1": [
    {"BAS_DD": "20190102", "ISU_CD": "005930", "ISU_NM": "삼성전자", "TDD_OPNPRC": "39,400", "TDD_HGPRC": "39,400",
     "TDD_LWPRC": "38,550", "TDD_CLSPRC": "38,750", "ACC_TRDVOL": "7,847,664", "ACC_TRDVAL": "305,000,000,000",
     "MKTCAP": "231,000,000,000,000", "LIST_SHRS": "5,969,782,550"},
    {"BAS_DD": "20190102", "ISU_CD": "999990", "ISU_NM": "상폐종목", "TDD_OPNPRC": "-", "TDD_HGPRC": "-",
     "TDD_LWPRC": "-", "TDD_CLSPRC": "1,005", "ACC_TRDVOL": "0", "ACC_TRDVAL": "0", "MKTCAP": "", "LIST_SHRS": "100"},
]}


def _get(status=200, doc=DOC, log=None):
    def get(url, headers):
        if log is not None:
            log.append((url, headers))
        return status, json.dumps(doc)
    return get


def test_parses_numbers_and_keeps_every_listed_stock(tmp_path):
    log = []
    rows = k.fetch_day(DAY, "KOSPI", "KEY", cache_dir=tmp_path, get=_get(log=log), today=date(2026, 12, 7))
    assert [r["code"] for r in rows] == ["005930", "999990"]
    assert rows[0]["close"] == 38750 and rows[0]["shares"] == 5969782550 and rows[0]["date"] == "2019-01-02"
    assert rows[1]["open"] is None and rows[1]["mktcap"] is None and rows[1]["volume"] == 0   # '-'·빈 값은 0 이 아니다
    assert log[0][0].endswith("stk_bydd_trd?basDd=20190102") and log[0][1] == {"AUTH_KEY": "KEY"}


def test_cached_day_is_not_called_again(tmp_path):
    k.fetch_day(DAY, "KOSDAQ", "KEY", cache_dir=tmp_path, get=_get(), today=date(2026, 12, 7))

    def boom(url, headers):
        raise AssertionError("캐시가 있는데 호출했다")
    assert len(k.fetch_day(DAY, "KOSDAQ", "KEY", cache_dir=tmp_path, get=boom)) == 2


def test_auth_rejection_raises_and_caches_nothing(tmp_path):
    with pytest.raises(k.KrxAuthError):
        k.fetch_day(DAY, "KOSPI", "KEY", cache_dir=tmp_path,
                    get=_get(401, {"respMsg": "Unauthorized Key", "respCode": "401"}))
    assert not list(tmp_path.iterdir())


def test_recent_empty_day_is_not_cached_but_old_holiday_is(tmp_path):
    empty = _get(doc={"OutBlock_1": []})
    assert k.fetch_day(date(2026, 12, 4), "KOSPI", "KEY", cache_dir=tmp_path, get=empty, today=date(2026, 12, 7)) == []
    assert not list(tmp_path.iterdir())            # 아직 안 올라온 날일 수 있다
    assert k.fetch_day(date(2019, 1, 1), "KOSPI", "KEY", cache_dir=tmp_path, get=empty, today=date(2026, 12, 7)) == []
    assert [p.name for p in tmp_path.iterdir()] == ["KOSPI_20190101.json.gz"]


def test_unexpected_shape_is_refused(tmp_path):
    with pytest.raises(ValueError):
        k.fetch_day(DAY, "KOSPI", "KEY", cache_dir=tmp_path, get=_get(doc={"respMsg": "x"}))
    with pytest.raises(ValueError):
        k.fetch_day(DAY, "KOSPI", "KEY", cache_dir=tmp_path, get=_get(doc={"OutBlock_1": [{"ISU_CD": "005930"}]}))
    assert not list(tmp_path.iterdir())


def test_range_skips_weekends_and_counts_only_new_calls(tmp_path):
    calls = []
    rows = k.load_range(date(2019, 1, 4), date(2019, 1, 7), key="KEY", cache_dir=tmp_path, get=_get(),
                        today=date(2026, 12, 7), calls=calls, pause=0)
    assert len(calls) == 4 and len(rows) == 8      # 금·월 × 2시장, 토·일은 호출 없음
    again = []
    k.load_range(date(2019, 1, 4), date(2019, 1, 7), key="KEY", cache_dir=tmp_path, get=_get(), calls=again, pause=0)
    assert again == []


def test_key_comes_from_env_then_file(tmp_path, monkeypatch):
    f = tmp_path / "krx_api_key"
    f.write_text("FILEKEY\n", encoding="utf-8")
    monkeypatch.delenv("KRX_API_KEY", raising=False)
    assert k.load_key(f) == "FILEKEY"
    monkeypatch.setenv("KRX_API_KEY", "ENVKEY")
    assert k.load_key(f) == "ENVKEY"
    monkeypatch.delenv("KRX_API_KEY")
    with pytest.raises(SystemExit):
        k.load_key(tmp_path / "none")


def test_signed_change_is_kept_and_sign_conflict_is_refused(tmp_path):
    def doc(change, rate):
        return {"OutBlock_1": [{"ISU_CD": "005930", "TDD_CLSPRC": "51,900", "CMPPREVDD_PRC": change, "FLUC_RT": rate}]}
    row = k.parse_rows(doc("-1,100", "-2.08"), "KOSPI", DAY)[0]
    assert (row["change"], row["rate"]) == (-1100, -2.08)
    with pytest.raises(ValueError):
        k.parse_rows(doc("1,100", "-2.08"), "KOSPI", DAY)
