"""python -m tools.peptron_watch serve | once [출처…] | seed 목록.json"""
import argparse
import asyncio
import json
import logging
from pathlib import Path

import aiohttp
from aiohttp import web

from . import sources as src
from .core import CONFIRMED, as_day, clean, normalize_url
from .server import TIMEOUT, Config, make_app, open_store, run_once


def seed(store, rows) -> int:
    """기준선 등록. 이후 비슷한 제목의 보도는 이 사건의 묶음으로 들어가 재알림되지 않는다."""
    if not isinstance(rows, list):
        raise SystemExit('형식: [{"title": "…", "date": "2026-12-23", "url": "…"}]')
    n = 0
    for i, r in enumerate(rows):
        day = as_day(r.get("date"))
        if not clean(r.get("title")) or day is None:
            raise SystemExit(f"{i + 1}번째 항목에 title 또는 date(YYYY-MM-DD)가 없음")
        url = normalize_url(r.get("url") or "")
        n += store.add(kind="seed", source="seed", key=url or f"{day}|{clean(r['title'])}", title=r["title"], day=day, url=url,
                       trust=CONFIRMED, baseline=True, time_note="기준선 등록 자료")
    return n


async def once(cfg, store, names):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=TIMEOUT), headers={"User-Agent": src.UA}) as s:
        client = src.Web(s)
        await asyncio.gather(*(run_once(cfg, store, client, n) for n in names))
    for n in names:
        s = store.source(n)
        print(f"{n:18} {s['status']:6} {s['last_count']!s:>5} {s['reason'] or ''}")


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(prog="peptron_watch")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("serve")
    sub.add_parser("once").add_argument("sources", nargs="*")
    sub.add_parser("seed").add_argument("file", type=Path)
    a = ap.parse_args()
    cfg = Config.from_env()
    store = open_store(cfg)
    if a.cmd == "serve":
        # 받는 쪽이 끊은 요청은 바로 취소한다 — 기다리던 롱폴링이 남아 아무도 받지 못한 항목에 '처음 나간 시각'을 찍지 않게
        web.run_app(make_app(cfg, store), host=cfg.host, port=cfg.port, access_log=None, print=None, handler_cancellation=True)
    elif a.cmd == "once":
        bad = set(a.sources) - set(src.SOURCES)
        if bad:
            ap.error(f"없는 출처: {', '.join(sorted(bad))}")
        asyncio.run(once(cfg, store, a.sources or list(src.SOURCES)))
    else:
        print(f"기준선 {seed(store, json.loads(a.file.read_text(encoding='utf-8')))}건 등록")


if __name__ == "__main__":
    main()
