# 운영 매뉴얼 (Runbook)

> **배포 검증 실패 시:** 자동 롤백의 HEAD/PID·복구·미체결·보호 설정을 먼저 확인하고 실패 영수증을 보존한다. 테스트 동기화 결함도 재현·음성대조·독립 리뷰 뒤 별도 고정SHA 시도로 처리하며 skip/맹목 재시도로 우회하지 않는다. 토큰 캐시의 자연 갱신은 기존 PID의 성공 로그·시각·환경 보존과 대사하고 원래 지문 차이를 남긴다. [10/28 근거](execution-roadmap.md#e02-rr-deploy-recovery-20261028).

> **2026-10-24 Toss 보고 운영 활성화:** [실제 적용 영수증](../superpowers/plans/2026-10-24-toss-report-runtime.md#운영-적용-완료). 새 namespace 설치·실제 계정 `TOSS_API=1 --check`·운영 `44483017` 및 부모 `TOSS_REPORT_API=1` 적용 완료. 기존 자격 주입/observer 유지. 허용10월26~30일16:00–16:05,만료10월30일16:06. 재시작/만료/실패 뒤 같은 grant를 재사용하거나 영수증을 삭제하지 않는다.11월29일16:06 자료 정리 기한의 별도 절차는 아직 준비 대상이다. 아래 기본 OFF는 배포 전 구현 기본값이다.

> **2026-10-24 신규 Toss 보고 helper:** [별도 namespace·기본 dry-run 설치·새 승인/시작 절차](../superpowers/plans/2026-10-24-toss-report-runtime.md#운영-상태와-다음-적용). 기존 observer 설치/시작 기록을 덮어쓰지 않는다. 구현·오프라인 검증과 실제 설치/활성화를 구분하며 기본 OFF다.

> **2026-10-22 보고서 운영 배포 완료:** [실행·검증·보존 영수증](../superpowers/plans/2026-10-22-report-content.md#10월22일-실제-운영-배포-완료). 15:35 단발 실행·전체8,652검사·15:47 `072f4c9e`/PID2905925 기동·15:49 deployed_healthy. 15:50 사후 대조에서 복구ready·미체결0·보호 자료와 기존 비용행 보존, 자기 cron 제거 확인. 실제 보고 전달은 [체크리스트](monitoring-checkpoints-archive-2026-11.md#10월22일-보고서-개선--배포와-실제-발송-확인)로 따로 확인한다. 이 영수증 문서는 재배포하지 않는다.

> **10월21일 단발 관측 설치 완료:** [고정 입력·운영 영수증·판독 명령](pregate-capture-2026-10-21.md).10월20일 `d5dd37bc` 배포와09:25 타이머 설치를 완료했다.09:51 봉인 뒤09:55~10:30 별도 고정 소스로 수동 판독한다(자동 판독 예약 없음). 봉인 전 일반 배포와 보호 설정 변경을 피하고, 지문 불일치/시도 소비 시 자동 재고정·재시도를 하지 않는다. 문서 후속은 재배포하지 않는다.

> **10월20일 판독 완료:** [실행 영수증·상태 공백·후속 순서](../research/pregate-readout-2026-10-20.md). 기존 예약은실행/봉인됐고 별도 지연 판독13:12:07 rc0. 원래 판독 입력과 소비된 새 attempt를 보존한다. 상위5 호가 쌍은있지만 장 상태를 충족한 비교0이므로 매수/방어/수익 판정으로 승격하지 않는다. 다음은 측정 계약 보완이며 새 예약·운영 재배포 없음. 아래 시간 창은 준비 당시 이력이다.

> **10월20일 판독 절차:** [후보 전용 판독 준비·실행·해석 경계](pregate-readout-2026-10-20.md). PR #228의 배포/예약 설치는 완료했다.09:50:08 봉인 확인 뒤09:55~10:30 실제 시계로 수동 판독하며, 사전검사와 실제 실행을 구분한다. 판독용 코드의 후속 병합은 운영 재배포 대상이 아니며 봉인 전 운영 소스/설정/예약을 유지한다.

> **10월20일 단발 후보 관측 후속:** [준비 상태·소비된 v5 교체·운영 절차](pregate-capture-2026-10-20.md). 명시 첫 스캔의 실제 메모리/채널 연결을 확인하고, 호환 코드 선행 배포 뒤 소비된 설정만 교체한다.09:25 활성화·09:30~09:35 첫 스캔·09:50:08 종료의 한 번 관측이며 매수 중지는 유지한다. 구현/검증과 실제 배포/예약/수집을 구분하고 최종 실행 상태는 정본과 PR 영수증을 따른다.

> **10월19일 단발 관측 설치 완료:** [고정 SHA·영수증·주말 설정 변경·실패 처리](selection-capture-2026-10-19.md). 주말 자동 작업 후 지문 대조가 필요하며 변경 시 활성화는 재시작 전 실패하고 시도는 소비된다. 자동 지문 재설정·재시도는 하지 않는다.

> **2026-10-16 LLM 관측 시간:** [실측·설치 하한 수정](../research/llm-capture-readout-2026-10-16.md). 신규 non-core live-screening LLM 수집은 스케줄러09:15뿐 아니라 후속 교차검증09:30 조건을 충족해야 한다. 과거 원장은 기존 계약으로 읽으며, 소비된09:15 profile을 새 설치에 재사용하지 않는다.

> **2026-10-15 관측 후속:** [Claude 판독 대조·10월16일 별도 설치 절차](llm-capture-followup-2026-10-16.md). 소비된 관측을 재사용하지 않고 새 날짜/epoch로 준비한다. 개발 완료와 실제 배포/타이머 설치는 구분하며 기존 cron 판독기는 보강 전 재사용하지 않는다.

> **73차 기술 파일럿:** [고정10월14일 설치 경로·실제 예약/배포 상태·남은 작업](../research/market-state-pilot-2026-10-13.md)을 따른다. 준비 완료/ACK/실제 수신을 구분하고 수요 부족이면 관측만 건너뛴다. 만료·실패 영수증을 삭제해 재시도하지 않는다.

> **로컬 평가 도구(40·41·42차):** [관측 용량·KIS 오류 보고 절차](../research/current-engine-capture-and-account-pds-2026-10-02.md), [명시 계좌 순손익/TWR 입력](account-net-return-input.md)을 따른다. 명시 파일 또는 합성 입력만 사용하며 계산 성공을 배포/수집 승인이나 실제 계좌 원천 인증으로 해석하지 않는다.

> **37차(10-02, 운영 미배포):** 식별 KR 체결의 `pending`은 JSON/큐 수락 후 실제 DB 저장 대기, `committed`만 해당 transaction의 commit 확인이다. `unavailable|failed|unknown`은 복구 필요로 남긴다. `lookup_execution_receipt`는 DB 행의 근거를 재조회하지만 runtime 보류를 해제하거나 replay하지 않는다. 현재 session의 `journal_pending_count`는 신규 BUY와 같은 종목 분할 SELL을 보류하며 전량 보호 SELL은 기존 경계 안에서 유지한다. 옛 원장 receipt/DB commit만으로 잔고 포함 시각·실제 계좌 대사 완료를 확정하지 않는다. [검증과 인계](../research/current-engine-integrated-pds-2026-10-02.md#37차-plan--체결-identity와-장부-commit).

> **36차(10-02, 운영 미배포):** [복구 증거 대사 절차](execution-recovery-evidence.md)는 명시한 독립 원장·원주문·거래 이벤트·잔고 파일만 읽는다. 제공 자료의 누락/중복/차이를 보고하며 주문·장부·잔고를 수정하지 않는다. 정상 보고서의 종료 코드0과 `consistent`는 계좌 복구 또는 보류 해제 승인이 아니다. 실제 운영 자료 확보/대사와 baseline 포함 근거는 아직 남아 있다.

> **35차(10-02, 운영 미배포) 실행 원장:** 기본 경로는 기존 주문 불명 장부와 같은 디렉터리의 `executions-<계좌범위해시>.sqlite3`다. 원문 계좌번호·인증 자료는 쓰지 않는다. `broker.execution_recovery_status()`는 세션·주문·증분·적용/반환 상태와 별도 `baseline_inclusion=unverified`, `journal_persistence=unverified`를 반환한다. `ready`는 이 원장의 현재 기록 경계 상태이며 계좌 대사 완료가 아니다. 비정상 종료·손상/쓰기 오류·이전 미완료를 날짜/빈 조회/파일 삭제로 해제하지 않는다. 이번에는 과거 체결 자동 재생과 수동 해제 명령을 제공하지 않는다. 새 원장 이전의 주문, 원본 증권사 체결과 잔고 포함 경계, 기존 JSON/DB 장부의 반영 여부를 확인한 명시 복구 설계가 남아 있다. 아래 당일 `order_unknown.json`의 구 운영 절차를 이 SQLite 원장에 적용하지 않는다. 예약5468208에는 본 변경이 포함되지 않는다.

> **2026-10-01 WS 관측 최신25차:** [10월2일 설치안](entry-capture-installation-2026-10-02.md)을 우선한다. 기존 REST v1 설치기는 재사용/업데이트에 쓰지 않는다. 전체 반환≤100개·상위3개 관측, 새 v2 승인·기존 발급 기록 보존이 필요하다. WS는 status.json을 쓰지 않으며 종료코드/최종 봉인 결과/원본 엔진 원장을 확인한다. 운영 미적용이며 아래 운영 기록은 과거 REST 이력이다.

> 최종 갱신: 2026-04-15

## 봇 관리

```bash
# 재시작
sudo systemctl restart qwq-ai-trader

# 중지
sudo systemctl stop qwq-ai-trader

# 상태
systemctl is-active qwq-ai-trader

# 실시간 로그
journalctl -u qwq-ai-trader -f

# 최근 로그
journalctl -u qwq-ai-trader -n 50 --no-pager
```

## 펩트론 수집 API 서비스 (`peptron-watch`, 2026-12-26~)

봇과 별도인 읽기 전용 서비스다. 봇을 재시작해도 영향이 없고, 이 서비스를 꺼도 봇은 그대로다. 설치·갱신·되돌리기·외부 연결은 [문서 3절](../integrations/peptron-watch-api.md#3-설치와-운영)이 정본이다.

```bash
systemctl is-active peptron-watch
journalctl -u peptron-watch -n 50 --no-pager      # 정상이면 요청 로그는 남지 않는다
sudo systemctl disable --now peptron-watch        # 끄기
```

- 시세만 실패하면 `sources/health`의 사유를 본다. 토큰 만료라면 이 서비스가 아니라 토큰을 갱신하는 봇을 먼저 확인한다.
- 봇의 `.env`에서 DART·네이버·KIS 키를 바꾸면 `/etc/peptron-watch/env`도 고치고 이 서비스를 다시 시작한다.

## 코드 변경 프로토콜

> 서버 안에서의 배포·점검·PR은 프로젝트 스킬로 고정됨 (2026-09-10): `/deploy-local`
> (`scripts/deploy/local_deploy.sh <SHA>` — verify→재시작→헬스체크→실패 시 자동 롤백),
> `/ops-check` (`scripts/dev/ops_check.sh` — 오류·KIS 거절·아침 잡·포트폴리오 요약),
> `/pr-merge` (`gh` CLI, `~/.gh_token`). WSL에서의 정식 경로는 lightsail-deployment.md.
> 운영 checkout 의 `config/evolved_overrides.yml` 미커밋 수정(봇 진화 시스템이 쓴다)은 `local_deploy.sh` 가 허용·보존한다(2026-09-30~) — 다른 변경이 있거나 대상 커밋이 그 파일을 바꾸면 중단. 사본 스크립트·매 배포 승인은 더 필요 없다.

1. `python3 -m py_compile <수정파일>` — 문법 검증
2. 봇 재시작 (위 명령)
3. `systemctl is-active qwq-ai-trader` — 상태 확인
4. `journalctl -u qwq-ai-trader -n 20 --no-pager` — 에러 확인

**절대 금지**: `nohup python scripts/run_trader.py` 직접 실행 (systemd 충돌)

**정상 재시작 소요: 15초 내외** (2026-08-03 기준).
`journalctl`에 `State 'stop-sigterm' timed out. Killing.`이 보이면 종료 경로가 깨진 것이다.
2026-08-03 이전에는 모든 재시작이 90초 SIGKILL로 끝났다 — `stop()`이 태스크를 취소하지
않아 스케줄러 `sleep(5~10분)`과 대시보드 SSE 루프를 끝까지 기다렸기 때문.
종료 로그에서 `[종료] 신호 수신 → 실행 중 태스크 즉시 취소`가 찍히는지 확인할 것.

## 긴급 전량 매도

> 2026-09-29(09-29 20:47 배포 main `785f1fe`): 봇이 떠 있으면 주문 CLI(`liquidate_all.py`·`sell_specific.py`)는 KIS 호출 전에
> `봇 또는 다른 주문 CLI 가 실행 중 — 주문 CLI 거부` 를 출력하고 exit 2 한다(`--dry-run` 포함 — 별도 프로세스의
> 원장 조회가 EGW00215 를 부른다. 봇이 떠 있으면 조회는 대시보드로). 봇 싱글톤 flock 을 CLI 가 잡아 보는 방식이다.

**1순위 — 봇을 멈추지 않고 먼저 막는 방법** (가장 빠르다. 봇 내부 청산 경로는 없다):

**초기 대응** (봇은 계속 돌아도 된다):
1. `touch ~/.cache/ai_trader/KILL_SWITCH` — 봇 신규 매수 차단(2초 안 반영). **`KILL_SWITCH_ALL`·`KILL_SWITCH_ALL_KR` 금지** — CLI·봇 매도까지 막힌다.
2. MTS/HTS 에서 **미체결 일괄취소**(봇의 살아 있는 BUY 가 청산 뒤 체결되는 것 방지) → 보유 전량 매도.
   킬스위치를 만든 뒤(최대 2초 캐시) 봇 BUY 는 전송 직전에도 막힌다. 그러나 이미 전송 중이던 요청은 HTTP 응답 대기
   (`KIS_API_TIMEOUT_SECONDS` 시한만큼 — 코드 기본 15초)가 남아 늦게 접수될 수 있다. 그래서 시간을 두고 다시 보는 것만으로는 완료를 판정하지 않는다.

**완료 판정 전 필수**:
3. 봇 정지 완료 확인 — `sudo systemctl stop qwq-ai-trader` 후 `systemctl is-active qwq-ai-trader` 가 `inactive`.
4. MTS/HTS 에서 미체결을 **다시** 일괄취소한다.
5. 잔고를 다시 조회해 남은 보유분을 청산한다(HTS, 또는 봇이 멈췄으니 아래 2순위 CLI).
6. 잔고·미체결 0 을 확인해 청산 완료로 판정한다. KILL_SWITCH 는 재개를 판단할 때까지 유지하고, 봇 재기동은 운영자 판단이다.

**2순위 — CLI 로 할 때** (**tmux 안에서** 실행 — SSH 가 끊겨 SIGHUP 이 15초 대기 중인 CLI 를 죽이면 자기 SELL 이
매도가능수량을 잡아 재실행이 수량 초과로 거부된다):

```bash
touch ~/.cache/ai_trader/KILL_SWITCH                                   # 1) 신규 매수 차단
sudo systemctl stop qwq-ai-trader                                     # 2) 봇 정지 (운영 unit 의 TimeoutStopSec 확인 — 저장소 unit 30초, 과거 90초 기록)
# 3) MTS/HTS 에서 봇이 남긴 BUY·SELL 미체결 확인·취소 (봇 종료는 주문을 취소하지 않고, CLI 는 봇 주문을 취소할 수 없다)
cd /home/ubuntu/projects/qwq-ai-trader && venv/bin/python scripts/liquidate_all.py --market kr   # 4) 청산 (--force: 확인 없이)
# 5) 잔고·미체결 0 확인 (CLI 는 실패해도 끝에 '완료'를 출력한다)
```

- `liquidate_all` 은 자동매도 금지 종목(087010)까지 판다(기존 동작).
- `sell_specific.py` 의 15초 뒤 순서: **대상 종목 전부의 자기 주문을 먼저 취소**(폴백 수량과 무관, 취소 건수 출력) → 1초 뒤 잔고 **재조회** →
  **요청 수량 중 아직 안 팔린 몫**(첫 주문 전 보유 스냅샷 − 재조회 보유, 재조회 보유 한도)만 시장가로 낸다(2026-09-29 수정, 09-29 20:47 배포 `785f1fe` — 이전 판은 보유 전량을 팔았고, 그다음 판은 조회 뒤에 취소해 그 사이 체결분만큼 넘겨 팔 수 있었다).
  같은 종목을 여러 번 적으면 합산해 1건으로 낸다.
  **`취소 0건·목표 미달 — 상태 불명` 이 찍히면 추가 주문을 내지 않은 것이다** — 방금 체결됐는지 취소가 실패해 지정가가 살아 있는지 모르므로 MTS/HTS 에서 미체결·잔고를 확인하고 필요하면 수동으로 판다.
  첫 주문 전 보유 조회가 실패했거나 그 종목이 스냅샷에 없으면, 또는 재조회가 실패하면 폴백하지 않는다(취소는 한다).
  한계: **CLI 실행 중 외부(HTS/MTS) 거래가 섞이면 스냅샷 차이 계산이 틀어진다** — 실행 중에는 같은 종목을 다른 곳에서 거래하지 않는다.
- 청산 뒤 봇 재기동은 운영자 판단이다. **CLI 실행 중에는 배포·수동 재기동을 하지 않는다** — 봇 기동이 락 실패로
  exit 1 을 반복하고, `local_deploy.sh` 는 헬스체크 실패로 롤백을 시도하며, CLI 가 끝나면 systemd 재시도(RestartSec=10)로
  봇이 운영자 판단 없이 올라온다. KILL_SWITCH 가 남아 있으면 매수는 막힌다.
- CLI 를 `sudo` 로 실행하지 않는다 — home 이 달라져 락 경로가 바뀌고 거부 검사가 통과해 버린다(추정).
- 새 주문 CLI 를 만들면 인자 파싱 직후 `from src.utils.trader_lock import hold_or_exit; hold_or_exit("<도구명>")` 를 부른다(자동으로 덮이지 않는다).
- US 거래는 영구 중단이다(`--market us` 경로는 운영 대상 아님).

## 로그 파일 위치

| 경로 | 내용 |
|------|------|
| `logs/YYYYMMDD/trader_*.log` | 메인 트레이더 로그 |
| `logs/YYYYMMDD/error_*.log` | 에러 전용 |
| `logs/YYYYMMDD/screening_*.log` | 스크리닝 상세 |
| `logs/YYYYMMDD/trades_*.log` | 거래 이벤트 |

## 캐시 파일 위치

| 경로 | 내용 |
|------|------|
| `~/.cache/ai_trader/wiki/` | Trade Wiki (교훈 축적) |
| `~/.cache/ai_trader/trade_memory/` | L1/L2/L3 거래 메모리 |
| `~/.cache/ai_trader/evolution/` | 진화 상태 |
| `~/.cache/ai_trader/journal/` | 거래 저널 + LLM 리뷰 |
| `~/.cache/ai_trader/unified_trader.pid` | PID 파일 |
| `execution_day_status`(DB 표) | 거래일 기록 대사 결과 — `SELECT trade_date, status, reasons, checked_at FROM execution_day_status ORDER BY trade_date DESC LIMIT 10;` `complete` = 20:30 대사가 불일치를 찾지 못함(증명 아님), `incomplete` 사유는 JSON 배열(`sell_qty:<종목>`·`buy:<종목>`·`trade_row:<id>`·`fill_query_incomplete:<사유>`·`write_queue_pending`·`db_query_failed`) |
| `~/.cache/ai_trader/excess_return/` | 실거래 KODEX200 초과수익 원장 — `positions.jsonl`(매일 전체 재계산 스냅샷)·`positions_prev.jsonl`(직전 계산일, drift 기준)·`summary.json`·`summary_history.jsonl`(하루 한 줄)·`kodex200_daily.csv`(069500 KIS 일봉 캐시). `positions.jsonl` 첫 줄은 계산일 헤더(`{"_meta":…}`)다. 20:30 진화 블록 끝에서 갱신, 실패는 `[초과수익]` 경고 로그만 |
| `~/.cache/ai_trader/order_unknown.json` | 오늘의 주문 접수 불명 장부 (2026-09-29~, 15:33 배포 `974a71f`) — `{"date", "entries":[{side,symbol,qty,reason,at}]}`. 날짜가 오늘이면 BUY 항목 → 신규 매수 보류, SELL 항목 → 그 종목 분할 매도 금지. 기록은 같은 폴더 `order_unknown.json.lock` 의 배타 잠금 안에서 한다(잠금 파일은 지우지 않아도 된다). 대응·해제는 아래 '주문 접수 불명 알림 대응' |
| `~/.cache/ai_trader/kis_token_prod.json` | KIS 토큰 캐시 |
| `~/.cache/ai_trader/office_status.json` | 가상 오피스 외부 푸시 상태 (5분 TTL) |

## 장중 레짐 입력 as_of·결측 확인 (2026-09-14~)

12:00 장중 레짐 재분류가 **아침(08:20) 자료로 판단하지 않았는지**, 결측을 0으로 채우지 않았는지 확인한다.
(2026-09-14: 당일 -3.34% 급락에도 12:00 `trending_bull` 0.85가 나온 사고의 점검 절차)

```bash
# 1) 오늘 레짐 파일의 입력 메타 — as_of / 결측 / 급락 상태
python3 -c "import json,pathlib;d=json.load(open(pathlib.Path.home()/'.cache/ai_trader/llm_regime_today.json'));print(json.dumps({k:d.get(k) for k in ('regime','llm_regime_raw','regime_capped_reason','confidence','input_meta')},ensure_ascii=False,indent=2))"

# 2) 로그로 재조회·결측·제한 발화 확인
journalctl -u qwq-ai-trader --since today | grep -E "LLM레짐|레짐충돌가드|레짐동기화"
```

판정 기준:

| 관측 | 의미 | 조치 |
|---|---|---|
| `input_meta.kr_as_of` 가 당일 12시대 ISO8601 | 정상 — 최신 지수로 판단 | 없음 |
| `kr_as_of` 에 `장중 갱신 실패` | KIS 지수 조회 실패 → 아침 캐시로 판단 | KIS 연결·초당 한도(EGW00201) 확인. 반복되면 12:00 레짐 신뢰하지 말 것 |
| `missing_fields` 에 `VIX` | US 지수 공급 실패 — 정상 운영에서는 `indices_normalized.VIX.price` 가 실린다 | 반복되면 `us_market_data` 조회 실패 확인 |
| `missing_fields` 에 `KOSPI_c5`/`KOSPI_c20` + `kr_as_of` 가 `스크리너 캐시 없음` | 아침 스크리너 미실행(재시작 직후 08:10 등) — 0.0%로 채우지 않는다 | 08:20 배치 스캔 실행 여부 확인 |
| `missing_fields` 에 `KOSPI_c20` 만 | 벤치마크 종가열이 21일 미만(KIS 폴백 로드) | 정상 — 20일 변화율은 판단에서 제외됨 |
| `missing_fields` 에 `급락감지기(당일 갱신 없음)` | 09:00~15:35 5분 루프가 아직/한 번도 안 돌았음. 전일 상태는 쓰지 않는다 | 08:10 실행이면 정상. 장중이면 KOSPI 지수 조회 실패 확인 |
| `llm_regime_raw` 존재 + `regime_capped` / `regime_capped_reason` | 급락 중 낙관 레짐이 제한됨(정상 방어) | 없음 — 제한 전 값은 `llm_regime_raw`, LLM 원본 확신도는 `confidence_raw` |
| `input_meta.intraday_crash_as_of` | **감지기가 실제 갱신된 시각**(스냅샷 시각 아님) | 당일이 아니면 값 자체가 실리지 않는다 |
| `input_meta.us_as_of` 가 `마감 …, 조회 …` | 정상 — 마감(체결) 시각과 조회 시각을 구분 표기 | 없음 |
| `us_as_of` 가 `조회 … (시장 시각 미제공)` | 공급자가 시장 시각을 못 줌 | 참고용 — 전 거래일 마감치일 수 있음 |

> 결측은 0/중립으로 채우지 않는다. 프롬프트에 `결측`으로 표기되고 `missing_fields`에 집계된다.
> 08:10 실행은 장 시작 전이라 재조회하지 않는 것이 정상이다(`kr_as_of` = 스크리너 벤치마크 로드 시각).
> 장중 급락 상태는 5분 루프가 `batch_analyzer.update_intraday_state()` 로 갱신할 때
> `MarketRegimeAdapter.set_intraday_risk()` 에도 함께 전달된다 — 유효 레짐(`adapter.regime`)이
> crash/severe 에서 강세를 강세로 취급하지 않는다.

> **T10 배포 후 확인(2026-09-15~)**: 위 표는 레짐 입력 단계만 다룬다. 자료 수집→레짐→소비자→발송→평가 전체 연결 경로 확인은 `monitoring-checkpoints-archive-2026-11.md`(2026-11-16 보관)의 "2026-09-15~ — T10 연결 경로 일관성" 절을 참고한다.

## 신규 전략 1차 스크리닝 (quick_backtest, 2026-08-03~)

정식 백테스터에 올리기 전에 아이디어를 빠르게 기각/채택하는 연구 도구.
**운영 venv가 아니라 연구 venv로 실행** (vectorbt/numba의 numpy 충돌 방지 —
운영 venv에 vectorbt를 설치하지 말 것):

```bash
./venv-research/bin/python scripts/quick_backtest.py --idea tom --symbol SPY --months 120
./venv-research/bin/python scripts/quick_backtest.py --idea lowvol
./venv-research/bin/python scripts/quick_backtest.py --idea earnings_reversal --months 24
```

- 깔때기: 아이디어 → quick_backtest → 통과 시 backtest_strategies.py 정식 구현 → BacktestGate
- `venv-research/`는 gitignore 대상 (재생성: `python3 -m venv venv-research &&
  ./venv-research/bin/pip install vectorbt pykrx finance-datareader yfinance`)
- lowvol 아이디어는 정식 백테스터의 OHLCV 캐시를 재활용하므로 캐시가 없으면
  `backtest_strategies.py`를 먼저 1회 실행

## 퀀트 성과 리포트 (quantstats tear sheet, 2026-08-03~)

`/performance` 페이지의 **📊 퀀트 리포트** 버튼 → `/api/performance/quantstats`.
Sharpe/Sortino/Calmar, 월별 히트맵, KOSPI 대비 알파·베타를 담은 HTML tear sheet.

```bash
# 강제 재생성 (기본 6시간 캐시)
curl "http://localhost:8080/api/performance/quantstats?refresh=1" -o /dev/null

# 리포트 존재/신선도 확인
curl http://localhost:8080/api/performance/quantstats/status
```

- 원천: `~/.cache/ai_trader/journal/equity_*.json`의 `daily_pnl_pct`
  (자산 곡선 차분이 아니라서 입출금·외부계좌 편입에 왜곡되지 않음)
- 산출물: `~/.cache/ai_trader/reports/quantstats_kr.html` (원자적 교체)
- 벤치마크: FDR KOSPI(KS11) 1차 → pykrx 폴백 → 실패 시 벤치마크 없이 생성
- 표본 20거래일 미만이면 400 응답 (통계 무의미)
- 구현: `src/analytics/quantstats_report.py`

## 위험 사이징 canary 원장 추출 (오프라인, 2026-09-14~)

`risk.sizing_mode: risk` 의 첫 30건 판정용 원장·리포트를 만든다. **읽기 전용** — 주문·설정·상태파일을
바꾸지 않는다. 네트워크는 DB 조회만 쓰고 KIS/LLM 은 건드리지 않는다.

```bash
cd /home/ubuntu/projects/qwq-ai-trader
source venv/bin/activate

# 1) 원장 추출 — 판정용은 반드시 --source db (분할 매도 leg 이 trade_events 에만 있다)
venv/bin/python scripts/export_risk_ledger.py --source db --output /tmp/ledger.json --days 90

# 2) canary 리포트 (벤치마크는 선택 — 없으면 초과수익 null, 0 으로 대체하지 않는다)
venv/bin/python scripts/review_risk_canary.py --input /tmp/ledger.json \
    --cohort risk-sepa_trend-v1 --output /tmp/canary.json --min-sample 30
```

- `--source journal` 은 JSON 저널만 읽어 DB 없이도 돌지만, 분할 매도가
  `exits_aggregated`/`lots_ambiguous` 로 표본에서 빠진다 — **점검용으로만** 쓴다.
- 출력 `technical_status` 가 `failed` 면 성과 판정 이전에 계측을 먼저 고친다.
  주요 항목: `stop_pct_mismatch`(계획 SL ≠ 실제 등록 SL), `missing_field`,
  `initial_risk_mismatch`(체결 재계산 ≠ 원장 분모), `net_pnl_mismatch`.
- `excluded.legacy_unmeasured` 는 체결 경로 배선(2026-09-14) 이전 거래다. 정상이며,
  현재 설정으로 초기 위험을 추정해 표본에 넣지 않는다.
- `status` 는 `insufficient_sample` / `hold_expansion` / `further_review` 뿐이다 —
  **nominal 자동 복귀 권고는 출력되지 않는다**(모드 전환은 사람이 판단).
- 확정이 보류된 건: 로그에서 `[위험계측] ... 주문 완결 판정 불가` / `... 확정 생략` /
  `... 주문 종료 — 초기 위험 미확정` 을 확인한다. 이 경우 스냅샷의 `initial_risk_amount` 는 비고,
  원장 분모는 **exporter 가 저널 체결 × 계획 SL 로 재계산**한다(계획 위험만 남는 것이 아니다).

## 가상 오피스 (`/office`, 2026-08-03~)

엔진 상태를 8명 캐릭터로 시각화. 대시보드 `/office` 또는 모바일 하단 nav "오피스".

```bash
# 상태 확인 (엔진 파생 + 외부 푸시 병합 결과)
curl -s localhost:8080/api/office/status | python3 -m json.tool

# 외부 도구에서 상태 밀어넣기 (5분 TTL, 이후 엔진 상태로 자동 복귀)
curl -X POST localhost:8080/api/office/status \
  -H 'Content-Type: application/json' -d '{"dev":"working","workflow":"수동 점검"}'

# 화면이 안 뜰 때: 정적 번들 확인 → 없으면 재빌드
ls src/dashboard/static/office/assets/ || bash tools/office/build.sh
```

> 역할 매핑·API 계약·재빌드 절차: `docs/operations/virtual-office.md`

## 설정 파일

| 경로 | 역할 | 주의 |
|------|------|------|
| `config/default.yml` | 기본 설정 | evolved_overrides가 덮어쓸 수 있음 |
| `config/evolved_overrides.yml` | 진화 오버라이드 | **양쪽 모두 확인 필요** |
| `.env` | API 키 | 커밋 금지 |

## KIS 자격 갱신 시 설정·캐시·프로세스 전환

[10/27 실제 적용](execution-roadmap.md#kis-rotation-20261027)을 기준으로 한다. 자격정보 자체는 이 문서나 Git에 기록하지 않는다.

1. 실제 서비스의 환경 파일과 canonical `KIS_APPKEY`/`KIS_APPSECRET` 우선순위·중복/alias를 확인한다. 후보와 복구 사본은0700 디렉터리/0600으로 준비하고 값은 화면·명령행 인자·로그에 출력하지 않는다.
2. 현재 토큰 캐시는 `KIS_ENV`/만료만 검사하며 앱키와 결합돼 있지 않다. 새 키를 옛 캐시로 검증하지 말고, 분리된 요청으로 OAuth·읽기 전용 시세·Approval을 확인한다. 기존 manager/broker를 임시 검사기로 생성하면 운영 캐시 쓰기/재시도/로그가 발생할 수 있다.
3. 장외·미체결0·복구ready·매수 중지·보호 설정·기존 승인/예약을 확인한다. 공용 배포 잠금 아래 프로세스 완전 종료 후 검증한 `.env`와 REST/WS 캐시의 정확한 바이트를 함께 교체하고 같은 코드로 시작한다. 캐시의 timestamp 형식은 현재 manager와 호환되는 host-local naive ISO이며 신규 파일은0600으로 설치한다. 이 절차를 새 토큰의 자동키결합 기능으로 오해하지 않는다.
4. 새 프로세스의 자격 일치는 boolean으로만 확인한다.150초 이상 안정화 후 broker 연결뿐 아니라 정상 기동의 현금/보유 조회 확인·복구·미체결·로그/자동 재시작·보호파일/예약을 검증한다. 계좌 금액은 보고하지 않는다. Approval 발급과 실제 WS 스트리밍은 별개다.
5. 실패 단계/복구 결과를 비공개 영수증에 남긴다. 이미 폐기된 옛 키로 무조건 복구했다고 성공 처리하지 않는다. 이력의 전체 환경 지문·이전PID 누적 계수는 갱신 이후 기준으로 재사용하지 않는다.

## KIS 구/신 TR 전환 (`KIS_TR_SET`, 2026-09-21~)

기본값은 `legacy`(구 TR, 현행 동작 그대로)다. **아직 전환하지 않았다** — 아래는 절차만이다.

```bash
# 전환: .env 에 한 줄 추가 후 재시작 (import 시점 상수라 재시작 없이는 반영되지 않는다)
echo 'KIS_TR_SET=new' >> /home/ubuntu/projects/qwq-ai-trader/.env
sudo systemctl restart qwq-ai-trader

# 롤백: 그 줄을 지우고 재시작 (값이 'new' 가 아니면 전부 legacy)
sed -i '/^KIS_TR_SET=/d' /home/ubuntu/projects/qwq-ai-trader/.env
sudo systemctl restart qwq-ai-trader
```

- 적용 TR 표와 본문 차이는 `docs/integrations/external-apis.md` 의 브로커 절.
- **"조회 먼저·주문 나중" 두 단계는 이 스위치 하나로는 불가능하다.** `KIS_TR_SET=new` 는 조회
  TR 과 주문 TR 을 **동시에** 바꾼다. 단계 분리가 필요하면 조회 경로만 먼저 여는 **별도 PR** 로
  뺀다 — 이 PR 에서는 하지 않았다. (조회는 되돌리기가 싸고 주문은 비가역이라 분리가 바람직하다.)
- **정규장 주문만 신 TR 로 나간다.** 프리장(`pre_market`)·넥스트장(`next_market`) 접수는
  `KIS_TR_SET=new` 에서도 구 TR·구 본문 그대로다 — 공식 저장소에 NXT 주문 예제가 없어 그
  세션의 `EXCG_ID_DVSN_CD` 값(NXT? 미입력?)을 확정할 근거가 없기 때문이다.
  **취소·정정에는 세션 분기가 없다** — `cancel_order`/`modify_order` 는 주문이 어느 세션에서
  접수됐는지 모르고, new 모드에서는 무조건 `EXCG_ID_DVSN_CD="KRX"` 를 싣는다. 따라서 NXT
  세션에 접수된(=구 TR) 주문을 new 모드에서 취소하면 "KRX" 가 그 주문에 닿는다 (아래 확인 13).
- 전환 여부 확인(로그): 재시작 직후 `journalctl -u qwq-ai-trader | grep 'KIS TR 세트'` 가
  `KIS TR 세트: new`(전환) 또는 `KIS TR 세트: legacy`(기본/롤백)를 찍는다. 브로커 연결마다
  남으며 주문 본문·TR 에는 영향이 없다.
- 전환 후 확인: `journalctl -u qwq-ai-trader | grep -E 'TTTC00(11|12|13)U|TTTC008[14]R'` 에
  거절(`msg_cd`)이 없는지, 체결 확인과 pending 만료 검증이 계속 도는지.

### 전환 전 실계좌로만 확인 가능한 항목 (오프라인으로 닫히지 않음)

공식 저장소가 판정하지 않아 **장 마감 후 실계좌 응답 1건으로만** 확인된다. 조회 TR 을 먼저
확인하고 주문 TR 은 그다음이다.

1. 구 TR 에 `EXCG_ID_DVSN_CD`(특히 일별조회의 `"ALL"`)가 수용되는가 — 현행 코드가 이미 그렇게
   보내고 있으므로 **코드 변경 없이 운영 응답만 보면 된다**.
2. 신 TR 조회에서 `EXCG_ID_DVSN_CD` 미입력 시의 처리.
3. 신 TR 응답의 실제 키 철자 — `cnc_cfrm_qty` 인가 `cncl_cfrm_qty` 인가.
4. `cncl_yn` 의 실제 값 — 정상 주문에서 `"N"` 인가 빈 문자열인가.
5. 구·신 TR 응답 필드 집합이 같은가 — 특히 `check_fills` 가 읽는 `odno`·`tot_ccld_qty`·`avg_prvs`
   와 `get_exchange_open_orders` 의 수량 키.
6. `custtype` 헤더 미송신으로 신 TR 이 정상 응답하는가 (구 TR 에서는 동작 중).
7. `CTAC_TLNO`·`ALGO_NO`·`AFHR_FLPR_YN` 을 신 TR 본문에 남겨도 수용되는가 — 저장소 9키에 없다.
8. 요청 헤더 `tr_cont` 없이 신 TR 의 다음 페이지를 받을 수 있는가 (현재 미송신).
9. 구 TR 호출이 내부적으로 신 TR 로 자동 매핑되는지.
10. `TTTC0084R` 의 모의투자 지원 여부 — 저장소 예제에 `env_dv` 분기가 없다.
11. 취소 본문 `ORD_QTY` 의 올바른 값 — 저장소가 세 갈래로 갈려 판정하지 않는다.
12. **NXT 세션 주문의 `EXCG_ID_DVSN_CD` 값** — 확정 전에는 그 세션 주문(접수)이 `new` 모드에서도
    legacy 로 나간다. 확정되면 정규장 한정 조건을 푼다.
13. NXT 세션에 접수된 주문을 `new` 모드에서 취소·정정할 때 `EXCG_ID_DVSN_CD="KRX"` 가 수용되는가
    — 취소·정정에는 세션 분기가 없어 "KRX" 가 그 주문에 그대로 닿는다.

## LLM 월 예산 상한 이관 (2026-11-10~ L01 Task 5, D2)

월 상한은 `config/default.yml` `llm.monthly_budget`만 바꿔서는 적용되지 않는다 — 원장 `settings.limit_units`와 다르면
`budget_configuration_mismatch`로 **유료 LLM 호출이 fail-closed**(거래·주문 경로 무관)된다. 상한 변경은 명시 이관 명령으로만 한다.

```bash
# 읽기 전용 확인(봇 가동 중에도 가능): 현재 상한·예약 상태·이관 이력
python scripts/ops/llm_budget_migrate.py --check
# 이관(봇 정지 중만 — 봇 싱글톤 락을 잡는다; 활성 예약(reserved)이 있으면 거부)
sudo systemctl stop qwq-ai-trader
python scripts/ops/llm_budget_migrate.py --from 100 --to 200 --note "2026-11-08 사용자 D2: Ultra 월 크레딧 USD200"
sudo systemctl start qwq-ai-trader
```

- 보존: 사용액·예약·unknown·`policy_attempts`·timeout 증서 행은 그대로이고 전후 스냅샷이 다르면 롤백된다. 영수증은 같은 트랜잭션의
  `limit_migrations` 행(시각·구/신 상한·메모·행 수·확정 사용액)이다. 원장 파일이 없으면 만들지 않는다(`storage_unavailable`).
- 80/95/100% 문턱은 설정 상한에서 매번 계산되므로 이관 뒤 160/190/200 USD가 된다. 다만 `policy_months.level`은 월 고수위로 잠겨 있어
  이관이 이달 단계를 새 상한 기준으로 다시 쓴다(이력은 `limit_migrations.previous_level/new_level`, 다음 관측이 전환 알림을 낸다).
  월초 KST 복귀 규칙은 그대로다.
- 배포 순서: 새 소스(설정 200)를 배포하면 봇이 재기동하며 이관 전까지 유료 LLM 호출이 mismatch로 막힌다 → 즉시 정지·이관·기동.
  이 창에서 리스크 한도·청산 코드는 그대로지만 **LLM 독립 검토(Bull/Bear)가 필요한 신규 진입은 보류**될 수 있다(의견 미확보 = hold).
  반대로 이관을 먼저 하면 구 소스(설정 100) 봇이 다음 예약에서 같은 사유로 막히므로 어느 순서든 짧은 차단 창이 있다 — 장외 배포 창에서만 한다.
- 인수 조건: 기동 뒤 `--check` 상한이 200, 저널에 `budget_configuration_mismatch` 0, 첫 유료 호출의 원장 예약/정산 행이 생긴다.
- 고아 예약(종료된 프로세스가 남긴 `reserved` 행, 잠금 없음)은 이관을 막지 않고 행 그대로 다음 기동이 비용 불명 증거로 처리한다. 잠금을 쥔 활성 예약은 거부(`active_reservations_present`).
- **이관 뒤 코드 롤백 주의:** 원장이 200인데 설정 100인 이전 SHA로 되돌리면 `budget_configuration_mismatch`로 유료 호출이 계속 막힌다(배포기의 코드 자동 롤백은 원장 상한을 되돌리지 않고, 이전 SHA에는 이관 도구가 없다).
  복구는 **봇 정지 중 역이관**이다: 이관 도구가 있는 체크아웃(새 SHA의 소스 트리, `.env` 불필요)에서
  `python scripts/ops/llm_budget_migrate.py --from 200 --to 100 --note "롤백 사유"` → 구 SHA 기동 → `--check` 상한 100·저널 mismatch 0 확인.
  역이관도 사용액·예약·unknown 행을 보존하며 `limit_migrations`에 한 줄 더 남는다. 이달 정책 단계는 100 기준으로 다시 계산돼 economy/essential로 **올라갈 수 있다**(정상).
- 크레딧 주기(결제일~)와 원장 주기(KST 월초)는 어긋난다. 매월 1일~결제일 사이 크레딧이 남아 있지 않으면 API 4xx → 기존 실패 경로.
  Anthropic 자동 충전 OFF 유지로 초과 과금 0.

## 킬스위치 (긴급 주문 차단, 2026-08-02~)

파일 하나로 주문을 즉시 막는다. **봇 재시작이 필요 없고**, 엔진이 오작동 중이어도 동작한다
(모든 주문이 통과하는 브로커 계층에서 검사).

```bash
# 신규 매수만 차단 (청산은 계속 허용) — 기본 대응
touch ~/.cache/ai_trader/KILL_SWITCH

# 사유를 적어두면 로그/감사원장에 함께 남는다
echo "급락장 수동 개입" > ~/.cache/ai_trader/KILL_SWITCH

# 매수·매도 전면 동결
touch ~/.cache/ai_trader/KILL_SWITCH_ALL

# 시장별 개별 차단
touch ~/.cache/ai_trader/KILL_SWITCH_KR
touch ~/.cache/ai_trader/KILL_SWITCH_US

# 해제
rm ~/.cache/ai_trader/KILL_SWITCH
```

> ⚠️ `KILL_SWITCH_ALL`은 **손절·트레일링까지 막는다.** 하락 노출이 무한정 열리므로,
> 포지션을 정리한 뒤 동결하거나 매수만 막는 `KILL_SWITCH`를 쓸 것.
> 반영까지 최대 2초(TTL 캐시).

### 감사 원장

`trade_journal`이 "체결된 거래"를 남긴다면, 감사 원장은 **시도된 모든 주문**을 남긴다
(제출·접수·거부·차단). append-only.

```bash
# 이번 달 기록
cat ~/.cache/ai_trader/audit/audit_$(date +%Y%m).jsonl

# 차단된 주문만
grep '"blocked"' ~/.cache/ai_trader/audit/audit_$(date +%Y%m).jsonl
```

## 실행 원장 보류 해제 (2026-10-02~ 48차 PR #141, **2026-10-03 01:15 KST 운영 배포 `2645820`** — 이 SHA 이후 코드에서만 CLI 실행)

`executions-<계좌범위해시>.sqlite3` 원장은 **이전 실행이 정상 종료(clean close)되지 않았으면** 다음 기동부터
`이전 실행 정상 종료 미확인` 보류를 건다. 보류 중에는 신규 BUY 전부와 **모든 종목의 분할 익절**이 멈추고 전량 SELL(손절·트레일링)만 나간다.
날짜 변경·재시작으로는 풀리지 않는다. 파일을 지우거나 옮기면 새 원장이 만들어져 풀리지만 전체 이력이 유실되므로 **금지**다. 운영자 확인(acknowledge)으로만 푼다.

> ⚠️ **버전 조건.** `acknowledge` 이벤트는 2026-10-02 48차(PR #141) 이후 코드만 읽을 수 있다. 실행 중이거나 기동 예정인 봇 코드가 그 이전 SHA(22:17 배포된 현재 운영 df1a5af 포함)면 이 CLI 를 **실행하지 않는다** — 이전 코드는 그 원장을 손상으로 판정해 열지 못하고, 그러면 손절 전량 SELL 까지 모든 주문이 거부된다. 같은 이유로 ack 이후에는 `local_deploy` 자동 롤백을 포함해 48차 이전 SHA 로 되돌리지 않는다.

비정상 종료가 되는 경우: OOM kill, 미체결 주문이 남은 상태의 재시작, 당일 접수 불명 1건, 장부 commit 미확인 1건,
`scripts/sell_specific.py`·`liquidate_all.py` 사용(체결 확인 없이 종료). 상태 확인: `broker.execution_recovery_status()`
(`recovery_required` + `reason`), 로그 `journalctl -u qwq-ai-trader | grep '실행원장'`.

대응 순서:

1. 봇을 멈춘다(`KILL_SWITCH` → `sudo systemctl stop qwq-ai-trader`). CLI 는 봇이 떠 있으면 락 거부(exit 2).
2. HTS 에서 **미체결이 0건임을 확인한다**(남아 있으면 HTS 에서 취소한 뒤 진행). 과거 세션 주문의 늦은 체결은 원장에 들어오지 못하고 잔고 동기화로만 반영되므로, 미체결이 남은 채 ack 하면 신규 BUY 가 그 체결 반영 전에 열린다. 필요하면 독립 복사본으로 `scripts/reconcile_execution_evidence.py` 대사를 돌린다. ack 이후에도 이 대사 보고서의 `unclean_session_window_unknown`(incomplete)은 사실 보존을 위해 계속 남는다.
3. 확인 근거를 `--note` 에 적어 실행한다. 과거 기록은 지우지 않고 `acknowledged` 표시만 남는다.

```bash
cd /home/ubuntu/projects/qwq-ai-trader && source venv/bin/activate && set -a && source .env && set +a
python scripts/ops/acknowledge_execution_ledger.py --note "HTS 10/06 15:40 미체결 0·체결 대사 완료, reconcile sha256 …"
```

4. 출력 `after.prior_unclean=false`·`unresolved_orders=0`·`ack_session_closed=true`(exit 0)를 확인하고 재시작한다.
   exit 1 이면 확인 세션이 clean close 되지 않은 것(현재 세션 주문은 대상이 아니다) — 원장을 복사해 보존하고 보고한다.
5. 원장을 열 수 없어 `open_failed` 이면(디스크·잠금·손상) 보류가 아니라 **기록 불가** 상태다. 이때도 전량 SELL 은 나가지만
   BUY·분할 SELL 은 막힌다. 디스크/권한을 고치고 재시작하며, 손상이면 파일을 보존 이동한 뒤 새 원장으로 시작한다(이력 단절은 문서에 남긴다).

## 체결 장부 귀속 미확정·잔고 동기화 정지 알림 대응 (2026-10-02~ 48차 PR #141, 2026-10-03 01:15 배포)

49차 후속 수정본 적용 후: DB 영수증 재확인은 다른 종목의 보호 처리를 기다리게 하지 않는 별도 task이며, 조회당 5초·최대 2회 후 기존 귀속 미확정 경로로 보낸다. 오래된 거래 복구는 날짜 파일의 동료 거래를 보존하고 충돌·손상된 실행 이력은 덮어쓰지 않는다.

`기동 현금/보유 미검증` 또는 `주문가능현금 미검증`은 예수금 fallback을 주문가능현금으로 확정하지 않았다는 뜻이다. 보유 보호는 계속하며 첫 검증 현금·포지션 대사가 적용되면 `검증 잔고 기준자본 확정` 로그 후 현금 보류가 해제된다. 동기화 타임아웃·일일 초기화·킬스위치 삭제로 이 보류를 해제하지 않는다. 최초 확정 때 잔고 주식평가액과 응답 보유·최종 포트폴리오 평가액 합이 1원 이내여야 한다. 평가액 누락/비정상·부분 응답·조회 시점의 가격 차이는 다음 대사까지 보류한다. 같은 잔고 스냅샷을 재사용하는 정상 경로에서 대조하며, 불일치여도 조회된 보유분의 보호 등록은 계속한다. 일반 전략·수동 예약의 브로커 전송 직전에도 현금 보류를 검사한다. 현금 미검증 중 계산상 0을 실제 계좌 현금 0으로 해석하지 않는다.

- `⚠️ 체결 장부 귀속 미확정: {종목} {buy|sell} {수량}주 — {사유}`: 체결은 포트폴리오에 반영됐지만 저널/DB에 남지 못했다
  (trade_id 없는 보유분·DB 미연결/순단·commit 미확정·30일 창 밖 거래). 봇은 사실을 `~/.cache/ai_trader/unattributed_executions.jsonl`
  에 기록하고 **그 종목만** 신규 BUY·분할 SELL 을 프로세스 수명 동안 보류한다(전량 SELL·다른 종목은 정상). 세션 전체 보류나 잔고 동기화 정지는 아니다.
  - 대응: JSONL 행(종목·수량·가격·ODNO·execution_id·trade_id)을 HTS 체결 내역과 대조해 저널/DB 에 수동 반영하거나 20:30 원장 집계에서 제외 사유로 남긴다.
    종목 보류는 재시작으로 풀린다(수동 반영 뒤에만 재시작). `curl -s localhost:8080/api/health | python3 -c "import json,sys;print(json.load(sys.stdin)['execution_recovery'])"` 또는 `/ops-check` 의 `실행원장/장부:` 줄로 현재 상태(status·unattributed_symbols)를 본다(48차 P2, 운영 배포 뒤).
- `⚠️ 잔고 동기화 정지: {사유}` : 잔고 동기화(장중 30초·장외 300초 주기)가 15분 이상 보류됐거나(취소 주문 체결 미확인·적용 전 예외로 남은 체결 등) 체결 적용/후처리가 실패로 남았다.
  그동안 수동 매매·외부 체결이 반영되지 않고 매수 건강성 검사가 차단된다(`[리스크] 포트폴리오 동기화 장애`).
  - 대응: `journalctl -u qwq-ai-trader | grep '\[동기화\]'` 로 보류 사유를 읽는다. 취소 주문 체결 미확인이면 HTS 미체결·체결을 확인하고,
    적용 실패 체결(`[리스크] 체결 적용 미확인`)이면 보유 수량을 HTS 와 대조한 뒤 **장 마감 후** 재시작한다. 재시작 전 원장 보류 조건은 위 절을 따른다.

## 주문 접수 불명 알림 대응 (2026-09-29~, 15:33 배포 `974a71f`)

텔레그램 `⚠️ 주문 접수 불명: {종목} {매수|매도} {수량}주 — KIS 응답 유실(재전송 안 함)` 은 주문 POST 가
KIS 에 닿았는지 모르는 상태다. 봇은 재전송하지 않고 **그날** 다음처럼 막는다(날짜가 바뀌면 자동 해제).

- 매수 불명 → 오늘 신규 매수 전부 보류(`[접수불명] KR 매수 보류` 로그, 감사 원장 `blocked`)
- 매도 불명 → 그 종목의 **분할** 매도 재발행 금지. 손절·트레일링 등 전량 매도는 계속 나간다
- `⚠️ 재시작 매수 보류: 재시작 시 거래소 미체결 BUY {종목} {수량}`(또는 `… 조회 실패/불완전`) → 장중(08:00~20:00) 재시작 때 거래소에 살아 있는 BUY 가 있었거나 조회를 못 한 것이다. 같은 장부라 대응·해제가 같다(살아 있는 BUY 는 HTS 에서 확인·취소, 장중에 파일을 지우고 재시작하면 살아 있는 BUY 가 남은 한 다시 보류된다)

대응 순서:

1. HTS/MTS 에서 그 종목의 오늘 주문·체결을 확인한다. 로그 `journalctl -u qwq-ai-trader | grep '\[접수불명\]'`,
   감사 원장 `grep '"unknown"' ~/.cache/ai_trader/audit/audit_$(date +%Y%m).jsonl`.
2. 접수돼 체결됐으면: 30초 동기화가 포지션을 들여온다(매수는 손절 보호 등록, 매도는 보유 감소). 추가 조치 없음.
3. **접수돼 미체결(지정가)로 살아 있으면: HTS 에서 취소한다.** 봇은 주문번호가 없어 취소할 수 없고, 살아 있는
   불명 분할 SELL 은 그날 손절 전량 SELL 을 수량 초과로 막는다.
4. 접수되지 않았으면: 그대로 둔다(그날 보류가 전부이고 다음 날 풀린다).
5. 알림에 `장부 저장 실패 — 재시작 보호 없음` 이 붙었으면 같은 날 재시작하면 보류가 풀린다 — 그날은 재시작하지 않는다.

수동 해제(그날 매수 재개가 꼭 필요할 때만): 파일을 지우고 **장 마감 뒤** 재시작한다. 장부는 기동 때 한 번만
읽으므로 파일만 지워서는 실행 중인 봇의 보류가 풀리지 않는다.

```bash
rm ~/.cache/ai_trader/order_unknown.json
# 장 마감 뒤 (pending 확인 후)
sudo systemctl restart qwq-ai-trader
```

CLI(`scripts/sell_specific.py`·`liquidate_all.py`)의 불명도 같은 파일에 기록되고 출력에 `[접수불명]` 이 찍히지만,
실행 중인 봇은 재시작 전까지 보지 못한다. 2026-09-29 3단계(20:47 배포 `785f1fe`)부터 CLI 는 봇이 떠 있으면 거부되므로
(위 '긴급 전량 매도'), CLI 의 불명은 봇이 멈춘 동안에만 생기고 다음 기동 때 장부를 읽는다.

## 스토리지 / DB 유지보수 (2026-08-02~)

### 봇이 실제 사용하는 DB 테이블 (`ai_db`, 전부 `public` 스키마)

`trades`, `trade_events`, `kr_stock_master`, `news_articles`, `theme_history`, `theme_stocks`, `signal_events`

> 이 7개 외 테이블이 보이면 레거시다. 2026-08-02에 구 프로젝트 스키마(`ai`/`market`/`marts`/`ref`/`sim`)와
> `public` 레거시 테이블(`krx_minute`, `ats_trades` 등)을 제거해 1.34GB → 318MB로 축소했다.

### 자동화된 유지보수 (pg_cron, `postgres` DB의 `cron.job`)

| jobid | 스케줄 | 내용 |
|-------|--------|------|
| 4 | 매일 02:00 | `news_articles`/`theme_history`/`kr_stock_master` ANALYZE |
| 8 | 매일 02:30 | **retention-180d** — 180일 초과 뉴스/테마 자동 삭제 |
| 7 | 일요일 03:00 | `trades`/`trade_events`/`signal_events`/`theme_stocks` ANALYZE |
| 6 | 일요일 04:00 | `pg_stat_statements_reset()` |

```bash
# 잡 확인
sudo -u postgres psql -d postgres -c "SELECT jobid,jobname,schedule,active,database FROM cron.job"

# 잡 등록은 반드시 schedule_in_database (cron 확장은 postgres DB에만 설치됨)
sudo -u postgres psql -d postgres -c "SELECT cron.schedule_in_database('name','0 2 * * *','SQL','ai_db')"
```

> ⚠️ 테이블을 DROP하면 pg_cron 잡의 ANALYZE 대상도 함께 정리할 것. 방치 시 매일 잡이 실패한다.

### 용량 점검 명령

```bash
# DB 전체/테이블별
sudo -u postgres psql -d ai_db -tc "SELECT pg_size_pretty(pg_database_size('ai_db'))"
sudo -u postgres psql -d ai_db -c "SELECT schemaname||'.'||relname, n_live_tup, \
  pg_size_pretty(pg_total_relation_size(relid)) FROM pg_stat_user_tables \
  ORDER BY pg_total_relation_size(relid) DESC"

# journald (상한 500M / 30일, drop-in: /etc/systemd/journald.conf.d/99-qwq-limit.conf)
journalctl --disk-usage
sudo journalctl --vacuum-size=500M
```

> 레거시 판별 기준: `pg_stat_user_tables`의 `idx_scan = 0` + 최신 데이터 시점이 수개월 전 →
> 코드에서 `grep -rn "<테이블명>" src/ scripts/`로 미참조 확인 후 DROP.

## 주간 자동화 (토요일)

| 시각 (KST) | 작업 | 위치 |
|-----------|------|------|
| Sat 00:00 | 전략 예산 리밸런싱 (StrategyEvolver) | `kr_weekly_rebalance` |
| Sat 00:00 | False Negative 분석 + Wiki Lint | (리밸런싱 후 연속 실행) |
| Sat 00:05 | 주간 거래 원칙 리포트 (TradingPrinciplesManager) | `kr_log_cleanup` 내 |
| **Sat 09:00** | **매도 후속 복기 (PostExitReviewer)** | `kr_post_exit_review` |

### 주간 매도 후속 복기 (2026-04-28~)

- **목적**: 최근 30일 매도 거래의 "매도 후 추세"를 추적해 전략 진화에 반영.
- **실행**: 매주 토요일 09:00 KST, ISO week 기반 중복 방지 (`~/.cache/ai_trader/last_post_exit_review.json`).
- **분류**: 매도 후 +3% 이상=놓침, -3% 이하=회피, 그 사이=타당.
- **LLM**: GPT-5.4 (STRATEGY_ANALYSIS, fallback Gemini Pro). 표본 < 5건이면 호출 스킵.
- **출력**:
  - JSON 리포트: `~/.cache/ai_trader/journal/post_exit_review_YYYYMMDD.json`
  - Wiki 페이지: `~/.cache/ai_trader/wiki/weekly_post_exit_YYYY-WNN.md` → 다음 weekly rebalance 시 LLM 컨텍스트로 자동 흡수
  - 텔레그램: Top 5 놓침/회피 + 전략별 평균 + LLM 인사이트
- **수동 실행**: `python -c "..."` 형태로는 broker 인스턴스 충돌 위험 있음 — 봇 외부에서는 mock broker 사용 권장.

## DB 좀비 포지션 진단/정리

### 증상
점수 90+ 매수 시그널이 "전략 예산 소진"으로 차단. 한도 산정에 의문.

### 진단 (2026-04-28 사고 기준)
```bash
# 1. 봇 인식 vs DB 보유 비교
PGPASSWORD=$DB_PW psql -U postgres -h localhost -d ai_db -c "
  SELECT symbol, name, entry_strategy,
         entry_quantity * entry_price AS cost
  FROM trades WHERE market='KR' AND exit_time IS NULL
  ORDER BY entry_strategy, cost DESC;"

# 2. 실제 KIS 보유 확인
curl -s http://localhost:8080/api/positions | python3 -m json.tool

# 3. 동일 종목이 DB OPEN인데 KIS에는 없으면 → 좀비
```

### 정리 SQL (반드시 `sync_reconcile` 사용)
```sql
UPDATE trades
SET exit_time='YYYY-MM-DD HH:MM:SS',  -- 실제 청산 추정 시각
    exit_quantity=entry_quantity,
    exit_price=entry_price,           -- pnl 0으로 강제 (회계 왜곡 인정)
    pnl=0, pnl_pct=0,
    exit_type='sync_reconcile',       -- ⚠️ 'cleanup' 금지! is_sync 필터 미인식
    exit_reason='좀비 정리 (사유 명기)'
WHERE symbol=? AND exit_time IS NULL;
```

**중요**: `exit_type='cleanup'`은 `trade_journal._sync_exit_types` 에 등록되지 않아 진화/리뷰 평가에서 패배로 잘못 집계됨. 반드시 `sync_reconcile` 사용.

### 사후 조치
1. DB 백업 확보: `pg_dump -t trades -t trade_events ai_db | gzip > ~/backups/...`
2. 봇 재시작 → 메타 복원 검증 (보유 종목 수 일치 확인)
3. `evolved_overrides.yml`의 strategy_allocation 한도 영향 재계산

## 트러블슈팅

### 봇 미응답
```bash
systemctl status qwq-ai-trader
journalctl -u qwq-ai-trader -n 50 --no-pager
```

### 자동 보안 업데이트가 봇을 재시작하지 않게 (2026-09-30~)

우분투 `unattended-upgrade` 뒤 `needrestart` 가 업데이트된 라이브러리를 쓰는 서비스를 자동 재시작한다(09-30 06:13 봇 2회 재시작).
`/etc/needrestart/conf.d/qwq-ai-trader.conf`(저장소 사본 `scripts/service/needrestart-qwq-ai-trader.conf`)로 봇을 제외했다.
라이브러리 업데이트는 다음 `local_deploy.sh` 재시작 때 반영된다. 재설치: `sudo install -m 644 scripts/service/needrestart-qwq-ai-trader.conf /etc/needrestart/conf.d/qwq-ai-trader.conf`,
확인: `sudo needrestart -r l -v 2>&1 | grep qwq-ai-trader.conf`(eval 줄이 보이면 로드됨). 커널 업데이트 재부팅은 별도 사용자 결정.

**재현 스크립트는 운영 캐시에 쓴다**: pytest 밖에서 `check_fills` 등 체결 경로를 합성 주문으로 부르면 격리 가드가 없어
`~/.cache/ai_trader/tca.jsonl` 같은 운영 파일에 기록된다(09-21 재현 스크립트 2행 → 09-30 제거). 재현은 `HOME` 을 임시 폴더로 바꿔 돌린다.

### 싱글톤 락 충돌

증상: `flock 획득 실패 — 다른 프로세스가 이미 락을 보유 중` 로 봇 기동이 exit 1 을 반복한다.

기동은 **아무 프로세스도 죽이지 않는다** (2026-09-29~, 23:28 배포 main `bb03aa3`). 예전에는 PID 파일의 프로세스를 SIGTERM→SIGKILL 해서
운영 봇이 도는 중에 `run_trader.py --dry-run` 을 띄우면 운영 봇이 죽었다. 이제 그 dry-run 은 위 증상으로 exit 1 한다 —
봇이 떠 있는 동안 dry-run 은 돌리지 않는다(같은 락·같은 appkey).
systemd 밖에서 띄운 봇(`nohup` — 금지)이 남아 있으면 systemd 봇은 exit 1 재시도만 하고 8080 은 밖의 봇이 응답한다 — 배포 헬스체크가 속을 수 있으니 `fuser -v` 의 PID 가 `systemctl show -p MainPID qwq-ai-trader` 와 같은지 본다.

```bash
fuser -v ~/.cache/ai_trader/unified_trader.lock    # 락을 쥔 프로세스 확인
```

- 주문 CLI(`liquidate_all.py`·`sell_specific.py`)면 **끝나기를 기다린다**. 끝나면 systemd 재시도로 봇이 올라온다.
- 이전 봇 프로세스가 남아 있으면 그 프로세스를 정리한 뒤 `systemctl start`.
- **락 파일(`*.lock`)은 지우지 않는다** (2026-09-29). 쥔 채 지우면 다음 봇이 새 파일로 락을 잡아 봇·CLI 가 동시에 돈다
  (같은 glob 이 `order_unknown.json.lock` 도 지운다). 락 파일은 남아도 무해하다 — 다음 기동이 그대로 쓴다.
- PID 파일(`~/.cache/ai_trader/unified_trader.pid`) 정리는 봇과 주문 CLI 가 **모두 없을 때만** 한다.

### WebSocket 중복 프로세스
- "ALREADY IN USE appkey" → `pkill -9 -f "run_trader.py"` 후 단일 재시작

### 포트폴리오 동기화 이슈 (유령 포지션)
- KIS API 응답 지연(수 분) → 유령 포지션 발생 가능
- 청산 실패 시 `broker.get_positions()`로 실제 보유 확인 후 정리
- 동기화 주기: KR 08:00~15:40(거래일)·NXT 세션 30초 / 장외 CLOSED·휴장일 300초(전환 직후 1회는 30초, 2026-09-15), US 30초
- 2026-09-15 교차 리뷰 후속(PR #58): 거래일 08:00 이전 장외 수면은 **08:00까지 남은 초로 제한**한다(07:59→60초, 07:59:59→1초). 수면 직전 실제 시각 기준이며 300초 대기가 프리장 주문 시작을 넘지 않는다. 정상 장중 30초·휴장일 300초 정책은 유지한다. 사용자 배포 승인은 받았으며 실제 반영 상태는 `docs/reviews/codex-remediation-2026-09-15.md`를 확인한다. Claude 최종 독립 리뷰와 배포 승인은 별개다.
- 재시도 조건은 두 갈래로 분리 (2026-09-14 리뷰 F3) — 둘 다 잔고 `stock_value > 0`일 때만:
  - **전체 빈 응답**(봇 보유 ≥1건인데 KIS 포지션 0건): 매도 pending 여부와 **무관하게** 5초 후 1회 재조회.
    재조회도 0건이면 `[동기화] 재시도에도 KIS 포지션 0건 → API 오류로 간주` + `set_sync_status(False)`, 포지션·익절 단계·현금 전부 보존.
    pending 30분 초과·좀비 후보 마킹은 이 방어를 우회하지 못한다 (기존엔 보유 전부가 매도 pending이면 재조회 없이 유령 루프로 가서 31분 pending을 삭제했음).
  - **부분 누락**(봇 보유 중 일부만 응답에서 빠짐, 매도 pending 종목은 정상 누락이라 제외): 5초 후 1회 재시도 → 재시도에도 없으면 유령 정리 (2026-09-13)
  - `stock_value == 0`인 진짜 빈 계좌(수동 전량 매도 등)는 재시도 없이 유령 정리로 진행 (2026-09-03)
- **exit_exempt 종목**은 재시도 포함 **3주기(≈90초) 연속 누락**일 때만 제거 — 로그 `KIS 응답 누락 n/3회 — exit_exempt 종목이라 유령 제거 보류`가 3회 이어지면 실제 부재(수동 매도)로 본 것
- 잔고 조회 실패 시 포지션 조회 없이 종료(원장 TR 절약)
- **ExitManager 등록 재시도 대기열** `_pending_exit_registrations` (fill_check 주기 2/15초): sync 등록 예외·BUY 체결 등록 예외·체결 후 포지션 미생성(1초 대기 초과) 세 경로가 넣고,
  다음 주기부터 재시도한다(같은 주기엔 재시도하지 않음 — 방금 넣은 미생성 포지션을 '삭제됨'으로 즉시 버리던 결함 수정, 2026-09-14).
  성공한 등록만 대기열에서 빠지고, 실패 중에는 유지되며, 포지션이 사라진 종목만 정리. 등록 파라미터는 최초·재시도 모두
  `KRScheduler._resolve_registration_params(strategy)` 한 곳에서 조회(우선순위 `strategy → _sync → {}`, 리뷰 F6 — 재시도가 `_sync` 폴백을 잃고 빈 설정으로 등록하던 결함 수정).
  로그 `ExitManager 등록 실패 → 재시도 대기열` 뒤에 `재시도 등록 성공`이 안 따라오면 해당 종목은 손절 부재 — `exit_manager._states`를 확인한다.

### 매수 미실행 체크리스트
1. 가용 현금 확인 (`get_available_cash()` / `curl -s localhost:8080/api/portfolio` → `cash_ratio`)
   — exit_exempt 수동 풀매수 종목이 있으면 여기서 끝 (2026-07~ 펩트론 사례: 현금 0.4%)
2. 일일 손실 한도 (-5% KR, -3% US)
3. 포지션 수 한도 (8 KR, 10 US)
4. 일일 거래 횟수 (10회 KR)
5. ATR=0 차단 여부 (로그에서 `ATR 누락/0 차단` 검색)
6. 크로스검증 차단 (`[크로스검증] 차단` 검색)
7. LLM 거부 (`LLM 이중검증 거부` 검색)

### RLAY 유형 매도 반복 실패
- `[US 매도 주문] {symbol} 수량 보정` 로그 확인
- 3회 연속 실패 시 자동 동기화
- 지속 시: 포트폴리오 수동 확인 → ExitManager stage 리셋

### 알려진 이슈
- **루프 정체(살아 있지만 일을 못 하는 루프) 탐지 — 하트비트** (2026-09-13~, 2026-09-14 리뷰 F5 후속으로
  성공/실패/유휴 구분): `_supervised`는 죽은 루프만 재기동하므로 HTTP 500 재시도 폭풍(14일 방치)·수확 shadow
  2일 무동작·daily_bias 정체 같은 "조용한 열화"는 못 봤다. 09-13 최초 버전은 **조회 전에 beat 하거나
  예외를 삼킨 뒤 beat 하는 경로**가 있어(DART 공시조회 전 beat, REST 전량 실패에도 beat, 진화 스케줄러
  evolve() 예외 삼킴 후 beat) 40분간 5회 전부 실패해도 정체로 안 잡히는 결함이 있었다(F5) — 이번 버전은
  각 루프가 실제로 **완수(success)**했을 때만 정체 판정 기준을 갱신하고, 실패(failure)는 기준을 갱신하지
  않아 나이가 계속 쌓이며, 할 일이 없는 정상 상황은 유휴(idle, 사유 포함)로 별도 구분한다.
  - 장중 루프 6개(체결확인·동기화·스크리닝·REST시세·시장추세·공시경보)와 일 1회 잡 3개(수확
    shadow·변동성타게팅·진화)가 대상. 각 반복은 `src/utils/loop_heartbeat.record_attempt(name)`으로 시작해
    `record_success(name)`(완수)/`record_failure(name, reason)`(실패)/`record_idle(name, reason)`(할 일 없음,
    예: 장외 세션·보유 종목 0건·WS 전량 커버) 중 하나로 끝난다. `beat(name)`은 `record_success`의 별칭으로 호환 유지.
  - REST 분류: 조회 대상(보유 종목)이 있는데 성공 0건이면 실패, 대상 0건 또는 WS 전량 커버면 유휴.
    DART 분류: 보유 종목 전부 조회 실패면 실패, 일부만 실패면 성공이되 `note`에 degraded 표시(실패 종목 수),
    보유 0종목이면 유휴. 진화 스케줄러: `evolve()`가 waiting/keep/applied/rollback 등 정상 반환이면 성공,
    예외면 실패(예외를 삼킨 직후 무조건 beat 하던 경로 제거).
  - 설정으로 꺼진 기능(`VOL_TARGETING=0`, `DART_API_KEY` 미설정)은 `set_enabled(name, False, reason)`으로
    표시해 정체 경보에서 제외한다. **초기화 실패는 disabled로 위장하지 않는다** — 예를 들어 DART corp_code
    맵 로드 실패는 enabled=True인 채로 beat가 영영 안 찍혀 정체로 드러난다.
  - `kr_heartbeat_monitor`가 60초마다 `check()`로 판정한다: 장중 루프는 거래일 정규장(09:00~15:20)에만
    주기×3(최소 120초, 09:00 기산). 일 1회 잡은 **해당 거래일 예정시각(수확 08:40·변동성 08:30·진화
    20:30, `loop_heartbeat.DAILY_SCHEDULE`이 단일 출처 — 진화는 `config.kr.scheduler.evolution_time`으로
    기동 시 동기화) + 60분(`DAILY_GRACE_MINUTES`) grace** 이후에도 그날 예정시각 이후 성공/유휴가 없으면
    정체다(기존 "직전 거래일 자정 이후" 기준은 예정시각 전에도 오탐하고, 실패를 24시간 넘게 늦게 잡았다).
    즉 일일 잡의 정체 경보 창은 **당일 예정시각+60분 ~ 자정**이다 — 자정이 지나면 `sched`가 다음 거래일
    예정시각으로 다시 계산되어 grace가 재시작되므로, 자정 이후에는(다음 날 예정시각+60분 전까지) 전날
    미완료 건에 대한 정체 경보가 새로 뜨지 않는다(리뷰 advisory (g)).
    주말·공휴일은 점검 자체를 하지 않는다(휴장일 진입 시 즉시 반환). 재시작 시 각 스케줄러가 자신의
    상태 파일(harvest `last_run.json`, vol_targeting `vol_targeting.json`, 진화 `evolution_state.json`)에서
    "오늘 이미 완료"를 읽으면 `record_success(..., note="재시작 전 완료 복원")`으로 즉시 복원한다.
  - 정체 시 `[하트비트] <루프> N초 정체` WARNING + 루프별 시간당 1회 텔레그램, **자동 재기동은 없음**
    (원인 확인이 먼저: 해당 루프의 오류 로그·KIS 거절을 본다).
  - 확인: `curl -s localhost:8080/api/health | jq '.loops, .stale_loops, .loop_status'`
    (`loop_status`는 `enabled`/`idle_reason`/`last_attempt`/`last_success`/`consecutive_failures`/`next_due`
    + 실패 사유(`failure_reason`)·degraded 메모(`note`)) 또는 `ops_check.sh`의 하트비트 3줄(정체/실패 누적/
    degraded·비활성). 주기를 바꾸면 `loop_heartbeat.PERIODS`도 함께 갱신. 재시작 직후 기산점(beat 미기록 루프)은
    프로세스 시작 시각.
- **pykrx 간헐적 실패**: `Stock master: pykrx failed` → FDR → 72h 캐시 폴백 자동 전환
- **FDR `StockListing("KRX")` 404** (2026-09-09~, 업스트림 GitHub 캐시 소실, 0.9.202도 동일):
  수확 shadow 유니버스는 `harvest_shadow/universe.json` 캐시로 폴백(부트스트랩은 DB
  `kr_stock_master` 시총 1,000~50,000억). `[수확shadow] 유니버스 조회 실패 → 캐시 … 사용` 경고가
  정상 경로. data_collector/stock_master의 FDR 폴백도 같은 영향 — DB 경로가 살아 있어 무해
- **KIS HTTP 500 반복** (`[API] HTTP 500 <tr_id> EGW00201 …`): 원장 TR 초당 1건 초과.
  야간에도 30초 주기로 반복되면 같은 원장 TR 연속 호출 코드가 원인 — 경고의 `tr_id`로
  호출 주체를 추적한다 (EGW00201 은 게이트웨이 20/s 한도. 원장 EGW00215 잔존은 아래 '원장 초과' 항목 참조 — 2026-09-03 조치는 '해결'이 아니라 간격 조정)
- **원장 초과(EGW00215)는 장중 내내 발생** (2026-09-10 정정 — 9/8의 "개장 직후만" 결론은 저녁·주말만 확인한
  오판): 9/3~9/10 매일 09:00~15:30 시간당 70~140건, 장외 0건, **전부 잔고조회 `TTTC8434R`**(체결 8001R·
  매수가능 8908R은 거의 거절 없음). 동기화가 30초마다 8434R을 잔고→포지션 두 번 호출하고 두 번째가 ~50%
  거절되는 구조라 inquire-balance만 ~2초 간격을 요구한다는 가설 → `kis_rate_limit.LEDGER_TR_INTERVALS`
  로 8434R 2.1초(9/10 배포) → 9/11 09~12시 236→171건(−28%, 09시는 불변)으로 부분 확인. 이어서 잔고 응답
  `output1` 5초 스냅샷을 `get_positions`가 재사용해 동기화 사이클당 8434R **2→1회**(9/11). 영향은 재시도
  1~2초·간헐 동기화 스킵. `ops_check.sh`로 시간대 분포를 볼 때 **장중 구간**을 포함할 것.
- **EGW00133 연속 (토큰 재발급 1분 제한)**: 다른 컴포넌트가 토큰을 회전한 직후 브로커가
  EGW00123을 받고 무효화하던 락아웃 — 2026-09-03 회전 토큰 채택으로 해결. 재발 시
  `journalctl | grep -c EGW00133`로 빈도 확인, `[토큰] 매니저 토큰이 이미 회전됨` 로그가 정상 경로
- **주문 POST 실패 후 포지션 불일치**: 주문 접수/정정은 재전송하지 않으므로(중복 주문 방지)
  응답 유실 시 봇은 실패로 보고 KIS에는 체결이 있을 수 있다 → 30초 동기화의 `sync_detected`가
  정합하며, 그 전까지 대시보드 포지션이 KIS와 잠시 다를 수 있음 (정상)
- **과거 MCP 모듈 부재 경고**: 2026-09-15 MCP 런타임·부팅 연결·미검증 보조 조회를 제거했다.
  `mcp`/`pykrx-mcp` 추가 설치나 Naver MCP 서버 실행은 필요하지 않다. 기존 KIS 수급·일반 pykrx·
  네이버 뉴스·DART는 유지한다. 종목 검증의 수급/공매도/검색 버즈는 계속 미획득·무가산이며,
  과거의 "기능 영향 없음"은 전체 자료가 정상 확보됐다는 뜻이 아니다.
  새 PID에서 같은 경고가 나오면 패키지를 설치하기 전에 실제 배포 SHA·실행 경로를 확인한다.
  대시보드/자가수정기의 과거 로그 분류 패턴은 이력 호환을 위해 유지한다(서버 호출 코드가 아님).
  검증·운영 상태는 `docs/reviews/mcp-retirement-2026-09-15.md` 참고.
- **운영 서버 RAM(3.8GB)은 Claude 플러그인 데몬과 공유됨**: 2026-09-10 `claude-mem` bun 워커가 RSS 1.3GB로
  스왑 2GB를 전부 채워 가용 118MB까지 떨어졌음(봇 460MB의 3배) → 플러그인 비활성화·데몬 종료로 가용 1.5GB 회복.
  상주 데몬을 두는 플러그인(메모리 DB, 브라우저 등)은 이 서버에 설치하지 말 것. 점검: `free -m`, `ps --sort=-rss`
- **Yahoo Finance 지연**: KOSPI 데이터 2~3일 지연 → KIS 실시간 보충

### 거래 로그 누락 감지 (대시보드 vs KIS API 대조)

대시보드의 `/trades` 거래 이벤트 개수가 실제보다 적다면 다음 스크립트로 KIS API 체결내역과 대조:

```bash
source venv/bin/activate && python3 << 'EOF'
import asyncio
from datetime import date
from src.utils.config import load_dotenv
from src.utils.token_manager import get_token_manager
from src.execution.broker.kis_kr import KISBroker, KISConfig

async def main():
    load_dotenv()
    broker = KISBroker(KISConfig.from_env(), get_token_manager())
    await broker.connect()
    fills = await broker.get_all_fills_for_date(date.today())
    print(f"KIS API 오늘 KR 체결: {len(fills)}건")
    for f in fills:
        side = '매수' if f['sll_buy_dvsn_cd'] == '02' else '매도'
        print(f"  {f['ord_tmd']:<8} {side} {f['symbol']} {f['name']:<14} {f['tot_ccld_qty']}주 @ {f['avg_prvs']:,.0f}")
    await broker.disconnect()
asyncio.run(main())
EOF
```

DB 측 카운트:
```bash
PGPASSWORD=... psql -U postgres -d ai_db -c \
  "SELECT symbol, event_type, SUM(quantity) qty, COUNT(*) cnt FROM trade_events \
   WHERE event_time::date=CURRENT_DATE AND symbol ~ '^[0-9]{6}\$' \
   GROUP BY symbol, event_type ORDER BY symbol;"
```

**불일치 원인 체크리스트**:
1. `pos.trade_id` 복원 누락 (`_restore_position_metadata` 로그에서 `trade_id=N개` 확인)
2. `TradeStorage.record_entry()` TypeError (`BUY journal 기록 실패` 로그 grep)
3. `DB 직접 기록 실패: 오픈 포지션 없음` (부분매도 로직 문제)
4. `sync_from_kis`에서 `매도 복구 대상 trade 없음` (cross-day partial 쿼리 누락)


## 대기 시그널이 실행되지 않을 때 (배치)

`pending_signals.json`은 `execute_pending_signals()` 실행 후 **스킵 사유별로 선별 유지**된다
(2026-08-03~). 파일이 비어 있다고 곧바로 이상은 아니다.

```bash
# 남아 있는 대기 시그널과 이월 횟수 확인
python3 -c "import json,pathlib; \
  d=json.loads(pathlib.Path.home().joinpath('.cache/ai_trader/pending_signals.json').read_text()); \
  [print(s['symbol'], s['strategy'], 'retry=', s.get('retry_count',0), s.get('entry_mode')) for s in d]"

# 이월 사유 집계
journalctl -u qwq-ai-trader --since today | grep "다음 윈도우 이월"
```

- `retry_count`가 8(`MAX_CARRY_RETRIES`)에 닿으면 폐기되며 `이월 상한 도달` 경고가 남는다.
- 갭다운·이미 보유·만료·SEPA 14:30+ 로 스킵된 건은 **의도적으로 이월하지 않는다**.
  분류 근거는 `docs/strategies/kr-strategies.md`의 이월 정책 표 참조.
- 13:50 자본활용률 체크는 `현금 비중 > 25%`일 때만 추가 진입을 시도한다.
  현금이 적으면 이월분이 있어도 실행되지 않는다.


## 10월16일 독립 장전 점검/판독

[실행 정본](premarket-followthrough-2026-10-16.md)의 별도 시스템 단발 타이머는 기존 거래 봇/수집 타이머와 별개다. 코드·manifest 지문 검사 뒤 개인 결과를 기록하며 주문/재시작/새 유료 호출/자동 복구를 하지 않는다. 실패 영수증을 삭제해 재시도하지 말고 원인과 새 실행 계획을 먼저 기록한다.


### 2026-10-17 — 고정 관측 전 사용자 승인 배포

고정 관측 예약이 있는 상태에서 승인된 운영 배포를 진행할 때는 타이머를 방치하지 않는다. [월요일 v3 교체 절차](selection-capture-2026-10-19.md#10월17일-대시보드-배포와-v3-교체)처럼 이전 예약의 미소비·원본·백업을 확인/보존하고 정지한 뒤, 검증된 고정 SHA를 배포하고 새 profile/epoch와 실제 소스/설정/PID로 별도 입력을 만든다. 새 입력의 독립 검토와 설치 사후 검사까지 끝나야 관측 준비 완료다. 과거 once 재사용·manifest 덮어쓰기·타이머만 다시 켜기는 하지 않는다. 후속 문서만을 위해 재배포하지 않는다.


## KIS 조회량과 Toss 보고의 읽기 전용 판독 (2026-10-24)

[설계·설치·실측 상태](../superpowers/plans/2026-10-24-live-readout.md)를 따른다.
고정된 별도 소스에서 실행하므로 이 도구만의 변경에는 봇 배포/재시작이 필요하지 않다.

```bash
python scripts/ops/kis_health_delta.py snapshot --output <비공개_절대경로_before.json>
python scripts/ops/kis_health_delta.py snapshot --output <비공개_절대경로_after.json>
python scripts/ops/kis_health_delta.py diff --before <before.json> --after <after.json>
python scripts/review_toss_observation.py --ledger <observations.jsonl> --plan-hash <plan_sha256> --max-bytes 8388608 --report-cohort <morning_recs_YYYY-MM-DD.json> --slot-id YYYY-MM-DDT16:00:00+09:00
```

KIS snapshot은 `/usr/bin/systemctl`과 `/usr/bin/lsof`가 필요하며,8080 listener가 봇 MainPID와
일치해야 한다. 실행 전후 소유자를 확인할 수 없으면 기록을 거부한다.
KIS 출력 디렉터리는 실행 계정 소유0700으로 미리 만들며 파일은0600/O_EXCL로 생성한다.
전후 실행 식별자가 다르거나 누적 계수가 감소하면 차분을 사용하지 않는다. broker/direct는
별도 집계이며 analysis 공급자 호출을 HTTP 페이지 수로 해석하지 않는다. event-loop 교체를
증명하는 epoch는 기존 health에 없어 그 한계를 결과와 함께 읽는다.

Toss 판독은 기존 전체 원장의 해시/스키마 검증 후 정확한 아침 대상의 terminal만 선택한다.
파일 부재는0건 성공이 아니다. 관측 가격은 시장 기준/관찰·수신 시각을 그대로 유지하며
수익률·체결 가능성·실제 Telegram 표시/수신으로 승격하지 않는다.

Toss의 `successful_attempts`는 원장의 terminal reason=`success` 건수다. 보고용 조회는
KIS 비교가격이 없어 `excluded`일 수 있으므로 이것만으로 가격 공급 실패를 판정하지 않는다.
종목별 `quote.status`·원시각·가격과 실제 수신 본문의 사용 출처를 따로 읽는다.

## 22시 LLM 비교 보고 — O01 보고 전용 전환

> 아래5파일·단독 Telegram은 기존 O01 설치 계약이다. R02 저장 모드 전환에는 다음 **R02 7파일 계약**을 적용한다. 현재 운영 설치를 바꿨다는 뜻은 아니다.

정본은 [실행 원장 O01](execution-roadmap.md#o01)이다.
`llm_migration_monitor.py`는 과거 shadow 자료·상태를 읽고 요약하며 모델/설정/상태 저장과
봇 재시작 기능을 제거했다. 과거 phase는 현재 모델을 뜻하지 않고 응답 키 일치는 투자 성능이 아니다.
`--dry-run`은 Telegram 자격을 읽거나 발송하지 않으며 `--state-file`·`--log-dir`로 합성 경로를 지정한다.
고정 wrapper는 실행 시각과 `llm_report_exit`를 비공개 로그에 남긴다.
알림 설정은 CLI 실행 때만 `--env-file`의 Telegram 토큰/채팅 키4종을 기존 환경 우선으로 읽는다.
발송 실패는 exit1, 렌더링/발송 성공은 exit0이며 자료 불충족은 본문에 남긴다.

운영 적용은 봇 배포와 분리한다. 검증된 커밋에서 monitor·analyze_shadow·TelegramNotifier와 빈 package
init2개(총5파일)를 고정 디렉터리에 복사하고 파일 목록/sha256을 검사한다. source는0444/디렉터리0555,
상위 비공개 디렉터리는0700, 실행 wrapper는0500이다. wrapper는 manifest 확인 후180초 제한·정리된 환경·
Python `-I -B`로 고정본을 실행하고 기존 운영 `.env` 경로를 명시한다. 운영 Python 패키지 환경은 공유하며
완전한 실행 환경 샌드박스로 주장하지 않는다. 새 모델/API 호출은 없고 Telegram만 기존 시각에 발송한다.

설치 전 원 cron을 비공개 백업하고22시 monitor가 정확히1개인지, 나머지9개와10/26 고정 소스/조건이
같은지 검사한다. 동시에 cron이 바뀌었으면 덮어쓰지 않는다. 동일 시각의 대상 한 줄만 교체하고 읽기 대조한다.
기존 상태 파일을 phase=completed 등으로 고치지 않는다. 설치기의 assert 가드가 유지되도록 `python3 -I -B`로 실행하며 `-O/-OO`는 쓰지 않는다. 실패 시 새22시 항목만 보류하고 원인을 고치며
자동 전환을 포함한 옛 명령으로 자동 복구하지 않는다. 봇 HEAD/PID·보호 설정·기존 상태·다른 예약 보존을
확인한 뒤 원장에 설치 근거를 남긴다. 합성 smoke는 --dry-run으로 수행하고 실제 발송 성공은 다음 자연 실행에서 확인한다. manifest 검사 등 선행 단계가 실패하면 종료 표식이 없을 수 있으므로 표식 부재를 성공으로 세지 않는다.

고정 별도 작업을 적용해도 본체 checkout은 관측을 위해 이전 SHA에 남는다. 다음 본체 배포 전에는 그 안의 옛 `scripts/llm_migration_monitor.py`를 수동 실행하지 않고 설치된 보고 전용 wrapper를 사용한다. 새 예약의 소스 제거/수동 cron 복원도 독립 검토 없이 옛 자동 전환으로 되돌리지 않는다.


<a id="r02-fixed-report-artifact"></a>
### R02: 22시 보고의 엔진 요약 입력 전환

고정 SHA에서 다음7파일을 같은 디렉터리 구조로 추출하고 **전체 목록과 각 sha256**을 manifest로 검증한다. 빈 init도 해당 SHA의 실제 파일을 쓴다.

- `scripts/llm_migration_monitor.py`
- `scripts/analyze_shadow.py`
- `src/__init__.py`
- `src/utils/__init__.py`
- `src/utils/telegram.py` (명시 수동 `--telegram` 호환)
- `src/analytics/__init__.py`
- `src/analytics/report_delivery.py`

새 wrapper는 이 manifest와 고정 SHA를 확인하고 기본 기록 모드로 실행한다. 운영 자격/`--env-file` 없이도 기록할 수 있다. Python/timeout/파일 권한·나머지 예약 불변 검사는 기존 계약대로 유지한다. 설치 전 합성 state/log 경로와 별도 `ReportStore` 경로를 주입한 **실제 기록 모드** smoke에서 `llm_migration` 행이 생기는지 확인한다. `--dry-run`만으로는 새 모듈 import/저장을 검증하지 못한다.

운영 인수에서는 cron과 봇의 실행 사용자·HOME이 같은 비공개 `~/.cache/ai_trader/report_delivery/reports.sqlite3`를 가리키는지 대조한다.22시 기록은 다음날21시 요약 대상이다. shadow 일일/주간 항목은 각각 `--telegram`→`--record`로 바꾸며 시각과 분석 범위는 유지한다. 두 CLI의 기본 모드는 서로 다르다(shadow=출력만, monitor=기록).

원 cron·고정 artifact·manifest를 비공개 백업한다. 기록 실패는 exit1/로그로 식별하고 다음날 자료 부재를 정상 가동으로 해석하지 않는다. 롤백 대상은 직전 **보고 전용 O01** artifact로 한정하고 오래된 모델 자동 전환 코드는 되살리지 않는다. SQLite 발송 영수증은 유지하며 롤백으로 다시 켜지는 단독 Telegram 발송량도 함께 확인한다.

10/27 사용자 배포 승인 후 고정`6d132809`의7파일 준비·실제 기록 모드 격리 검사를 완료했다. 활성화/실제 배포는 [장외 전환 영수증](execution-roadmap.md#r02-deploy-20261027)을 따른다. 기존 helper의 grant 시작영수증이 소비된 상태라면 봇 재시작이 남은 승인 슬롯을 끊을 수 있으므로 단발 배포 가드에서 중단한다. 신규 cron은 새 본체의 사후 확인 뒤에만 적용한다.

**10/27 16:25 운영 적용 완료:** 새7파일 고정본`~/.local/share/qwq-llm-report-only/20261027-6d132809/`의 wrapper와 shadow일일/주간`--record` 전환을 실제 cron에서 대조했다. 봇과 wrapper는ubuntu/HOME`/home/ubuntu`로 같은 비공개 보고DB를 사용한다. 코드`6d132809`·PID3552211 기동/사후 인수 근거는 [실행 원장](execution-roadmap.md#r02-live-20261027)을 따른다.22시 실제 기록과 다음날21시 포함은 자연 실행에서 별도로 확인한다.
