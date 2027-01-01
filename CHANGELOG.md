# QWQ AI Trader - Changelog

## 2026-12-30 — 펩트론 수집 API 1.1.0: 단계별 시각·롱폴링·묶음 조회 (운영 12/30 21:00:29 KST~ `4157c1a2` — 봇 변경·재시작 없음) ([문서](docs/integrations/peptron-watch-api.md))

사용자가 전달한 개선 요청(알림 지연 구간을 재고 줄이기)이다. 기존 필드·커서·알림 장부·`complete`·`trust`는 그대로이고 더하기만 했다.

- 항목에 `source_published_at`·`time_precision`·`api_visible_at`을 더했다. 원천이 날짜만 주면 `time_precision="date"`이고 시각을 추정해 채우지 않는다. `api_visible_at`은 처음 응답에 나갈 때 한 번 적는다(`items`에 열 추가 — 기존 DB는 처음 열 때 자동으로 열이 생기고, 그 전에 수집된 항목은 null로 남는다).
- `GET /v1/peptron/events?wait=<0~55>` 롱폴링. 새 항목이 생기면 0.5초 안에 응답하고 없으면 빈 목록이다. `complete`가 false면 기다리지 않는다. `wait`가 없으면 종전과 같다.
- `alert_hint.matched_rules`(후보를 정한 규칙 이름), `cluster.is_head`, 인자 `cluster=<묶음 ID>`. 묶음 자체(`cluster.id`·`role`)는 1.0.0부터 있었고 합치거나 지우지 않는다. 점수화는 하지 않았다.
- `market`의 현재가에 `trade_at`(KIS가 주지 않아 언제나 null)과 `is_prev_day`. 알림 장부의 `claimed_at`·`sent_at`은 1.0.0부터 있어 시험만 더했다.
- 운영 장부 판독: 시세 급변 알림 2건의 지연(21분 45초·24분)은 수집 뒤, 소비자가 알림을 만들기 전 구간이었다. 실시간 시세 스트림은 만들지 않고 조건만 조사했다(접속키가 계정에 하나라 봇과 충돌, 재배포 약관 미확인).
- 바뀌는 동작: 종전에 무시되던 `wait`·`cluster` 인자가 뜻을 가진다(`events` 밖의 `wait`는 400). 받는 쪽이 끊은 요청은 바로 취소한다(`handler_cancellation=True`).
- 독립 리뷰 1회(실제 응답 모델 `claude-opus-5-5`, 요청 effort high, 도구 차단): P0 없음, P1 2건·P2 10건. 반영 — 응답 시각 기록이 실패해도 목록은 200(시각은 싣지 않음), `minute`는 운영 자료로 확인한 출처만, 끊긴 롱폴링 취소, 기록 시작 시각 누락 방어, 규칙 이름과 명세의 일치 시험, 안내문 3곳. 기록만 — 되돌렸다 다시 올리면 그 사이 항목의 `api_visible_at`이 늦게 남는다, 동시 대기 수 상한 없음(소비자가 수십으로 늘면 다시 본다).
- 시험 `tests/test_peptron_watch.py` 37 → 43건. 운영 자료 사본으로 새 코드를 띄워 `wait=30` 두 경우를 쟀다(5.52초·30.00초). 운영 반영(사용자 승인): 12/30 21:00:29 KST `scripts/ops/peptron_watch/install.sh`로 `5f6764a9` → `4157c1a2`. 로컬·외부 주소의 명세가 1.1.0이고 출처 상태·기존 1,672행·알림 장부는 그대로다. 반영 뒤 새 항목 22건은 수집 18~47분 뒤(23:17:34)에 처음 나갔다. 외부 주소를 거친 롱폴링은 확인하지 못했다([체크포인트](docs/operations/monitoring-checkpoints.md)).

## 2026-12-26 — 펩트론(087010) 읽기 전용 수집 API 추가 (엔진과 별도 서비스, 봇 변경·재시작 없음) ([문서](docs/integrations/peptron-watch-api.md))

- `tools/peptron_watch/`: DART 공시·회사 게시판·IR·네이버 뉴스/블로그/카페·디시·블라인드·릴리·페링·ClinicalTrials.gov·KIS 시세·KRX 공매도 잔고를 모아 JSON으로 준다. 로그인·주문·글쓰기·매매 의견 기능은 없고, 엔진에서는 휴장일 판정 함수만 가져다 쓴다.
- 호출하는 에이전트용 설명은 `/v1/peptron/docs`(Swagger)와 `/v1/peptron/openapi.json`(OpenAPI 3.1)에 있다. 이 두 경로만 키 없이 열리고, 키·수신자 이름·내부 주소는 들어가지 않는다. 시험이 명세와 실제 응답을 필드 단위로 대조한다.
- KIS는 시세 조회 4종만 부르고 봇의 토큰 파일을 읽기만 한다(발급·갱신·재시도 없음, 1.2초 이상 간격).
- 읽을 수 없는 출처(KIND·클리앙·에펨코리아·네이버 종목토론방·구글 뉴스 RSS·브런치 유료·식약처)는 우회하지 않고 상태에 사유를 표시한다.
- 기술평가 계약과 기술이전 본계약은 태그와 묶음 모두 분리한다. 상대사나 진행 단계가 다른 계약도 묶지 않는다.
- 알림 장부는 보내기 직전 선점을 요구한다. 10분 넘게 결과가 없는 선점은 저절로 풀지 않고, 실제로 가지 않았음을 확인한 쪽만 넘겨받는다.
- `scripts/ops/peptron_watch/`: 고정 커밋을 `/opt/peptron-watch`에 풀어 systemd 서비스로 띄운다. 홈 폴더를 가리고 가상환경과 KIS 토큰 파일만 읽기 전용으로 연다. 메모리 상한 400MB, 서버 메모리가 모자라면 봇보다 먼저 종료된다.
- 독립 리뷰 2회(`claude-opus-5-5`, high)의 지적 22건을 모두 처리했다. 시험 `tests/test_peptron_watch.py` 37건.
- 서비스 시작: 12/26 15:53:48 KST(커밋 `047d6b7a`). 정상 18·접근불가 6·미설정 1, 알림 후보 0건, 재시작 뒤 자료 유지, 봇 프로세스 변화 없음. 16:16에 사용자가 외부 주소를 연결했고, 밖에서 `http://`로 온 요청은 키가 암호화되지 않으므로 403으로 거절한다.

## 2026-12-26 — 과제 재확인: KRX 지수 편입 자료 첫 수신, 12월 LLM 누계, 워크트리 정리 (문서만, 운영 변경 없음)

- 지수 편입 자료: 12/25 18:00 갱신에서 pykrx 지수·시가총액 조회가 보존 로그(11/27~) 안에서 처음 성공했다. KOSPI200 표시 0 → 199, KOSPI500 503 → 495, KOSDAQ150 149 → 150. `get_top_stocks`가 KOSPI200을 먼저 뽑으므로 12/28부터 배치 스캔 대상과 LLM 종목 힌트가 달라질 수 있다. 코드는 고치지 않았고 크기도 재지 않았다([체크포인트](docs/operations/monitoring-checkpoints.md)).
- V02 창 2: 12/24까지 11일·845종목-일(수익 미계산). 이어서 세고, 12/28 전후 비교는 판정을 바꾸지 않는 보조로만 둔다([V03 변경 기록](docs/research/v03-resume-criteria-2026-11-15.md)).
- LLM 비용: 12월 누계 80.20(월 상한 200의 40.1%), 월말 약 95 예상. 80% 문턱 확인을 닫는다([판독 10절](docs/reviews/llm-cost-7day-readout-2026-11-16.md)).
- 서버 정리: git 워크트리 224 → 3개, `origin/main`에 병합된 로컬 브랜치 484개 삭제. 미커밋 파일·작업 기록이 있던 59개는 `~/.local/state/qwq-task-audit/20261226/wt-archive/`에 압축 보관했고, 병합되지 않은 브랜치 177개와 원격 브랜치는 그대로다.

## 2026-12-17 — 9/14 이후 일봉 종가 변화가 엔진에 주는 영향 실측, V02 민감도 정정 (문서만, 운영 변경 없음) ([결과 5절](docs/research/krx-pit-sepa-results-2026-12-17.md))

- KIS 일봉 종가도 공식 종가가 아니라 애프터마켓을 포함한 종가를 따라간다(276쌍 중 공개 일치 201, 공식 일치 7).
- 갭 전략의 2~10% 갭 판정은 공식 기준 통과의 37%가 공개 기준에서 빠진다. SEPA 통과는 0.27%, MA5 이탈은 2.3%만 뒤집힌다. 매수 중지 중이라 현재 거래 영향은 없다.
- 정정: V02 창 1 민감도는 −0.62%p가 아니라 −0.72%p다(KRX 캐시 결손으로 종가 일부만 바꿔 계산했음). 판정은 미입증 그대로다.
- 결정: V02 창 2를 유지하려고 지금은 고치지 않는다. 매수 재개 전에 갭 전략의 전일 종가 정의를 정한다.

## 2026-12-17 — 상장폐지 종목을 넣은 7년 SEPA 재실행: 엣지 미입증 유지 (오프라인 연구, 운영 변경 없음) ([결과](docs/research/krx-pit-sepa-results-2026-12-17.md))

- 실엔진 미러 셀 1,041포지션 평균 초과 −0.28%(t −1.28), 6셀 모두 음수. MA200 아래 진입은 6셀 모두 양수라 가설로 유지하지만 t 2를 넘는 셀이 4개에서 2개로 줄었다. 생존 종목만 쓰면 포지션당 +0.02~+0.78%p 높게 나온다.
- `krx_pit_universe.py`: 거래정지 재개일의 보정을 주식수로 확정할 수 없으면 오류로 멈추고 공시 비율(`DISCLOSED` 16건)을 쓴다. 2026-09-14부터 대조는 시가로 한다. 모두 수익 계산 전의 수정이다.
- 확인한 사실: 9/14 KRX 애프터마켓 개장 뒤 공개 일봉의 종가가 공식 종가와 다르다. V02 창 1 판정은 공식 종가로 바꿔도 같다.

## 2026-12-16 — 종목마스터: 갱신 실패가 매매 가능 유니버스를 지우던 결함 수정 (운영 12/16 23:36:35 KST `430b058e`)

- 원인: FDR `KRX-MARCAP`의 시가총액 빈값 하나가 폴백 전체를 실패시키고(`cannot convert float NaN to integer`), 빈 편입 목록과 시가총액 0이 `kr_stock_master`를 덮어썼다. 12/3·12/4 갱신 뒤 KOSPI 편입이 502개에서 11개로 줄어 12/4·12/7 장중 후보가 거의 나오지 않았다.
- 수정(`src/data/storage/stock_master.py`): 빈값 행만 제외한다. 편입 목록이 정원의 90%에 못 미치거나 시가총액을 못 받은 종목은 DB의 기존 값을 유지한다. 빈값이 5%를 넘으면 그날 자료를 실패로 본다. 유니버스 정의와 정상일 결과는 같다.
- 기존 값을 3일 연속 쓰면 종목마스터 연속 실패 알림(기존 텔레그램 경로·문턱)이 나간다(`src/schedulers/kr_scheduler.py`).
- 확인: `tests/test_stock_master_refresh.py`, 임시 PostgreSQL에서 수정 전후 재현(유니버스 700 → 0 이던 것이 700 유지).
- 운영 확인(12/17 18:00 첫 갱신): KOSPI500 503·KOSDAQ150 148, 12/17 장중 후보 정상. 자료를 못 받은 날의 값 유지는 운영에서 아직 보지 못했다.

## 2026-12-16 — V02 창 1 5일 판독: 미입증 · G1 판정 불가 (문서만, 운영 변경 없음) ([결과 8절](docs/research/v02-candidate-ledger-2026-11-13.md))

- 같은 날 점수 상위 − 하위 3분위의 5일 수익 차이 −0.61%p(95% 구간 −2.09~+1.16, 15일·1,146종목-일). 점수가 후보를 고른다는 증거가 없다. V03 T2의 미충족 창 2개 중 첫 번째다.
- G1은 차단 60건·7일로 판정 불가. 창 2에서 시험할 가설은 "오후 첫 등장" 하나로 고정했다.
- 발견한 결함(위 항목에서 수정): 종목마스터 갱신이 시가총액 빈값 하나로 실패하면 빈 결과가 유니버스를 덮어쓴다. 12/4·12/7 장중 후보가 비었고, 판정에는 영향이 없다.

## 2026-12-16 — KRX 일봉으로 7년 SEPA 생존 편향을 재는 도구 (오프라인 연구 전용, 운영 변경 없음) ([사전 등록](docs/research/krx-pit-sepa-preregistration-2026-12-16.md))

- 용도 결정: KRX 일별매매정보는 7년 SEPA 백테스트의 종목 구성을 당시 상장 전 종목(지금은 상장폐지된 종목 포함)으로 바꾸는 데 쓴다. 엔진·후보 선정·V02/G1 판독에는 쓰지 않는다. 판정 규칙은 실자료를 받기 전에 고정했다.
- `scripts/research/krx_pit_universe.py`: 수집(`collect`) → 반기별 편입 목록 2벌과 수정주가(`prep`) → pykrx 캐시 대조 관문(`check` — 보정 사건일·5%p 이상 차이는 0건이어야 통과) → 판정(`verdict`). 셀 실행은 `long_window_excess.py cell --universe pit|pit_survivor`. 백테스터 파일은 고치지 않고 엔진 인스턴스의 입력만 바꾼다.
- 수정주가는 기준가(종가 − 대비)로 만든다. 거래정지 뒤 재개일은 KRX가 그날 시가를 기준가로 쓰므로, 상장주식수 변화로 보정 비율을 정하고 나머지는 실제 손익으로 남긴다.
- `krx_daily.py`: 대비·등락률 필드 추가(부호가 서로 다르면 중단), 캐시를 gzip으로 저장(7년치 약 2GB 추정을 줄이기 위함 — 기존 캐시 파일은 없었다).
- 실제 KRX 응답은 아직 0건이다(이용신청 12/15 접수, 승인 대기). 합성 시험과 가짜 자료로 전체 명령 순서만 확인했다.

## 2026-12-15 — V11 G1 판정 스크립트 (오프라인 연구 전용, 운영 변경 없음) ([사전 등록 4절](docs/research/v11-regime-g1-preregistration-2026-11-18.md))

- `scripts/research/g1_regime_readout.py`: 사전 등록 2절의 규칙(75점 이상 첫 G1 관측 스캔, 보정 전일 종가 × 스캔 등락률 진입가, D+5 순수익, 날짜 블록 부트스트랩)을 옮겼다. 창 종료일의 5거래일 뒤가 아니면 멈추고, 차단 표본이 모자라면 수익을 계산하지 않는다. 합성 시험 `tests/test_g1_regime_readout.py`.
- `candidate_ledger_readout.py`의 하루 원장 읽기를 공용 함수(`ledger_files`·`read_day`)로 뺐다. 실제 원장 21일·1,600행에서 출력이 전후 같다.
- 건수 점검(수익 미계산): V02 창 1은 12/9에 찼다(11/17~12/9). G1 차단 표본은 64건·7일로 기준(100건·8일)에 못 미쳐 창 1의 G1 결론은 '판정 불가'다 — 창 2를 더해 다시 본다.
- KRX Open API: 새 키로 바꿔 다시 확인했으나 401. 사유는 12/7의 `Unauthorized Key`에서 `Unauthorized API Call`로 바뀌었다(서비스별 이용신청 승인 여부 확인 필요).

## 2026-12-07 — KRX Open API 일별매매 로더 (오프라인 연구 전용, 운영 변경 없음) ([외부 API](docs/integrations/external-apis.md))

- `scripts/research/krx_daily.py`: 날짜를 주면 그날 상장돼 있던 유가증권·코스닥 전 종목(지금은 상장폐지된 종목 포함)의 일봉을 받는다. 날짜·시장별 응답 원문을 `~/.cache/ai_trader/krx_daily/`에 두고 캐시에 있는 날은 호출하지 않는다. 엔진 `src/`는 건드리지 않았고 후보 선정 경로와 무관하다(V02 창 1 유지).
- 목적: 7년 SEPA 재실행의 "현재 상장 종목만" 한계(생존 편향)를 잴 자료 원천. 측정 자체는 하지 않았다.
- 인증키는 저장소 밖 파일(`~/.config/qwq-ai-trader/krx_api_key`, 권한 600) 또는 환경변수 `KRX_API_KEY`. 코드·문서·커밋에 넣지 않는다.
- **실호출 미검증**: 12/7 세 서비스(유가증권·코스닥 일별매매, KOSPI 지수) 모두 `401 Unauthorized Key`. 사용자가 키 갱신을 신청한 상태라 새 키가 오면 다시 확인한다. 응답 필드명은 공개 구현과 대조했고 시험은 합성 응답 7건이다.
- 한계: 수정주가가 아니다(분할·감자·증자 미보정) — 수익률 계산 전에 상장주식수 변화로 걸러야 한다.

## 2026-11-18 — Fable 5.2 시장 보고 재판독 (읽기 전용, 운영 변경 없음) ([판독 9절](docs/reviews/llm-cost-7day-readout-2026-11-16.md))

- 5.2 자연 슬롯 시장 보고 `ready` 9/10(거절 `unsupported_latin` 1건, 이후 9건 연속 통과), 웹 보고 10/10. 신원 일치·`end_turn`·거절 감지 0.
- "절반 미만이면 최소 진단" 기준에 해당하지 않아 진단을 열지 않는다. 유지 결정(11/16)은 그대로.

## 2026-11-18 — 날짜가 박힌 시험 수정 (시험만, 제품 코드 무변경)

- `tests/test_kis_quote_metrics.py`의 일봉 페이지 시험이 `20261015`·`20261016`을 고정으로 써서, 조회 시작일(오늘 − 33일)이 그 날짜를 지난 11/18(UTC)부터 CI·배포 검증에서 실패했다. 오늘 기준 상대 날짜로 바꿨다.

## 2026-11-18 — V06 첫 거래일 판독 (읽기 전용, 운영 변경 없음) ([체크포인트](docs/operations/monitoring-checkpoints.md))

- 11/17 테마 탐지 21회·간격 30.1~30.2분·오류 0. 예산 원장 61건·3.48(11/16) → 21건·1.21, 하루 합계 7.13 → 4.45.
- 부수 효과: 만료 1시간 안의 탐지가 6회 → 2회라 유효 종목 감성이 08시 이후 24~46개 → 5~18개, 뉴스 호재 추가가 있던 스캔 비율 96/106 → 45/109(11/17)·87/107(11/18). 만료로 비워진 적은 없다. 조치 없음(V02 창 1은 이미 11/17부터).

## 2026-11-18 — V11 레짐 현황·G1 판정 사전 등록 (연구 문서, 운영 변경 없음) ([사전 등록](docs/research/v11-regime-g1-preregistration-2026-11-18.md))

- 레짐을 재는 곳 여섯 군데(배치·장중 어댑터·LLM 분류·급락 단계·변동성 타게팅·G1)의 기준·갱신·소비처를 코드 위치와 함께 정리.
- G1(가중 지수 −1% 전면 차단) 판정의 계산 규칙과 결론 표를 V02 원장 자료가 쌓이기 전에 고정. 판정은 V02 창 1 판독과 같은 날 한 번.
- 레짐 단일화는 구현하지 않는다(G1 판정·V02 국면별 판독이 먼저).

## 2026-11-17 — 운영 배포 `195481d0` (23:49:10 KST) ([원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- 실린 것: 청산 수정 `EXIT-CRASH-EFFECTIVE-TS`(PR #385), V10(PR #387 — 게이트 매핑·백테스터 예산 캡·CLI 기본 경로), V08 판독 스크립트. 설정 파일 변경 없음.
- 서버 직렬 전체 10,901 passed, 롤백 없음. 사후 점검 정상(KIS 오류 0, pending 없음, 보호 파일·cron·킬스위치 전후 동일). V02 창 1은 다시 세지 않는다(선정 정책 변경 없음).

## 2026-11-17 — 장기 창 SEPA 재실행: 예산 캡 수정 계산기 (연구, 운영 변경 없음) ([재실행 절](docs/research/long-window-sepa-vs-kodex200-2026-09.md))

- V10(PR #387)에서 고친 계산기 `2026-11-17.budget-single-count`로 7년 8셀을 9/30과 같은 입력으로 오프라인 재실행(시세·KIS·모델 호출 0). 산출물 `results/long_window_sepa_2026-11-rerun/`, 9/30 산출물·수치는 이력으로 보존.
- 수정 전 코드 대조 두 셀은 9/30 산출물과 체결 단위까지 같다 → 차이는 V10 수정의 효과.
- 유지된 결론: 포지션 단위 KODEX200 초과는 6셀 모두 0과 구분되지 않는다(평균 −0.61~+0.44%, t −0.68~+1.09), 계좌는 전 셀이 +387%에 진다(−8.9~+174.8%), 평균 노출 15~26%(변화 −1~+3%p).
- 달라진 것: MA200 아래 진입의 양(+)이 6셀 중 4셀에서 t 2.11~3.17(9/30 최대 1.56) — 다중 비교·소표본이라 가설로만 둔다. 계좌 수익은 체결 구성에 따라 셀마다 크게 달라졌다(실엔진 미러 셀 +31.3% → +1.5%).
- 위험 사이징 재검증(9/14)은 재실행하지 않았다.

## 2026-11-17 — V10 백테스터 정합: CLI 기본 경로를 유효 설정 미러로, `atr_dynamic` 기본값 제거 (운영 미배포) ([원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- `scripts/backtest_strategies.py`: CLI 전용 빌더 `build_config` 삭제 — CLI 도 게이트·A/B 러너와 같은 `build_backtest_config_from_effective` 를 쓴다(`cli_config`). 종전에는 옵션 없이 돌리면 `atr_dynamic`(당일 봉 ATR 로 당일 손절 판정 — 미래정보)·nominal·고정 슬롯·예산 캡 없음이었다. `--sizing` 은 미지정 시 유효 설정 값, `--entry-stop-mode` 기본 `live_policy`. 실행 첫 줄에 모사 전략·제외 전략·손절·사이징을 출력한다.
- `BacktestConfig.entry_stop_mode` 기본값 `atr_dynamic` → `live_policy`. builder 의 지원 범위 기록은 오버라이드 뒤 실제 모드를 따른다.
- `src/core/evolution/backtest_gate.py`: `exit_manager.max_stop_pct`·`min_stop_pct`·`atr_multiplier` 를 `PARAM_MAP` 에서 제외 — `live_policy` 기준군에서 효과가 없어 base==cand 가 성능 기각으로 기록되던 것을 미지원 보류로 분류(적용되지 않는 것은 같다).
- **전략 예산 캡 중복 차감 수정(리뷰에서 확인한 기존 결함, 9/14~):** `_strategy_budget_remaining` 이 같은 날 체결분을 보유와 `day_filled` 로 두 번 빼 같은 날 두 번째 주문부터 과소 체결·차단됐다. `day_filled` 삭제, 잔여 예산까지 채우는 주문은 매수 수수료를 포함해 예산 이내로 수량을 정한다(종전 식은 수수료만큼 초과 — `budget_quantity_cap`, Decimal 계산·경계 시험), 계산기 버전 `2026-11-17.budget-single-count`. 게이트 기준군·A/B 러너·장기 창 연구가 같은 경로였다 — 과거 결과 문서 2개에 주석만 달고 재실행하지 않았다.
- 최소 주문금액은 예산·위험·현금 상한으로 수량이 줄어든 뒤의 최종 금액으로 한 번 더 검사한다(리뷰 4차 — 종전에는 위험 모드의 위험 상한 뒤에만 다시 봐, 명목 사이징에서 최소 금액 미만 체결이 생길 수 있었다).
- 시험: `tests/test_backtest_point_in_time.py` 4건 추가·2건 수정, `tests/test_backtest_gate_config.py` 6건 추가·2건 수정(예산을 끝까지 쓰는지 하한, 수수료 포함 상한, 수량 경계, 최소 금액 미만 거부).
- 게이트 검증 대상을 V02 원장 기반으로 바꿀지는 V02 창 1 판독 때 결정(권고, 사용자 결정 대기). 갭·VCP는 백테스터 확장 대신 V02 관측.
- 매수 중지·거래 0이라 게이트가 호출되지 않아 운영 영향 없음. 배포는 다음 배포 때 함께.

## 2026-11-17 — V08 밸류코어 섀도우 판정 (연구, 운영 변경 없음) ([판정](docs/research/v08-value-core-shadow-verdict-2026-11-17.md))

- 설계 9절 기준의 계산 규약을 가격 조회 전에 사전 등록하고, 주간 이력 14주를 공개 일봉으로 판독했다(`scripts/research/value_core_shadow_readout.py`, 시험 25건, KIS·모델 호출 0).
- 평가 가능 7주·15픽: 주차 초과 평균 +5.13%(기준 2 충족), 하위 25% 총수익 −12.54%(기준 3 충족), 자본·주문 배선(기준 4) 미충족 → 승격 자격 충족, 섀도우 유지.
- 약점: 픽 15건 중 14건이 절대수익 음수, 지수가 오른 주는 1개(−15.33%), 초과의 지수 수익 회귀 기울기 −0.94, 첫 픽만 세면 +0.65%. 실배분 결정 전에 같은 규약으로 재판독한다.
- 재판독 추가 조건(사용자 채택 11/17): 지수가 오른 주차 3개 이상, 그 주차들의 초과 평균 −5% 이상. 평가 불가·미충족이면 섀도우 유지.

## 2026-11-16 — EXIT-CRASH-EFFECTIVE-TS: 장중 급락 중 ATR 연동 실효 트레일링 조임 누락 수정 (운영 미배포) ([원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- 재현(수정 전 3건 실패): 급락 중 신규 등록·급락 중 레짐 변경에서 실효 트레일링이 급락 TS(2.0%)가 아니라 6.0%로 남고, bear 레짐에서는 급락 해제 뒤에도 2.0%에 고정됐다. 급락 중 등록된 포지션은 고점 대비 −2.2%에서 매도 신호가 나오지 않았다.
- 수정(`src/strategies/exit_manager.py`): 두 경로에서 실효값도 급락 TS 이하로 제한(레짐 재적용 쪽은 영속화 추가), 강제 재적용(급락 해제)이면 원시 TS가 같아도 실효값을 다시 계산.
- 급락 단계 값·레짐 표·익절 목표·손절·코어 제외·판정 분기는 변경 없음. 시험 6건 추가(`tests/test_exit_manager_characterization.py`). 영향 조건: 1차 익절 전이고 수익이 +5% 이상이며 실효값이 급락 TS보다 넓은 비코어 포지션.
- 매수 중지·전략 포지션 0이라 운영 영향 없음. 배포는 사용자 승인 뒤.

## 2026-11-16 — V09 문서·원장 정리, V06 운영 인수 기록 (문서만) ([원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- `CLAUDE.md` 머리글(9/16~11/16 날짜별 문단 약 96,000자)을 현재 상태 요약으로 교체하고 원문은 `docs/operations/claude-md-header-history.md`로 옮겼다(내용 무수정, 216KB → 52KB). 앞으로 머리글에는 문단을 쌓지 않고 해당 줄을 고쳐 쓴다.
- `CLAUDE.md` 본문 사실 수정: 2·3차 익절 비율(병합 설정 40%/35%)·청산 값이 정해지는 순서와 전략별 트레일링 폭(sepa 3.0%·vcp 2.5%·gap 2.0%·core 12%, 비코어는 레짐 동기화 뒤 2.0~4.0%)·갭 배분(저장소 15%, 운영 5%)·모멘텀 비활성 표기·에이전트 수(정의 13개)·팩터 버킷 재판단 시점·LLM 월 상한 이관/자연 인수 상태·`TEAM_CONVICTION` 환경변수·섀도우 표(11/16 판독값). 코어홀딩 청산값은 런타임 고정값(10%/12%)이 문서와 일치하고 `default.yml`의 15%/8%는 쓰이지 않는 옛 값임을 확인.
- 실행 원장: §1.1을 10/30 동결 이력으로 표시하고 각 행의 현재 위치를 적었다. V06 운영 인수(`f8b3dcd5`, 11/16 22:19:06, 서버 10,860 passed·롤백 0)와 V02 창 1 재기산(첫날 11/17)을 기록.
- 체크포인트: 지금 확인할 수 있는 절(미체크 37건)만 남기고 107개 절(미체크 368건)을 `docs/operations/monitoring-checkpoints-archive-2026-11.md`로 원문 이동. 미체크 항목을 확인한 것처럼 체크하지 않았다.
- 별도 발견(미수정): 장중 급락 중 레짐 재적용·신규 등록 두 경로에서 ATR 연동 실효 트레일링이 급락 값으로 조여지지 않는다 — 원장 `EXIT-CRASH-EFFECTIVE-TS`, 매수 재개 전 처리.
- 소스·설정·운영 변경 0, 배포 대상 아님.

## 2026-11-16 — V06 테마 탐지 주기 10분→30분 (설정 1줄, 운영 미배포) ([원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- 사용자 결정(11/16): 테마 탐지 주기 30분, V12 계좌 기준선은 500만 원 이상 여유현금 입금 뒤 거래가 시작되는 시점, Fable 시장 보고는 당분간 유지.
- `config/default.yml` `kr.theme_detector.scan_interval_minutes` 10→30. 탐지 창(거래일 06:30~16:45)·모델·프롬프트·1시간 만료는 그대로.
- 만료 1시간을 상수 `THEME_STALE_TTL`로 뽑아 정리·감성 접근자 2곳이 함께 쓴다(동작 동일, 경계 시험 1개). 시험 1개 추가: 유효 설정의 주기 30분이 루프 대기 1,800초가 되고 만료보다 짧다(`tests/test_theme_detection_gate.py`).
- 기대 효과(추정): 하루 약 54건→약 20건, 원장 기준 약 3.1→약 1.1달러.
- 테마 탐지는 장중 스캔의 `theme_news` 원천이라 선정 정책 변경이다 — 운영 배포일부터 V02 창 1을 다시 센다(V03 O5). 운영 배포는 사용자 승인 대기.

## 2026-11-16 — 첫 거래일 판독: V02 후보 원장·심의 입력 A안·L01 Task 6 비용 7일 실측 (문서, 읽기 전용) ([비용 판독](docs/reviews/llm-cost-7day-readout-2026-11-16.md) · [원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- V02 후보 원장 첫날(12:42 KST): 스캔 51행·후보 1,138행 전부 점수 구성 부착, 점수·가격 결측 0, 경고·오류 0, 창 1은 종목-일 64·3분위 일수 1로 미충족.
- 심의 입력 A안 첫 심의(10:30·11:30): 자동매도 금지 보유 제외 로그 2/2, 원장 10행 전부 새 `analyst_version`, 재무 보고 `0|0.0`, 오류 0.
- L01 Task 6: 전 7일 10.67 → 후 7일 19.12 USD(추정), OpenAI는 Bull만 남아 거래일당 약 0.10, 테마 탐지는 건수는 줄고 Opus 이전으로 하루 3.46. 11월 전망 약 115(58%). Fable 시장 보고 `ready` 1/6.
- 사용자 확인: 콘솔 크레딧·OpenAI 청구 대조, Fable 시장 보고 유지 여부.
- 장 마감 추가 판독(15:36): V02 스캔 80행·후보 2,096행·종목-일 71/300, A안 4슬롯 20행 동일·오류 0, LLM 15:31까지 USD 5.60(월 누계 36.22), Fable 5.2 시장 보고 2/3·웹 3/3. 모니터링 체크포인트의 첫 주 확인 2항목을 닫았다.
- 16:40 장후 슬롯·콘솔 대조(20:07): 장후 시장·웹 보고 `ready`(Fable 5.2 누계 시장 3/4·웹 4/4), 11/16 원장 179건·USD 7.13. Anthropic 콘솔 11월 25.27은 원장 Anthropic 추정 26.27의 약 0.72배 + 원장 밖 약 6.3과 맞는다(원장은 입력을 캐시 쓰기 상한으로 잡아 약 30% 높게 적음). 문서만.
- OpenAI 콘솔 대조(저녁): 콘솔 11월 11.19 대 원장 11.23(UTC 11월)으로 일치, 11/12 이후 거래일당 0.07~0.10. 콘솔 대조 항목 종료. 문서만.
- 소스·설정·운영 변경 0, 새 모델·시세 호출 0, 배포 대상 아님.

## 2026-11-15 — V02-R 판독 스크립트: 판독 창 분리·진입 점수 집계 (오프라인, V03 후속) ([V03 8절](docs/research/v03-resume-criteria-2026-11-15.md) · [V02 7절](docs/research/v02-candidate-ledger-2026-11-13.md))

- 변경: `scripts/research/candidate_ledger_readout.py` — `obs --from`(창 시작일, 그 전 날짜 파일은 읽지 않음), `obs` 통계에 `window`(판독에 쓰이는 종목-일·3분위가 서는 날·최소 표본을 처음 넘긴 날 `end` — 수익 미계산), `report`에 `entry_score`(첫 스캔 75점 이상 후보의 β 조정·비용 차감 순초과, 60종목-일·10일 미달은 판정 불가)와 `window`. 요약 스키마 `v02r-2`.
- 검사: `tests/test_candidate_ledger_readout.py` 13건(창이 겹치지 않는지, 창 경계 건수가 점수만으로 세어지는지, 진입 점수 집계의 최소 표본·기준 점수·β).
- 왜: V03가 개방 조건 O3와 겹치지 않는 판독 창을 사전 등록했고, 수익을 계산하기 전에 스크립트에 넣어야 한다. 사용자 "병합되면 판독 스크립트 후속 ㄱㄱ"(11/15). 운영 원장은 아직 0행.
- 리뷰 1차 반영: 창이 처음 찬 날을 계산해 출력(나중에 한 번에 읽어도 창이 늘어나지 않게), `entry_score`는 두 보유 기간 모두 건수·사유와 함께 기록.
- 리뷰 2차 반영: `report`가 창이 찬 뒤의 관측이 섞인 입력을 거부한다, 사용 예시의 창 종료일과 판독 기준일을 분리.
- 커밋: `40d5f72c`(구현) · `1b78bea1`(리뷰 1차) · 리뷰 2차 반영 커밋(같은 PR).
- V02의 판정 기준(4절)·기존 출력은 그대로. 운영 소스·설정 변경 0, 배포 대상 아님.

## 2026-11-15 — V03 매수 재개 기준 사전 등록 (문서만) ([문서](docs/research/v03-resume-criteria-2026-11-15.md) · [원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- 추가: `docs/research/v03-resume-criteria-2026-11-15.md` — canary 개방 조건(O1~O6, V02 판독·첫 스캔 75점 이상 후보의 순초과·V04 완료), canary 규모·단계·중단 규칙(S1~S5)·최종 판정, 선정 경로 종료 기준(T1~T3), 개방 전 준비 항목(P1~P6, 지금 구현 0), 사용자 결정 D1~D3.
- 확인한 코드 사실: 사이징 분모·예비현금(체제별 5~15%)·일일 손실 한도가 수동 보유 포함 총자산 기준(`src/core/engine.py`) — 입금만으로는 소액 canary가 되지 않는다. 배분(sepa 40·vcp 10)은 장중·배치 경로가 공유해 배분으로는 경로를 가를 수 없다.
- 독립 리뷰(Codex) 2회차 P1 5·P2 1 수용: 개방 조건은 5일 판독 통과 + 20일 부호 확인, 창 경계 고정, 판정 통계 시차 20거래일·입증 최소 표본(60포지션·진입일 40일), 손실 한도는 평가손익 포함·매수 직전 확인, 실험 식별자와 진입 한도 강제를 준비 항목에 추가.
- 독립 리뷰(Codex) 1회차 P1 4·P2 1 수용: O3 집단 재정의, 경로 격리 방법, 확대 단계 삭제(자본 K 고정), 판정 통계(진입일 단위 가중 평균의 Newey-West t)·기간 규칙 고정, 예비현금 설명 정정.
- 왜: 평가 정본이 꼽은 '재개 기준 부재로 순환 대기'를 풀기 위해, V02 원장에 행이 생기기 전에 기준을 고정한다. 사용자 "V03 ㄱㄱ"(11/15).
- 독립 리뷰(Codex) 3회차 P1 4·P2 1 수용: −10%는 손실 상한이 아니라 신규 진입 중단선(잔여 계획 위험 포함), O3 최소 표본(60종목-일·10일), 판독 스크립트 창 분리 필요, 경로 종료의 차단 수단은 배분 0이 아니라 전역 매수 중지, 일일 손실 한도 설명 정정.
- 독립 리뷰(Codex) 7회차 P1 2 수용: 중단 규칙별 최종 상태(S3 기각·S4 일시 중지·S5 사용자 종료), 장부 사고 때 canary 매수 차단을 준비 항목 P6로. 지적이 지금 쓰이지 않는 canary 절에만 남아 8회차는 실행하지 않았고, 자본을 대기로 바꿔 준비 항목에 착수하기 전에 canary 절을 다시 리뷰한다.
- 독립 리뷰(Codex) 6회차 P1 2·P2 1 수용: V02 문서의 판독 후 분기를 V03 종료 기준으로 일원화(한 번의 미입증으로 종료하지 않음), 선정 정책 동일성은 운영 설정 파일의 해시·수정 시각 대조로 확인(창 1 시작 전 지문 11/15 22:12 기록), 원장 제목 갱신, 체크포인트 추가.
- 독립 리뷰(Codex) 5회차 P1 3·P2 1 수용: 선정 정책 동일성은 코드와 영속 설정을 함께 확인, 계획 위험 산식과 명목 상한(`min(K/5, 1%K ÷ 손절률)`) 고정, 통계 중단 규칙의 확인 시점, 임계값 표기 통일.
- 독립 리뷰(Codex) 4회차 P1 3 수용: 자료 결손으로 인한 판정 불가는 경로 종료 근거가 아님(창 경계는 판독에 쓰이는 관측 수 기준), 중단선에 미체결 매수의 계획 위험 포함, 통계 중단 규칙은 60포지션·진입일 40일부터.
- 사용자 결정(11/15): D1 기준 수용 · D2 당분간 (c) 자본 없이 관측만 · D3 −10%. (c)인 동안 canary 절은 쓰이지 않고 종료 기준만 작동한다.
- 운영·설정·매수 중지·현금·배분 변경 0, 소스 변경 0, 새 호출 0. 배포 대상 아님.

## 2026-11-14 — 팀 심의 입력 정직화 A안 (shadow 경로·운영 인수 11/15 00:08) ([진단 8절](docs/reviews/team-input-diagnosis-2026-11-14.md) · [팀 심의 문서](docs/agents/trading-team.md))

- 변경: `src/agents/analysts.py` — 검증기가 실제로 검증하지 못한 결과(`validated=False`)에는 통과 가산 +10·신뢰도 0.7을 주지 않는다(점수 0·신뢰도 0 → 집계·유효 근거 수에서 제외), 요약은 "공시 위험 신호 없음 — 수급·재무 자료 미연결", 수급 지표는 `None`. 공시 위험이 있으면 −30·0.8(종전 −20). 실제로 검증된 결과의 산식은 그대로. `ANALYST_INPUT_VERSION` 추가.
- 변경: `src/schedulers/kr_scheduler.py` `_run_team_deliberation_once` — 자동매도 금지 보유 종목은 재평가하지 않는다. `src/agents/team.py` — 새 규칙이 적용된 판정의 심의 원장 행에 `analyst_version`.
- 리뷰 1차 반영: DART 조회 실패는 "공시 자료 미획득"·`dart_risk_items=None`(위험 0건으로 적지 않음), 영향 재생은 저장된 가산분만 뺀다.
- 검사: `tests/test_team_input_honesty.py` 8건, `tests/test_t11_judgment.py` 단정 1줄, `tests/test_team_input_diag.py`(영향 근사 `honesty_replay`).
- 사이징 격리(리뷰 2차 반영): 새 규칙은 사이징 부스트가 꺼져 있을 때만 적용한다(`analysts.input_honesty_active()` = `TEAM_CONVICTION=0`) — 부스트가 켜진 환경(코드 기본값 포함)에서는 분석가가 종전 규칙 그대로라 달라진 판정이 신규 매수 사이징에 닿지 않는다. 부스트 스위치의 기본값은 바꾸지 않았다. 운영은 `.env`에 `TEAM_CONVICTION=0`이 있어 새 규칙이 적용된다.
- 영향(의도된 결과): 종합 점수 분포가 넓어지고, 기술·뉴스 보고가 실패한 종목은 유효 근거 1개로 신규 매수 판정이 보류된다. 과거 원장 근사(감쇠·토론 가감 미반영): 종합 ≥ +20인 행 183 → 236, 유효 근거 부족 0 → 62(822행 중).
- 왜: 진단에서 재무 보고 978행 전부가 자료 부족인데 87%가 +10·0.7로 집계·토론에 들어가고 미획득 수급이 `False`로 기록되는 것을 확인했다. 사용자 결정 "A ㄱㄱ"(11/14).
- 롤백: 이 커밋 되돌리기 + 재배포(설정 스위치 없음). 원장의 `analyst_version`으로 전후 표본을 가른다.
- **운영 인수(11/15 00:08:13 KST, 사용자 "병합 뒤 바로 배포 ㄱㄱ"):** `local_deploy.sh dc49dd83` 서버 10,856 passed(876초)·롤백 0, PID 1596089. 배포 전 `TEAM_CONVICTION=0`(.env·실행 프로세스) 확인. 기동 171초 사후 점검: NRestarts 0·pending 0·ERROR/Traceback 0·EGW00201/EGW00215/HTTP 500 0·배포 직전 대비 보호 48파일 변동 0·cron/`KILL_SWITCH_KR`/월 200 보존. 첫 심의는 11/16 10:30.

## 2026-11-14 — 팀 심의 입력 진단 (제품 매매 코드·운영 무변경, 오프라인 집계 스크립트·검사 추가) ([진단](docs/reviews/team-input-diagnosis-2026-11-14.md))

- 심의 원장 39거래일 978행 집계 + 코드 판독. 재무 보고는 전부 `insufficient`인데 87.3%가 점수 +10·신뢰도 0.7(요약은 코드 고정 문구 "특이사항 없음")로 집계·토론 프롬프트에 들어간다(`validated`를 보지 않는 기존 가산, 프롬프트에 자료 상태 없음). 미획득 수급은 `metrics`에 `False`로 기록된다 — 운영 프롬프트에는 없지만 V05 재판정 입력에는 들어갔다.
- 기술 보고 오류 211건(`지표 없음`) 중 155건은 스크리너 지표 캐시에 없는 자동매도 금지 보유 1종목이다(`TradingTeam`에 `price_provider` 미배선, 토론 턴의 15.9% — 실제 전송 수는 원장에 없다). 나머지 56건은 원인 미확정.
- 뉴스 보고의 `partial`은 제목 기반이라는 설계 표시다(타임아웃 2.1%).
- 고치는 방향(A 정직화만 / B 실제 자료 연결 / C 유지)은 사용자 결정 대기 — 권장 A, B는 V02 판독 뒤.
- 추가: `scripts/research/team_input_diag.py`(집계 재현 — 본문·종목 코드 미출력, 고정 종료일, 입력 지문)·`tests/test_team_input_diag.py`. V05 결과 문서의 "재무 보고가 전부 비어 있고"를 "상수 +10과 미획득 `False`가 들어간 입력"으로 정정하고 그 영향을 측정하지 못했음을 적었다(독립 리뷰 1차 P1 2건 반영). 2차 반영: 스크립트가 원장 문자열을 옮기지 않고 고정 분류만 세게 하고(출력 0600), `model_calls`는 토론 턴이라 "모델 호출" 표현을 "토론 턴·상한 추정"으로 고쳤다. 3차 반영: 출력 파일 0600 강제(기존 파일 포함), 운영 로더와 같은 중복 제거 키, 비정상 점수 계수 — 실제 수치 불변. 4차 반영: 결과에 들어가는 모든 범주 값을 허용 목록으로 변환(원장 값 비노출). 5차 반영: `--symbol`로 종목을 지정해 집계(오류 최다 종목과의 일치 표시), 그 종목의 신원 근거와 검사 실행 기록을 문서에 추가.

## 2026-11-14 — V02-R 후보 원장 판독 스크립트 (오프라인·운영 무변경) ([사전 등록 7절](docs/research/v02-candidate-ledger-2026-11-13.md) · [원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- 추가: `scripts/research/candidate_ledger_readout.py` — `obs`(원장 `.jsonl`/`.jsonl.gz` → 종목-일 첫 스캔 관측 + 건수·결측률·원천/게이트 분포, 수익 미계산), `report`(같은 날 점수 상위−하위 3분위의 5·20일 수익 차이, 블록 부트스트랩 구간, 보조 판정(β 조정 비용 차감 순초과), 구성요소 탐색). `prices`(판독 대상 종목만 V01 `fetch_prices`로 수집). V01·V05의 산식·통계 함수를 불러 쓰고 새 산식은 날짜별 3분위 분할뿐이다. 입력 지문은 종료일까지의 자료로 계산한다(리뷰 1차 P1·P2 반영).
- 사전 등록이 정하지 않은 세부 규칙(장 마감 뒤 첫 등장 제외, 3분위 동점 처리, 종목-일 수 정의, β 표본, 구성요소 표시)을 운영 원장에 행이 없는 시점에 문서 7절로 고정했다.
- 중간 엿보기 금지를 코드로: 보유 기간별 최소 표본(15일·300종목-일) 전에는 `판정 불가`와 건수만 내고 차이·구간·보조·탐색을 계산하지 않는다.
- 검사: `tests/test_candidate_ledger_readout.py` 11건(실제 기록 모듈 왕복 포함).
- 수정(검사): `tests/test_candidate_ledger.py`의 오류 행 검사가 11/13 당일에만 통과하던 날짜 의존 결함 — 오류 행은 주입 시각이 아니라 실제 오늘 날짜 파일로 가는데 검사가 두 파일을 정렬 없이 읽었다. 파일을 날짜순으로 읽게 했다(제품 코드 무변경).
- 운영: 무변경(배포 대상 아님). 운영 원장 디렉터리는 아직 없다(첫 기록 11/16 장중).

## 2026-11-13 — V02 장중 스캔 후보 전수 원장 (기록 소스 DONE·운영 인수 11/13 21:11·판독 스크립트 후속) ([설계·판독 사전 등록](docs/research/v02-candidate-ledger-2026-11-13.md) · [원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- 추가: `src/analytics/candidate_ledger.py` — `record_scan`(스캔 반환 후보 전체: 점수·가격·등락·거래량비·RSI·ATR·PER/PBR·수급 표시·사유·점수 구성), `record_regime`(약세장 필터 결과와 관측된 지수 등락률 — 조회 실패는 null), `record_gate`(현금 게이트 통과 여부, 후보 필터의 기준값·통과 종목 목록)를 `~/.cache/ai_trader/candidate_ledger/candidates_YYYYMMDD.jsonl`(0600)에 덧붙인다. 결측은 null, 예외 없음(실패 시 경고), `CANDIDATE_LEDGER=0`으로 끈다. 매매 경로는 행을 크기 제한 대기열(96행)에 넣기만 하고 전용 스레드 하나가 순서대로 쓴다 — 디스크가 멈춰도 스캔·신호 발행은 기다리지 않고, 대기열이 차면 그 뒤 행을 버린다. 매매 경로에서는 로그도 쓰지 않는다(버린 수는 기록 스레드가 회복 뒤 요약 경고, 매매 경로 쪽 행 구성 오류는 `error` 행, 기록 스레드의 파일 I/O 오류는 경고). 쓰다가 실패하면 쓰기 전 위치로 되돌려 다음 행이 깨지지 않는다.
- 변경: `src/schedulers/kr_scheduler.py` `run_screening` 4곳 — 스캔 직후 `record_scan`, 약세장 필터 판정 뒤 `record_regime`, 가용현금 검사 뒤 `record_gate`(통과 여부만), 후보 필터 뒤 `record_gate`(entry_filter: 점수 하한·등락 상한·통과 종목 목록 — 탈락 사유별 기록과 필터 뒤 단계는 범위 밖). 지수 시세 변수를 조회 전에 None으로 초기화(조회 전 예외에도 같은 '미관측'). 원장이 켜져 있으면 스크리너에 `capture_selection=True`를 넘겨 후보에 점수 구성을 붙인다(점수·순위·게이트·주문 불변 — 종전에는 명시 관측 때만).
- 검사: `tests/test_candidate_ledger.py` 17건(행 구조·결측 보존·실패 무예외·스위치·후보 전수(자르지 않음), 지수 조회 실패 null, 짧은 쓰기·진전 없는 쓰기·쓰다 실패 시 되돌림·앞 프로세스가 남긴 잘린 줄, 버린 행 계수의 동시성, 멈춘 디스크에서 호출 즉시 반환·대기열 초과분 버림·실제 루프 신호 동일, 실제 `run_screening`에서 원장을 켜도 신호·게이트 추적 동일, 약세장 차단·현금 0·지수 조회 실패에서도 후보 기록). 기존 루프 하네스 2곳은 꺼진 원장 대역을 주입해 종전 계약을 그대로 본다. `conftest`의 전역 fixture는 원장을 끄고(`CANDIDATE_LEDGER=0`), 후보 원장 검사 파일의 fixture만 임시 경로로 켠다.
- 범위: 이 변경은 기록까지다. 사후 수익을 붙이는 판독 스크립트(V02-R)는 운영 잡이 아니라 오프라인으로, 최소 표본 전에 따로 작성한다(평가 정본 6절의 "20:30 잡" 표현을 조정).
- 판독 기준을 자료 축적 전에 고정: 종목-일 첫 스캔, 같은 날 점수 상위−하위 3분위의 5·20일 수익 차이(+1.0pp·+2.0pp 초과이고 95% 하한 > 0), 최소 15거래일·300종목-일, 그 전에는 건수·결측률만 본다.
- 왜: 현금 0.5%·매수 중지에서 장중 후보가 엔진 게이트 전에 버려져 10/7 이후 선정 근거가 쌓이지 않았다. V01(미입증)의 사전 등록 분기가 정한 다음 단계다.
- 롤백: `.env`에 `CANDIDATE_LEDGER=0` + 재시작.
- **운영 인수(11/13 21:11:55 KST, 사용자 "ㄱㄱ"):** `local_deploy.sh 010e3044` 서버 10,832 passed(869초)·롤백 0, PID 1519651. 20:30 저녁 작업 뒤 20:57에 시작해 21:00 개인 요약 발송(21:00:09 수락) 뒤에 재시작했다. 기동 165초 사후 점검: NRestarts 0·pending 0·recovery ready·ERROR/Traceback 0·기동 KIS 한도 거절 0·보호 48파일 변동 0·cron/`KILL_SWITCH_KR`/월 200/`log_and_continue` 보존. 원장 파일은 첫 장중 스캔(11/16)에서 생긴다.

## 2026-11-13 — V05 LLM 판단 가치 시험: 저장된 팀 심의 입력의 오프라인 재판정 (DONE·주 판정 불가) ([정본](docs/research/v05-team-rejudge-2026-11-13.md) · [원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- 추가: `scripts/research/team_rejudge.py`(items·judge·report — 종목-일 첫 심의의 분석가 보고를 축약해 모델 1개로 재판정, 보수 추정 비용 상한에서 전송 중지·이어 하기, 같은 날 승인−비승인 차이·원형 블록 부트스트랩·판정), `tests/test_team_rejudge.py`(11건), 집계 `docs/research/v05-team-rejudge-summary-2026-11-13.json`. 운영 코드·설정 변경 0.
- 사전 등록을 호출 전에 커밋(`f6b58e25`): 주 지표 = 같은 날 `buy`−`pass`의 20일 순초과 차이(+1.5pp 초과·95% 하한 > 0이면 선별력 있음), 표본 218건(18거래일), 상한 15달러.
- 실호출 436회(사용자 승인 11/13): Fable 5.2 medium·Opus 5.5 low, 전부 성공·신원 verified·재시도/거절 0, 정가 약 6.27달러(보수 추정 11.21). `LLMManager` 밖 호출이라 월 예산 원장에 기록되지 않는다.
- **결과: 두 모델 모두 판정 불가(표본 부족)** — `buy`가 Fable 0건·Opus 1건. 점수는 거의 전부 50 아래(Fable 22~46, Opus 25~57). 같은 날 점수 상−하(보조)는 20일에서 Fable −3.47pp(구간이 0 포함), Opus −8.62pp(구간 −14.38~−4.25)로 양의 선별이 없다. 운영 승인 BUY·분석가 점수 합 기준선도 20일에서 음수 방향(0과 구분 안 됨).
- 드러난 결함: 팀 심의 입력의 재무 분석가 보고가 966행 전부 `insufficient`, 기술 보고 22% `error`. 원인 진단은 유지보수 과제로 원장 NEXT에 올렸다(이 PR에서 고치지 않음).
- 범위: 운영 심의 계약(요약 입력·시장/위키 문맥·Bull/Bear 토론)의 재생이 아니라 저장된 분석가 보고를 받은 단일 심의자 실험이다. 결정 연결: 이 시험에서 shadow 후보 모델은 나오지 않았고 장중 심의는 늘리지 않는다. Bull/Bear의 Fable 5.2 전환은 다루지 않았으므로 기존 보류가 그대로다. V04(실거래 손절 해부)는 사용자 결정(11/13 "최근 거래가 없어 거래 분석은 불필요")으로 앞당기지 않는다.

## 2026-11-13 — V07 고정 보고 역할 3개 Fable 5.1 → 5.2 (역할표 v8, 소스·신원 실호출 DONE / 운영 인수 DONE 11/13 13:30) ([원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- 변경(소스 4·설정 주석 1): `src/utils/llm_roles.py`(`MARKET_BRIEF`·`POST_EXIT_RESEARCH`·`WEB_REPORT` → `claude-fable-5-2`, 출력 상한 4096→6144·4096→6144·12288→16384, `engine-roles-v8-fable52`), `src/utils/llm.py`(전송 허용 모델·effort에 5.2 추가, 설정 슬롯 허용 집합 분리), `src/utils/claude_transport.py`(API 허용 모델·상한 주석), `src/utils/llm_pricing.py`(5.2 단가 입력 8/출력 40, 1h 캐시 쓰기 상한 2배), `config/default.yml`(주석만 — `claude_model_heavy`는 5.1 그대로).
- 검사 7파일: `test_claude_engine_contract`·`test_claude_transport`(5.1·5.2 모두 전송 계약 고정, `max_tokens` 종료는 미완료)·`test_llm_claude_roles`·`test_llm_pricing`·`test_llm_roles`·`test_market_llm_report_e2e`·`test_market_research_e2e`. 관련 검사 통과(운영 호스트 dev worktree, 건수는 PR 코멘트).
- **5.2는 설정 슬롯에서 거부**(독립 리뷰 2차 P1): `claude_model`·`claude_model_heavy`·`claude_model_light`는 `{opus-5-5, fable-5-1}`만 받는다(`CLAUDE_SLOT_MODELS`). 5.2는 고정 보고 역할 전송에만 쓴다.
- **heavy task 슬롯은 5.1 유지**(독립 리뷰 P1 반영): 크로스검증(100토큰)·시장 레짐(150토큰)처럼 출력 상한이 작은 heavy 소비자가 있다. 5.2는 medium 이상에서 thinking을 줄이지 않고 thinking 토큰이 출력 상한에 포함돼 본문 전에 `max_tokens`로 끝날 수 있다. 운영에서 heavy 호출이 0건이라 5.1에서도 미관측인 잠재 문제이며 별도 점검 과제로 남긴다.
- 근거: 공식 문서(11/9 출시, 5.1 대비 20% 인하, API 표면 동일). 우리 역할 호출은 단발 요청이라 5.2의 호환성 변경 4건에 해당 없음. 시한(90/180초)은 첫 자연 슬롯 실측 뒤 결정. 모델 교체는 판단 품질·순수익의 증거가 아니다.
- 롤백: 역할표 3줄을 5.1로 되돌리고 재시작(5.1은 허용 모델로 유지).
- 신원 실호출 1회(사용자 승인 11/13): `resolved_model=claude-fable-5-2` verified·HTTP 200·`end_turn`·거절 0·1.2초·추정 USD 0.0025(원장 밖 단발).
- 단가 float(기존 구조)는 L02 부채 목록의 Decimal 전환 과제로 남긴다(이 PR 범위 밖).
- **운영 인수(11/13 13:30:52 KST, 사용자 "지금 배포해도 돼" — 장중 명시 승인):** `local_deploy.sh 0781bc53` 서버 10,804 passed(901초)·롤백 0, PID 1483849. 13:00 팀 심의·13:10 보고 슬롯 뒤에 시작해 14:00 슬롯 전에 재시작했다. 기동 169초 사후 점검: NRestarts 0·pending 0·recovery ready·ERROR/Traceback 0, 보호 48파일 중 `config/default.yml` 주석만 변동(YAML 동일)·cron/`KILL_SWITCH_KR`/월 200/`log_and_continue` 보존. 기동 직후 KIS 한도 거절 로그(EGW00201 8줄·EGW00215 2줄, 13:30~13:33)는 재시작 때의 반복 현상으로 기록(completed_with_findings). **자연 인수 DONE(11/13 16:40):** 시장·웹 장후 보고 둘 다 `claude-fable-5-2` 요청·응답 일치·`end_turn`·거절 0·검증 통과(ready), 출력 1,943/4,648토큰(상한 6,144/16,384), 16:41:06 발송 수락. 같은 날 5.1 아침·점심 4건은 검증 거절(`unsupported_numeric` 2·`too_long` 2) — 하루 표본이라 모델 우위 근거가 아니다. `POST_EXIT_RESEARCH` 토요일 자연 호출 WAIT.

## 2026-11-13 — V01 기존 후보의 사후 초과수익 판독: 두 주 판정 계열 모두 "미입증" ([사전 등록·결과](docs/research/v01-candidate-forward-excess-2026-11-13.md) · [원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- 추가: `scripts/research/candidate_forward_excess.py`(signals/obs/prices/report, KIS 무접촉), `tests/test_candidate_forward_excess.py` 41건. 제품 코드·설정·운영 변경 0.
- 수정 파일: 위 2개 + `docs/research/v01-candidate-forward-excess-2026-11-13.md`·`…-summary-2026-11-13.json`·`…-receipt-2026-11-13.json`(신규), `docs/operations/execution-roadmap.md`, `docs/README.md`, `CHANGELOG.md`, `CLAUDE.md`. 커밋: `a3968ff5`(사전 등록) → `7d6f364e`(방법) → `53afc7fd`(벤치마크 보정) → `7f8cdb2e`(결과) → `9f74387b`·`ae08bb74`·`d543bc95`·`da5423a8`·`3c43da3b`·`9501aaa8`·`6b6372b2`·`0538adac`·`04234c94`·`d80e19ee`·`ed997bfe`·이후(독립 리뷰 9회 반영). WSL 정본 verify는 임시 키 미등록으로 미실행(인계) — 병합 조건은 GitHub `verify`(직렬 전체), PR #368.
- 절차: 판정 기준 사전 등록 커밋 → 방법 커밋 → 가격 수집 → 벤치마크 분배금 보정 커밋 → 결과. 기준 변경 없음.
- 결과: 배치 SEPA 후보 1,408건·장중 신호 종목-일 2,078건 모두 순초과수익 점추정치가 음수이나(5일 −0.4~−0.6%, 20일 −0.66%·−4.00%) t −0.94~−0.21로 0과 구분되지 않고, 전반 음수·후반 양수로 기간 안정성 미충족. 후보군이 지수보다 덜 움직여(벤치마크 수익에 대한 기울기 0.25~0.47) 지수 급등 시 열위·급락 시 우위가 되고, 초과수익이 지수 방향에 좌우돼 이런 장세에서는 포지션당 KODEX200 초과만으로 선정 능력을 가리기 어렵다.
- 발견: 후보의 50~58%가 5일 안에 −5%에 닿고, 20일 뒤 오른 후보도 28~34%가 먼저 닿는다(내린 후보 56~72%) — 고정 손절 조기 발동은 가설로만 남긴다. 탐색(사후): 배치 SEPA 점수 상−하 20일 +5.92pp(t 3.47, 소수 종목 집중·기준 아래 구간 포함이라 재확인 대상).
- 다음: V02 후보 전수 기록(같은 날 후보 간 비교·구성요소·신호 시점 가격) — 사전 등록 분기. V04는 V02 뒤이며 앞당김은 사용자 결정.

## 2026-11-13 — 엔진 종합 평가와 우선순위 과제 V01~V12 (문서만) + 일 상한 12 운영 인수 영수증 ([평가](docs/reviews/engine-evaluation-2026-11-13.md) · [원장](docs/operations/execution-roadmap.md#engine-evaluation-20261113))

- 평가(읽기 전용, 새 호출 0): 실거래 253건 KODEX200 대비 −1.62%/포지션(t −3.89), 양수인 전략·진입 월 없음. 손실은 보유 0~1일 131건(−1.57%)·손절 단독 92건(−4.25%)에 몰림. 현금 0.5%·매수 중지·G1 차단으로 10/7 이후 신규 표본 0, 재개 기준 부재(순환 대기). LLM 하루 8~9달러 중 약 80%가 보고서·테마 탐지.
- 과제: V01 기존 후보 사후 초과수익 판독 → V02 후보 전수 기록 → V03 재개 기준 → V04 진입 직후 손실 해부 → V05 LLM 판단 가치 시험 → V06~V09 비용·운영 정렬 → V10~V12 연구 기반. 착수는 사용자 결정 대기.
- Fable 5.2 확인(공식 문서): `claude-fable-5-2`, 입력 8·출력 40달러/MTok(5.1 대비 −20%), API 표면 동일·대체로 그대로 교체. 보고·heavy 전환 권장(V07), 장중 판단 투입은 V05 통과 뒤.
- 일 상한 12 운영 인수: `b00cdbdc` 11/13 06:39:44 KST, PID 1400705, 서버 10,756 passed·롤백 0·사후 점검 통과, 보호 48파일 중 `default.yml`의 `llm.daily_budget` 한 키만 변동.
- CLAUDE.md 사실 수정: 현금 19.4%·보유 3종목(9/29) → 현금 0.5%·보유 1종목(11/13).

## 2026-11-13 — L01 일 상한 `llm.daily_budget` 5.0 → 12.0 (사용자 결정) + 휴장일 LLM 실행 판독 ([원장 L01](docs/operations/execution-roadmap.md#l01-llm-credit-routing-20261108))

- 변경: `config/default.yml` `llm.daily_budget` 12.0(주석에 근거), `tests/test_llm_budget_application.py` 출하 설정 검사 12. 코드·역할표·월 상한 200·모델·매수 중지 불변. 일 상한은 프로세스 로컬 폭주 방지선이라 원장 이관 없음.
- 근거: 11/12 실측 — Claude 이전 뒤 13:10까지 USD 5.56, 13:19부터 전송 전 차단(14:00 Bull 12/12 미전송·Bear CLI 대체 2/12, 오후 보고·저녁 복기 차단). 하루 보수 추정 8~9.
- 휴장일 판독: 테마 탐지·보고 3슬롯·팀 심의·저녁 복기는 거래일 게이트가 있어 휴장일에 호출 0. 주간 작업(일요일 21:00 전문가 패널 4건, 토요일 후속 복기)은 설계상 주말에 돈다. 11/7~8의 `gpt-5-mini` 140건/일은 11/9 Task 1 이전 동작.
- 검증·배포 영수증은 원장에 별도 기록.

## 2026-11-12 — L01/L02 자연 호출 인수 판독(문서만): 신원 전부 verified, `daily_budget` 5.0이 13:19 소진돼 이후 LLM 호출 차단 ([원장 L01](docs/operations/execution-roadmap.md#l01-llm-credit-routing-20261108))

- 읽기 전용 판독(13:50 KST, 운영 `3caaeaa9`/PID 1331574, 새 호출·재실행·시험 발송·설정 변경 0). Bull 3슬롯 **36/36** `gpt-5.6-terra` exact·effort none·HTTP 200(p50 2.05초, 정산 USD 0.075 → 월 약 2), Bear 36/36 Opus API, Fable 5.1 고정 역할 4/4 verified·`end_turn`(`MARKET_BRIEF` 33~35초, `WEB_REPORT` 82~112초·출력 최대 10,032), light Opus 테마 탐지 40/40.
- 내용 수락: 시장 보고 0/2(`unsupported_numeric @ issues[0].counterpoint`, `unsupported_date @ issues[1].event` — 대체 본문 발송 accepted), 웹 1/2(morning `unsupported_numeric`·scope absent, midday ready). 1일 표본, 검증 완화·모델 교체 결론 없음.
- **발견:** 월 원장 13:10까지 5.56 USD(Opus 3.20·Fable 2.28·terra 0.07; 종전 일 1.7~1.8) → 프로세스 지역 일 예산 5.0 초과로 13:19:07부터 `Daily budget exceeded`(테마 탐지 4회 차단 확인, 16:40 보고·저녁 복기 차단 예상). 14:00 슬롯은 일 예산 소진으로 Bull 12/12 `Daily budget exceeded`(미전송)였고, Bear는 API 단계가 같은 사유로 차단돼 구독 CLI 대체 12회 → 성공 2·`cli_timeout` 7·`cli_incomplete` 3(CLI 대체 경로의 첫 운영 관측, 구독 한도 사용 발생; 팀 심의는 Bear 단독 응답·매수 판정 0). 하루 전체 보수 추정 USD 8~9. `daily_budget` 조정은 사용자 재결정 대기(11/11 "2. 유지"는 관측 조건부). 운영 불변·재배포 없음.

## 2026-11-11 — L02 운영 인수(문서만): 고정 `3caaeaa9` 22:38 KST 배포 — 운영 light 모델 gpt-5.6-terra 전환 ([원장 L02](docs/operations/execution-roadmap.md#l02-gpt5mini-successor-20261111))

- 사용자 "지금 배포" → 장 밖 22:22 운영 호스트 `scripts/deploy/local_deploy.sh 3caaeaa9`(main = 소스 `22f8be07` + 영수증 문서 #363). 사전: pending []·pytest 0·보호 48파일 스냅샷(이전 `f29a250a`·PID 1274063). 서버 verify **10,756 passed / 2 skipped / 2 xfailed (870초)**·롤백 0·22:38:06 재기동(PID 1331574·NRestarts 0). 기동 로그 `[LLM] 월 예산 $200 (KST), OpenAI heavy=gpt-5.6-sol, light=gpt-5.6-terra`·KIS 연결·엔진 시작, 상한 불일치 0(원장 변경 없음).
- postcheck rc 0(22:40:40): HTTP 500 0·EGW00201 0·EGW00215 0·ERROR/Traceback 0·pending []·실행 원장 ready·정체 0 — 11/11 18:28 배포의 기동 KIS 버스트 거절은 이번엔 0. 보호 48파일 중 변동은 `config/default.yml` 1건(커밋 대상과 동일, YAML 차이 `llm.openai_model_light` gpt-5-mini → gpt-5.6-terra), crontab·KILL_SWITCH_KR·`evolved_overrides` 미커밋 수정·월 200/`log_and_continue`·R1 OFF·worker 비활성 보존. **completed.**
- 운영 효과: Bull·토론·STOCK_MAPPING·REPORT_SUMMARY 절약/heavy→light 폴백·`MORNING_BRIEF`(v7) 가 gpt-5.6-terra/none 으로 간다. 미실증: 장중 Bull 자연 호출의 `resolved_model`/판정, MORNING_BRIEF 행, 일 비용(`daily_budget` 5.0)·Bull 월 ~USD 9 추정 — 다음 거래일 인수. 11/16 Task 6 실측에는 단가 변화가 섞인다(사용자 선택). 영수증 `~/.local/state/qwq-task-audit/20261111/l02-terra-deploy/`(비공개). 문서 영수증은 재배포하지 않는다.

## 2026-11-11 — L02 병합·실호출 영수증(문서만): PR #362 main `22f8be07`, gpt-5.6-terra 신원 verified·운영 미배포 ([원장 L02](docs/operations/execution-roadmap.md#l02-gpt5mini-successor-20261111))

- 병합: 사용자 "병합해" → PR #362 head `cd52f7b3` 고정 병합 → main `22f8be07`(CI verify pass 6m28s·mergeable). 독립 리뷰 3회(Codex gpt-6-astra/xhigh 헤더 확인) 1차 P1 1·P2 3 → 2차 신규 P2 2 → 3차 신규 0, 기존 P2 3건(`or` 기본값·float 단가·장전 점검 v2 정책 고정)은 부채 기록. AWS 보조 전체 verify(`2743c7f8`) 10,746 passed.
- 실호출(사용자 "보내", 월 원장 밖 단발): 운영 전송 코드 `OpenAIClient` 그대로 `gpt-5.6-terra`·effort none·JSON 모드·64토큰 → **`resolved_model=gpt-5.6-terra` exact·verified**, HTTP 200·`stop`·거절 0·입력 31/출력 11/추론 0 토큰·2.79초·추정 USD 0.0002. dated snapshot 없음 → `DOCUMENTED_SNAPSHOTS` 변경 불필요, 현행 신원 정책(exact)으로 Bull 인증 가능. 영수증 `~/.local/state/qwq-task-audit/20261111/l02-terra/`(비공개).
- 운영 `f29a250a`·PID 1274063 불변(gpt-5-mini/minimal 그대로). **NEXT:** 운영 배포 창 사용자 승인(장 마감 뒤, 2026-12-11 이전) → 배포 뒤 Bull 장중 자연 호출·`MORNING_BRIEF` 행 `resolved_model`/effort/비용 인수. 문서 영수증은 재배포하지 않는다.

## 2026-11-11 — L02 소스: `gpt-5-mini`(2026-12-11 API 제거) → 공식 권장 대체 `gpt-5.6-terra`, `minimal` → `none` (운영 미배포·실호출 0, [원장 L02](docs/operations/execution-roadmap.md#l02-gpt5mini-successor-20261111))

- 근거: OpenAI 폐기 공지 2026-06-11 절(`gpt-5-mini`/`gpt-5-mini-2025-08-07` → `gpt-5.6-terra`, 2026-12-11 제거)과 모델 페이지(2026-11-11 확인: 입력 2/캐시 0.2/출력 12 USD/MTok, 캐시 쓰기 1.25x, >272K 입력 2x·출력 1.5x, effort `none|low|medium(기본)|high|xhigh|max`, **`minimal` 없음**, dated snapshot 미공개·default snapshot `gpt-5.6-terra`). D8(Bull 공급자 분리)은 사용자 "ㄱㄱ"으로 기본안 유지 — Bull은 OpenAI terra, Bear는 Claude Opus 5.5.
- `src/utils/llm.py`: `openai_model_light` 기본 `gpt-5.6-terra`(dataclass·설정 폴백), `_OPENAI_EFFORTS['gpt-5.6-terra']`(sol 과 같은 6값), 경량 기본 effort 선택 `("minimal", "none", "low")` — gpt-5-mini 의 minimal(실측 reasoning 0)에 terra 의 none 이 대응. `src/utils/llm_pricing.py`: terra (2.0, 12.0) + sol 과 같은 캐시 쓰기/장문 할증 규칙(gpt-5-mini 단가는 과거 행용으로 보존).
- `src/utils/llm_roles.py` `engine-roles-v7-terra`: `MORNING_BRIEF` → terra/none(출력 1600·45초·64KiB 불변; 현행 아침 본문은 결정론 조립). `src/utils/llm.light_default_effort(model)`(minimal→none→low 중 모델이 지원하는 첫 값) 과 `src/core/adversarial_validator.bull_reasoning_effort(llm)`(설정된 light 모델로 선택: gpt-5-mini minimal / terra none, 모델 조회 불가 시 기본 none) 을 Bull 호출·토론(`researchers`)·오프라인 비교 입력(`model_comparison_input`)·`_task_controls` 가 공유한다 — 설정/override 에 mini 가 남아도 전송 전 ValueError 로 독립 검토가 빠지지 않는다.
- `src/analytics/model_comparison_contract.py`: Bull 기준 두 시점 — `BULL_LEGACY`(gpt-5-mini/minimal)·`BULL`(terra/none)을 `bull_current.requested_model` 로 고르고 후보 단일 변경 규칙은 그 프로필 기준. `DOCUMENTED_SNAPSHOTS` 는 불변(terra 는 exact 매치로만 인증; 실호출이 dated id 를 돌려주면 공식 표 확인 뒤 추가, 그 전까지 mismatch→hold). `scripts/ops/report_premarket_check.py`: 요청(모델, effort) → 허용 응답 id 매핑 {(mini, minimal) → mini/dated, (terra, none) → terra} — mini↔terra 교차 응답은 인증하지 않는다.
- `config/default.yml` `openai_model_light: "gpt-5.6-terra"`(주석 갱신). 운영 사용처: Bull(종목당 2~4회)·`STOCK_MAPPING`·`REPORT_SUMMARY` 절약 light·heavy→light 폴백·`MORNING_BRIEF`. **비용 주의:** 출력 단가 2→12 USD/MTok(6배). Bull 48회/일·입력 ~2K·출력 ≤400 가정 시 월 약 USD 9(종전 ~1.5) 추정 — 11/16 Task 6 실측에서 대조. 더 싼 `gpt-5.6-luna`(0.2/1.2)는 공식 권장이 `gpt-5-nano` 대체라 택하지 않음(사용자 결정 사항).
- 변경하지 않은 것: 역사 프로브/드라이런 스크립트(`probe_openai_models`·`llm_baseline`·`capture_openai_snapshots`·`comparison_worker_dryrun`, 2026-10 실측 기록), `config/experiments/R1-*.json`(비활성 역사 manifest), `kr_scheduler` 주석. `report_premarket_check` 의 `role_policy_version == 'engine-roles-v2-openai'` 고정은 기존 한계(v6 이후 행 미인증)로 범위 밖.
- 검사: 영향 묶음 41파일 1,444 passed(AWS 보조) + 신규 — 단가/장문(`test_llm_pricing`), terra Bull 프로필·역사 프로필·혼합 거부·dated id mismatch(`test_model_comparison_contract` 3건), premarket terra 행·교차 응답 거부(`test_premarket_check` 2건), 모델별 effort 선택·Bull/토론/비교 입력 일치(`test_l02_light_effort_by_model` 4건); 기본 모델/effort 단정 교체(`test_llm_roles`·`test_llm_claude_roles`·`test_llm_gemini_retirement`·`test_theme_json_mode`·`test_research_team_transport`·`test_t11_judgment`·`test_llm_economy_routing`·`test_llm_monthly_budget` 단가 산식·`test_model_comparison_{input,wiring,acceptance,current_flow}` 운영 가짜 매니저 terra). 독립 리뷰 1차(Codex gpt-6-astra/xhigh 실효 확인) P0 0·P1 1·P2 3 — P1(effort 고정 vs 설정 모델)·P2①(장전 점검 교차 신원) 반영, P2②(`llm_cfg.get(...) or 기본값`)는 `default.yml` 주석이 명시한 계약(빈 문자열/키 없음 = dataclass 기본값)이라 미반영·별도 결정 사항으로 기록, P2③(float 단가 Decimal)은 Task 3 기록 부채 유지. 재검사 1,456 passed. AWS 보조 전체 verify(`2743c7f8`) 10,746 passed·rc 0. 2차 리뷰(xhigh) P0/P1 0·신규 P2 2 반영 — ① 장전 점검의 비문자 `requested_*` 필드가 dict 조회에서 TypeError 로 전체 `read_failed` 되던 회귀 → 문자열 검사 뒤 조회(+검사 1), ② `reporting.md` 가 역사 `MARKET_BRIEF` 계약 문단을 `MORNING_BRIEF` 로 바꿔 JSON 설명과 섞였던 것 → 이력 복원·현행 두 역할 별도 표기; EOF 공백 정리. 전체 verify(CI)·3차 리뷰·PR·실호출 1회(`resolved_model` 확인, 사용자 승인)·배포는 원장.

## 2026-11-11 — L01 Task 3·4·5 운영 인수(문서만): 고정 `f29a250a` 18:28 배포·월 예산 원장 100→200 이관·L02 후속 과제 등록 ([원장](docs/operations/execution-roadmap.md#l01-llm-credit-routing-20261108) · [L02](docs/operations/execution-roadmap.md#l02-gpt5mini-successor-20261111))

- 병합: PR #360(Task 5) main `f29a250a`(병합 커밋 `c00dcd27` 경유)·main CI success(verify 8m32s). 누적 배포 대상 = Task 3 `7a28163b`(허용 모델 Opus/Fable) + Task 4 `9d14c87d`(역할 v6 Fable/Opus·`task_routes` anthropic) + Task 5(이관 도구·`monthly_budget` 200) + 문서 #355/#356/#358.
- 배포(사용자 승인 "1. 진행 2. 유지", 장 마감 뒤 18:05~19:20 창): 운영 호스트 `scripts/deploy/local_deploy.sh f29a250a`(WSL 드라이버와 같은 서버 스크립트, 임시 WSL 키 없음) — 서버 verify **10,741 passed / 2 skipped / 2 xfailed (881초)**·비밀정보 검사 통과·롤백 0·18:28:00 재기동(PID 1272958). 예상된 `budget_configuration_mismatch` 창: 18:28:07 `monthly budget storage unavailable; paid calls blocked` 1건(유료 LLM만 차단, 주문 경로 무관).
- 원장 이관(runbook "즉시 정지·이관·기동"): 18:28:52 정지 → 18:28:55 `llm_budget_migrate.py --from 100 --to 200`(`migration_id` 1, 사용액 USD 27.296·예약 7,075행·불명 337건 보존, 정책 단계 0→0) → 18:28:55 기동(PID 1274063·NRestarts 0). `--check`: `limit_usd` 200·migrations 1·reservation_states {released 2, settled 6736, unknown 337}. 기동 로그 `[LLM] 월 예산 $200 (KST)`·80/95/100 정책 모니터 시작, 재기동 뒤 mismatch 0·ERROR/Traceback 0. `daily_budget` 5.0 유지(사용자 "2. 유지").
- 사후: postcheck rc 0(18:31:34)·pending []·실행 원장 ready·보호 48파일 중 변동은 `config/default.yml` 1건(커밋 대상과 동일 — `claude_model_heavy/light`·`task_routes.heavy/light`·`monthly_budget` 200)·crontab/KILL_SWITCH_KR/`evolved_overrides` 미커밋 수정 보존·R1 OFF·worker 비활성. 기동 직후 KIS EGW00201 9줄·HTTP 500 3줄(FHKST03010100, 리미터 1초 정지 뒤 재시도)은 11/5·11/10과 같은 기동 버스트로 기록(해결 아님). **completed_with_findings.**
- 미실증: Task 4 역할(Fable 5.1 `MARKET_BRIEF`/`WEB_REPORT`/`POST_EXIT_RESEARCH`, Opus light 슬롯)의 자연 호출은 다음 거래일 슬롯 WAIT, CLI 대체 경로(가용성 실패 없음), OpenAI 청구 0 여부는 Task 6(11/16).
- **L02-GPT5MINI-SUCCESSOR 등록(결정 11/11, 사용자 "니가 결정해서 진행해"):** OpenAI 공식 폐기 공지(2026-06-11 절) — `gpt-5-mini`(및 `gpt-5-mini-2025-08-07`)는 **2026-12-11** API 제거, 권장 대체 `gpt-5.6-terra`(`gpt-5`→`gpt-5.6-sol`, `gpt-5-nano`→`gpt-5.6-luna`). 내부 메모의 "12-10"은 11일로 정정. L01 뒤 별도 과제로 두며 첫 하위 단계는 D8(Bull 공급자 분리) 재결정 — 기본안 분리 유지·Bull `gpt-5.6-terra`, Opus 전환은 Bull/Bear 동일 공급자가 되므로 사용자 명시 승인 필요. 오늘 코드 변경 0. 재배포 없음.

## 2026-11-10 — L01 Task 5 소스: LLM 월 예산 상한 명시 이관(100→200) 도구·설정 (운영 원장 이관은 사용자 승인 배포 창, [원장](docs/operations/execution-roadmap.md#l01-llm-credit-routing-20261108) · [runbook](docs/operations/runbook.md))

- `src/utils/llm_budget.py` `migrate_monthly_limit()`: 설정만 바꾸면 종전대로 `budget_configuration_mismatch`(D2). 이관은 한 트랜잭션에서 현재 상한 일치·활성 예약 0 확인 → `settings.limit_units` 갱신 + `limit_migrations` 영수증 행, 사용액·예약·unknown·정책/증서 행은 전후 스냅샷으로 불변 보증(다르면 롤백). 원장 파일 부재 시 생성 금지.
- `scripts/ops/llm_budget_migrate.py`: `--check`(읽기 전용) / `--from --to --note`(봇 정지 중만, `hold_or_exit`). `config/default.yml llm.monthly_budget` 100 → 200 — 운영 원장을 이관하기 전까지 운영은 100이며 배포 순서·짧은 LLM-only 차단 창은 runbook 새 절.
- 80/95/100% 문턱은 설정 상한에서 매번 계산되므로 이관 뒤 160/190/200. 검사: 신규 10건 + 출하 설정 검사 200, 예산 묶음 149 passed(AWS 보조). 독립 리뷰 1차(Codex gpt-6-astra/xhigh) P0 0·P1 1·P2 3 전부 반영: ① `policy_months.level` 월 고수위 잠김 → 이관이 이달 단계를 새 상한 기준(확정+예약+불명 상한 보수 합산)으로 재계산해 저장(`limit_migrations.previous_level/new_level`), 다음 관측이 종전 경로로 전환 알림; ② 활성 예약은 잠금 보유로 판별(고아 예약은 보존·비차단); ③ runbook '거래 영향 없음' → 'LLM 독립 검토가 필요한 신규 진입 보류 가능'·인수 조건 추가; ④ `clock or` 제거·callable 검증. 검사 +4건(잠긴 essential 재계산·문턱 내 유지·고아 예약·잘못된 clock). 2차(xhigh) P0 0·P1 1·P2 1 전부 반영: ① 정책 단계 재계산의 비용 집계를 원장 `_snapshot`(불명 비용 정책·timeout 증서·고아 판정 동일)으로 교체 — 현재 상한으로 원장을 여는 것이 상한 일치 검사이며 CLI `--missing-cost-policy`(기본 log_and_continue=운영)로 정책을 맞춘다; ② CLI `--check`의 sqlite 오류도 JSON·exit 2. 검사 +2건(확정 80+불명 110 → 200에서 normal·비필수 허용, 손상 DB --check). 3차(xhigh) P0/P1 0·P2 2 반영: ① 이관 시각을 검증 직후 KST 로 통일(월초 00~09시 전월 조회 방지), ② CLI `--check` 상대경로·settings 행 부재도 JSON·exit 2. 검사 +2건(월 경계·CLI 경로/설정). 4차(xhigh) P0/P1 0·P2 1 반영: 이관 뒤 코드 롤백 시 역이관(200→100) 복구 절차를 runbook에 명시. 실제 WSL·PR #360·운영 적용은 원장. `daily_budget` 5.0 상향은 별도 사용자 결정.

## 2026-11-10 — L01 Task 4 소스: 보고/복기 역할·heavy/light task 슬롯을 Anthropic API(Fable 5.1/Opus 5.5)로 재배정 (설정 라우팅, 운영 미배포, [원장](docs/operations/execution-roadmap.md#l01-llm-credit-routing-20261108) · [계획서 Task 4](docs/superpowers/plans/2026-11-08-llm-credit-routing.md))

- `src/utils/llm_roles.py` `engine-roles-v6-claude-roles`: `WEB_REPORT`·`MARKET_BRIEF`·`POST_EXIT_RESEARCH` → `claude-fable-5-1`/medium(출력·시한·입력 상한 불변), `REPORT_ONE_LINE` → `claude-opus-5-5`/low. `MORNING_BRIEF`(결정론 조립) 불변.
- `src/utils/llm.py`: `LLMConfig.claude_model_heavy/light`·`task_route_heavy/light`(`llm.task_routes`, 기본 openai → 코드 기본 라우팅 불변) + `_task_route`: heavy(`market_analysis`/`trade_review`/`strategy_analysis`) → Fable medium, light(`theme_detection`/`quick_classify`/`quick_analysis`/`wiki_ingest`/`news_summary`) → Opus low; heavy 폴백 OpenAI light 1회·light 폴백 없음·`REPORT_SUMMARY`/`STOCK_MAPPING`/Bull 불변. `_get_client(ANTHROPIC)`=API 클라이언트(CLI는 Bear 대체 전용). Anthropic 경로: `response_format` 제거 + system JSON 전용 지시(예약 전), 기본 `max_tokens`=`max_output_tokens`, 역할 완료 사유 `end_turn`, JSON 역할의 비-JSON 시작은 `Invalid JSON mode response`(수리·재시도 없음).
- `src/utils/claude_transport.py`: API 출력 상한 16384·입력 256KiB(`_API_OUTPUT_LIMIT`/`_API_INPUT_LIMIT`), CLI 64KiB·Bear 800(manager) 불변. `src/analytics/market_report_runner.py`·`web_report.py`: 완료 사유 `stop|end_turn`.
- `config/default.yml`: `claude_model_heavy: claude-fable-5-1`·`claude_model_light: claude-opus-5-5`·`task_routes: {heavy: anthropic, light: anthropic}`(롤백 = openai + 재시작).
- 검사: 신규 `tests/test_llm_claude_roles.py` 44건, 기존 역할 역학 검사는 `morning_brief`로 이전·시장/조사 E2E·runner는 Anthropic 가짜 세션(계약 불변). 독립 리뷰 1차(Codex gpt-6-astra/xhigh, 정적) P0 0·P1 2·P2 2 전부 반영: ① heavy 폴백은 Anthropic **가용성 실패**(시한·연결·408/409/425/429/5xx/529)에서만 OpenAI light 로 — 크레딧 소진 400/402·401/403·신원 불일치·정책 위반·잘린 200·거절·cooldown·로컬 자격 부재는 유료 승격 없음(`_claude_openai_fallback_authorized`); ② 일반 task 의 Anthropic 시한은 설정 `timeout_seconds`(120초)로, 전송 기본 12초는 Bear 경계(역할은 프로필 시한 그대로); ③ 설정 파싱의 `or` 기본값 제거 — 키 누락만 기본값, 명시 falsy·비매핑 `task_routes` 는 거부; ④ 일반 task 도 전송·예약 전 `_validate_controls`/`response_format` 검증(ValueError, 전송 0). 검사 +18건(가용성 매트릭스 9·비가용성 3·시한 2·제어값 4). 2차(xhigh) P0 0·P1 1·P2 3 전부 반영: ① 400/402/403 상태를 받은 뒤 본문 시한 초과/연결 종료도 상태 코드가 우선해 폴백 금지; ② Bear(`complete_with` ANTHROPIC)는 출력 정수 1..400(명시 None 거부)·입력 64KiB를 `_complete_claude`가 독립 검증(일반 task 기본 16000·API 입력 256KiB 확장과 분리); ③ 문서 정합(`REPORT_SUMMARY`는 OpenAI heavy→light, 복기/위키 모델 표기, 테마 JSON 계약에 Anthropic 경로 주석); ④ JSON 검사의 `or` 패턴 제거. 검사 +8건(상태별 본문 시한 5·Bear 경계 3). 실제 WSL 직렬 전체 10,726 passed(2회차, 1회차 Toss 토큰 실시계 플레이크 1건)·PR #359 병합 `9d14c87d`(운영 미배포, 배포 승인은 원장). **주의:** light 슬롯 Opus 전환으로 일 비용이 `daily_budget` USD 5.0에 근접할 수 있어(초과 시 유료 API 호출 차단, Bear 는 조건부 구독 CLI 대체만) 배포 전 상향 여부를 사용자 결정으로 올린다.

## 2026-11-10 — L01 Task 3 완료 영수증(문서만): PR #357 병합 `7a28163b`·실제 WSL 10,676 passed·Fable 5.1 실호출 신원 verified ([원장](docs/operations/execution-roadmap.md#l01-llm-credit-routing-20261108))

- 검증: Codex gpt-6-astra/xhigh 독립 리뷰 2회(P0/P1 0, 신규 P2 반영), CI verify, 실제 WSL 직렬 전체 1회차 `1 failed`(비교 작업자 재전달 검사 — WSL 벽시계 역행 `clock_reversal` 플레이크, 변경과 접점 0) → 같은 SHA 2회차 10,676 passed·rc 0. 사용자 "병합해" → main `7a28163b`·main CI success. 운영 `1f87b896` 미배포(Bear 동작 변화 없음).
- 실호출: 사용자가 Anthropic 조직 데이터 보존 ≥30일 확인 → "보내" → 운영 전송 코드로 Fable 5.1 1회: `claude-fable-5-1` verified·HTTP 200·end_turn·거절 0·44/4토큰·1.18초·추정 USD 0.001(월 원장 밖 단발). Opus 5.5는 11/10 운영 48/48 verified로 대체. 역할 시한 판단은 Task 4 첫 자연 슬롯 실측으로.
- 후속 부채 기록: `llm_pricing` float 계산 Decimal 정합(리뷰 P2), 비교 작업자 `clock` 주입(WSL 시계 역행 플레이크). 임시 WSL 키 제거·재접속 거부·AWS shred. 문서 영수증은 재배포하지 않는다.

## 2026-11-10 — L01 Task 3 소스: Claude 허용 모델 `{opus-5-5, fable-5-1}`·Fable 5.1 가격·API 파라미터 형태 (실호출 0·역할 재배정 없음, [원장](docs/operations/execution-roadmap.md#l01-llm-credit-routing-20261108) · [계획서 Task 3](docs/superpowers/plans/2026-11-08-llm-credit-routing.md))

- `src/utils/llm.py`: `CLAUDE_MODELS = {claude-opus-5-5, claude-fable-5-1}`로 `LLMConfig.claude_model` 검증(기본값 Opus 불변, 다른 세대·Sonnet·별칭 거부 유지). `_validate_controls`에 Anthropic 분기 — `thinking_level` 거부, effort는 `_CLAUDE_EFFORTS` {low, medium}만(공식 허용값 low~max 중 계획 D3/D4 범위).
- `src/utils/claude_transport.py`: 구독 CLI는 종전대로 Opus 하나(`_MODEL`), API는 `_API_MODELS` 두 모델·`_API_EFFORTS` {low, medium}. Fable 요청은 `output_config.effort`만 보내고 `thinking`을 넣지 않는다(공식 "Adaptive (always on)"); Opus 요청 형태(`thinking: adaptive`)는 운영 실측 그대로. `stop_reason=refusal`은 기존 `refusal` 실패·우회 없음, `stop_details.category`는 저장하지 않는다.
- `src/utils/llm_pricing.py`: `claude-fable-5-1` (10.0, 50.0) 추가, Claude 두 모델에 같은 1h 캐시 쓰기 상한(입력 2배=공식 1h write 20). 공식 가격 페이지 11/10 확인(5m 12.50·캐시 읽기 0.25는 가정하지 않음, 청구 확정액 아님).
- 검사: 신규 12건(가격 1·설정/controls 3·전송 8: Fable 본문 형태·refusal·identity_mismatch 양방향·미지원 모델/effort·해시 불가 입력 전송 전 거부·CLI Fable 거부), 관련 묶음 1,895 passed(AWS 보조). 독립 리뷰 1차(gpt-6-astra/xhigh 헤더 확인) P0/P1 0·P2 2 — 해시 불가 `model`/`effort`의 `TypeError` 회귀는 `isinstance(str)` 선검사로 반영, 가격 모듈 float 계산은 기존 부채(변경 전부터 전 모델 float·소비자 `Decimal(str())` 변환)라 범위 밖으로 기록. 독립 리뷰·실제 WSL 직렬 전체·PR은 원장 영수증. **실호출 신원 검증 1회/모델·데이터 보존 ≥30일 확인은 사용자 승인 대기**, 역할표·`default.yml`·`_complete_claude`·운영 불변.

## 2026-11-10 — 자연 인수 판독(문서만): L01 Task 2 Bear API 1차 48/48 DONE · R02-WEB 11/10 morning 거절(`recommendation_vocabulary`)/midday 첫 ready ([L01](docs/operations/execution-roadmap.md#l01-llm-credit-routing-20261108) · [R02-WEB](docs/operations/execution-roadmap.md#r02-web-rejection-recurrence-20261109))

- 15:50 KST 읽기 전용 판독(LLM/시세 호출·재생성·예약·서버 변경 0, 소스 변경 0). 운영 `1f87b896`/PID1048208·NRestarts 0·recovery ready·pending 0·KILL_SWITCH_KR 유지, main `54b86f4a`(문서 차이만).
- Bear: `~/.cache/ai_trader/llm_ledger/llm_20261110.jsonl` 11/10 Claude 48건(10:30/11:30/13:00/14:00 각 12) 전부 `transport=anthropic_messages`·`billing_channel=api`·HTTP 200·trail 1단계·오류 0, 예산 원장 예약 48건 모두 `policy_attempts.role=primary`·settled(11/9 구순서 45건은 `fallback`), `resolved_model=claude-opus-5-5` verified, 지연 중앙값 5.9초. CLI 대체 0 — 대체 경로는 운영 미실증, 구독 한도 사용 0은 관측값.
- 웹: `report_analyses(web, 2026-11-10)` morning `failed`(`recommendation_vocabulary`·`issues[1].event`, scope 비해당·토큰 비저장)·midday `ready`(validated, 11/3 이후 15연속 거절 뒤 첫 자연 수락)·after 미도래. 1/2는 비율 추정 아님, ③ 약어 허용 판단 근거 0건.
- `signal_events` 경계 19476 이후 새 행 0 → E02-RR/E01 입력 0. 비교 계층 새 시도 0·R1/worker OFF. 영수증 `~/.local/state/qwq-task-audit/20261110/r02-web-scope-deploy/completion.json` `readout_20261110_1550_kst`. 문서 영수증은 재배포하지 않는다.

## 2026-11-09 — 테스트 전용: 공통 패널 시한 검사의 벽시계 의존 제거 (제품 코드 변경 0, PR #354 병합 `1f87b896`, [원장](docs/operations/execution-roadmap.md#test-panel-deadline-loop-clock-20261109))

- `tests/test_model_comparison_current_flow.py::test_common_panel_deadline_is_fixed_before_roles_start`: PR #352 필수 CI `verify`가 1회 실패(`bull_role_deadline_exceeded_after_response` 대신 Bear 0.4초 시한 사유 — 느린 hosted runner에서 `time.sleep(0.3/0.25)` 뒤 실행 지터가 0.1초 여유를 넘음)한 플레이크를 고쳤다. runner·Claude 어댑터·asyncio 타이머가 함께 읽는 `loop.time()`에 전진분을 더하는 `asyncio.Runner(loop_factory=…)`로 sleep을 **시계 전진**(Bear 입장 +10초·Bull 저장 +11초, 패널 20초·Bear 내부 19초·CLI 8초(계약 상한)·API 19초)으로 바꿨다 — 실제 대기 0. 시계는 실제 단조 시계+전진분이라(완전 고정 시계는 타이머만 남는 순간 루프가 멈출 수 있어 채택 안 함) Bull 지연(21>20)은 전진분만으로 결정되고 Bear 내부 시한은 실행 지터 **9초**까지 흡수한다(이전 0.1초). 증명 성질(패널 시한은 역할 시작 전에 고정, Bull이 자기 역할 기준 제때 끝나도 패널 기준 늦으면 hold)은 그대로이고 `bear_role_deadline_exceeded_after_response` 부재 단정을 추가했다. 돌연변이(Bull 전진분을 패널 안으로 → `reject`) 실패 확인, AWS 보조 파일 전체 10회·CPU 부하 1회 통과. 같은 파일의 `time.sleep` 검사 2종(`test_admission_latency_cannot_extend_the_bear_internal_deadline` 0.15초, `test_result_arriving_inside_deadline_but_settled_after_it_is_not_counted` 0.35초 — 후자는 부하에서 1/3 실패 재현)은 범위 밖으로 미수정. 독립 Codex 리뷰(gpt-6-astra/high) 1차 P0/P1 0·P2 2(실제 시계 여유 1초·원장 미기록) → 반영, 2차 P0/P1/P2 0·조건부 병합 가능. 실제 WSL 직렬 전체·병합은 사용자 승인 뒤 별도. 운영·설정 변경 0.

## 2026-11-09 — R02-WEB-REJECTION-RECURRENCE 최소 수정 ①② 거절 범위 진단·프롬프트 정합 (소스 1파일, PR #353 병합 `188ab3f0`·운영 배포 11/10 00:22:27 인수 완료·자연 수락 WAIT)

- 운영(사용자 "같이 병합 ㄱㄱ 후속작업 바로 진행"): 실제 WSL 직렬 전체 `4c2c3bbb` **10,659 passed / 2 skipped / 2 xfailed** → PR #353 병합 `188ab3f0` → #354(검사 전용) 병합 `1f87b896` → WSL 드라이버 `--check → --deploy 1f87b896 → --postcheck`: 서버 직렬 10,659 passed(909.17초)·롤백 0, **00:22:27 KST 재시작 PID1048208**·NRestarts 0·postcheck rc 0·기동 저널 오류 0·보호 48파일 변동 0/cron/KILL/예산/R1·worker OFF 보존. 자연 수락은 다음 거래일 07:40 web morning의 `status`/`validation_code,field,scope`로 확인(보장 아님). 영수증 `~/.local/state/qwq-task-audit/20261110/r02-web-scope-deploy/completion.json`.

- `src/analytics/web_report.py` ① `_check_text`가 `unsupported_numeric`/`unsupported_latin` 거절 시 **첫 위반 토큰을 예외 속성 `.token`으로만** 올리고(`_reject`, `str(error)`는 종전 `code: field` 그대로), `validate_web_analysis`가 검사 묶음을 감싸 그 토큰이 **전체 값 풀(`all_numbers`)에 있으면 `uncited_source`**(블록 `evidence_ids` 범위만 벗어남), 없으면 `absent`로 `.scope`를 분류한다. 영문 풀은 이미 전체 출처라 `unsupported_latin`은 항상 `absent`, `headline/summary/checklist`(전체 풀)의 숫자 거절도 `absent`. `_web_validation_diagnostic`은 두 코드에 한해 `_DIAGNOSTIC_SCOPES={uncited_source, absent}` 안의 값만 `validation_scope`로 metadata에 더하고(허용 목록 밖·다른 코드의 scope는 버림, 경로 위조는 종전 fallback), 경고 로그에 `(scope)`만 덧붙인다. **토큰·응답 본문은 metadata/result/로그 어디에도 넣지 않는다.** 검증 규칙·거절 집합·판정·호출 횟수 불변. 상한(주석): 표기 안의 숫자(`2차전지`의 2·`15:32`)가 첫 위반이면 값 풀 밖이라 `absent`.
- ② `build_web_prompt` system 지시에 세 문장 추가: 블록의 모든 숫자·날짜·영문은 **그 블록의 `evidence_ids` 줄**의 것이어야 하며 E 수치는 그 E를 같은 블록에 함께 인용(E도 인용 가능) / 관측 시각·날짜는 `11/09 15:32`처럼 입력 표기 그대로(한글화 `15시 32분`·절삭 `5,019`·반올림 `1.2%`·계산값 `0.66%p` 금지) / 등락률 없는 지수(분 단위 참고값)는 방향을 숫자로 쓰지 말고 "전일 대비 미확보"로 서술. `_SCHEMA` 예시 `market_view.evidence_ids=["M1","M2","E4"]`·`sector_view=["M3","E2"]`로 E 인용을 보인다. `max_input_bytes`(96KiB) 검사·모델·출력 상한 불변. ③ 공통 약어 허용 목록은 하지 않았다(사용자 결정 대기, `absent` 비율 관측 뒤).
- 검사: 신규 `tests/test_web_report_rejection_scope.py` — 11/9 after/midday/morning facts·E1~E23 제목을 원장 판독 그대로 합성한 fixture(운영 DB 미접촉)로 통과 16·거절 19 사례 회귀(코드·필드·scope·`str(error)` 무토큰·진단 dict), 블록/전체 풀 scope 차이, 허용 목록 외 fallback 4경로, 저장 행 `validation_scope` 영속·재오픈·토큰 비저장, 프롬프트 세 문장·스키마 E 예시 존재, `max_input_bytes` 정확 경계(=통과·-1 거절). 기존 `tests/test_web_report_rejection_diagnostics.py`의 진단 동등성 검사는 scope 포함 형태로 갱신(sentinel 은 `absent`). 관련 7파일 111 passed·보고 계열 722 passed(AWS 보조, 격리 0). 독립 Codex 리뷰(gpt-6-astra/high 헤더 확인) **P0/P1/P2 0**·조건부 병합 가능. 실제 WSL 직렬 전체·PR은 [원장](docs/operations/execution-roadmap.md#r02-web-rejection-recurrence-20261109). 운영·설정·슬롯 재실행·시험 발송·추가 LLM 호출 0.

## 2026-11-09 — R02-WEB-REJECTION-RECURRENCE 웹 리포트 거절 재발 원인 조사 (문서만, 소스 변경 0)

- 11/9 웹 3슬롯 `failed`(morning `unsupported_latin @ summary[0]`, midday·after `unsupported_numeric @ market_view.text`)를 동결 facts·공개 근거 46건과 현행 `validate_web_analysis`로 합성 재현했다. 통과 12·거절 14 사례 모두 계약대로이며(인용하지 않은 뉴스 수준 `5000선/5100선`, 절삭·반올림·계산값·시각 한글화, 입력에 없는 `Fed/FOMC/HBM/Nasdaq`), 근거 표기를 잘못 거절한 사례 0. 실제 거절 토큰은 응답 비저장 설계라 미확정. 최소 수정안(①`validation_scope` 진단 ②프롬프트의 블록별 인용 범위·표기 그대로·등락률 없는 지수 서술 지시)과 검사 계획은 [원장](docs/operations/execution-roadmap.md#r02-web-rejection-recurrence-20261109). 운영·설정·슬롯 재실행·시험 발송 0.

## 2026-11-09 — L01 Task 2 Bear 전송 순서 반전: 예산 내 API 1차·구독 CLI 대체 (소스 4파일, PR #351 병합 `31edd820`·운영 배포 11/9 21:21:59 인수 완료·자연 Bear 호출 인수 WAIT)

- 운영(사용자 "완료되면 배포 해줘"): 독립 리뷰 3차 P0/P1/P2 0(`7c2cb86c`) → 실제 WSL 직렬 전체 `cfc201d9` **10,615 passed / 2 skipped / 2 xfailed**(428.41초) → PR #351 필수 verify·main Verify success → WSL 드라이버 `--check → --deploy 31edd820 → --postcheck`: 서버 직렬 10,615 passed(873.74초)·비밀 검사 PASS·롤백 0, **21:21:59 KST 재시작 PID986445**·NRestarts 0·postcheck rc 0·기동 저널 오류 0·보호 48파일(변동은 이 PR의 `default.yml` 주석만, YAML 동일)/cron/KILL/예산/R1·worker OFF 보존. 재시작 이후 Claude 예약 0·Bear 로그 0이라 새 순서(첫 전송 `anthropic_messages`·`role=primary`)의 자연 인수는 다음 거래일 장중 WAIT. 구독 CLI 대체가 남으므로 개발 세션 Claude Code 한도 사용 0은 보장되지 않는다(대체 발생 수를 원장 `subscription` 채널로 실측). 영수증 `~/.local/state/qwq-task-audit/20261109/l01-task2/completion.json`.

- `src/utils/llm.py` `LLMManager._complete_claude`: 독립 Bear(`complete_with(provider=ANTHROPIC)`)가 **Anthropic API 1회를 먼저** 보내고(총 시한 기본 12초·상한 20초 전부, 월 원장 예약·`api_max_tokens`·cooldown·예산 게이트는 종전 API 단계 그대로), API가 **가용성 실패**(`api_timeout`·`api_unavailable`·`api_auth_unavailable`·`api_http_error`(상태 코드 불문 — 크레딧 소진은 400 `invalid_request_error`로 온다)·API cooldown·전송 전 예산 차단)로 끝나고 **남은 시한이 4.0초 이상**일 때만 구독 CLI 1회(`billing_channel=subscription`, 원장 예약 없음)를 보낸다. 거절·신원 불일치·빈/잘린 200(`api_incomplete`)·`invalid_request`·취소는 CLI로 우회하지 않는다(종전 CLI→API 허용 규칙의 거울). CLI가 꺼져 있으면 API 결과를 그대로 돌려준다. 명시 `api_max_tokens` 없는 400 초과 요청은 어느 전송도 타기 전에 `invalid_request`. 모델(`claude-opus-5-5`)·effort low·출력 상한·시한 상한·cooldown 300초·`fallback_count`(이제 CLI 대체 계수) 의미 불변. 근거: Ultra 월 크레딧 USD200은 Claude API만 덮고 Claude Code CLI는 덮지 않는다(11/8 D1). 계획서의 `claude_transport_order` 설정 키는 두지 않았다 — 합법값이 하나뿐인 키는 소음이고 되돌림은 코드 롤백(배포)으로만 가능하다.
- `src/analytics/model_comparison_input.py` `operating_role_controls`: 봉투의 `bear_transport_order`를 운영 순서 `["anthropic_messages","claude_cli"]`로 적는다(생산자는 worker가 부착된 경우만 호출되며 운영은 worker 미설치·R1 OFF). 비교 runner/worker(`entry-independent-review-v1`)는 아직 CLI→API만 구현하므로 `model_comparison_wiring.current_profile_manifest`가 실제 생산자 제어를 `unsupported_bear_transport_order`로 **거부한다(fail-closed, 주석만 추가)**. 비교를 다시 켜려면 runner 이식(API 1차 PairSpec·worker 기대 제어)이 선행 과제이며 이번 범위 밖이다(R1 OFF 10/13~, 11/4 1쌍 실험 종료).
- `src/analytics/model_comparison_contract.py`(오프라인 증거 계약): `policy.bear_transport_order`가 역사적 CLI 1차와 현행 API 1차 **두 순서를 모두 해석**한다. 첫 시도 전송은 선언 순서의 첫 항목이어야 하고(`cli_primary_missing`/`api_primary_missing`), 두 번째 시도 인가는 첫 전송의 허용 실패 집합(`FALLBACK` / 새 `API_FALLBACK` + 전송 전 `blocked`)으로 갈린다. CLI 5.75초 성공 상한(`cli_success_after_deadline`)은 CLI 1차에만 적용하고 Bear 내부 11.5초·API 11.5초 경계는 그대로다. 보고 형식 불변.
- `config/default.yml`: `claude_cli_enabled` 주석을 운영 순서로 정정(값·키 변경 없음).
- `src/utils/claude_transport.py` `AnthropicAPIClient.complete`(독립 리뷰 1차 P1): 비정상 HTTP 상태의 **비JSON/비dict 본문**(프록시 HTML 502/503 등)이 불완전 200과 같은 `api_incomplete`로 분류돼 CLI 대체가 막히던 것을 상태 코드로 갈라 `api_http_error`(가용성 실패)로 올린다. 200의 비JSON은 종전처럼 `api_incomplete`. `billing_status`는 `unknown` 유지. **(독립 리뷰 2차 P1)** 같은 함수의 `ClientError`/`ValueError` 분기도 상태 수신 여부로 갈랐다: 응답 상태를 받기 전 연결 종료(`ServerDisconnectedError`, `request_sent=True`)는 `api_unavailable`, 비정상 상태의 본문 수신 실패(`ClientPayloadError`)는 `api_http_error`, 200의 본문 실패만 `api_incomplete`(대체 금지 유지). 전송 검사 3종 + 실제 클라이언트→CLI 연결 회귀 1종.
- `model_comparison_contract.py`(독립 리뷰 1차 P2 2건): API 1차의 '전송 전 차단' 인가는 `request_sent is False` 증명이 필수이고, 두 번째 CLI 시도는 Bear 내부 시한까지 4.0초 이상 남은 시점(`started_ms ≤ 7500`, `CLI_FALLBACK_FLOOR_MS`)에 시작해야 한다(`cli_fallback_below_time_floor`); 시작 시각이 없으면 `transport_timing_unknown`(unverified).
- 검사: `tests/test_claude_manager_routing.py` 전면 교체(API 성공→CLI 0·예약 1, 예산 차단→CLI 성공·예약 0·비용 null, 가용성 실패 6종→CLI 1, 비가용성 실패 5종·거절·잘린 200→CLI 0, 총 시한 불연장·CLI 잔여 시한, 4초 바닥, CLI 비활성, 취소 trail 보존, API 402 cooldown→CLI, CLI 429 cooldown, cap 400/800 경계), `tests/test_model_comparison_contract.py` API 1차 6케이스·비인가 8케이스·순서 거부, `tests/test_model_comparison_current_flow.py`·`test_model_comparison_wiring.py`(실제 생산자 제어 거부 + 레거시 고정 fixture)·`test_model_comparison_input.py`·`test_claude_review_consumers.py`. 독립 Codex 리뷰 1차(gpt-6-astra/**xhigh**, 제어 호출로 헤더 확인) P0 0·P1 1·P2 2 → 전부 반영 + 회귀검사(전송 비JSON 5종·실제 API 클라이언트→CLI 연결 3종·계약 차단 증명 2·4초 바닥 3·시각 결손 1). 관련 17파일 AWS 보조 실행 passed(격리 0). 2차 리뷰(xhigh) P0 0·P1 1(상태 수신 전 연결 종료→`api_incomplete` 오분류)·P2 0 → 반영. 3차 리뷰(xhigh, `7c2cb86c`) **P0/P1/P2 0**·조건부 병합 가능(WSL 전체·CI 조건). 실제 WSL 직렬 전체·PR은 [원장](docs/operations/execution-roadmap.md#l01-llm-credit-routing-20261108). 운영 미배포(배포는 별도 승인).

## 2026-11-08 — L01 Task 1 테마 탐지 허용 창 (소스 3파일, PR #349 병합 `a1331059`·운영 배포 11/9 01:24 인수 완료)

- `src/schedulers/kr_scheduler.py`: `run_theme_detection` 루프가 **거래일 06:30~16:45 KST**(`_theme_window_wait_seconds`, `is_kr_market_holiday` = 주말+KIS 동적∪fallback; 시계는 게이트 전용 `_theme_gate_now()` = `datetime.now(KST)` aware라 호스트 시간대와 무관하고 aware 입력은 KST로 환산) 안에서만 `detect_themes(force=True)`를 부른다. 창 밖에서는 다음 창 시작까지 대기(상한 1시간, 휴장일 갱신 재평가·진입 시 1회 INFO 로그), 15일 안에 거래일이 없으면 상한값으로 재평가. 주기(설정 `scan_interval_minutes` 10분)·공급자(gpt-5-mini)·프롬프트는 불변.
- `src/signals/sentiment/kr_theme_detector.py`(독립 리뷰 P1): 종목 센티멘트 병합이 `abs_impact`를 기존 항목과 비교한 **뒤** 1시간 만료 항목을 지우던 순서를, 병합 **전** `_prune_stale()`로 바꿨다. 창 밖 대기 뒤 첫 탐지에서 전날 `impact=8`(만료)이 새 `-7`을 가리고 삭제돼 종목이 사라지던 경계를 막는다. 1시간 안의 더 큰 절댓값이 유지되는 기존 계약은 그대로다.
- `src/dashboard/data_collector.py`(독립 리뷰 2차 P2): `/api/themes`가 `_themes`를 직접 읽어 탐지가 쉬는 야간·주말에 만료 테마가 남던 것을 `_fresh_theme_list()`(1시간 만료 적용)로 바꿨다.
- 소비자 동작(명시): `get_all_stock_sentiments`·`get_stock_sentiment`는 1시간 지난 자료를 제외하므로 창 밖(장 후 17:45 이후~익일 06:30 전)에는 스크리너 뉴스 가점·테마 대장주·재료 생애주기(`kr_screener.py`)와 보고·`/api/themes` 입력이 **결손(없음)** 이 된다. 결손을 0 심리로 바꾸지 않으며 08:20 배치 스캔·08:25 아침 보고는 06:30 이후 첫 탐지 결과를 본다. 리스크 한도·사이징·전략 산식·주문·청산 변경 없음. 장중 입력 갱신 주기는 그대로이고 야간·주말 갱신만 중단된다.
- 근거: 11/8 월 예산 원장 판독 — gpt-5-mini 테마 탐지가 24시간·주말 포함 10분 주기로 140회/일(11/7 토 140/140), 11/1~11/8 OpenAI USD8.24의 약 절반. 창 적용 시 거래일 약 62회·주말 0 예상(월 약 USD10 절감 추정, 배포 7일 뒤 원장으로 실측). 계획서 `docs/superpowers/plans/2026-11-08-llm-credit-routing.md` Task 1과 실행 원장 L01 항목은 문서 PR [#348](https://github.com/qwq-partners/qwq-ai-trader/pull/348)에 있다(이 변경의 기준 main에는 아직 없음 — #348 선병합).
- 운영(사용자 "둘 다 병합해"·"배포해"): 문서 PR #348 병합 `4f0cbb64` → 기능 PR #349 병합 `a1331059`(필수 verify·main Verify run42497715635 success) → WSL 드라이버 `--check`(운영 b127577c·pending 0·health OK) → 사전 스냅샷 01:09:53 → `--deploy a1331059` 01:09:57 시작, 서버 직렬 **10,569 passed / 2 skipped / 2 xfailed**(869.79초)·비밀 패턴 검사 PASS·롤백 0 → **01:24:53 KST 재시작 PID888110**, NRestarts 0 → `--postcheck` rc0(pending 0·실행원장 ready·루프 정체 없음) → 사후 스냅샷 01:27:38: 보호 48파일 변경 0·crontab 보존·KILL_SWITCH_KR·월USD100/log_and_continue·R1 OFF·Toss 0·evolved 미커밋 보존. 기동 저널 154줄 ERROR 0/Traceback 0/HTTP500 0/EGW 0, 브로커 연결·엔진 시작. **게이트 첫 동작:** 01:25:02 `허용 창 밖 — 305분 뒤 재개` 1회, 재시작 후 테마 탐지 LLM 호출 0(06:30 재개). 임시 키 2개(검증·배포)는 각각 작업 전용 파일에서 제거·재접속 거부·AWS shred. 영수증 `~/.local/state/qwq-task-audit/20261108/l01-task1/`.
- 검사: 신규 `tests/test_theme_detection_gate.py` 16건(창 경계 8·UTC/KST 동일 판정·aware 시계·루프 3·실제 탐지기 재개 경계 2·대시보드 만료 1). 기존 `tests/test_news_similarity_bootstrap.py::test_real_scheduler_emits_only_fresh_events`는 벽시계로 창 밖에 걸릴 수 있어 게이트 시계 `_theme_gate_now`만 거래일 장중으로 고정(검사 전제 분리, 제품 불변). 독립 Codex 리뷰(gpt-6-astra/high) 1차 P0 0·P1 1·P2 2, 2차 P0/P1 0·P2 2(대시보드 만료·호스트 시간대), 3차 P0/P1 0·P2 1(문서 표현: 소비자 만료 조건·시계 함수명) → 전부 반영, 3차는 코드 관점 조건부 병합 가능. 최종은 실제 WSL 직렬 전체 `verify.sh`.

## 2026-11-06 — R02-WEB-LABEL-NUMERIC 웹 리포트 검증의 숫자 포함 표기 경계 (소스 1파일, PR #346 병합 `b127577c`·운영 배포 11/7 00:15 인수 완료)

- `src/analytics/web_report.py`: `_digit_words`/`_check_text(words=)` — 인용한 출처 줄에 그대로 적힌 숫자 포함 표기(`S&P500`·`2차전지`·`10개`·`1세션`·`15:32`)는 그 표기 그대로일 때만 숫자 검사에서 제외한다. 순수 숫자·날짜는 제외 대상이 아니라 벗겨진 숫자(`3%`·`1조`·`10%`)는 종전처럼 값 풀(`fact_numbers`)로만 판정하고, 이어 붙은 변형(`S&P5000`·`12차전지`)·미인용 사실의 표기·부호 뒤집기는 계속 거절한다. 프롬프트·스키마·`PROMPT_VERSION`·저장 행·거절 진단·호출 횟수·시장 보고 검증 불변.
- 근거: 11/3~11/6 웹 12/12 `failed`(`unsupported_numeric` 11, `market_view.text` 9) vs 시장 보고 9/9 `ready`. 웹 숫자 풀이 값 표기만이라 프롬프트가 제시하는 라벨·보일러플레이트·관측 시각이 거절됐다. morning은 미국 지수 라벨 `S&P500` 때문에 구조적으로 거절(확정), midday/after 토큰은 본문 미저장으로 미확정.
- 숫자 표현(`10%`·`+1.20%`·`(-5.65%)`·날짜·순수 숫자)은 표기로 등록하지 않고 제거 경계 앞의 부호도 차단한다(독립 Codex 리뷰 P2: E 발췌 `10%`가 응답 `-10%`를 허용하던 퇴행 수정). 표기 뒤에는 공백·문장부호 또는 고정 조사 목록만 허용해 `11개`→`11개월`, `2차전지`→`2차전지주` 같은 단위 확장·합성어는 거절한다(3차 리뷰 P2, 합성어 거절은 알려진 상한). 새 `tests/test_web_report_label_numeric.py` 6건(전 거절→후 통과 2, 거절 유지 14사례, 조사 허용, 부호 없는 E 숫자의 부호 재작성 거절, 값 풀 무`500` 고정). 웹 3파일 31(신규 6+기존 25)·관련 묶음 passed(AWS 보조). 독립 Codex 리뷰 1·2차는 호출 변수 오류로 실효 gpt-6-astra/medium, 3차는 gpt-6-astra/high였음을 원장에 기록했다. 최종 소스 `ab79e3d5`는 실제 WSL 직렬 전체 10,553 passed/2 skipped/2 xfailed(rc0)·4차 리뷰(high) P0/P1 0을 통과했다.
- 운영: PR #346 필수 CI·main CI 통과 후 사용자 승인으로 WSL `--check → --deploy b127577c → --postcheck` 실행. 서버 직렬 10,553 passed·롤백 0, 11/7 00:15:09 KST 재시작 PID754080·postcheck rc0·보호 48파일/crontab/KILL/예산/R1·worker OFF 보존·기동 저널 오류 0. 자연 수락은 다음 거래일 07:40 web 슬롯에서 확인한다. 독립 리뷰·WSL·PR·배포는 [원장](docs/operations/execution-roadmap.md#r02-web-label-numeric-20261106).
- 같은 세션 11/6 도래 영수증: 시장 보고 3슬롯 ready/API accepted, O02 09:34 정리 rc0·deleted=true, `signal_events` 새 222행 전부 G1 차단·경계 id 19454. 설정·매수 중지·월USD100·R1/worker OFF 불변.

## 2026-11-06 — T03 완료 인계 판독 (문서 전용, 소스 변경 0)

- PR #344 main CI success로 문서 영수증 마감. 11/3 id 18706 이후 `signal_events` 새 526행은 전부 intraday G1_regime(bear) 차단·passed 0이라 E02-RR/E01 입력 0, 판독 경계 id 19232(11/5 14:58:25). 현금 0.52%·KILL_SWITCH_KR·운영 `fa72a099` 불변, 11/6 07:40 보고·09:34 O02는 WAIT. 남은 수급 경계 2건은 새 자연 영수증 전까지 코드 변경 없음. [원장](docs/operations/execution-roadmap.md#t03-theme-supply-missing-20261105).

## 2026-11-05 — T03-THEME-SUPPLY-MISSING 테마 수급 미관측/실제0 경계 (소스 1파일, 운영 fa72a099 배포·인수 완료)

- `src/strategies/kr/theme_chasing.py`: 외국인/기관 순위 캐시에 없는 종목과 공급자 수량 검증 실패 행(`_supply_proof` None)은 `Signal.metadata.indicators`의 `foreign_net_buy`/`inst_net_buy`에 None(미관측)으로 전달한다. 종전에는 캐시에 다른 종목만 있어도 0이 전달돼 검토기가 수급 관측값으로, entry LLM이 `balanced`로 읽었다. 관측된 0·음수는 그대로 전달하고 두 측은 독립이다. 보너스/감점 산식(미관측은 0으로 비교)·임계값·전략 설정·소비자 코드는 변경 없음.
- 새 `tests/test_theme_supply_missing.py`: 실제 `generate_signal`→metadata→`cross_validator`/`entry_llm_context` 경로를 가짜 순위 목록으로 구동해 수정 전 결함(0 전달·balanced)을 재현하고 수정 후 미관측 None·관측 0/음수 보존·한쪽 관측 독립·기존 결손 감점 1단계를 고정한다. 관련 199 passed·격리 0. 독립 Codex(gpt-6-astra/high) 리뷰 P0/P1 0·P2 문서만.
- `theme_chasing`은 `enabled:false`·배분 0%라 현재 운영 신호에는 영향이 없고 선정·주문·순수익을 바꾸지 않는다. 설정·매수 중지·월USD100/log_and_continue·R1/worker OFF·Gemini 차단 유지. 실제 WSL/PR #343/main/서버 직렬 전체 모두 10,547 passed·격리0·비밀검사 PASS. 운영 `fa72a099` 23:08:45 재기동·PID645724, 기동170초 postcheck rc0·초기 ERROR/Traceback/KIS 거절0·보호48파일/crontab/evolved/KILL·월USD100/R1·worker OFF 보존. 해당 기동 구간 인수이며 순수익 개선 근거가 아니다. [원장](docs/operations/execution-roadmap.md#t03-theme-supply-missing-20261105).

## 2026-11-05 — T03 KIS 원장 조회 소유권 경계 (운영 f5c9e6c8 배포·인수 완료)

- `src/utils/kis_rate_limit.py`: 원장 입장 task만 해제하도록 소유권을 기록한다. stale 해제 뒤 전체 가드를 재검사해 최소 입장 간격 우회를 막고, 이전 응답·중복 해제가 후속 요청을 풀거나 간격 기준을 옮기지 않는다.
- `src/execution/broker/kis_kr.py`: GET 시도 finally에서 소유한 대기를 정리한다. 취소는 전파하며 입장 대기자의 취소가 다른 요청을 해제하지 않는다. 기존 헤더 도착 시 해제와 네트워크 오류 재시도 전 해제는 유지한다.
- 실제 브로커·리미터/가짜 HTTP 검사의 실패 재현 뒤 관련 12파일 199 passed, 격리 0·문법/diff/비밀패턴 PASS. 기존 원장 응답 fixture는 소유자 작업에서 응답하도록 정정했다. 독립 Opus5.5/high 리뷰 P0/P1 0·P2 보완 뒤 관련 2파일 38 passed(새 루프 밖 해제/정상 소유자 응답 양성 대조 포함). 실제 WSL 직렬 전체10,545 passed/2 skipped/2 xfailed·격리0·비밀검사 PASS(스냅샷cdebeec1, tree f2426a8b). 통합 상태는 [원장](docs/operations/execution-roadmap.md#t03-kis-ledger-ownership-20261105)을 따른다.
- PR #341/main CI와 WSL 정본 배포의 서버 직렬 전체 모두 10,545 passed. 운영21:20:25/PID609787, 기동179.10초 시 명시 인수30/30 PASS·초기 ERROR/Traceback/KIS 거절0·보호48파일/crontab/evolved/KILL/월USD100/R1·worker OFF 보존. 초기 구간 결과이며 과거 거절 인과·영구 복구는 미확정이다. 완료 문서로 재배포하지 않는다.
- 모든 호출 한도·간격·stale 10초·HTTP 시한·재시도·거래 설정은 그대로다. 기존 stale 정책의 최초 요청 중첩 가능성, 입장/실제 전송 시각 차이는 남는다. 송신 후 취소/예상 밖 종료도 서버 처리가 끝났음을 보장하지 않아 후속 요청과 중첩될 수 있다. 오늘 자연 KIS 거절의 실제 원인이나 선정·순수익 개선을 증명한 것은 아니다.

## 2026-11-05 — E04 누적 소스 운영 배포·인수 지적

- PR #339 병합 main `4117371c`를 실제 WSL 정본 절차로 배포했다. WSL/PR/main/서버 검증 모두10,529 passed·격리0·비밀검사 PASS. 운영08:00:26 재기동·PID579455, 보호48파일/crontab/evolved/KILL·월USD100/log_and_continue·R1/worker OFF 보존.
- 기동177.57초 시 broker/recovery/pending 정상이나 초기 KIS 시세 요청 한도 거절2건이 있어 엄격한 거절0 인수는 미충족이다. 이후 기존 집계의 HTTP성공/추가 거절0을 확인했으며, 원인·데이터 완전성·개별 복구를 단정하지 않고 `completed_with_findings`로 남긴다. 추가 API시험·재시작·제어 변경 없음.
- 07:40 시장 보고는 검증 본문/API accepted, 웹은 `unsupported_numeric @ summary[0]` 안전 진단을 저장했다. O02 11/4 사전점검 영수증은 미확인, 기존 정리 일정은 유지한다. 상세·후속은 실행 원장 참조.

## 2026-11-05 — E04 완료 조건 결정·누적 소스 배포 준비

- PR #338 병합(main `4d0f2ad2`, tree 동일). 기존400 절단/800 timeout은 상한·시한·모델 변경의 근거로 부족하므로 현재 제어와 hold 경계를 유지한다. 완료 조건 결정 자체의 추가 실호출·런타임 수정 없음.
- 병합 main CI에서 저장소 경합 차단을 일 상한 차단으로만 기대한 테스트가 실패했다. 실제 SQLITE_BUSY를 합성으로 재현해, 미완료 슬롯의 전역 상한과 writer 경합의 전송 전 차단을 별도 검사로 고정했다. 테스트2파일만 변경하며 잠금 대기·시한·예산·재시도는 그대로다. 원 CI의 하위 예외는 없어 당시 원인은 미확정으로 유지한다.
- 경합 검사 관련206건·독립 Astra/xhigh 리뷰0지적·새 통합본 실제 WSL 직렬 전체10,529 passed/2 skipped/2 xfailed·격리0·비밀검사 PASS. 과거 실패 CI를 통과로 바꾸거나 과거 전체 검증을 반복하지 않았다.
- 사용자 운영 배포 승인에 따라 `a399c297` 이후 누적 journal 진단·E04 명시 실행/정책/취소 증거 경로의 고정 SHA 배포를 준비한다. 실제 인수·보호 지문·NEXT는 실행 원장 `e04-completion-deploy-20261105`를 따른다.

## 2026-11-05 — E04-BEAR-TIMEOUT-EVIDENCE (취소 상태의 제한된 보조 기록)

- Bear API 진단의 직접 취소/외부 timeout에서 검증된 전송 상태 네 필드만 선택적 `timeout_observation`으로 전달한다. 실제 가드·어댑터와 합성 HTTP/임시 원장으로 재현하며 원문·사용량·비용·신원은 새 객체에 넣지 않는다.
- 새 합성42건 포함 관련218검사·독립 최종 리뷰0지적·실제 WSL 직렬 전체10,526 passed/2 skipped/2 xfailed, 격리0·비밀검사 PASS. 최종 소스 전체는1회이며 과거 완료 검증 반복 없음.
- 실패/의견 없음·unknown 정산·중단·소비표식·시한/재시도 규칙은 그대로다. 실제 호출·과거 영수증 보충·운영 설정/매수 중지 변경 없음. 검증·리뷰·현재 상태는 실행 원장 E04-BEAR-TIMEOUT-EVIDENCE 참조.

## 2026-11-05 — E04-BEAR-COMPLETION-REVIEW (기존 영수증·코드 정적 판독)

- PR #337 고정 HEAD 병합(main `7bbad4f3`, PR/tree 동일). 400 절단2건·800 timeout1건으로 완료 조건과 관측 한계를 정리했다. 설정/시한 변경·추가 실호출·검증 재실행 없음.
- NEXT는 기존 취소 예외의 허용된 상태를 진단 영수증으로 전달할 수 있는지 합성으로 확인하는 E04-BEAR-TIMEOUT-EVIDENCE다. 800 효과·실제 비용은 미확정이며 기존 unknown은 보존한다. 상세는 실행 원장/검토 문서 참조.

## 2026-11-05 — E04-COMPARISON-POLICY-LIFECYCLE (WSL/PR CI10,484검사·승인 제한 진단 판독 완료)

- PR #336을 고정 HEAD로 병합(main `aa29b636`). 기존 비교 정책·과거 행·공유 월 예산을 보존하는 실험별 명시 등록과 전역/실험별 이중 상한을 추가했다. 정책 payload/역사 바이트·월 예산 소스는 유지하며 손상/미등록 소유권은 차단한다.
- 승인된 API400→800 진단은 11/5 00:00 KST 2시도 뒤 중단: 400은 max_tokens/known(추정USD0.017144), 800은 고정5.75초 시한 초과/월 예약 unknown. 클라이언트 종료·과거 행/설정/KILL 보존·재시도0. 800 효과와 총비용은 미확정이며 운영 승격/시한 변경 없음. 상세·NEXT는 단일 원장 참조.

## 2026-11-04 — E04-BEAR-API-CAP-PREP (구현·176 관련/최종 실제 WSL 10,442 검사·독립 리뷰 완료, 실호출 미승인)

- 같은 Bear API 입력/모델/low effort/5.75초에서 출력 상한400/800만 비교하는 별도 준비 경로. 기존 단일 시도 가드·Claude 어댑터를 재사용하며 Bull/CLI/운영 비교 흐름·설정은 불변이다.
- PR CI에서 기존 코어 지표 검사의 시각 의존 실패를 재현했다. 테스트만 시각을 고정하고 점심 가점+5와 지표 결손 -8/-2를 별도로 정확히 확인한다(관련31검사, 운영 점수 규칙 불변).
- 공유 원장에는 이전 실험의400 정책이 고정돼 있어 새 정책과 충돌한다. 이를 읽기 전용으로 확인하고 차단하며 초기화·예산 분리로 우회하지 않는다. 구현/검증 상태와 NEXT는 원장 `#e04-bear-api-cap-prep-20261104` 참조.

## 2026-11-04 — E04 제한 실호출 인수 1쌍 실행·판독 (문서 전용, 소스 변경 0, 운영 불변)

- 사용자 승인(창 11/4 17:00~17:45 KST, 고정 `b71d6828`, 4시도·400토큰·USD 0.50)으로 `scripts/ops/model_comparison_acceptance.py run` 1쌍 실행 → `completed_with_findings`: 양 arm hold(Bear 구독 CLI `cli_timeout` 5.75s → API 대체 `finish_reason=max_tokens`/400 → `api_incomplete`), Claude 두 시도 `claude-opus-5-5` 신원 verified, Bull `gpt-5-mini-2025-08-07`, 추정비 USD 0.018, 이 쌍 예약 3건 known·10월 unknown 336 불변, 전송/worker 종료·잔존 프로세스 0.
- 17:00 cron 1차는 비공개 래퍼가 `__main__` 없는 모듈을 `python -m` 으로 불러 호출 0 으로 끝났고(저장소 코드 아님) 같은 창에 같은 쌍을 재실행했다. 1쌍·양 hold 는 모델 우위·순수익 증거가 아니며 새 쌍 재시도 없음. 원장 `#e04-acceptance-runner-20261103`.

## 2026-11-03 — E04 인수 실행기 run 경로 설정·인수 기준 수정 (실호출·배포 없음)

- `src/analytics/model_comparison_acceptance.py`: CLI `main` 이 `LLMConfig.from_env()`(월 예산 None → 공유 원장 미개방 → run 이 항상 `shared_monthly_ledger_unavailable` rc 2) 대신 새 `load_operating_llm_config()`(`.env` 빈 키만 채움 + `load_effective_config()` 병합 YAML → `LLMConfig.from_config`, 월 예산/원장 경로 없으면 `operating_llm_budget_config_missing` 거절)로 제어·공유 월 원장을 연다. prepare/run 모두 같은 로더(오늘 prepare 지문 `825cbf97…` 과 동일 controls 확인).
- 인수 기준: `MonthlyBudgetLedger.status().unresolved_count` 는 월 필터 없이 `unknown` 전체를 세고(운영 2026-10 unknown 336건) 운영 봇과 공유하는 원장이라 동시 호출로도 움직인다 → 절대값/전후 차이 대신 **이 쌍의 시도 중 예약 토큰이 있는 것(API 과금) 전부가 `known`/`known_reconciled`** 인지로 판정(finding `ledger_unresolved_attempt:<attempt_id>:<state>`). 전체 건수 전후는 `ledger_status_before`·`ledger_unresolved_delta` 참고값으로만 영수증에 남긴다(Codex 1회차 P2 반영). 과거 unknown 은 해제하지도 사유로 세지도 않는다.
- 검사: `tests/test_model_comparison_acceptance.py` — 사전 unknown 1건이 있는 원장에서 1쌍 `finished`·finding 0(전후 1→1·토큰 3개 known), 다른 호출의 unknown 추가/과거 unknown 대사는 결과 불변·이 쌍의 unknown/pending 토큰은 finding, 운영 설정 로더의 예산·경로·정책·모델 값과 4가지 결측 거절. 관련 묶음 결과는 원장 참조. 실호출·운영 배포·설정 변경 없음.

## 2026-11-03 — E04 제한 실호출 인수 실행기 (실제 WSL 10,391 passed, PR 참조; 실호출·R1·운영 worker 활성화 없음)

- 새 `src/analytics/model_comparison_acceptance.py` + 진입점 `scripts/ops/model_comparison_acceptance.py`: `prepare`(생산자 제어→현행 manifest 동결, 고정 범위 `pairs_per_day=1·daily_attempt_cap=4·max_output_tokens=400·experiment_usd_ceiling="0.50"·valid_from=valid_until=승인일`, 승인 요청서 `approved_by=null`, 입력 사양+공통 입력 지문; 호출 0) / `run`(승인자·같은 KST 날짜·manifest 지문 일치·worker 전용 owned 전송·`deadline_seconds≤600` 검사 뒤 `assemble_comparison_worker` 로 조립한 worker 에 봉투 1개 offer → 실행별 영수증 `receipt-<decision_id>.json`(프롬프트·응답·공통 입력 본문 키 제거) → 자기 소유 전송 종료). 인수 통과(`finished`)는 결과 행 저장만이 아니라 baseline·candidate 두 arm 의 검토 판정 approve/reject·판정 차단 사유 없음·원장 unresolved 0·worker drained·소유 전송(Claude CLI/API·OpenAI 세션) 종료까지 맞아야 하며 아니면 `completed_with_findings`(CLI 종료 코드 1). 영수증이 있는 디렉터리의 재실행은 전송 접촉 전에 거부한다(실패·불명을 같은 승인으로 재시도하지 않음). `install_from_env`/`_raw_clients`/R1 manifest 는 그대로다. `neutral_sizing=None`(엔진 사이징 문맥 없음 → runner 사유 `neutral_sizing_missing`).
- 검사: `tests/test_model_comparison_acceptance.py` — 고정 범위·호출 0·원문 미기록, 후보 변수 1개·안전한 실험 ID 강제, 미해결 운영 모델 거절, 전송 접촉 전 거절(승인 없음·공유 전송·시한 범위·manifest 변조·입력 파일 교체·서명자 불일치·재준비/재실행), 승인 창 밖 fail-closed 영수증, CLI 시한→API 대체 1쌍 완료(예약 3·구독 1·영수증 정화·전송 종료·승인 서명), CLI 성공 시 API 0·예약 2, 미래 fixed_at 정상 거절, 저장 완료≠인수 통과(신원 미검증·후보만 실패·Anthropic/OpenAI 세션 미종료·시한 초과 뒤 완료 → `completed_with_findings`). 실제 공급자 호출은 없으며 실행은 별도 사용자 승인 뒤에만 한다. 원장 `#e04-acceptance-runner-20261103`.
## 2026-11-03 — 관측 저널 종료 실패 진단 `close_diagnostics` (실제 WSL 10,370 passed, PR 참조, 운영 미배포)

- `src/analytics/entry_observation_journal.py`: `close()`가 오류를 기록한 채 결과를 돌려줄 때(`journal_close_timeout`이 대표 사례, `journal_writer_failed`·`journal_record_rejected_or_queue_full` 포함) result에 `close_diagnostics`{accepted_records, persisted_records, queue_pending, writer_alive, bytes_written, close_timeout_seconds, close_elapsed_seconds, sealed_at}를 추가한다(순간 관측값, `persisted_records`는 fsync 확인과 별개). 성공 result 키 집합 불변, 취소(`journal_shutdown_cancelled`)는 예외를 그대로 전파해 진단을 회수하지 않으며, 이 경로는 로그 sink를 기다리지 않음(독립 리뷰 P1 반영). `tests/test_first_scan_volume.py` 실패 메시지를 명시 JSON 문자열로 바꿔 pytest repr 생략으로 진단이 잘리지 않게 했다(2회차 P2). 11/2 WSL 1차의 `journal_close_timeout`이 persisted 4,300 외 계측 없이 끝나 원인을 가를 수 없던 공백 보완. 시한·skip·수집 한도는 바꾸지 않았고 원인 판정은 다음 실패 때 이 값으로 한다.
- 검사: `tests/test_entry_observation_journal.py` 시한 초과 진단 필드 집합·성공 형태 유지. 규약 문서 `docs/research/current-engine-selection-entry-protocol-2026-09-30.md` 원장 close 절 갱신.
## 2026-11-03 — 운영 배포 a399c297 (cfc9bc20→a399c297 누적, 01:29:44 KST 기동)

- 사용자 승인(1안 01:30~05:30)으로 WSL 정본 `deploy_lightsail.sh --check/--deploy/--postcheck` 수행. 서버 전체 verify 10,367 passed / 2 skipped / 2 xfailed(848.89초), 재시작 PID 346880·NRestarts 0, postcheck rc 0(KIS 오류 0·pending []·원장 ready), 롤백 없음.
- 보존: 운영 tree = 후보 tree, 보호 48파일·crontab·evolved_overrides(미커밋)·KILL_SWITCH_KR·Toss disabled·O02 timer 그대로. 비교 worker 미설치(env 게이트 부재), R1 OFF, 매수 중지·배분·예산 정책 불변.
- 포함 변경: E04 비교 계약/과금 채널/Claude 어댑터/현행 흐름/worker 조립(모두 비활성), E02-CORE-INDICATORS 코어 지표 전달, R02-WEB-REJECTION-DIAGNOSTICS 웹 거절 진단. 자연 슬롯 발송·웹 거절 자연 기록·코어 지표 운영 효과는 WAIT. 영수증 `~/.local/state/qwq-task-audit/20261103/deploy-prep/`.

## 2026-11-02 — R02-WEB-REJECTION-DIAGNOSTICS: 웹 분석 검증 거절의 안전한 사유 코드·필드 경로 영속화 (실제 WSL 10,367 passed, PR 참조, 운영 미배포)

- `src/analytics/web_report.py`: `validate_web_analysis`/`_check_text`가 `ValueError('문장')` 대신 시장 보고와 같은 `AnalysisValidationError(code, field)`를 올린다(ValueError 하위 → 기존 호출자 호환). 코드는 고정 11종(`invalid_json/invalid_schema/invalid_stance/invalid_item/invalid_evidence/invalid_prose/too_long/recommendation_vocabulary/unsupported_date/unsupported_numeric/unsupported_latin`), 필드는 스키마 경로 고정 집합(`summary[0..3]`, `issues[0..3].title|event|impact|counterpoint|watch|evidence_ids`, `market_view|sector_view|macro_view(.text|.evidence_ids)`, `outlook(.base|.upside|.downside|.evidence_ids)`, `checklist[0..4]`, `headline/stance/response` 등).
- `_web_validation_diagnostic()` 허용 목록으로 걸러 `prepare_web_report`가 실패 행 metadata에 `validation_code/validation_field`를 추가한다(사건 미인용 `no_event_cited/issues`, 미분류 예외 `composition_failure/response`). 로그는 예외 유형·코드·경로만. 통과 행 metadata·`reason`·status·대체 본문·호출 횟수·claim/동결 정책 불변. 과거 행은 진단 없이 그대로 읽힌다(추정 없음). 스키마 변경·마이그레이션 없음.
- 검사: `tests/test_web_report_rejection_diagnostics.py`(거절 13종 코드/경로·응답 본문 비포함, 색인 경로·JSON 오류, 허용 목록 위조 거부, 실패 행 영속·재오픈 조회·sentinel 비유출·호출 1회, 미분류 예외 고정 폴백, no_event/validated 형태 유지, 과거 행). 11/2 실제 웹 실패 3건의 원인은 원응답이 없어 여전히 미확정이다. 원장 `#r02-web-rejection-diagnostics-20261102`.

## 2026-11-02 — E02-CORE-INDICATORS: 코어 리밸런싱 BUY 신호에 선정 당시 지표 전달 (PR #329, 실제 WSL 10,347 passed, 운영 미배포)

- `src/core/batch_analyzer.py`: 모듈 헬퍼 `core_signal_indicators()` 추가. `execute_core_rebalance` 의 즉시 매수·pending 저장(`pending_core_buys[].indicators`)·재시도 신호가 `Signal.metadata["indicators"]` 로 후보의 기존 지표(MA/close/변동성/거래대금/EPS/BPS/시총·PER/PBR·5일 수급)를 전달한다. PER/PBR 유니버스 센티널 0.0→None, 수급은 측별 관측 일수 ≥1 일 때만 유효 evidence 합 `*_5d_observed` 를 소비자 키 `foreign_net_buy/inst_net_buy` 에 싣고 아니면 None, `supply_window_days=5`·`indicators_source` 기록. 새 dict 로 복사(후보와 비공유), Decimal→float, 직렬화 불가 값 None. 구 pending 항목(지표 없음)은 그대로.
- `src/signals/screener/core_screener.py` `_enrich_supply_demand`: 레거시 5일 합계(점수 입력)는 그대로 두고, 응답 뒤 잡은 기준시각으로 `valid_evidence` 를 통과한 값만 더한 `*_5d_observed` 와 `*_5d_observed_days` 를 추가. 원천이 미관측 일자를 0 으로 채우거나 중복 충돌에서 숫자만 남기는 것을 "관측 순매수" 로 승격하지 않기 위함(독립 리뷰 1·2회차 P1).
- `src/core/entry_llm_context.py`: 수급 metric 에 `window_days`(요청 창)·`observed_days`(실제 관측 일수)·`partial`(창보다 적은 부분 합 여부)·`source` 추가(없으면 None), 지시문에 창/부분 합 구분 문장. 스키마 `entry-llm-input-v1` 의 기존 키는 불변. 헬퍼는 측별 관측 일수를 소비자 키 `foreign_net_buy_observed_days/inst_net_buy_observed_days` 로도 적는다(독립 리뷰 3회차 P2).
- 효과: 11/2 실측과 같은 73점 코어 후보가 크로스검증에서 `-8`(ATR·PER·PBR·수급 결손) 대신 `-2`(ATR 결손)로 평가된다(합성 재현: origin/main 65 → 수정본 71). 불리한 지표(적자+고PBR -10)는 그대로 감점되고, 감점 규칙·문턱·core 배분 0%·현금/매수 중지·주문 경로는 변경 없음. 실제 거래 효과·순수익 개선은 입증되지 않았다.
- 검사: `tests/test_core_signal_indicators.py`(헬퍼 계약·E2E 생산자→크로스검증·불리 지표 비무력화·부분/빈 지표·pending 저장/재시도·스크리너 관측 일수·미관측 수급·LLM 입력 창/출처). 원장 `#e02-core-indicators-20261102`.

## 2026-11-02 — E02-RR/E01 자연 입력 판독 (문서 전용, 소스 변경 0)

- 11/1 17:42:10 KST 이후 `signal_events` READ ONLY 집계: 새 2행 = 코어 리밸런싱 011200 한 신호(G2 지표결손 -8/패널 +10 → G5 가용 현금 부족). rr_context target·수량·판단 null, 비교쌍 0. 장중 75+ 후보(최대 9)는 스케줄러 `가용현금=0` 제외로 엔진 미도달, 배치 SEPA/VCP는 하락장 차단. 실행 제약 상태로 분류, 선정 실패·수익률 0으로 해석하지 않음.
- 팀 심의 Bear(운영 cfc9bc20) 48건: CLI 9 성공·33 시한·6 불완전 → API 39 대체, 시도 지연 합 중앙값 12.8초. 2거래일 표본이라 시한·모델 변경 근거로 쓰지 않음.
- 11/2 보고: Telegram 3건 수락, market morning `unsupported_date`·web 3/3 `invalid_output`(웹 경로는 거절 사유 미기록 → 원인 재현 불가, 수정은 별도 승인). 운영·설정·매수 중지·R1 OFF 불변. 원장 `#e02-e01-readout-20261102`.

## 2026-11-02 — E04 worker 클라이언트 조립 경로·생산자 현행 프로필 발행 (PR #326 후속, 운영 worker/R1 OFF)

- 새 `src/analytics/model_comparison_wiring.py`: `ComparisonTransports`(호출자가 만든 raw OpenAI/Claude CLI/Anthropic API 전송과 소유권 플래그), `ComparisonActivationApproval`(실험 ID·동결 manifest sha256·KST 날짜 창·전송 집합·승인자 — 파일/환경변수에서 자동 생성 없음), `current_profile_manifest`(생산자 `operating_role_controls`에서 현행 GPT/Claude 프로필 manifest를 동결: 요청 모델만, CLI 시한 `min(8, 내부/2)`, API 대체 채널 api, 기본 `enabled=False`, `validate_profile` 검사), `build_comparison_runner`(Gemini 인스턴스 없이 현행 흐름 조립), `assemble_comparison_worker`(승인·지문·날짜·전송 집합이 전부 맞을 때만 worker 조립·시작·attach, 실패는 소유권 이전 전).
- `SingleAttemptAdapter(gemini=None)` 허용(Gemini 요청은 전송 전 `provider_disabled`), worker `_owned_transports`. 독립 리뷰 반영: worker 전용 전송만 조립(공유 전송 거부, 루프 교차 세션 방지), 승인 창⊇policy 창 강제(승인 만료 뒤 가드가 새 전송 차단), manifest 최상위 `max_input_age_seconds`·`pairs_per_day`(일별 보고 계약·지문 포함). `install_from_env`/`_raw_clients`의 무조건 거부·R1 OFF·Gemini 차단·설정·매수 중지는 불변이며 실제 CLI/API 호출은 없다.
- 합성 E2E: 실제 `CrossValidator._offer_comparison` 발행 → 조립된 worker 수락 → Bull 2·CLI 1(허용 실패)·API 1 → 가드 예약 3(구독 0) → `inspect_pair` 복구·동일 봉투 재실행 재전송 0. [원장](docs/operations/execution-roadmap.md#e04-worker-wiring-20261102) · [계획](docs/superpowers/plans/2026-11-02-worker-wiring.md) · [검토](docs/reviews/engine-comparison-contract-2026-11-01.md#worker-wiring).

## 2026-11-01 — E04 현행 독립 검토 판정·Bear CLI→API 상위 비교 흐름 (PR #325 후속, worker 비활성)

- `PairSpec.review_policy`(`legacy-single-opinion-v1` 기본 | `entry-independent-review-v1`), `bear_internal_timeout_seconds`, `bear_cli_timeout_seconds`, `bear_api_fallback`(명시 API 채널 Claude 제어)을 추가했다. 기본값은 스냅샷에서 생략해 역사적 GPT/Gemini manifest·행은 바이트 동일하다. 프로필 규칙은 `PairSpec.validate_profile`로 분리해 worker init이 같은 검사를 쓴다.
- 현행 정책 arm: 양쪽 신원 인증(요청 모델 정확 일치 또는 계약 v2 공식 snapshot)된 성공 의견이 있어야 approve/reject(strict False), 아니면 `hold`. 파싱 의견만의 `policy_verdict`와 근거까지 본 `verdict`를 분리하고 단일 모델 폴백 체인을 금지하며 hold는 sizing 재생을 하지 않는다(`unavailable_policy=hold_blocks_entry`). 레거시 arm 형식·의미는 그대로다. `report_pairs` 요약에 `hold` 계수를 더했다.
- 러너 `_bear_role`: CLI 단일 시도(`pair:bear:0`, 시한 ≤ min(8, 내부/2)) 뒤 운영 `complete_with`와 같은 허용 실패 종류(`cli_unavailable/cli_timeout/cli_rate_limited/cli_auth_unavailable/cli_incomplete`)에서만 내부 예산의 **남은 시간**으로 API 단일 시도 1회(`pair:bear:1`). 거절·신원 불일치·정책 위반·가드 차단·취소·시한 소진은 API 0회. 각 시도는 가드 1회 호출·별도 영수증이고 최종 Bear 의견은 마지막 시도 1회만 계수한다. 채널별 Claude 어댑터(`claude_adapter`/`claude_api_adapter`)는 claim 전에 확인한다.
- worker: 새 프로필 키가 있는 manifest를 init에서 검증하고 `_spec`에 전달하며, 현행 프로필이면 봉투를 생산자 `operating_role_controls()` 계약(Bull/Bear 제어 채널 제외·공통 재시도/strict·Bear 재시도/내부 시한/전송 순서, 레거시 폴백 체인 제외)으로 대조한다. `_raw_clients()`/`install_from_env` 활성화 거부·R1 OFF·Gemini 차단·설정·매수 중지는 불변이며 실제 CLI/API 호출은 없다.
- 검증·독립 리뷰·실제 WSL·PR 상태는 [원장](docs/operations/execution-roadmap.md#e04-current-flow-20261101) · [계획](docs/superpowers/plans/2026-11-01-current-review-flow.md) · [검토](docs/reviews/engine-comparison-contract-2026-11-01.md#current-flow).

## 2026-11-01 — E04 Claude 단일 시도 어댑터 (PR #324 병합 후속, 운영 비활성)

- PR #324는 이미 main `6261c323`에 병합됐고 main CI run41299009048 10,200 passed / 2 skipped / 2 xfailed를 확인했다(반복 병합 없음). 운영 재배포 없음.
- `src/analytics/model_comparison_claude.py` `ClaudeSingleAttemptAdapter`: raw `ClaudeCLIClient`(subscription)/`AnthropicAPIClient`(api) 하나만 감싸 채널을 전송 클래스에서 선언하고, 요청 채널 불일치·비Claude 모델·temperature/seed·low 외 effort는 공급자 호출 전 거절한다. dispatch 1회·호출자 시한만 전달·월 예약/정산 없음(가드 소유)·LLMManager 비사용. 구독은 `settlement=subscription`/비용 None/표시 추정비만, API는 기존 측정 규칙. 신원 미확인·거절·불완전 출력·timeout·취소는 그 상태 그대로 남긴다.
- runner: `PairedComparisonRunner(claude_adapter=…)` 선택 주입, `RoleControls.billing_channel`(기본 api)·`temperature=None`(Claude만)·`PairSpec.bear_empty_retries`(Claude Bear 0 명시) 추가, Bear만 Claude 허용(Bull·폴백은 역사적 의미 유지), 구독 시도를 API 합계에서 분리(`subscription_attempts`·사유). `ComparisonRequest.temperature`는 None 허용. worker 활성화 거부·R1 OFF·Gemini 차단·설정·매수 중지 불변.
- 검증·독립 리뷰·실제 WSL·PR 상태는 [원장](docs/operations/execution-roadmap.md#e04-claude-adapter-20261101) · [계획](docs/superpowers/plans/2026-11-01-claude-single-attempt-adapter.md) · [검토](docs/reviews/engine-comparison-contract-2026-11-01.md#claude-adapter). 실제 CLI/API 호출·worker 연결·유료 비교 활성화는 포함하지 않는다.

## 2026-11-01 — E04 비교 호출 경계의 전송 채널 소유권 (PR #323 병합 후속)

- PR #323(공식 GPT snapshot 신원 v2)을 main `c022ef36`으로 병합했다(main CI 10,183 passed / 2 skipped / 2 xfailed). 17:03 이후 새 `signal_events` 0행이라 E02-RR/E01 판독은 WAIT다.
- `ComparisonRequest.billing_channel`(api|subscription)을 추가했다. 구독 전송은 일 슬롯·요청 지문만 소비하고 공유 월 원장을 예약·정산하지 않는다(운영 LLMManager의 Claude CLI 시도와 같은 소유권). 구독 요청은 어댑터가 `billing_channel="subscription"`을 명시 선언해야 전송되고(미선언·다른 선언은 전송 전 거절, `SingleAttemptAdapter`는 api 선언·구독 요청 거절), 채널과 정산이 다르면 `comparison_billing_channel_mismatch`로 거절하며 API 예약은 unknown으로 남긴다. 일별 보고는 구독 시도를 `subscription_attempts`로 분리한다. 정책 `adapter_contract`는 v2로 올려 구버전 정책 원장은 fail-closed 된다.
- 독립 리뷰: Opus5.5/high APPROVE(P2 4)·Codex Astra/high 7회 재리뷰 끝 P0/P1/P2 0. 실제 WSL·AWS 직렬 전체 각 10,200 passed / 2 skipped / 2 xfailed(HEAD 9bb227bc). 실제 Claude 어댑터·worker 연결·R1 활성화·운영 배포는 포함하지 않는다. [원장·검증·NEXT](docs/operations/execution-roadmap.md#e04-guard-billing-20261101) · [계획](docs/superpowers/plans/2026-11-01-comparison-guard-billing-channel.md).

## 2026-11-01 — E04 공식 GPT snapshot 판독 v2

- 오프라인 비교 계약 v2에서 공식 GPT mini alias→날짜형 snapshot 관계만 명시적으로 인정한다. v1 출력·판정은 보존하고 각 시도의 exact/documented_snapshot/unknown/mismatch를 구분한다.
- 원래 요청/응답 이름, 실패 상태·시간·비용 경계는 유지한다. 실제 worker/모델 설정·매수 중지는 변경하지 않는다.
- [PR #322 병합·후속 검증·NEXT](docs/operations/execution-roadmap.md#e04-snapshot-identity-20261101), [사용법](docs/reviews/engine-comparison-contract-2026-11-01.md#offline-contract-v2).

## 2026-11-01 — E04 현행 GPT/Claude 오프라인 비교 계약

- 현재 entry 독립 검토의 요청 제어·역할별 재시도·전체 제한시간·CLI→API 순서를 별도 버전의 오프라인 계약으로 검사한다. 검토 누락·신원/시간 결측은 보류하며 투표만의 정책 판단과 구분한다.
- 명시 JSON 파일 CLI와 합성 예시를 추가했다. 공유 Bear 비용은 한 번만 계수하고 API 추정치·구독 표시 추정치·미상 실제 과금을 분리한다. 구형 비교기·worker/R1 OFF·운영 설정·매수 중지는 유지한다.
- [독립 리뷰·실제 WSL 검증·커밋/푸시 상태](docs/operations/execution-roadmap.md#e04-current-contract-20261101). 실제 비교 호출·경제성 입증·배포는 이번 범위가 아니다.

## 2026-11-01 — 실제 WSL 검증·배포·분석 보고 단발 발송 완료

- PR #319·#320을 실제 사용자 WSL 검증과 PR/main CI를 거쳐 운영 `cfc9bc20`에 반영했다. WSL/PR/main/서버 각각10,040검사 PASS, 정본 배포 rc0·롤백0·04:35 인수32/32PASS다.
- 최초 보호 검사30/31 실패 기록을 보존했다. 승인된 배포 스크립트의 설명 주석 변경만 정확한 소스 해시로 별도 검증했고 나머지47파일·설정·매수중지·예약은 동일하다. 독립 Astra/high 인수 절차 리뷰와 합성22+13검사 PASS다.
- 10/30 저장자료로 검증된 정상 분석 텍스트1회를04:35:20 시장 채널에 보내 API accepted를 확인했다. 추가 모델 생성·이미지·정기 슬롯 재실행0, 실제 모바일/내용 수락과 자연 출력은 WAIT다. [완료 근거·NEXT](docs/operations/execution-roadmap.md#r02-validation-rejection-20261101). 문서 마감 재배포는 없다.

## 2026-11-01 — WSL 파일 스냅샷 변경 감지 보완

- 실제 WSL 전체 검증에서 같은 크기·같은 mtime/ctime의 파일 덮어쓰기를 놓치는 결함을 재현했다. 같은 fd에서 제한된 내용 대조를 추가했고 실제 Opus5.5 독립 리뷰와 WSL 전체10,040검사·격리0·문법/비밀정보 검사를 통과했다. 후속 PR #320/CI·운영 인수·승인 단발 발송은 위 완료 영수증을 따른다. 기존 설정·매수 중지·예약·모델/예산은 유지한다.

## 2026-11-01 — ETF 자료 문맥의 분석 검증 거절 수정

- 실제 모델 응답의 세 문장이 자료 유형 `ETF`를 썼다는 이유로 함께 거절되던 프롬프트/검증 불일치를 재현했다. 정규 ETF 구간에 실제 관측이 있을 때만 일반어 ETF를 허용하고 다른 영문·수치·날짜의 항목별 근거 검사는 유지한다.
- 프롬프트의 인용·수치 표기 계약을 명시하고, 실패 영수증에는 안전한 사유 코드와 필드 경로만 추가한다. 실제 원문을 바꾸거나 자동 재호출하지 않는다. 모델·예산·주문·매수 중지·발송 일정은 유지한다.
- 검증·독립 리뷰·배포와 명시 승인 단발 발송의 최종 영수증은 [R02-VALIDATE 원장](docs/operations/execution-roadmap.md#r02-validation-rejection-20261101)을 따른다. 과거 원응답이 없는 00:26 실패의 정확한 원인은 미확정이다.

## 2026-10-31 — 로컬(WSL)에서 CI 와 동일한 검증 (Claude Code·Codex 공통)

- 사용자 요청: CI 가 전체 약 10,000건을 직렬로 돌려 8~10분 걸리는 원인을 확인한 뒤, 같은 검증을 사용자 로컬 WSL 에서 미리 돌릴 수 있게 하고 Codex 작업에도 같은 규칙을 적용한다.
- `scripts/dev/verify.sh`: 로컬 전용 `QWQ_VERIFY_PARALLEL=auto|N`(pytest-xdist, `--dist loadfile`, 미설치·잘못된 값은 즉시 실패)과 `QWQ_VERIFY_TESTS=<경로>` 부분 실행을 추가. 기본 동작(직렬·전체)은 그대로라 CI 워크플로와 `local_deploy.sh` 의 검증은 변하지 않는다.
- `scripts/dev/bootstrap.sh`: 실제 이미지 렌더 테스트용 한글 글꼴(`fonts-wqy-zenhei`, CI 와 동일) 확인·설치(`QWQ_BOOTSTRAP_SKIP_FONT=1` 로 건너뜀), `QWQ_BOOTSTRAP_PARALLEL=1` 로 pytest-xdist 설치, 검증 전용 머신용 `QWQ_BOOTSTRAP_REQUIRED_TOOLS="git"` 안내.
- `tests/conftest.py`: xdist 워커는 격리 요약을 쓰지 않고 컨트롤러가 병렬 주석과 함께 한 번 쓴다(차단은 워커 안에서 테스트 실패로 드러남).
- 문서: [로컬 개발 2·6절](docs/operations/local-development.md), `AGENTS.md`(Codex 푸시 전 로컬 verify 규칙), `CLAUDE.md` 검증 프로토콜 0단계. 운영 서버에서는 병렬을 쓰지 않는다(메모리 공유). 자체 호스팅 러너로 CI 자체를 로컬에서 돌리는 방식은 미적용.
- **WSL 배포 명세(사용자 지시: Codex·Claude가 WSL에서 배포 작업)**: [Lightsail 배포 명세](docs/operations/lightsail-deployment.md) 전면 개정 — 원칙(승인·장외·고정 SHA·evolved 보존·WSL에 자격 없음)·준비·PR·병합·배포·인수·기록·실패·역할. `scripts/deploy/deploy_lightsail.sh`를 서버 정본 `local_deploy.sh` 호출로 재작성(`--check` 서버 사전 점검: pending/트리/서비스/health, `--deploy [SHA]`, `--postcheck [since]`, 평일 09:00~15:30 KST 거부·`QWQ_DEPLOY_ALLOW_MARKET_HOURS=1` 예외). stdin 전송·`git reset --hard`·매번 pip 설치를 하던 `remote_deploy.sh`는 evolved_overrides 보존 정책과 충돌해 삭제. `tests/deploy/test_deploy_scripts.py` 재작성(가짜 ssh 5건). `AGENTS.md`·`CLAUDE.md` 운영 스킬 절 갱신.

## 2026-10-31 — 웹 전용 데일리 리포트 v2 (R02-WEB, 22:18 운영 인수 DONE)

- 운영 인수: PR #314를 main `5af43e48`로 병합(PR #315 재합병 포함) 뒤 `local_deploy.sh` 1차는 대량 기록 검사 1건(`journal_close_timeout`)으로 자동 롤백 — 해당 세션은 동시 pytest 부하를 원인 후보로 보고했다. 단독 재실행 통과·테스트 파일 동일만으로 최초 host 지연의 원인이 확정되지는 않는다. 2차는 호스트 유휴 상태에서 같은 SHA로 rc0: 서버 10,013 passed / 2 skipped / 2 xfailed, PID 4116785, 189초 인수 PASS(보호 48파일·cron·킬스위치·스토어 보존, `/reports` 404 정상). 실제 Astra 출력·링크·페이지는 11/2 07:40 첫 자연 발송에서 확인. [원장](docs/operations/execution-roadmap.md#r02-web-report-20261031).
- 사용자 교정: P1 거울형 페이지(텔레그램 본문 재표현)는 내용이 비어 거부됐고 "텔레그램과 통일하지 말고 웹은 웹 전용으로" 지시했다. 웹은 자체 생성 리포트로 바꾸고 텔레그램 본문은 링크 한 줄만 유지한다.
- 새 `src/analytics/web_report.py`: 스냅샷 적격 관측 사실 M#(지수 basis 구분·미국·섹터 ETF 전체) + 동결 공개 근거 E#로 고정 역할 `WEB_REPORT`(사용자 요청으로 상위 모델 GPT-6 Astra/medium, 출력12288·180초·JSON) 1회 호출. 스키마 `web-report-v1`(스탠스·제목·요약·시장 판단·이슈 1~4·업종/거시 해석·전망 기본/상방/하방·체크리스트), 숫자·날짜는 인용 근거만, 영문은 입력 표기만, 사건 E 인용 필수.
- `report_analyses`에 audience `web` 허용(`claim/complete_analysis`), 웹 행은 실패에도 `result_json={facts, analysis|null, reason}` 보존·64KiB 한도. `ROLE_POLICY_VERSION` → `engine-roles-v5-web-report`.
- `market_report_html.py` 전면 재작성: 리드(스탠스·제목·요약) → 2단(서사/자료) → 근거·관측 자료. 거울형 섹션 렌더 삭제, 과거 날짜는 본문 지표 줄만 자료로 읽음(`facts_from_body`). 아카이브는 날짜별 제목·스탠스 카드. 스케줄러는 텔레그램 분석 → 웹 준비 → 발송 → 페이지 갱신, 웹 예외는 발송 비차단.
- 독립 리뷰(Agent 요청 opus/high, 응답 자기표기 claude-opus-5-5) REQUEST CHANGES → P1 1건·P2 10건 전부 반영: 인용 칩 클릭 시 `:target`이 슬롯을 벗어나 다른 슬롯이 보이던 결함(`.slot:has(:target)`), 중복 id 제거, 숫자 검사 풀을 표시 값·부호 일치로 축소, 매수/매도 추천·목표가 어휘 거부, 전 슬롯 보류 날의 빈 페이지, 저장 분석 재사용 경로의 현재 시세 혼입 차단, 외부 CDN 폰트 제거, `inf` 차단, 배달 API의 web audience 거부, aria-current, 과거 관측 시각 표시, 비용 최악치(약 USD1.1/회) 기록.
- 검증: 새 `tests/test_web_report.py`(사실·검증·runner·스케줄러·스토어), `tests/test_market_report_html.py` 재작성, e2e의 모델 호출 수 1→2 갱신. 관련 9파일 155 passed(리뷰 반영 후), 최종 코드 전체 10007 passed / 2 skipped / 2 xfailed · 격리 0. 전체 검사·독립 리뷰·CI는 [원장](docs/operations/execution-roadmap.md#r02-web-report-20261031). [설계 v2](docs/superpowers/specs/2026-10-31-web-report-design.md).
## 2026-10-31 — 시장 보고의 분석 문장과 출처 표시 개선

- 내부 E/F 근거 연결을 유지하면서 독자용 번호·LLM 라벨·반복 수집 상태를 제거하고, 핵심 쟁점·조건부 실적 경로·다음 확인 조건을 문단으로 연결한다.
- 원문은 제목 링크로, 시각과 자료 범위는 간결한 표기로 제공한다. 알려진 중복 안내만 묶고 공시 원문/잠정가격 구분과 별도의 한계는 보존한다. 분석 대체는 시장 지표 요약으로 명시한다.
- 이 변경의 모델·호출·예산·스케줄·주문 설정 변경0. 테스트의50ms 합성 deadline 가정을 요청 후 명시적 TimeoutError로 고쳤고 관련317·정식 전체9,990검사/격리0·독립 리뷰·PR/main CI를 통과했다. [PR #315](https://github.com/qwq-partners/qwq-ai-trader/pull/315)는 통합 운영5af43e48에 동일 소스로 포함됐으며22:24에352.8초/42항목으로 인수했다. 보호48파일은22:03 기준 동일, 설정/매수중지/cron 유지·추가 시험 발송0이다. [실패 근거·운영 인수·NEXT](docs/operations/execution-roadmap.md#r02-analyst-prose-20261031). 자연 LLM/모바일 내용 수락은 WAIT이며 문서 마감 재배포는 없다.


## 2026-10-31 — 시장 보고 본문을 Telegram 텍스트로 전환

- 사용자 실제 수신 피드백에 따라 정기 시장 보고 전체를 PNG로 만드는 경로를 제거한다. 검증된 연구 본문과 출처를 기존 텍스트 요청1회로 전달하고 링크 미리보기를 끈다.
- 뉴스·공시 기반 분석, 예산/모델, 슬롯/중복 방지, 과거 이미지 영수증과 별도 차트·사진 API는 유지한다. 추가 시험 발송이나 새 자동 이미지 요청은 없다.
- [PR #312](https://github.com/qwq-partners/qwq-ai-trader/pull/312)·로컬/PR/main/운영 각9,984검사 통과, 고정83d1b21f를17:33:35 재기동하고17:36:21에165.2초/43항목으로 인수했다. 보호48파일/설정/매수중지/기존cron을 보존했으며 문서 마감 재배포는 없다.
- [Plan→Do→See·검증·운영/NEXT](docs/operations/execution-roadmap.md#r02-text-body-20261031). 새 자연 텍스트의 모바일 내용 수락은 별도다. O02의10/31 수동 사전점검도 완료했으며 기존11/1 정리 실행은 대기다.


## 2026-10-31 — Git 경로 확인·시장 조사 보고 운영 인수

- 기존 Git SSH 키와 설정을 유지한 기본 조회·fetch가 정상임을 확인하고, 검증된 고정 `356470c4`를 운영에 적용했다. 인증정보·remote·권한 변경은 없으며 과거 publickey 실패 원인은 미확정이다.
- 운영 전체9986검사·기동160.2초/42항목을 통과했다. 보호48파일·evolved 미커밋·cron·매수 중지·기존 예산/GPT·Claude 정책과 직전 발송 영수증을 보존했다. 브로커 연결/복구ready·미체결0·KIS 오류/정체0이며 시험발송·새예약은 없다.
- [Plan→Do→See·독립 리뷰·운영/NEXT](docs/operations/execution-roadmap.md#r02-research-deploy-20261031). 자연 분석의 유용성·모바일 내용 수락은 WAIT이며 이 문서 마감으로 추가 재배포하지 않는다.

## 2026-10-31 — 수집 뉴스·공시·거시를 연결하는 시장 조사 보고

- 가격 전용 LLM 입력을 기존 수집 뉴스 발췌·공시 접수 정보·실적 일정·출처 있는 거시 지표로 확장한다. 사건→시장/업종 영향→상충 근거→후속 촉매를 최대 두 이슈로 설명하고 실제 사용한 근거와 원문 링크를 표시한다.
- 새 시장/API 조회 없이 이미 연결된 뉴스 DB의 제한 조회와 공개 캐시를 사용한다. 날짜·제공처·공시 원문 미확인 한계, 중복 기사·제외 후 자료 상태를 보존하며 공개 봉투를 분석 claim과 함께 동결한다. 사건 근거가 없으면 유료 분석을 생략한다.
- 보고 역할을 기존 연구 경로의 GPT-6.1 Sol/medium으로 변경하며 공통 예산/정산과 정기슬롯 최대1회 호출을 유지한다. 시장 본문3000자/60줄·같은 사진 캡션의 대표 원문 링크, 개인1800자/35줄을 구분한다.
- 관련 소스: `market_research_sources.py`, 뉴스 저장소/뉴스·실적 전문가/공시 피드의 공개 정보 보존, 보고 분석·상태 저장·스케줄·이미지·역할 및 합성 검사. [Plan→Do→See·독립 리뷰·운영/NEXT](docs/operations/execution-roadmap.md#r02-research-evidence-20261031). 운영은 기존 Git 인증 복구 대기이며 자연 출력·모바일 내용 수락·거래 수익성은 미확정이다.

## 2026-10-31 — 시장 보고의 근거 기반 LLM 분석

- 시장 판단과 국내 관전 포인트를 공개 관측 사실에 근거한 LLM 해석으로 연결한다. 각 근거에 날짜·관찰 범위·참고 한계를 붙이고, 수치·출처는 코드가 보존한다. 대상의 의미와 확인·재검토 조건을 최대 두 개 제시한다.
- 보고 전용 `MARKET_BRIEF` 역할은 JSON 형식의 단일 분석을 수행하며 기존 공통 예산·정산·감사를 따른다. 생성 claim을 호출 전에 보존해 경합·재시작 시 중복 생성을 막고, 준비된 결과는 원본문과 함께 재사용한다. 생성 실패 시 사실표와 분석 미확보를 표시한다.
- 관련 파일: `market_report_analysis.py`, `market_report_runner.py`, `report_delivery.py`, `report_scheduler.py`, `llm_roles.py` 및 관련 검사. [Plan→Do→See·독립 리뷰·운영/NEXT](docs/operations/execution-roadmap.md#r02-llm-analysis-20261030). 최종 검증·통합은 [PR #309](https://github.com/qwq-partners/qwq-ai-trader/pull/309) 영수증을 따르며 운영은 기존 Git 인증 복구 대기다. 실제 자연 출력의 내용 수락과 순수익 개선은 별도다.

## 2026-10-30 — 시장 브리프의 한 장 시각 보고서

- 기존 검증 본문을 판단 영역·지표 비교 행·ETF 흐름·번호별 관전 포인트로 배치한다. 날짜·출처·참고값 한계·상대순위를 보존하고 새 시장/모델 호출 없이 로컬에서 그린다.
- 시장 정기 슬롯에 이미지1장과 캡션을 같은 요청으로 전달한다. 렌더/글꼴/검증 실패는 전송 전 텍스트로 전환하고, 전송 후 불명/거절을 추가 발송으로 덮지 않는다. 슬롯과 이미지/해시/캡션을 원자 보존하며 아카이브는 실제 캡션과 이미지 본문을 구분한다.
- [Plan→Do→See·운영/NEXT](docs/operations/execution-roadmap.md#r02-visual-report-20261030). PR #307/main72c88c07·로컬/PR/main/운영9,816검사·독립리뷰·23:10 운영37항목 인수 완료. CI의 한글 글꼴 부재를 확인해 실제 렌더 검증 환경을 보완했다. T04는 승인만료·무표본 종료, 새 정리 대상/예약0. 새 이미지의 자연 수신·모바일 내용 수락은 WAIT다.

## 2026-10-30 — 대량 관측·프로세스 종료 검사 보완

- main CI에서 재발한 `journal_close_timeout`의 실제 저장 건수와 계측 근거를 보존했다. 합성 생산이 실제 종료 시한에 큰 대기열을 남기는 기전을 확인했으며 CI 서버의 구체적인 지연 원인은 미확정이다.
- 기존 인접 검사의 생산 checkpoint를 공유하는 테스트 전용 보완이다. 운영 수집 한도·종료 시간·실제 fsync와 원시 기록/버스트/운영 가격 전달·정체 실패 조건을 유지한다.
- 뒤이은 PR CI의 별도 실패는 소유 프로세스 종료 뒤 열린 proc/stat 읽기가 실제ESRCH를 내는 경계로 재현했다. 검사 헬퍼만 소멸을 처리하고 생존 프로세스 거부·권한/I/O 오류 전파·시한·운영 cleanup은 유지한다.
- [하위 수정·검증·독립 리뷰·운영/NEXT](docs/operations/execution-roadmap.md#r02-volume-close-20261030). PR #305의 기존 main 실패를 단순 재실행 성공으로 덮지 않는다.

## 2026-10-30 — 모닝브리프 문장과 수치 해석 연결

- 사용자 수신 확인 뒤 내용·가독성 미수락 피드백에 따라 지수 이름과 방향을 먼저 설명하고, 표시 수치로 확인되는 나스닥·반도체와 S&P500 비교를 연결한다.
- SOX−나스닥 차이는 주요 지표란의 중립적인 수치로 옮기고, 국내 개장 후 반도체 종목의 방향과 다른 업종·코스닥 확산을 확인 항목으로 정리한다. 날짜·출처·참고값 한계와 기존 발송량은 유지한다.
- [검증·독립 리뷰·통합/운영·NEXT](docs/operations/execution-roadmap.md#r02-mobile-revision-20261030). 실제 모바일 내용 수락과 순수익 개선은 별도다.

## 2026-10-30 — KR 테마의 공급자 JSON 출력 형식

- 프롬프트 보완 뒤에도 자연 테마 응답의 선행 `+` 숫자 오류가 재발해, KR 뉴스 테마 추출만 OpenAI JSON-object 모드를 명시한다. 실제 요청에 형식을 전달하고 잘못된 명시 옵션은 전송 전에 거부한다.
- JSON 모드에서 거절·비정상 종료·빈 출력은 실패로 남기며 무제약/다른 공급자로 대체하지 않는다. 엄격 파서·최대1회 문법 재시도·모델/토큰/비용 정책과 다른 소비자는 유지한다.
- [10/30 자연 인수·한정 수정·검증/운영/NEXT](docs/operations/execution-roadmap.md#e04-theme-json-mode-20261030). 장전 API 수락과 오전 팀 Claude 완료, 새 RR 앞단 차단을 구분하며 순수익 개선을 주장하지 않는다.

## 2026-10-29 — 테마 JSON 예시의 숫자 문법

- 새 자연 응답의 선행 `+` 숫자 문법 오류를 확인해 테마 프롬프트 예시를 유효한 JSON 숫자로 정리했다. 기존 impact 스케일·선정 규칙과 엄격 파서·재시도/모델/비용 정책은 유지한다.
- [E04-JSON 하위 수정·검증·운영/NEXT](docs/operations/execution-roadmap.md#e04-theme-json-example-20261029). 로컬/PR/main/운영9,738검사·독립 실제Opus5.5 승인·PR302/고정1f70ff8a·23:20 기동173.3초/24인수PASS·보호48파일/cron 보존 완료. 자연 성공률·비용/순수익 효과는 별도이며 완료 문서로 재배포하지 않는다.

## 2026-10-29 — 한국증시 증권 리포트형 브리프

- 채널 장전·장중·장후에 표시 자료의 핵심 판단·지표·업종·국내 관전 포인트를 연결했다. 미국 반도체 상대 변화와 국내 개장 후 확인 조건, 국내 실제 기준일/장중 시점과 ETF 상대 순위를 구분한다.
- 실제 표시 출처만 붙이고 미래 ETF 기준일은 제외한다. 기존 날짜/참고가/결측/HTML·개인정보/발송량 계약과 개인 요약은 유지한다. 새 LLM·시장 API·시험 발송 없음.
- 기존 대량 기록 검사의 실패에 마감 결과/오류를 표시하도록 단언 메시지만 보완했다. 최초 실패 원인은 재현되지 않았으며 운영 수집 제한·동작은 변경하지 않았다.
- [Plan→Do→See와 운영/모바일 인수 경계](docs/operations/execution-roadmap.md#r02-securities-brief-20261029). 관련91·로컬/PR/main/운영 전체9,737검사·독립 실제 Claude Opus5.5 재리뷰·[고정e5f781d3 운영 인수](https://github.com/qwq-partners/qwq-ai-trader/pull/300#issuecomment-6497157250) 완료.21:50:25·PID3846093·166.3초/24항목PASS·보호48파일/기존cron 보존. 다음 자연 발송의 실제 모바일 내용 수락은 별도다.

## 2026-10-29 — 17시 운영 인수·장전 모바일 피드백

- 고정40714a19 운영배포/17:16:15 인수 완료: 운영9,715검사·22항목PASS·보호48파일/기존cron 보존, PID3817842·복구ready/미체결0. 문서만을 위한 추가 재배포는 없다.
- 사용자가07:40 장전 보고 수신을 확인했지만 내용/가독성은 개선 필요라고 답했다. 수신 DONE과 품질 미수락을 구분하고 [R02-MOBILE-CONTENT 범위·완료 조건](docs/operations/execution-roadmap.md#r02-mobile-feedback-20261029)을 다음 개발로 등록했다. 이번 후속은 본문 구현 완료가 아니다.

## 2026-10-29 — 검증된 LLM 보완의17시 단발 배포 예약

- PR #297/main40714a19·main CI9,715검사까지 완료. 기존16시 토스/16:40 보고·16:59까지 전문가 실행창을 보존하도록17:00 조건부 배포1회를 설치했다.
- 보고 완료·Toss 미소비·운영/보호 상태가 맞아야 기존 verify/재시작/롤백과150초 인수를 수행한다. 불일치/실패 시 자동 재시도하지 않는다.
- 독립 중요 리뷰/합성검증·실행 파일 지문을 확인했다. 운영9c187307은 설치 당시 유지하며 [원장·실행 결과 확인 순서](docs/operations/execution-roadmap.md#e04-deploy-20261029)에 예약과 실제 배포를 구분한다.

## 2026-10-29 — 팀 Claude API 완료 상한·유효 JSON 보존·장중 판독

- 로컬 전체9,715검사·격리0·독립 실제Opus5.5 리뷰 완료. 최종CI·소스 통합은[PR #297](https://github.com/qwq-partners/qwq-ai-trader/pull/297), 운영9c187307에서 조건부 장후 배포는 별도 WAIT다.
- 팀 Bear의 API 대체 경로만 출력 상한800을 명시해 추론 포함400 상한의 미완료를 줄이도록 보완한다. CLI/GPT/별도 진입검증·시한·미완료 보류 정책은 유지한다.
- 정상 JSON 문자열 내부의 코드블록 기호 때문에 응답이 거부되거나 다른 값으로 바뀌던 parser를 수정했다. 전체 JSON 파싱을 우선하고 기존 wrapper 처리/재시도는 유지한다.
- 예약 비용과 실제 API 상한을 일치시키며 기존 시도 원장에 실효 요청 상한·제한된 종료 사유를 남긴다.
- R02 13:10 참고란 수락/본문·새 RR226행의 앞단 차단/비교쌍0·팀 자연 미완료27건을 [단일 원장](docs/operations/execution-roadmap.md#e04-team-cap-20261029)에 구분한다. 검증·통합·운영 반영은 해당 영수증으로 확정하며 순수익은 미입증이다.

## 2026-10-29 — 뉴스 중복 제거 시작·테마 반환 신선도

- 운영 고정`9c187307`·전체9,675검사·20인수/보호48파일·예약 보존 완료. [PR #294 운영 완료 영수증](https://github.com/qwq-partners/qwq-ai-trader/pull/294#issuecomment-6474809303)에 근거하며, 이번 마감 문서만을 위한 재배포는 없다.

- 빈 유사도 cache에서도 TF-IDF 검증 뒤 첫 유효 기사를 등록해 다음 동일 기사를 제외할 수 있게 한다. 기존 문턱·TTL·상한·실패 LLM의 기사 소비 계약은 유지한다.
- detect_themes는 주기 내/빈 뉴스/빈 결과/실패/정상 반환 전에 기존 만료 정리를 적용한다. 오래된 테마가 반환값을 통해 새 이벤트로 다시 전달되는 경로를 막고 fresh 결과·취소/저장/보정 순서는 보존한다.
- [재현·계약·검증·리뷰·운영 상태](docs/operations/execution-roadmap.md#e04-news-dedup-20261029)를 기록한다. 종목 입력은 달라질 수 있으며 실제 호출/비용 절감과 순수익은 미측정이다.

## 2026-10-29 — R02 운영 인수·도래 작업 판독

- 10/29 07:40 장전 보고의 API수락·본문/보조 기록 일치(367자/17줄·미국10/28)와 밤사이 운영/보호48파일·예약 보존을 [단일 원장](docs/operations/execution-roadmap.md#morning-followthrough-20261029)에 기록했다. 실제 모바일·원천 진위·Claude 자연 경로·비용 절감/순수익은 구분하며 제품/재배포/새 예약 변경은 없다.
- PR #293 고정`9a193331` 운영배포·전체9,647검사·기동169초/20인수·보호48파일/cron 보존을 완료했다. 실제13:10 참고란/모바일과 순수익은 별도 인수다.
- 10/28 장후/개인 API수락·전일22시자료 포함·당일22시 다음날 저장, T04 후보0/16시생략을 대조했다. [단일 원장·후속 결함 재현](docs/operations/execution-roadmap.md#r02-live-followthrough-20261029)을 따른다.

## 2026-10-28 — R02 장중 KIS 참고란

- 검증된 현재 지수가 없으면 최근 같은 날 KIS 응답의 가격·제공기관 대비율·수신시각을 별도 참고란으로 표시한다. 원천시각/전일 기준 거래일 미확인을 밝히고 결측·오래됨·충돌·장외 자료는 제외한다.
- 기존 보고 슬롯·중복 방지·현재 지수 검증·장전/장후 계약을 유지하며 추가 API/LLM 호출은 없다. [검증·독립 리뷰·통합 배포·NEXT](docs/operations/execution-roadmap.md#r02-indicative-20261028)를 기록한다.
- 실제 자료 판독 준비는 PR #292의 제한된 읽기 전용 추출/비교 안내와 첫0행 결과를 재사용한다. 실제 신규 거래 순수익은 미측정이다.

## 2026-10-28 — E02-RR-COMPARE 선정/현재 조건 비교

- 저장된 SEPA 선정 근거와 현재 신호 가격을 기존 비용 후 비교기에 연결하는 오프라인 adapter/CLI를 추가한다. 실제 기록된 수량3출처를 따로 계산하며 원래 float gate와 Decimal 재구성, 결측/0/충돌을 구분한다.
- 실제 자료0행 첫 판독·검증/리뷰·운영/예약 보존은 [단일 실행 원장](docs/operations/execution-roadmap.md#e02-rr-compare-20261028), 사용법/한계는 [RR 비교 안내](docs/reviews/cash-and-sepa-rr-2026-10-28.md#rr-context-cli)에 기록한다. 오프라인 도구는 운영 재기동 대상이 아니다.
- R02 장중 보고의 원천시각 결측·동일 응답 참고값·공식 KIS 시간별 경로 대안을 설계 검토했다. 본문/발송 정책은 아직 변경하지 않는다.

## 2026-10-28 — 배포 검증의 합성 자손 종료 관측 경쟁

- 기존 Claude 종료 검사가 부모 회수 직후 자손의 커널 종료 상태 전환을 기다리지 않아 간헐 실패하는 것을 실제 합성 경로로 재현했다. 최대0.5초 조건 대기와 실제 생존 음성대조로 검사만 보완하며 제품 transport는 변경하지 않는다.
- [배포 실패·자동 롤백·검증·재배포 상태](docs/operations/execution-roadmap.md#e02-rr-deploy-recovery-20261028)를 보존한다. KIS 캐시의 자연 갱신은 환경/자격 변경과 구분한다.

## 2026-10-28 — E02-RR-CONTEXT 선정 근거 보존

- SEPA 배치에서 실제 사용한 비용률·손익비·원래 진입/목표/손절 가격을 기존 대기 계획과 신호 기록에 연결한다. 실행 시 조정된 가격·사이징 자료를 원래 선정 근거와 구분한다.
- 구형/결측/충돌 자료는 사유와 함께 남기고 기록 오류가 기존 매매 판정을 바꾸지 않도록 격리한다. 주문 제출·체결·실현 수익을 기록만으로 추정하지 않는다.
- [검증·독립 리뷰·운영 인수 및 NEXT](docs/operations/execution-roadmap.md#e02-rr-context-20261028)를 단일 원장에서 관리한다. API/LLM 추가 호출이나 진입·청산 정책 변경은 없다.

## 2026-10-28 — 통합 운영 배포와 E02-ORDER-RR

- 사용자 승인으로 E04 공급자 전환·E02 손익비 진단/비용 실패 보완을 고정 `0b82af5d`로 운영 적용했다. 전체9,470검사·172초 사후 인수·보호46파일/예약 보존과 CLI 경로1키 변경을 [단일 원장](docs/operations/execution-roadmap.md#deploy-and-order-rr-20261028)에 기록했다.
- 순수 오프라인 `compare_order_rr`를 추가해 기존1주 근사와 계획 수량·목표/손절 매도비용을 비교한다. 고정 Decimal 문맥·입력/비용 검증·문턱 출처 구분을 적용했다. 최종 검증·독립 리뷰·통합은 같은 원장 및 PR 영수증을 따른다.
- 다음 작업은 기존 신호/계획 기록의 RR 출처 연결이다. 실제 매매 기준·청산 정책·신규 거래 순수익은 이번 대조기로 확정하지 않는다.

## 2026-10-28 — E02-PNL-COST 매도 비용 오류의 부분 회계 변경 방지

- KR `UnifiedEngine.update_position`의 비용 계산·유효성 검사를 포지션 메타데이터/수량 변경 앞으로 옮겼다. 계산 실패·비유한/음수/잘못된 형식의 비용을0으로 가정하지 않고False로 보류한다.
- 실제 원본 fill·기존 대사 보류/중복 억제·후처리 경계를 유지하며 정상0·부분/전량 SELL 결과를 보존한다. 비용 복구 후 자동 재적용이나 보호 SELL 정책은 바꾸지 않는다.
- [결과·범위 한계](docs/reviews/cash-and-sepa-rr-2026-10-28.md#e02-pnl-cost)와 [전체검증/독립 리뷰·CI·NEXT](docs/operations/execution-roadmap.md#e02-pnl-cost-20261028)를 기록한다. 운영 배포·재시작·주문·예약 변경은 없다.


## 2026-10-28 — E02-COST 비용 미확인 시 진입 보류

- 공통 KR 손익비 검사에서 계산기/메서드 예외·비유한/음수/잘못된 형식의 비용을 미확인으로 처리하고 진입을 보류한다. 비용 전 RR만 남기고 비용 후/게이트 RR·비용은 null로 유지한다. 정상 비용0과 기존 정상 판정·목표/손절·문턱은 유지한다.
- SEPA 차단 집계에 비용 미확인 건수를 추가했다. 매도가/수량별 반올림 차이를 오프라인으로 대조했으며 공유 비용 계산기·체결/실현손익·주문 기준은 바꾸지 않는다.
- [검토·한계](docs/reviews/cash-and-sepa-rr-2026-10-28.md#e02-cost)와 [검증/독립 리뷰·CI·NEXT](docs/operations/execution-roadmap.md#e02-cost-20261028)를 기록한다. 운영 배포·예약 변경·새 관측·모의투자는 없다.

## 2026-10-28 — 현금 제약과 SEPA 비용 후 손익비 진단

- 신규 매수용 현금 부족/매수 중지 상태의 실제 순수익 실증과 기존 보유 손익·선정/조건부 가격 검증을 구분했다. 새 KIS 잔고 조회·가상자금·모의 체결은 없다.
- E02-RR의 기본/override·반올림·통과 영역을 36조합으로 대조했다. 공통 게이트가 계산한 비용 전/후 RR·비용/상태를 SEPA 탈락 로그에 연결하며 목표·손절·boolean 판정은 유지한다. 비용 조회 실패는 정상 비용0으로 표시하지 않는다.
- [검토 결과](docs/reviews/cash-and-sepa-rr-2026-10-28.md)와 [원장](docs/operations/execution-roadmap.md#cash-and-rr-20261028)에 검증/리뷰·운영 미적용과 NEXT E02-COST를 기록한다. 수익 개선을 입증한 변경이 아니다.

## 2026-10-28 — 완료·잔여 작업 재대조와 다음 실행 계획

- PR #284/main0bfd6191·전체9,424검사/실측/독립리뷰를 소스DONE으로 확정하고, 선택/연결 대기로 남은 문서를 정정했다. 운영은c4bc4f0e/PID3611280 유지.
- [실행 원장](docs/operations/execution-roadmap.md#task-reconcile-20261028)에 E02 비용 후RR 분석, 별도 E04 운영인수, R02/T04/O02기한과 A01/E03~E05 재개조건을 Plan→Do→See로 정리했다. 기존완료물을다시개발하지않는다.
- 오늘13:10 시장보고는원천근거부족으로생략된영수증을확인했다. 반복cron3개·retention3개정의/링크를재확인했으며 예약변경·제품코드·외부모델호출·배포는없다.

## 2026-10-28 — Claude 구독 CLI 우선·API 대체 연결

- [PR #284](https://github.com/qwq-partners/qwq-ai-trader/pull/284): 사용자 선택대로 일반 GPT와 독립 Claude Bear를 분리하고, Claude는 로그인된 구독 CLI 뒤에 예산 내 API1회만 허용한다. 도구/MCP0·시한/프로세스 회수·모델 신원·키 파일 보호를 적용했다.
- 구독 사용량과 API 예산을 분리하고, 미완료 독립 검토·기한/한도 소진은 보류한다. 연구 라운드의 완료한 상대 의견/실제 시도는 보존하며 이전 의견으로 누락을 메우지 않는다.
- API400의 실제 원인과 수정·최종 검증/리뷰/통합·운영 상태는 [E04-D2](docs/operations/execution-roadmap.md#e04-gpt-claude-20261028)를 따른다. 운영 배포/예약 변경은 이번 작업에 포함하지 않았다.

## 2026-10-28 — Gemini 전송 차단·GPT 일반 분석 전환

- 사용자 지시로 Google 복구 대신 GPT 일반 분석·Claude 독립 위험 검토 전환을 우선한다. [E04-D2 실행 원장](docs/operations/execution-roadmap.md#e04-gpt-claude-20261028)에 연결 선택·구현·검증·운영 상태를 구분한다.
- 일반 task와 보고 역할을 GPT로 옮기고 Gemini를 직접 client·공통 경계·비교 작업에서 미전송 처리한다. light의 일반 fallback은 없고 heavy 실패는 별도 GPT light만 사용한다. 기존 JSON/명시적 빈 응답 복구와 역사 비용 원장은 보존한다.
- 사용 중지한 공급자를 GPT 단독 승인·peer timeout·일일 한도로 우회하지 않도록 진입 검증을 보완했다. 통합 관련131검사·독립 중요 재리뷰 통과, 최종 전체/CI는 해당 PR 영수증을 따른다. 월USD100·매수 중지 유지. 이 Phase A 시점에는 Claude 연결/운영이 미완료였으며, 연결 소스 통합은 위 PR #284에서 완료했다. 운영 적용은 아직이다.

## 2026-10-28 — 팀 심의 실패 처리·미송신 집계·오전 인수

- 장전 채널1건/원천 날짜와 새 KIS 인증의 실제 WS 수신을 확인했다. E02 배치7→SEPA 점수 통과1→비용 후 RR 차단1을 판독하고, 현 설정에서 도달할 수 없는 비활성 RSI2 충돌을 자연 대기 조건에서 제외했다.
- SEPA의 비용 전 RR 로그와 공통 비용 후 필터를 명확히 구분했다. 목표·손절·판정 분기는 유지한다. 관련88/전체9,227검사·격리0·비밀정보 검사 통과. 위키 역사 문맥의 실제 사용과 최근 연구 문맥 미확인을 구분했다.
- Gemini Bear HTTP402 12실패를 확인해 양측 판정 없는 신규 BUY를 보류하고 공급자별300초 대기·동시성 보호를 추가했다. 미송신은 예산 예약 없이 기록하고 보고서에서 실제 전송/미확인과 분리한다. 보유 판단·기존 모델 역할은 유지한다. 독립 중요 리뷰의 집계 P2를 수정해 재리뷰 승인, 최종 통합 관련212검사 통과. [실행 원장](docs/operations/execution-roadmap.md#morning-acceptance-20261028)에 실제 근거·검증/리뷰·운영과 NEXT를 기록한다. O02 기존3대상 사전대조 완료, 삭제/예약 변경0. 운영`c4bc4f0e`와 매수 중지는 유지한다.

## 2026-10-27 22:47 KST — R02 운영 인수

- PR #280 고정`c4bc4f0e`·PID3611280로 운영 적용했다. CI/운영 전체9,227검사·독립 리뷰·150초 이상 사후 확인 통과. 새 KIS 자격 포함23파일·기존 cron3개·매수 중지/예산·Toss 미소비 보존.
- [운영 근거·남은 자연 보고 확인](docs/operations/execution-roadmap.md#r02-index-health-20261027). 문서 후속은 재배포하지 않는다.

## 2026-10-27 — R02 장후 지수·개인 계좌 시점 후속

- 장후 KIS 분봉의 같은 행 가격/날짜/시각을 참고 관측으로 표시한다. 요약 등락률·확정 종가를 추정하지 않으며 장전/장중 자료 조건은 유지한다.
- 보고 입력 claim·파일 잠금으로 중단/경합/재시작 때 추가 조회와 조기 fallback 발송을 막는다. 보고 전용 세션은 자동 GET 재시도를 끄며 기존 거래 세션/캐시는 보존한다.
- 개인 요약의 현금 분류에 실제 계좌 동기화 성공 시각·실패/보류·로컬 세션 검사를 적용하고 의미를 본문에 표시한다. 전문가 평균값을 예측 정확도로 표시하지 않는다.
- 검증·독립 리뷰·운영 상태는 [실행 원장](docs/operations/execution-roadmap.md#r02-index-health-20261027), 세부는 [계획](docs/superpowers/plans/2026-10-27-report-index-health.md)을 따른다. 다음 자연 보고 수신·순수익 개선은 별도다.

## 2026-10-27 — KIS 인증 갱신·운영 복구와 보고 후속 판독

- 사용자 요청으로 비공개 KIS 자격2키와 REST/WS 캐시를 교체했다. OAuth·승인키 각1회, 검증용 지수 GET2회 모두 성공.21:25:09 같은 운영SHA 재기동→21:27:48 17조건 통과·계좌 조회 정상·기동오류0·보호10파일/cron/매수 중지 보존. 실제 WS 데이터 수신은 미검증이다. [적용 근거](docs/operations/execution-roadmap.md#kis-rotation-20261027).
- 21시 개인 요약1개488자/16줄·API 수락과 저장 자료3유형의 정확한 본문 재생을 확인했다. 모바일 수신·계좌 원장 확정은 별도다. 보고 문맥에 연결 장애/자료 신선도가 빠지는 점은 다음 보완 항목으로 남겼다.
- R02 지수 분봉을 종합/코스닥 각1회 읽기 조회했다. 두 응답의 비정상 시각999999/888888과 KOSPI 요약/분봉 가격0.01 차이를 확인했다. 같은 행의 날짜/시각/가격만 보존하고 확정 종가·전일대비·완성 봉을 추정하지 않는 [다음 처리 기준](docs/operations/execution-roadmap.md#r02-evening-20261027)을 기록했다. 제품 코드/매매 정책/보고 연결은 이번에 변경하지 않았다.

## 2026-10-27 — 남은 task·예약 확인을 단일 실행 대기열로 정리

- [작업 원장](docs/operations/execution-roadmap.md#next-tasks-20261027)에 우선순위·READY/WAIT·기한·Plan→Do→See·담당을 정리했다. 도래한 보고 확인과 R02 자료 보완을 진행하고 E02 선정/비용 후 효과로 복귀하며, 주간/모바일 대기가 전체 개발을 막지 않도록 했다.
- 오늘16시 후보0 생략/ledger 미접근 확인과 과거 예약 실패 후 복구·지연 판독을 반영했다.10/30 승인 만료,11/1·5·6 기존 정리,11/29 별도 미설치 작업을 구분했다. 표시/설명 수정은 현 운영에 포함돼 오래된 미배포 표기를 정정했다.
- 문서만 변경. 자동 AI 검토/정리 신규 예약·실행·운영 재배포·매매/모델 정책 변경은 없다.

## 2026-10-27 — R02 운영 적용·반복 보고3개 저장 방식 전환 완료

- 고정`6d132809`를16:23:12 PID3552211로 기동하고16:25:53 정상 배포 완료를 확인했다. 운영 전체9180 passed/2 skipped/2 xfailed·격리 위반0·비밀 검사 통과.
- 150초 이후 복구ready·미체결0·기동오류0 확인 뒤 shadow일일/주간·22시 비교 보고의 반복3개를 기록 방식으로 전환했다. 단발 배포 예약 제거, 이전 수신 대상은 비공개 환경2키에 명시했다.
- 16:30:40 실제 보고DB에 첫`expert_quality`1행 저장을 확인했다. 채널/개인 전달 완료와는 구분한다.
- 첫16:40 채널 장후는 API 수락·416자/19줄·섹터 ETF 기준일10/27 명시를 확인했다. 계좌/엔진 문맥 없이 표시 자료 범위와 결측을 알리며, 개인21시·22시 저장·실제 모바일 수신은 후속으로 남긴다.
- 별도 사후19조건·독립 중요 인수 통과. 보호10파일·매수 중지·월USD100·미소비 Toss 시작권한 유지. [자연 보고 확인과 남은 순서](docs/operations/execution-roadmap.md#r02-live-20261027)는 배포 성공과 구분한다. 문서 후속은 재배포하지 않는다.

## 2026-10-27 — R02 운영 전환 승인·16:10 단발 배포 예약

- 사용자 배포 승인과 고정`6d132809`·오늘16:10 단발 전환 절차를 [실행 원장](docs/operations/execution-roadmap.md#r02-deploy-20261027)에 기록했다. 14:05 KST에 단발 cron1개를 설치했고 운영`804e7b22`·기존 반복3개는 유지한다.
- 별도7파일 보고 패키지·실제 기록 모드 격리 검사와 환경/원예약 백업을 완료했다. helper 시작영수증이 소비되면 남은 Toss 승인 슬롯을 위해 자동 중단한다.
- 전체 verify/재시작/150초 사후 확인 뒤에만 반복 보고3개를 저장 방식으로 전환한다. 독립 중요 검토READY·격리 실행8검사 통과. 실제 배포·자연 수신은 대기이며 예약 설치와 구분한다.

## 2026-10-27 — Telegram 수신 대상·정기 발송 통합 구현

- [R02 구현 계획](docs/superpowers/plans/2026-10-27-telegram-audience.md): 채널 시장07:40/13:10/16:40, 개인 엔진21:00·중요 알림 즉시. 기존 미국/전문가/후보·shadow·복기 계산은 유지하고 정기 발송을 모았다. 수동 보고는 자동 슬롯과 구분한다.
- 날짜/대상/종류별 영속 시도 기록과 원문을 남겨 재시작 중복을 막는다. API 수락·불명·생략을 실제 수신과 구분하며 저장은 별도 스레드에서 수행한다.
- v8 원천시각 유실·그룹 기준일 복사를 수정하고 KIS 보고 전용 숫자에서 결측과0을 분리했다. 공유 거래 숫자/정책은 그대로이며 별도 freshness 검토가 남는다.
- 독립 중요 리뷰·동시 요청/취소 경계 검사를 완료했다. [PR #275](https://github.com/qwq-partners/qwq-ai-trader/pull/275)의 최신 필수 verify/merge 기록이 최종 검증 근거다. 기존 Toss 작업 개수 고정 검사는 새 보고 작업을 포함해 이름/중복 여부로 보완했다.
- 운영·고정 cron 미적용. 국내 지수 원천시각이 없으면 장중 자료를 만들어 보내지 않고 개인 품질 요약에 기록한다. 검증/리뷰/CI 최종 결과는 실행 원장을 따른다.

## 2026-10-27 — Telegram 과다 발송·수신 대상·기준일 감사

- [R02 감사/개편 설계](docs/superpowers/specs/2026-10-27-telegram-audience-design.md)에 실제 장전 발송문의4680자/132줄·기준일 미확인22회·분할2개, 오전 채널 전송량 하한6개, 개인/채널 내용 혼합을 기록했다.
- 합성 v8 두 응답 형식에서 입력 시각이 출력에서 유실되는 결함을 외부 호출 없이 재현했다. 보고 날짜/원천 날짜 혼동, KIS 빈 숫자0 처리, 공유 거래 소비자의 날짜 미검사도 후속 영향 검토 대상으로 구분했다.
- 사용자 선택은 채널 한국시장 장전·장중 변화·장후3슬롯, 개인 엔진 일일1회+주문/중요 장애 즉시 알림이다. 문서·설계 단계이며 제품/운영/예약/예산/주문 정책은 미변경이다.

## 2026-10-27 — 첫 자연 선정 경로 판독·점수/손익비 설명 정정

- 배치364→289→SEPA6→진입 점수 통과0, 장중 수급 양성 가점·아침 보고 전송을 [실행 원장](docs/operations/execution-roadmap.md#e02-morning-20261027)에 기록했다. 하락장/현금/매수 중지를6후보 탈락 원인으로 잘못 귀속하지 않는다.
- `sepa_trend.py`의 손익비 경고를 실제2.0 기준에 맞추고, `swing_screener.py`의 오래된40/30/20/10 복합점수 설명을 현재 기본 순위 계산/전략별 재계산 설명으로 정정했다. 계산·필터·임계값은 그대로이며 운영 미적용이다.
- F1 공백 초기화·F2 충돌 회복·W1 실제 판단 문맥·순수익 효과는 미관측이다. KIS 제한 로그 재발과 미국 자료 기준일 결측도 남아 있다. 새 관측기간/모의투자/유료 호출/매수 재개 없이 기존 자료를 판독했다.

## 2026-10-26 — E02 자연 실행 검증 경로 정정

- 아침 보고가 위키 날짜 필터의 검증 경로라는 잘못된 묶음을 수정했다. F2 배치 후보, F1 장중 연속 수급, W1 실제 팀/진입 판단으로 인수 조건을 분리했다.
- [작업 원장](docs/operations/execution-roadmap.md#e02-natural-acceptance)에 기존 증거·부분집단/문자 절단 한계·미관측 판정을 기록했다. 제품 코드·설정·예약 변경 및 재배포 없이, 매수 중지와 월USD100을 유지한다.

## 2026-10-26 — 선정·위키·보고·관리형 호가 개선 운영 적용

- 고정 `804e7b22`를 기존 배포 절차로 적용했다. 운영 전체9,134검사 통과 뒤20:55:30 KST PID3451512로 기동,185.5초 후 broker 연결·복구ready·pending0·실패/정체 루프0 확인. 롤백/자동 재시작0, 보호 설정·기존 원장·토스 승인 자료 보존.
- 완료된10/26 단발 cron7줄만 제거했다. 기존 반복3개·나머지 바이트·결과7개·원본/고정 도구를 보존했고 파일 삭제는 없다.
- [Plan→Do→See·적용 근거·NEXT](docs/operations/execution-roadmap.md#e01-application). 다음은 E02의 자연 스캔/보고 반영 인수다. T04 실사용·선정/진입·비용 후 성과는 미검증이며 새 수집기간/가상자금/매수 재개/모델 변경은 없다. 이 후속은 문서만으로 운영 재배포 대상이 아니다.

## 2026-10-26 — 오후 실측 판독·자료 경로 검토 완료·후보 없음 표시 보완

- 예약7개 결과와 실제16시 보고를 대조했다. 오후 분석 일봉130요청/적중0·시간외 논리181/HTTP184를 분리했고, 후보0 판독이 ledger를 열기 전 단락된 결과임을 명시했다. KIS 절감·Toss 실제 사용·선정/진입 우위는 미입증이다.
- `daily_report.py`는 빈 추천 목록의 cohort 생성 생략을 정상 상태로 기록하고, 저녁의 빈 복원 결과를 “파일도 없음”으로 단정하지 않는다. 기존 생략 동작·파손 입력/비어 있지 않은 잘못된 cohort 경고는 유지한다.
- [T06 결정·검증·NEXT](docs/operations/execution-roadmap.md#t06): 추가 소비자는DEFERRED, 승인 기간의 보고 전용 범위 유지, 주 작업은E01 통합 적용 검토로 복귀한다. 새 수집기간·권한·전략/주문 변경 없이 운영 `44483017`과 원본을 보존한다.

## 2026-10-26 — T03 오전 실측·T04 후보 없음 판독

- 같은 실행의09:25/09:50 계수를 기존 고정 CLI로 비교했다. 분석 일봉199요청·공유 적중0, broker 일봉204시도·EGW00201 5건, 동기화 positions 적중48을 차원별로 기록했다. 전체 조회 절감/제한 해결은 입증되지 않았고 캐시 결함도 단정하지 않는다.
- 아침 JSON은 존재하지만 추천0종목/cohort 없음이다. `no_candidates`를 파일 부재·quote 실패와 구분하며16:00 보고·16:12 판독을 선행 완료로 세지 않는다.10/25 22시 보고 rc0·API 성공 로그, E01-ACK #268 병합 상태도 갱신했다.
- [실행 원장·다음 단계](docs/operations/execution-roadmap.md#t03-t04-morning)와 [실측 상세](docs/superpowers/plans/2026-10-24-live-readout.md#morning-20261026). 문서만 변경하며 운영 `44483017`·고정 예약·원본을 보존한다. 추가 조회·유료 호출·시험 발송·재배포 없음.

## 2026-10-25 — 관리형 관측 ACK의 송신 묶음 대기 해소

- 구독 묶음 송신 잠금이 앞선 ACK와 호가 처리를 막던 경로를 수정했다. 조기 ACK는 자기 요청 완료만 기다리고, 후속 송신은 단일 작업으로 합쳐 기존 송신 간격·등록 상한을 유지한다.
- 요청/ACK 원장 순서·불명 슬롯 보존·세대 재검사·종료 시 작업 회수를 추가 검증했다. 기존 코드4건 실패 재현, 신규17건 포함 관련94검사 통과·격리 위반0. 전체9,134검사·독립 Claude Opus5.5 최종 승인/통합은 [E01-ACK 원장](docs/operations/execution-roadmap.md#e01-ack)을 따른다.
- 운영 미배포·10/26 고정 실측 유지. 일반 시세 경로·초기 연결 시작·5초 평가 기준·전략/주문은 변경하지 않았으며 실제 지연·체결·순수익 효과는 미확인이다.

## 2026-10-25 — 주간 shadow 보고의 수용 의견·표본 의미 정정

- 자연09시 cron 실행과 Telegram HTTP200 성공 로그를 확인하고 최신 판정48건·원장120건·LLM480호출을 대사했다. 수용43건은 HOLD41/BUY2이며, 반복 입력9그룹의 저장 판정 일치는 전체 호출의 정확도나 수익성 증거가 아니다.
- `scripts/shadow_report.py`에서 최신 판정과 전체 원장, 수용된 의견별 건수를 구분한다. 원장 ID 중복 제거를 독립 표본으로 승격하지 않고200건 기준은 미검증으로 표시한다. 반복 입력 일치율의 분모/한계를 명시하고 체크 표시를 제거한다.
- 합성 회귀4건 실패를 재현 후 수정했다. 검증·독립 리뷰·CI/통합은 [R01 원장](docs/operations/execution-roadmap.md#r01-weekly-body)을 따른다. 운영·10/26 고정 실측 유지, 재발송·새 모델 호출 없음. 실제 모바일 수신은 미확인이다.

## 2026-10-25 — 주간 shadow 보고의 전송 실패 표시 보완

- `shadow_report.py`가 Telegram 실패 반환값을 버려 완료/rc0을 남기던 경로를 수정한다. 명시적 성공만 API 수락/rc0, 실패·미확인·예외는 실패/rc1이며 예외 원문 대신 클래스명만 표시한다.
- 실제 CLI 무접속 재현은 수정 전3 failed/2 passed, 수정 후 기존 본문을 포함한 관련56 passed·격리 위반0이다. 추가 재시도·본문/평가 기준 변경은 없다.
- [R01 근거와 운영 적용 경계](docs/operations/execution-roadmap.md#r01-delivery-status). 운영 HEAD·cron·10/26 고정 실측은 유지하며 오늘09시 예약은 기존 코드로 실행된다. 실제 모바일 수신과 경제성은 별도다.

## 2026-10-24 — E01 기존 후보 연결·구독 ACK 지연 분석

- 10/19~22의5스캔104후보를 선정 근거·첫 차단·당시 소스로 연결했다. 기록된 regime81/cash23,21일 원장 불완전,strict 상태 충족0·22일 보조4쌍을 구분하며 기존 판독 결과를 보존했다.
- 구독15개 전송의2.106~2.129초 구간과 이후 CNT 대기를 분리했다. 실제 구독 coordinator의 ACK 잠금 대기를 무접속 재현하고 요청 간격/상한을 유지할 후속 설계 후보로 남겼다. 현재 코드는 수정하지 않았다.
- [분석·가격 기준 차이·검증 한계](docs/research/entry-readiness-offline-2026-10-24.md)와 [E01 상태](docs/operations/execution-roadmap.md#e01-offline)를 갱신한다. 운영·10/26 예약·기존 경제성 판정은 유지한다.

## 2026-10-24 — 22시 보고 전용 예약의 첫 자연 실행 확인

- 고정 보고가22:00:01 시작해 rc0으로 종료했고22:00:03.209 Telegram HTTP200 성공 로그를 남겼다. 설치 source/wrapper·cron 지문과 운영 HEAD/PID 존재를 읽기 전용으로 대조했다.
- [R01 원장](docs/operations/execution-roadmap.md#r01-22시)에 실행/API 확인과 미확인 모바일 수신·가독성을 구분했다. 비교 로그 부재는 모델 우위나 순수익 근거가 아니다. 제품 코드·운영·예약 변경 없이10/26 T03/T04→조건부 T05→T06→E01 순서를 유지한다.

## 2026-10-24 — 개발 Claude 호출을 Opus5.5로 명시

- 사용자 승인에 따라 기존 Max 구독 CLI의 실제 응답 모델 `claude-opus-5-5`를 확인하고 개발·리뷰 모델 선택과 문서를 갱신한다. 요청 effort는high, 실효 effort는미노출이다. 과거 Opus5 결과·Fable 거절 폴백 이력은 보존한다.
- 첫 정적 검토12.442초·실제 Opus5.5·알려진 결함 발견, 단일 JSON 코드블록 정규화 후 적합. 신규 세션 전달 확인·호스트 정책 적용·독립 검토·CI/통합 상태는 [D01](docs/operations/execution-roadmap.md#d01-opus55)을 따른다. 엔진 API·운영·예약·대화형 CLI 기본값은 변경하지 않는다.

## 2026-10-24 — Claude 개발 CLI 사용 검증·리뷰 수락 계약

- 로그인/실제 Opus 응답을 확인하고, 과거와 같은 입력에서 가짜 도구 호출/결과 텍스트를 재현했다. 실제 도구 이벤트는 없었으며 coordinator가 부적합 결과를 거부한 기존 판정을 유지한다.
- 정적 검토/출력 계약 추가와 알려진 결함의 제어 실험을 수행했다. 실행 성공·형식 적합·내용 수락을 분리하고 단일 JSON 코드블록만 처리하는 원본 보존 절차를 [개발 문서](docs/operations/local-development.md#claude-result-contract)에 반영했다. 실행기 공용화나 엔진 변경은 아니다.
- 실제3회·오프라인 계약/형식19건·반례2개 확인. 표시 추정비$0.428506·실제 청구액null. 독립 검토/통합 상태는 [D01](docs/operations/execution-roadmap.md#d01-사용-검증), 근거/한계는 [사용 검증 보고](docs/reviews/claude-cli-usage-audit-2026-10-24.md)를 따른다. 운영 배포·예약 변경 없음.

## 2026-10-24 — 종목 위키 리서치의 수집일 검사

- 종목 위키가 날짜와 무관하게 연구행을 재사용하던 경로를 수정했다. KST 수집일0~30일만 문맥에 넣고 연도 누락·잘못된 날짜·미래행은 제외한다. 기존30일 lint 기준을 재사용하며 수익 최적 기준으로 주장하지 않는다.
- 최근 수집일 순서의 첫 연구행을 긴 거래 교훈보다 먼저 전달한다. 과거 거래 통계/교훈과 원문은 보존하고, 수집일과 원자료 관측일·현재 신호를 구분해 표시한다.600자/팀300자 제한은 유지한다.
- 재현11건 실패 → 새15건 포함 관련66검사 통과. 최종 전체9,108검사·문법/비밀 검사·독립 중요 리뷰 통과. CI/통합 결과는 [E02-W1](docs/reviews/wiki-context-audit-2026-10-24.md)을 따른다. 운영 미배포·10/26 고정 실측 예약 유지.

## 2026-10-24 — 배치의 비활성 전략 후보 점유 수정

- `SwingScreener`에서 enabled를 전략 필터 이전에 적용해 비활성 RSI2가 활성 SEPA를 중복 제거로 없애거나 VCP 후보를 막는 결함을 고쳤다. SEPA 명시 off도 적용한다. 초기 점수0의 활성 전략 간 우선순위와 기존 점수 기준은 유지한다.
- 기본값은 기존 배치 소비자와 맞춰 RSI2=false/SEPA=true, VCP 독립라인=true다. VCP 비활성은 독립 후보만 끄며 탐지/오버레이는 유지한다. 런처의 VCP-only 미기동과 점수 탈락 뒤 VCP 복구는 변경하지 않는다.
- 실제 필터/생성자 배선/후단 전달 회귀10건 중 수정 전8건 실패, 수정 뒤 관련250·전체9,093검사와 독립 Claude Opus 중요 리뷰를 통과했다. 최종 CI·통합 상태는 [실행 원장 E02-F2](docs/operations/execution-roadmap.md#e02-f2--비활성-전략의-후보-점유-제거)를 따른다. 운영 `44483017`·10/26 고정 실측 예약을 유지하며 운영 미배포·경제성 미확인이다.

## 2026-10-24 — 선정 입력 매핑·연속 수급 가점 오류 수정

- [E02 입력 점검](docs/reviews/selection-source-map-2026-10-24.md)에서 장중/배치 원천·파생 정보·시각·후보 모집단을 대조했다. 다중 원천 호출과 독립 정보·수익 기여를 구분한다.
- `StockScreener`가 중간 미확인/후보 이탈 뒤에도 과거 양성 기록으로 연속 수급 가점을 주던 결함을 고쳤다. 현재 참여 표시가 없는 종목의 연속 이력만 끊고 정상 가점 기준·수급 결측 정책은 유지한다.
- 실제 스크리닝 회귀5건 실패 재현 후 관련173·전체9,083검사와 독립 Claude Opus 중요 리뷰를 통과했다. 호출 횟수 기준이며 보고 폴백도 호출하므로5분 실시간 연속 수급을 보장하지 않는다. CI/통합 결과는 [실행 원장](docs/operations/execution-roadmap.md#e02-입력-점검)의 PR 영수증을 따른다. 운영과10/26 고정 예약은 유지하며 이번에 배포하지 않는다.
- 배치의 비활성 RSI2 사전 중복 제거 가능성은 E02-F2로 별도 등록했다. 실전 발생/수익 영향은 미확인이다.

## 2026-10-24 — Claude/Codex 개발 협업·엔진 CLI 타당성 검토

- [D01/L01](docs/operations/execution-roadmap.md#d01l01)에 현재 로그인·실제 Claude Opus 검토 성공과 역할 분담을 기록했다. 개발/운영 준비/리뷰에 두 도구를 활용하며 작성자와 최종 리뷰어를 분리한다.
- 엔진 API를 즉시 교체하지 않고 장후 연구의 운영 밖 비교를 후속 후보로 정했다. 초 단위 진입·예산·판단 시각 계약, 구독 비용/한도와 API 과금 차이를 [개발 문서](docs/operations/local-development.md#cli-collaboration)에 명시했다.
- 비용 불명은 기존 사용자 방침대로 null/log_and_continue를 유지한다. 이번 개발 검토를 거래 모델 성능·절감액 증거로 사용하지 않는다. 문서 변경이며 운영 설정·예약·배포 변경은 없다.

## 2026-10-24 — O01 예약 적용·T02 역할표·O02/A01 후속 대사

- PR #256 `186bc542`·전체/CI 9,075검사 후12:47에22시 cron 한 줄을 고정 보고 전용 실행으로 교체했다. 설치 중 추가 재시작 없이 운영HEAD·PID·보호5파일·다른예약·10/26 고정소스를 보존했다. 앞선 테스트의 재시작 사고와 자연 발송 미확인은 [O01](docs/operations/execution-roadmap.md#o01)에 별도 기록했다.
- KIS/Toss 소비자별 시각·시장·원주가/수정주가·현재 봉·TTL·실패 계약을 [역할표](docs/superpowers/plans/2026-10-23-kis-toss-read-offload.md#t02)에 고정했다. 현재 추가 대체는 미적격이며 실측 뒤 유지/보류를 결정하고 선정·진입 평가로 복귀한다.
- 보존기한 3건의 대상 파일 존재·소유 UID·권한·크기를 읽기 전용으로 확인했다. 삭제 시점의 현재 참조·진행 작업 재확인과 실삭제는 별도다. 기존 권리 23파일 지문·22창/8행 대사를 마쳤으며, 새 계좌 API 호출은 없다. 시작 NAV·외부 흐름 등의 결측과 순손익/TWR null을 유지한다.
- 문서 검토와 운영 설치·실측을 [실행 원장](docs/operations/execution-roadmap.md)에 구분한다. 이 문서 후속은 봇 재배포 대상이 아니다.

## 2026-10-24 — O01 옛 LLM 자동 전환을 보고 전용으로 정비

- `llm_migration_monitor.py`: 설정·상태 쓰기, 자동 모델 승격/재시작 제거. 과거 자료/phase 요약과 Telegram 보고만 유지, dry-run/명시 입력 지원. 과정 품질과 정확도·순수익의 차이를 표시한다.
- 환경 로딩을 CLI로 옮기고 Telegram 키4개로 제한했다. 테스트는 과거 phase·품질 충족/미충족·상태 보존·발송 실패/세션 정리를 검증한다.
- 계획·검증·실제 적용과 RED 시험 중 재시작 사고는 [실행 원장 O01](docs/operations/execution-roadmap.md#o01)에 기록한다. 운영 봇 재배포 없이 고정 별도 소스의 예약 교체를 진행한다.

## 2026-10-24 — 현재 과제·과거 완료 범위·예약의 통합 실행 원장

- [실행 원장](docs/operations/execution-roadmap.md)에 Toss REST 보고 연결과 아직 미완료인 장중/WS 분산을 구분하고, KIS·보고·선정/진입·청산·LLM·계좌 작업을 완료 근거와 다음 ID로 연결했다. 세션 시작/완료 규칙과 기존10월14일 일정의 대체 안내를 함께 반영했다.
- ubuntu cron10개, 미래 retention3개, 과거 elapsed timer, 봇 내부 일정을 읽기 전용 대조했다. 매일22시 옛 모델 마이그레이션의 조건부 설정 쓰기/재시작이 현재 정책과 충돌함을 확인해 **O01**로 우선 등록했다. 아직 수정/중지하지 않았다.
- 운영 `44483017`·PID3125313·매수 중지·월USD100과 기존 예약은 유지한다. 이번 변경은 작업관리 문서이며 배포/재시작·새 API/유료 호출·삭제가 없다. 문서 검증·독립 리뷰·통합 결과는 이 변경 PR에 기록한다.

## 2026-10-24 — KIS 조회량·Toss 보고 후속 판독

- 고정 localhost health의 KIS 계수만 저장하고 동일 서비스 실행의 전후 차이를 원래 차원별로 판독한다. 계수 결측·감소·실행 교체는 비교 불가이며 잔액 등 전체 health는 저장하지 않는다.
- 기존 Toss 안전 reader에 당일 아침 cohort와 정확한16:00 slot의 terminal 판독을 추가한다. 다른 날짜/slot 혼입·손상·미완료·후보0을 구분하고 실제 보고 사용/전송을 추정하지 않는다.
- 전체9,052검사·독립 리뷰 후 고정 `f8ef32eb`의10월26일 읽기 전용 작업7개를11:06 KST 설치했다. 긴 cron 명령은 길이 제한으로 등록되지 않아 기존 예약이 보존됐으며, 검증한 동일 실행 본문을 별도 파일로 옮긴 뒤 구문 검사·등록·읽기 대조를 통과했다. 기존3개 예약과 운영 PID/설정은 보존했다. 실제 실행·조회 절감·수신 대조는 대기다.
- [Plan → Do → See·검사·예약 영수증](docs/superpowers/plans/2026-10-24-live-readout.md). 운영 봇·매수 중지·월USD100을 유지하며 별도 도구는 재배포 대상이 아니다.

## 2026-10-24 — Toss 보고 설치·활성화·운영 반영

- PR #252 고정 `44483017` 배포rc0·운영9,027검사 통과,01:46:06 PID3125313 기동 후 복구ready·미체결0·NRestarts0 확인.
- 전용 root artifact/v3 승인 설치와 실제 봇 계정의 무접속 기동 검사 완료. 기존 Toss 자격을 사용하고 환경에는 `TOSS_REPORT_API=1`만 추가했다. 보호6파일·기존 비용2,757행·매수 중지·월USD100·cron 보존.
- 10월26~30일16:00–16:05 당일 아침 후보 보고에만 허용한다. 시작 영수증/토큰0으로 실제 API 첫 실행은 아직이며, 다음 거래일 cohort·KIS 같은 PID 스캔 계측·보고 출처 대조를 남겼다. [정본](docs/superpowers/plans/2026-10-24-toss-report-runtime.md#운영-적용-완료). 문서만 갱신하며 재배포하지 않는다.

## 2026-10-24 — Toss 보고 가격의 실제 실행 경로 연결

- root 보호 artifact를 검증하는 별도 report helper, v3/report_display 전용 조립기,
  고정 실행 argv·최소 환경·유한 JSONL 부모 client와 기본 dry-run 설치기를 추가했다.
- 아침 후보의 날짜·원생성 시각·순위/종목·해시를 저장/복원하고, 장후 조회 완료 뒤
  같은 cohort의 가격만 사용한다. 실패·구형 metadata는 기존 조회를 유지한다.
  시장 기준 unknown 가격은 참고가 대비 수익률을 계산하지 않는다.
- 실제 subprocess stdout 포화 종료·시계 역행 TTL·scheduler 재진입·잘못된 cohort
  재사용·장후 종료 경계 OAuth를 재현/수정했다. 실제 sealed helper→부모→보고
  통합을 포함한 검증/리뷰/PR 영수증은 [정본](docs/superpowers/plans/2026-10-24-toss-report-runtime.md) 참조.
- 첫 CI에서 발견한 UTC/KST 테스트 날짜 불일치를 재현하고 테스트 시계와 임시 캐시를
  고정했다. 제품 코드는 유지하며 최종 전체 CI 결과를 병합 조건으로 둔다.
- 운영 코드·설정·기존 observer·주문/매수 중지·월USD100 변경 없음. 신규 helper 설치/
  활성화·실제 공급자 요청 감소는 아직이며 현재 보고의 직접 절감 대상은 pykrx/Naver다.

## 2026-10-23 — KIS 조회 보완 배포와 Toss 기동 경로 정정

- PR #250 고정 `a512268e`를22:49:57 KST 배포,22:54:03 사후 확인에서
  PID3076848·기동246.2초·복구ready·미체결0·NRestarts0. 운영 전체8,910 passed/
  2 skipped/2 xfailed·707.44초·격리0·문법/비밀 검사 통과, 배포rc0·롤백 없음.
- 보호7파일·기존 비용2,740행·매수 중지·월USD100·cron 보존. 새 기동 오류0,
  이전 프로세스 정상 종료·미종료 HTTP 세션 경고0·정리 실패0을 확인했다.
- Toss 보고 연결은 운영 미활성화다. 실제 진입점의 deployment 주입과 v3 조립,
  당일 보고 목록 전달, 조회 완료 대기가 빠져 있어 새 설정만으로 해결되지 않는다.
  현재 보고 경로의 KIS 호출은0이므로 Toss 첫 적용을 KIS 절감으로 계산하지 않는다.
  [배포 영수증·정정·남은 구현](docs/superpowers/plans/2026-10-23-kis-toss-read-offload.md#10월23일-후속--운영-배포와-toss-실제-기동-경로-점검).
- 장외 표본은 실제 스캔 부하가 거의 없어 요청 절감률을 판정하지 않는다. 새 프로세스의
  분석 요청 계수부터 기록하고 다음 실제 스캔에서 자료 나이·후보 결측과 함께 비교한다.
  이번 후속은 문서만이며 운영 재배포·새 Toss 설치·예약 변경이 없다.

## 2026-10-23 — KIS 분석 조회 절약과 Toss 보고 연결 후속

- 시장자료·스크리너 직접 GET 12곳에서 작은 오류 본문을 제한 시간 안에 읽고,
  확인된 EGW00201만 기존 공용 대기로 전달한다. HTTP500 미확인 오류·취소는 구분하며
  요청 한도·계좌 간격·추가 재시도는 변경하지 않는다.
- 스크리너·섹터 분석에만 브로커별 60초 일봉 캐시와 동일 진행 요청 합치기를
  연결한다. 원 요청 시작·날짜/세션·자료 깊이를 검사하고 실패/부족 자료는 재사용하지
  않는다. health에 분석 요청 계수를 별도로 표시한다. 다음 5분 스캔은 새로 조회한다.
- Toss는 새 v3 목적 승인·명시 deployment opt-in에서 완결된 관측 가격을 보고서에
  전달한다. 원 관측/수신시각·미확인 시장 기준을 보존하며 변화율은 계산하지 않는다.
  실패·만료·종료·최초 슬롯 기한 뒤 응답은 표시하지 않고 기존 조회로 돌아간다.
  [설계](docs/superpowers/specs/2026-10-23-kis-toss-read-offload-design.md) ·
  [PLAN→DO→SEE 및 검증 상태](docs/superpowers/plans/2026-10-23-kis-toss-read-offload.md).
  개발·병합과 운영 설치/배포·실제 요청 감소는 구분한다.
- 전체8,910 passed/2 skipped/2 xfailed·격리0·문법/비밀 검사 통과, 독립 중요
  리뷰 지적 P2 한 건 수정·재승인. [PR #250](https://github.com/qwq-partners/qwq-ai-trader/pull/250)의
  CI/병합과 운영 적용은 별도이며 운영`4f39c90c`·기존 설정/예약을 유지했다.

## 2026-10-23 — 보고 수신 근거와 주간 결측 후속

- PR #248 고정 `4f39c90c`를18:21:51 KST 배포,18:24:41 사후 확인에서 PID3053423·기동170.6초·복구ready·미체결0·NRestarts0. 로컬/CI/운영 각각8,826검사 통과·독립 중요 리뷰 승인·배포rc0, 보호7파일·기존 비용2,712행·매수 중지·월USD100 보존.
- 이전 프로세스 실제 종료에서 미종료 HTTP 세션/정리 실패0. KIS 제한은18:28/18:33에 재발했다(18:35 누적HTTP50014건·EGW계측문구26회·기관조회ERROR1). 이전 배포에서도 같은 주기 문제가 있었고 복구ready·루프정체/실패누적0은 유지됐다. 자료 조회 제한은 미해결 후속이다. [실행 근거·남은 확인](docs/superpowers/plans/2026-10-22-report-content.md#10월23일-보고-후속-운영-배포-완료). 이 문서 후속은 재배포하지 않는다.

- 미장 사진 생성 장수·장별 API 수락을 일반 로그에 남긴다. 360px 합성 렌더링으로 글자·수치·결측 표시를 점검했으며 실제 수신 화면 확인과 구분한다.
- 아침 계획 기준시각을 보고 생성시각과 구분하고, 장후 후보 비교에 원래 참고가·출처·기준시각을 표시한다. 가격·순위·주문 조건은 그대로다.
- 주간 매도 후 관측의 전부 결측 보고 누락과 비유한 가격 통과를 수정한다. [PLAN→DO→SEE·검증·운영 영수증](docs/superpowers/plans/2026-10-22-report-content.md#10월23일-보고-수신-근거와-주간-결측-후속). 모델/예산·매수 중지·운영 시각은 유지하며 검증/배포 완료를 미리 주장하지 않는다.

## 2026-10-23 — 보고 연결 종료 보완 배포와 아침 자연 실행 확인

- PR #246 고정 `fcb05bbe`를16:47:24 배포,16:50:07 사후 조회에서 PID3033826·기동163.2초·NRestarts0·복구ready·미체결0을 확인했다. 로컬/CI/운영 각각8,819검사와 독립 중요 리뷰 통과, 배포rc0·롤백 없음.
- 보호7파일·기존 비용2,701행·매수 중지·월USD100·cron을 보존했다. 새 실행 저널231건 오류0. 기존 프로세스의 종료 경고1건과 pytest 임시 폴더 정리 경고는 구분해 기록했다.
- 07:01 미장 본문 API 수락,07:31 생성본/발송문 exact_text 일치,08:25 후보0 보고 수락을 확인했다. 이미지 도착·가독성, 후보가 있는 보고 내용, 새 코드의 다음 실제 종료는 미확인이다. [검증·배포 정본](docs/superpowers/plans/2026-10-22-report-content.md#10월23일-연결-종료-보완-운영-배포). 문서만 갱신하며 재배포하지 않는다.

## 2026-10-22 — 보고·시장자료 HTTP 종료 누락 보완

- 정상 종료 시 빠졌던 전문가·테마 뉴스·스크리너·KIS 시세와 미국 시세/텔레그램 singleton의 기존 연결을 정리한다. 새 객체·요청은 만들지 않고 비교 작업자·LLM·판단 기록 뒤, 공용 토큰보다 먼저 닫는다.
- 경로별 2초의 취소 유예와 오류 격리로 뒤 자원 정리를 이어간다. 주문·매수 중지·모델·예산·보고 시각은 유지한다. [PLAN→DO→SEE와 운영 상태](docs/superpowers/plans/2026-10-22-report-content.md#보고-연결-종료-후속).
- 수정 전 19 failed/1 passed로 누락을 재현했고, 수정 후 신규 21개를 포함한 관련 95개 시험 통과·외부/운영 접근0이다. 전체 검사·독립 리뷰·운영 반영은 정본의 후속 근거를 따른다.

## 2026-10-22 — 결측 보완 운영 배포 완료

- PR #244 고정 `73c171cd`를 적용했다. 로컬/CI/운영 각각 8,798 passed / 2 skipped / 2 xfailed, 격리 위반0·문법/비밀정보 검사 통과. 독립 중요 리뷰 P0/P1/P2 0, 정상 입력 300사례 동일·직렬화/복원 600건 통과.
- 17:43:43 새 PID2932832 기동, 17:47:58 기동254초·복구ready·미체결0·NRestarts0, 보호7파일과 기존 비용2,440행 보존 확인. 매수 중지·월USD100·관측 원장·예약 유지, 배포 rc0·롤백 없음.
- 새 기동 저널220건 오류0·보고 루프 예외 종료0. 같은 초에 기록된 이전 PID의 미종료 클라이언트 세션 경고1건은 현재 기동과 분리했다. [실행 근거·남은 실제 발송 확인](docs/superpowers/plans/2026-10-22-report-content.md#결측-보완-운영-배포-완료). 이 후속은 문서만 변경하며 재배포하지 않는다.

## 2026-10-22 — 장후 보고 실점검과 비유한 시장자료 보완

- 16:30 전문가 브리핑의 알림 API 성공 응답을 확인했다. 실제 후보 보고 설정은 08:25/16:00이며 장후 보고는 당일 후보 0개로 본문을 만들지 않았다.
- 미국시장·거시·글로벌의 NaN/무한대·불리언을 정상 수치로 인정하던 경계를 보완한다. 결측이 섹터 순위·점수·자료 확보 판정에 들어가지 않으며 정상 음수/0%와 원래 관측 기간은 보존한다.
- [실제 입력 결함·PLAN→DO→SEE·검증 및 배포 상태](docs/superpowers/plans/2026-10-22-report-content.md#10월22일-장후-발송-점검과-결측-보완). 정책·모델·예산은 유지한다. 구현·검증과 운영 반영, 실제 메시지 전달은 각각 구분한다.

## 2026-10-22 — 보고서 개선 운영 배포 완료

- 서버15:35 단발 예약으로 고정`072f4c9e`를 적용했다. 운영 전체8,652 passed/2 skipped/2 xfailed·703.76초·격리0·문법/비밀정보 검사 통과,15:47 새 PID2905925 기동,15:49 deployed_healthy/rc0·롤백 없음.
- 15:50 별도 사후 조회에서 실제 HEAD/포트/PID·기동181초·복구ready·미체결0·NRestarts0, 보호7파일·기존 비용2,426행 보존과 자기 cron 제거를 확인했다. 월USD100·매수 중지·미확인 비용 처리 정책은 유지한다.
- 전문가 스케줄러 시작·기동 이후 저널231건 오류0 확인. 실제 보고의 생성과 사진/본문 전달은 예정 시각 이후 별도 확인한다. [배포 영수증](docs/superpowers/plans/2026-10-22-report-content.md#10월22일-실제-운영-배포-완료) · [발송 체크리스트](docs/operations/monitoring-checkpoints-archive-2026-11.md#10월22일-보고서-개선--배포와-실제-발송-확인).
- 이 후속은 실행 근거와 문서만 갱신하며 추가 운영 배포·시험 발송은 하지 않는다.

## 2026-10-22 — 오전 관측 판독 완료·보조 가격 쌍 4개

- 원문 상태24,917건을 포함한42,487기록이 완전 봉인됐고 기록된 드롭0·해시 체인·연구/시각 연결을 검증했다. 전날 상태19,000건 상한으로 중단되던 문제는 이번 수집에서 재발하지 않았다.
- 원래 수동 판독 창이 지나 별도14:50~15:20 창/출력만 만들고14:51 고정 소스로1회 실행(rc0). 원래 입력·시도·정책은 보존했으며 추가 API/LLM/주문/재시작은 없다.
- 후보19개 모두시장 방어 차단(cash 미도달), 선정 산술19개 대사, 상위5 중 보조 가격쌍4. 나머지1개는배정 후 첫 체결 상태6.418초로 사전5초 창 초과다. strict 장 상태unknown·순수익null 유지.
- [실측·고정 지문·해석 한계·다음 순서](docs/operations/pregate-capture-2026-10-22.md#10월22일-실측-판독--완전-원장과-보조-가격-쌍-4개). 보고서15:35 배포 대상`072f4c9e`는 유지하며 이 변경은 문서뿐이다.

## 2026-10-22 — 보고서 배포 리뷰 대체 승인 및 예약 설치

- 사용자가 독립 Codex 리뷰 대체를 명시 승인했다. PR #240을 `072f4c9efa5c86da2fe8d5ca1a8cadc88d7dcbe7`로 병합했으며 검증된 `48aceea6`와 트리가 동일하다. PR 전체8,652검사·격리0·문법/비밀정보 검사 통과.
- 06:39 KST 단발 cron 설치·기존 항목 보존 확인. 운영 `84fc2b3a`와09:25–09:51 고정 관측을 보존하고 오늘15:35 KST 이후 한 번 배포한다. 실제 배포는 미실행이다. 저장소 밖 실행기에 날짜·운영 버전·봉인·미체결·복구·매수중지 가드와 실패 영수증을 둔다.
- 예약 실행기 검토에서 전후 배포 잠금,150초 뒤 HEAD 재조회, 시간초과 시 부모 종료와 무관한 하위 그룹 정리를 보완했다. 설치·검증·실제 실행은 [정본](docs/superpowers/plans/2026-10-22-report-content.md#10월22일-리뷰-대체-승인과-단발-배포)을 따른다.

## 2026-10-22 — 아침 미장 보고서 모바일 후속 (운영 미배포)

- 확대 없이 읽을 수 있도록 720px 지수/VIX·ETF/대표주 두 장으로 구성한다. 한글 이름·큰 등락률·고대비 배경을 사용하고 작은 고정 시총 히트맵을 제거한다.
- 미수집 Russell·ETF의 허위0%를 제거하고 결측·미래 시장시각·날짜 혼재를 구분한다. VIX를 주가 손실과 같은 의미로 표시하지 않는다.
- 동일 조회 자료만 사용하며 S&P500 맵용 추가 조회를 제거한다. 사진 전송 실패와 무관하게 전체 본문을 제공한다.
- [본문·대상·모바일 크기 계약](docs/agents/reporting.md), [통합 검증 및 미배포 상태](docs/superpowers/plans/2026-10-22-report-content.md). 기존PR #240에 포함하며 그 이전 커밋의CI 성공을 새 변경의 검증으로 취급하지 않는다.


## 2026-10-22 — 거래 보고서 본문·평가 연결 개선 (운영 미배포)

- 미국 자료의 실제 시장일·조회 시각·유효 수치, 후보의 선정 근거·기존 계획가·만료·재확인 조건을 표시한다. 임의 목표/손절, 최소 후보 채우기, 미체결 후보 적중률을 제거한다.
- 전문가 요약에 현금/매수 중지와 상충 신호의 확인 조건을 붙인다. 공시는 접수일·유형 일반 설명·가능한 DART 원문 링크를 구분하며 조회 실패를 공시 부재로 표시하지 않는다.
- 일일 복기는 거래저널 수치로 표시하고 AI 수치 재작성·정적 기본자본의 계좌 수익률 표시를 막는다. 매도 후·게이트·반사실 자료는 가격 관측으로 표현한다. 주간 원칙은 토요일 주차당 한 번 시도한다.
- 장전 캐시는 같은 한국 날짜의 과거 6시간만 결합하며 실제 보낸 본문과 일치하는 생성본을 평가한다. 모델/예산/매매 정책은 유지한다.
- 검증·독립 리뷰·고정 관측 보존 및 장외 배포: [Plan→Do→See](docs/superpowers/plans/2026-10-22-report-content.md), [보고서 계약](docs/agents/reporting.md). 실제 배포 완료로 해석하지 않는다.

## 2026-10-21 — 전문가 브리핑 근거·집계·표시 정합화

- 시장 보정·방향·약세 합의·규칙 #11의 유효 입력을 같은 시장 전문가 6개로 통일한다. 뉴스/실적/섹터를 참고로 분리하고 약세 합의에도 최소 4개 입력을 요구한다. 내부 가중치를 예측 신뢰도 퍼센트로 표시하지 않는다.
- 금리 수준을 ‘급등’으로 바꾸는 별도 LLM 종합, 검색 키워드·공시 건수의 호재 가산을 제거한다. 뉴스 중립/미분류 분모·동일 URL 중복·대표 근거를 수정한다.
- 섹터의 1세션/5세션/20세션 등락·원천·가격일·실제 기간·정량 점수 포화를 함께 표시하고 만료 후 갱신 실패한 메모리 값을 재사용하지 않는다. 미국 ETF 구간·SOX 최소 봉·야간 선물/일본 대체지표 표시를 구분한다.
- 새 발송 체제 보정 점수를 당일 예측 적중률에서 제외하는 해석 표식을 추가하며 과거 평가 기록은 보존한다. [Plan → Do → See·검증·독립 리뷰 영수증](docs/superpowers/plans/2026-10-21-briefing-reliability.md).
- 최종 전체 8591 passed/2 skipped/2 xfailed, 구문·비밀정보 검사·격리0. 독립 중요 리뷰 P1 1건/P2 3건 수정 후 재승인, 남은 P0/P1/P2 0. 원격 CI/병합은 PR 결과를 따른다.
- 개발 변경이며 운영 `84fc2b3a`·10월22일 예약·매수 중지·월 USD100 정책은 변경하지 않는다. 예측 정확도/순수익 개선은 미입증이다.

## 2026-10-21 — 기존 자료 기반 종목 선정 입력 정비

- 거래량 보완의 짧은 일봉 캐시 때문에 이후 상위20에 진입한 후보의 ATR 검사와 감점이 빠지는 문제를 재현했다. 캐시 미스에서 뒤 변동성 필터와 같은 30일을 조회하며 기존 점수·진입 임계값은 유지한다.
- 배치 판단 지표를 대기 신호·JSON 복원·실행까지 보존하고 VCP 생산자의 지표 전달 누락도 보완했다. 원래 시각·명시적0/결측·구형/손상 자료를 구분한다. [PLAN→DO→SEE·범위·후속 순서](docs/reviews/selection-input-followthrough-2026-10-21.md).
- 최종 관련281·전체8,551 passed/2 skipped/2 xfailed, 구문·비밀정보 검사·격리0. 독립 중요 리뷰의 VCP P1 수정 후 재승인, 남은 P0/P1/P2 0. 필수 CI·병합은 PR 영수증을 따른다.
- 사용자 결정: 모의투자·가상자금은 진행하지 않는다. 기존 API 집계만 분석하며 실계좌·운영·매수 중지·고정 관측 예약은 변경하지 않는다. 입력 수정은 순수익 개선 입증과 구분한다.

## 2026-10-21 — 10월22일 관측 운영 배포·예약 설치 완료

- PR #236 병합 `84fc2b3a`를15:42:43 KST 배포, PID2700895·NRestarts0·기동168초·복구ready·미체결0·매수 중지 확인. 로컬/PR/main/운영 각각8,528검사 통과.
- 보호1,208경로·기존 비용행을 보존하고 소비된10월21일 설정만 백업·퇴역했다.10월22일09:25 단발 타이머 active/enabled, 설치 중 추가 재시작0.
- 고정 판독 입력 `--check` 통과, 실제 수집/판독 시도는 아직 미소비. [PLAN→DO→SEE·영수증·다음 순서](docs/operations/pregate-capture-2026-10-22.md#10월21일-운영-적용-영수증). 매매·모델·월USD100 유지, 이 문서 후속은 재배포하지 않는다.

## 2026-10-21 — 10월22일 고유량 단발 관측 준비

- 새 고정 날짜 설치기와활성화 프로필에 `bounded-envelope-v1`·장 상태65,000·BOOK35,000·240,144,543B를 명시한다. 소비된10월21일 시도만 퇴역하고 이전 원장/판독 자료를 보존한다.
- 압축 합성 입력에서 종료 대기5초 미봉인을 확인해 새 날짜만10초로 맞춘다. 수집 종료·구독·기존 writer/fsync·전역 최대 대기는 유지한다.
- [PLAN→DO→SEE·거래일 확인·검증·운영 적용 순서](docs/operations/pregate-capture-2026-10-22.md). 실제 배포/설치·미래 실수집/판독과개발 검증을 구분하며 매매 정책·매수 중지·월USD100은 유지한다.

## 2026-10-21 — 첫 스캔 원문 보존 용량 보완

- 명시 `bounded-envelope-v1`에서 해시·순번·JSON 행 부가 비용과 시작/봉인 공간을 따로 계산·강제한다. 기존 계약과 저장 형식은 유지하고 큰 입력을 잘라 정상화하지 않는다.
- 장 상태65,000·BOOK35,000·메타201·기타512의 예산은240,144,543B로256MiB 판독 한도 안이다.512MiB 보유 레코드 보호·운영 시세 콜백을 유지한다.
- 합성96,345기록 완전 봉인·드롭0·후보5개의900초 보조 비교쌍을 확인했다. 전체8,468검사·구문/비밀정보 검사·격리0, 독립 중요 리뷰 추가 지적0. 실제 시장 처리율·순수익은 미검증이다.
- [PLAN→DO→SEE·합성 검증·새 실측 준비](docs/research/pregate-readout-2026-10-21.md#원문-보존-용량-보완--plan--do--see). 검증·리뷰·병합 상태는 이 변경 PR 영수증을 따른다. 운영 배포·수집 예약·매매 정책 변경은 별도다.

## 2026-10-21 — 실측 원장 상한·현금 차단 판독

- 예약 활성화와38,096기록 봉인을 확인했다. 장 상태19,000건 상한으로complete=false, 드롭0은 상한 이후 누락0의 근거가 아니다.
- 원래 판독 입력을 보존하고 별도13:36 실제 시계로 한 번 판독했다(blocked/rc2). 해시 체인·study 결합은 유효하며, 기록된첫스캔23개는시장방어통과·cash차단이다. 가격쌍과순수익은미산출을유지한다.
- [PLAN→DO→SEE·실제유량·용량계약·다음순서](docs/research/pregate-readout-2026-10-21.md). 비공개 원문에서 집계만 기록하며, 다음은원문보존예산·고유량시험·자본/API점검이다. 제품코드·운영·모델·새예약변경없음.

## 2026-10-20 — 운영 배포·10월21일 단발 관측 예약 설치 완료

- 사용자 승인으로 PR #232의 고정 `d5dd37bc`를15:53:32 KST 배포·재시작했다. 운영 verify8,452 passed/2 skipped/2 xfailed·구문/비밀정보 검사 통과, rc0·롤백 없음.
- PID2598868·NRestarts0·복구ready·미체결0·매수 중지와 보호1,201경로/기존 비용행 보존을 확인했다. 월USD100·unknown1/normal·`log_and_continue`·모델 배분은 유지한다.
- 소비된10월20일 설정을 백업·퇴역하고 **10월21일09:25 단발 타이머**를 설치했다. 설치 중 추가 재시작0,09:51 수집 종료·09:55~10:30 별도 수동 판독 사전검사 완료. 실제 수집/판독과 자동 판독 예약은 아직 없다.
- [PLAN→DO→SEE·고정 지문·운영 영수증·남은 순서](docs/operations/pregate-capture-2026-10-21.md#10월20일-운영-적용-영수증). 이 후속은 실행 결과 문서만 갱신하며 추가 운영 배포 대상이 아니다.

## 2026-10-20 — 10월21일 사전 정책 단발 관측 준비

- 새 고정 날짜 설치·활성화 프로필과 명시 observed-flow 정책 검사를 추가한다. 소비된 10월20일 자료를 보존하며 09:25 활성화·09:30~09:35 첫 스캔·09:51 종료·1262초 구독을 고정한다.
- 별도 오프라인 판독 버전은 기존 strict 결과와 보조 가격 변화를 함께 저장한다. 종목 분모·제외 사유·비교쌍을 남기고 VI·체결 가능성·순수익으로 승격하지 않는다.
- [PLAN→DO→SEE·검증·운영 적용 전제](docs/operations/pregate-capture-2026-10-21.md). KIS 달력 1회 조회로10월21일 거래일 확인, 토큰 캐시 불변. 운영 배포·재시작·설치·예약은 미실행이며 유료 엔진 LLM 호출 없음.
- 전체8,452 passed/2 skipped/2 xfailed·구문/비밀정보 검사·격리0, 독립 중요 리뷰 P0/P1/P2 0. 합성39,055기록/드롭0·보조 비교5쌍이며 실제 처리율·체결·순수익 증명은 아니다. CI/병합은 PR 영수증을 따른다.

## 2026-10-20 — 체결 관측 후 호가 이동 보조 판독

- 새 study에 명시한 `pregate-observed-regular-flow-v1`만 사용하는 오프라인 판독기와 CLI를 추가한다. 원장 지문·완전성 및 기존 strict 결과 전체를 보존한다.
- 배정 후5초 내 체결 상태 뒤 첫 호가와900초 후 첫 호가를 고정한다. 수신/발행 시각·연결/세대·당일/원문 형식·상반 사건을 확인하고, 조건부 비용 차감 전 호가 변화율과 결측을 함께 출력한다.
- [계약·흐름·실행·검증·후속 순서](docs/research/pregate-readout-2026-10-20.md#후속-구현--체결-관측-후-호가-이동-plan--do--see). VI·거래/체결 가능성과 순수익은 미판정이며10월20일 실측을 소급 재분류하지 않는다. 운영 배포·재시작·신규 API/LLM 호출·새 수집 설치/예약 없음.
- 최종 관련63·전체8,282 passed/2 skipped/2 xfailed·격리0·비밀정보 검사 통과. 수신 순서/원문 보존 지적 수정 후 독립 재리뷰 P0/P1/P2 0. 필수 PR CI와 병합은 PR 영수증에서 확인한다.

## 2026-10-20 — 후보 실측 판독·장 상태 결측 분해·예약 테스트 시계

- 기존09:25 예약과09:50:08 봉인11,172기록/드롭0을 확인했다. 만료된 수동 판독 입력을 보존하고 새 시간 창/결과 경로로13:12:07 고정 소스를 판독했다(rc0).
- 첫 스캔21개 모두시장 방어 차단, 상위5 배정·세 채널 ACK·기준/900초 호가 쌍5 확인. 첫 체결 상태는 첫 호가 이후이며 장운영 데이터0으로 사전 가격 비교 가능0·순수익null이다.
- [PLAN→DO→SEE·원인·후속 순서](docs/research/pregate-readout-2026-10-20.md). 초기 상태와 사건형 VI 채널 계약을 다음 과제로 정리했다. 제품 코드·운영·매수 정책·모델·새 수집 예약 변경 및 운영 재배포 없음.
- 최초 PR CI는 기존 설치 테스트11건이 실제 시계의10월20일09:20 마감을 넘어 실패했다. 테스트의 합성 설치 시각을 고정하고 마감 거부 검증/운영 마감 조건은 유지한다. 최종 전체 검증 결과는 PR 영수증에서 구분한다.

## 2026-10-19 — 후보 관측 판독 준비·비교 기준 고정

- 파일 전용 판독 실행기에 명시된 pregate 프로필을 추가한다. 판단 파일 없이 기존 후보 CLI 하나만 실행하고 사본·지문·실제 시각·시도 영수증을 보존한다. 기존 LLM 프로필과 운영 수집은 유지한다.
- 첫 스캔 전체/상위5 가격 관측과 시장 방어 한 단계 우회 진단을 결과 전에 고정한다. 뒤 단계 미도달·장 상태 결측·순수익 null을 보존하며 매수 정책으로 적용하지 않는다.
- [PLAN→DO→SEE·판독 절차·남은 우선순위](docs/operations/pregate-readout-2026-10-20.md). 검증·별도 소스/manifest 준비 결과는 이 변경 PR 영수증을 따른다. 실제 수집/판독·자동 예약·유료 AI 분석은 구분하고 운영 재배포하지 않는다.


## 2026-10-19 — 첫 스캔 준비 상태·10월20일 단발 설치

- 명시 guarded v4만 실제 버퍼/저널/피드 연결·자원·연결 세대·운영 수요를 로컬 준비 상태에 노출한다. 준비 중 기존 운영 BOOK은 한도 안에서 허용한다. 기존 LLM·비명시 첫 스캔 계약은 유지한다.
- 소비된 v5의 영수증·설정을 보존하면서 고정10월20일 단발 입력을 설치한다. 배포 잠금·원본 지문·단위 소유권·타이머 중지/비활성·drop-in inode·설치 마감과 재시작 전 재검사를 적용하며 실패 시 새 예약만 확실히 정지한다.
- [PLAN→DO→SEE·시간/자원 계약·복구 경계·수집 뒤 판독](docs/operations/pregate-capture-2026-10-20.md). 독립 리뷰의 준비 BOOK 오거절 P1을 회귀검사와 함께 수정했다. 전체 검증·병합·실제 운영 결과는 이 변경 PR 영수증이 정본이며 실수집·순수익 성공을 미리 판정하지 않는다.

## 2026-10-19 — 첫 스캔 관측의 메모리·종류별 저장 예산

- 명시 v4 `record_allocations`에512MiB 보유 레코드 보호와 종류별 개수 제한을 적용한다. 선택 `record_max_bytes`로 UTF-8 크기까지 강제할 때만 가중 저널 예산을 허용한다. 설치·재생·자원 점검은 `first_scan_resources.py` 계약을 공유한다.
- 실제 수집 경로의 합성38,570프레임/37,443기록·5종목 기준/900초 호가 연결, 메모리 실패 시 불완전 봉인·운영 시세 전달 유지를 검사한다. 실제 시장 유량/수익 보장과 구분한다.
- [PLAN→DO→SEE·한도·합성 근거·다음 순서](docs/research/pregate-candidate-observation-2026-10-19.md#후속-plan--첫-스캔의-메모리-보호와-저장판독-한도). 과거 v4·기존 LLM 계약 유지. 운영 배포·새 관측 설치는 준비 상태/소비된 v5 교체 절차 후 함께 진행한다.

## 2026-10-19 — 시장 방어 이전 후보의 오프라인 관측 준비

- 첫 스캔 반환 후보 전체를 유지하면서 상위5 배정·첫 KRX BOOK·900초 후 첫 BOOK·각 시점 장 상태를 판독한다. 원장/정책/선정/게이트 선언을 대조하고 불량 첫 호가·미성숙·동시각/다른 연결 상태를 정상화하지 않는다. 주문·체결·순수익 판정은 생성하지 않는다.
- 자원 점검은 전체 후보 메타데이터·5종목×3채널·운영/외부/예비 등록·구독 수명주기·두 가격 기준점·상태·저널/읽기 한도를 계산한다. 실측 유량·메모리·준비 상태·소비된 v5 교체는 미검증/미구현이므로 설치 가능은 false다.
- [PLAN→DO→SEE·흐름·사용 예·검증·남은 순서](docs/research/pregate-candidate-observation-2026-10-19.md). 기존 수집/LLM 판독/매매 경로·운영 설정·예약 변경 없음. 오프라인 도구는 운영 재배포하지 않는다.

## 2026-10-19 — v5 실측 판독과 선정 근거 대조(문서만)

- 09:25 활성화·10:00 봉인3,573기록/드롭0 확인. 원래 수동 판독 창 만료 후 별도10:39~10:54 계획으로 고정 소스/동일 입력을 판독했고 네 CLI rc0. 기존 manifest·attempt·운영은 보존했다.
- 반환 후보41건(23종목) 모두시장 방어에서 차단. 선정 산술41건·SPDI 단일 단계+20점3건, 동일 계열 보너스 단독 계산1건 점수 변경/순위 불변. LLM0·후보호가0으로 가격/순수익 비교는 미완료다.
- [실측·한정 계산·다음 PLAN→DO→SEE](docs/research/selection-readout-2026-10-19.md). 관련311검사 통과·격리0, 문서/체크리스트 갱신. 코드·운영·매수 중지·모델·수집 예약 변경 및 재배포 없음.

## 2026-10-18 — 동일 진입의 첫 청산 판단 오프라인 재생

- 실제 ExitManager의 생성자·등록·가격 평가를 독립 시계/임시 상태/수수료로 실행한다. 동일 신규 KR 진입과 장중 PRICE 경로에서 두 정책의 첫 판단을 비교하며 체결 단계는 진행하지 않는다.
- 입력/설정/소스 지문과 최초 이벤트·수량·사유를 보존한다. 경로 내 무신호는 미관측, 양쪽 미관측의 차이는 null, 순수익도 null이다. CLI는 명시 입력과 새 비공개 결과 파일만 사용한다.
- [범위·사용 예·검증·다음 순서](docs/reviews/first-exit-replay-2026-10-18.md). 운영 ba29b903·v5 예약과 매수 중지는 유지한다. 오프라인 도구는 운영 재배포 대상이 아니다.

## 2026-10-18 — 종목별 실시간 RAG 매매 파이프라인 검토(문서만, 코드·운영 변경 없음)

- [대조 검토·변형 가정·적용 순서](docs/research/realtime-rag-pipeline-review-2026-10-18.md). 사용자 제시 "원천 → 티커 분배기 → 종목별 독립 큐 → 실시간 RAG+LLM → 즉시 주문" 구조를 현재 엔진(30분 뉴스·보유 종목 10분 공시·공용 큐·`query_symbol` 600자 맥락·Bull/Bear 10초 폴백·게이트/원장/킬스위치)과 대조했다.
- 결론: 전체 미적용. 근거는 91배 회전·수수료=손실 구조(9월 리뷰), 계좌 기준선 결측(TWR null), KIS appkey당 1세션·등록 41건, 월 USD 100 예산, 뉴스 선행성 미입증(텔레그램 채널 30건 중 28건 기사 재게시). 가져올 조각 ①수집 시점 종목 태깅+원천 시각(64차 `source_observed_at` 공백) ②후보 DART 위험 공시 게이트 거절 근거 ③맥락 확장 오프라인 재생 비교 ④토스 관측 전용 재가동(새 grant·유한 후보).
- 변형 가정: 로컬 RTX 5080 16GB+64GB는 LLM 지연/비용/메모리를 풀지만 KIS 세션·한도·한 계좌 두 프로세스 중복 주문·회전 구조는 못 푼다 → 오프라인 재생기/수집기 호스트, 운영 계좌 2호기 금지. KIS+토스 병렬은 관측 폭(41→+100종목)과 원천 교차 확인을 주지만 실행 가격은 KIS KRX 단일·토스 KRX+NXT/LOSSY 재표기 금지 → "병렬 판단"이 아닌 "병렬 관측".
- 10-13 사전 확인: `t.me/s/<채널>` 공개 미리보기는 인증 없이 수집 가능(글 번호·게시 시각·`?after=`/`?before=` 페이지네이션), 운영 서버 접속 가능 여부는 미확인. 이 확인도 코드 변경 없음.

## 2026-10-18 — 청산·선정·귀속 운영 배포와 v5 예약 완료

- PR #221 reader `710af553`를 먼저 기동 확인한 뒤 #218/#219/#222 통합 `ba29b903` 배포 rc0. 최종 운영7956 passed/2 skipped/2 xfailed·기동150초 이상·오류0·복구ready를 확인했다.
- v4 타이머 중지 후 새 v5 실제 입력 중요 리뷰와 check/apply·새8파일/과거332파일 대조 완료. 매수 중지·월USD100·미확인 비용 정책·진화 설정·보호1187경로와 기존 비용행 보존.
- 10월19일09:25 자동 수집 예약, 10:00 종료. 10:05~10:20 판독 입력은 사전검사까지 준비했으며 자동 판독은 미예약이다. [운영 영수증·실행 절차](docs/operations/selection-capture-2026-10-19.md#10월18일-주문-귀속-배포와-v5-교체) · [통합 검토](docs/reviews/attribution-rollout-2026-10-18.md).
- 아래 같은 날짜의 준비·미배포·v4 유지 항목은 각각 적용 전 이력이다. 후속 문서 커밋은 재배포하지 않는다.


## 2026-10-18 — 호환 복구 기준과 v5 관측 통합

- 과거 원장을 보존하는 reader와 최종 귀속 기능을 두 단계로 적용하도록 준비한다. v5는 이전332파일을 보존하고 새 선정 형식을 실제 런타임/판독기에 연결한다.
- 최종 통합7956검사·격리0·문법/비밀검사·중요 재리뷰 통과. [검증·리뷰·운영 경계](docs/reviews/attribution-rollout-2026-10-18.md)를 구분한다.

## 2026-10-18 — 주문 귀속 원장의 호환 복구 기준

- PR #219의 검증된 귀속 형식 검증기와 원장 reader만 이전 동작에 추가한다. 기존 Order·주문 생성·ExecutionHistory 의도 쓰기는 변경하지 않는다.
- 새/과거 사실이 섞인 원장을 보존한 채 읽고 구형 의도를 계속 추가할 수 있어야 한다. 무효 귀속을 정상 과거 행으로 취급하지 않는다.
- [두 단계 배포와 v5 관측 계획](docs/superpowers/plans/2026-10-18-attribution-rollout.md). 검증·병합·실제 운영 적용의 완료 근거는 실행 뒤 기록한다.

## 2026-10-18 — 주문 귀속·증분 체결 ID 대사 (운영 미배포)

- 후보·계획·신호·판단 ID를 주문 의도에 불변 값으로 보존한다. 과거 facts 재생은 원형을 유지하며 미관측 ID는 사유와 함께 null이다.
- 기존 오프라인 대사에 개별 execution_id 연결과 미전송·거절·불명·무체결 주문 분모를 추가한다. 수량/가격 일치나 callback 반환을 DB commit 확정으로 해석하지 않는다.
- [PLAN→DO→SEE·검증·롤백 호환 한계](docs/reviews/order-attribution-2026-10-18.md). 운영·설정·10월19일 관측 예약은 변경하지 않는다.

## 2026-10-18 — 수급 근거 관측·Swing·일별 날짜 정합성 (운영 미배포)

- Swing 수급의 겹치는 출처 합산과 미관측의0 변환을 제거하고, LCI/SEPA/RSI2에 투자자별 근거와 후보별 날짜를 전달한다. 기존 숫자 캐시를 검증된 수급으로 승격하지 않는다.
- 일별 수급은 날짜를 확인한 별도 v2 캐시를 사용한다. 오래된 하루 자료를 여러 날짜로 복제하지 않으며, 결측 거래일에서 연속 매수를 끊고 불완전한5일 합계는 null로 표시한다.
- 명시 설정 selection-basis-v4에서 실제 판단 당시 근거와 SPDI 한 단계의 정책 차이를 기록한다. 기존 관측 형식과10월19일 예약은 보존한다.
- 로컬 전체7569 passed/2 skipped/2 xfailed·격리0·문법/비밀검사 통과. 뒤이어 결측 소비자4회귀를 추가한 관련179검사 통과, 독립 Opus5 재리뷰 P0/P1 없음·전체 검증 조건 충족. 최종 커밋 CI는 PR #218에서 확인한다.
- [PLAN→DO→SEE, 검증·리뷰 및 남은 순서](docs/reviews/supply-evidence-correctness-2026-10-18.md). 순수익 효과는 아직 미검증이다.

## 2026-10-18 — 청산 설정·선정 입력 정비 (운영 미배포)

- KR 복합 청산 4개·ATR 연동 3개 설정 전달과 기동 전 검증, 활성 ATR 상한 보완, 유효 레짐 전환과 초기 R 불변 회귀. 일봉 평가의 복합 설정도 연결하고 완전 parity 미충족을 범위에 명시한다.
- 원문 근거 없는 수급은 미관측으로 유지하고 SPDI/개인 단독 의심의 같은 근거 중복 감점을 제거한다. 캐시600초·스캔 격리·기존 shadow 미비교 상태를 보존한다. MRS는 같은 날짜의 완료 봉으로만 계산한다.
- [PLAN→DO→SEE와 남은 순서](docs/reviews/exit-selection-correctness-2026-10-18.md). 최종 로컬7452 passed/2 skipped/2 xfailed·격리0·문법/비밀검사 통과, 독립 Opus5 중요 리뷰 승인(P0/P1 없음). 비차단 잔여 의견은 정본에 구분했다. 운영 소스·설정·10월19일 예약 무변경.

## 2026-10-18 — 직접 KIS 계측 운영 배포·v4 관측 교체 완료

- PR #216 고정 `a0bc9c94` 배포 rc0·PID2208722·NRestarts0·기동155초 정상. 로컬/PR/main/운영 전체7290 passed/2 skipped/2 xfailed·격리0·문법/비밀검사 통과, 독립 소스/실제 입력 리뷰 P0/P1/P2 0. 보호606경로와 기존 비용 행 보존.
- v4 실제8파일·이전156파일/백업·소스/설정/PID 대조 완료,10월19일09:25 타이머 enabled/active·미소비. 별도 판독 소스398파일/manifest 사전검사 완료, 판독 미실행·미예약. 신규 계측에 기동 KIS 조회5건/오류0이 나타났으며 장중 절감/수익 효과는 미확정이다.

- 사용자 즉시 배포 지시에 따라 PR #215의 직접 조회 계측과 일치하는 v4 활성화/설치 경로를 구현·설치했다. 고정 해시로 검증한 v3 트랜잭션을 재사용하고 기존 v1/v2/v3 입력·설치·백업156파일을 보존한다.
- 설치 및 활성화 시 이전 세 예약의 정지·미소비를 재검사한다. 새 날짜/시간창 변경 없이10월19일09:25 활성화·09:30~09:40 입장·10:00 종료를 유지한다. 실패 시 과거 예약은 자동 재가동하지 않는다.
- [PLAN→DO→SEE와 실제 운영 근거](docs/operations/selection-capture-2026-10-19.md#10월18일-직접-kis-계측-배포와-v4-교체). 구현·검증·배포·설치·실수집을 구분하며 매수 중지·월100·설정과 과거 원장을 보존한다.

## 2026-10-17 — 시장자료·스크리너 KIS 직접 GET 계측 (운영 미배포)

- 기존 브로커 집계에서 빠진 시장자료10곳·스크리너2곳의 GET 시도와 응답/오류를 별도 고정 차원으로 기록한다. 추가 요청·JSON 읽기·재시도 없이 캐시/휴장일 여러 조회/야간선물 대체 경로를 보존하고 네이버는 제외한다.
- 상태 응답에 `kis_direct_requests`를 별도로 제공한다. 기존 `kis_requests`의 분모는 유지하고 본문/계좌/종목 등은 집계에 저장하지 않는다. non-200 본문의 코드·개별 송수신 시각·다른 프로세스는 범위 밖이다.
- 검증: 로컬 전체7132 passed/2 skipped/2 xfailed·격리0·문법/비밀검사 통과. 전체 수집 뒤 추가한 개인정보1검사를 포함한 최종 관련26검사도 통과했고 독립 리뷰 미해결 P0/P1/P2 0이다. 최종 전체 건수는 PR/main CI 기록을 따른다.
- [PLAN→DO→SEE와 운영 적용 경계](docs/integrations/external-apis.md#2026-10-17--시장자료스크리너-직접-get-계측-운영-미배포). 운영 `8003acbd`·월요일 수집 예약·준비한 판독 입력은 유지한다.

## 2026-10-17 — 월요일 v3 판독 입력 준비

- 기존 네 CLI 판독기의 검증된 소스와10월19일 v3 study/원장/월 판단 경로를 비공개 manifest로 고정했다. `--check`는 통과했고 미래 내용/봉인·판독 결과는 미확정이다. 출력·attempt 미생성, 자동 판독 미예약, 추가 증권사·유료 모델 호출 없음.
- 후보가 있는 v3 자료의 실제 네 CLI 연결을 두 경우로 검증했다. 24단계 선정·판단/호가 결합·장 상태 결측·+899초 대신+900초 선택·세션 미검토·원본 보존을 확인했다. 통합7107 passed/2 skipped/2 xfailed·격리0·문법/비밀검사와 독립 리뷰 P0/P1/P2 0을 통과했다.
- [질문별 판독 항목·실행 순서](docs/operations/selection-capture-2026-10-19.md#10월17일-후속--판독-입력-고정)를 기록했다. 운영 코드·고정 SHA·수집 예약은 변경하지 않았다.


## 2026-10-17 — 대시보드 운영 배포·월요일 v3 관측 교체 완료

- PR #212 고정 `8003acbd` 운영 배포 rc0·PID2140438·NRestarts0·복구ready·미체결0. PR/main/운영 전체7105검사와 독립 중요 리뷰 통과, 매수 중지·월100·unknown1/normal·설정/기존 원장 보존. 새 v3 실제 입력 검토·check/apply·사후 검사 완료,10월19일09:25 예약·미수집. 전후180초 브로커 HTTP시도 51→4; 장중/전체 경로·순수익 효과는 미확정.
- PR #211의 대시보드 KIS 조회 절약·출처 계측을 사용자 승인으로 운영에 반영하기 위해 별도 v3 관측 설치 경로를 구현·설치했다. 기존 v1/v2 입력·설치·백업68파일을 보존하고 두 이전 타이머의 정지/미소비를 확인한다.
- 원래09:25 활성화·09:30~09:40 입장·10:00 종료를 유지한다. 새 SHA/PID/설정/소스 지문은 실제 배포 후 고정했고, 설치·예약 완료와 향후 실수집을 구분한다.
- [PLAN→DO→SEE 및 운영 근거](docs/operations/selection-capture-2026-10-19.md#10월17일-대시보드-배포와-v3-교체). 매수 중지·월100·미확인 비용 로그 후 계속·운영 진화 수정 보존.

## 2026-10-17 — 대시보드 KIS 조회 절약·출처 계측 (운영 미배포)

- PLAN: 무접속/휴장 전광판 반복 조회를 줄이고 요청 출처와 시세 TR을 구분한다.
- DO: SSE 무접속 수집 중단, HTTP/SSE 공용 표시용 KR 캐시(장중10초·휴장300초·동시호가10초), 날짜/세션 갱신, 동시 요청 합치기, 실패/빈 응답 쿨다운과 원 조회 시각 보존. 미국 지수/거래 가격 경로는 분리한다.
- DO: 브로커 시세 작업3종/TR3종·대시보드 source2종·일봉 페이지·EGW00201 집계. direct HTTP는 기존 범위 밖이다.
- SEE: 최종 전체7043 passed/2 skipped/2 xfailed·격리 위반0·문법/비밀 검사 통과, 관련61검사·실제 서버 연결/UTC7검사·JS3경우 확인. 독립 Sol/high 요청 리뷰 P0/P1/P2 0, 실제 모델 metadata 미노출. [설계·흐름·실측 한계](docs/integrations/external-apis.md#2026-10-17--대시보드-kis-조회-절약출처-계측-운영-미배포). 운영846c3215·월요일 v2 고정 입력 보존, 배포/재시작/예약 변경 없음.


## 2026-10-17 — 주간 복기 실측·월요일 준비 재확인

- 09:30:42 주간 매도 복기 시작→09:31:21 보고서 저장, 표본10(사후 분류: 놓침0/회피10/중립0). 역할 감사에서 요청/응답 모델 `gpt-6.1-sol`, 요청 추론 medium, 정상 응답·입력1164/출력1681(추론405 포함)·36.708초·추정USD0.01972를 확인했다. 수익성이나 청산 우수성을 입증하는 결과로 승격하지 않는다.
- shadow/승격점검/수확 주간 리포트의 발송 완료 로그, 모니터링43/SQL12·게이트 분석401건/7종 완료를 확인했다. 별도13:57 후속 스냅샷에서 기존 unknown1·원장 행/설정 보존, 월 정책 normal·진행 중 예약0·복구ready·미체결/정체0을 확인했다.
- 월요일 v2 새8파일/기존24파일·소스/설정 지문·PID2076300·NRestarts0·09:25 예약·미소비 상태 유지. 이번 점검은 읽기 전용이며 배포/재시작/점검용 증권사·유료 LLM 호출/새 알림 발송 없음.
- KIS 로그78줄을39개 거절로 중복 제거(현재가36/일봉3). 최근1초 호출 수와 마지막 임의 송신 이후 시간을 실제 송신 간격으로 해석하지 않는다. [PLAN→DO→SEE·원인 귀속 한계·다음 순서](docs/operations/selection-capture-2026-10-19.md#10월17일-오후--주간-복기-실행-확인). 이 문서는 운영에 재배포하지 않는다.

## 2026-10-17 — 비용 미확인 로그 후 계속 정책

- 사용자 명시 요청에 따라 운영 설정에 `missing_cost_policy: log_and_continue`를 추가했다. 과거/신규 미확인 금액은unknown·actual=null로 보존하고 합산에서 제외하며 호출을 허용한다. 원장 초기화·0원 대사는 없다.
- 확인된 비용·활성 예약·인증 보류액·80/95/100 정책과 저장 손상/상한 위반 방어는 유지한다. 상태/감사/기존 정책 알림에 미확인 개수를 표시하며 공급자 비용 제출을 재개 조건으로 삼지 않는다.
- 실제 task 폴백 한 번·다음 호출 허용을 연결하고, 미확인 뒤 JSON/빈 응답/섀도우 연쇄 호출과 인증·권한/안전 거절 우회를 제한한다. 최종UTC전체7034passed/2skipped/2xfailed·격리0·문법/비밀검사 통과, 독립 중요소스 두범위와 문서리뷰 지적을 종결했다. PR #208을 `846c3215`로 병합·배포했고 PR/병합 후 CI와 운영 전체검사도 각각7034 passed/2 skipped/2 xfailed로 통과했다.
- 03:08:35 KST 기동 후162초 점검에서 PID2076300·NRestarts0·복구ready·미체결/정체0·매수 중지·기존 원장/설정 보존을 확인했다. 기존 unknown1/actual=null 유지, 월 정책 normal·새 Gemini 정산1건·초기 오류0. 실제 timeout 폴백은 이 운영 구간에서 발생하지 않았다.
- 03:14:44 새10월19일 v2 설치 rc0, 03:17:30 사후 검사 rc0. 새8파일·기존24파일/백업·고정 소스/설정·PID 불변, 타이머 enabled/active·다음 실행10월19일09:25·미소비/미수집 확인. 이전 v1은 중지/미소비로 보존했다. 문서 후속은 재배포하지 않는다.
- [PLAN→DO→SEE·배포/새월요일 관측 순서](docs/research/gemini-timeout-fallback-2026-10-17.md#10월17일-사용자-결정--비용-미확인-로그-후-계속). 아래 엄격한 기존unknown 차단은 변경 전 이력이다.

## 2026-10-17 — PR #207 배포·기존 관측 예약 중지

- PR #207/main `f844d9d6`을02:25:18 KST 배포·기동했다. 운영 전체6918 passed/2 skipped/2 xfailed·격리0·문법/비밀정보 검사 통과, 배포rc0·자동 롤백 없음. 기동154초 뒤 PID2047470·NRestarts0·복구ready·미체결0·KR매수중지를 확인했다.
- 기동 모델은 정식Lite·월100, 환경/진화 수정·과거 원장/관측 보존. 새timeout 보조표0행이며 기존unknown1/blocked 유지, 예상된 테마 비용 차단ERROR1·그 외 오류/Traceback0. 실제 유료 폴백 성공은 아직 미확인이다.
- 새SHA와 맞지 않는10월19일v1 타이머만02:20:48 disabled/inactive로 전환했다. 원본 입력/설치/백업과 미소비 상태 보존, 현재 월요일 자동 관측 없음. 기존unknown 근거 처리와 새profile/epoch 검토 후 재준비한다.
- [PLAN→DO→SEE·검증·남은 순서](docs/research/gemini-timeout-fallback-2026-10-17.md#10월17일-운영-후속--plan--do--see). 독립 중요 운영 리뷰의 가드 결함을 보완했고 후속 문서는 운영에 재배포하지 않는다.

## 2026-10-17 — Gemini 시간 초과 비용 보류와 폴백

- 정식Flash-Lite의 단일 텍스트 요청 상한을 전송 전에 기록하고, 명시 시간 초과에서는 실제비용null·unknown을 유지한 채 가용 예산에 보류액을 반영한다. 대체OpenAI 호출은 별도 입장/예약을 거친다.
- 일/월 예산·시도 기록·알림에 미확정 보류를 분리하고, JSON후속/섀도우 추가 호출을 제한한다. 취소/고아/불완전 사용량/기존unknown은 자동 해제하지 않는다.
- 개발 기본 모델을stable로 변경하고 종료preview의 새 월 예산 입장을 거부한다. 과거 원장/보고용 추정 요금은 보존한다.
- UTC전체6918passed/2skipped/2xfailed·격리0·문법/비밀검사 통과. 독립 중요 리뷰의 월 경계/거절 P1두건과 감사 P2한건을 수정해 최종 미해결P0/P1/P2없음.
- [PLAN→DO→SEE·검증·운영 미배포/남은 복구](docs/research/gemini-timeout-fallback-2026-10-17.md). 이번 유료 호출·운영 원장 변경·배포·재시작·예약 변경 없음.

## 2026-10-17 — 주말 설정 대조·유료 호출 보류 진단

- 금요일 진화 반환·토요일 리밸런싱 오류/주차소비와 고정 소스/설정/설치 지문을 대조했다. 월요일09:25 예약은 유지하되 유료 판단 준비 완료와 구분한다.
- Gemini 테마 분석120초 시간 초과로 미확정 비용1건·월 정책 차단을 확인했다. 한도 소진이 아니며 공급자 근거 없는0원/예약 추정 정산·재시작 해제를 하지 않는다.
- KIS 리미터 경고와 API 재시도 경고의 중복 집계를 제거해221건을 브로커 계측과 대조했고, 직접HTTP500 6건은 별도 미분류했다. 관련 오프라인125검사 통과·격리 위반0, 코드/운영/예약/비용 원장 변경 없음.
- 공급자 화면은 일별 합계만 확인되어 요청별 정산 근거는 미확보다. 미확정 비용의 별도 점유는 미구현·미승인 설계안으로 분리하고 과거 건 자동 소급/차단 해제를 금지했다.
- [PLAN→DO→SEE·증거·복구 우선순위](docs/operations/selection-capture-2026-10-19.md). 문서 후속 커밋은 고정 운영에 재배포하지 않는다.

## 2026-10-16 — 선정 근거 배포·10월19일 관측 설치

- PR #204/main `2046e729` 운영 배포,15:57 기동 PID1969596·NRestarts0. 운영 전체6877검사·문법/비밀정보/격리검사 통과, 복구ready·미체결0·매수 중지·월100 보존.
- 고정 실제 입력 독립 중요 리뷰와 check/apply rc0 후10월19일09:25 단발 예약 설치.09:30~09:40 입장·10:00 종료, 새 once 미소비·실수집 미완료. 과거4입력 백업·소비된 drop-in만 제거, 설치 중 추가 재시작0.
- 주말 자동 진화/리밸런싱 뒤 설정 지문 대조가 필요하다. 변경 시 활성화는 재시작 전 실패하되 시도가 소비되며 자동 재설정/재시도하지 않는다. KIS 요청 제한은 배포 전부터 발생한 별도 운영 진단 항목이다.
- [PLAN→DO→SEE·실제 영수증·남은 작업](docs/operations/selection-capture-2026-10-19.md). 이 문서 후속 커밋은 운영에 재배포하지 않는다.

## 2026-10-16 — 휴장 전 연결 검증·선정 근거·다음 관측 후보

- 실제 스케줄러/엔진/교차 검증/LLM 응답/원장/900초 가격 평가/브로커 매수 중지의 연결 시험을 추가한다. 외부 입력은 합성이며 자연 표본·실제 체결/수익 증거가 아니다.
- 명시 `selection-basis-v3`에 원문 수급의 양수/관측된 비양수/미관측, 순서가 있는24단계 점수 기록, SPDI의 미관측 감점만 억제하는 국소 비교를 추가한다. 과거 v1/v2·기존 후보/점수/호출 수는 유지한다. 정규화 기본0·순위 미등장·빈 캐시는 관측된0으로 바꾸지 않는다.
- 10월17일 토요일을 제외한10월19일 후보 설치기를 별도로 준비한다.09:25 준비·09:30~09:40 입장·10:00 종료, 새 v3/1,800초 lease만 요구하고 소비된10월16일 증거와 역사 설치기는 보존한다. 실제 설치/예약/배포는 하지 않았다.
- [PLAN→DO→SEE·시험·독립 리뷰·자원 근거·남은 순서](docs/research/selection-evidence-followthrough-2026-10-16.md). 이번 작업의 유료 모델/브로커 호출·운영 변경 없음, KR 매수 중지·월100·유료 비교OFF 유지.

## 2026-10-16 — 실측 판독과 후속 LLM 시간 방어

- 07:35 역할·08:50 장전·09:45 판독 성공 확인. 봉인 원장 재생과 전날 고정한 원천계열 보너스 대조: 두 반환 후보 모두점수80미달, 보너스 변경0·LLM시작0·후보호가0. 가격/청산/모델 수익 비교는 미완료다.
- 신규 LLM 관측의09:15 허용이 후속 교차검증09:30 하드 가드와 어긋남을 확인했다. `700494a0`의 설치 runtime/관련 시험5파일로 새 설치만09:30 하한으로 보완하고 과거 원장 해석·실거래 시간/점수는 유지한다. 전체6698검사·독립 중요 리뷰 통과.
- [PLAN→DO→SEE·검증·운영 보존·다음 순서](docs/research/llm-capture-readout-2026-10-16.md). 운영de6c5bf7·매수 중지·월100·유료 비교OFF 유지, 이번 배포/재시작/새 예약 없음.

## 2026-10-16 — 장전 단발 판독·점검과 비교 계약

- 10월15일23:40 KST 독립 시스템 타이머07:35/08:50/09:45 설치·대기 확인, 고정 소스92a6dcae·설치 영수증 보존. 전체6690검사·독립 리뷰 통과, 보호 지문334개와 봇/기존 예약 불변 확인. 실제 점검·관측/계좌 수익 판정은 미완료다.

- 기존 4개 CLI를 고정 순서로 호출하는 비공개 단발 판독기: 실제 시각/날짜·study/source SHA·중복/동시 실행·snapshot·입출력/메모리/시한 검사, 미봉인·결측·실패를 순수익과 분리한다.
- 아침 역할 감사/발송 버전 연결 및 장전 코드·설정·예약·로컬 health 읽기 점검. 미래 기록·미전송·거절·중복 비용을 성공으로 취급하지 않는다.
- 기존 KIS 권리23파일/8행 및 청산29건 집합 재대사, 현재 선정 입력 결함 감사, R1 비용/지문 재확인, 같은 진입 청산5초 공백 계약을 기록했다. 거래 점수/주문/모델 비교 활성화 변경 없음.
- [PLAN→DO→SEE·검증·설치 상태](docs/operations/premarket-followthrough-2026-10-16.md). 운영 de6c5bf7와 기존09:10관측을 유지하며 개발 커밋은 재배포하지 않는다.

## 2026-10-15 — 모델 역할 배포·10월16일 관측 예약 완료

- PR #200을 `de6c5bf7`로 운영 배포, PR/main CI와 배포 verify6633검사 통과. 22:29 기동 후162초 점검에서 오류0·미체결0·복구ready, KR 매수 중지/기존 예산 기준선/수정 evolved 보존.
- 실제 최종 소스와 과거 소비 증거를 묶어 독립 검토·설치 check/apply rc0,10월16일09:10 타이머 enabled/active 확인.09:15~09:25 입장·09:41 종료, 설치 시 추가 bot 재시작/Toss 시작 없음. 과거 원장/연구/once/시작영수증 보존, 소비된 drop-in만 원본 백업 후 정리.
- [실행 지문·검증·다음 PLAN→DO→SEE](docs/research/engine-model-allocation-2026-10-15.md). 이 문서 후속 커밋은 예약의 HEAD 고정을 위해 운영에 재배포하지 않는다.

## 2026-10-15 — 엔진 역할별 LLM·보수적 비용 집계

- 보고 설명/아침 보고를 정식 Gemini 3.1 Flash-Lite/minimal, 주간 매도 후속 복기를 GPT-6.1 Sol/medium으로 분리하고 역할별 입력·출력·시간·예산을 고정했다. 기존 진입/진화 모델과 매수 중지는 유지한다. 새 경로의 불완전·거절 응답을 실패 처리하고 모델/지연/사용량 감사 기록을 남긴다.
- OpenAI 자동 캐시 쓰기 상한과 Gemini 3.8/Argon 할인 종료 후 요금을 새 비용 추정에 반영했다. 과거 정산과 10월13일 R1 초안은 보존하고 재산출 초안을 별도 disabled 파일로 작성했다.
- 전체 verify **6633 passed / 2 skipped / 2 xfailed**, rc0·격리 위반0·비밀정보 검사 통과. 독립 Astra/xhigh 요청 리뷰 APPROVE(P0/P1/P2 0); 실제 reviewer metadata 미노출. [공식 근거·실호출·배포/예약 상태](docs/research/engine-model-allocation-2026-10-15.md).

## 2026-10-15 — 자동 판독 대조·10월16일 단발 관측 준비

- Claude 09:35 자동 판독의 실제 완료·모델/비용·텔레그램·cron 제거를 대조하고, 관측 입장 밖 스캔과 기록기 지연 생성에 대한 해석을 보완했다. 기존 실행기의 재사용 전 P1/P2 보강 항목을 기록한다. [정본·검증·후속 순서](docs/operations/llm-capture-followup-2026-10-16.md).
- 이전 관측은 보존하고 새 고정 날짜/epoch의 설치기·활성화 연결을 구현했다. 신규201·관련UTC/KST873씩·전체UTC6541검사, 문법/비밀정보/격리 검사 통과. 개발 검증과 운영 설치를 분리하며 새 배포/예약/유료 재실행은 하지 않는다. 최종 리뷰/CI는 정본을 따른다.

## 2026-10-15 — 실측 판독·LLM 관측 창의 공통 진입 시간 검증

- 원본 판독에서 후보3건 모두 `entry_time` 차단, LLM시작0·후보호가0·가격 비교쌍0을 확인했다. 09:00~09:10 관측 입장과 실제09:15 진입 시작의 불일치이며, 호가3,515건은 후보와 무관하다. [근거·PDS·미설치 후속안](docs/research/llm-capture-readout-2026-10-15.md).
- 실행일 매크로 일정에 의존하던 계좌 손실 한도 시험은 해당 시험의 달력 조건만 고정했다. 실제 위험 관리·매매 코드는 그대로다.
- LLM 관측 설치 전 전체 입장 구간의 공통 진입 시간 포함 여부와 horizon+최대 호가 지연을 넘는 종료 여유를 검증한다. 거래 게이트·과거 원장 재생·소비된10월15일 profile은 보존한다. 최종 전체UTC6340·후속UTC/KST102씩·독립 최종/재리뷰 P0/P1/P2 0·비밀정보 검사 통과. PR/병합 후 CI는 해당 PR을 따른다. 운영 배포·새 예약 없음.

## 2026-10-15 — 가격 평가기의 LLM 관측 형식 호환성

- `received_entry_input.py`에서 사전 검증된 LLM 시작/배정·원문 장 상태 레코드를 수용하고, 명시 장 상태 수집 계약의 `H0STMKO0` 구독 수명을 검사한다. 기존 원본 해시·순서·후보 분모와 주문 준비·장 상태 검토·첫 호가 조건은 유지한다.
- 실제 수집기와 봉인 원장을 사용하는 신규6·관련KST237·전체UTC6328검사와 독립 리뷰(P0/P1/P2 0)를 통과했다. 기존 분석 결과 바이트 동일·검토 없이 비교 불가·명시 검토 후 비용별 비교쌍 생성 확인. [PDS·검증 결과·후속 실측](docs/research/profitability-kickoff-2026-10-14.md#10월15일--가격-평가기-연결-보완). 전략·수집기·운영 배포·예약 변경 없음; 가격 비교 가능과 순수익 입증은 구분한다.

## 2026-10-15 — 순수익 개선 일정·관측별 판독 준비

- 사용자 승인 우선순위를 [실행 일정](docs/superpowers/plans/2026-10-14-profitability-priority-schedule.md)으로 고정하고 [착수/검증 기록](docs/research/profitability-kickoff-2026-10-14.md)에 기존294검사·설치study 대조·월 전체 판단 혼입 공백을 남긴다.
- P1의 정확한 관측 신호별 판단 분리·결측 판독을 `report_capture_readiness.py`로 구현했다. 비동기 기록 미확정·null 신호 제외·봉인/전체 시간 범위/경제성 분리, 신규11·전체UTC6322·KST관련89검사와 독립 리뷰 통과. 기존 수집 타이머 외 후속 AI 자동 실행은 미등록이며, 운영5444509·매수 중지·월100·유료 비교OFF·10월15일 수집을 유지한다.

## 2026-10-14 — main Verify의 작업자 시험 동기화 수정

- 문서 PR #194 병합 후 main `29b5bbb`의 Verify에서 모델 비교 시험 1건이 DB 조회 오류로 실패했다. 실행 중 외부 DB polling을 가짜 공급자 진입 Event로 바꾸고, 종료 후 정확한 입장 ID 집합을 확인한다.
- 제품 예산/DB 보호는 그대로다. 통제 잠금 반례 실패→통과, 관련 45건·반복 40건·전체 6311건 통과, 비밀정보 검사 통과·독립 리뷰 승인. [원인·검증·최종 상태 정본](docs/operations/llm-capture-2026-10-15.md#plandosee--2212-main-verify-실패-후속). 운영 배포·재시작·예약 변경 없음.

## 2026-10-14 21:59 KST — 단발 LLM 관측 운영 배포·예약 완료

- PR #193/main `5444509` 운영 배포: 로컬/CI/운영6311 passed, 실제 Claude Opus5 종결 승인, PID1720809·NRestarts0·복구ready·pending0·판단 기록 활성.
- 최종 보유 상한512MiB, 복사 전 검증·쌍 원자성 보호. 대표108,804건 저장/봉인·드롭0 실측과 전체검사 근거는 [정본](docs/operations/llm-capture-2026-10-15.md).
- 10월15일08:55 활성화/09:00~09:10 최초5종목 입장/09:26 종료 단발 예약 설치, 실제 수집은 아직 없음. 설치 중 재시작0, 새8파일·과거4백업 검증, 소비된 drop-in만 정리.
- 매수 중지·월100 기존 원장·유료 비교OFF 유지. 후속 문서 변경은 main에만 반영하며 고정 예약을 보존하기 위해 운영 재배포하지 않는다.

## 2026-10-14 — 단발 LLM 관측의 보유 메모리 상한

- 실제 BOOK 파서의 대용량 원문이 저널 거부 뒤에도 메모리에 남는 경로를 재현했다. LLM 관측의 복사 전 검증·512MiB 보유 상한·원자적 판단/배정 쌍 보호 및 실제 준비 상태 검사를 보강한다.
- [자원 실측·PLAN→DO→SEE·운영 배포/설치 결과](docs/operations/llm-capture-2026-10-15.md). 대표 합성 부하와 실제 시장 유량, 구현/병합과 배포/예약을 구분한다. 기존 주문 경로·예산·매수 중지·비교OFF 유지.

## 2026-10-14 — 최초 LLM 판단 5종목의 단발 관측 설치 경로 (운영 미배포·미예약)

- 10월15일 08:55 준비, 09:00~09:10 입장/09:26 종료를 고정하고 기존 REST 상태 보존·50,000/50,000/8,000 기록 할당·사전 배포 SHA·이전 소비 자료를 검사하는 별도 설치기를 추가한다. 디스크 여유·배타 설치·실패 disarm·재시도 금지를 검증한다.
- 현재 프로세스의 RiskManager/관측 callback 연결·실효 자원·초기화된 운영 구독 수요·현재 피드/소켓/ACK를 확인한다. 기존의 단순 window 준비 판정으로 새 profile을 통과시키지 않는다. 종료 중 이전 ACK가 남는 독립 리뷰 반례도 회귀로 추가했다.
- [PDS·검증·독립 리뷰·다음 순서](docs/research/llm-capture-installer-2026-10-14.md) · [PR #192 최종 검증/CI/병합 정본](https://github.com/qwq-partners/qwq-ai-trader/pull/192). --check의 payload 검사와 apply의 runtime 검증을 구분하며 RAM 안전/수익성은 미검증이다. 운영 배포·설치·유료 비교는 실행하지 않았다.

## 2026-10-14 — 기존 REST 현재가의 장 상태 근거 보존 (기본 OFF·운영 미배포)

- 추가 증권 API 요청 없이 `get_quote`의 상태 원문·응답종목·논리 호출 시작/반환 시각을 제한된 스냅샷으로 보존한다. 공식 문서 지문·null 거래소 시각/순번을 기록하고 N/00을 정상으로 판정하지 않는다.
- 명시 `runner-llm-window-v1`의 `rest_market_state_evidence:true`에서만 기존 rest_quote에 저장한다. 과거 연구 형태·기존 가격 반환·WS/경제성 게이트를 보존한다.
- strict 원장 조인에 별도 원문 가용성·결측 사유를 추가한다. 최신 결측/손상·종목 불일치·시각 역전·동률·노후 자료는 제외하며 항상 UNKNOWN이다.
- [PLAN→DO→SEE·공식 근거·흐름·검증](docs/research/rest-market-state-evidence-2026-10-14.md): 관련244검사 통과. 시계 오류로 가격 반환이 사라지는 반례2건도 격리했다. 최종1538d29 전체6122 passed(rc0)·KST107·격리0·실제 Claude Opus5 독립 종결 APPROVE(P0/P1 0). 비차단4의견 판정·리뷰 시간초과 진단·최종 [PR #191/CI·병합](https://github.com/qwq-partners/qwq-ai-trader/pull/191)은 PR 정본으로 확인한다. 운영 배포/새 설치/실수집은 별도다.

## 2026-10-14 — 파일럿 실측 판독·시장 상태 시각 정합화 (운영 미배포)

- 08:55 예약 활성화와09:00~09:05 원장 판독: complete·드롭0·호가903/체결상태856/장운영0. 세 채널 ACK와 실제 수신을 구분하고, 시간 의미/상태 충분성을 봉인 성공과 분리한다.
- 첫 market_state의 수신 시각을 observed_at에도 복사해 앞선 구독 observed 기록보다 역행하는 원인을 재현했다. 실제 수신 시각은 보존하고 복사/발행 시각을 별도로 기록하도록 수정했다. 최초/배치 프레임 red→green, 시계·창 경계 포함 신규13케이스와 관련403검사 통과. 통합bf97cb4 전체6047 passed/2 skipped/2 xfailed(rc0)·격리 위반0, Codex·실제 Claude Opus5 독립 리뷰 차단 결함 없음(비차단 의견과 시계 확인은 정본). 최종 CI/병합은 PR #190 정본 참조.
- 체크리스트에서 예약에 따른 정상 PID 변경과 미래 수집/보존기간 정리 타이머를 구분했다. 장운영은 VI 사건 채널이므로 초기 상태 근거 없이 관측 기간만 늘리지 않는다. 미래 LLM 관측의 날짜별 설치기는 추가 구현이 필요하다.
- [PLAN→DO→SEE·실측 근거·검증·남은 순서](docs/research/market-state-pilot-readout-2026-10-14.md). 운영 재시작·배포·새 관측/유료 비교 활성화 없음.

## 2026-10-14 — PR #190 종료·비용 복구·보고 결함 6건 수정 (운영 미배포·유료 비교 OFF)

- 저장 지연 중 `stop()`이 복구 저널을 먼저 닫던 문제를 수정하고 작업자별 저널 ID/중복 번호 검사를 추가한다. 입장 전 종료는 실행 표본에서 제외한다.
- 예약 COMMIT 후 반환 전 오류에도 요청·슬롯의 토큰 연결을 보존하며, 생성 전 거절도 검증된 대사 결과로 비용을 복구한다. 원래 응답·추정 비용과 재전송 금지는 유지한다.
- incomplete 저널의 손상·결손·미종료 증거를 보고서에 전달하고 총지출을 null로 둔다. 최종 리뷰의 추가 P2(종료 표식 드롭 누계 누락)도 실제 큐 포화 회귀로 수정했다. 집계 가능한 부분합과 원래 추정액 사용 여부, 저널 중복/충돌 진단을 별도 보존한다.
- [PLAN→DO→SEE·검증과 남은 순서](docs/research/model-comparison-review-fixes-2026-10-14.md). `fcabf73` UTC 전체 6034 passed / 2 skipped / 2 xfailed(rc 0), 문법·비밀정보 검사 통과·테스트 격리 위반 0. 독립 Codex 재리뷰와 실제 Claude Opus5 종결 리뷰에서 차단 결함 없음. 운영·예약 변경, 실제 비교 호출 없음.

## 2026-10-13 — 실시간 비교 준비 2차 수정: Codex 독립 리뷰 반례 7건(P1 5·P2 2) 반영 (PR #190 갱신·운영 미배포·유료 비교 OFF)

- **#1 호출 전 일/크기 제한(W-A)**: 정책 v2 에 `pairs_per_day`·`max_common_context_bytes`(기본값 없음) 추가. 러너 `_claim` 의 입장 트랜잭션 안에서 KST 당일 입장 수(`admission_day`)를 세어 초과면 `comparison_daily_pair_cap`, 입력 바이트 초과면 `comparison_input_too_large` — 차단된 쌍은 `model-comparison-pair-blocked-v1` 마커 행으로 고정해 다음날 자동 재실행 없음. 작업자 `offer()` 도 전송 전에 같은 조건으로 거부(`rejected_daily_pair_cap`/`rejected_input_too_large`), 당일 입장 수는 `start()` 때 원장에서 읽어 재시작 후 유지. manifest `execution_policy` 에 `pairs_per_day:1`·`max_common_context_bytes:16384`.
- **#2 복구 무결성(W-A)**: `_verify_attempt` 가 `error` 유무로 검사를 건너뛰지 않고 저장 응답의 모든 키·실패 시도의 차단 사유/상태를 대조, 행 전체를 러너와 같은 `finalize_row` 로 재계산해 일치 요구, `restore_pair_result(..., evidence_path)` 는 작업자 incomplete 저널에 같은 sha256 행이 있을 때만 복원(변조 행 17종 거부 시험).
- **#3 폴백 체인 시한(W-A)**: `PairSpec.fallback_chain_timeout_seconds`(필수)로 폴백 루프 전체를 하나의 `asyncio.timeout` 으로 감싸 운영 `SINGLE_FALLBACK_TIMEOUT` 의미(체인 합산 10초)와 일치. 봉투 `role_controls`·manifest 키 동일, 불일치는 `rejected_control_mismatch`.
- **#4 영속 저널(W-A)**: 작업자 `journal_dir`(기본 `~/.cache/ai_trader/comparison_worker/`)의 `offers-YYYY-MM.jsonl`(offer 봉투 전체·상태 전이)·`incomplete-YYYY-MM.jsonl`(저장 실패 원래 행, 복구 증거). 운영 루프는 큐에 넣기만, 작업자 스레드가 fsync 기록, `stop()` 이 저널을 먼저 비움. `read_offer_journal`/`read_incomplete_journal`(상한 초과는 오류).
- **#5 최신 장 상태 우선(W-B)**: 채널별 최신 레코드를 먼저 고르고 그 레코드가 미자격·빈 값·다른 연결/세대·시각 불명이면 `latest_record_unqualified:<tr>` 로 unknown — 옛 정상값 대체 금지.
- **#6 경제성 근거 일관성(W-B)**: arm admission 의 `snapshot_id == sizing_snapshot.ref`, `anchor_at == row[anchor]`, 모든 게이트 `as_of` tz-aware·≤ anchor(`ADMISSION_SNAPSHOT_MISMATCH`/`ADMISSION_ANCHOR_MISMATCH`/`ADMISSION_GATE_FUTURE`/`ADMISSION_GATE_TIME_INVALID`).
- **#7 비용 집계(W-B)**: 시도별 대사액 우선 → 추정 → unknown(`original_estimated_usd`·`reconciled_usd`·`unknown_attempts`·`lookup_failed_attempts`), 그날 모든 행의 고유 attempt 1회 집계(같은 판단 여러 실행 `pair_runs`·`prior_pair_ids`), blocked 마커 행은 excluded 분모. `build_daily_report(offer_records=)` 로 저널 레코드에서 모집단/제외 유도, CLI `--daily --offers`.
- **통합(코디네이터)**: E2E 를 작업자 저널 산출물 기반으로 교체(테스트 전용 메모리 캡처 제거), 반례 회귀 2건 추가(1쌍/일 두 번째 판단·재시작 뒤 세 번째 판단 호출 전 차단, 64바이트 상한 입력 거부), manifest `known_control_differences` 문장 정정. 검증: 재리뷰 2회차 지적 5건(P1 2: 생성 전 거절이 unknown 정산으로 공유 원장을 차단·pair 행 밖 유료 시도 지출 누락, P2 3: 저널 결손 무시·`event.price or 0`·문서 placeholder/시도별 시한 문장) 반영 — `ComparisonAttemptResult.settlement`(`rejected_before_generation` → 예약 `rejected` 해제·과금 0·lookup `known`), `guard.day_attempts`/`read_day_attempts`(원장만 남은 시도 집계, pending/unknown·incomplete 저널 쌍이 있으면 `total_usd` null), CLI `--incomplete`·`--budget-db`·저널 부재 오류·`offer_journal.complete`, sizing 은 None 만 0. 최종 head 기준 로컬 전체 `scripts/dev/verify.sh`(UTC): **5960 passed / 2 skipped / 2 xfailed**, rc 0, 문법·비밀정보 검사 통과, 격리 위반 0. KST 관련 17파일 607 passed rc 0. 변경 .py 27파일 `py_compile` rc 0, `git diff --check` 통과, dry-run rc 0. 회귀: 1쌍/일 두 번째·재시작 뒤 세 번째 판단 호출 전 차단, 64바이트 상한 입력 거부, 거절 전 생성 뒤 운영 예약 성공, 원장 밖 시도/incomplete/저널 결손 보고, 빈 가격 거부. 재리뷰 2회차(P1 2·P2 2) 반영: 같은 attempt_id 의 원장 정산/대사액(`day_attempts`·`--budget-db`)이 pair 행 추정액보다 우선(`ledger_cost_used_attempts`, 미확정 원장 상태는 unknown), 작업자가 실행 당시 거부한 봉투는 보고서 한도와 무관하게 그 사유로 부적격(`offer_statuses`), CLI `--experiment-manifest` 로 입력 나이·일 표본·입력 크기 한도를 보고에 적용(`selection_limits.source`), 저널 완전성 증거(`run_id`+파일별 `journal_seq` 빈틈·`journal_drop` 마커·비음수 정수 검증, 증거 없으면 `complete=false`), 문서 일치. 재리뷰 3회차(P1 2·P2 2) 반영: 판단별 최초 접수 결과 보존·`rejected_duplicate` 는 제외 사유가 아닌 별도 집계(`duplicate_offers_rejected`), 응답 없이 끊긴 시도의 예약을 대사하면 `known_reconciled` 로 지출 확정(응답 복구 없음·같은 ID 재호출은 `BudgetBlocked` 유지), `journal_seq` 를 파일별로 부여해 월 분할·incomplete 스트림을 유실로 오판하지 않음, 미리보기의 완료 건수와 저널 완전성 Boolean 분리. 재리뷰 4회차(P1 1·P2 3) 반영: 보고서 표본 선정이 작업자 실행 이력을 따름(`started` 이후 판단이 먼저 표본, 수락 뒤 실행 전 `expired` 는 그 사유로 제외 — 슬롯 반환과 일치), 저널 종료 표식 `journal_close`(파일별 `final_seq`·실패/드롭 누계)로 끝부분 유실·열린 run·빈 파일을 완전 판정에서 제외(`open_runs`/`closed_runs`/`write_failures`), 저널 집계를 KST 날짜로 먼저 필터(전날 중복/제외가 섞이지 않음), `nonce`·`decision_id` 는 None 만 기본값이고 빈 값은 거부. 재리뷰 5회차(P0/P1 0·P2 4) 반영: 같은 수신 시각·번호에 내용이 다른 장 상태 기록은 입력 순서와 무관하게 `conflicting_records:<tr>` unknown, 설치기가 manifest `max_input_age_seconds`(0<x≤60 검증)를 작업자에 전달해 보고서와 같은 한도, 원장 시도의 `block_reason` 도 중단 조건 집계에 포함. 재리뷰 6회차(P1 1·P2 4) 반영: 시도 ID↔예약 토큰 연결을 **예약과 같은 트랜잭션** 안에서 영속(`reserve(link_reservation=)`, authorizer 로 `comparison_*` UPDATE 만 허용 — 별도 쓰기 트랜잭션 없이 호출 중 강제 종료 뒤에도 예약 대사가 `known_reconciled` 로 연결), 전이 레코드에 원장 입장 여부 `admitted` 를 기록해 보고서 표본은 `finished` 또는 `admitted=True` 만 실행으로 인정(claim 전 실패·`started` 는 제외 사유로만), 장 상태 충돌 판정을 채널별 최신 키 확정 뒤 전체 비교로 바꿔 순열 불변, `validation_verdict or verdict`·`recorded_at or at` 제거. 재리뷰 7회차(P0/P1 0·P2 3) 반영: 중단 조건에 공유 원장 사유 `unresolved_usage`·`reservation_bound_breach` 포함, 장 상태 분류 `max_age_seconds` 는 유한·하루 이내만(무한/NaN/과대값은 예외 없이 unknown). 최종 검증 수치는 코드 head `5cb1cd5` 기준 로컬 전체 `scripts/dev/verify.sh`(UTC, 워크트리): **5977 passed / 2 skipped / 2 xfailed**, rc 0, 문법·비밀정보 검사 통과, 격리 위반 0. KST(`TZ=Asia/Seoul`) 관련 19파일 649 passed rc 0. 변경 .py 27파일 `py_compile` rc 0, `git diff --check` 통과, dry-run rc 0. 이전 단계 수치(5885/5956/5960/5963/5966/5970/5973/5976)는 각 중간 커밋의 결과이며 이 줄이 최종이다. 이 문서 커밋은 코드 변경 없음. PR CI 는 PR #190 기록.. PR CI 는 PR #190 기록.
- 개발 라우팅: W-A·W-B 요청 claude-opus-5/high, metadata 표시 `claude-opus-5-5`, effort 미노출. 애플리케이션 유료 호출 0, 운영 변경 0. 병합·배포·활성화는 사용자의 Codex 재리뷰 뒤 결정.

## 2026-10-13 — 실시간 비교 준비: 예산 보호·판단 전 입력 봉투·비교 작업자·진입 조건/장 상태·R1 실험 명세 (PR 대기·운영 미배포·유료 비교 OFF)

- **Task1 예산 보호·비용 복구(W1)**: `MonthlyBudgetLedger.reserve(admission_check=)` — 같은 `BEGIN IMMEDIATE`·같은 units 안에서 읽기 전용(SQLite authorizer) 검사. `ComparisonExecutionPolicy` v2(`experiment_usd_ceiling`·`valid_from/until`·`required_policy_mode=normal`, 저장 v1 정책은 `comparison_policy_mismatch`). 거부: `comparison_policy_disabled`/`_mode_not_normal`/`_experiment_expired`/`_economy_threshold`(이번 예약 포함 80% 초과)/`_experiment_ceiling`(실험 ID 전체 예약+정산+unknown 합), 기존 95%/100% 보호 유지. `guard.lookup` 에 `reconciled`·`original_estimated_cost_usd`·상태 `known_reconciled`(기존 대사 CLI 감사 행 연결, 원래 응답 불변). 신규 `model_comparison_recovery`(`inspect_attempt/inspect_pair/restore_pair_result/export_incomplete_pair` — 원래 행·manifest·시도 ID·원장 상태 일치 시만 `result IS NULL` 복구, 현재 시각 생성 없음). 월 전환·재시작·ID 변경이 실험 상한을 되살리지 않음을 시험. 시험 34+7건(80/95/100 경계·정책 비활성·동시 예약·스레드/fork 손실·대사 중복/변조/오래된 preview·쌍 복구 성공1/거부6, 변이 11/11 검출).
- **Task2 판단 전 입력·ID·출처(W2)**: `decision_id` 를 공통 입력·역할 조건 확정 직후·공급자 await 전 한 번 생성해 판단 기록(`decision_record(decision_id=)` 호환 인자)·신호 메타·봉투·쌍 행에 전파(ContextVar, 동시 판단 격리). `comparison-input-envelope-v1`(`model_comparison_input`): 공통 입력·역할/폴백 조건(운영 adversarial 값 복사)·중립 수량·생산자(run/pid/code/source/config 지문)·`input_available_at/handed_off_at/received_at`·`envelope_sha256`·같은 프로세스 난수 HMAC attestation(파일 봉투는 `caller_supplied_not_attested`). 훅은 기본 OFF·비차단·실패 시 판단/fail-open/soft-reject 불변. 평가 기준시각 v2: 쌍 행 `model-comparison-pair-v2`(`input_available_at`·`enqueued_at`·`requested_at`·`evaluation_anchor`·`queue_delay_ms`/`provider_latency_ms`), `paired_live_shadow` 는 anchor=`input_available_at`+attestation 필수, v1 행은 `requested_at`(legacy) 의미 유지.
- **Task3 비교 작업자(W2)**: `ComparisonWorker`(전용 스레드+자체 루프, 큐 8·입력 나이 5초·동시 1쌍·종료 시한 20초, 카운터 offered/accepted/rejected_*/expired/started/finished/incomplete). 재시작 시 큐 미완료 자동 재실행 없음·같은 ID 재전달은 캐시 회수(공급자 호출·예약 0)·다른 명세는 `comparison_pair_manifest_mismatch` 로 거부. 런처는 `COMPARISON_WORKER=1`+`COMPARISON_EXPERIMENT_MANIFEST` 둘 다 있고 manifest `enabled:true` 일 때만 생성(기본 OFF, 미설정 시 변화 없음), 종료 시 LLM 매니저 종료 **전** drain. `scripts/dev/comparison_worker_dryrun.py`(가짜 공급자·임시 원장, rc 0).
- **Task4 장 상태·진입 조건(W3)**: `model_comparison_admission.replay_admission`(스냅샷·`replay_policy_sizing` trace 로 재생 가능한 게이트만 passed/failed, 보유/pending/쿨다운/매수 중지/증권사 한도 등 외부 상태는 unknown → `admissible` None), `classify_market_state`(같은 연결·세대의 H0STCNT0 20/N/0/2 + H0STMKO0 112·VI N·종목상태 중립일 때만 normal_continuous; 결측·빈 값·오래됨·다른 세대·미지 코드·충돌은 unknown/not_normal; 코드 의미는 저장소 가이드 해시 833b…/4c76… 와 KIS 포털 공개 원문으로 확정, `TRHT_YN`(MKO)·`EXCH_CLS_CODE`·51~54/59 등은 미확정). `compare_policy_outcomes` v2: anchor 선택, arm 별 admission·market_state 게이트 통과 시만 계산, `assumptions` 명시(호가 잔량≠체결/VWAP/슬리피지).
- **Task5 R1 실험 명세·일별 보고(W3)**: `config/experiments/R1-bull-reasoning-20261013.json`(**`enabled:false`**, Bull gpt-5-mini minimal/400↔low/400, Bear flash-lite 400/temp 0, 폴백 gpt-5.6-sol→gemini-3.1-pro 100, 1쌍/일·동시 1, 최악 10시도/쌍, 쌍당 예약 상한 $0.4700590(예약 추정식+단가표), 실험 상한 $9.4011800=20거래일×1쌍, 유효 10/15~11/11, 공통 입력 ≤16,384바이트, 선정/제외/중단 규칙, 작업자 키 `execution_policy` 등). `model_comparison_daily_report.build_daily_report`(offered/eligible/sampled/complete/excluded 분모·결측 사유·모델/추론·큐/공급자 지연·arm 별 응답 뒤 가격·수량·원래/대사 비용·조건부 경제성·고유 attempt 1회 집계·`telegram_preview` 문자열만), `scripts/report_model_comparison.py --daily`.
- **Task6 통합(코디네이터)**: 소유권/인터페이스 계획 `docs/superpowers/plans/2026-10-13-live-comparison-implementation-plan.md`, 통합 보정(러너/작업자/dry-run 정책 v2·`policy_enabled=True`, manifest 작업자 키), E2E `tests/test_live_comparison_e2e.py`(훅→작업자→공유 예산→판단 기록→쌍→합성 호가/상태 조인→진입 조건→경제성 게이트→일별 보고, 실험 ceiling 전송 전 차단, unknown 비용→대사→`known_reconciled`·보고, 재시작 무과금), [10월14일 판단 체크리스트](docs/operations/pilot-decision-checklist-2026-10-14.md). 검증 수치는 아래 "검증" 항목.
- **검증**: 통합 head 기준 로컬 전체 `scripts/dev/verify.sh`(UTC, 워크트리): **5885 passed / 2 skipped / 2 xfailed**, rc 0, 문법·비밀정보 검사 통과, 테스트 격리 위반(운영 상태·외부 네트워크) 0. KST(`TZ=Asia/Seoul`) 관련 17파일 532 passed rc 0. 변경 .py 26파일 `py_compile` rc 0, `git diff --check` 통과. dry-run `scripts/dev/comparison_worker_dryrun.py` rc 0. PR CI 결과는 PR 기록을 따른다. PR #189 의 5758 수치는 재사용하지 않았다.
- **개발 라우팅**: 워커 3명 모두 요청 claude-opus-5/high, 세션 metadata 표시 모델 `claude-opus-5-5`, 실제 effort 미노출(미확인). 코디네이터 Claude. 애플리케이션 유료 LLM/증권 API 호출 0, 운영 변경 0(`161b394`·PID 1114252·10/14 08:55 예약·매수 중지·월 $100 집계 불변). 병합·배포·유료 비교 활성화는 사용자의 Codex 독립 리뷰 뒤 별도 결정.
- 정본: [W2 입력·작업자](docs/research/model-comparison-live-input-2026-10-13.md) · [W3 R1 실험·진입 조건·보고](docs/research/model-comparison-experiment-R1-2026-10-13.md) · [W1 복구 절차(러너 문서 갱신)](docs/research/model-comparison-runner-2026-10-13.md) · [인계 원문](docs/superpowers/plans/2026-10-13-live-comparison-claude-handoff.md). 계좌 시작 순자산·입출금·권리 금액 대사와 KODEX200/반도체 제외 벤치마크는 별도 미완 과제.

## 2026-10-13 — 비교 호출 복구·판단 전 사이징·paired worker (운영 미배포)

- 안정 ID와 전체 요청 지문, 응답 선저장/원장 대조 회수로 동일 비교의 재전송을 막는다. 일시 SQLite 잠금에는 같은 응답 저장만 제한적으로 재시도하며 월 정산은 맹목적으로 반복하지 않는다.
- 실제 LLM 직전 현금·예약·기존 배율·위험/오버레이를 기록하고 동일 엔진 사이징 함수를 격리 재생한다. 이후 위험 게이트가 통과했다고 간주하지 않는다.
- 명시 단일 공급자 어댑터·같은 Bull 역할 비교·공통 Bear·별도 예약된 재시도/폴백·완성 결과 회수를 연결했다. 읽기 전용 보고서는 각 응답 뒤 첫 호가/공통 종료 시세를 연결한다. 운영 자동 연결/유료 호출 없음.
- 최종 UTC 전체5758 passed/2 skipped/2 xfailed, KST 관련147 passed, 문법·비밀 검사 통과, 테스트 격리 위반0. 실제 Claude Opus5 독립 리뷰7회에서 응답 저장 잠금·비용 원장 장기 잠금·정산 실패 증거·폴백 공백 처리 등을 반영하고 통합 가능 판정으로 종결했다. CI/병합 상태는 아래 정본을 따른다.
- [PDS·검증·독립 리뷰·복구와 남은 작업](docs/research/model-comparison-runner-2026-10-13.md). 운영161b394/10월14일 예약/매수 중지/기존 월100 유지, 배포하지 않는다.

## 2026-10-13 — LLM 대상 관측·예산 경계·실제 수량 정책 비교(66차 후속, 운영 미배포)

- 새 `runner-llm-window-v1`은 기존 LLM 검증 직전 최초5종목의 호가/장 상태 구독을 비차단 요청한다. 우회 신호는 슬롯을 쓰지 않고 반복 종목은 최초 배정에 연결한다. 기존 signal-window/H1/기술 파일럿은 유지한다. 명시 호가·상태·기타 몫+스캔 메타데이터의 합산 용량과 원장 재생/identity를 검증한다. 이전 40,000행 초안은 폐기한다.
- 비용 계산의 음수·비정수·bool·NaN/Inf를 거부한다. 비교 호출 가드는 명시 주입한 기존 월 원장과 불변 정책으로 KST 일별 공급자 시도 한도→월 예약→단일 전송→정산을 연결한다. 재시도·폴백 포함, 불명 과금/취소 보존, 기존 기준선 불변. 실제 공급자 어댑터/자동 실행은 연결하지 않았다.
- 새 `model_comparison_outcome` 순수 계산기는 선행 사이징 스냅샷·판정별 정책 재생 최종 수량·개별 응답 뒤 가격·고정 공통 종료·명시 거래비용/환율로 조건부 가격 손익 차이를 낸다. reject를 전량 거절로, 판단 후 수량을 중립 수량으로 사용하지 않는다. 누락 행은 null/사유 보존, 입력 참조만으로 원본·체결·수익성을 인증하지 않는다.
- 모델/추론/출력 한도의 단일요인 비교로 C 계약을 정정했다. 계산상 비교 쌍 수와 실제 일 시도 한도를 구분한다. 권리8건 의미/지급 대사·시작NAV/외부 입출금을 과거 조회 확대보다 우선한다.
- [PDS·통합 검증 기록](docs/superpowers/plans/2026-10-13-comparison-evidence-remediation.md). 최종 UTC 전체5640통과/2 skipped/2 known xfailed·문법/비밀검사 rc0, KST 관련181통과, 운영/외부 접근0. 경제성 입력 처리P2 두 건과 관측 쌍 기록·무전송 예산 고아 P1을 재현·수정했다. 관측/예산은 실제 Claude Opus5/high 요청 독립 재리뷰에서 통합 승인. 실제 비교 연결 전 중복 재전송·불명 비용 복구 등 P2는 계획에 명시했다. 최신 CI/병합 상태는 [PR #188](https://github.com/qwq-partners/qwq-ai-trader/pull/188)의 검증 기록을 따른다. 운영 `161b394`·10월14일 예약·기존 수정 설정·매수 중지·월100 기준선 보존. 이번 운영/API/유료 비교 호출 없음.

## 2026-10-13 — 권리조회 수집·동시 관측 초안·모델 비교 비용(66차, PR #186 main `45c4742` 병합·운영 미배포)

- **A. KIS 기간별계좌권리현황(CTRGA011R) 읽기 전용 수집**: `KISBroker.get_period_rights`(공식 샘플 파라미터, 리미터는 `_api_get` 재시도마다), `src/analytics/kis_period_rights.py`(월 창 분할·응답 헤더 `tr_cont` 로 전체 페이지 회수·`complete/empty/partial_max_pages/partial_page_repeat/error/malformed` 엄격 구분(dict 아닌 행·알 수 없는 tr_cont·문자열 아닌 연속조회 키는 malformed)·원본 페이지 전체 보존·권리유형별 Decimal 합 집계, 해석 없음), `scripts/ops/kis_period_rights.py`(장중 거부, **`connect()` 를 쓰지 않는 조회 전용 연결 — 운영 실행 원장을 열지 않고 봇과 같은 토큰 캐시를 읽기만 하며 유효하지 않으면 새 발급 없이 중단**, 출력 디렉터리 본인 소유·0700 검증, 파일 0600, 표준 출력은 상태·행 수). `CTRGA011R` 을 `LEDGER_TR_IDS` 에 추가. 재리뷰 반영: 복구 경로도 캐시 토큰만 읽는 `ReadOnlyTokenProvider`(재발급·approval key 없음), 전송 직전마다 장 시작 여유 재검사(`max(margin, 3×timeout+15s)` — 내부 재시도까지 덮음), **봇 가동 중 장외도 기본 거부·`--allow-bot-running` 은 `--min-interval` ≥2.1초일 때만**(별도 프로세스는 봇 리미터를 공유하지 않음), aborted 창 뒤 남은 창 중단·부분 산출물 보존. 4차 리뷰 P1·P2 반영: `systemctl is-active` 는 **확인된 정지(rc 3·inactive/failed)만** 정지로 믿고 조회 실패·전환 상태는 가동 중 취급, 응답 헤더 `tr_cont` 누락은 `partial_missing_header`(완료 집계 제외·CLI rc 1), `api_calls` 를 응답 페이지 수 `pages_fetched`(전송 전 중단 제외)와 브로커 계측의 실제 HTTP 전송 횟수 `http_attempts`(재시도 포함, `CTRGA011R` 을 계측 allowlist 에 추가, 계측 불가면 None)로 분리. 5차 리뷰 P1 반영: 명시 우회가 없으면 **매 전송 직전 봇 상태를 재검사**해 수집 도중 자동 재시작·예약 기동이 있으면 `aborted:BotStartedStop` 으로 중단하고 확보한 창을 보존한다. 6차 리뷰 P1·P2 반영: 재검사를 `_api_get` 이 **재시도마다** 부르는 `_rate_limit` 뒤에 걸어(`_install_send_guard`) 5xx/타임아웃 재전송 직전에도 장중·봇 상태를 보고(남는 경쟁 창은 systemctl 응답~전송 사이 한 요청), `--allow-bot-running` 의 간격 ≥2.1초 검증은 봇 상태와 무관하게 수행. C 문서에 표의 max 가 조건부 추정이며 실행 상한(실측 토큰·원장 출력 2배 예약 기준)과 다름을 명시. 7차 리뷰 P1 반영: `--min-interval` 을 같은 가드에서 **모든 전송**(내부 5xx/401/타임아웃 재시도 포함)에 적용 — 503 뒤 재시도가 리미터 기본 1.05초가 아니라 지정 간격 뒤에 나간다. 8차 리뷰 P2 반영: 연속조회 키 반복으로 중단한 페이지의 행은 집계에서 제외(`rows_excluded_from_totals`, 원본 보존), CLI 가 저장소 `.env` 를 읽고(`override=False`) `KIS_APPKEY`/`KIS_CANO` 없으면 KIS 호출 전에 중단. 9차 리뷰(병합 가능, P2 2) 반영: 비어 있지 않은 출력 디렉터리는 첫 API 호출 전에 거부, 실조회 기록의 호출 수 표기를 '응답 페이지 22개·HTTP 전송 횟수 미확인'으로 통일. 시험 17건. **실조회 1구간(2025-01-01~2026-10-01) 완료**: 22창 complete 3/empty 19, 8행(권리유형 `03` 7·`04` 1), 응답 페이지 22개(실제 HTTP 전송 횟수는 당시 코드가 계측하지 않아 미확인), 봇 로그 한도 오류 0 — 가동 가드 도입 전 코드로 봇 가동 중 1.2초 간격으로 돌았음을 기록. 2024년 이하는 미실행. 상태·건수는 계좌 기준선 문서 "실조회 기록" 절, 금액은 비공개.
- **B. 판단·호가 동시 관측 준비**: 기존 `runner-signal-window-v1` + `channels.market_state_evidence=true` 가 이미 신호 단계 관측·3채널 배정·같은 세대 수용·용량 검사를 갖춘 것을 확인하고, 10월8일 study 를 복사한 초안(버퍼/큐 40,000·상태 레코드 30,000·저장 상한 2.7GB·창 01:00→01:30→01:50Z)이 실제 `CapturePlan.load` 를 통과함을 확인(미설치). 판독 규칙(판단 0·상태 미수신·구독 지연·재연결·용량 초과·조기 종료)을 사전 고정. [설계](docs/research/concurrent-observation-design-2026-10-13.md).
- **C. 모델 비교 비용 계획**: `src/analytics/model_comparison_budget.py`(공표 요율을 Decimal 로 직접 계산·1e-9 올림, expected(×1.1)와 max(역할별 2회+단일 폴백의 **공급자 체인 전체** 합산) 분리, 상한은 max 기준, 단가 없음은 None), 원장 가용 $99.70·예비 50%·잔여 18일 기준 후보 3안의 비교 상한(max 기준 일 60~99쌍, expected 참고 176~475)과 보고서 계약 `model-comparison-report-v1` 초안. 교차 공급자 리뷰(Codex 러너, 요청 gpt-6-astra/high) 1차 P1 2(CLI 가 실행 원장 개방·토큰 매니저 누락)·P2 7, 재리뷰 P1 2(복구 경로 토큰 재발급·장중 진입 미재검사), 3차 P1 1(장외도 봇 계좌 조회와 충돌)·P2 2(폴백 공급자 체인 비용·내부 재시도 여유), 4차 P1 1(봇 상태 조회 실패 시 허용)·P2 3(헤더 누락 완료 판정·호출 수 불일치·표의 현행 max), 5차 P1 1(수집 도중 봇 기동 시 차단 무효), 6차 P1 1(내부 재시도 미재검사)·P2 2(우회 간격 검증 누락·max 의 실행 상한 근거), 7차 P1 1(내부 재시도의 최소 간격 미적용), 8차 P2 2(반복 페이지 중복 집계·.env 미로딩), 9차 P2 2(출력 디렉터리 재사용·호출 수 표기) 반영 — 9차는 P0/P1 0·병합 가능 판정. 유료 비교 호출·운영 모델 변경 없음. [계획](docs/research/model-comparison-plan-2026-10-13.md). 시험 3건.
- 운영 `161b394`·10월14일 08:55 파일럿 예약·매수 중지·예산 원장(사용 $0.296083, 예약 0) 불변.

## 2026-10-13 — 응답 뒤 호가 수신 시각 보정·판단 기록 정상 종료

- `decision-quote-join-v2`: 실제 `received_at`으로 첫 호가/같은 연결·세대의 직전 상태를 선택하고 관측 복사·거래소 시각을 별도 보존한다. 수신 누락/시간대 없음/시계 역전·동률은 평가 불가다. 수신 및 복사 지연 한도도 검사한다. 과거 복사 시각으로 응답 전 호가나 이후 상태를 평가에 섞지 않는다.
- `DecisionRecorder` 종료 경계·지연 제출 거절·유한 drain, runner의 LLM 정리 뒤 최대5초 저장 대기를 연결했다. 실제 저장 실패/상한/시간 초과는 성공으로 표시하지 않는다. 기록기 미사용 시 새 인스턴스를 만들지 않고 이벤트 루프·default executor를 막지 않는다.
- KIS 공식 계좌 권리 TR `CTRGA011R` 발견을 문서화했다. 실제 계좌 기간 조회·세전/세후 금액 및 보존기간 검증은 미완료이며, 일반 입출금/과거 시작 NAV와 구분한다.
- 최종 UTC verify5443 passed/2 skipped/2 known xfailed, 문법·비밀 검사 rc0·운영/외부 API 접근0. 일반 독립 리뷰와 실제 Claude Opus5/xhigh 요청의 중요 변경 종결 APPROVE, SIGTERM/SIGINT 종료 중 재요청 검사 포함.
- [PDS·검증·다음 실측/우선순위](docs/research/decision-quote-receipt-time-2026-10-13.md). PR #183/184는 main7037717에 병합된 상태로 정정한다. 운영161b394·10월14일 고정 기술 파일럿·매수 중지·월100 기존 원장 보존. 이후 새 판단/호가 동시 관측이 필요하며 이번 운영 배포 없음.

## 2026-10-13 — 판단 기록 ↔ 관측 원장 조인 도구(65차, PR 대기·운영 미배포)

- `src/analytics/decision_quote_join.py` + `scripts/report_decision_quotes.py`: `llm-decision-v1` 의 `decision_available_at` 이후 같은 종목 **첫 `ws_quote`**(지연·ask·수량·bid·거래소 시각)와 그 시점 이전 마지막 `market_state`(status·verdict·장 구분·거래정지·VI 코드) 를 붙여 판단별 행과 요약을 낸다. ask≤0/수량≤0/지연 초과(기본 60초)/장 상태 없음·raw 아님/판단 뒤 호가 없음을 `reasons` 로 남기고 `evaluable` 은 자료 충족일 뿐 체결 가능성·순수익 판정이 아니다. 장 상태 어휘는 해석하지 않고 보고한다.
- 원장 시각 계약: tz 없는 `observed_at` 은 UTC naive 로 읽고 현재 시각으로 대체하지 않는다. `--study-sha256` 을 주면 기존 strict 리더로 해시 체인을 검증하고 `complete`·`incomplete_reasons`·`dropped_records` 를 보고서 `ledger` 에 보존하며, **미검증(`ledger_unverified`)·미완전(`ledger_incomplete`) 원장에서는 어떤 행도 evaluable 로 세지 않는다**. 장 상태는 호가와 같은 `connection_id`·`generation` 의 기록만 채널(tr_id)별 최신 1건씩 보존한다(체결 채널 H0STCNT0 과 장운영 채널 H0STMKO0 의 필드를 합치지 않음; VI 채널이 없으면 `market_state_vi_channel_missing`, 나이 초과는 `market_state_stale:<tr>`, 채널별 필수 필드(정지·VI·장운영 코드)가 결측/빈 문자열이면 `market_state_fields_missing:<tr>:<fields>` — `"0"` 은 유효값으로 보존). 시각이 손상된 원장 레코드는 조용히 버리지 않고 그 종목의 판단을 `ledger_record_time_invalid` 로 평가 불가 처리하며 요약에 종목별 건수를 싣는다. 시간 한도 인자는 유한한 0 이상 값만 받는다(NaN·음수 거부). 교차 공급자 리뷰(Codex 러너, 요청 gpt-6-astra/high) 1차 P1 1·P2 3, 재리뷰 P1 1·P2 2, 3차 P2 2(읽기 한도 누적 검사·부분 기록 거부, 빈/형식 오류 SHA 는 미지정이 아닌 오류) 반영. 네트워크·운영 상태 접근 없음, 입력 불변.
- 시험 10건(첫 호가 선택·UTC 해석·미검증/미완전 원장·사유·실제 `parse_market_state` 출력으로 두 채널 교차 수신·재연결 전 상태 배제·빈 필드 vs "0"·손상 시각·NaN/음수 한도·누적 읽기 한도·CLI SHA/NaN 거부·로더/요약). 10월8일 실제 원장에 합성 판단 1건(005490, 10:25:23.3 가정)으로 스모크 실행: 0.578초 뒤 첫 ask 313,000원·813주를 찾았고 그 원장에는 `market_state` 레코드가 없어 `market_state_unknown`(실제 판단 기록은 64차 배포 뒤, 장 상태는 73차 관측부터).
- 운영 `161b394`·10월14일 관측 예약·매수 중지 불변.

## 2026-10-13 — LLM 판단 재생 기록·계좌 기준선 결측 확정(64차, PR 대기·운영 미배포)

- **B. 판단 기록(`llm-decision-v1`)**: `src/analytics/llm_decision_record.py` 신설. `cross_validator.llm_second_check` 가 `signal_id` 를 받아 공통 입력 원문·역할 프롬프트 지문·Bull/Bear/단일 폴백 시도별(요청/실제 모델·시각·지연·토큰·추정 비용·예산 모드·**예약 토큰**·결과 분류)·판단 결과·`decision_available_at` 을 월별 JSONL 에 append 하고, 엔진이 `event.metadata.llm_decision`(decision_id·record_status) 을 `signal_events` 에 남긴다. `LLMResponse.budget_reservation_token` 추가(정산 시 기록). 기록은 유한 큐+스레드로 판단을 지연시키지 않고, 시도 기록 생성 예외도 판정을 바꾸지 않는다(`record_error` 행). `record_status` 는 큐 수락 결과이며 저장 결과는 `status_of`·월 파일·`/api/health.llm_decision_record` 로 확인한다. `LLMManager` 가 한 호출의 실제 공급자 시도(재시도·폴백)마다 trail 을 쌓아 응답에 붙여 비용·예약 토큰 누락이 없고, Bull/Bear 는 역할별 완료 시각으로 부분 타임아웃을 구분한다. 비용은 Decimal 문자열, 결측은 None. 기본 기록기는 옵트인, 운영 런처가 켠다(`LLM_DECISION_RECORD=0` 끔). 모델·추론·프롬프트·판정·예산 정책·fail-open 불변. 응답 뒤 첫 호가는 관측 원장과 오프라인 조인(별도 소켓 없음). [설계·흐름·한계](docs/research/llm-decision-record-2026-10-13.md), 시험 27건. 교차 공급자 리뷰(Codex, `scripts/dev/codex_review.sh`, 요청 gpt-6-astra/high) 1차 P1 2·P2 3, 재리뷰 P1 1·P2 3, 3차 P1 1·P2 2, 4차 P2 3(미확인 사용량 토큰 None·취소 응답 메타를 timeout 행에 보존·`or` 패턴 제거) 반영(취소·예외에서도 trail·예약 토큰 보존 — `wait_for` 가 취소를 TimeoutError 로 바꾸므로 폴백 호출도 슬롯에 보존, 직렬화 예외 집계·`ensure_ascii`, 단일 폴백 일반 예외 기록, 공통 입력 구성 시각 `collected_at` 분리, 잘못된 시각은 write_error, `or` 기본값 제거). 시험 27건.
- **A. 계좌 기준선**: 44차 비공개 KIS 조회(2025-01-01~2026-10-01, 46회·주문 2,651·체결 2,540, 금액/비용 대사 exact)와 2026-10-02 잔고로 확보/결측을 분리했다. 확보: 증권사 보고 실현손익(비용 포함)·비용·회전·끝 순자산·추정 청산 29건의 경제적 왕복 29/29(식별 인증 아님). 결측: 시작 순자산·외부 입출금·배당/이자·기타 운영비·현재 엔진 귀속 → 원화 순손익·TWR null 보존, CLI 미실행(null 을 0 으로 채우지 않음). 새 KIS 호출 0건. [상태 문서](docs/operations/account-baseline-status-2026-10-13.md), 금액은 `qwq-private` 비공개 JSON.
- 운영 `161b394`·10월14일 관측 예약·매수 중지·예산 원장 불변.

## 2026-10-13 — 73차 한 종목 기술 파일럿과 잔여 작업

- 07:32:58 PR #181/`161b394a` 운영 배포 후07:34 예약 확인. 로컬/CI/운영5373·독립 실제 Opus5 승인, PID1114252/NRestarts0·오류/pending0·기존 예산 활성화/사용액 보존.10월14일08:55 단발 활성화·09:00~09:05 기술 관측 예약 완료, 실수집/새20일/순수익은 미완료. 소비된 옛 drop-in은4개 자료 백업 뒤 정리, 나머지 보호13경로 동일.

- [PDS·코드/프로세스 흐름·우선순위](docs/research/market-state-pilot-2026-10-13.md). 경제성 계약과 분리한 기술 버퍼·정적 lease·실효 구독 여유·준비/ACK/수신 구분을 연결한다. 용량 부족은 관측만 불완전 봉인하고 일반 봇을 유지한다.
- 10월14일08:55 단발 준비/09:00~09:05 고정 기술 구간의 설치·활성화 가드를 추가한다. 실제 설치/예약/배포와 검증 수치는 정본 확정 기록을 따른다. 매수 중지/보유 관리/모델/월100 원장은 유지하며 계좌 순수익·판단 재생/모델 비교·H1 실측이 남아 있다.

## 2026-10-13 — 72차 KIS 장 상태 원천 수집

- 02:32 운영 배포 완료: PR #179/`1fa4064c`·PID1087407·NRestarts0·오류/pending0·복구ready·보호14경로 동일. 로컬/CI/운영5224통과, 독립 실제 Opus5 기본OFF 통합·배포 승인. 기존 월100 활성화/사용액과 매수 중지를 보존했으며 실측 파일럿/20일은 미설치·미예약이다.

- [PDS·규격·검증·다음 파일럿](docs/research/kis-market-state-capture-2026-10-13.md). 명시 관측의 후보별 호가/체결/장운영3채널·단일 연결·정확47/11필드·연결 세대/수신 순서를 유한 원장에 보존한다.
- 상태 전용 PRICE는 엔진 가격/REST 커버리지에서 제외. 미지원·기록 실패·연결/종료 경계는 미확인이다. 정상 연속매매 판정·실제 파일럿/20일 시작·모델/예산 변경 없음.
- 상태 기록 몫·메모리/큐/파일 예산 검증과 가격 본문 결손 표시를 보완했다. 최종 로컬5224·관련 KST283통과. 독립 재리뷰/CI/배포 결과는 정본 확정 기록을 따른다.

## 2026-10-13 — 71차 진입 LLM 공통 사실 입력

- 00:35 운영 배포 완료: PR #177/`6be9abe9`·PID1062506·NRestarts0·새 프로세스 오류/pending0·recovery ready·보호14경로 보존. 최종 로컬/CI/운영5182통과, 독립 실제 Claude Opus5 종결 승인. 월 예산 기존 활성화/사용액·매수 중지 유지.
- [PDS·검증·남은 구현](docs/research/entry-llm-common-input-2026-10-13.md). 결측/0 수급을 음수로 표시하던 오류와 atr_pct 누락을 수정하고, 종목 노트/패널 결합 국면까지 Bull·Bear·단일 폴백의 공통 JSON으로 전달한다.
- 원천 시각 null·미측정/잘못된 값/0 구분. 추가 API 호출/모델·예산·판정 파서 변경 없음. 입력 내용 변화에 따른 실제 응답 차이·수익성은 미검증.
- 장 상태 수집 경로/단일 연결의 무주문 기술 관측과 원천 시각·판단ID·호가 연계가 남았으며 새20일은 미예약이다.

## 2026-10-12 — 70차 월 예산 자동 절약·알림

- 23:45 운영 배포 완료: PR #175/`e096e705`·PID1044971·NRestarts0·새 프로세스 오류/pending0·보호13경로/매수 중지 보존. 로컬/CI/운영5164 passed, 독립 실제 Claude Opus5 최종 승인. 원래 월 예산 활성화/사용액 보존·추정USD0.018703·불명0·normal·알림 대기0 확인.
- [정본·PDS·최종 검증 및 배포](docs/research/monthly-budget-economy-2026-10-12.md):80% 요약 저비용 전환,95% 필수 호출만,100% 유료 중지. 텔레그램 영속 대기열/재시도와 KST 월초 복귀, 미확인 비용 이월 차단. 기존 월100 원장/활성화 보존.
- 진입·보유 판단 모델은 유지하고 작업/정책/모델 귀속 기록. 예산 미검증과 부분 검증을 구별하고 장중 가짜3YES 로그를 방지한다. 기존 매매·매수 중지 정책 유지.

## 2026-10-12 — 69차 월 API 예산·호가 장 상태 원천

- 22:35 운영 배포 완료: PR #173/`27635c5`·PID1018308·오류/pending0·보호13경로/매수 중지 보존. 로컬·CI·운영 각5107 passed, 실제 Claude Opus5 독립 최종 승인. 월100은22:35:38 baseline0부터 시작했고 첫1회 추정USD0.0022865 정산·불명0을 확인했다.

- 사용자 월USD100/이번 활성화 이전 사용액 제외 지시: KST 달력월 영속 원장, 호출 전 원자적 예약·응답 정산, 재시작/미확인 비용/손상 경계. 기존 일USD5도 유지.
- LLM 설정 오류의 무예산 기본값 폴백 제거·종료 정리 연결·원장 미연결 Perplexity/Manus 유료 호출 보류. 근거/활성화/상태 지문에 결합된 명시 대사 도구와 원자적 감사 이력을 추가.
- KRX H0STASP0 정확63필드의 장 구분 코드/규격 해시를 원장까지 보존. NXT/다른 길이 미확인, 정상 연속매매 추론 없음.
- [PDS·검증·배포·남은 순서](docs/research/monthly-budget-and-market-evidence-2026-10-12.md). 매수 중지 유지, 새 관측/실수익 검증은 별도.


## 2026-10-12 — LLM 호출·비용·전략 목표 정비와 일별 개선 순서(68차)

- 공용 `llm.py`: GPT-6 추론 옵션/Gemini thinkingLevel 전달과 지원 조합 검증, 요청/서버 모델·추론 토큰·종료 사유·단조 시계 지연 기록. Gemini 과금 출력은 visible+thought이며 OpenAI 추론은 중복 합산하지 않는다.
- `llm_pricing.py`: 공개 표준 요율/장문·한시 가격/미상 단가를 구분한다. `daily_budget`0을 보존하고 잘못된 설정은 거절한다. 빈 응답·재시도·fallback·shadow·전송 후 취소를 시도별 집계한다. 명확한 생성 전4xx거절은 비과금 추정으로 분리하며 청구0을 단정하지 않는다. 비용 불명이면 후속 요청을 보류하는 프로세스 내 사후 제한이다.
- `LLMStrategist`: 거래 수익률을 계좌 일수익으로 바꾸던 산식과 일1%/거래 횟수 할당량을 제거한다. 계좌 성과는 자료 부족으로 미측정이며 LLM 실패의 임의 손절 축소/진입 기준 상향 제안은 기권으로 교체한다. 응답 스키마와 기존 하위 검증기는 유지한다.
- `ResearchTeam`: OpenAI전용 옵션을 Gemini에 넘기던 호출을 공급자별로 분리하고 원장 params도 맞췄다. 강화된 검증으로 Bear가 조용히 실패하는 반례를 실제 transport/가짜HTTP로 고정했으며 토론 프롬프트/모델/판정 정책은 유지한다.
- 새 metadata-only audit는 명시 audit_dir 주입 시만 활성화한다. 기존 모델/라우팅·운영 설정·매수 중지·관측 예약을 변경하지 않았다. 신규 모델 실측/운영 배포/순수익 입증은 별도다.
- 최종 관련UTC/KST 각205·전체4999 passed/2 skipped/2 known xfailed, 문법·비밀정보·격리 확인. 실제 Claude Opus5 독립 재리뷰와 마지막 연결 실패/비용 소계 delta 리뷰 모두 승인했다.
- 후속 P1 준비: KIS 공개 문서 원문에서 체결/호가/장운영 코드값 설명을 확보·지문 보존했다. 삭제된 호가 열과 설명 미완성 코드를 정상 상태로 해석하지 않으며 초기 상태/연결 공백·실측 검증은 남긴다.
- [PDS·검증·API 비용·다음 우선순위](docs/research/llm-and-observation-priorities-2026-10-12.md) · [설계](docs/superpowers/specs/2026-10-12-live-learning-readiness-design.md) · [계획](docs/superpowers/plans/2026-10-12-llm-readiness.md). 매일 오류/자료 품질을 개선하고 경제성 변경은 단일 버전 코호트로 검증한다. 기존 H1의20일/최소 표본 규칙을 대기 의무나 자동 승격으로 해석하지 않는다.

## 2026-10-12 — H1 관측 입력 준비와 수집 전 공백 확인(67차)

- 동일 template과 명시20일 달력에서 study/manifest/once60파일의 바이트·SHA·제안 프로토콜·날짜 색인을 만드는 오프라인 준비 도구를 추가했다. H1 고정 프로필과 정책 동일성을 확인하며 실제 설치·예약·재시작 기능은 없다.
- 전체4878 passed/2 skipped/2 known xfailed, 새 시험 UTC/KST 각각38·기존 H1 관련40·독립 종결 리뷰 승인. 실제 준비60파일/CapturePlan20개와 빈20일 평가를 검증했다.
- 후보10/13~11/9는 사전등록/예약이 아니다. 공개 KRX 비용 가정과 기존 비공개 계좌 비용 대사의 범위를 구분하고, 실제 계좌 적용·거래소 예외 일정·실효 설정/채널을 미확인으로 보존한다.
- 현재 호가 수집/사후 VI·거래정지 조회만으로 임의 시점의 연속매매 상태를 입증할 수 없음을 확인했다.20일 수집에 앞서 동시점 장 상태 보존과 실제 entry/+900초 한 쌍의 평가 가능성 검증을 우선한다. 옛10/8 설치기는20일 자동 전환을 지원하지 않는다.
- [PDS·소스 근거·검증·다음 순서](docs/research/h1-observation-preparation-2026-10-12.md) · [계획](docs/superpowers/plans/2026-10-12-h1-observation-inputs.md). 운영 체크아웃32f52dd·설정 지문 확인, 이번 운영 배포/재시작/새 관측 예약 없음.

## 2026-10-12 — H1 여러 날짜·동시 자본 비교(66차, 오프라인)

- `h1_multiday_evaluation.py`와 CLI: 고정20일/동일 정책·RR1.5/각0·10·30bps, 원본 study·원장·세션 검토를 다시 검증하고 최초5개 주문 준비를 연결한다. 모든 스캔 원천 상태·전체 관측 경계·무주문/누락 분모를 검사하며 하루씩 읽는다.
- `h1_capital_replay.py`: 최초 검증된 내부 자본을 A/B 공통 시작값으로 쓰고, 준비 시 예약1.015·첫 호가 진입/현금·900초 종료를 시간/원장 순서로 계산한다. 중복 현금 사용/임의 충전/뒤쪽 종료의 선사용을 막고 미판정 원인을 보존한다.
- 관련 회귀·독립 리뷰와 최종 증거는 [66차 PDS](docs/research/h1-multiday-capital-2026-10-12.md). 기존 하루1스캔 프로토콜·운영 엔진·매수 중지 불변, 새 study/예약·운영 배포 없음.

## 2026-10-11 — H1 주문 준비 호가 배정·23:32 운영 배포 완료(65차)

- PR #168 병합32f52dd를23:32:04 KST 운영 배포했다. PID889750·자동재시작0·pending0·복구ready·새 PID 오류0·보호14경로 보존, 롤백 없음. 로컬/CI/운영 최종4774검사와 독립 종결 리뷰를 통과했다. 이번 후속은 배포 사실/검증/다음 우선순위 문서이며 코드 변경 없음.
- `runner-order-ready-window-v1`/`quote_admission=order_ready` 추가. 기존 signal_created v1은 유지하고 기록된 live_screening/gap BUY 양의 정수 수량·최초5개 identity를 비동기로 배정한다. 같은 신호/주문 중복·접수 마감·범위 밖/수량 불가·한도 초과를 원장에 남긴다.
- 같은 종목의 다른 신호는 별도 lease와 signal_id/order_id를 보존한다. 물리 BOOK은 공유하며 채널 상한41/운영 여유10을 유지한다. 잠금 대기 중 종료된 작업이 lease를 되살리지 못한다.
- 대상 선정은 별도 `order_ready_admission` 행으로 남겨 실제 구독/ACK 기록과 구별한다. 종료 전 미완료 요청·조기 만료는 불완전으로 봉인하며, 기존 가격 비교 연결기까지 새 행을 검증한다.
- 새 버전의 strict 판독은 순서·identity·반개구간 시각·배정 사유를 재계산한다. 종료 시각과 같은 레코드도 새 모드에서는 거절한다. 기존 engine 주문 훅과 사이징·청산·매수 중지 정책 변경 없음.
- [계획](docs/superpowers/plans/2026-10-11-h1-order-ready-observation.md) · [검증·배포 정본](docs/research/next-observation-design-2026-10-11.md#65차--주문-준비-호가-배정과-운영-배포). 날짜별 새 수집 활성화와 여러 날짜/자본/벤치마크 평가는 별도다.

## 2026-10-11 — 귀속 전환의 불명 처리와 H1 계약(64차, 운영 미배포)

- 최신 PR #166을 검토해 진입 시각의 두 한계(naive KST DB 복원을 호스트 로컬로 오해, 기존 보유의 시각을 부분 체결에서 보충)를 확인했다. 시각 없음도 기존 보유의 증거가 아니다.
- 종목별 시작/현재 manual 여부가 다르면 진단 귀속을 None으로 반환한다. 실제 생성 identity 없이 재매수/태그 변경을 단정하지 않는다. 기준선 timestamp는 감사/호환용으로 보존하며 판정에는 쓰지 않는다. 태그 불변·사라진 manual·새 종목의 산술, 전체 일일 손실 게이트·사이징·주문·청산·실현손익 정책은 유지한다.
- 기존 태그 전환 기대를 미측정 계약에 맞추고 시각 없음4경계·태그 불변2·부분 체결 시각 보충·위험 게이트 유지8사례를 추가했다. 독립 리뷰 후 비manual 전략 변경2·복수 종목 중 불명 소유1사례도 고정했다. 전환7사례 RED 후 관련32 passed, 시간대별·전체 검증과 독립 리뷰는 정본에 기록한다.
- [H1 계약](docs/research/h1-entry-price-contract-2026-10-11.md): live_screening/gap의 첫 호가에서 즉시 진입/손익비1.5 필터 비교를 고정했다.900초 호가 대리치를 실제 청산/계좌 수익과 분리하고, 적격 order_ready 최초5개 배정의 다음 구현 수용 조건을 정했다. 기존 209개 합성 회귀를 확인했으며 수집 버전/여러 스캔·날짜/벤치마크 통합은 아직 미구현이다.
- [PDS·리뷰·검증](docs/research/next-observation-design-2026-10-11.md#64차--후속-귀속-검증과-h1-계약). 운영 배포/재시작·위험 설정·새 예약 변경 없음.

## 2026-10-11 — 전략 귀속 손익의 동일 종목 전환 결함 수정(63차, PR #166·운영 미배포)

- 62차(Codex 인계 재검토)가 재현한 결함: 시작 manual 종목을 당일 매도한 뒤 봇이 같은 종목을 전략으로 재매수하면 사라진 manual 기준선 몫(+100만)이 전략 귀속으로 표시됐고, 반대 방향도 대칭으로 틀렸다(코디네이터 재현: 전략 귀속 +1,000,000 / +500,000, 기대 0).
- `Portfolio.manual_daily_unrealized_delta` 규칙을 "기준선 시각(`daily_start_marked_at`, KST aware, 파일에 추가 저장)에 존재한 종목은 시작 태그, 기준선 이후 생긴 포지션(`entry_time` > 기준선 시각)은 현재 태그" 로 바꿨다. 재매수 두 방향은 62차 최소 수정안과 같은 값, 재생성 없는 태그 전환은 시작 태그 유지(대안 '전환일 미측정' 은 사용자 선택), 기준선 시각이 없는 옛 파일에서 태그가 바뀐 종목은 미측정(None). 교차 리뷰 1차 P2 2건(당일 진입 뒤 백필을 재생성으로 오인·시간대 미정규화)을 이 규칙으로 해소. 게이트·총합 기준선 불변, 저장 형식은 키 1개 추가(옛 파일 호환).
- 시험 7건 추가(재매수 2방향·태그 전환·당일 진입 뒤 백필·UTC aware 비교·옛 파일 미측정·저장/복원). 61차 문서의 "첫 6스캔" 은 62차 정정대로 창 안 첫 4스캔 9건·5번째 스캔 신호·이후 11건이 맞다(합계 20 동일).

## 2026-10-11 — 인계 재검토·다음 관측과 판독 설계(62차, 문서만)

- 10월8일 원본을 재집계해 첫 신호 이전4스캔 cooldown9건·이후11건을 확인했다. 후속 조건 미도달 때문에 추가 신호20건·LLM7회·효과0 단정을 철회하고 현행 유지 이유를 효과 미확정으로 정정했다.
- 같은 종목 manual↔전략 소유 전환 시 귀속 표시가 문서 정의와 달라지는 합성 반례를 재현했다. 최소 계산 수정안과 manual 실현손익/lot 이력의 한계를 기록했으며 이번에는 소스를 바꾸지 않았다. 실제 손실 제한은 전체 포트폴리오 기준 그대로다.
- 비신호 후보의 자본 판정을 동일 시각/예약금 정책에 한정했다. 09:00~10:05 접수·10:21 종료 제안과 초기 상태·lease/용량 제약, 다음 판독 표5개, 사용자 선택 전 가설 후보/판정 기준을 작성했다.
- UTC 전체4705 passed/2 skipped/2 known xfailed, 관련 UTC/KST 각각25 passed, 문법/비밀정보 검사·격리0. 독립 문서 리뷰 승인(기존 소스 P2 해소 승인은 아님).
- [정본·검증·우선순위](docs/research/next-observation-design-2026-10-11.md). 새 관측 설치/예약·운영 배포/재시작·설정 변경은 없다.

## 2026-10-11 — 거절 뒤 재검토 정책 비교·결정(61차, 문서만)

- 10월8일 봉인 원장 `entry_gate_trace` 와 서비스 로그로 단일 변경을 비교했다. 쿨다운 차단 20건은 전부 거절 신호 3종목(161390·005490·093370)의 재시도였고, 첫 차단 10:04 는 **09:53 창 밖 신호·거절**이 만든 30분 쿨다운이다. `daily_count` 차단은 0건.
- **62차 정정:** 관측 경로의 daily_count 실패는0건이나 쿨다운 뒤의 조건은 미도달이다. A/B 변경의 전체 효과를 계산할 수 없으므로 신호+20·LLM 약7회·order_ready 증가0 단정을 철회했다. 코드 변경 보류는 유지하며, 선행 신호 연결·사유 해소·후속 조건 증거를 모아 재검토한다.
- [비교·결정 문서](docs/research/rejection-retry-policy-2026-10-11.md). 코드·설정·운영(`83be6ac`) 변경 없음.

## 2026-10-10 — 수량 계산 단계 추적·신호 뒤 거절 기록(60차, PR #162·10월11일 01:01 KST 배포)

- 58차 다음 순서 2번(실제 매수 가능 후보 판별)의 기록 단계. 10월8일 005490 은 위험 사이징 2,910,664원이 "배율 축소로 최소 금액 미달 142,499원" 이 됐는데 어느 배율이 얼마를 깎았는지 로그에 없었고, 수량 0 거절은 `signal_events` 에 남지 않아 수동 로그 대조가 필요했다.
- `RiskManager._calculate_position_size` 가 단계별 값(풀·가용현금·위험 사이징·전략 예산·일일 손실 반감·전략 배율·캘린더·변동성·팀·예산 재클램프·최소금액 클램프·정수 수량·시장가 증거금·3주 보정·위험 상한)과 중단 사유(`stop`)를 `event.metadata["size_trace"]` 에 남긴다(측정 전용, 계산 결과 불변). 재현 시험(로그값 142,499원과 일치): gap 운영 예산 5%(808,518원, evolved_overrides) → -27.6% 반감 ×0.5 → `position_multiplier`(ATR 배율 ≈0.935 × LLM soft-reject 0.5) → 변동성 타게팅 ×0.754(10월8일 캐시 33.16%) = 142,499원 → 20만 클램프 뒤 1주 31.3만 미달·3주 보정(94만)도 예산 초과 → `quantity_below_one`.
- 수량 0 경로가 `signal_events` 에 `blocked/G3_size/size_zero:<사유>` 로 기록되고, G3 리스크 거절(외부 검증자·엔진 `can_open_position` 두 분기) 행에도 `size_trace`·요청 수량이 붙는다. `passed` 를 포함한 모든 BUY 행 메타에 `size_trace`·`signal_id`(관측 원장 조인 키)가 들어가고, 거절 행에는 쿨다운 소진 사실(`engine_cooldown_consumed`·`screening_cooldown_consumed`·`daily_entry_count_consumed`)을 적는다. 관측 원장(봉인 계약)은 바꾸지 않는다.
- **쿨다운·횟수 의미 확정(동작 변경 없음):** live_screening·intraday_quality·sector_surge 는 큐 삽입 직후 공유 스크리너 30분 쿨다운을 소진하고 live_screening 은 종목당 일일 진입 횟수(기본 2, 약세 1)도 소진한다 — "신호 시도" 이지 주문 성공이 아니다. 엔진 30초 쿨다운은 수량 0 과 pending 생성에서만 소진되고 G3 리스크 거절에서는 소진되지 않는다. 거절 뒤 재검토 허용은 중복 억제와 함께 별도 단일 변경으로 비교한다.
- **매수 가능 분모(62차 정정):** `available`은 비코어에 코어 예약금을 더 차감하므로 계좌 공통값이 아니다. 같은 스캔이라도 후보 가격/자본 시각과 예약금 정책이 같다는 증거가 있어야1주 불가를 확정할 수 있다. 증거가 없으면 참조 상태 조건부/미판정이며, 상한 이하는 매수 가능의 증명이 아니다. 상세는 risk-and-exit 정본을 따른다.
- `gate_performance` 의 용량 게이트 목록에 `G3_size` 추가 — 수량 0 은 자본·정수 수량 제약이라 '게이트 완화 검토' 판정 대상이 아니다(`|wiki` 접미 포함, 회귀 시험 추가). G3_risk 는 그대로 판정한다.
- 시험 `tests/test_size_trace_rejection_log.py` 7건 + 게이트 판정 회귀 1건. 교차 공급자 리뷰(Codex, 요청 gpt-6-astra/xhigh) 1차 P2 5건(엔진 G3 분기 메타 누락·passed 행 trace 미저장·출처별 쿨다운 오기록·분모 식 과장·원인 추정 표기), 재리뷰 P2 2건(다른 후보의 전략 예산 적용·G3_size 가 완화 권고 대상에 포함) 반영. 재리뷰는 trace 제외 AST 가 기준과 동일함을 확인.
- 10월11일 01:01:24 KST 사용자 승인으로 main `83be6ac`를 `local_deploy.sh`로 배포(운영 verify 4705 passed/2 skipped/2 xfailed, 롤백 없음). PID 787781/NRestarts 0, 기준자본 확정, 새 PID ERROR 0, pending `[]`, 실행 원장 ready, `evolved_overrides`·`KILL_SWITCH_KR` 보존.

## 2026-10-10 — 전략 귀속 일일 손익 측정(59차, PR #160·21:57 KST 배포)

- 10월8일 신호 3건 중 2건이 일일 손실 한도(-27.6%)에 막힌 원인은 사용자 수동 보유 087010 의 당일 -24.7% 출발이었고 봇 전략 포지션은 0건이었다. 58차 다음 순서 1번(계좌 위험과 전략 성과 분리)의 측정 단계다.
- `Portfolio` 에 종목별 당일 시작 미실현 기준선(`daily_start_unrealized_by_symbol`)과 `mark_daily_start()` 를 추가하고, `strategy=manual` 보유의 당일 미실현 변동을 뺀 `strategy_effective_daily_pnl` 을 측정 전용으로 둔다. 기준선을 세팅·백필하던 4곳(reset·재시작 복원·DB 백필·장중 재시작)이 같은 메서드를 쓰고 `engine_daily_stats.json` 에 종목별 기준선을 함께 저장한다. 종목별 기준선은 `None`(미확보)과 `{}`(보유 없이 시작)를 구분하고, 시작 시 manual 종목 집합도 저장해 당일 사용자가 수동 매도한 종목의 기준선을 귀속에 남긴다. 옛 파일(총합 기준선만)로 복원되면 값은 `None`(미측정)이며 0 으로 대체하지 않는다. 귀속 필드 복원은 핵심 복원(실현손익·총합 기준선·복원 완료 플래그)과 분리돼 파손 시 미측정으로만 떨어진다.
- **일일 손실 게이트 판정은 계좌 전체 기준 그대로다(한도 완화·청산 예외 변경 없음).** 거부 사유에 `전략 귀속 ±x.x%` 또는 `전략 귀속 미측정` 을 병기해 신호 원장 `block_reason` 에 남고, 16:00 자산 스냅샷에 `strategy_effective_daily_pnl` 필드가 추가된다(옛 스냅샷 호환). manual 보유의 당일 실현 손익은 분리하지 않는다(봇이 청산하지 않는 보유).
- 시험 `tests/test_strategy_attributed_daily_pnl.py` 14건(귀속 계산·manual 없음·옛 기준선 미측정·총합 0 옛 기준선·미확보+manual 소멸·당일 수동 매도·당일 신규 manual·게이트 불변+사유 병기·저장/복원 왕복·미확보 미기록·귀속 필드 파손 시 핵심 복원 보존·manual 집합 파손 시 미확보·옛 파일 복원). 교차 공급자 리뷰(Codex, 요청 gpt-6-astra/xhigh) 1차 P1 1·P2 3, 재리뷰 P2 2 반영(재리뷰는 게이트 판정 9,720 조합 동일 확인). 배포 뒤 첫 재시작은 옛 JSON 을 복원하므로 다음 `reset_daily` 전까지 '미측정' 으로 표시된다.
- 21:57:11 KST 사용자 승인으로 main `0907faa`를 `local_deploy.sh`로 배포(운영 verify 4697 passed/2 skipped/2 xfailed, 롤백 없음). PID 752297/NRestarts 0, 기준자본 확정 로그, 새 PID ERROR 0, pending `[]`, 실행 원장 ready, `evolved_overrides` 미커밋 수정·`KILL_SWITCH_KR` 보존. 옛 통계 파일 복원이라 다음 초기화까지 `전략 귀속 미측정`. 소비된 10월8일 once drop-in은 창 경과로 일반 기동(`claim_once_manifest` None) 확인.
- 다음: 이 측정으로 "보유 손실이 신규 전략을 막은 날" 수를 세고, 게이트 분모·귀속 정책 변경은 사용자 결정으로만 한다. 58차 2번(실제 매수 가능 후보 판별)은 미착수.

## 2026-10-10 — 10월8일 관측 판독·오프라인 분석 시각 분리(58차)

- 08:55 활성화/11:10 봉인·누락0·9스캔279후보 발생/40종목·KIS호가22,177·신호3·order_ready0을 확인했다. 신호 이후 수동로그 대조는 손실제한2/정수수량0 종료1이며 신규신호와 기존집중보유의 영향을 구분했다.
- 정상 종료 후 봉인을 경제성 cutoff와 비교하던 오류를 `analysis_as_of`로 분리했다. prepare/bundle/exit/window 경로와 CLI에 전달하며 원래 study·경제성시각을 보존하고 window 종료 이후레코드는 거부한다. 인자 미지정은기존검증을 유지한다.
- 실제 bundle은279 unknown(신호없음276/주문준비없음3),비교쌍0·순손익차null이다. 미리 정한 수량/자본이 없으므로 호가만으로 수익을 만들지 않는다. 원본·계좌정보는Git밖에보존하고익명집계만기록했다.
- 통합 전체4683 passed/2 skipped/2 known xfailed·문법/비밀정보 검사·격리0,독립322검사/P0·P1·P2 없음.
- [전체 PDS·검증·다음 최적화 순서](docs/research/current-engine-signal-result-2026-10-10.md), [수정 계획](docs/superpowers/plans/2026-10-10-observation-audit-clock.md). 운영1d45704/PID621030·설정·매수중지를 유지하며 이번 배포·재시작·새예약은없다.

## 2026-10-07 — 신호 관측 용량·배포·예약 완료(57차)

- base11.6만/stress23.2만 호가 누락0·strict readback 완전, buffer 초과는30만 행 보존/2,413누락·불완전 봉인으로 검증했다. 12스캔·300k buffer·384MiB 프로필을 고정했다.
- 현재 프로세스의 관측/writer 준비 확인과 KIS 단독 일회 설치·활성화를 추가했다. 독립 리뷰의 writer 실패 P2를 수정했고 실제 고정 입력 리뷰도 통과했다.
- 문서·커밋·푸시·필수 CI 후 PR #157 머지1d45704를23:45:56 운영 배포(rc0·롤백 없음), 로컬/CI/운영 각각4659 passed/2 skip/2 known xfail. PID601969/자동 재시작0·pending0·recovery ready·설정/매수 중지 보존.
- 23:47:48 설치 완료, **10월8일08:55 활성화·10:00~10:50 스캔·11:10 종료** 예약의 실제 다음 시각을 확인했다. 소비된 옛 drop-in 보관/제거·옛 원장/토스 설정/보존 예약 유지·새 관측 미실행이다.
- [검증·고정 지문·프로세스 흐름·다음 판독](docs/operations/entry-capture-installation-2026-10-08.md). 문서 후속 커밋은 재배포하지 않으며, 관측 전 운영 HEAD/설정 변경 시 예약은 중단된다. 수집/합성 성공은 순수익 입증이 아니다.

## 2026-10-07 — 실제 신호 시간대 경제성 관측(56차)

- 명시 `runner-signal-window-v1`을 추가했다. 시간/스캔 상한 내 전체 후보와 선정·진입 근거를 기록하고, 실제 신호만 기존 KIS 조정기에 호가를 요청한다. 반복 후보 ID·lease 한도 초과·늦은 horizon/미수신을 분리한다.
- 자본/고정 horizon 정책을 필수로 바인딩하고 기존 수량·비용 비교기를 재사용한다. gate 집계와 오프라인 원장 바인딩을 확장했으며 토스 첫 스캔 projection은 새 모드를 즉시 거부한다. 기존 주문·진입·사이징 조건은 유지한다.
- 최종 로컬4482 passed/2 xfailed·문법/비밀정보 통과·격리 위반0. 독립 리뷰 P2 두 건을 실패 재현 후 수정하고 지적 해소 확인을 받았다.
- [설계·구현·검증과 다음 PDS](docs/research/current-engine-signal-window-2026-10-07.md). 운영 미배포·새 날짜 미예약, 고정 입력과 실제 유량/메모리 검증은 다음 단계다.

## 2026-10-07 — 예약 관측 실제 완료·선정/진입 진단(55차)

- 서버08:55 활성화rc0·봇PID555199 기동·09:33 엔진 봉인/토스 정상 종료를 대조했다. strict reader로 엔진study/봉인/누락0·토스2행artifact/hash chain과 원본projection 연결을 확인했다. 설정/매수 중지 유지,제품 코드/서비스 변경 없음.
- 첫 스캔3후보 점수28.470/25/17.268·실제문턱85·score 차단3,선정 근거3/3. 토스25,015frames/24,999호가·첫 스냅샷3/3·900초 이후 자료3/3이며 LOSSY/통합 호가·신호/자본 정책 부재의 한계를 보존했다.
- 장중66개 로그를시장 차단48+자동진입 점검18로 구분했다. 신호2회와각0초/3초 뒤 같은 종목의 매수 중지 로그를 대조했다.20:30 오늘자 원장265행·drift0·오늘대사complete·KIS069500 원천 확인,과거251포지션 대사 공백은 남는다.
- [실행 결과·다음 경제성 관측 요건](docs/research/current-engine-capture-result-2026-10-07.md). 오늘 예약은 소비됐고 다음 날짜는 미등록이다. 실제 신호 시간대·후보 분모·자본·비용을 사전 고정한 관측으로 넘어가며 임계값/배분을 바꾸지 않았다.

## 2026-10-06 — 고득점 이후 진입 경로·효율 개선 후보(54차)

- 기존 로그에서 추격 방지147회/13종목/50스캔, 신호10회/7종목/7스캔을 대조했다. 신호와 같은 종목·초의 후속 결과는 매수 중지8회·수량 0으로 종료 2회이며 이벤트ID 대사는 아니다.3종목은 추격 차단 뒤 이후 스캔에서 신호가 발생했다.
- 신호 큐 삽입 직후 쿨다운/일일 횟수가 소진되는 의미, 전략 잔여 예산과 정수 수량, INFO 로그의 불완전 분모를 구분했다. 계좌·원본 로그는 Git 밖에 보존했다.
- [처리 흐름·검증 한계·다음 순서](docs/research/current-engine-intraday-coverage-2026-10-06.md#54차-plan--고득점-이후-실제-신호차단을-추적한다). 내일 관측은 첫 스캔 품질 확인으로 유지하며 이후 실제 신호 시간대·자본/비용 조건을 갖춰 가격 대안 하나를 비교한다. 제품 코드/운영/예약 변경 없음.

## 2026-10-06 — 장중 후보 대조·분석 준비·20:30 원장 확인(53차)

- 첫 스캔7개와09:15~15:00의 비어 있지 않은 정규장 로그66개를 구분했다. 상위10개 반올림 점수와 별도 자동진입 로그를 대조해65개 스캔에75점 이상 후보가 있음을 확인했다. 실제 동적 문턱·진입·수익 통과로 해석하지 않는다.
- 기존 검증 loader/프레임/선정/gate 보고 함수를 실제10월6일 원장에 재사용해 분모7·score 차단7·이후 상승률 미도달7과 불완전 원장 상태를 재현했다. capital_policy 없는 내일 quality pilot에 경제성 bundle CLI를 적용하지 않도록 절차를 명시했다.
- 20:30 원장 갱신·오늘 거래일 대사complete·KIS069500 원천/오늘자·drift0 확인. 과거251개 포함 포지션의 대사 공백과 별도 BacktestGate 원천은 미완료로 유지한다. [근거·순수익 검증의 다음 우선순위](docs/research/current-engine-intraday-coverage-2026-10-06.md). 운영 코드/설정/매수 중지/내일 예약 변경 없음.

## 2026-10-06 — 20:03 내일 관측 설치·예약 완료

- PR #151 필수CI와 로컬 전체 각각4449 passed/2 known xfailed, 독립 최종 리뷰 뒤 승인된 토스 release·새 날짜 입력·루트 실행기를 설치했다. 실제 사전 검사 ready, 설치rc0·완료 영수증 확인. 운영 엔진 재배포/즉시 재시작은 없다.
- 10월7일08:55 활성화와11월6일09:34:10 보존 타이머의 정확한 다음 시각을 확인했다. 현재 HEAD4384b28/PID504793/자동 재시작0·설정/매수 중지·이전 관측 원본·옛 보존 예약 유지. 토스inactive·새 관측 미실행.
- 소비된10월6일 drop-in을 지문 대조 후 보관/제거했고, 세 날짜 보존 namespace를 실제 서비스 계정으로 정적 검증했다. [근거·서버 예약·다음 세션 확인 순서](docs/operations/entry-capture-installation-2026-10-07.md#see--2003-설치예약-확정).09:33 이후 품질/선정·진입 비교와 실제 비용 후 순수익 검증은 예정이다.

## 2026-10-06 — 10월7일 고정 관측 준비와 선정·진입 진단(52차)

- 실제 비변경 사전 검사에서 기존 Ubuntu 전용 그룹의775/664 권한을 과도하게 거부하는 문제를 확인했다. 운영 권한 변경 없이 고정 읽기 경로·정확한 소유자/그룹·소스 내용 지문으로 검사를 한정하고, root 입력·소비 영수증·세계 쓰기·심볼릭 링크 경계는 유지한다. 실제 fd 순회 양성/음성 회귀를 추가했다.
- 기존 날짜를 보존하고 `20261007-pilot3` 고정 활성화 프로필을 추가했다. 현재 엔진4384b28과 별도 루트 실행기·토스 불변 release·새 날짜 입력을 결합하며, 준비 스크립트는 현재 봇/토스를 시작하거나 재시작하지 않는다.
- 설치는 고정 manifest·실제 PID/소스/설정·소비된 요청·옛 보존 예약을 확인하고, 백업/한 번 시도·원자적 설정 교체·미래 타이머 등록으로 진행한다. 실패 뒤 자동 재시도하지 않으며 실제 설치/예약 여부는 [실행 정본](docs/operations/entry-capture-installation-2026-10-07.md)을 따른다.
- 같은 스캔의 기존 로그로 점수61의 계산을 재구성했다. 수급 순위 미등재의 중복 감점35, 선정 상승률과 진입 상한 불일치, 장중 누적/전일 완결 거래량 비교를 구분했다. [후속 순수익 검증 우선순위](docs/research/current-engine-selection-diagnosis-2026-10-06.md). 점수·매수 중지·주문 정책 변경 없음.

## 2026-10-06 — 19:00 복구 배포 완료

- PR #148 머지 `4384b28`을 기존 `local_deploy.sh`로 적용했다. 최종 CI와 운영 배포 전체 검사 각각4296 passed/2 xfailed, 배포 중 테스트130.12초·문법/비밀정보 검사 통과·격리 위반0, 배포 rc0·롤백 없음.
- 19:01 점검: PID504793/자동 재시작0, HTTP200·broker 연결·정체 루프 없음, 실행 원장 ready·장부 대기0·귀속 미확정0·로컬 미체결0. 설정·매수 중지·오늘 엔진 원장/시작 영수증을 보존했다.
- 16:00 예약 실패와18:40 수동 실패의 원본 로그/영수증은 보존한다. 토스 불변 release는 아직 교체하지 않았으며 새 관측은 새 날짜·입력·grant로 준비해야 한다. [실행 결과·후속 PDS](docs/operations/capture-execution-2026-10-06.md#see--51차-복구-배포-확정).

## 2026-10-06 — KIS 배치 전달·토스 후보 조회 복원력과 배포 검사 보강

- KIS plain PRICE(KRX/NXT)46/47필드 배치를 전체 검증한 뒤 레코드별 등록·현재 소켓/세대 확인으로 전달한다. 관측 연결 시 다중 PRICE 전체 누락과 기존 비관측의 첫 레코드만 전달하던 문제를 수정했다. 잘못된 다중 BOOK·거짓 단건·비유한/불완전 배치는 부분 전달하지 않는다.
- 토스 후보 조회는 잘못된 bounded 응답/스키마와 일시적인 조회 불가를 분리한다. 실수신/최종 봉인 회수 중 조회 불가는 연속1회만 허용하고,2회면 고정 사유로 중단한다. 최신 봉인만 완료에 사용하고 실패 단계·종류·횟수에 원문/비밀정보를 넣지 않는다.
- 배포 권한 거부 테스트2개의 임시 파일/디렉터리 권한을 명시해 호출자 umask077에서도 원래 거부 조건을 검사한다. 운영 파일 권한·검증기·격리 가드는 변경하지 않는다.
- [51차 코드/처리 흐름·후속 순수익 검증](docs/operations/capture-execution-2026-10-06.md#51차--수신-결함-수정과-종목-선정진입의-다음-검증). 실제 배포/불변 토스 release 적용 여부는 실행 기록을 따른다.

## 2026-10-06 — cron 호출 경로에 독립적인 배포 검증

- `verify.sh`가 검증 대상 저장소를 작업 경로로 사용하도록 수정했다. 저장소 밖에서 호출할 때 pytest가 상위 홈 디렉터리를 수집하다 격리 가드에 막히는 문제를 회귀 검사한다. 운영 파일 차단·HOME·실패 전파는 유지한다.
- 16:00 예약 실패/자동 롤백과 엔진·토스 관측의 불완전 결과를 기록했다. 소비된 예약·영수증은 보존하고 사용자 승인에 따른 재배포는 별도 실행으로 기록한다.
- [50차 Plan → Do → See](docs/operations/capture-execution-2026-10-06.md#50차--10월6일-실행-결과와-배포-복구).

## 2026-10-03 — 49차 수정본으로 관측 후 배포 예약 갱신 완료

- 제품 PR #145의 UTC 전체·필수CI4199 passed/2 xfailed, KST 관련161 passed 및 독립 리뷰 판정 후 머지 `7049bba`를 예약 대상으로 고정했다. 저장소 밖 배포 스크립트의 TARGET 한 줄만 변경하고 백업·변경 영수증을 남겼다.
- 10월6일16:00 cron·EXPECT_HEAD2645820·1회 시도·기존 가드는 그대로다. 교체 후 격리 DRY10가드와 운영/관측 지문(소스285·입력7·설정2), PID249914·매수 중지 보존을 확인했다. 즉시 배포·재시작·주문·관측 재등록은 없다.
- [확정 SHA·CI·백업·다음 PDS](docs/operations/capture-execution-2026-10-06.md#49차--p1-수정과-관측-후-배포-예약-갱신). 아래2f5cbae 예약은 최초 등록 이력이다.


## 2026-10-03 — 49차 거래 복구·체결 보호·기동 현금 P1 후속 수정

- DB 읽기만 작업 스레드에 보내고 살아 있는 호출이 최신 캐시를 확인해 게시한다. timeout 이후 늦은 복구가 SELL 기록을 덮지 못한다. 날짜 파일 전체를 검증·병합해 30일 밖 거래를 복구해도 동료 거래·메타데이터·실행 연결을 보존한다. legacy DB의 실제 float→NUMERIC 정밀도로 비교하며 정상 반올림과 회계 충돌을 구분한다. DB 보강은 누계를 역행시키지 않고 파일 저장 후 게시하며, 손상된 날짜는 다른 날짜의 보강을 막지 않는다. 비유한 기존 JSON은 명시적 손상으로 분류한다. DB 연결·조회·종료도 각각 2초로 제한한다.
- DB 영수증 재확인은 체결별 별도 task(조회당 5초·최대 2회)로 수행하고 다른 종목의 체결·손절 등록을 기다리게 하지 않는다. 완료 영수증을 다시 확인하며 종료 때 남은 조회를 취소·회수한다.
- 기동 미검증 현금은 기준자본 확정·신규 BUY를 보류하고 보유 보호는 계속한다. 첫 검증 현금과 포지션 대사 이후 기준을 한 번 확정하며 복원된 당일 손익·고점을 보존한다. 최초 확정 시 잔고의 주식평가액과 응답 보유·최종 포트폴리오 합을 1원 이내로 대조한다. 부분 응답·누락/비정상 평가액은 다음 대사까지 보류하고 조회된 보유분의 보호는 계속한다. 브로커 제출·POST 직전 공통 가드로 수동 예약 BUY의 우회도 막는다.
- 미확정 기준자본 0으로 과거 자산 백필을 만들지 않는다. 해당 백필은 다음 정상 기동까지 연기한다. 원장 open 실패의 다음 기동 보류가 시작 이벤트 저장 전에는 보장되지 않는다는 문서 설명도 정정했다.
- [원인·재현·독립 리뷰·검증](docs/reviews/codex-claude-followup-review-2026-10-03.md). 현재 운영 `2645820`과 관측 고정 입력은 보존한다. 검증된 후속 커밋으로 10월6일 16:00 예약 대상만 갱신하는 실행 결과는 [49차 실행 기록](docs/operations/capture-execution-2026-10-06.md#49차--p1-수정과-관측-후-배포-예약-갱신)을 따른다. 아래 `2f5cbae` 예약은 최초 등록 당시 이력이다.

## 2026-10-03 — 10월6일 관측 뒤 P2 정리본 배포 예약

- 사용자 지시("10/6 관측 끝나면 배포")로 ubuntu crontab에 1회용 항목 `0 16 6 10 *`을 등록했다. 스크립트 `~/.local/share/qwq-deploy/deploy_after_capture_20261006.sh`(저장소 밖)는 2026-10-06 15:40 이후·관측 활성화/토스 서비스 비활성·봇 active·운영 HEAD `2645820`·pending `[]`일 때만 `local_deploy.sh 2f5cbaea…`(PR #143 머지 커밋)을 1회 실행한다. 가드에 걸리면 배포하지 않고 텔레그램으로 사유를 보낸다. 시도 영수증으로 재실행을 막고 실행 뒤 자기 cron 항목을 지운다. 로그·영수증은 `~/.local/state/qwq-deploy/`.
- 날짜 가드 외 나머지 가드는 DRY 실행으로 통과를 확인했다. 지금 운영·예약 타이머·설정 변경 없음.

## 2026-10-03 — 48차 P2 정리 (로컬 구현·main 머지, 운영 미배포 — 10월6일 관측 뒤 배포)

- 매수가능조회 실패: 브로커가 `{}`로 잔고 전체를 버리던 것을 예수금 폴백 + `available_cash_verified=False`로 통일하고, 스케줄러는 현금만 보류한 채 포지션 대사(유령·누락·평단)를 계속한다. 미검증 동기화는 건강 복구로 세지 않는다. 33차 특성화 테스트 3건("잘못된 현금은 스냅샷 전체 보존")을 새 계약("현금만 보존, 포지션 대사")으로 교체. 독립 리뷰 지적 반영: 미검증 주기의 heartbeat 성공 기록 억제(정체 경보 유지), DB 장애 중 `database_lookup_failed`도 재시도 예산 안에서 계속, `predecessor_uncommitted` 거절은 앞 batch 복구 뒤 재큐, 경보 문구 "commit 여부 불명"으로 정정.
- 장부 영수증: commit 불명(`unknown`)·DB 일시 장애(`unavailable`)·큐 거부는 귀속 미확정 기록 전에 `resolve_execution_receipt`(DB 행 확정 조회 → 행 없고 batch 보관 시 1회 재큐, 유일 인덱스·서명으로 멱등)를 최대 2주기 시도한다. 확정 거절(서명 충돌·payload 손상·저널 기록 실패)은 재시도하지 않는다.
- 실행 원장 I/O를 공용 `to_thread` 풀 대신 전용 단일 스레드 executor로 돌려 손절 POST 전 기록이 다른 스레드 작업 뒤에서 기다리지 않게 했다.
- 저널 지표·시장 맥락의 NaN/Inf를 None으로 정리해 `allow_nan=False` 저장이 같은 날짜 파일 전체를 막지 않게 했다.
- `/api/health`에 `execution_recovery`(status·reason·journal_pending_count·unattributed_symbols·prior_unclean)를 노출하고 ops_check가 한 줄로 출력한다.
- 죽은 코드 KR `_reconcile_pnl`(호출처 없음)과 그 특성화 테스트 제거, 미사용 변수 2개 제거.
- 미수정으로 남긴 것: 취소 종료 판정의 KIS 응답 형태 의존(실계좌 8001R 원본 행 1건 확보 후), "미해결 주문" 상태 네 곳 중복(설계 정리 과제), 기록마다 전체 projection 재처리 CPU(관측 뒤). 운영은 10월6일 관측까지 `2645820` 고정이므로 이 변경은 머지만 하고 배포하지 않는다.

## 2026-10-03 — 48차 운영 배포·10월6일 관측 입력/토스 grant 재등록

- 사용자 승인으로 01:13~01:15 KST `local_deploy.sh 2645820`(PR #141 머지) 배포·재시작. 운영 verify 4086 passed/2 xfailed, rollback 없음, PID 172854→249914, NRestarts 0, 새 PID 오류 0, 매수 중지·override 보존.
- 10월6일 프로필이 df1a5af(HEAD·284 소스 해시·study `source_version_ref`·토스 plan `engine_study_sha256`·grant plan 해시)를 고정하고 있어 새 엔진에서는 08:55 활성화와 토스 관측이 실패하는 상태였다. 사용자 결정("study + 토스 grant 전체 재등록")으로 study/manifest/plan/deployment/registry(grant `toss-entry-20261006-pilot2-r2`)/보존 스냅샷/activation.json을 새 SHA 기준으로 재발급하고 새 cohort를 만들었다. 토큰·시작 영수증·unit·실행기·시각·epoch 불변, 봇 재시작·토스 시작 없음. 타이머 다음 실행 10/6 08:55 유지. [실행 기록 48차](docs/operations/capture-execution-2026-10-06.md).
- 독립 리뷰 2회가 각각 토스 plan 결합 누락(P0)과 승인 로더 시각 창 검사(현재 시각 `approval_expired`)를 잡아 반영했다. 스크립트·영수증은 `/var/lib/qwq-entry-capture/rereg-20261003/`(root).

## 2026-10-02 — Codex 최근 작업 교차 리뷰·실행 원장 보류 해제·전량 SELL 허용(48차, PR #141)

- PR #119~#138(20건, 176파일) 교차 리뷰: 코디네이터 + 독립 리뷰어 3명(브로커·스케줄러·저장소). P0 없음, P1 네 건의 뿌리는 "실행 원장·식별 체결 경로가 한 번 실패하면 영구 보류, 해제 수단 없음". [리뷰 정본](docs/reviews/codex-recent-work-review-2026-10-02.md).
- P1-1 수정: 원장 `acknowledge(note)` 이벤트와 운영자 CLI `scripts/ops/acknowledge_execution_ledger.py`(봇 정지 중만, `--note` 영구 기록). 확인된 과거 비정상 세션·미완결 주문만 보류 사유에서 빠지고 기록은 불변, 과거 체결 재생은 여전히 금지. [절차: runbook "실행 원장 보류 해제" 절](docs/operations/runbook.md).
- P1-2 수정: 원장 open 실패(`session_recorded=False`)에서 BUY·분할 SELL만 거부하고 보호 전량 SELL은 ERROR 로그 후 전송. 브로커·CLI가 같은 원장 경로를 쓰도록 `execution_ledger_location()` 공용화.
- 35차 결정 번복 명시: 35차 테스트 `test_initial_open_failure_cannot_send_unmarked_emergency_sell`(시작 기록 실패 시 전량 SELL도 차단)을 새 계약(BUY·분할만 차단, 전량 SELL 전송·ERROR 로그·storage_fault 유지)으로 교체. 근거는 리뷰 정본.
- 독립 리뷰(Claude Opus 요청/high) 조건부 승인 → 반영: **`acknowledge` 이벤트가 든 원장은 48차 이전 코드(현재 운영 df1a5af 포함)가 열지 못해 전 주문 거부가 된다.** runbook에 "봇 코드가 48차 이후일 때만 실행·ack 뒤 이전 SHA 롤백 금지·미체결 0 확인 후 실행" 조건을 명시했다. 파일 삭제 서술 정정, CLI sqlite 예외/연결 닫기, 테스트 락 fd 정리.
- P1-3 수정: 장부에 못 남긴 체결(trade_id 없음·DB 미연결/순단·commit 미확정·저널 부재)은 세션 전체 fault 대신 `~/.cache/ai_trader/unattributed_executions.jsonl`에 내구 기록하고 후처리를 반환한다(잔고 동기화 정지 해소). 그 종목만 신규 BUY·분할 SELL 보류(`broker.mark_unattributed_execution`, 상태 `journal_unattributed`). trade_id는 있는데 메모리에 없으면 `recover_trade`로 DB 복구만 시도하고 종목 추정은 계속 금지. 기록 자체가 실패하면 종전처럼 후처리 실패 유지. 37차 테스트 2건·35차 통합 테스트 1건을 새 계약으로 교체.
- P1-4 수정: 잔고 동기화 보류가 15분을 넘기면(`SYNC_DEFER_ALERT_MINUTES`) `set_sync_status(False)`·heartbeat 실패·텔레그램 경보 1회로 승격. 실패 표시 보류도 경보 1회. 성공 동기화가 초기화.
- CI(UTC 러너) 선재 플레이크 수정: 저널 `_load_recent_trades`·오늘 판정이 호스트 로컬 `date.today()`를 써서 KST 00:00~09:00에 KST 날짜로 저장한 일별 파일을 놓쳤다(df1a5af에서도 TZ=UTC로 21실패 재현). `_journal_today()`(KST 날짜)로 통일 — 운영 호스트(KST)에서는 동작 변화 없음. UTC/KST 전체 verify 각각 통과.
- P2는 미수정으로 기록. 운영은 22:17 KST에 다른 세션이 일반 모드로 배포한 df1a5af(이 수정 **이전** 코드, PID 172854)이고 실행 원장 파일이 이미 생성됐다. 10월 6일 활성화 프로필은 old/new HEAD가 모두 df1a5af라 이 수정을 먼저 배포하면 HEAD 불일치로 활성화가 중단된다. **배포 시점(10월 6일 관측 뒤 vs 지금 배포 + 프로필 재무장)은 사용자 결정이며, 배포 전까지 `acknowledge` CLI 실행 금지**(운영 코드가 그 이벤트를 읽지 못해 전 주문 거부). 이 PR 자체는 운영·예약·매수 중지를 바꾸지 않는다.
## 2026-10-02 — 엔진 즉시 배포·첫 기동 검증(47차 실행)

- 사용자 현재 승인으로22:17 KST 기존 검토df1a5af를 일반 모드로 배포·재시작했다. 운영 전체4045검사/문법/비밀정보 통과 후 PID172854·자동 재시작0·매수 중지·운영 설정 보존을 확인했다.
- 신규 실행 원장1개/DB 실행 열7개/장부 연결 성공/시작 저장 오류0을 읽기 점검했다. 바이트 배열 로그 형식을 엄격히 해독한 검증기의8검사도 통과했다. [실제 실행과 다음 PDS](docs/operations/capture-execution-2026-10-06.md#47차-do--see--10월2일-일반-모드-배포). 루트 실행기/old_head 교체와 독립 리뷰 조건 검증 후22:28:56에10월6일08:55 예약도 재개했다.39개 운영 점검 도구 검사·실제 최종 계약 검증을 통과했으며 새 관측·매수 재개는 수행하지 않았다.

## 2026-10-02 — 엔진 선배포 후 동일 버전 관측 연결(47차 준비)

- 정확한10월6일 프로필만 동일 old/new HEAD를 허용한다. checkout을 생략해도 실제 소스/설정/입력 검증과 시간·한 번 실행·재시작 경계를 유지한다.10월2일 계약은 변경하지 않는다.
- 재시작 전 실패 시 checkout 없이 만든 drop-in도 자체 inode 확인 후 정리한다. 관련125검사, 전체4069 passed/2 known xfailed. [즉시 배포와 예약 관측 분리](docs/operations/capture-execution-2026-10-06.md#47차-plan--엔진-선배포와-예약-관측-분리); 실제 적용 결과는 후속 기록한다.

## 2026-10-02 — 10월6일 비활성 설치·예약 완료(46차)

- 명시 승인 후 운영 지문·상태·DB 스키마를 읽기 점검하고, 검토 대상df1a5af·실제 보존 설정·새 입력/토스 grant를 결합했다.10월6일08:55 활성화와09:15~09:33 관측을 예약했다. 현재 봇 재시작·주문·매수 재개는 수행하지 않았다.
- 기존/신규 토스 자료의 보존 서비스를 날짜별 고정 namespace로 분리했다. 공용 설정 교체 뒤에도 이전 자료만 적재함을 실제 UID에서 검증했다. 소비된 옛 drop-in은 백업 후 제거하고 현재 PID/NRestarts/설정·매수 중지 불변을 확인했다.
- 실제 Opus5 독립 리뷰 조건4건을16개 실패→통과 검사로 보완했다. 전체4045 passed/2 known xfailed와 실제 설치·예약 검증을 기록했다. [실행 원장·인계·다음 순이익 검증 순서](docs/operations/capture-execution-2026-10-06.md). 실제 수집·수익성 확인은 예정이다.

## 2026-10-02 — 새 날짜 v4 관측 준비(45차)

- 기존 일회 실행기에 정확한10월6일 프로필만 추가하고 날짜/입력/상태·소유권을 분리한다. 무인자10월2일 계약을 유지한다.
- KIS 저장 버퍼와 후보 전달 원장 상한을80,000행으로 맞추고 늦은 신호/수량 전달과 초과 거부를 검증한다. 출력 후보/필드는 보존한다.
- 장전부터 종료까지 KIS 저장 예산과18분 토스 조건을 묶고, 이전 drop-in·체결/장부 변경을 포함하는 운영 적용 범위를 명시한다.
- [고정 입력·PDS·검증](docs/operations/entry-capture-installation-2026-10-06.md). 운영 설치·예약·재시작·수집·전략 설정 변경은 수행하지 않는다.

## 2026-10-02 — KIS 원본 연결·실제 비용 기준·다음 비교 조건(44차)

- 사용자 지시로 수행한 읽기 전용 계좌 조회와 내부 대사의 최신 상태를 반영했다. 실제 비용·미청산 평가를 포함한 진입군과 계획가격 차액은 비공개 분석물에 보존하며 원본/계좌 금액/주문 식별자는 Git에 넣지 않는다.
- [PDS·처리 흐름·남은 우선순위](docs/research/current-engine-observed-cost-next-step-2026-10-02.md)를 정리했다. 일자·종목 단위 비용 대사와 주문 identity, 계획가격과 실행 가능한 호가, 평가손익과 계좌 TWR을 구분한다. 기존 비교 도구의 실제 입력 부족을 확인했으며 전략 조건/수집/운영은 변경하지 않았다.

## 2026-10-02 — 실제 계좌 입력·다음 관측 창 검산(43차)

- 기존 토스 수신/저장 코드로17분·18분2배 유량을 검산했다.17분은46,860프레임으로 용량 통과했으나 실제 첫 후보138.969초 지연을 담지 못한다.18분49,617프레임은 여유383으로 조건부 품질 대안만 남긴다.
- 후보 입장과 실제 진입 호가의900초 기산점을 구분하고,16MiB 옛 입력과32MiB 새 합성 측정을 분리했다. 계좌 원본 위치 요청·후속 실행 조건과 [PDS](docs/research/current-engine-next-evidence-2026-10-02.md)를 갱신했다. 제품 코드·실계좌 수익·운영 배포·신규 수집 완료가 아니다.


## 2026-10-02 — 유한 관측 용량·KIS 오류 진단·계좌 순손익(40·41·42차)

- 기존 토스 receiver→collector→저장→엄격 재읽기를 합성8사례로 검증했다. 평균30분은 종료·자원 예산 통과,2배 유량은 상한 조기 종료이며 편중/집중 수신은 평가 가격 부족이다. 실제 수집 한도나 운용 설정은 바꾸지 않았다.
- 명시 `runner-first-scan-v4`/원장v2에서 기존5종 KIS 오류의 TR·count·암호화·현재 후보 lease 범위를 원문 없이 기록한다. 기존 gap/수신 조건/콜백은 유지하고 오류 상세로 완전성을 높이지 않는다. 구형 원장/비활성 경로를 유지한다.
- 명시 계좌 JSON에서 입출금을 뺀 원화 손익·계좌 밖 운영비 후 순손익을 계산한다. 현금흐름 경계 평가가 있을 때만 TWR을 내며 동일 기간/자본/흐름의 제공된 비교 포트폴리오만 대조한다. 결측/불완전 선언은 null이며 실제 계좌 원천 인증·현재 엔진 귀속·거래 승격 기능은 없다.
- [설계·검증·통합 흐름과 후속 PDS](docs/research/current-engine-capture-and-account-pds-2026-10-02.md) · [계좌 입력 절차](docs/operations/account-net-return-input.md). 운영 배포·재시작·새 수집/예약·매수 재개는 포함하지 않는다.


## 2026-10-02 — 후보 전체의 실제 진입 단계 관측(39차)

- 새 명시 `runner-first-scan-v3`에서 후보별 실제 평가31단계를 유한 기록한다. 기존 비교식/short-circuit·전략·조회·신호/카운터 동작을 유지하고, 기록 오류는 매매에 전파하지 않는다.
- 원래 전체 후보와 ID를 보존하며 점수/등락률 탈락, 전역 시장/현금 차단, 전략 미적용, 조회 불명, 처리8개/신호5개 제한을 구분한다. 신호 생성과 emit/주문 접수/체결은 별개다.
- [설계](docs/superpowers/specs/2026-10-02-entry-gate-trace-design.md) · [계획](docs/superpowers/plans/2026-10-02-entry-gate-trace.md) · [보고 절차와 PDS](docs/research/current-engine-integrated-pds-2026-10-02.md#39차-plan--선정에서-진입까지-실제-평가-근거). 원장→strict 오프라인 보고와 기존 가격 입력기의 검증을 연결했다. 미래 시각/중복/고아/모순은 거부하고 옛 자료/결측은 불명이다. 운영 적용·기준 완화·수익성 검증은 포함하지 않는다.

## 2026-10-02 — 첫 실시간 관측 품질과 조기 종료 보고(38차)

- `toss_candidate_observation.py`가 명시된 조기 중단 자료를 원래 보고 시각으로 읽고 계획 구간·마지막 호가·프레임 예산을 표시한다. 진행 중/거짓 정상 종료·미래 ACK/호가·상한 계수 모순은 거부하며 불완전/수익 비교 불가를 유지한다.
- 실제 고정 pilot은 후보9개·신호0, KIS 호가29,912개, 토스10,000프레임 상한 조기 종료였다. 최고 점수74.8/최저 등락률5.29%는09시대 진입 필터와 맞지 않지만 최초 차단 분기는 기록되지 않아 확정하지 않는다.
- [PDS·통합 흐름·우선순위](docs/research/current-engine-integrated-pds-2026-10-02.md#38차-plan--첫-실제-관측의-품질과-진입-병목) · [집계/원본 지문](docs/research/current-engine-capture-quality-2026-10-02.json) · [운영 인계](docs/operations/capture-execution-2026-10-02.md). 원시 자료·계좌 정보는 커밋하지 않으며 수집 재시도/연장·운영 변경·전략 임계값 조정은 포함하지 않는다.

## 2026-10-02 — 식별 체결의 장부 transaction과 완료 확인(37차)

- 검증된 KR Fill의 계좌 범위·주문 날짜·주문번호·실행 ID를 저널까지 전달한다. 부분 BUY마다 같은 거래의 누계와 개별 이벤트를 기록하며 같은 체결을 다시 더하지 않는다.
- JSON의 실행 사실과 저장 요약을 검증하고 실행별 PostgreSQL transaction으로 요약/이벤트를 함께 저장한다. 앞선 기록 실패·중복·충돌·응답 유실을 구분하며 DB commit 확인 전에 체결 후처리를 완료로 표시하지 않는다.
- 저장 대기 중 청산 상태 적용을 반복하지 않는다. BUY·전량 SELL·재진입이 같은 묶음으로 처리되어도 매도 당시 보유 객체의 거래 ID를 사용한다. 신규 위험은 보류하고 전량 보호 청산은 유지한다.
- [설계](docs/superpowers/specs/2026-10-02-journal-durability-design.md) · [통합 흐름/검증/다음 순서](docs/research/current-engine-integrated-pds-2026-10-02.md#37차-plan--체결-identity와-장부-commit). 과거 장부 자동 보충·운영 배포·계좌 순수익 검증은 포함하지 않는다.

## 2026-10-02 — 과거 실행 복구 증거의 읽기 전용 대사(36차)

- 독립 SQLite 복사본의 전체 불변 이력·현재 상태·계좌 범위를 읽기 전용으로 재검증한다. WAL/동반 파일·손상·동시 변경은 거부하며 새 session이나 파일을 만들지 않는다.
- 명시 증권사 원주문·거래 이벤트·잔고 JSON을 연결하는 오프라인 CLI를 추가했다. 같은 합계의 다른 증분 구성, 0체결 취소, 날짜별 주문번호, NULL/중복/귀속 불명, 현금 종류·시차를 구분하고 누락/추가 체결과 잔고 차이를 보고한다.
- 입력 지문·개수·출처 선언과 후속 근거를 보존한다. 제공 자료의 일치는 실제 복구 승인이나 순수익 증거가 아니며 replay/보류 해제/잔고·장부 변경 기능은 없다.
- [운영 절차](docs/operations/execution-recovery-evidence.md) · [통합 PDS/검증/남은 우선순위](docs/research/current-engine-integrated-pds-2026-10-02.md#36차-plan--복구-증거의-읽기-전용-대사). 운영·예약5468208·설치 입력·매수 중지를 보존했다.

## 2026-10-02 — 주문·체결 영구 이력과 재시작 경계(35차)

- 계좌/환경 범위 SQLite에 주문 의도→접수→누적 체결 증분→Portfolio 적용→후처리 반환을 저장한다. 로컬 주문 ID는 session과 결합하고, 같은 execution이 다른 이벤트로 전달돼도 잔고를 두 번 변경하지 않는다.
- 정상 종료 표식은 미완결 주문/체결이 없을 때만 기록한다. 종료 시작 이후와 마지막 POST 직전의 새 주문을 막고, 시작 기록 실패·비정상 종료·원장 손상은 복구 필요 상태로 남긴다.
- 시작 기록이 있는 현재 실행에서 저장이 고장 나면 보호 전량 SELL은 허용한다. 정확한 원주문 근거를 재확인한 현재 체결은 메모리에 반영하되 영구 기록 성공으로 표시하지 않는다. 신규 BUY/분할 SELL 보류와 비정상 종료 증거는 유지한다.
- [설계·검증·통합 흐름](docs/research/current-engine-integrated-pds-2026-10-02.md#35차-plan--영구-실행-원장과-재시작-경계). 과거 자동 replay·DB 장부 복구·실수익 또는 운영 적용 완료가 아니다. 예약/운영 설정/매수 중지를 변경하지 않았다.

## 2026-10-02 — 취소 후 체결 관측과 장부 완료 판정(34차)

- 취소 성공 뒤 실행 주문과 체결 관측을 분리한다. 알려진 미정정 주문의 완결 조회·최종 수량·실제 적용/후처리를 확인한 뒤 관측을 닫는다.
- 주문번호로 pending/예약/신호 근거와 청산 단계의 소유권을 구분한다. 부분 익절의 남은 의도 수량을 보존하며 마지막 POST 직전에도 취소 미확인을 검사한다. 전량 보호 청산은 유지한다.
- 시작·장마감·대시보드는 장부 비교 결과를 소비한다. 거래 출처를 추정한 자동 기록/PnL 보정을 제거하고, DB 주문번호 근거가 없으면 미완료로 남긴다. 빈 조회와 DB 불일치, 중복 ODNO 충돌은 완료가 아니다.
- [통합 코드 흐름·PDS·검증·후속 우선순위](docs/research/current-engine-integrated-pds-2026-10-02.md). 재시작 자동 replay·실수익 효과·운영 적용 완료를 뜻하지 않는다. 예약5468208·설치 입력·운영 설정·매수 중지를 보존한다.

## 2026-10-02 — 잔고와 지연 체결의 로컬 중복 반영 방지(33차)

- 주문 활동·큐에 들어간/처리 중인 체결·청산 후처리 인계가 진행되면 잔고 덮어쓰기를 보류한다. 조회 전후 세대를 비교하고 최종 반영 구간의 비동기 대기를 제거한다.
- 실제 포트폴리오 적용 성공 후 BUY/SELL을 순서대로 후처리한다. 지연·혼합·분할 체결의 청산 수량, 저널 ID, 진입 위험 자료와 구독을 보존하며 실패/초과 SELL을 성공으로 표시하지 않는다.
- 유효 현금0과 누락/비유한/음수/미확인 예수금 폴백을 구분하고 잔고 조회 전 오래된 보유 캐시를 폐기한다.
- [PDS·통합 흐름·검증과 미해결 대사](docs/research/current-engine-integrated-pds-2026-10-02.md). 실제 수익·거래소 체결 포함 시각 검증이나 운영 배포는 아니다. 예약5468208·운영 설정·매수 중지를 보존한다.

## 2026-10-02 — 수익 평가 선행 결함·코드/프로세스 통합 PDS(32차)

- 알려진 로컬 pending이 없고 조회 중 engine fill이 시작되지 않은 동일 수량 포지션의 청산 평단을 보정한다. 수량·단계·초기 위험·트레일링은 보존한다. 기존 수량 동기화와 지연 체결 대사는 미해결로 명시한다.
- 시작 시 거래 기록 복구는 완결 확인된 조회만 사용하며, 성과 원장은 NaN/Infinity를 결측으로 처리한다.
- 사전 고정한 진단/확인 기간의 가격 평가 도구를 추가한다. 날짜·정책·수집 중복·결측과 비용 민감도를 확인하고, 고정 표본/블록 신뢰구간/상위3건 제외 기준을 적용한다. 종료 전에는 품질만 표시하며 실제 수익·운영 승격으로 판정하지 않는다.
- [우선순위·전체 흐름·검증 원장](docs/research/current-engine-integrated-pds-2026-10-02.md). 운영·예약5468208·설치 입력·매수 중지는 변경하지 않는다.

## 2026-10-02 — 같은 진입의 초기 손절 대조(31차)

- 원본 study/원장/호가 세션 검토를 재사용하여 관측된 초기 순손익 손절과 고정시간 보유의 비용 후 차이를 계산하는 오프라인 진단을 추가한다. 첫 불량/경로 결측은 unknown, 모든 후보는 분모에 보존한다.
- 원래 비용 및 0/10/30bp 민감도를 함께 평가한다. 별도 비교정책의 원본 연결과 사전 고정 시각을 검사하며 기존 평가 CLI의 기본 출력은 유지한다. 실제 PRICE 기반 청산/부분 익절/계좌 수익은 재생하지 않는다.
- [PDS 기록](docs/research/current-engine-exit-comparison-2026-10-02.md). 운영·10월2일 예약5468208·설치 입력·매수 중지 변경 없음.

## 2026-10-02 — 선정 원천 상태·중복 입력 진단(30차)

- 선택적 원천 상태 관측을 기존 호출의 실제 반환 분기에 연결한다. 정상 빈 결과·실패·부분·캐시·불명을 스캔 전체에 보존하고 동시 호출/과거 후보 근거 혼입을 검사한다.
- 알려진 동일 입력 계열을 진단하되 점수·가중치·후보·추가 호출은 변경하지 않는다. 명시 선정 관측 v2/64KiB 예산이 필요하며 기존 v1은 유지한다.
- [PDS 기록](docs/research/current-engine-source-status-2026-10-02.md). 운영 미배포·10월2일 예약5468208/입력/매수 중지 보존.

## 2026-10-02 — 선정 점수 캐시 오염 수정·계산 근거(29차)

- 최초 원천 병합·통합 캐시 저장·폴백 반환을 복사해 점수·사유·보조 지표와 리스트 변경이 원천/다음 조회로 전파되는 오류를 수정했다. 같은 입력의 반복 계산 및 네이버 파생 점수 오류를 합성 자료로 재현했다.
- 기본 비활성인 후보별 선정 근거를 추가했다. 원천별 병합 점수/가중치, 후속 보정 합계, 출현 횟수 보너스, 정규화 전후와 캐시 폴백을 저장하고 기존 평가 준비 도구가 분모/누락/산술을 보고한다.
- 새 수집 v2의 명시 한도·저장 예산을 요구한다. 첫 관측 이후/종료 뒤 추가 근거 계산을 멈춘다. 실제 source 상태·신선도·수익 기여는 미확정이다. [PDS 기록](docs/research/current-engine-selection-basis-2026-10-02.md), 운영 미배포·10월2일 예약5468208 보존.

## 2026-10-01 — 호가 근거 연결·연구 기준(28차)

- 원본 study bytes·원장·호가·검토 시점을 검증하는 오프라인 평가 준비 CLI를 추가했다. 후보 전체와 첫 호가를 보존하고 근거 누락을 드러내며 기존 계산기의 원래 정책/0·10·30bp 결과를 함께 출력한다.
- 공식 KIS 예제에서 현재 기록만으로 VI/정지 부재를 자동 증명할 수 없음을 확인했다. 연결 도구는 외부 근거의 진실성을 인증하지 않으며 실제 세션 근거·계좌 순수익은 미확정이다.
- [연구 기준](docs/research/current-engine-session-evaluation-2026-10-01.md)에10월2일 품질 pilot, 후속 고정 기간/분모/비용/날짜별 통계/누락 처리와 계좌 승격 전 미완료 조건을 정리했다. 후속 수집 승인·예약이나 매수 재개를 뜻하지 않는다. 기존5468208 활성화 대상·운영 설정·예약은 변경하지 않았다.

## 2026-10-01 — 남은 평가 작업 Plan→Do→See(27차)

- 기존 계산기의 합성 원장16개·후보4개 리허설과 양방향0/10/30bp 계산을 확인했다. 피한 손실/놓친 이익/unknown·원본 지문을 보존하며 실제 수익 증거로 해석하지 않는다.
- 반도체 제외 공식 공개자료 조회를 재개했으나 첫429에서 멈췄다. 부분 자료의 재구성만 검증하고 연간 제외수익은 null을 유지한다.
- [PDS 기록](docs/research/current-engine-remaining-pds-2026-10-01.md)에 실제 관측 이후 순서, 세션 근거, 독립 체결29건·현금흐름·평가액 입력과 투자 판단 조건을 정리했다. 제품 코드·예약/설정·매수 중지 변경 없음.

## 2026-10-01 — 첫 관측26차 설치·예약 완료

- [PR #119](https://github.com/qwq-partners/qwq-ai-trader/pull/119) 필수 verify 3,047 passed / 2 xfailed 후 `5468208` 병합. 같은 소스의 토스 배포물과 새 승인/연구 입력을 설치했고 10월 2일 08:55 KST 단발 timer를 활성화했다.
- 현재 봇 PID3875500·NRestarts0·운영 HEAD7ddfb52·매수 중지·기본/override 지문을 보존했다. 실제 봇 코드 전환/재시작과 토스 접속은 승인된 내일 창에서 조건 확인 후 실행한다.
- 토스 설치 중 기존 런처와 새 배포물의 사전 결합 검사가 중단시킨 순서 문제를 수정했다. 기존 네 파일은 교체 전이었고 새 미완료 파일만 정리한 뒤 재설치했다. 수정/정리 절차 독립 검증16개와 설치 후 실제 서비스 UID의 정적 검증을 통과했다.
- [실행 기록](docs/operations/capture-execution-2026-10-02.md)·모니터링·인계 갱신. 수집 결과/계좌 순수익은 미측정이며, 예약은 실제 수집 성공이 아니다.

## 2026-10-01 — 첫 관측26차 실행 준비

- 승인된2분 기동 창 안에서 지문·매수 중지·미체결을 확인하고 재시작을 한 번만 요청하는 실행기와 합성 테스트를 추가했다. 전체 검증은 기동 전에 완료한다.
- [실행 기록](docs/operations/capture-execution-2026-10-02.md)에 운영 사전점검·토스 별도 배포물·기존 인증 기록 보존과 예약 절차를 기록한다. 아직 기동/수집 전이다.

## 2026-10-01 — 첫 후보 관측25차: 실제 입력·설치안과 실행 차단 원인 수정

- 정상적인 다수 후보 스캔을 거부하던 투영을 수정: 전체≤100개 분모 보존, 원래 순위 앞3개만 명시 승인으로 토스 관측, 미관측 후보 구분.
- `--entry-observation-once`: 제한된 시작 구간·배타 영수증, 실패 후 재시도 금지, 소비/기간 경과 후 일반 기동. 기존 strict 옵션과 기본 동작 유지.
- [10월2일 실행안](docs/operations/entry-capture-installation-2026-10-02.md)·[고정 입력](docs/research/current-engine-capture-proposal-2026-10-02.json) 작성. 장전 준비·08:55 이후 승인 검증·09:15 첫 후보·09:45 종료. 운영 미적용.
- 검증/독립 리뷰 정본은 [평가25차](docs/research/current-engine-evaluation-2026-09-30.md).

## 2026-10-01 — feat: 승인된 토스 WS 후보 수집 실행 경로(24차, 로컬)

- v2 plan/grant의 별도 WS 권한, 고정 공식 접속·한 번 연결, 기존 단일 발급/송신 잠금, 중지 시 인증 취소를 연결했다. v1 REST 승인은 WS를 허용하지 않는다.
- loopback 전용 후보 투영은 계좌/현금 없이 원본 ID·순서·시각·수량과 저장 완료 상태만 전달한다. 시작/최종 결과 두 행의 해시·동기화 저장과 파일 보고를 연결했다. 중간 호가의 디스크 복구는 제공하지 않는다.
- 퇴역 서비스 활성화·봇 설치/재시작·실토큰 발급/연결·주문은 수행하지 않았다. 독립 검토·실패 경계·전체 회귀 결과는 [평가24차](docs/research/current-engine-evaluation-2026-09-30.md)에 보존한다.

## 2026-10-01 — feat: 토스 후보 호가 품질 관측(23차, 로컬)

- 이미 인증된 전용 소켓용 유한 수신기, 공식 full-replace/ACK·통합 호가 정규화, 후보 ID 연결 보고서/파일 CLI를 추가했다. 수신 중단·부분 거절·시각/잔량 불량과 첫 호가 결측을 보존한다.
- KIS 비교기·주문/설정·기존 토스 REST 경로는 이번 단계에서 변경하지 않았다. 인증/실접속·운영 후보 전달/영속 저장은 미연결이다. TDD·독립 검토·전체 검증 근거는 현재 엔진 평가23차를 따른다.

## 2026-10-01 — research: 토스 웹소켓 관측 대안 검토(22차)

- 공식 AsyncAPI1.2.2의 국내 호가·100구독·통합 시장/LOSSY/초기 snapshot 없음·nullable 시각을 확인했다. 공개 문서 조회만 했고 인증/토큰/실시간 연결은 하지 않았다.
- 토스의 넓은 후보 관측과 KIS의 실제 진입 가격 검증을 결합하는 대안을 제안했다. KRX 전용 비교 계약은 바꾸지 않으며 토스 WS/후보 연결 구현과 자료 품질 검증은 남아 있다. 상세는 선정·진입 규약22차와 첫 수집 초안의 alternative_data_source_review 참조.

## 2026-10-01 — docs/research: 승인된 읽기 전용 운영 점검(21차)

- 실행 중 서비스/시작 인자와 소스·설정 지문, 서버 자원, 매수 중지 boolean, 기존 status/config GET의 허용 필드를 확인했다. 동일 호스트에서 직접 조회해 SSH는 필요하지 않았다.
- 운영 디스크의 gap 배분5%와 격리 작업본15% 차이를 발견했다. 기존 사용자 override를 보존하며 증액/동기화하지 않는다. 원응답·환경·자격증명·로그·계좌/거래 원문은 저장하지 않았다.
- [운영 준비 근거](docs/research/current-engine-operational-readiness-2026-10-01.json)에 출처와 시각·한계를 보존했다. 현재 관측 기능 미설치, 장중 BOOK 유량/실제 채널 등록·외부 앱 세션은 미확정. 제품 변경·배포/재시작·실수집 없음.

## 2026-10-01 — docs/research: 첫 관측 입력과 운영 점검 범위(20차)

- pilot 계산의 공개 KRX 비용/내부 자본 기준을 확정하고 실제 계좌 순수익에 필요한 조건을 분리했다. 계좌 미확정값을 연구 가정으로 몰래 대체하지 않는다.
- 순수 로컬 설정 병합으로0.7% 위험/18% 상한 등 허용 필드와 소스 지문을 확인했다. 기존 Runner는 시작 시 관측 설치만 지원하므로 읽기 전용 운영 점검의 필드와 한계를 구체화했다.
- 제품 코드/테스트는 변경하지 않았다. 운영 점검·설치·실수집·순수익 효과는 미실행/미측정. 초안 검증과 독립 소스 검토는 평가20차 참조.

## 2026-10-01 — feat: 가격 비교의 선택적 내부 자본 제약(19차)

- 기존 수동 예산 방식과 분리한 명시 capital_policy로 예약 전 자본 기록을 읽고 식별자·시각·내용 지문·산식을 검사한다. 실제 ask와 가격 상한 탐색에 현금/시장가/전략/선언 비중·위험 조건을 각각 적용한다.
- 동일 수량 한도 초과는 unknown이며 회피 손실로 집계하지 않는다. sizing 손절과 실제 가격 비교 손절을 구분한다. 실제 실행 설정/증권사 여력/체결 재현은 주장하지 않는다.
- 신규42개/관련272개 합성 검증 통과. 전체 검증·독립 리뷰와 한계는 평가19차 참조. 원장→CLI→고정 시점 bid 평가 연결 및 입력 무변경 확인. 기본 비활성·실수집/주문/설정/운영 변경 없음.

## 2026-10-01 — feat: 주문 예약 이전 자본 근거의 선택적 기록(18차)

- 현재 주문의 pending 등록 전에 허용된 내부 자본 스칼라만 복사하고, 등록 뒤 기존 관측 경로에서 원장에 보존한다. 현재 주문 자신의 예약을 이중 차감하지 않도록 시점·식별자·원천·해시를 함께 남긴다.
- 현금 비용 여력과 전략 명목금액 잔여를 분리했다. capital_budget 자동 채움·새 매매 조건은 없고, 부재/비대상/복사 실패 시 주문 흐름은 유지된다. 원장 중첩 필드 허용 목록으로 계좌번호 등 추가 자료 저장을 거부한다.
- 신규15개/관련108개/표준 전체2,812개 통과(2 xfailed·기존 경고1), 독립 critical 리뷰 P1/P2 없음·격리 위반0. 실제 수집·계좌/API 조회·설정/서비스 변경 없음. 범위와 남은 해석 규약은 평가/선정·진입 규약18차 참조.

## 2026-10-01 — fix/research: 시장가 수량 한도 보존과 자본 원천 확인(17차)

- 최소3주 보정에 기존 시장가 수량 상한을 적용해, 자금 여력상2주인 주문이 다시3주로 늘어나는 경로를 수정했다. 상한 안의1~2주와 후속 위험 상한은 유지한다. 전략/예비현금/위험 임계값은 변경하지 않았다.
- 합성 회귀10개 중 수정 전4개가3주≠2주로 실패했고 수정 후 관련83개가 통과했다. 독립 critical 리뷰 P1/P2 없음. 전체 검증과 범위는 평가17차 참조.
- [자본 준비 증거](docs/research/current-engine-capital-readiness-2026-10-01.json)에 허용된 과거 내부 자산 집계3개·자본 제약4가정·출처와 한계를 남겼다. 실제 계좌 적용 비용/봇 전용 자본/결정별 예산을 확정하거나 운영에 적용하지 않았다.
- 첫 수집 초안의 로컬 소스 지문을 갱신하고 자본 확정값은 null로 유지했다. 원본 거래 상태 파일·자격증명은 복사/수정하지 않았다.


## 2026-10-01 — research: 첫 수집 초안과 비용 자본 용량 조건

- 한 구간의 후보/호가/15분 가격 대리치 비교를 위한 study·manifest 검토 초안을 추가했다. 실제 날짜·계좌 비용/자본·실행 설정·세션/등록 근거와 경로는 null이며 실행 가능한 사전등록본이 아니다.
- 공개 KRX 참조 비용과 실제 계좌 적용을 구분하고, 합성100만원/110만원·과거 현금비율을 실제 자본으로 대체하지 않았다.
- 합성호가5000건 저장/복원으로 자원 산술을 확인했다. 제안5만 레코드/64MiB는 실제 수신량·호스트 여유 확인 전 확정값이 아니며 후보 수 제한과 전체 기록량을 구분한다.
- 미확정 초안 거부·별도 합성 입력 형태·소스14개 지문을 확인했다. 제품 코드/테스트 변경·실제 수집·운영 변경·실수익 판정 없음. 자세한 조건과 검증은 정본/규약16차 참조.

## 2026-10-01 — feat: 명시 Runner 관측 설치와 종료 연결

- study 지문에 비용/시점/평가/capture 전체 계약을 고정하는 manifest와 기본 비활성 Runner 옵션을 추가했다. 초기 입력 오류는 설정·자격증명 초기화 전에 거부하며 정지 feed에 같은 버퍼/원장을 연결한다.
- 첫 스캔 입장 구간, 마감 후 기록 거부, 독립 관측 타이머, 즉시 중단 사유 고정, 태스크 취소 전 원장 종료를 연결했다. 후보 구독만 종료하고 기존 운영 수요·미확인 슬롯은 유지한다.
- 설치 지연/실패/취소·clock 역행·구독 대기/전송 경쟁을 합성 검증했다. 실제 연구 입력 확정·운영 설치·수집·주문·매수 재개·순수익 개선은 완료하지 않았다. 이 옵션은 주문 없는 실행 모드가 아니다.
- 자세한 계약/검증 결과는 현재 엔진 평가 및 선정·진입 규약15차를 따른다.
- 검증: 신규52개·관련316개·전체2,787개 통과(2 xfailed/기존 경고1), 독립 리뷰 지적 수정 후 P1/P2 없음. 최종 테스트 운영 상태/외부 네트워크 접근0. 변경/신규40파일 정적 검사와 원본 설정 지문 확인. 미커밋·미병합·미배포.

## 2026-10-01 — research: 비용 참조 대조와 실수집 준비 판정(14차)

- 공개 BanKIS 수수료표의 KRX/NXT 열과 현행 buy/sell 기본 모델의 차이를 기록했다. 실제 API/계좌 요율은 미확정이며 운영 기본 비용과 과거 원장을 수정하지 않았다.
- 연구 JSON에 12개 비용 산술 사례와 기존 CLI 4개 합성 입력/출력·출처·소스 지문을 보존했다. 정수 가격 전수 산술로 상한을 별도 대조했다. 실수익/성과 자료가 아니다.
- Runner의 관측 설치·고정 종료/중도 incomplete 연결이 아직 없음을 확인하고 다음 최소 연결 범위를 규약/인계에 명시했다. 제품 코드 변경·실제 수집·운영 활성화 없음.

## 2026-10-01 — research: 첫 스캔 관측 모집단 고정(13차)

- 기본 all을 유지하고 명시 first 모드와 사전 규약 참조를 추가했다. 첫 후보 복사 전에 시도를 예약해 빈 결과/실패 뒤의 사후 재선정을 막고, 성공한 후보·Signal ID로만 관측을 연결한다. 비대상 order_ready는 손절 해석 전에 제외한다.
- scan의 첫 모집단 표기를 원장에 보존하고 두 입력 조립기가 first/all 혼합·first 중복·참조 누락을 거부한다. 첫 후보 전체를 남기므로 등록 부족과 미판단 후보는 unknown이다. 기본 미설치이며 전략/주문/구독 수량 설정을 바꾸지 않았다.
- 매수 중지는 브로커 제출 경계이며 order_ready 이전 pending/예약 변경을 막지 않는다는 점을 첫 수집안에 명시했다. 실제 비용·기간·자본·세션 근거 없이 운영 가능/수익 개선으로 승격하지 않는다. 신규24개·관련264개·전체2,735개 통과/2 xfailed/기존 경고1, 독립 리뷰 P1/P2 없음. 최종 검증은 평가 정본13차 참조.

## 2026-10-01 — research: 관측 원장 저장·복원과 연구 파일 고정(12차)

- `EntryObservationBuffer`에 기본 None인 저장 sink를 추가하고 `entry_observation_journal.py`를 구현했다. 원래 유한 메모리 한도를 보존하며, 호출 흐름은 복사/허용 필드 검사/유한 큐 투입까지만 한다. 파일 생성·순차 쓰기·동기화는 전용 writer가 담당한다.
- 명시 절대 경로의 새 파일만 0600으로 만들고 기존 파일/최종 심볼릭 링크를 덮어쓰지 않는다. 헤더·연속 관측·종료 기록에 해시를 연결하고 파일/행/큐 크기, 순서·개수·수집 경계 시각을 검사한다. 큐 초과/디스크 오류 뒤 저장 재개는 없다.
- 명시 close가 수집 종료 경계를 고정한다. 무봉인 파일은 불완전 prefix·정확한 결손 개수 불명이다. close의 파일 동기화 성공과 loader의 구조적 완전성은 구분한다. 종료 대기는 제한하며 멈춘 디스크가 default executor shutdown을 붙잡지 않는다.
- 기존 비교 CLI에 `--journal`, `--study`, `--evaluation-inputs`, `--max-journal-bytes`를 추가했다. 수집 전 넘긴 연구 파일의 정확한 바이트 SHA가 맞아야 읽으며 기존 오프라인 모드는 유지한다. 실제 수집/배포/전략 변경 없이 합성 검증했다. 신규31개·관련240개·전체2,711개 통과/2 xfailed/기존 경고1, 독립 최종 리뷰 P1/P2 없음. 최종 검증·한계는 평가 정본12차 참조.


## 2026-10-01 — research: 신규 후보 BOOK 관측의 선택적 구독 연결(11차)

- `quote_subscription.py`와 피드의 선택적 연결 경로를 추가했다. 기존 운영 채널과 후보 BOOK 소유권을 합산하고 보유/전략 요청을 먼저 배정한다. 운영 요구 자체가 한도를 넘으면 명시 상태로 남기며 목표 집합을 몰래 줄이지 않는다.
- 요청 전 슬롯 예약, 요청/ACK/첫 실수신 분리, 취소·거절·응답 불명 슬롯 보존, 같은 소켓의 원래 세대 귀속, monotonic 만료·공유 소유권·종료 경쟁 정리를 구현했다. 후보 PRICE는 매매 콜백으로 보내지 않고 운영 PRICE의 ACK+실수신만 REST 보완 제외 근거로 쓴다.
- 공식 공지의 appkey당 1세션·합산 41등록을 확인했다. 정확한 해제 성공 리터럴은 공식 자료에 없어 기본 허용 집합은 비웠다. 별도 검증 근거 없는 해제 응답으로 슬롯을 반환하지 않는다.
- 스크리닝 관측 실패는 원래 후보 처리를 보존한다. 불량 프레임·재연결 공백과 구독 기록/호가 연결 불일치는 평가 불명으로 남긴다. 기본 설치 없음, 주문·설정·배포 변경 없음. 검증 수치와 독립 리뷰는 평가 정본 11차 참조.


## 2026-10-01 — feat: 사전 고정 보유시간의 비용 후 호가 평가

- `entry_markout.py`와 기존 비교기/관측 조립기를 연결했다. 한 보고서에서 고정한 보유시간을 진입 호가 콜백 시점에 더하고, 그 시각 이후 첫 기록 KRX bid에서 같은 수량·비용으로 A/B를 평가한다. 고정 규약은 판단 전에 확정해야 한다.
- `fixed_horizon_bid_markout`을 기존 `common_policy_exit_proxy`와 분리했다. 실제 체결·현행 청산 정책 재생·계좌 순수익으로 승격하지 않으며, 회피 손실과 놓친 이익을 각각 표시한다. 첫 호가 불량/불명 시각·잔량 부족·세션 끝·미도래·버퍼 유실·혼합 입력을 검사한다.
- 실제 신규 후보 구독은 미연결이다. 기존 구독은 PRICE+BOOK을 운영 엔진에 전달하고 요청 완료를 ACK처럼 취급하는 경계가 있어, 단순 후보 추가 대신 채널 소유권·ACK·재연결 계약을 후속 과제로 확정했다. 운영 피드/스케줄러/주문·설정·서비스는 이번 단계에서 수정하지 않았다.
- 사용법과 남은 실제 자료는 현재 엔진 평가/선정·진입 규약 10차 참조. 합성 검증이며 실제 개선 수익률 결과는 없다.
- 검증: 신규 38개·관련 154개·전체 2,625개 통과(기존 xfail 2개·pykrx 경고 1개), 운영 상태/외부 네트워크 접근 시도 0. 독립 리뷰 승인·조치할 P1/P2 없음, 합성 CLI 입력 불변·별도 결과 종류 확인. 변경/신규 32파일의 문법/JSON/로컬 링크/비밀정보 패턴/공백 및 원본 설정 지문을 확인했다. 미커밋·미병합·미배포다.

## 2026-10-01 — feat: 실제 수량·손절 관측과 수신 정보 가격 진단

- RiskManager의 최종 pending 경쟁 검사·등록 뒤 생성한 OrderEvent에서 요청 수량과 참고 가격을 복사한다. 사이징 분모용 손절과 그 시점 급락 cap 포함 초기 손절을 구분하고, 주문 전송·체결은 관측하지 않았다고 표시한다. 관측기 없음/복사 실패/용량 초과가 주문 결과를 바꾸지 않도록 격리한다.
- 기본 엄격 시장시각 모드를 보존하고 `received_snapshot/received-v1`을 별도로 추가했다. 판단 전에 실제 수신한 고가를 목표로 삼는 새 조건의 진단이며 현행 ATR 목표가·실제 시장 고점·체결 수익의 재현은 아니다.
- 원래 버퍼 순서와 candidate/signal/quote ID로 최종 수량·손절·신호 이전 마지막 REST·주문 생성 이후 첫 기록 KRX 호가를 연결한다. 첫 호가 불량·관측 결손은 다음 호가로 대체하지 않는다. 자본/청산 정책은 사전 고정 명시 입력, 세션은 선택 호가 ID의 증거를 요구한다.
- 운영 버퍼·신규 호가 구독·파일 수집·주문·설정·배포는 추가하지 않았다. 실자료 수익은 미측정이다. 규약과 검증 결과는 현재 엔진 평가/선정·진입 규약 9차 참조.
- 검증: 신규 38개·관련 116개·전체 2,587개 통과(기존 xfail 2개·pykrx 경고 1개). 최종 테스트의 운영 상태/외부 네트워크 접근 시도 0. 독립 코드 리뷰 승인, 합성 CLI 평가 가능 1건/unknown 1건/완전 순손익 null. 변경/신규 30개 파일의 문법·JSON·링크·비밀정보 패턴·공백 검사 및 원본 설정 2개 지문 불변 확인. 미커밋·미병합·미배포다.

## 2026-10-01 — feat: 가격 비교용 후보·호가 관측 접점

- 기존 스크리너의 반환 후보 전체, 재사용 REST 현재가 응답, SignalEvent ID와 emit 결과, 기존 WS 호가를 기본 비활성 관측 접점으로 연결했다. 주입형 유한 메모리 버퍼이며 파일 수집기·설정·서비스를 설치하지 않았다. 추가 조회/구독/LLM/주문 없음.
- KRX/NXT 호가의 최우선 잔량 매핑을 4/14(2호가 가격)에서 공식 23/33으로 수정했다. TR·원문 HHMMSS·수신 UTC 시각·프레임 건수를 보존하며 날짜 없는 원천시각은 추정하지 않는다. 기존 Event.timestamp와 가격/주문 판단은 유지한다.
- 비교 CLI에 `--observations`를 추가했다. 명시된 평가 세대·비용·정책과 후보 ID가 일치하는 별도 평가 입력만 결합한다. 미선정 후보도 unknown으로 남기며 관측 예외/용량 초과가 있으면 완전한 비교로 취급하지 않는다.
- 신호 방출을 baseline 승인으로 바꾸지 않는다. REST 고가에는 원천 시각이 없고 신규 후보의 WS 구독도 없어, 이번 관측 접점만으로 실제 수익 효과를 계산할 수 없다. 실효 손절·최종 수량·자본 상한의 정책 재생은 미구현이다. 검증 결과는 평가 정본 8차 참조.
- 검증: 신규 22개·가격 비교 관련 78개·전체 2,549개 통과(기존 xfail 2개·pykrx 경고 1개), 테스트의 운영 상태/외부 네트워크 접근 시도 0. 독립 리뷰의 후보 관측 이전 판단 연결 문제를 수정하고 재검토했다. 미커밋·미병합·미배포 상태다.

## 2026-09-30 — feat: 주문 없는 가격 조건 비교 계산기

- `src/analytics/entry_price_shadow.py`와 `scripts/compare_entry_price_shadow.py` 추가. 명시 JSON 입력만 읽어 동일 수량 A/B, 비용 차감 목표 공간, 실제 net 손절 위험, 정수 원 가격 대리치 상한을 계산한다.
- 기존 FeeCalculator/planned_risk 재사용, 비용 이중 차감 방지. 당시 자료 시점·호가 신선도/잔량/세션·공통 예산·버전·중복 입력 검증, 결측은 unknown으로 보존한다.
- 완결된 동일 정책 청산 대리치에서만 회피 손실/놓친 이익을 계산하고 부분집계와 전체 결과를 구분한다. 계좌 수익/자동 승격/실거래 주문 기능은 없다.
- 합성 입력 테스트와 규약 7차 사용법 추가. 실시간 엔진·운영 설정·주문·서비스 무변경.
- 검증: 신규 56개·전체 2,527개 통과(기존 xfail 2개·pykrx 경고 1개), 운영 상태/외부 네트워크 접근 시도 0. 독립 리뷰의 오래된 고점 입력 문제와 자체 점검의 공백 중복 우회를 회귀 테스트로 수정하고 재검토했다.

## 2026-09-30 — research: 현재 엔진의 순수익 개선 방법 구체화

- 장중 직접 진입과 전용 갭 전략의 조건 차이를 확인했다. 장중 목표폭/손절폭 산식의 R/R은 정상 범위 1.875~2.0으로 1.5 미만 차단 조건에 걸리지 않는다. 소스 산식 격리 확인 10,000개 입력에서 차단 0이며 성과 시험은 아니다.
- 같은 후보·판단 시각·청산·수량에서 비용을 반영한 매수 가격 조건 하나를 비교하는 개선안을 정리했다. 당시 목표 공간과 실제 손절을 사용하고, 미진입 기회비용·현금 증가·계좌 위험을 포함한다. 목표 도달 확률을 점수로 대신하지 않는다.
- 손절·수량 정합과 수익 포지션 이월 판단은 후속 별도 비교다. 제품 코드·운영 설정 변경 없이 평가 정본과 인계에 제안만 반영했다.

## 2026-09-30 — research: 수익 목적 재확인·동일 진입 청산 대조

- 최종 목적(실제 계좌 비용 차감 수익·위험·KODEX200 기회비용)을 CLAUDE 머리에 명시했다. 최근 완료 갭 거래 9건의 동일 진입 D0/D1 평가로 개선 우선순위를 판단했다.
- 실제 순손익 평균 −2.104%, D0 평가 −1.187%, D1 평가 −3.362%(기록 비용 동일 차감). D0는 평균 0.917%p 개선했지만 D1은 6건 악화·3건 개선으로 평균 1.257%p 악화했다. 실제 가격 손익 −1.881%, 기록 비용 0.223%로 비용 제거만으로는 수익 전환이 안 됐다.
- 실제 당일 청산 7건은 D0에서 평균 0.221%p 개선했으나 전부 평가손실이다. 후일 청산 2건은 D0 이익→실제 손실이었다. 당일 청산과 익일 이월을 구분하며, 손절 완화의 효과나 실행 권고로 일반화하지 않는다. 갭 경로의 선정·진입 후 지속성 검증을 우선한다.
- 전일 종가/당일 시가 대비 진입가의 위치는 설명 자료다. D0/D1은 종가 평가이며 자본 재사용·슬롯·정확한 시각의 벤치마크·미청산 포함 계좌 수익을 재현하지 않았다. 과거 혼합 버전의 완료 9건만으로 현재 전체 엔진을 판정하지 않는다.
- 공개 가격 63행과 공식 PDF 단가 48/48개를 대조하고 비용/슬리피지 민감도를 확인했다. 원계좌 자료·제품 코드·전략·설정·주문·서비스 변경은 없다.

## 2026-09-30 — research: 현재 엔진의 선정·심의·주문 연결 범위 확인

- 분석 파일52개 재대사, 이전 캡처와 지문 동일. PIT1,334행은SEPA/VCP/RSI2, 최근 TCA BUY10은gap이어서 같은 전환율 분모로 합치지 않음. 8건은 당일 첫 팀심의보다 체결관측이 앞서고 나머지2건 선행심의는HOLD. 다른 AI/전일 영향 부재로 일반화하지 않음.
- 심의ID246개 모두일별CF112행에 연결. 다중심의66행, BUY/비BUY혼재9행. team_hold6행은SELL심의를 포함(3행전부SELL)해 기존 가상성과의HOLD는순수추천집단이아님. 팀producer는상위5후보+보유재평가이며 execution_state=candidate만으로신규후보판정금지.
- 후보/계획ID와내부주문UUID/브로커주문번호/체결귀속의지속연결공백확인. EntryPlan shadow는앞선게이트·양수사이징·계획보유신호만관측하며passed도브로커접수를뜻하지않음.
- 공식KRX호가규격+합성입력으로WebSocket잔량이2호가가격필드를읽는결함재현. 현재Quote소비콜백배선미확인,별도체결가/REST매도호가경로와구분하며실제손실원인으로단정하지않음. 제품코드미수정.
- 정본평가/규약과 `current-engine-trace-coverage-2026-09-30.json`에집계·원천지문·재현입출력보존. 분석·문서만,주문/설정/DB/서비스/관측기설치없음.

## 2026-09-30 — research: 연간 공식 기준 확보·실시간 선정/진입 평가 규약

- 2025-09-30→2026-09-29 공식 관측241개/240구간 확보. KOSPI200 가격+129.553%, KODEX200 종가+130.902%, 공식 세전 NAV 분배금 재투자 누적 계열 재기준화 약+133.277%(반올림 포함). 시장 종가241개 독립 공개 원천 일치. 투자자 세후/비용 차감 수익이나 계좌 총수익은 아님.
- 연간 제외 구성은 새 수집19응답 뒤429, 한 번 재시도도 실패해 중단. 당시 비중·기업행위 없는 연간 반도체 제외 수익은 산출하지 않음. 기존 단기5구간 결과 유지.
- TCA19행 재계산: BUY10건 모두gap_and_go/시장가, 기준가 대비 비용평균9.765bps. SELL9건은gap7/sepa2/지정가로 모집단이 달라 주문유형 우열 비교 불가. 탐지 지연은 거래소 체결 지연이 아님.
- `current-engine-selection-entry-protocol-2026-09-30.md` 초안: t0 전체 후보·선정 고정, 동일 종목/초기 자본의 최초진입 vs 현행조건 대기, 확인된 현금유지와 관측불명 분리. 주문 없는 기록 무결성 점검을 제안하되 구현·설치·실행하지 않음.
- 정본 `current-engine-evaluation-2026-09-30.md`, 연간 공개 CSV와 비식별 `current-engine-annual-execution-evidence-2026-09-30.json` 추가. 코드/설정/주문/서비스 변경 없음. 계좌 입출금·29건 독립 체결 대사·연간 제외 수익 미완료.

## 2026-09-30 — research: 체결 품질 의미 정정·반도체 제외 단기 가격 진단

- 후속 측정 정본은 `docs/research/current-engine-evaluation-2026-09-30.md`. 집계/출처는 `current-engine-measurement-followup-2026-09-30.json`, 공개 바스켓 입력은 `current-engine-benchmark-pilot-inputs-2026-09-30.csv`.
- sync_estimated29건은 모두 가격 추정이라는 뜻이 아니다. 실제 KIS 체결에도 이유 미보존→aggregate sync_detected 경로가 있다. 가격·수량·주문 귀속·탐지/체결시각을 분리해 평가한다. 최근9건은 보조 원장과 금액/수량/청산일 정합·손익±1원, 그중sync2건 손익 일치. 독립 증권사 명세 검증0, 입출금 부재로 계좌 총수익 미확정.
- 정확한 KIS 기간별 일봉 명세상 요청값1은 원주가다. 현 코드의 수정주가 주석과 불일치하며 현재 종가 원장을 분배금 포함 총수익으로 해석하지 않는다. ORD_TMD도 공식 필드명은 주문시각이다.
- 6날짜×2ETF 공개 구성 1,344행 확보. 09-18종가→09-29종가 5구간, 201개 주식 평가액 재구성은 공식 KOSPI200 가격지수와 각일0.001%p 이내 일치. 두 종목 제외199개·반도체 대리집합 제외197개를 계산. 09-23 지수+1.152%에도199개 중135개 하락,09-28 지수−3.271%에도151개 상승. 연간 성과 또는 엔진 우위로 일반화하지 않는다.
- 같은 구간 ETF 시장가격과 기초 가격지수의 수익 차이는 NAV에도 남아 배당/권리/평가 원인 확인이 필요하다. 전 기간/총수익·개별 기업행위 검증 미완료. KODEX200 원래 목표·매수 중지 유지.
- 문서·공개 연구입력·비식별 집계만 변경. 운영 코드/설정/주문/서비스·원본 캐시 무변경, DB·증권사·자격증명 미사용.

## 2026-09-30 — research: 현재 엔진 평가 대상과 측정 증거 정비

- 사용자 후속 승인: 현재 엔진의 다중 소스 종목 선정·실시간 진입, 버전 변화·하락장·반도체 집중을 구분해 평가. 기존 H1~H3 기각 기록은 유지하고 현재 전체 엔진에 대한 일반화는 제한한다.
- 정본 `docs/research/current-engine-evaluation-2026-09-30.md`, 집계·입력 지문 `current-engine-evaluation-evidence-2026-09-30.json`, 공식 공개 구성 자료 조회 증거 `current-engine-benchmark-source-2026-09-30.json`.
- 09-30 20:30 원장264행/포함252: 3~6월243 +9월 gap9. 전일 대비 추가1/삭제0, 공통 행 주요 손익 필드 변경0. 추정 청산29건 제외223건 평균 초과−1.096%. 현재 전체 엔진 성과 판정 불가. 실제 체결/입출금 대사는 미완료.
- 일일 자산148개 중6개 구성 합계 불일치(역산 생성 형태), 팀 원장 중복제거246건 모두candidate/진입계획ID 없음, 진입 config_hash의 범위·캐시 한계 확인.
- 삼성 공식 날짜별 PDF 바스켓5날짜 확인: 두 종목 표시 비중 합2025-09-30 37.55%→2026-09-29 61.45%. 현재 시세 필드 혼합·평가일/가격 원천 차이 때문에 제외 벤치 수익 계산은 미실행.
- 별도 feature 작업공간의 문서·집계만 변경. 운영 checkout/설정/킬스위치/서비스 변경0, DB·증권사·운영 자격증명 미사용. 공개 삼성 자료는 무로그인 읽기 전용 조회. 코드 구현/배포/매수 재개 없음.

## 2026-09-30 — docs: 전략 판단 마무리 인계 (매수 중지 유지, 연구 중단)

- **지시**: 추천안 2 승인("ㄱㄱ") — 매수 중지 유지, H4 미착수. 정본 `docs/operations/claude-handoff-2026-09-30.md`(현재 상태·확정 결론·하지 말 것·남은 결정).
- CLAUDE.md 머리를 13:00 상태로 갱신, 모니터링 체크포인트에 '매수 중지 상태' 관측 항목 추가(20:30 원장 2회차·BacktestGate 원천·needrestart 제외 확인·재부팅 후 점검).
- 남은 사용자 결정: 새 커널 재부팅(장 마감 후 권장), H4 착수 여부. 코드·설정·운영 변경 0.

## 2026-09-30 — research: H3 가치·퀄리티 기울기 — 기각 (연구 전용)

- **지시**: 추천 방향 승인("ㄱㄱ") — 매수 중지 유지 + H3 검증. 사전 등록 `index-plus-program-2026-09.md` §3-3(`0f96d8b`, 결과 전). DART 수집은 coordinator 가 키를 환경변수로만 읽어 실행(808사 FY2015~2025, `fnlttMultiAcnt` 216회, 오류 0 — `scripts/research/dart_fundamentals.py`). 백테스트·문서는 작업자(Claude Opus 5.5, 요청 opus/high), coordinator 가 원자료로 평균·t·절반·CAGR·전후 분해 독립 재계산 일치 확인.
- **결과** `index-plus-h3-2026-09.md`: 2016-04~2026-09 125개월. 1차(포지션 동일 가중 KOSPI200 초과) −0.67%/월, t=−6.45, 4기준 전부 미달. 2차 CAGR H3 +18.23% > B(같은 200 시총가중) +13.35% > KS200 +15.13% 통과 — 그러나 H3−B +0.35%/월(t 1.70)은 유의하지 않고, 2024-03 이전 96개월 −0.01%, 이후 29개월 +1.52%(t 2.15). 그 시점은 금융업 76종목(DART FY2023 부터만 자료)이 유니버스에 들어온 때이자 밸류업 랠리 — 지속 엣지 근거로 보지 않음. 강건성 4종 전부 1차 미달.
- 자료 한계: DART 다중회사 API 는 FY2015 부터, 정정 공시는 정정 접수일 사용(현대차 2022-02·기아 2021-12 부터 편입), 금융업 FY2023 부터, 근사 시총(현재 주식수), 생존 편향. 미래정보 시험 6건·변이 5종 검출.
- 운영·`src/`·설정·주문 변경 0.

## 2026-09-30 — ops: needrestart 봇 제외 · 운영 tca.jsonl 시험 행 제거

- **지시**: 사용자 "ㄱㄱ"(운영 2건 → H3). 11:4x KST.
- `/etc/needrestart/conf.d/qwq-ai-trader.conf`(`$nrconf{override_rc}{qr(^qwq-ai-trader\.service$)} = 0`) 설치, `needrestart -r l -v` 로 eval 확인. 저장소 사본 `scripts/service/needrestart-qwq-ai-trader.conf`. 봇 재시작 0(PID3875500 유지). `Automatic-Reboot` 는 원래 미설정. needrestart 가 새 커널 재부팅을 권고 — 사용자 결정.
- 운영 `~/.cache/ai_trader/tca.jsonl` 의 09-21 10:37 합성 기록 2행(005930 `o1`) 원자적 제거(20→18행). 원인은 pytest 격리 결함이 아니라 pytest 밖 재현 스크립트가 체결 경로를 호출한 것(가드는 `io.open` 기준이라 `Path.open` 도 막힘). 코드 변경 없음, runbook 에 규칙 추가.
- 주문·전략·위험 설정·킬스위치 변경 0.

## 2026-09-30 — research: 현재 엔진 B — 손절(고정 vs 진입 ATR) × 유니버스 (연구 전용)

- **지시**: 현재 엔진 기준 B("ㄱㄱ"). 사전 등록 `docs/research/current-engine-b-2026-09.md` §1(커밋 `4225854`, 결과 전).
- 운영 유효 설정 SEPA ladder/current, 2019-06~2026-09. `atr_entry`(진입 전 봉 ATR×2, 4~8% 진입 시 고정) vs 운영 고정 5%. 백테스터의 `atr_dynamic` 은 당일 봉 ATR 로 당일 손절을 판정하는 미래정보라 제외.
- **개선은 통과, 엣지는 미달**: 대형 60 +0.35%(t 1.29) vs +0.18%, 중형 391 +0.19% vs +0.18%. 손절 비율 −14pp, MDD 절반 가까이 감소, 계좌 +49→+75%. 그러나 전 셀 뒤 절반·2024~26 음수, t<2 — 사전 등록대로 "덜 지는 것", 운영 변경 권고 없음.
- `scripts/research/long_window_excess.py` 에 `--stop {fixed,atr_entry}` 추가(백테스터 파일 무변경, 인스턴스 함수만 교체). 운영·`src/`·설정 변경 0.

## 2026-09-30 — research: 현재 엔진 실거래 손실 분해 (문서만)

- **지시**: "우리 기존(현재) 돌고 있는 엔진이 중요" → 현재 엔진 기준 분석 A. 정본 `docs/research/live-loss-decomposition-2026-09-30.md`.
- 초과손실 −907만의 94%가 손절 청산 92건(건당 −4.25%). 트레일링 45건은 +352만. 당일 손절 31건. 2026 시장 일 σ≈3.5%(KODEX200 ±8~11% 일 8회, 07-31 +24.2% 는 실제 움직임 가능성 높음)에서 고정 손절 3.5~5% 는 1~1.4σ — 소음 손절. 수수료(0.23%)·슬리피지(0~0.25%)는 원인 아님.
- 다음 검증: 현재 엔진 설정으로 `atr_dynamic` vs `live_policy` 손절, 대형주 유니버스.
- 부수 발견: 09-30 06:13 우분투 자동 보안 업데이트(`needrestart`)가 봇을 두 번 재시작(장 전, ERROR 0). 운영 `tca.jsonl` 에 09-21 시험 기록 2행(격리 누수). 코드·설정·운영 변경 0.

## 2026-09-30 — research: index-plus 프로그램 H1·H2 — 둘 다 기각 (연구 전용)

- **지시**: 사용자 "어떻게 하면 KODEX200 을 이길 수 있을지 … 제안해준 순서대로 가보자", 운영 현금의 KODEX200 이동은 반대(유지). 사전 등록 `docs/research/index-plus-program-2026-09.md`(H1 `3b7616f`·H2 `31689b5`, 각 결과 전 커밋).
- **H1 지수 오버레이(MA200 추세·변동성 타게팅·둘 다)** — `index-plus-h1-2026-09.md`: Yahoo ^KS11 2001~2026-09, 지수 보유 CAGR +11.07%·Sharpe 0.57 을 셋 다 수익률·Sharpe 모두 못 이김(3등분 0/3). 2009~2016 박스권 추세 필터 −0.65%/년. 스크립트 `scripts/research/index_overlay_h1.py`, 시험 3건(미래정보 변이 2종 kill).
- **H2 대형주 모멘텀(거래대금 상위 100 중 12-1 모멘텀 상위 20, 월 1회)** — `index-plus-h2-2026-09.md`(작업자 Claude Opus 5.5, 요청 opus/high): 2015-08~2026-08 포지션 초과 −0.50%/월(t=−1.24), 4기준 전부 미달, 계좌 CAGR +3.43% vs KOSPI200 +14.24%. 강건성 5종 전부 음수(3종 t≤−2). 진단: 같은 유니버스 동일 비중 −0.85%/월(t=−6.55) — 대형주 집중 지수 대비 크기 역풍이 지배. coordinator 가 원자료로 평균·t·절반·3등분·계좌 CAGR 독립 재계산 일치 확인. 자료 제약: KRX 로그인 없어 시점 상장 목록·과거 시총 불가 → 현재 상장 808종목(생존 편향), 가격 Naver 수정주가 2014-07~, 거래대금 Yahoo.
- 운영·`src/`·설정·주문 변경 0. KIS 무접촉.

## 2026-09-30 — research: 장기 구간 SEPA 단독 vs KODEX200 (포지션 단위, 연구 전용)

- **질문**: SEPA 계열이 어느 국면에서든 포지션(왕복) 단위로 KODEX200 을 이기는가(`review-recs-127-status` §3). 정본 `docs/research/long-window-sepa-vs-kodex200-2026-09.md`.
- **실행**: 2019-06-05~2026-09-23(1,794 거래일), SEPA 단독·risk 사이징·`live_policy`·`live_weighted`, 청산 {ladder, channel} × 보유 {current, extended, none} **6셀 전부**. 유니버스 g1 391종목(현재 상장 중형주, 편향이 덜한 쪽) + 민감도 하드코딩 60종목 2셀. OHLCV pykrx(KIS 무접촉), KODEX200 FDR 069500, 국면·보조 벤치 Yahoo ^KS11. 셀당 9~10분·RSS 약 420MB, `nice -n 19` 순차 실행.
- **결과**: 포지션 단위 KODEX200 초과 평균 −0.79%~+0.41%(t −1.69~+0.65), 중앙값 −3.0~−5.2%, 이긴 비율 22~36%, 상위 3건 제외 −1.39~+0.02%. 연도 48칸 중 |t|≥2 는 3칸(전부 음). MA200 아래 진입은 6셀 모두 양이나 t≤1.56. 계좌는 전 셀 KODEX200(+387%)에 크게 열위(노출 13~27%). 60종목(사후 선택 편향 큼)도 t≈1, top3 제외 음수. → **편향 유니버스에서도 엣지 미입증, 이기는 국면 확인 안 됨.**
- **자료 점검**: 069500 이상봉 2026-03-04(−12.5%, ^KS11 −12.1% 와 일치)·07-31(+24.2%, 오염) — 07-31 을 진입·청산 기준으로 쓴 포지션 0건. 수정주가 의심 3종목 무보정.
- 새 파일: `scripts/research/long_window_excess.py`(prep/cell/report, 원장 `position_row` 와 같은 지표), `tests/test_long_window_excess.py`(2건), `results/long_window_sepa_2026-09/`. `scripts/backtest_strategies.py`·`src/`·설정·운영 변경 0. 캐시는 `~/.cache/ai_trader/backtest/` 에만 추가(g1 파일 무변경).

## 2026-09-30 — research: 리뷰 권고 1·2·7 검증 현황 (문서만)

- **지시**: 매수 중지 뒤 "권고 1·2·7 을 백테스트로 먼저 검증" 승인. 정본 `docs/research/review-recs-127-status-2026-09-30.md`.
- 권고 1·2 는 09-13 2×2×2 A/B 로 이미 검증 — 개선 셀 없음, 전 셀 KODEX200 대비 −20~−165pp(청산·보유 축은 F2·F8 수정 전 계산이라는 단서 유지).
- 권고 7: 실거래 원장 251건 전부 20일 변동성 >25%(중앙값 55.6%) 진입, 234건(93%)이 KOSPI MA50·MA200 위 — 그 국면 초과 −1.76%(t=−4.04). 손실이 강세 국면에서 났으므로 레짐 게이팅으로는 줄지 않고, 다른 국면은 표본 0 으로 실거래 검증 불가.
- 남은 실험(2019~ 장기 구간, 포지션별 KODEX200 초과)은 사용자 결정 대기. 코드·설정·운영 변경 0.
- 부수 관측: 00:52 Yahoo ^KS11 의 09-29 행이 NaN(미보완 당일 행) + KS11 09-17 정지 → `load_kospi_history`(end=09-29) 가 PR #106 대로 두 원천 모두 제외. 09-30 20:30 BacktestGate 전에 Yahoo 가 보완되는지 확인 항목.

## 2026-09-30 — ops/chore: 사용자 D 결정 5건 반영 · OOMScoreAdjust · KR 신규 매수 중지

- **지시**: 사용자 "OOMScoreAdjust -500 적용 하고 D항목에 대해 진행해보자", 이어 "계산할 때 펩트론 종목은 예외로 하고 해야해". 결정: D1 신규 매수 중지, D2 배포 스크립트 예외, D4 Toss 퇴역, D5 설계 B 보류 유지(사용자: "시장이 좋지 않아 그런 것 아닌지" → 원장은 같은 기간 KODEX200 대비라 시장 방향이 이미 빠진다 — 보유기간 벤치 평균 +1.28% vs 봇 −0.38%, 3월 하락장에서도 −0.39%p).
- **OOM (운영, 00:1x)**: 설치 unit `/etc/systemd/system/qwq-ai-trader.service` 에 `OOMScoreAdjust=-500`(백업 후 `install`) → `daemon-reload` → 실행 중 PID3811677 에 `choom -n -500` 즉시 적용. **재시작 0**. oom_score 723 → 390 — Claude 세션(ccd-cli ~700)·pyright(~698)·MCP(~674) 보다 뒤. 저장소 `qwq-ai-trader.service` 사본도 동기화.
- **D1 (운영, 00:32)**: `~/.cache/ai_trader/KILL_SWITCH_KR` 생성(사유 기록) — KR 신규 매수만 차단, 청산·손절 허용(`kill_switch.check` 로 buy False / sell True 확인). 재시작 불필요. **펩트론 확인**: 원장 263행 중 087010 은 0행 — 원장은 청산 완료 포지션만 세고 펩트론은 `strategy=manual` 이라 매도해도 `manual_entry`(`excess_return.py:208`, 설계서 135행)로 제외된다. 따라서 −1.66%/t=−3.98 은 이미 펩트론 제외 값.
- **D2 (`scripts/deploy/local_deploy.sh`)**: 청결 검사가 ` M config/evolved_overrides.yml` 한 줄만 허용하고, 그 수정이 있으면 대상 커밋이 그 파일을 바꾸는지(`git diff --quiet HEAD <SHA> -- …`) 확인해 바꾸면 중단한다. 사본 스크립트·매 배포 승인 불필요. 시험 4건 추가(허용·보존 / 다른 파일 2종 중단 / 대상 커밋 충돌 중단), 변이 3종(허용 제거·충돌 검사 제거·허용 범위 config 전체로 확대) kill.
- **D3 (평문 sudo 비밀번호 — 공개 저장소)**: CLAUDE.md 3·runbook 5·virtual-office 1·tools/office/README 1·`.claude/settings.json` 허용 규칙 3(같은 명령, 비밀번호만 제거)·`scripts/llm_migration_monitor.py`(`sudo -n`, 입력 제거). 평문 비밀번호 문자열 `git grep` 0건. 서버 확인: ubuntu 는 NOPASSWD sudo·계정 비밀번호 잠김(`passwd -S` → L)·`sshd` PasswordAuthentication no — 공개된 값으로 이 서버에 접근·권한 상승 불가. 같은 값을 다른 곳(WSL 등)에서 쓰면 그쪽 교체는 사용자 몫. git 이력 재작성은 하지 않는다.
- **D4 (운영)**: `qwq-toss-observer-retention.timer` disable --now(매일 19:00 `observer_retention_incomplete` 실패 중, 만료 원장 삭제는 한 번도 실행 안 됨). 서비스·타이머 모두 disabled/inactive, 원장 `/var/lib/qwq-toss-observer`(732K)·코드 보존.
- **D5**: 설계 B 보류 유지 — 재개 조건 ①(매수 재개 표본)은 형식상 09-29 성립했으나 D1 로 매수 중지, ④ 동기화 추정 행 11.5%(<20%) 불성립.
- **독립 리뷰(Claude Opus 5.5, 요청 opus/high — 같은 공급자): APPROVE, P0/P1 0.** P2 처분 — ① CHANGELOG 가 비밀번호 앞부분을 다시 싣던 문구 수정 ② `-x` 제거 변이 미검출 → 추적 중인 `config/evolved_overrides.yml.orig` 수정 사례 추가(변이 kill) ③ `llm_migration_monitor.restart_bot` 이 returncode 무시하고 항상 True → `returncode == 0`. 참고(결함 아님): fetch 중 봇이 overrides 를 처음 쓰고 대상 커밋도 그 파일을 바꾸면 checkout 거부 → 롤백 재시작 후 exit 1(안전 쪽 실패).
- 주문·전략·위험 설정·`.env` 변경 0 (킬스위치 파일 1개 추가는 D1 결정).

## 2026-09-29 — ops: main `bb03aa3` 배포 (PR #106 + #107), 23:28 KST · 22:21 OOM 재시작

- **지시**: 사용자 "두 PR 머지하고 운영배포까지 가자, overrides 보존 승인". #106 head `80100f1` verify 통과 → 병합 `36d77c6`. #107 은 CHANGELOG 맨 위 충돌(양쪽 새 항목 유지)을 main 재병합 `8b116c6` 으로 풀고 verify 통과 → 병합 `bb03aa3`.
- **배포 전 발견 — 22:21 OOM 재시작**: 운영 PID 가 20:47 의 3746308 이 아니라 3770294(22:21:54 기동)였다. journal: `A process of this unit has been killed by the OOM killer` → `status=9/KILL` → `Scheduled restart job, restart counter is at 1`. 커널 로그 `claude invoked oom-killer … global_oom` — dbus-daemon·user systemd 를 먼저 죽이고 봇(메모리 피크 432MB)까지 죽였다. RAM 3.8GB 호스트에 Claude 세션 2개(ccd-cli 각 ~250~300MB)·pyright LSP(~286MB)·MCP 서버 다수가 기동하던 시각. 장외(세션 closed)·pending 없음이라 거래 영향 없음, 재기동 로그 정상. 원인 해소(상주 플러그인·LSP 축소, 봇 `OOMScoreAdjust` 등)는 사용자 결정 — 이번 배포에선 변경하지 않았다.
- **사전 점검 (23:26)**: pending `[]`, 부하 0.22, 운영 checkout `72ba30a` + overrides 1줄(수정 09-26 00:00 < 기동, 대상 커밋 무변경), 보호 지문 기록, 킬스위치 0.
- **배포**: 청결 검사 한 줄만 `grep -vxF " M config/evolved_overrides.yml"` 로 좁힌 사본으로 `bb03aa3` → rc=0, `[완료] 배포 bb03aa3 (이전 72ba30ac5337)`. 운영 verify **2449 passed / 2 xfailed**(78초), 격리 0, 자동 롤백 없음. 새 **PID3811677** 23:28:22 기동, 운영 checkout main 복귀(overrides 보존).
- **사후 점검 (23:28~23:31)**
  - 기동 로그: `acquire_singleton_lock:86`(새 코드)·KIS 연결·TR legacy·검증자·분할 익절 차단 훅·엔진 시작. ERROR/Traceback 0.
  - **A1 수용**: 봇 가동 중 `from scripts import run_trader; acquire_singleton_lock()` → `flock 획득 실패 … (아무 프로세스도 종료하지 않음)`·`False`, 봇 PID3811677 active 유지, 락 파일·PID 파일 내용 `3811677` 불변(종전 코드였다면 운영 봇에 SIGTERM).
  - ops_check(150초): HTTP 500·EGW00201·EGW00215·토큰 0, 정체·실패 누적 0, pending `[]`, `order_unknown.json` 없음. 보호 지문 동일. 보유 3종목, 현금 19.4%.
- 주문·전략·위험 설정·킬스위치·`.env` 변경 0.

## 2026-09-29 — docs: 배포 완료 기능의 '미배포' 표기·CLAUDE.md 오래된 절 정리 (F 묶음)

- **지시**: 사용자 "A·F 두 묶음을 지금 진행". 09-29 전수 감사의 문서·메모리 불일치 정리. 작업자(Claude Opus 5.5, 요청 opus/medium, 격리 worktree) 커밋 `3566184` + coordinator 검토·보강.
- '미배포' 표기: 기능 도입 커밋의 git 조상 관계로 배포 SHA 를 확인한 것만 고쳤다(CLAUDE.md 3·external-apis 5·asymmetric-harvest 1·설계 문서 머리 2). 보고서의 당시 서술은 유지. runbook·risk-and-exit·CHANGELOG 의 표기는 PR #106 에서 처리.
- CLAUDE.md: 옛 '현재 운영 상태' 머리 3개 → '운영 상태 이력', 현금 고갈 절 → 해소(현금 19.4%), 섀도우 표 '수치 오래됨' 표기·팩터 버킷 09-29 기산 ~10-14 재판단, Toss grant 만료·서비스 inactive, 실행 예시 US 제거·dry-run 경고, 하위 에이전트 위임 규칙을 전역 정책(Sonnet/Haiku 미검증)과 정합.
- monitoring-checkpoints: 안전자산 점검 항목 제거(루프 PR #97 삭제·`081ab6a` 배포), CHANGELOG 09-29 ops 에 근거 있는 4개만 체크(출처 표기).
- Toss 문서(README·external-apis·toss-shadow-runtime): 'ON' 현재형 → grant 09-22 만료·disabled/inactive, 재발급·퇴역은 사용자 결정 대기.
- 코드·설정 변경 0.

## 2026-09-29 — fix: 감사로 확인된 기존 결함 7건 (A 묶음, PR #106) (09-29 23:28 KST 배포 main `bb03aa3`)

- **지시**: 사용자 "A·F 두 묶음을 지금 진행". 09-29 전수 감사(문서·코드·계획 3원천)에서 확인됐지만 고치지 않았던 기존 결함이다. 브랜치 `fix/outstanding-defects-20260929`.
- **A1 싱글톤 락이 운영 봇을 죽이던 함정 (`scripts/run_trader.py`)**: `acquire_singleton_lock` 1단계(PID 파일 프로세스 SIGTERM→3초→SIGKILL)를 삭제했다. 운영 봇이 도는 중 `run_trader.py --dry-run` 을 띄우면 운영 봇이 죽었고, 크래시 뒤 재사용된 PID 면 무관한 프로세스를 죽일 수 있었다. 이제 flock 실패 = 아무것도 죽이지 않고 False(exit 1). 락 파일을 `'a'` 로 열어 실패한 쪽이 쥔 쪽의 PID 를 지우지 않고, 획득 뒤에만 truncate. systemd 재시작은 stop 완료 뒤 start 라 kill 단계가 필요 없다.
- **A2 ExitManager pending 검증자 종목 지정**: `_sell_outstanding` 이 `get_exchange_open_orders(symbol=_sym)` 로 조회한다. 첫 페이지에 그 종목이 없고 다음 페이지가 남으면 '미체결 없음'(5분 해제 → 분할 익절 재발행 가능) 대신 판단 불가(None → 하드 만료 30분까지 유지). 첫 페이지에서 찾은 생존 증거는 그대로다(교차 재리뷰 지적과 충돌 없음).
- **A3 BacktestGate 의 멈춘 KOSPI 원천 채택 (`kospi_benchmark.load_kospi_history`)**: 마지막 봉이 기준일(min(end, 오늘), end 없으면 오늘)의 직전 KR 거래일보다 오래됐으면 경고 후 원천째 건너뛴다. 종전엔 end 지정 호출(BacktestGate)은 검사하지 않아, Yahoo 무효인 날 09-17 에 멈춘 KS11 이 조용히 채택되고 레짐 캐시에 저장될 수 있었다. end 없는 호출은 경고만 → 건너뛰기로 통일(모두 무효면 `(None, None)` → 호출부 기존 폴백). 휴장일 봉('unknown')은 종전대로 통과. 기준일이 오늘보다 30일 넘게 과거면 검사하지 않는다(리뷰 P2-1 — 휴장일 대체 목록이 2026~ 만 있어 2025 이전 연휴 end 에서 멀쩡한 자료를 버렸다).
- **A4 저장소 systemd 파일**: `qwq-ai-trader.service` 를 운영 설치본(`User=ubuntu`·`--market kr`·`EnvironmentFile`)과 같게 맞췄다(종전 `/home/user`·`User=user`). 설치된 적 없는 `scripts/service/healthcheck.sh` 삭제 — 평문 sudo 비밀번호와 장중에도 무조건 재시작하는 분기가 있었다(`systemctl list-timers` 에 해당 timer 없음 확인). `scripts/self_healer/qwq-self-healer.service` 도 `/home/user` 기준이고 미설치다 — 경로를 고치면 설치하기 쉬워질 뿐이라 그대로 뒀다.
- **A5 신호 기록 조정 점수 0**: `SignalEventStorage.log` 의 `adjusted_score or score` → `is not None`.
- **A6 좀비 알림 문구**: APBK0400 수량초과 2회 누적 알림이, 오늘 접수 불명 SELL 이 있는 종목이면 '실제 잔고 0주 의심' 대신 '접수 불명 SELL 이 수량을 묶고 있을 수 있음 — HTS 확인 / KIS 잔고에 남아 있으면 제거되지 않음'으로 나간다. **카운트·마킹은 그대로**(구현 리뷰 P1-2: 불명 전량 SELL 이 실제 체결되면 강제 정리가 회복 경로). 처음엔 카운트 자체를 빼려다 그 설계 기록을 보고 문구만 바꿨다.
- **A7 플레이키 `test_two_process_observations_are_idempotent_and_never_clobber`**: 원인은 게시자의 `os.link`→`unlink` 사이(nlink=2)에 다른 관측자가 슬롯을 읽으면 `unsafe_storage` 로 안전 거부되는 **제품 계약**(주석 명시)이다 — 수동 hard link 로 확정 재현. 시험 자식 프로세스가 그 오류만 10ms 간격 최대 20회 재시도하게 했다(지속되면 실패). 제품 코드 무변경.
- **문서**: runbook 싱글톤 락 절(기동은 아무것도 죽이지 않음), risk-and-exit(검증자 종목 지정·좀비 알림), 이미 배포된 기능의 '미배포' 표기 정리(runbook 5·risk 4·CHANGELOG 09-28 제목 2 — git 조상 확인으로 배포 SHA 표기).
- **검증**: 새 시험 `tests/test_outstanding_defects_20260929.py`(A1 2·A2 1·A5 3), `test_kospi_benchmark` 멈춘 원천 시험 교체, `test_order_post_unknown` E4 문구 검증 추가. 되돌림 변이 6종(락 'w'·검증자 종목 없음·`or score`·stale continue 삭제·end 기준 무시·알림 분기) 전부 해당 시험 실패. toss 2-프로세스 시험 15회 반복 15/15.
- **독립 리뷰(Claude Opus 5.5, 요청 opus/xhigh — 작성자와 다른 모델, 같은 공급자라 교차 공급자 리뷰는 아님): APPROVE, P0/P1 0.** 처분 — P2-1 과거 연휴 오판: 30일 창으로 수정+시험·변이 kill. P2-2 주석 `open('w')`→`'a'` 수정. 사소: 시간대 붙은 `now` 의 aware/naive 비교 TypeError → KST 로 떼어 냄+시험. P2-3(잔존 한계, 미수정): 규칙상 금지된 systemd 밖 봇(`nohup`)이 떠 있으면 종전엔 새 봇이 죽였지만 이제 systemd 봇이 exit 1 재시도 루프를 돌고, 8080 은 밖의 봇이 응답해 `local_deploy.sh` 헬스체크가 배포 성공으로 오판할 수 있다 — 배포 전 `fuser -v ~/.cache/ai_trader/unified_trader.lock` 로 쥔 PID 가 systemd MainPID 인지 확인(runbook 싱글톤 락 절).
- 주문·전략·위험 설정·킬스위치·`.env` 변경 0.

## 2026-09-29 — ops: main `785f1fe` 배포 (PR #103 + #104), 20:47 KST · 초과수익 원장 첫 실행 결과

- **지시**: 사용자가 PR #103 을 "오늘 밤 20:45 뒤 배포"로, PR #104 를 "#103 + #104 함께"로 선택했다. `config/evolved_overrides.yml` 미커밋 수정 보존은 이번 배포 건으로 다시 승인받았다. 두 PR 모두 필수 verify 통과 뒤 병합했다(#103 `0238e2e`, #104 `785f1fe`). 병합 트리는 시험한 트리와 diff 0줄이다.
- **20:30 초과수익 원장 첫 실행 (배포 전 PID3588061)**
  - 로그: `[초과수익] 원장 갱신: 행 263 (포함 251) 대기 1 drift 0 평균 초과 -0.016634 (measured)`. `~/.cache/ai_trader/excess_return/` 에 파일 4개가 생겼다.
  - **KODEX200 대비 포지션당 평균 초과수익 −1.66%** (중앙값 −2.06%, 손절 클립 평균 −1.43%), **t = −3.98**.
  - 초과손익 합계 **−907.4만 원**, 상위 3건을 빼면 −1,054.2만 원.
  - 제외: sync_entry 7(−30.5만), lots_ambiguous 2, quantity_mismatch 1(−16.2만), exits_aggregated 2.
  - `day_status_missing 251` 은 과거 거래일에 대사 행이 없어서 생긴 값으로 예상한 동작이다. 오늘 `execution_day_status` 행은 DB 를 조회하지 않아 확인하지 못했다(로그에 경고 없음).
  - 실거래 성과가 KODEX200 보다 **통계적으로 유의하게 뒤처진다**는 첫 자동 측정이다.
- **사전 점검 (20:45:48)**: NXT 마감 뒤, pending `[]`, 부하 0.03. 운영 checkout 은 `4b8e146`(main, 문서만)이고 porcelain 은 overrides 1줄이다. 보호 지문 7종을 기록했다.
- **배포**
  - 보존 사본으로 `785f1fe` 배포 → rc=0, `[완료] 배포 785f1fe (이전 4b8e146)`. 운영 verify **2443 passed / 2 xfailed**(79초), 격리 0, 자동 롤백 없음.
  - 새 **PID3746308**, 20:47:31 기동. 운영 checkout 은 main 으로 복귀했다(diff 0, overrides 보존).
- **사후 점검 (20:47~20:50)**
  - 기동 로그 정상(연결·TR legacy·검증자·분할 익절 훅·엔진 시작). ERROR 0, `[접수불명]` 0, `order_unknown.json` 없음, pending `[]`.
  - **재시작 미체결 조회 0회**(장외 기동, 설계대로). 락 파일 유지(PID 7바이트).
  - **운영 수용 점검**: 봇 가동 중 `hold_or_exit("check")` → 안내 4줄 + exit 2. 락 파일 내용은 바뀌지 않았다.
  - ops_check: HTTP 500·EGW00201·EGW00215·토큰 오류 0, 정체·실패 누적 0. 보호 지문 7종 동일. 보유 3종목, 현금 19.4%.
- 주문·전략·위험 설정·킬스위치·`.env` 변경 0.

## 2026-09-29 — fix: 후속 과제 3건 — sell_specific 폴백 수량 · 재시작 시 살아 있는 BUY 보류 · 게이트 보고/KOSPI 이력 검증 (PR #104) (09-29 20:47 KST 배포 main `785f1fe`)

- **지시:** 사용자 "후속과제도 개선 바로 들어가자". 격리 worktree 3개에서 병렬로 구현(Claude Opus 5.5, 요청 opus/high)한 뒤 coordinator 가 cherry-pick 으로 통합.
- **sell_specific 폴백 수량 (`scripts/sell_specific.py`)**
  - 15초 시장가 폴백을 보유 전량에서 '요청 수량 − 이미 팔린 수량'으로 줄였다. 팔린 수량은 첫 주문 전 스냅샷에서 현재 보유를 뺀 값이고, 현재 보유를 상한으로 둔다.
  - 스냅샷 조회에 실패했거나 스냅샷에 없는 종목은 폴백하지 않는다. 이 경우 1차 지정가가 남을 수 있으니 MTS/HTS 에서 확인한다.
  - 순수 함수 `fallback_qty` 를 추가했고 시험은 9건이다. `liquidate_all` 과 `hold_or_exit` 는 바꾸지 않았다.
- **재시작 시 거래소에 살아 있는 BUY 보류 (`KISBroker.hold_buys_for_live_orders_at_restart`, `run_trader._initialize_kr`)**
  - KR 거래일 08:00~20:00(브로커 세션이 closed 가 아닐 때) 기동하면 거래소 미체결을 1회 조회한다(원장 TR).
  - BUY 행이 있거나, 조회가 실패·불완전(`require_complete=True` 이고 tr_cont 가 F/M)하거나, 예외가 나면 (2)단계 접수 불명 장부에 그날 BUY 보류를 기록한다. 게이트·영속·날짜 해제·알림은 기존 것을 재사용한다.
  - 장외·휴장일에는 조회하지 않는다.
  - `get_exchange_open_orders` 의 새 인자는 키워드 전용이고 기본값이 False 라 기존 호출부는 바뀌지 않는다. 시험은 18건이다.
  - 사용자 HTS BUY 와는 구분할 수 없지만(D17), 막는 쪽으로 틀리므로 안전하다.
- **게이트 보고 (`gate_performance._build_verdicts`)**
  - 대조군이 30건 미만이면 차단 게이트의 '통과 +0.00%' 가상 비교와 완화 검토·선별 효과·효과 불명확 판정을 내지 않는다. 대신 "대조군 표본 부족 — 비교 판정 보류"로 쓴다.
  - -3% 이하 절대 회피 구간은 ➖ 로 계속 표시한다.
- **KOSPI 이력 (`kospi_benchmark.load_kospi_history`)**
  - 반환 구간 종가에 NaN·inf·0 이하가 있으면 그 원천을 건너뛴다(dropna·보간 없음). 09-28 Yahoo NaN 행이 BacktestGate 레짐과 레짐 캐시로 들어가던 경로를 막는다.
  - 모든 원천이 무효면 `(None, None)` 을 반환하고, 호출부는 기존 폴백을 탄다(삼성전자 대리 → NEUTRAL, 캐시 저장 안 함).
- **리뷰 처분(Codex gpt-6-astra/xhigh — 재시작 보류 APPROVE, A+B REQUEST_CHANGES P1 2·P2 4 / 독립 Claude — 재시작 보류 APPROVE P2):**
  - sell_specific 폴백 순서를 바꿨다: 15초 뒤 **자기 주문을 항상 먼저 취소** → 1초 뒤 잔고 재조회 → 요청 중 안 팔린 몫만 시장가. 취소가 0건인데 목표에 못 미치면 추가 주문 없이 경고한다(중복 매도 방지). 같은 종목 인자는 합산한다. CLI 실행 중 외부 거래가 섞이면 계산이 틀어진다는 한계는 runbook 에 적었다.
  - 게이트 보고: 대조군 부족 분기의 '절대 기준 회피 구간'을 절대수익률(avg_return ≤ -3%)로 판정한다. 레짐 캐시·pykrx·삼성전자 대리 경로의 종가 무검증은 기존 한계로 둔다.
  - 재시작 보류: `*` 전면 보류 항목(조회 실패·불완전·장부 손상)은 종목·수량 없이 사유만 표시한다. '종목별 보류' 문구는 '그날 BUY 전면 보류'로 정정했다.
  - 시험 보강: main 흐름 가짜 브로커, 경계값, 음수 종가, await·connect 뒤 배선, 07:59/15:35/20:00, 마지막 페이지 정상 경로.
- 주문·전략·위험 설정 변경 0.

## 2026-09-29 — fix: 봇 실행 중 주문 CLI 거부 + EV_ACCEPT 주문 신원(OrderRef) (절충안 3단계, PR #103) (09-29 20:47 KST 배포 main `785f1fe`)

- **설계**: `docs/superpowers/specs/2026-09-29-cli-refusal-orderref-design.md` v2 (설계 리뷰 1회차 반영). 브랜치 `fix/cli-refusal-orderref-20260929`.
- **CLI 거부 (D1)**
  - 신규 `src/utils/trader_lock.py` — `lock_path()`(호출 시점 `Path.home()`), `hold_or_exit(tool, path=None)`:
    봇 싱글톤 락 `~/.cache/ai_trader/unified_trader.lock` 을 `"a"` 모드(봇이 쓴 PID 보존)로 열고 `LOCK_EX|LOCK_NB`.
    실패하면 다음 행동 안내(fuser·KILL_SWITCH+HTS·봇 정지 절차)를 stderr 에 쓰고 exit 2. 성공한 fd 는 프로세스가 끝날 때까지 쥔다
    (그동안 봇 재기동도 거부). 부모 폴더가 없으면 만든다. 락 파일은 지우지 않는다.
  - `scripts/sell_specific.py`·`scripts/liquidate_all.py`: 인자 파싱 바로 다음, 토큰·브로커 생성 전에 호출. `liquidate_all --dry-run` 도 거부(별도 프로세스 원장 조회 → EGW00215).
  - `scripts/run_trader.py`: `release_singleton_lock` 의 락 파일 unlink 삭제(LOCK_UN→close→unlink 틈에 CLI 가 옛 inode 를 잡으면 다음 봇과 동시 실행되는 경합 차단).
    락 획득 실패 로그에 `fuser -v` 안내 한 줄 추가. acquire 1단계(PID kill) 등 나머지 무변경.
- **주문 신원 (D3)**: `kis_kr.submit_order` 성공 경로의 감사 원장 `accept` 행에 `odno`·`org_no`·`order_date`·`account_scope="primary"`·`session`·`source` 를 항상,
  `order_ref`(W `OrderRef` 순서 7칸)는 regular/pre_close/closing 세션 + ODNO 가 `TEMP_` 아님 + ORGNO 있음일 때만 싣는다.
  `source` 는 `KISBroker.order_source`(클래스 기본 None) 또는 `Path(sys.argv[0]).name`(빈 argv 면 `"unknown"`). 반환·추적 dict·기존 감사 필드·다른 경로 무변경. 재시작 시 pending 복원·DB 스키마 변경 없음.
  - 구현 리뷰 1회차(Codex REQUEST_CHANGES P1 2·P2 2, 독립 Claude APPROVE P2 3) 반영: 신원 계산을 예외 없는 순수 함수 `_accept_identity` 로 분리
    (빈 `sys.argv` 의 IndexError 가 posted 뒤 경로로 흘러 성공 주문을 접수 불명으로 바꾸던 회귀 차단), `order_ref` 조건을 W 신원 규칙
    (비지 않은 str·앞뒤 공백 없음·`TEMP_`/`local-` 아님)에 맞춤, `org_no` None → `""`.
  - 구현 리뷰 2회차(Codex REQUEST_CHANGES P1 1·P2 1) 반영: `_api_post` 매수 TR 전송 직전 재확인(매 시도·401 재전송 포함)에 **킬스위치 재검사** 추가 —
    머리 검사를 지난 BUY 가 hashkey·rate-limit 대기 뒤 킬스위치 이후에 전송되던 틈을 닫는다. 막히면 기존 `_blocked` 경로(record_blocked + `(False, 사유)`). SELL 제외.
    `_accept_identity` docstring 보장 범위 정정. 시험 헬퍼 `tests/test_review_fixes_2026_09.py::_post_broker` 에 킬스위치 가짜 추가(운영 플래그 stat 격리 위반 방지).
  - 구현 리뷰 3회차(Codex REQUEST_CHANGES P1 1·P2 1) 반영: 재검사 뒤에도 HTTP 대기가 남으므로 runbook 1순위를 초기 대응(KILL_SWITCH → HTS 일괄취소·매도)과
    완료 판정 전 필수(봇 정지 확인 → HTS 재취소 → 잔고 재조회·잔여분 청산 → 잔고·미체결 0)로 분리하고 '30초 뒤 재확인' 삭제, `trader_lock` 안내 문구 맞춤.
    `_blocked` 로그 태그 `[접수불명]` → `[주문차단]`(킬스위치 차단이 접수 불명으로 읽히지 않게, 사유 문자열 그대로).
- **시험**: 신규 `tests/test_cli_refusal_orderref.py`(T1 락 경로 주입, T2 CLI AST 호출 순서, T3 release 가 락 파일 보존, T4 EV_ACCEPT 필드 — 시계·세션·HTTP·킬스위치·감사 기록 가짜).
  변이 8종(거부 분기·exit 코드 제거, unlink 복원, NXT·TEMP_·ORGNO 생략 조건 제거, 두 CLI 호출을 브로커 생성 뒤로) 전부 검출.
  리뷰 반영 +8건(빈 argv BUY·SELL, W 신원 반례 5, 같은 프로세스 두 번째 획득 거부)과 변이 5종(argv 방어·`local-`·공백 검사 제거, `LOCK_EX`→`LOCK_SH`) 검출.
  2회차 +4건(전송 직전 킬스위치 차단·401 재전송 직전 차단·대조군·SELL 미검사)과 변이 2종(재검사 제거·결과 무시) 검출.
- **문서**: runbook '긴급 전량 매도'(1순위 초기 대응 KILL_SWITCH+HTS → 완료 판정 전 봇 정지·재취소·잔고 0, 2순위 절대경로 봇 정지 후 CLI·tmux·sudo 금지·CLI 중 배포 금지)·'싱글톤 락 충돌'(`rm -f *.lock` 삭제 → `fuser`)·'주문 접수 불명' CLI 문구,
  `docs/integrations/external-apis.md` 감사 원장 필드, `docs/operations/monitoring-checkpoints.md` 운영 수용 확인, CLAUDE.md 주의사항 한 줄.
- **남은 한계**: 나중에 추가되는 주문 스크립트는 규칙(`hold_or_exit` 호출)으로만 덮인다. `sudo` 실행은 home 이 달라 통과(추정). `sell_specific` 폴백 전량 매도 결함은 별도 과제.
- 주문·전략·위험 설정·임계값·킬스위치·`.env` 변경 0. 배포·재시작 안 함.

## 2026-09-29 — ops: main `974a71f` 배포 (PR #100 + #101 + #102), 15:33 KST

- **지시**
  - 사용자 "병합 및 배포 ㄱㄱ"(PR #100). 배포 시점은 "15:30 마감 직후 자동"으로 선택.
  - 설정 보존: `config/evolved_overrides.yml` 미커밋 수정 유지를 이번 배포에 대해 새로 승인.
  - 장중 추가 결정 두 건도 "15:31 전에 통과하면 같은 재시작에 포함"으로 승인.
    - PR #101 KOSPI 069500 최후 대체: 하트비트 경보를 조사하다 나온 수정
    - PR #102 크로스 검증 가점 표시: 대시보드 문의에서 나온 수정
- **병합**
  - #100: 09:27 병합(`6909e8c`)
  - #101: 14:56 병합(`3b0f673`)
  - #102: 15:16 병합(`974a71f`). main 을 다시 합친 트리 `082a4ab` 를 UTC·KST 에서 각각 2369 passed / 2 xfailed, CI verify pass 로 확인
  - 세 PR 모두 교차 공급자 리뷰(Codex, rollout 에서 실제 gpt-6-astra/xhigh 확인) 최종 APPROVE. #102 는 독립 Claude 리뷰 2관점도 받음.
- **사전 점검(15:31:26)**
  - 장 마감 후, pending `[]`, 부하 0.51
  - 운영 `081ab6a`(main), porcelain 은 overrides 수정 1줄뿐
  - 보호 지문 7종 기록
- **배포**
  - 보존 사본 `local_deploy_keep_overrides.sh 974a71f`(main 스크립트 대비 허용 2곳만 차이) → rc=0, `[완료] 배포 974a71f (이전 081ab6a)`
  - 운영 verify **2369 passed / 2 xfailed**(78초), 격리 0, 자동 롤백 없음
  - 새 **PID3588061** 15:33:10 기동. 운영 checkout 을 main `974a71f` 로 복귀(트리 차이 0, 재시작 불필요, overrides 수정 보존)
- **사후 점검(15:33~15:36)**
  - 기동 로그: `KIS API 연결 완료`, `KIS TR 세트: legacy`, pending 검증자 배선, **`[KR] ExitManager 분할 익절 차단 훅 배선 완료 (주문 접수 불명)`**, 엔진 시작
  - ERROR/Traceback 0, `[접수불명]` 0, `order_unknown.json` 없음(정상), pending `[]`
  - ops_check: HTTP 500·EGW00201·EGW00215·토큰 오류 0, 루프 정체 없음, 실패 누적 없음
  - 보호 지문 7종 동일
  - 보유 3종목(당일 거래 2건), 현금 비중 19.4%
- **KOSPI 결측 경과**
  - 09-28 행이 빠진 Yahoo `^KS11` 이 10:19~10:30 사이에 보완됨.
  - 수확 shadow 는 10:31 에 Yahoo 원천으로 성공(커서 09-23 → 09-28). 스윙스크리너는 13:30 에 Yahoo 로 재로드. 하트비트 경보는 그 뒤 멈춤.
  - 따라서 PR #101 의 069500 대체는 이번 사건에서 쓰이지 않았고, 재발 대비 안전망으로 배포됨.
- **미관측(확인 예정)**
  - 20:30 초과수익 원장 첫 실행
  - 09-30 08:20 스크리너 KOSPI 원천, 08:30 변동성, 08:40 수확 원천 로그
  - 대시보드 "가점" 표시(새 G2 가점 신호 발생 시)
  - 접수 불명은 드문 사건이라 관측되지 않을 수 있음
- 주문·전략·위험 설정·임계값·킬스위치·`.env` 변경 0.

## 2026-09-29 — fix: 크로스 검증 가점을 '감점'으로 표시·집계하던 문제 (표시·기록·집계만, PR #102) (09-29 15:33 KST 배포 main `974a71f`)

- **문제(사용자가 대시보드에서 발견):** 크로스 검증으로 점수가 **오른** 신호(100→103, 87→99)가 "감점"으로 보였다. 가점 규칙(점심 +5·외국인 매수 상위 섹터 +5·메모리 보정 ±·전문가 패널 +bonus)이 `penalties` 목록에 감점과 함께 들어가, ① `CrossStrategyValidator` 가 조정이 있으면 방향과 무관하게 `penalized` 를 세고 "감점" 로그를 남겼고 ② 엔진이 `_cv_score != event.score` 면 `block_reason="크로스 검증 감점 a→b"` 로 기록했고 ③ 대시보드가 penalized 를 무조건 "감점"으로 그렸고 ④ 게이트 성적표가 가점·감점을 `PEN_G2_cross` 한 버킷에 묶었다. 지난 1주 로그의 "감점" 63건 중 **32건이 실제로는 상승, 31건이 하락**이었다.
- **결정 — DB 스키마·event_type 무변경:** `penalized` 는 "크로스 검증/LLM 조정 후 통과" 범주로 그대로 두고, 방향은 저장된 점수로 판정한다. **가점 = `event_type='penalized'` ∧ `block_gate='G2_cross'` ∧ `adjusted_score > score`**(`score`=G2 이전 원점수, `adjusted_score`=G2 이후 — `engine._log_sig`). G4_llm soft-reject 행도 같은 두 점수를 싣기 때문에 G2 가 올린 신호가 G4 에서 거부되면 조정 > 원이 된다 → G4_llm 은 점수와 무관하게 항상 감점(soft-reject). 판정이 저장된 열만 쓰므로 **이미 쌓인 과거 행에도 소급 적용**된다(재기록·마이그레이션 없음).
- `src/data/storage/signal_event_storage.py`: 판정식 `BOOST_SQL`·`is_cross_boost()`(한 곳). `get_stats` 요약에 `boosted` 추가, `penalized` 는 가점을 뺀 수. `get_recent(event_type=…)` 가 `boosted`(가점만)를 받고 `penalized` 는 가점을 뺀다. 기본 조회의 `IN ('passed','blocked','penalized')` 유지.
- `src/core/cross_validator.py`: 순 조정 부호로 통계·로그를 가른다 — 양수 `boosted`·"가점", 음수 `penalized`·"감점", 0 은 둘 다 세지 않고 "조정 상쇄" 한 줄. `_stats` 초기값 두 곳에 `boosted`. 점수 계산·캡·차단 판정 무변경.
- `src/core/engine.py`: G2 조정 행 `block_reason` 이 방향에 따라 "크로스 검증 가점/감점 a→b"(event_type·그 밖의 필드 무변경).
- `src/analytics/gate_performance.py`: 가점 행은 `BOOST_G2_cross` 버킷, 그 외 penalized 는 기존 `PEN_<gate>`. 이 두 계열(`|wiki` 접미사 포함)은 통과 신호라 판정에서 차단형 권고("게이트가 수익을 버리고 있음. 완화 검토"/"선별 효과 있음")를 빼고 중립 한 줄("점수 조정 후 통과 신호 … — 차단 게이트 아님, 완화/강화 판정 대상 아님")로 쓴다(표본 부족 검사 뒤 — 30건 미만은 기존 "표본 부족", 대조군이 30건 미만이면 비교값 대신 "대조군 표본 부족"). 상세 리포트도 "기회손실/회피성공" 대신 "+3% 이상/-3% 이하" 비율(리뷰 P1 — 가점 버킷에 권고가 거꾸로 붙어 매주 텔레그램으로 나갈 뻔했다. `PEN_` 은 원래부터 통과 신호를 "차단 신호"로 불렀다).
- **해석 주의:** ① 2026-04-23(`52f1ca0`) 이전 행은 `score` 에도 조정 후 점수가 들어가 `score == adjusted_score` 라 방향을 알 수 없어 감점으로 남는다(소급 범위 한계). ② 이번 배포부터 성적표 `PEN_G2_cross` 시계열의 의미가 바뀐다(가점 분리) — 이전 주간 보고와 직접 비교하지 않는다. ③ 검증기 "가점" 카운트(AI 패널, 프로세스 메모리·당일)는 뒤이어 최소 점수 미달로 차단된 건을 포함할 수 있고, 시그널 칩(DB·7일, 기록된 통과 행)과 원천·기간이 달라 수가 맞지 않을 수 있다.
- 대시보드: `dashboard.js` `sigKind()`(판정식 JS 사본) — 가점 행은 초록 "가점"·점수 `a→b` 초록, 통계 칩 "가점 N"·SSE 실시간 카운트 분리, `index.html` 필터 "가점만"(`type=boosted`), `engine.js` AI 패널 "가점 N건"(`/api/risk` 의 `cross_validator.boosted`). API 라우트는 값을 그대로 전달(무변경). SSE 실시간 행은 현재 필터에 맞을 때만 목록에 넣는다(통계는 모든 이벤트로 갱신 — 필터 목록에 다른 유형이 섞이던 문제). G4_llm 행은 점수를 조정 후 한 칸만 표시(`score` 가 G2 이전 점수라 "감점" 옆에 상승 화살표가 보였다).
- `quality_validator._check_cross_validation`: `penalized` 를 읽기만 하고 판정(차단율 = blocked/total)에 쓰지 않는다 → 동작 무변경(결과의 `stats` 사본에 `boosted` 키가 추가될 뿐).
- 검증: 신규 `tests/test_cross_validation_boost_label.py` 14건(성적표 판정·상세 문구 — BOOST 양·음·`|wiki`, PEN 양, 차단 게이트 대조군, BOOST 1건 "표본 부족"·대조군 29건 "대조군 표본 부족" 포함, 검증기 가점/감점/상쇄 통계·로그 — 시계 동결, 엔진 사유 2건, 저장소 요약·필터를 sqlite 에서 실제 SQL 로 실행 — G4_llm 상승 행은 감점, SQL·파이썬 판정 일치, 게이트 성적표 버킷), 기존 `tests/test_t11_entry_plan.py` 가짜 행에 `boosted` 추가·`tests/test_entry_risk_lifecycle.py` `_order_path(cv_delta=)`. 변이 11종 kill(SQL/파이썬 `G2_cross` 조건 제거·부호 반전, 검증기 boosted 분기 제거, 엔진 방향 반전, 성적표 BOOST 버킷 제거, 판정의 BOOST_/PEN_ 제외 조건 각각 제거, 중립 분기를 표본 검사 앞으로 되돌림, 대조군 None 처리 제거), 모두 sha256 복원 확인. 전체 UTC·KST 각 **2346 passed / 2 xfailed**(기준 2332 + 신규 14), 격리 0.
- **후속 과제(이번 범위 밖):** 차단 게이트 판정(`_build_verdicts` 의 ✅·➖ 분기)도 대조군 30건 미만(`control_avg is None`)이면 "통과 +0.00%" 로 없는 비교값을 찍는다 — 기존 동작, 별도 수정.
- 주문·전략·위험 설정·점수 계산·차단 판정·사이징 변경 0. `.env`·킬스위치 변경 0. 추가 KIS 호출 0.

## 2026-09-29 — fix: KOSPI 원천이 모두 막히면 수확 shadow·스윙스크리너 레짐도 KODEX200(069500) 최후 대체 (결정 R1, PR #101) (09-29 15:33 KST 배포 main `974a71f`)

- **원인(09-29 운영 로그·공개 시세 확인):** Yahoo ^KS11 일봉에서 09-28(월, 거래일) 행이 빠졌다(yfinance 에 행 없음). FDR `YAHOO:^KS11` 은 그 날짜를 NaN 종가로 돌려줘 `validate_benchmark` 가 `invalid_close_history` 로 이력 전체를 거부하고(09-28 설계 계약 — dropna·보간 안 함, **무변경**), FDR `KS11` 은 09-17 에서 정지(stale). 그 결과 ① 수확 shadow 08:40 이 11분마다 `RuntimeError`·하트비트 정체 경보, ② 스윙스크리너 벤치마크 결측 → `get_market_regime()` neutral → bear·caution 때의 SEPA/VCP 차단·상향이 꺼지고 MRS 가 빠졌다.
- **결정 R1(사용자):** 09-28 변동성 타게팅에 승인된 선례(`SOURCES + ("069500",)`, 같은 검증을 통과해야 채택)를 두 소비처에도 적용.
- `src/utils/kospi_benchmark.py`: 공용 상수 `FALLBACK_SOURCES = SOURCES + ("069500",)`. `volatility_targeting.py` 는 이 상수를 쓴다(동작 변경 0 — 기존 시험의 조회 순서 단정 그대로 통과).
- `src/strategies/harvest_shadow.py`: 체제 게이트 로드를 `sources=FALLBACK_SOURCES` 로. 성공 시 `[수확shadow] 체제 게이트 원천: …` 1줄 — 069500 이면 WARNING(`KOSPI 대용(KODEX200)`), 아니면 INFO.
- `src/signals/screener/swing_screener.py`: `_load_benchmark_index` 루프 원천을 `FALLBACK_SOURCES` 로. 069500 채택 시 기존 로드 로그를 WARNING 으로 올려 `KOSPI 대용(KODEX200)` 을 적는다(Yahoo·KS11 은 INFO 그대로). Yahoo 가 fresh 면 069500 을 조회하지 않는다.
- **범위 이탈(보고):** `src/schedulers/kr_scheduler.py` 12:00 LLM 레짐 재분류는 스크리너 `_kospi_closes` 뒤에 KIS 지수 레벨(pt)을 이어 c5/c20 을 다시 계산한다. 069500 종가(원)에 지수 pt 를 이으면 c5 가 -90% 대로 깨지므로, 스크리너 원천이 `FDR:069500` 이면 당일 잠정봉 반영을 생략하고 결측 사유 `KODEX200 대용 계열 — 지수와 단위 다름` 을 남긴다(봉 기반 c5/c20 은 아침 값, 당일 등락은 `kospi_today_pct`·급락 감지기로 그대로 들어간다).
- **무변경:** `validate_benchmark`·`benchmark_date_status` 계약, `get_market_regime` 임계값, `load_kospi_history`(BacktestGate), US 경로. 069500 은 비율(변화율·20일선·MRS)로만 쓰이며 `get_kospi_change()["level"]` 은 로그 표시뿐이다.
- 검증: `tests/test_kospi_benchmark.py`(수확 — Yahoo NaN·KS11 stale·069500 fresh 채택과 WARNING, Yahoo fresh 면 069500 미조회와 INFO, 세 원천 실패 시 RuntimeError·커서 불변·KS11 stale 근거 보존), `tests/test_benchmark_freshness.py`(스크리너 — 069500 종가로 bear 판정·WARNING, 069500 거부 시 neutral, 기존 조회 순서 단정 갱신), `tests/test_regime_llm_inputs.py`(대용 계열에 지수 레벨 미접합). 변이 3종 kill(두 호출부 원천 원복·스케줄러 가드 삭제), sha256 복원 확인.
- **교차 공급자 리뷰(Codex, rollout gpt-6-astra/xhigh) REQUEST_CHANGES(P1 1·P2 1) 처분(둘 다 수용):** P1 — 069500 을 **채택할 때만** 실제 소비 구간의 |일수익률| > 12%(`volatility_targeting.RET_OUTLIER_ABS` 재사용, FDR 069500 +24.2%/일 오염 실측)를 `kospi_benchmark.proxy_outlier` 로 검사해, 걸리면 채택하지 않고 기존 실패 처리로 보낸다(사유 `proxy_return_outlier`, 날짜·수익률 로그, 봉 삭제·보간 없음, 창 밖 오염은 무시). 스크리너는 끝 30개 수익률(MRS 20+기울기 5, c20 21), 수확은 커서 이후 봉 수 + 21(커서 없으면 30) — 수확은 로드 뒤 검사해 `RuntimeError`·커서 불변. 변동성 타게팅은 무변경(자체 이상치 제외). 수확 시험 fixture 를 정상 진폭으로 바꿨다. P2 — 08:10/12:00 LLM 레짐 프롬프트의 5일/20일 줄과 15:00 포지션 점검의 "KOSPI 최근 5거래일" 줄에 069500 일 때만 `KODEX200 대용 일봉 FDR:069500`·마지막 봉 날짜를 붙인다(Yahoo·KS11 이면 문자열 불변). `input_meta` 에 `kospi_bars_source`·`kospi_last_bar_date` 추가(당일 KIS 지수 원천 `kr_source` 와 구분). 정오 가드 시험에 c20 보존 단정 추가.
- **한정 재리뷰 2회차(같은 조건) REQUEST_CHANGES(P1 1·P2 1) 처분:** P1 — 수확은 커서가 없으면 `_process` 가 종목별 마지막 봉(지연 종목은 검사 창 밖)을 판정하므로 **커서 없음이면 069500 대용을 채택하지 않는다**(`RuntimeError`·커서 불변, `reason=proxy_needs_cursor`; 운영은 커서 보유 — 새 설치에만 해당, shadow 라 실패 쪽이 안전). P2 — 검사 창이 실제 소비 구간보다 약간 넓어 소비하지 않는 과거 오염도 거부할 수 있다 → **코드 무변경, 한계로 기록**: 경계 부근 오염은 대용 미채택 쪽으로 치우치며(=R1 이전 상태로 복귀, 더 나빠지지 않음), 수확은 커서가 고정돼 그 오염이 창에서 빠지지 않아 Yahoo·KS11 회복까지 생략이 이어질 수 있다. 음의 이상치(-24%) 거부 시험 추가(`abs` 제거 변이 kill).
- **후속 과제:** ① `load_kospi_history`(BacktestGate·scripts 백테스트)는 NaN 종가를 검증하지 않는다 — 같은 Yahoo 결손이 과거 구간 벤치마크에 NaN 으로 섞일 수 있다. ② KIS 에 지수 일봉 원천이 없다(`get_daily_prices('0001')` 은 주식 API) — 지수 원천은 여전히 FDR 두 경로뿐이다.
- 주문·전략·위험 설정·`.env`·킬스위치 변경 0. 추가 KIS 호출 0.

## 2026-09-29 — fix: 주문 POST 접수 불명(UNKNOWN) 분리 — 그날 BUY 보류·불명 SELL 종목 분할 재발행 금지 (절충안 2단계, PR #100) (09-29 15:33 KST 배포 main `974a71f`)

- 설계 [2026-09-29-order-post-unknown-design.md](docs/superpowers/specs/2026-09-29-order-post-unknown-design.md) v2 구현(구현 커밋 `5e8d730`, 구현 리뷰 1회차 반영 `7c57bb1`). 돈 경로 — 교차 공급자 구현 리뷰 1회차(Codex, rollout gpt-6-astra/xhigh) REQUEST_CHANGES(P1 2·P2 2)를 처분했고 재리뷰 전이며 **미배포**.
- **문제:** KIS 주문 POST(`retry=False`)가 서버에 닿은 뒤 응답을 잃어도(비-JSON·시한 초과·연결 끊김·POST 뒤 예외) 확정 거절과 똑같이 `(False, msg)`·`EV_REJECT` 였다 → 엔진이 pending 을 풀어 BUY 는 5분 뒤 같은 종목 재매수, 분할 SELL 은 스케줄러 3분 정리·90초 폴백이 같은 분할을 재발행(합계가 보유 안이라 KIS 가 막지 않음)할 수 있었다.
- **브로커 `src/execution/broker/kis_kr.py`:** `_api_post` 가 비-JSON 본문(HTTP 상태 무관)과 `retry=False` 네트워크 오류에 `_unknown: True` 를 싣는다. `submit_order` 는 POST 진입 뒤 응답을 믿을 수 없으면(위 표식, `rt_cd` 없음·빈 값·null 이면서 `msg_cd` 없음, POST 뒤 예외) `(False, "[접수불명] …")` 를 돌려주고 감사 원장 `unknown`(신규 `EV_UNKNOWN`, `reject` 없음)·장부 기록·텔레그램 경보(fire-and-forget). 응답 대기 중 `CancelledError` 는 기록 후 다시 raise(알림 없음). 오늘 BUY 불명이 있으면 킬스위치 바로 뒤 머리 게이트가 BUY 를 `blocked` 로 막고, 매수 TR 은 `_api_post` 가 매 시도의 rate-limit 대기 직후 다시 확인한다(hashkey 대기·401 재전송 경쟁 차단, `_blocked: True`). 공개 메서드 `unknown_buy_hold()`·`has_unknown_sell(symbol)`. 반환 계약 `Tuple[bool, str]`·성공·명시 거절·취소 재시도 경로는 무변경(기존 시험 무수정 통과).
- **장부 `src/risk/order_unknown.py`(신규):** `UnknownOrderBook` — `~/.cache/ai_trader/order_unknown.json`, 날짜 키, 생성 시 1회 로드, 해제는 날짜 변경뿐. 저장은 `<path>.lock` 의 `fcntl.flock(LOCK_EX)` 안에서 파일의 오늘 항목을 다시 읽어 합친다(봇·CLI 상호 덮어쓰기 방지, 구현 리뷰 P1-1 — 잠금 실패 = 저장 실패). 손상 파일은 mtime 이 오늘이면 그날 전면 보류, 과거면 무시. 저장 실패는 메모리 보류 유지 + 알림에 "재시작 보호 없음".
- **엔진 `src/core/engine.py`:** `on_signal` BUY 조기 차단(크로스 검증·LLM 전), 수량 결정 직후 불명 SELL 종목의 분할 SELL(수량 의도 **또는** 명시 `exit_action=sell_partial`) 차단 — 전량은 통과, `_fallback_stale_sell` 분할 재제출 중단(`clear_pending`). 좀비 카운터(APBK0400)는 불명 종목도 현행대로 센다(구현 리뷰 P1-2 — 강제 유령 정리 회복 경로 유지). 브로커 메서드는 `getattr`+호출 가능, 비어 있지 않은 str / 정확히 True 일 때만 믿는다.
- **ExitManager:** `set_partial_exit_block(fn)` — 참이면 `_check_partial_exit(allow_partial=False)` 가 단계 익절 중 분할(sell_partial)만 부작용 없이 거른다(구현 리뷰 P2-3 — 잔량 전부인 단계 익절 sell_all·손절·트레일링·본전·THIRD→TRAILING 그대로). 분할 신호가 없으니 스케줄러 청산 pending 이 손절을 가리지 않는다. `scripts/run_trader.py` 가 `broker.has_unknown_sell` 로 배선(브로커 없으면 미배선).
- **설계 이탈(보고):** ① 전송 직전 재확인을 `gate=` 인자 대신 매수 TR(구/신) 판별로 `_api_post` 안에서 한다 — 기존 시험의 가짜 `_api_post` 가 `gate` 키워드를 받지 않아 인자로 넘기면 기존 시험을 고쳐야 했다. ② 명시 분할 액션 표식을 `_pending_signal_cache` 의 키가 아니라 같은 수명의 별도 집합(`_partial_action_marks`)에 둔다 — 기존 시험이 캐시 값을 정확히 비교한다. ③ 장부는 `KISBroker.__init__` 에서 만들고(로드 1회), `object.__new__` 시험 브로커는 장부 없음 = 보류 없음, 첫 불명 기록 때 지연 생성한다(기존 시험 브로커가 운영 캐시 경로를 읽지 않게).
- **구현 리뷰 1회차 처분(`7c57bb1`):** P1-1 장부 병합 저장을 `flock` 으로 프로세스 간 직렬화, P1-2 좀비 카운터 제외 삭제, P2-3 잔량 전부인 단계 익절은 허용(분할만 부작용 없이 거름), P2-4 시험 보강(실제 생성자의 오늘 장부 복원·run_trader 배선 AST·ExitManager 시계 고정). 처분표는 설계 §7.
- **구현 리뷰 2회차(한정, P2 1):** 30분 하드 만료 선행은 기준 동작 유지(변경 없음, 시험으로 고정), 2차·3차 단계 가드 개별 시험 추가 — 제품 코드 무변경. 전체 UTC·KST 각 **2332 passed / 2 xfailed**, 격리 0.
- 검증: 신규 `tests/test_order_post_unknown.py` 64건(B1~B6·E0~E4, 시계·mtime 주입). 변이 kill — 1차 8종(브로커 불명 판정·전송 직전 재확인·ExitManager 훅·on_signal 분할 가드·폴백 가드·머리 게이트·엔진 BUY 조기 차단, 좀비 제외는 삭제됨) + 리뷰 반영 5종(생성자 장부 생성·배선·`allow_partial` 검사·flock·훅 무시). 전체 UTC **2327 passed / 2 xfailed / pykrx warning 1**, KST **2327 passed / 2 xfailed / pykrx warning 1**(기준선 2263 + 신규 64), 격리 위반 0.
- 주문·전략·위험 설정·`.env`·킬스위치 변경 0. 추가 KIS 호출 0.

## 2026-09-29 — ops: main `081ab6a` 배포 (PR #98 + 미배포였던 PR #97)

- **지시·대상:** 사용자 "배포 ㄱㄱ". PR #98(실거래 KODEX200 초과수익 원장·20:30 거래일 기록 대사·체결 조회 완결 판정) 필수 verify SUCCESS(1분56초) 뒤 검토 head `31f339a` 고정 merge commit → main `081ab6a`(병합 트리 = 시험 트리, 차이 0줄). 운영 checkout 은 `ee9f6a1`(PR #96 문서) 이었고 실행 PID 는 09-28 `d551ab9` 배포분이라 **PR #97(안전자산 자동 루프 삭제·백테스트 KOSPI 벤치마크 로더 교체)도 이번에 함께 반영**됐다.
- **배포 방식(사용자 승인, 09-28 과 같음):** 운영 checkout 의 사용자 소유 `config/evolved_overrides.yml` 미커밋 수정(09-26 00:00, 현재 봇 로드 중)을 보존하려고, `local_deploy.sh` 사본에서 청결 검사만 그 파일 한 줄 허용으로 좁히고 대상 커밋이 그 파일을 바꾸면 중단하는 검사를 더했다(나머지 절차 동일). 파일 내용은 읽지 않았다.
- 06:43 KST 장전·pending `[]`·부하 0.18·보호 지문 7종 기록 → 운영 verify **2263 passed / 2 xfailed / pykrx warning 1**(77.91초), 격리 0, 자동 롤백 없음. 이전 PID3162715(09-28 15:38) → **PID3388744, 06:45:15 KST 기동**. 기동 로그 `KIS API 연결 완료`·`KIS TR 세트: legacy`·`통합 트레이딩 엔진 시작`. 보호 지문 7종(설정 3파일·킬스위치 4경로) 배포 전후 동일, Toss 관측 서비스 inactive 무변경. 운영 checkout `main`=`081ab6a` 복귀(evolved_overrides 수정 보존).
- 사후(06:46·06:51): broker connected·pending 0·HTTP 500/EGW00201/EGW00215/토큰 오류 0·ERROR/Traceback 0·정체 루프 0·동기화 정상. 포트폴리오 `cash_ratio` **22.9%**(현금 약 488만 원, 보유 1종목) — 문서의 '현금 고갈(0.4%)'과 달리 봇 신규 매수가 가능한 상태다.
- 미관측(오늘 확인): 20:30 원장 첫 실행(`[초과수익] 원장 갱신`·`execution_day_status` 행·파일 생성), PR #97 반영분(안전자산 루프 부재·BacktestGate 레짐 지표 Yahoo 원천) — `docs/operations/monitoring-checkpoints.md` 09-29 절.
- 주문·전략·위험 설정·임계값·킬스위치·`.env` 변경 0.

## 2026-09-29 — feat: 실거래 KODEX200 초과수익 원장 (설계 A 구현, 09-29 06:45 KST 배포 main `081ab6a`)

- **교차 공급자 구현 리뷰(Codex, 요청 gpt-6-astra/high, rollout `gpt-6-astra`·`high`) REQUEST_CHANGES(P1 1·P2 3) 처분:** P1 — 벤치마크 캐시의 상한 예외는 상한만큼 **실제로 받았을 때만**(2페이지 실패 시 1페이지만 돌아와 긴 캐시가 짧게 덮이던 coordinator 보완 결함) / P2 — 스냅샷 계산일을 `positions_meta.json` 에 따로 둬 빈 스냅샷에서도 drift 기준 유지, 이력 append 전 손상 꼬리 복구, 제외 합계에서 원천 손익 결측을 `net_pnl_missing` 으로 따로 세고 전부 결측이면 null(한 줄에 결측 건수 표시). 시험 5건 추가(`bench_covered`≠`n` 판정 포함).
- **2단계 앞부분(기록 대사용, 돈 경로 무변경):** `KISBroker._query_daily_fills(…, status=None)` 에 완결 판정(모든 페이지 정상·헤더 D/E 종료·모순/반복 ctx·상한·미연결·예외는 미완, 기본값이면 요청·반환 동일 — 13개 페이지 시나리오 기준선 대조), `get_fills_for_date_checked(d) -> (fills, complete, reason)` 신규(정규화 실패도 미완). `TradeStorage.SCHEMA_SQL` 에 `execution_day_status` 표 1개(`CREATE TABLE IF NOT EXISTS`, 기존 표·`sync_from_kis` 무변경). 시험 43건.

- 신규 `src/analytics/excess_return.py`: DB 왕복 포지션(exporter `fetch_trade_records`→`build_ledger`) × KODEX200(069500, 봇 브로커 KIS 일봉 캐시)로 포지션마다 비용 차감 초과수익·원화 초과·손절 클립(진입 SL / 공통 5%)·overshoot 를 계산해 `~/.cache/ai_trader/excess_return/` 에 매일 전체 재계산 스냅샷·요약·일별 이력으로 남긴다. 분류는 설계 §5 판정 순서 ①~⑩(원천 NULL 손익 `pnl_missing` 은 `exits_missing`, `exits_aggregated` 를 `lots_ambiguous` 보다 먼저). 표본은 `bench_covered`<30 이면 `insufficient_sample`, 자동 판정 없음.
- `KRScheduler._run_excess_return_step`: 20:30 진화 블록 끝(evolve 성공·실패·부재 모두 뒤), `wait_for` 60초·예외 삼킴, 봇 `trade_journal.pool`(+`_db_available`)·브로커가 없으면 디스크를 건드리지 않고 건너뜀. 토요일 후속복기에서 요약 한 줄(HTML 이스케이프·계산일 포함).
- `scripts/export_risk_ledger.py`: `fetch_trade_records(fetch, days)` 분리(connect/disconnect 없음 — 봇 pool 보호), `exit_price` 가드를 SELL leg 없는 폴백으로만 이동(DB 직접 부분매도 포지션의 청산 복원), position 에 `entry_reason`·`exit_type`·`pnl_missing` 추가. **알려진 영향:** leg 로 exits 가 새로 복원된 risk cohort 포지션은 canary 기술 검증에 `net_pnl_mismatch` 가 새로 보일 수 있다(판정식 무변경).
- `scripts/review_risk_canary.py`: 벤치마크 식·파싱을 공용 모듈에서 import(ROOT `sys.path` 삽입, 판정식 무변경). `src/dashboard/data_collector.py`: `is_sync` 를 공용 규칙으로(`sync_detected` 청산 포함 — 표시 전용). `TradeRecord.is_sync`(진화·복기 표본)는 무변경.
- **2단계 — 20:30 거래일 기록 대사(설계 §5-1, 절충안 1단계):** `verify_day_records` 가 쓰기 큐 대기(20초) 뒤 오늘 KIS 체결(완결 판정 조회)과 DB `trade_events`(KR)를 종목·방향별로 대조(SELL 수량 합·BUY 존재·DB 에만 있는 BUY/SELL)하고, 오늘 SELL 이 있는 거래의 `trades.exit_quantity` ↔ SELL 이벤트 합을 교차 검증한다(손익은 `_reconcile_pnl` 사후 보정 때문에 비교하지 않음). 결과를 `execution_day_status` 에 upsert 하고 같은 실행의 원장에는 저장 성공과 무관하게 이번 결과를 쓴다(`day_status_saved`). 상태 표가 없으면 상태 없음으로, 표가 있는데 조회가 실패하면 파일을 쓰지 않고 중단한다. `complete` 의 뜻은 "불일치를 찾지 못함"(주문번호가 엔진 기록에 없어 완전성 증명은 아님). `sync_from_kis`·쓰기 경로 무변경 — 기동 시 일일 손익·거래 수 복원 입력 보존. 단계 시한 60→90초.
- **2단계 교차 공급자 리뷰(Codex, 요청 gpt-6-astra/xhigh, rollout `gpt-6-astra`·`xhigh`) REQUEST_CHANGES(P1 2·P2 3) 처분:** 체결 조회 완결 판정이 중간 페이지 헤더 이상·비연속 ctx 재등장을 누적(최종 D/E 로 지워지지 않음 — `status=None` 기본 경로는 무변경, 기준선 시험 무수정 통과), checked 정규화가 종목 6자리 영숫자·방향 `01`/`02`·가격 유한성까지 검증(방향 불명 행이 무시된 채 `complete` 되던 경로 차단), 대사 자체 시한 45초 — 초과 시 `incomplete(verify_timeout)` 을 **저장까지** 한다, 스냅샷 계산일을 `positions.jsonl` 첫 줄 헤더로 옮겨 한 번의 원자적 쓰기로(메타 파일 제거 — 쓰기 사이 실패로 drift 기준이 덮이던 경로 차단, 헤더 없는 옛 형식 호환), 이력 꼬리는 유효 JSON 이면 보존하고 줄바꿈만 보충. 대사 SQL 구조 시험 추가.
- **2단계 한정 재리뷰(같은 조건, rollout `gpt-6-astra`·`xhigh`):** 해소 4·부분 1, 새 P0·P1 0, P2 1(미배포 중간 형식 `positions_meta.json` 의 빈 스냅샷을 같은 날 전환하면 기준 삭제) → coordinator 가 옛 메타 날짜를 먼저 보고, 날짜를 알 수 없으면 회전하지 않게 고침(시험 2건·변이 kill). 이 마지막 수정은 리뷰를 다시 받지 않았다. 최종 전체 UTC·KST 각 **2263 passed / 2 xfailed**, 격리 위반 0.
- 추가 KIS 호출: 시세 TR 일봉 1회 + 체결 조회 1회(원장 TR, 장외 20:30)/거래일. 주문·전략·위험 설정·`.env`·킬스위치 변경 0.
- 전체 회귀(2단계 포함 최종): UTC **2234 passed / 2 xfailed / pykrx warning 1**, KST 1차 **1 failed**(`tests/test_toss_token_storage.py::test_two_process_observations_are_idempotent_and_never_clobber[False]` — Toss 토큰 저장소 2-프로세스 경합 `unsafe_storage`, 변경 파일 아님, 단독 반복 0/15 실패) → KST 2차 **2234 passed / 2 xfailed**. 격리 위반 0.
- 검증: 새 시험 49건(원장 36·스케줄러 13 — 손 계산·판정 순서·exporter 경유 분류·NULL/0 구분·멱등·drift·부분 응답·브로커 상한·배선 3경우·토요일 실행), 작성자 변이 6종 + coordinator 변이 1종 kill. 전체 UTC·KST 각 **2163 passed / 2 xfailed / 기존 pykrx warning 1**, 격리 위반 0. 작성 Claude Opus 5.5(요청 Opus/high), 리뷰는 커밋 뒤 교차 공급자.

## 2026-09-28 — docs: 실거래 KODEX200 초과수익 원장 설계 A (서면 설계, 구현 없음)

- [설계 문서](docs/superpowers/specs/2026-09-28-kodex200-excess-return-ledger-design.md): DB `trades`/`trade_events` 왕복 포지션(`export_risk_ledger.build_ledger` 재사용)을 같은 기간 KODEX200(069500, KIS 일봉) 과 비교해 비용 차감 초과수익(수익률·원화)과 손절 클립(진입 SL 또는 공통 5%)을 포지션당 한 행으로 계산한다. 20:30 에 DB 전체를 다시 계산한 스냅샷을 원자적으로 교체하고 일별 요약을 이력 파일에 한 줄씩 쌓는다(비작성자 리뷰 P1: 고정 행은 분할 체결 진입을 조기 확정 — 종결 = Σ매도 ≥ Σ매수). 벤치마크 식은 `review_risk_canary.position_benchmark` 를 공용 함수로 옮겨 한 구현만 쓴다. 표본 <30 은 판정 보류, 자동 판정·승격·설정 연결 없음.
- 추가 KIS 호출은 시세 TR 일봉 조회 1회/거래일(현재 2페이지, 상한 5 — 원장 TR 0, EGW00215 무관). 주문·전략·위험 설정·`.env`·킬스위치 변경 0, 코드 변경 0. 승인 범위는 비작성자 설계 리뷰까지.

## 2026-09-28 — chore: 안전자산 자동 운용 삭제·백테스트 KOSPI 벤치마크 교체 (PR #97, 09-29 06:45 KST 배포 main `081ab6a`)

- **안전자산(KOFR) 자동 운용 삭제 — 사용자 결정(운용 계획 없음):** `KRScheduler.run_safe_asset_loop`·`kr_safe_asset` 태스크·`_pick_safe_asset` 헬퍼·시험 삭제. 이 루프는 08-31 이후 검증 통과 0·매수 0 이었고(KIS 현재가에 종목명 없음), 이름 원천을 고친 뒤에도 후보 코드가 전부 다른 종목이라 스스로 꺼지는 상태였다. 브로커 직접 시장가 BUY/SELL 경로 하나가 사라진다. `StockMaster.get_name` 은 swing_screener 유니버스의 이름 폴백 분기가 참조하므로 유지(그 전엔 메서드가 없어 그 분기가 AttributeError). 런타임 상태 파일 `safe_asset_state.json` 은 건드리지 않는다.
- **백테스트 KOSPI 벤치마크 교체:** `scripts/` 4개(ab_exit_policy 의 KODEX200 폴백, backtest_strategies 레짐 지표 2차, backtest_t1_gate 체제 게이트, quick_backtest turn-of-month)가 09-17 에서 멈춘 FDR KS11 을 읽었다 → 신규 `kospi_benchmark.load_kospi_history`(과거 구간, Yahoo ^KS11 → KS11, end 포함 보정, 끝 없는 조회에서 마지막 봉이 직전 거래일보다 오래되면 경고). 공개 시세 실측: 09-01~09-23 범위 17행·끝 09-23 포함(UTC/KST 모두 — 조회 뒤 end 이후 행 절단), t1_gate 체제 게이트 끝 09-28(이전 09-17). quick_backtest 는 연구 venv(loguru 없음)라 공용 로더 대신 `YAHOO:^KS11` 기호만 교체. 새 레짐 캐시엔 실제 원천을 라벨로 남긴다(`kospi_fdr:FDR:YAHOO:^KS11`) — 기존 레짐 캐시 2개는 09-11 에서 끝나 정지 영향 없음.
  - **운영 영향(정정):** 운영 진화 게이트 `BacktestGate`(20:30)가 `scripts/backtest_strategies.py` 를 실행 중 동적으로 로드한다 → 레짐 지표 캐시가 없고 pykrx 가 실패하면 이제 Yahoo ^KS11 을 쓴다(이전: 09-17 정지 KS11). **배포 주의:** 이 스크립트는 새 `load_kospi_history` 를 import 하므로 운영 checkout 만 앞당기고 재시작하지 않으면, 이미 로드된 옛 `kospi_benchmark` 모듈에 그 함수가 없어 import 가 예외로 삼켜지고 삼성전자 대리 폴백으로 떨어진다 — 운영 checkout 은 재시작을 동반한 배포 때만 옮긴다.
- **EGW00215 원인 확정·수용(사용자):** 같은 계좌를 웹 대시보드 등에서 잔고 조회용으로 함께 쓴다. 09-28 거절 65건(전부 동기화 8434R, 재시도 흡수)은 외부 조회와 겹친 것 — **조치하지 않는다**.

## 2026-09-28 — ops: main `d551ab9` 배포 (PR #94/#95)

- PR #94(`71adac6`, KOSPI 원천·휴장일·toss 시험)와 #95(`d551ab9`, 장중 RS 기준값·약세장 필터 죽은 분기·안전자산 종목명) 모두 required verify SUCCESS 후 head 고정 merge commit. 병합 트리 = 리뷰·시험 트리.
- **배포 방식(사용자 승인):** 운영 checkout 의 사용자 소유 `config/evolved_overrides.yml` 미커밋 수정(09-26 00:00, 기존 봇이 로드 중) 때문에 `local_deploy.sh` 청결 검사가 막혀, 그 파일 한 개만 허용·보존하고 대상 커밋이 그 파일을 바꾸면 중단하는 사본으로 같은 순서(권한 확인→fetch→checkout→verify→restart→health, 실패 시 롤백)를 실행. 파일 내용은 읽지 않았다.
- 15:36 KST 장외·pending `[]`·broker pending 0·부하 0.27·보호 지문 7종 확인 → 배포 verify **2113 passed / 2 xfailed / 기존 pykrx warning 1**(74.51초), 격리 0, 자동 롤백 없음. 이전 PID2574272(09-26 06:36) → **PID3162715, 15:38:21 KST 기동**. 보호 지문 7종 배포 전후 동일, Toss observer inactive 무변경, 운영 checkout `main`=`d551ab9` 복귀(evolved_overrides 수정 보존).
- 사후(15:39): broker connected·pending 0·계측 available, 새 PID ERROR/CRITICAL/Traceback/EGW00215/루프 예외 0, EGW00201 1건(기동 직후 시세 몰림, 재시도). 휴장일 `202609 → 18일 (조회 2회)`·`202610 → 16일 (조회 2회)`, 합집합 26일.
- 재시작 전 계측(09-28 첫 거래일): EGW00215 65건 전부 portfolio_sync/account_summary(8434R, 시도 944·재시도 63) — 리미터 간격으로 설명 안 됨, 후속 조사. 장중 미관측(내일 확인): 08:30 변동성 원천·값, 스크리너 Yahoo fresh, 수확 shadow, 09:30 안전자산 영구 비활성 로그, 장중 RS 값 — `docs/operations/monitoring-checkpoints.md` 09-28 절.
- 주문·전략·위험 설정·임계값·킬스위치·`.env` 변경 0.

## 2026-09-28 — fix: 장중 RS 정렬 KOSPI 기준값·약세장 필터 캐시 소유자·안전자산 종목명 원천 (09-28 15:39 배포 main `d551ab9`)

- `kr_scheduler` 장중품질 경로의 RS 정렬(`_ib_kospi_chg`)이 `get_kospi_change()` 에 없는 키 `c1` 을 읽고 `c5`(5일 변화율)로 떨어져, 종목의 **당일** `change_pct` 를 KOSPI **5일** 변화율로 나눠 "지수 대비 강세(+5점)"를 판정했다. 주석의 의도("KOSPI 오늘 등락")대로 `bot.risk_manager._market_trend["kospi_pct"]`(kr_market_trend 루프가 2분마다 `fetch_index_price("0001")` 로 갱신)를 3분 이내일 때만 쓴다 — 추가 KIS 호출 0. 캐시가 없거나 묵으면 0.0 → 기존처럼 RS 보정 정렬 생략(`> 0.3%` 일 때만 적용). 모듈 헬퍼 `_intraday_kospi_change` + 시험 3건.
- 운영 영향: 장중 돌파 후보의 **정렬 순서만** 바뀐다(후보 자격·점수 임계·변동률 상한·일일 한도 무변경). 주문·위험 설정 변경 0.
- 검증: RS 시험 4건(헬퍼 3 + 호출부 구조 1 — 되돌림 변이 c5 복귀·`bot.engine.risk_manager` 참조 kill), 약세장 필터 구조 시험 1건(ETF 두 건 조회·추세 캐시 미사용), 안전자산 시험 7건(헬퍼 4 + **제품 후보 목록으로 실제 루프 실행** 3: 전부 미매칭 → 첫 주기 종료·주문 0, 마스터 없음 → 재시도·주문 0, 매칭 → 1회만 검증). 변이 kill: 필터 engine 참조·빈 이름·키워드 생략·영구 비활성 return 제거·SAFE_VALIDATED 오대입. Codex 교차 리뷰(요청 gpt-6-astra/xhigh, 실제 모델 미노출) — RS 수정 APPROVE_WITH_CONDITIONS(P2 반영), 필터·안전자산 1차 REQUEST_CHANGES(P1 캐시 부분 실패·P2 루프 미고정) → 위와 같이 반영.
- **약세장 필터 죽은 분기 삭제:** 장중 자동 시그널의 약세장 필터("우선 RiskManager 캐시 활용")는 `bot.engine.risk_manager._market_trend` 를 읽었지만 그 캐시는 `bot.risk_manager` 에만 있어 한 번도 쓰이지 않았고 실제 동작은 늘 KODEX200/KOSDAQ150 ETF 시세 조회였다. 소유자를 고쳐 캐시를 쓰게 하는 안은 Codex 교차 리뷰 P1(그 캐시는 한쪽 지수 조회 실패도 0% 로 채워 가중 -0.9% 로 차단을 놓칠 수 있음)로 기각하고, 죽은 분기만 지웠다 — **동작 변화 0**.
- **안전자산 후보 종목명 원천:** KIS 현재가(FHKST01010100) 응답엔 종목명(`hts_kor_isnm`)이 없어 08-31 이후 1278회 전부 "이름 조회 실패(API 장애 추정)"로 5분마다 후보 4종 현재가만 조회하며 재시도했다(검증 통과 0, 매수 0). `StockMaster.get_name`(DB) 으로 이름을 읽는 `_pick_safe_asset` 헬퍼로 교체. 마스터 이름으로 보면 후보 코드 3개가 주석과 다른 종목(458730=TIGER 미국배당다우존스, 357870=TIGER CD금리투자KIS(합성), 273130=KODEX 종합채권(AA-이상)액티브)이고 152470 은 목록에 없어 **전부 미매칭 → 설계대로 "자동 운용 영구 비활성" 후 루프 종료**(주문 0). 실제 운용은 올바른 후보 코드 선정(사용자 결정) 뒤.

## 2026-09-28 — fix: KOSPI 지수 원천 정지·KR 휴장일 누락·toss 시험 시계 (09-28 15:39 배포 main `d551ab9`)

- **KOSPI 일봉 원천 (돈 경로 — 모멘텀 계열 신규 매수 사이징):** FDR 0.9.110 `DataReader("KS11"/"KQ11")` 는 KRX 가 아니라 GitHub `fdr_krx_data_cache` CSV 를 읽고 읽기 실패를 삼킨다. 상류 지수 파일이 09-17 장중 부분봉(6724.34, 거래량 절반)에서 멈춘 뒤에도 예외 없이 오래된 프레임을 돌려줬고, 변동성 타게팅은 KS11 이 예외를 낼 때만 폴백해 09-17 자료의 실현변동성 31.8%/×0.786 을 매일 '오늘' 날짜로 캐시에 기록했다(노후 3일 가드 무력화).
  - 신규 `src/utils/kospi_benchmark.py`: 스크리너에 있던 날짜·이력 검증(당일 부분봉 또는 직전 KR 거래일만 fresh, 50행 이상·날짜 엄격 증가·종가 유한 양수, 실패 우선순위)을 옮기고 원천 순서를 `YAHOO:^KS11` → `KS11` 로 바꿨다. 스크리너 속성 계약·15초 대기·로그 형태는 유지.
  - 변동성 타게팅: 같은 로더(+최후 폴백 `069500`, 같은 검증)를 쓰고 신선한 자료가 없으면 캐시를 쓰지 않는다 → 기존 3일 노후 가드가 다시 작동. 캐시에 `last_bar_date`·`source` 추가. 임계 25%·하한 0.4·|12%| 이상치·20일 창 무변경. 진단 추정 31.81%/×0.786 → 약 31.36%/×0.797(배포 후 실측 필요).
  - 스크리너 실제 변화: Yahoo 가 유효하면 KS11 을 읽지 않고, KS11 의 직전 거래일 날짜 장중 부분봉이 fresh 로 통과하던 경로를 막는다(09-18 에 09-17 부분봉이 채택될 수 있었다).
  - 수확 shadow 체제 게이트: 같은 로더 + 백테스트와 같은 규칙(종가 > 20일선). 신선하지 않으면 실행을 실패로 올려 커서·상태를 저장하지 않고 기존 10분 재시도를 탄다. 09-18~09-23 D0 는 이미 유실됐고 복구하지 않는다.
  - 주간 전략 분석 지수(`YAHOO:^KS11`/`^KQ11`)와 성과리포트 벤치마크(`YAHOO:^KS11`, end 배타 경계라 하루 더 조회)는 기호만 교체.
  - 알려진 한계: KS11 2순위는 상류가 장중 부분봉을 직전 거래일 날짜로 남기면 날짜 검사를 통과한다. `scripts/` 백테스트는 아직 KS11 을 쓴다.
- **KR 휴장일 누락:** 엔진 `is_kr_market_holiday` 는 KIS 동적 자료만 믿었고, KIS 휴장일 조회(CTCA0903R)는 한 응답이 약 24일치에서 끝나(운영 로그 `202609 → 7일`) 09-25(추석)가 빠졌다. 봇은 09-25 를 거래일로 처리해 LLM 레짐 8회·안전자산 루프 70회·스크리너·동기화·변동성 갱신을 돌렸다(주문 0).
  - 엔진 판정을 `utils.session` 과 같은 동적 ∪ fallback 으로 맞췄다. fallback 목록은 session 한 곳으로 합쳤다(엔진은 import). `engine.set_kr_market_holidays` 가 session 에도 같은 동적 집합을 넣어 session 경유 판정(KOSPI 벤치마크 신선도·스크리너·청산 영업일 등)도 KIS 휴장일을 본다(추가 방향만).
  - `fetch_holidays`: 응답의 가장 늦은 날짜가 월말보다 이르면 그 다음 날을 BASS_DT 로 **새 첫 조회**를 보낸다(연속조회 의미에 기대지 않음). 월말 도달·진전 없음(가장 늦은 날짜 < 커서)·빈 응답·4회 상한에서 정지, 매 호출 리미터 경유. **월말까지 확인한 결과만 캐시**하고 덜 덮은 결과·실패는 수집분만 반환한다. 호출 수는 기동 시 약 2회 → 약 4회(월별 2회), 매월 25일 이후 익월 갱신 1회 → 2회.
  - fallback 교정(우주항공청 월력요항·관공서의 공휴일에 관한 규정·KRX 휴장 공지): 2026 설날 01-27~29(실제 개장일) → 02-16~18, 05-01 근로자의 날·06-03 지방선거·07-17 제헌절 추가, 2027 02-10·06-07(현충일은 대체 대상 아님)·10-13~15 삭제 → 추석 09-14~16, 연말 휴장 2026-12-31·2027-12-31 추가. 합집합이라 잘못 든 날은 KIS 가 되돌릴 수 없으므로 확정된 날만 둔다(2027-07-19 제헌절 대체 등 불확실한 날은 KIS 동적 자료에 맡김).
  - 참고(범위 밖): `utils.session.set_kr_holidays` 는 어디서도 호출되지 않아 session 경유 모듈은 fallback 만 본다.
- **toss 관측 시험:** `test_later_chunk_failure_preserves_success_and_job_local_degradation[circuit_open-provider_failure]` 가 부하 호스트에서 원장 fsync 약 390회로 실시간 5초 예산을 넘겨 circuit_open 경로에 닿기 전에 budget_skip 으로 끊겼다(09-27 KST 전체 회귀 첫 시도, `provider_failures=0, budget_skips=12`). `setup_runner` 등의 기본 clock 을 고정 시계로 바꿨다. 단언·예산·표본 무변경, fsync 지연 주입으로 수정 전 실패/후 통과 재현.
- **코드 변경 없음(판정):** EGW00215 는 09-24·25 가 추석 휴장이라 PR #90 계측이 아직 거래일 표본을 못 봤다 → 09-28 장 마감 뒤 07:17 기준선과 차분해 호출 주체별로 판단. 만료 macro 경고는 이미 프로세스당 1회(09-24 07:30, 09-27 22:00)이며 만료 파일(`manual_macro_overrides.json`, 12/12 만료) 정리는 사용자 소유 데이터. KOSPI200 구성 0(pykrx KRX 로그인)은 유니버스 정렬 우선순위에만 영향.
- **검증:** 최종 `58484f8` 전체 UTC **2101 passed / 2 xfailed / 기존 pykrx warning 1**(73.37초), KST 같은 결과(74.60초), 격리 위반 0(1차 후보 `51efdeb` 는 각 2099 passed). 작성자와 분리한 리뷰어(요청 opus/xhigh, 실제 모델 미노출) — KOSPI APPROVE_WITH_CONDITIONS(P2 2건: 성과리포트 end 경계 반영, fallback 오류는 휴장일 커밋에서 교정), 휴장일 APPROVE_WITH_CONDITIONS(P2 2건 반영). 교차 공급자 Codex(요청 gpt-6-astra/xhigh, read-only, 실제 모델 미노출) 1차 `51efdeb` APPROVE_WITH_CONDITIONS(P0/P1 0, P2 2건: 미완결 캐시·session 동적 자료 미전달) → `58484f8` 반영 → 2차 차이분 **APPROVE**(신규 지적 0). 변이: 휴장일 M0·M2·M3·진전 판정·부분 캐시·session 전파 kill(M1 은 결과 동일한 등가 변이). 주문·전략·위험 설정·임계값 변경 0, 운영 배포·재시작 없음.

## 2026-09-28 — 미국 거래 영구 중단 반영 (`--market` 기본값 kr)

- 사용자 결정으로 미국 증권 거래를 영구 중단한다. 운영 systemd 는 이미 `--market kr` 로 기동 중이라 동작 변경은 없고, `scripts/run_trader.py` 의 `--market` 기본값을 `both` → `kr` 로 바꿔 수동 기동 실수로 US 엔진이 켜지는 일을 막는다(`us`/`both` 는 명시 시에만). CLAUDE.md US 전략 절에 중단 사실과 "US 시험·적용은 예외 처리" 규칙을 명시. `config/default.yml` 의 `us:` 섹션과 `us_market_expert`(KR 레짐 입력)는 유지.
- 참고: 09-23 점검에서 발견한 LLM 종가점검 매도의 일지 사유 오기록(`fill_detected`)은 `3dee0e2`(PR #92) 로 이미 수정·배포됨(운영 a454277, 09-26 06:36 기동) — 이 PR 범위 아님.

## 2026-09-23 — ops: main `e5ae602` 사후 점검 완료 (PR #90/#91 병합·배포)

- PR #90 `4db5141` 및 PR #91 `e5ae6026b54af3e7efef5e692ba8772390dd03f4`를 병합했다. #91 required CI
  run `35872425856`은 SUCCESS(1분50초)였다. 배포 verify는 **2076 passed / 2 xfailed / 기존 pykrx
  warning 1**, rc0, 격리0이었고 새 PID `2386785`가 23:18:02 KST 기동했다.
- 23:21:14 KST 사후 점검에서 같은 PID, broker connected, pending/stale/failing 0, 계측 available을
  확인했다. 7개 보호 fingerprint·주문/전략/risk/config/kill은 무변경이다. 상세 [제한 릴리스 원장](docs/operations/release-2026-09-23.md).
- macro/LLM sell reason/freshness 등 장중 자연 이벤트 항목은 미관측이며, 전체 engine `5a2fab8`/N3와
  C/F/G/R/install blocker는 미승격이다. credential rotation/history도 미해결이다.

## 2026-09-23 — fix(deploy): 비대화형 인증 사전검사와 제한 릴리스

- `local_deploy.sh`의 평문/표준입력 인증 폴백을 제거했다. 비파괴 `sudo -n -l` 권한 확인 실패 시 Git 변경·검증·재시작 전에 중단하며 실제 재시작도 `sudo -n`만 사용한다.
- 기존 실패 시 이전 SHA 복구와 exit1/복구 실패 exit2 의미를 유지한다. 테스트용 lock 재정의를 추가해 운영 lock에 접근하지 않는다.
- 새 인증·배포·복구 시험7건과 기존4건이 통과했다. 실 sudoers/systemd를 실행한 시험은 아니며 인증정보 교체·Git 이력 정리는 별도 후속이다.
- PR #90은 main `4db5141`에 병합했다. 전체 engine 개발선은 설치/전체 C/F/G/R 차단 때문에 운영 후보에서 제외한다. 주문·전략·위험 설정 유지. 실제 배포 결과는 [제한 릴리스 원장](docs/operations/release-2026-09-23.md)에 구분해 기록한다.

## 2026-09-23 — fix(ops): 호출 주체 계측·매도 원인 보존·지수 신선도·만료 경고 (미배포)

- 오늘 EGW00215 202줄은 broker/limiter 중복 기록으로 실제101건이었다(09-21:95,09-22:118). 증가 원인으로 보유 종목 수를 확정하지 않는다.
- KR GET의 논리 호출·HTTP 시도/재시도·페이지·거절을 고정 차원으로 계측하고 `/api/health`에 노출한다. sync/재조회/fill/startup/batch/dashboard를 구분한다. 추가 KIS·POST·한도·TTL·재시도 정책 변경0.
- 실제 `Fill.reason`을 일지/DB/복기에 보존, LLM 종가 판단은 `llm_eod`. TradeStorage의 문구 재분류도 명시적 LLM 유형을 보존한다. 리스크 재진입 분류는 무변경, 원인이 없으면 추정하지 않는다.
- KOSPI 마지막 봉·가격·정렬을 검증하고 기존 FDR Yahoo 지수로 대체한다. 오래된 자료는 MRS/LLM c5/c20에서 제외하며 종가 LLM의 5일 등락을 '오늘'로 잘못 표시하던 문구도 정정했다. neutral 호환 폴백을 새 매수 차단 정책으로 확대하지 않는다.
- 같은 만료 macro 자료는 요약 경고1회만 남기되 파일 재조회·만료 무시 규칙은 유지한다. 실제 오버라이드/운영 설정은 무변경.
- 재현·검증·한계와 다음 main 정합화 경계: [09-23 관측 결함 보고서](docs/reviews/operational-findings-2026-09-23.md). 운영 배포·재시작·과거 일지 수정 없음.

## 2026-09-22 — ops: main `d337494` 운영 반영 (PR #88 병합·배포·재시작)

- **지시·대상:** 사용자 지시 "PR머지하고 운영배포까지 가자". PR #88 `fix/kis-pagination-protocol`(연속조회 요청 헤더 `tr_cont` — 2페이지째부터 `N` · `get_positions_for_account` 의 헤더 `D`/`E` 종료 판정 통일 · 취소 POST 재시도 유지의 특성화와 "취소는 멱등" 문장 정정)을 병합하고 main 을 운영에 반영했다. 운영 checkout `d1e8b2f` → `d337494`.
- **운영에서 실제로 바뀌는 것:** 제품 경로 변경은 `src/execution/broker/kis_kr.py` 하나다. **1페이지로 끝나는 조회(현재 운영: 보유 1종목)는 요청이 바뀌지 않는다** — 2페이지 이상에서만 요청 헤더 `tr_cont: N` 이 붙고, 외부계좌 표시용 조회는 마지막 페이지 뒤의 불필요한 원장 호출 1회가 없어진다.
- **병합 전 확인:** head `9c3f6ff` 의 필수 verify SUCCESS. 독립 재현(요청 opus/xhigh) **APPROVE** — 기준선과 브랜치 양쪽에서 실제 요청(headers·params·호출 횟수)을 떠 비교해 1페이지 요청 diff 0줄, 변이 8종 kill. 교차 공급자 리뷰(Codex, 요청 gpt-6-astra/xhigh) **APPROVE(P0·P1·P2 0)**. coordinator 가 제품 diff 를 직접 검토했다. `mergeable CLEAN` 에서 merge commit 방식으로 병합(2026-09-21T22:21:45Z).
- **배포 전 점검(07:22 KST, 개장 전):** pending `[]`, 부하 1.24. 운영 트리 청결은 배포 스크립트가 검사한다.
- **배포:** `scripts/deploy/local_deploy.sh d337494…` → 운영 서버 verify **1982 passed / 2 xfailed / 경고 1(pykrx)**(90.29초), 격리 위반 0·문법·비밀정보 검사 통과 → 재시작 → 헬스 통과(자동 롤백 없음). 이전 PID1453603 → **PID1546587, 07:24:06 KST 기동.**
- **사후 점검:** 기동 로그 `KIS API 연결 완료`·`KIS TR 세트: legacy`·`통합 트레이딩 엔진 시작`. ERROR/Traceback 0(종료되던 이전 PID 의 `Unclosed client session` 1건은 기지의 종료 잡음). 170초 시점 `ops_check`: HTTP 500 0·EGW00201 0·원장 EGW00215 0·토큰 오류 0, 루프 정체·실패 누적 없음, pending `[]`, `cash_ratio` 0.43%(매수 불가 상태 그대로). Toss 관측 서비스 PID3335469 무변경.
- **하지 않은 것:** `.env`(`KIS_TR_SET`)·설정·킬스위치·주문·Toss grant/토큰 변경 0. 신 TR 전환은 runbook 의 실계좌 확인 항목이 닫힌 뒤 별도 지시로만 한다.
- **남은 일:** 배포 뒤 운영 checkout 이 `d337494` 에 **detached** 로 남아 있다(배포한 세션이 worktree 격리라 다른 checkout 에 git 을 실행할 수 없었다 — 트리는 main 과 동일하므로 재시작은 필요 없다). `git -C /home/ubuntu/projects/qwq-ai-trader checkout main` 후 `pull --ff-only origin main` 으로 복귀한다.

## 2026-09-21 — fix(kis): 연속조회 요청 헤더 `tr_cont` 와 형제 루프의 종료 판정 통일 (운영 동작 변경 2건)

- **무엇 ①(연속조회 요청):** `_api_get` 에 `tr_cont: str = ""` 인자를 더해 빈 문자열이 아닐 때만 요청 헤더 `tr_cont` 로 싣는다. 연속조회 루프 3종(`get_positions`·`get_positions_for_account`·`_query_daily_fills`)이 **첫 페이지는 지금과 똑같이** 호출하고 2페이지째부터만 `tr_cont="N"` 을 보낸다. `_get_headers` 는 손대지 않았다(원래 `tr_cont` 를 넣지 않는다).
- **왜:** 공식 저장소(`koreainvestment/open-trading-api`)의 모든 연속조회 예제는 다음 페이지 요청에 `tr_cont="N"` 을 보낸다. 제품은 응답 헤더로 종료만 판정하고 요청에는 아무것도 싣지 않아, **2페이지 요청이 1페이지를 다시 받을 수 있었다** — 그러면 "ctx 키가 이전과 같으면 중단" 가드가 조용히 잘린 목록으로 끝낸다(잔고·체결 누락).
- **무엇 ②(형제 루프의 종료 판정 통일):** `get_positions_for_account` 의 페이지 루프에만 없던 응답 헤더 종료 판정(`_tr_cont` 가 `D`/`E` 면 중단)을 다른 두 루프와 **같은 한 줄**로 넣었다. 이 루프는 빈 ctx 키만 보고 끝나는데 KIS 는 마지막 페이지에도 ctx 키를 채워 보내므로(2026-09-15 EGW00215 반복의 원인과 같은 것), 마지막 페이지 뒤에 원장 호출이 한 번 더 나가고 있었다.
- **미체결 조회(`get_exchange_open_orders`)의 잘림 처리는 PR #81 이 같은 함수에서 다룬다 — 이 PR 은 건드리지 않는다.**
- **무엇 ③(취소 POST):** **코드 0줄** — 취소의 `retry=True` 를 유지하고 근거를 "멱등이라서"에서 효과 한정 논증으로 고쳐 적었다(재전송 대상 5xx 다수는 접수 전 거절 · 전량 취소는 `ORGN_ODNO` 하나를 겨냥해 두 번 닿아도 새 노출 불가 · 응답 유실 시 `False` 는 `retry=False` 에서도 같다). 재시도를 빼면 보호 취소(90초 SELL 폴백·10분 BUY 정리) 성공률만 떨어진다. 특성화 시험으로 고정.
- **운영에서 실제로 바뀌는 것:** **`get_positions`·`_query_daily_fills` 는 1페이지로 끝나는 계좌(현행 운영 계좌)에서 요청이 한 바이트도 바뀌지 않는다** — 헤더·params·호출 횟수 전부 동일(헤더 dict·params dict 전량 등식으로 고정). 달라지는 것은 둘이다: ⓐ 보유 종목/당일 체결이 2페이지를 넘을 때 2페이지째 요청에 `tr_cont: N` 헤더 한 줄이 붙는다, ⓑ **`get_positions_for_account`(외부 계좌 표시용)는 마지막 페이지 뒤의 불필요한 원장 호출 1회가 없어진다** — 헤더가 `D`/`E` 인데 ctx 키가 채워져 오던 응답에서 호출이 2회 → 1회로 줄어든다(원장 TR 초당 1건 제한을 덜 쓴다).
- **검증:** 신규 `tests/test_kis_pagination_protocol.py` 10건(가짜 HTTP·실 KIS 0, 진짜 `_api_get`·진짜 `_get_headers` 를 통과시켜 요청을 스냅샷) — 세 루프의 1페이지 요청이 **헤더 dict·params dict 전량 등식**으로 기준선과 같다(기대 dict 는 제품 코드에서 옮긴 리터럴), F→M→D 3페이지의 `(미송신)→N→N` 과 행 합산, 같은 페이지 재시도(HTTP 500)에서도 헤더 유지, `get_positions_for_account` 의 "헤더 D + 채워진 ctx" 1페이지 호출 1회와 F→D 2페이지 합산, 취소 재시도 특성화(두 전송의 본문·`hashkey` 헤더 동일). ②는 **RED 먼저** 고정했다(같은 표본에서 호출 2회 → 1회, 2페이지 표본 3회 → 2회). 기존 가짜 `_api_get` 4곳(`test_kis_ledger_pagination_2026_09_15.py` 2 · `test_kis_tr_switch.py` 1 · `test_review_fixes_2026_09.py` 1)은 **기대값 그대로** 시그니처만 `tr_cont=""` 를 받게 넓혔다. 지정 5파일 UTC/KST 각 **117 passed**·격리 0건. 변이 3종(F3 의 종료 한 줄 삭제 · 1페이지 params 에 키 추가 · `_api_get` 이 1페이지에도 `tr_cont` 를 실음) 전부 kill.
- **하지 않은 것:** 미체결 조회(`get_exchange_open_orders`)는 손대지 않았다 — 잘림 처리는 PR #81 이 같은 함수에서 이미 한다(`symbol` 을 물은 호출이 첫 페이지에 없고 헤더가 F/M 이면 `None`). 페이지 루프 자체, `custtype` 헤더도 그대로. 배포·재시작·`.env` 변경 0.

## 2026-09-22 — ops: main `2358936` 운영 반영 (PR #84 병합·배포·재시작)

- **지시·조건:** 사용자 지시 "#84 교차 리뷰 통과하면 머지하고 운영 반영". PR #84(다른 세션 작성 — 취소 0건인 '살아 있는 SELL' 위 재발행 금지, PR #81 교차 리뷰의 잔존 결함 P1-5)의 교차 공급자 리뷰(Codex, 요청 gpt-6-astra/xhigh, 세션 기록상 같은 값·리뷰어 자신은 실효 모델·effort 미확인으로 보고, 전부 정적)는 1~6회차 병합 불가 → **7회차 병합 가능(순증 P0·P1·P2 0, 최종 head `9fe95ed`·기준 main `d3954a7`)**. 6회차의 P1 은 #83(면제 가드)과의 병합 상호작용이었고 처분 뒤 7회차가 해소를 확인했다. 리뷰어가 수용한 순증 위험은 문서화된 '지연'뿐(분할 매도 첫 회 대기 20/60초, 판단 불가 180초 예산, 거래소 생존 확인 시 상한 없는 유지 + 사람 경보). 회차별 기록은 PR #84 코멘트.
- **통합 전 확인(이 세션):** 리뷰를 중복으로 돌리지 않고 작성 세션의 판정을 기다렸다. 최종 head 의 필수 verify SUCCESS·`CLEAN`·Draft 해제 확인. 제품 diff(`src/core/engine.py` +400·`src/schedulers/kr_scheduler.py` +112)의 구조를 직접 읽음 — 새 `EventType.HEARTBEAT` 핸들러는 엔진이 이미 10초마다 발행하던 이벤트에 붙고, 유지분(`_pending_cancel_keep`)이 없으면 즉시 반환·처리 5초 상한. `7ce54b4` 의 첫 verify 실패는 #84 와 무관한 `tests/test_toss_observer_service.py::test_stop_during_startup_does_not_wait_for_job_timeout`(실시간 타이밍 시험, #79 가 잔여로 기록한 파일) 1건 — 실패 job 재실행으로 SUCCESS.
- **배포 전 점검(00:49 KST, 장 마감 후):** pending `[]`, 브로커 연결, 운영 트리 청결(`d3954a7`), 설정3파일·킬스위치4경로 지문이 09-21 20:37 기록과 동일, 경합 pytest 없음·부하 1.0.
- **배포:** `scripts/deploy/local_deploy.sh 2358936` 00:49:40 시작 → 운영 서버 verify **1972 passed / 2 known xfailed / 기존 warning 1**(74.7초) → 재시작 → 헬스 통과, 00:51:12 `[완료]`(자동 롤백 없음). 이전 PID1409857(09-21 23:06:23 기동) → **PID1453603, 00:51:02 기동.** 운영 checkout 은 `main` 으로 복귀(트리 동일).
- **사후 점검:** `KIS API 연결 완료`·`KIS TR 세트: legacy`·`통합 트레이딩 엔진 시작`. 새 PID 의 ERROR/CRITICAL/Traceback 0(집계된 1건은 종료되던 이전 PID 의 `Unclosed client session`). 160초 시점 `ops_check`: 원장 EGW00215 0·토큰 오류 0, 기동 직후 시세 TR(FHKST01010100) EGW00201 2건은 재시도 성공·반복 없음(09-21 20:44 배포 때와 같은 시작 버스트), 루프 정체·실패 누적 없음, pending `[]`. 지문 7경로 전후 동일, Toss 관측 서비스 PID3335469 무변경. `.env`·설정·킬스위치·주문 변경 0.
- **운영 메모:** 작성 세션의 6회차 Codex 러너가 시한 없는 샌드박스 프로브의 종료 단계에서 49분 멈췄다(PR #81 4회차와 같은 증상 — Codex 장애 아님, 대조 실험 9초 정상). 이 세션이 원인·해법을 알렸고 작성 세션이 자기 프로브 프로세스만 종료해 진행했다. 이후 러너에는 프로브 180초 시한이 들어갔다.
- **남은 것:** 이번 경로는 분할 매도 SELL pending 이 있어야 돌므로 현금 고갈 중에는 관측되지 않는다 — 확인 항목은 `docs/operations/monitoring-checkpoints.md` 맨 위. 주문 ID 단위 대사 부재·첫 10분 BUY pending 의 청산 차단·거래소 조회 첫 페이지 한계는 `docs/risk/risk-and-exit.md` 의 잔존 위험 그대로.

## 2026-09-21 — fix(engine,scheduler): 취소 실패한 '살아 있는 분할 SELL' 위 재발행 금지 — 분할 매도 이중 발행 (미배포, PR #84)

PR #81 교차 리뷰 P1-5(당시 '최우선 후속 과제'로 기록)의 수정이다. PR #81 위에 쌓아 작업했고, #81·#83 이 main 에 병합된 뒤 최신 main 을 병합했다 — #83 이 SELL 폴백 루프 머리에 넣은 자동매도 금지 종목 분기와 제출 직전 면제 재검사는 이 PR 이 옮긴 `_fallback_stale_sell` 안으로 그대로 이식했고(main 의 루프 본문과 정규화 비교로 누락 0 확인), 스케줄러에서는 #83 의 면제 SELL 생존 확인(`await`) **뒤에** 이 PR 의 pending 세대 재검증이 온다. **배포·재시작·주문·설정 변경 0.** 현금 고갈로 봇 매매가 없어 두 경로 모두 현재는 실행되지 않으며, 매수 재개 시점부터 의미가 있다.

- **결함:** `KISKRBroker.cancel_all_for_symbol` 은 미연결·hashkey·rt_cd≠0·예외를 전부 삼키고 0 을 돌려준다. 100주 보유·1차 익절 10주 지정가 SELL 활성·취소 실패에서 ① 엔진 90초 폴백이 반환값을 보지 않고 시장가 10주를 추가 제출(합계 20주는 보유 수량 안이라 KIS 가 거절하지 않는다) ② 스케줄러 `_cleanup_stale_pending`(별도 장부, 3분)이 양쪽 pending 을 풀고 `rollback_stage` → ExitManager 가 같은 10주를 재발행. 체결됐으나 미반영인 경우엔 롤백이 `ExitManager.on_fill` 의 stage 승격까지 지운다. 두 경로 모두 RED 시험으로 재현했다.
- **적용 범위 = 분할 매도만, 판정은 등록 시점의 의도:** 과매도는 `원 주문 수량 < 보유 수량` 일 때만 가능하다. 발행 의도가 전량인 청산(손절·트레일링·EOD)은 원 주문이 살아 있으면 KIS 가 주문가능수량 0 으로 거절한다 → **두 경로 모두 종전 그대로 두어 손절 지연을 만들지 않는다**(분할로 발행됐다가 채택 시점에 수량상 전량이 된 경우는 엔진만 전량으로 보고 스케줄러는 분할 표식대로 관문을 탄다 — 결과는 과매도가 아니라 스케줄러 쪽 해제 지연, 한계에 기록). 분할 여부는 발행 의도로 남긴다 — 엔진은 SELL 수량을 정하는 **같은 스냅샷**에서 `metadata.quantity < 보유` 이고 `exit_action` 이 없거나 `sell_partial` 일 때만 분할(`sell_all`·`replacement_exit`·수량 미지정은 전량)로 보고 `_pending_signal_cache[종목]["sell_partial_intent"]` 에 남긴다. 스케줄러는 `_partial_exit_pending[종목] = 등록 시각`(`sell_partial` 발행 시). 현재 수량 비교·`pending_stage`·호가 조회 await 뒤의 보유량으로 추정하면 늦은 잔고 스냅샷이나 '롤백 없는 해제' 뒤의 새 손절을 분할로 오분류한다.
- **설계:** 주문 생존의 근거는 거래소 실 미체결(브로커 인메모리 장부는 1차 힌트)이고, 엔진은 '취소→시장가 재발행', 스케줄러는 '청산 의도(stage) 롤백'의 유일한 실행자다. 둘 다 같은 판정 함수 `RiskManager.stale_order_still_live(symbol, side, confirm)`(PR #81 의 `_stale_buy_still_live` 를 방향 인자를 받도록 일반화)로 **생존이 부정되기 전에는 자기 행동을 하지 않는다.** 장부 확인은 방향까지 본다 — 취소 건수는 종목 단위라 같은 종목의 다른 주문(해제된 BUY 잔량 등)이 취소된 1건을 SELL 취소로 읽지 않도록 "취소 뒤에도 활성 SELL 이 장부에 남았는가"로 판정한다. 남지 않았으면(취소 성공) 두 경로 모두 종전 그대로(지연 0).
- **엔진(분할):** 포지션 없음 → 종전 해제. 취소 실패 가능 첫 회는 추적 여부와 무관하게 조회 없이 대기(장부는 완전 체결·취소 성공에서만 빠진다 — 미추적인데 pending 이 남았다면 FillEvent 가 오는 중), 20초 뒤 취소 재시도. 그 뒤 거래소에 있으면 재주문 없이 유지(상한 없음, 재시도 간격 60초로 백오프, ERROR 로그 1회 + 5분 넘으면 헬스 모니터 교착 경보), 없거나 브로커 미추적이면 종전 시장가 폴백(원 주문 수량), 마지막 비-판단불가 판정 뒤 **180초**가 지나도록 판단 불가뿐이면(처음부터면 등록 후 270초 = 종전 최장 보유 90초×3) **재주문 없이** 해제 — 횟수가 아니라 시간 예산이다. 재시도 간격은 직전 판정을 따른다(생존 확인 직후만 60초).
- **스케줄러(분할, stale·고아 루프 공통):** 브로커 미추적 → 종전 즉시 해제. 추적 중 첫 회 → 60초 스로틀만큼 대기. 그 뒤 거래소에 있으면 해제·롤백 없이 유지(상한 없음) + 텔레그램 CRITICAL(pending 당 1회), 없으면 종전 해제+롤백, 판단 불가가 **연속** 2회(등록 후 약 5분 — 엔진 270초와 같은 예산)면 이 장부와 엔진 pending 만 풀고 **stage 는 롤백하지 않는다**: 손절·트레일링 판정은 다시 열리고 같은 분할 익절의 재발행은 ExitManager pending 검증자가 계속 막는다.
- **재시도 구동:** stale 루프는 SIGNAL 이 와야 돌고 스케줄러 장부는 부분체결만 돼도 지워진다 → 유지분의 재시도만은 엔진 하트비트(10초, 직렬 큐)의 `RiskManager.on_heartbeat` 가 구동한다(간격이 지난 유지분을 오래 기다린 순으로 모두 — 하트비트당 한 종목이면 간격이 10초×종목 수로 늘어난다). SELL 폴백 한 종목 처리를 `_fallback_stale_sell` 로 옮겨(내용 불변) on_signal 루프와 하트비트가 같이 부른다. 유지분이 없으면 하트비트는 아무것도 하지 않는다.
- **await 뒤 세대 재검증(스케줄러):** 정리 루프는 취소 전에 pending 의 등록 시각을 잡고 해제·롤백 직전과 생존 조회 직후에 같은 세대인지 확인한다 — 그 사이 옛 익절이 체결로 끝나고 같은 종목의 다음 익절이 등록되면 옛 주문의 '소멸' 판정이 새 pending·stage 를 풀어 중복 발행된다.
- **await 뒤 재검증(엔진):** 엔진은 취소·생존 조회 `await` 를 건넌 뒤 같은 SELL pending 인지 확인하고 아니면 멈춘다 — 그 사이 스케줄러가 pending 을 풀면 수량 장부가 비어 폴백이 보유 전량으로 번진다(10주 익절 → 100주 시장가). 같은 가드가 기존 취소 `await` 의 경쟁(엔진 2회차 폴백과 스케줄러 3분 정리가 모두 ~180초)도 닫는다.
- **스로틀:** 엔진은 pending 시각을 되감지 않고 별도 장부 `_pending_cancel_keep`(`_SellKeep`: 횟수, 마지막 시도 시각, 생존 로그 1회 여부, 직전 판정이 생존인가, 마지막 비-판단불가 시각)로 만든다 — 되감으면 헬스 모니터의 5분 교착 경보가 '손절이 막힌 SELL 유지'를 보지 못한다. 폴백 횟수 장부와 나눠 유지가 시장가 폴백 예산(2회)을 깎지 않는다. 스케줄러는 60초 스로틀 표식을 생존 판정이 끝날 때까지 유지해 틱·REST 폴링·독립 정리 루프의 중복 취소·조회를 막고, 유지 표식(연속 판단불가 횟수·경보 여부)을 pending 등록 시각에 묶는다.
- **브로커 계약 변경안은 채택하지 않았다:** 호출처 6곳이 전부 try/except 라 '예외 = 유지' 분기가 한꺼번에 살아나고 운영 스크립트 동작까지 바뀐다 · 실패를 정확히 알아도 '취소 거절'은 체결/생존을 말해 주지 않아 거래소 조회는 어차피 필요하다 · 필요한 힌트는 현 계약에서 건수보다 정확히 유도된다(취소 성공은 장부에서 빼므로 취소 뒤 남은 그 방향의 활성 주문 = 취소 실패 주문) · 엔진 실행 안전성 이행 브랜치가 그 계약을 새로 설계 중이다(중복·충돌 회피).
- **중복 구현 확인:** `feature/engine-safety-design-20260917` 은 이 결함을 S1 으로 인식하나 해법은 owner 경로 재설계이고 legacy 루프는 '현행 고정' 특성화 시험만 있으며 스케줄러 정리는 10C 로 미뤄져 있다(미병합·운영 승격 차단). 운영은 legacy 경로라 이 수정이 필요하다. 그 브랜치가 main 을 병합할 때 `test_engine_legacy_stale_eviction_characterization.py` 의 '0건 → 시장가 재주문' 기대(분할 수량 표본)와 `object.__new__(RiskManager)` 하네스(`_pending_cancel_keep = {}`)를 갱신해야 한다.
- **리뷰:** 독립 리뷰(요청 claude-opus-5/high, 같은 공급자 — 실제 모델 미확인) **조건부 승인**: P1 1(판단 불가에서 스케줄러 장부가 엔진보다 ~12분 오래 남아 손절 신호 자체가 생성되지 않음)·P2 7. 교차 공급자 리뷰(Codex, 세션 기록상 gpt-6-astra/xhigh, 정적 — 샌드박스에서 pytest 불가) **병합 불가**: P1 2(조회 await 중 pending 해제 시 10주→100주 전량 확대 / 첫 회 대기가 후속 SIGNAL 을 요구하는데 부분체결 뒤엔 받쳐 줄 장부가 없음)·P2 2(판정 await 중 스로틀 공백 / 경보 표식이 종목 단위로 남음). **전부 실코드로 재현·확인해 반영**했다(위 '적용 범위'·'재시도 구동'·'await 뒤 재검증'·'스로틀'·스케줄러 상한). 문서 오류(체결 확인 주기 5초→2초/15초, '20/60초 안에 복구' 표현, 취소 일부 성공 설명, CHANGELOG 의 '전량 매도' 주장 범위)도 정정. 미반영으로 남긴 것은 한계에 기록. **2회차(대상 `9206fe1`)**: 독립 리뷰 **승인**(P0 0·P1 0·P2 7 — 장마감 리셋에 새 장부 누락, 생존 확정 재시도의 백오프 부재·하트비트가 유지분 전부를 직렬 처리, '롤백 없는 해제 뒤 손절 재개' 시험 공백, 문서 한 줄 등 → 반영). 교차 공급자 리뷰 **병합 불가**(1회차 지적은 전부 해소 확인, 새 P1 2: 스케줄러 생존 조회 await 중 pending 세대가 바뀌면 새 pending 을 해제 / '분할만' 판정이 현재 수량·`pending_stage` 추정이라 실제 전량 청산에도 대기 — P2 1: 문서의 시간식·검사 순서·'지연 0' 표현) → 세대 재검증·등록 시점 의도 기록으로 반영. **3회차(대상 `83a3db4`)**: 교차 공급자 리뷰 **병합 불가**(2회차 세대 교체 지적은 해소 확인. 새 P1 2: 분할 의도를 수량을 정한 뒤 호가 조회 await 를 건넌 등록 시점의 보유량으로 판정해 전량 청산이 분할로 굳을 수 있고 `replacement_exit` 이 전량으로 인정되지 않음 / 재시도 간격이 '직전 판정'이 아니라 '과거 생존 로그 여부'를 읽어 생존→판단 불가 전환 뒤 해제가 9분 — P2 1: 한계 절의 옛 설명) → 의도를 수량 결정 스냅샷에서 정하고, 유지 장부를 `_SellKeep`(직전 판정과 로그 1회 여부 분리)로 바꿔 반영. **4회차(대상 `859f7dc`)**: 교차 공급자 리뷰 **병합 불가**(3회차 P1 2건 해소 확인, 신규 과매도·중복 발행 경로 없음. 새 P1 1: 2회차에 넣은 '하트비트당 한 종목' + 횟수 상한 때문에 다종목 유지 시 해제가 종목 수에 비례해 밀림 — 8종목이면 등록 후 820초 / P2 1: 엔진·스케줄러의 두 분할 표식이 어긋날 수 있어 '수량상 전량도 지연 0'은 성립하지 않음) → 상한을 시간 예산(180초)으로 바꾸고 하트비트가 때가 된 유지분을 모두 처리, 표식 불일치는 정책·한계로 명시. **5회차(대상 `f816d09`)**: 교차 공급자 리뷰 **병합 불가**(4회차 지적 해소 확인. 새 P1 2: 유지 → 소멸 판정 → 시장가 제출 실패(접수 불명 포함) 뒤 유지 장부가 남아 하트비트가 SIGNAL 없이 재제출 / 하트비트가 때가 된 종목을 모두 직렬 처리하면 조회 타임아웃 시 엔진 큐의 FILL·ORDER 가 수 분 밀림) → 유지 장부를 폴백으로 넘어가는 순간 닫고, 하트비트 처리에 5초 상한(첫 종목은 항상, 나머지는 다음 하트비트)·종목별 실제 시각 기록으로 반영. **6회차(대상 `7ce54b4` = main 병합본, 기준 origin/main `d3954a7`)**: 교차 공급자 리뷰 **병합 불가**(5회차 P1 2건 해소 확인, main 병합의 이식은 정규화·AST 비교로 정확 확인. 새 P1 1 — 병합 상호작용: 분할 표식 + 자동매도 금지 + 브로커에 활성 SELL + 연속 판단 불가에서 스케줄러 관문이 직접 풀고 True 를 돌려줘 #83 의 면제 확인을 건너뜀 → 면제 SELL 의 취소 추적 소실, 엔진의 판단 불가 예산 해제도 await 중 등록된 면제를 재확인하지 않음 / P2 2: 면제 분기가 유지 장부의 `tried_at` 을 갱신하지 않아 하트비트 정렬에서 뒤 종목이 굶을 수 있음, 문서 3곳) → 면제 종목은 #83 의 면제 처리가 맡도록 반영(면제 분기 진입 시 유지 장부 종료, 생존 조회 await 뒤 면제 재확인: 엔진은 아무것도 풀지 않고 넘김·스케줄러는 False 로 돌려 호출측 면제 확인이 결정), 문서 정정. 7회차 결과는 PR #84 에 기록한다.
- **한계(잔존):** 하트비트는 유지분의 재시도만 구동(첫 90초 폴백·BUY 정리는 SIGNAL 의존 그대로) · 죽은 주문이 장부에 남은 종목은 분할 매도의 시장가 전환이 첫 회 대기만큼 늦음 · 판정이 종목·방향 단위(사람의 MTS 매도 미체결, 50건 초과 시 다음 페이지) · '거래소에 없음'은 체결 확인이 밀리면 '체결 미반영'과 구분 불가 · 판단 불가 해제 뒤 ExitManager 밖 발행처의 SELL 은 막지 못함 · 폴백 2회 상한 해제·`on_fill` 의 방향 무구분 수량 차감은 기존 그대로 · 고아 루프 관문은 현재 도달하지 않는 심층 방어. 상세 `docs/risk/risk-and-exit.md`.
- **검증:** RED(기준 `ba966d1`) 19건 실패(엔진 11·스케줄러 8)/회귀 가드 8건 통과 → 수정. 리뷰 6회 반영·main 병합 후 `tests/test_stale_sell_cancel_failure.py` 77건 + PR #81 시험 30건 + PR #83 면제 시험 17건 UTC/KST 각 **124 passed**, 격리 위반 0. 방어 코드 변이 61개 중 60개 kill(생존 1 = 고아 루프 관문; 리뷰 반영분의 가드 — 엔진 재검증 2곳·스케줄러 세대 재검증·등록 시점 의도·방향 필터·하트비트 선택·백오프·롤백 없는 해제 — 도 각각 kill 확인). 엔진·스케줄러·ExitManager·하트비트를 다루는 기존 시험 묶음 KST 586 passed / 2 known xfailed. 새 장부 속성 때문에 `object.__new__(RiskManager)` 하네스 4곳에 초기화 한 줄 추가(단언 변경 0). 전체 suite KST: 1회차 반영 전 1910 → 1회차 반영 후(`9206fe1`) 1925 passed / 2 known xfailed(격리 0); 2회차 반영 후(`83a3db4`) 1941 passed; 3회차 반영 후(`859f7dc`) 1946 passed; 4회차 반영 후(`f816d09`) 1948 passed; main 병합 뒤(`7ce54b4`) 1968 passed; 6회차 반영 후 전체는 PR 에 기록한다. 작업 중 PR #81 head 가 `ba966d1` → `9c9d6dc` 로 이동해 그 위로 rebase 했다.

수정: `src/core/engine.py`, `src/schedulers/kr_scheduler.py`, `tests/test_stale_sell_cancel_failure.py`(신규), 하네스 한 줄(`tests/test_engine_stale_pending_fixes.py`·`test_entry_risk_lifecycle.py`·`test_t11_acceptance.py`·`test_t11_entry_plan.py`), `docs/risk/risk-and-exit.md`, `docs/operations/monitoring-checkpoints.md`, `CLAUDE.md`
## 2026-09-21 — ops: main `f25b0c6` 운영 반영 (PR #81 병합·배포·재시작)

- **지시·조건:** 사용자 지시 "4회차 리뷰 통과하면 #81 머지하고 운영 반영". 교차 공급자 리뷰(Codex, 요청 gpt-6-astra/xhigh, 세션 기록상 같은 값·응답 측 실효 필드는 미확인, 전부 정적) 1~3회차 병합 불가 → 매회 지적을 실코드로 확인해 반영 → **4회차 병합 가능(P0·P1·P2 0, 대상 `9c9d6dc`·기준 main `d8d78fe`)**. 판정·처분 기록은 PR #81 코멘트.
- **4회차 뒤의 변화:** 다른 세션의 PR #83(exit_exempt 중앙 가드)이 main 에 들어와 22:28:56 에 먼저 배포됐고, 같은 stale SELL 루프를 건드린다 → #81 에 병합(`daa790f`, 텍스트 충돌 0). 면제 취소 분기(루프 머리) → 폴백 상한 → 동시호가 유지 순서라 면제 종목은 동시호가에도 취소가 우선하고 동시호가 유지는 비면제 종목에만 적용된다. 두 PR 의 시험 47건 동시 통과, 결합 커밋 `0575a5d` 의 필수 verify SUCCESS. **결합 상태에 대한 교차 리뷰는 다시 받지 않았다**(직접 검토 + 시험 + verify 가 근거).
- **배포 전 점검(23:04 KST, 장 마감 후):** pending `[]`, 브로커 연결, 운영 트리 청결(`dc508fb`), 설정3파일·킬스위치4경로 지문이 20:37 기록과 동일, 경합 pytest 없음·부하 1.0. 운영 HEAD 대비 제품 경로 변경은 `src/core/engine.py`·`src/execution/broker/kis_kr.py`·`src/schedulers/kr_scheduler.py` 뿐.
- **배포:** `scripts/deploy/local_deploy.sh f25b0c6` 23:04:35 시작 → 운영 서버 verify **1895 passed / 2 known xfailed / 기존 warning 1**(96.8초) → 재시작 → 헬스 통과, 23:06:38 `[완료]`(자동 롤백 없음). 이전 PID1381422(22:28:56:25 기동) → **PID1409857, 23:06:23 기동.** 운영 checkout 은 `main` 으로 복귀(트리 동일).
- **사후 점검:** `KIS API 연결 완료`·`KIS TR 세트: legacy`·축출면제 1종목·`통합 트레이딩 엔진 시작`. ERROR/Traceback 0(종료되던 이전 PID 의 `Unclosed client session` 1건은 기지의 종료 잡음). 179초 시점 `ops_check`: HTTP 500·EGW00201·EGW00215·토큰 오류 전부 0, 루프 정체·실패 누적 없음, pending `[]`, 현금 비율 0.4%(매수 불가 상태 지속 — 이번 변경 경로는 매수 재개 뒤에야 실행된다). 지문 7경로 전후 동일, Toss 관측 서비스 PID3335469 무변경. `.env`·설정·킬스위치·주문 변경 0.
- **남은 것:** 매도 쪽 취소 실패 뒤 재발행(분할 매도 이중 매도)은 PR #84 에서 진행 중(#81 위에 쌓임). 주문 ID 단위 대사 부재·첫 10분 BUY pending 의 청산 차단·거래소 조회 첫 페이지 한계는 `docs/risk/risk-and-exit.md` 첫 절에 잔존 위험으로 기록.

## 2026-09-21 — ops: main `388411c` 운영 반영 (PR #83 병합·배포·재시작)

- **지시·범위:** 사용자 지시("PR #83 머지해줘" → "배포해줘")로 PR #83(자동매도 금지 종목 SELL 차단)을 병합하고 main 을 운영에 반영했다. 운영 checkout `d8d78fe` → `388411c`. 제품 경로 변경은 #83 의 4파일(`src/core/engine.py`·`src/core/batch_analyzer.py`·`src/schedulers/kr_scheduler.py`·`scripts/run_trader.py`, +117/−2)뿐이다. 면제 종목이 아닌 종목의 주문·청산 경로는 불변(대조군 시험으로 고정).
- **병합 전 확인:** head `6cd75bf` 의 필수 verify SUCCESS(1865 passed / 2 xfailed), main 무변동(`d8d78fe`)·`mergeState=CLEAN`. 독립 리뷰(claude-opus-5/xhigh, 1차 head) APPROVE, 교차 공급자 리뷰(Codex gpt-6-astra/xhigh, rollout 으로 실제 모델 확인) REQUEST_CHANGES ×3 → 최종 head APPROVE. 22:09:55 KST 병합(merge commit `388411c`). 병합 직후에는 운영 checkout 을 건드리지 않았다 — `local_deploy.sh` 가 현재 HEAD 를 롤백 기준으로 잡으므로 미리 pull 하면 롤백 기준이 새 커밋이 된다.
- **배포 전 점검(22:27 KST, 장 마감 후):** pending `[]`, 브로커 연결, 운영 트리 청결, `--market kr` 단독 운용(미국장 개장과 무관), 동시 pytest 0(2 vCPU 부하 플레이크로 인한 불필요한 롤백 방지), 최근 5분 ERROR 0, 설정3파일·킬스위치4경로 지문 기록.
- **배포:** `scripts/deploy/local_deploy.sh 388411c…` 22:27:32 시작 → 운영 verify **1865 passed / 2 xfailed**(92초) → 재시작 → 헬스 통과, 22:28:56:40 `[완료]`(자동 롤백 없음). 이전 PID1193531(20:44:08 기동) → **PID1381422, 22:28:56:25 기동.** 이후 운영 checkout 을 `main` 으로 복귀 — 로컬 `main` 참조를 먼저 앞으로 옮긴 뒤(`git fetch origin main:main`) 체크아웃해 디스크 파일이 옛 코드로 잠시도 바뀌지 않게 했다(트리 동일, 재시작 없음).
- **사후 점검:** 기동 로그 `KIS API 연결 완료`·`KIS TR 세트: legacy`·`[KR] 자동매도 금지 종목 복원: ['087010']`(정규화된 6자리 문자열)·`축출면제=1종목`(엔진 `_exit_exempt_ref` live set 주입 확인)·`통합 트레이딩 엔진 시작`. ERROR/Traceback 0(종료되던 이전 PID 의 `Unclosed client session` 1건은 기지의 종료 잡음). 154초 시점 `ops_check`: HTTP 500·EGW00201·원장 EGW00215·토큰 오류 전부 0, 루프 정체·실패 누적 없음(degraded 3건은 '재시작 전 완료 복원' 표시), pending `[]`, 포트폴리오 1종목·`cash_ratio` 0.4%(기존 현금 고갈 상태 그대로). 지문 7경로 전후 동일. Toss 관측 서비스 PID3335469 무변경.
- **하지 않은 것:** `.env`·설정·킬스위치·주문·Toss grant/토큰 변경 0. PR #81 은 미병합 — 머지 전 main 재머지 필요(#83 과 같은 stale SELL 루프를 건드리지만 사전 병합 트리에서 충돌 0·양쪽 시험 47 passed, 면제 분기가 #81 의 동시호가 분기보다 앞에 있어야 한다).
- **관찰 포인트(다음 장중):** 면제 종목 087010 은 `manual` 전략이라 가드가 발화할 일이 없는 것이 정상이다. `[리스크] 자동매도 금지 종목 SELL 차단`·`SELL 제출 차단`·`[청산 pending] … 자동매도 금지 종목` 로그가 보이면 어느 발행처가 SELL 을 냈는지(`source=`) 확인한다.

## 2026-09-21 — fix(exit-exempt): 자동매도 금지 종목 SELL 을 엔진에서 막는다 (가드 없는 발행처 공백 — PR #83, 22:28:56 KST 배포는 위 ops 항목)

- **배경:** PR #81 독립 리뷰(claude-opus-5)·교차 리뷰(Codex gpt-6-astra/xhigh)에서 확인된 잠재 공백. `exit_exempt`(CORE-023) 가드가 발행처별로 흩어져 있어 두 부류가 비어 있었다. ① 코어 경로(조기경보·stale 자동매도·리밸런싱 폴백 손절/교체·금요 트림)는 `strategy == "core_holding"` + `rebalance_exclude` 로만 걸렀다 — `core_holding` 포지션을 면제로 지정하면 SELL 이 나간다. ② `StrategyManager.on_market_data` 가 보유 포지션을 모든 활성 전략에 넘기고 `gap_and_go._check_exit_signal` 은 `position.strategy` 를 보지 않는다 — 같은 날 갭 후보로 등록된 뒤 MTS 수동 매수로 `manual` 포지션이 된 면제 종목은 갭 시작점 ×0.99 이탈 시 SELL 이 나간다(`theme_chasing` 의 `_position_themes` 도 같은 구조, 현재 폐지 전략). **현재 면제 종목 087010 은 `manual` 이고 당일 갭 후보가 아니라 실제 발생 이력은 없다.**
- **수정(제품 4파일, +67/-2줄):** `RiskManager.on_signal` 에 중앙 가드 — SELL 이면서 `_exit_exempt_ref`(ExitManager live set)에 든 종목이면 주문 생성 전에 `None`. 남은 `_pending_exit_reasons` 를 지우고, 틱마다 재발행되는 전략 SELL 때문에 경고는 30초 간격으로만 남긴다(전용 `_exempt_block_logged` — 신호 쿨다운과 분리). 코어 경로 3곳(`_monitor_core_positions` 대상 목록 → stale 포함, `execute_core_rebalance`·금요 트림의 `rebalance_exclude`)은 면제 종목을 대상에서 뺀다.
- **왜 중앙 가드 + 코어만 발행처 제외인가:** 중앙 가드 하나로 모든 엔진 SELL 이 막히지만(모든 SELL `SignalEvent` 는 `on_signal` → `on_order` 로만 주문이 된다), 코어 경로는 막히기 전에 부작용을 낸다 — '즉시 매도'/'stale 자동 청산' 텔레그램이 30분마다 반복되고, 리밸런싱은 면제 종목을 `sold` 로 기록해 "매도 미체결 → 매수 보류"에 2일씩 묶이며, 트림은 잔여액만 깎는다. 전략 자체 청산은 부작용이 로그뿐이라 중앙 가드만 둔다.
- **중앙 가드 부작용 점검:** ① 수동 매도는 엔진 시그널을 거치지 않는다 — MTS, `scripts/sell_specific.py`·`scripts/liquidate_all.py` 는 자체 `KISBroker` 인스턴스, 대시보드 POST 는 매수 시그널 실행뿐, 텔레그램 명령 수신 경로 없음. ② `_exit_pending_symbols`·`_exit_reasons`·ExitManager stage 의 등록처는 `_check_exit_signal`/`update_price` 뿐이고 둘 다 진입부에서 면제 종목을 이미 돌려보내므로 막힌 시그널이 3분짜리 고아 pending·stage 를 남기지 않는다.
- **리뷰 반영(같은 PR):** 독립 리뷰(claude-opus-5/xhigh) P0 0·P1 0·P2 7 → APPROVE, 교차 리뷰(Codex gpt-6-astra/xhigh, rollout 으로 실제 모델 확인) P0 0·P1 3·P2 3 → REQUEST_CHANGES. 지적을 실코드와 대조해 수용 6·기각 4.
  - 수용 ① `on_signal` 을 거치지 않는 직접 제출 경로: **stale SELL 시장가 폴백**은 면제가 런타임에 등록되기 전(`run_manual_buy_orders` 의 `add_exit_exempt`)에 나간 지정가를 시장가로 재주문할 수 있었다 → 면제면 취소·pending 해제만. `on_order` 는 `submit_order` 직전에 재검사. 첫 판의 "면제 종목은 pending SELL 이 생기지 않아 도달 불가"는 **면제가 먼저 등록된 경우에만 참**인 논증이었다(두 리뷰 공통 지적).
  - 수용 ② **안전자산 자동 청산**은 브로커 직접 제출이고 대상이 'KOFR 고정'이 아니라 후보 4종 중 하나였다(첫 판 문서의 단정은 오류 — 교차 리뷰가 반증) → 면제면 청산 스킵.
  - 수용 ③ `no_auto_exit_symbols` 등록을 `str().zfill(6)` 으로 포지션 키와 맞춤(따옴표 없는 `87010`). 8진수로 읽혀 복구 불가한 경우(`000660`→432, PyYAML 실측)는 기동 시 `logger.error`.
  - 수용 ④ 경고 스로틀이 `_last_signal_time` 을 써서 면제 해제 직후 30초간 정상 SELL 이 쿨다운에 걸렸고, 시험이 `.clear()` 로 그 부작용을 가리고 있었다 → 전용 dict 로 분리, 시험은 초기화 없이 통과를 확인. ⑤ 시험의 `candidates or []` → `is not None`. ⑥ 고아 pending 없음(주장 C)을 시험으로 고정.
  - **재리뷰(Codex, 델타 `11ba796..a09ea9a`) REQUEST_CHANGES P1 2 → 둘 다 수용:** ⓐ stale 면제 분기가 취소 반환값을 보지 않고 pending 을 풀었다 — 브로커 취소는 실패를 예외로 올리지 않고 0 을 주므로(메모리의 KIS 브로커 계약과 동일) 거래소에 지정가가 살아 있는 채 추적만 잃을 수 있다 → 취소 뒤 `get_open_orders` 에 그 종목 활성 주문이 남아 있으면 pending 유지·60초 뒤 재취소, 없을 때만 해제. ⓑ 비면제로 루프에 들어온 뒤 취소 await 도중 면제가 등록되면 시장가 폴백이 그대로 나갔다 → 제출 직전 재검사. 면제 판정은 `RiskManager._is_exit_exempt()` 한 곳으로 모음.
  - **2차 재리뷰(Codex, 델타 `a09ea9a..5c1fa81`) REQUEST_CHANGES P1 1·P2 1 → 둘 다 수용:** ⓒ 엔진이 취소 실패로 유지한 pending 을 `kr_scheduler._cleanup_stale_pending` 이 3분 뒤 취소 0건을 '소멸'로 보고 다시 풀었다(스케줄러 발행 SELL 이 대부분이라 ⓐ가 사실상 무력) → 타임아웃·고아 해제 두 경로 모두 면제 종목이면 브로커 추적을 확인해 남아 있으면 양쪽 pending 보존·60초 뒤 재취소(`_exempt_sell_still_open`). 비면제 종목의 해제 동작은 불변. ⓓ ⓐ의 재시도 간격을 pending 시각 되감기(now−30초)로 만들어 헬스 모니터의 300초 교착 경보를 가렸다 → 전용 스로틀 `_exempt_cancel_last_try` 로 바꾸고 시각은 보존.
  - 기각: 차단 결과를 발행처에 되돌리는 콜백(발행~소비 수 ms·기동 시점 한정, 기존 `_cleanup_stale_pending` 이 회수 — 새 추상화 불필요), SELL 차단의 `signal_events` 원장 기록(`_log_sig` 는 설계상 BUY 전용, 다른 SELL 차단과 동일), 상류 틱 로그 소음(기존 동작·실발생 0), Tier1 stale 알림까지 빠지는 것(의도 — "침묵이 사용자 지시" 선례).
- **그대로 둔 것:** `gap_and_go`/`theme_chasing` 이 남의 전략 포지션(면제 아님)에도 자체 청산을 내는 동작(별도 판단). 금요 트림·안전자산 청산의 발행처 검사는 스케줄러 무한 루프 안이라 단위 시험이 없다(트림은 중앙 가드 시험 `core_trim` 이 주문을 받는다). `run_trader` 정규화도 기동 경로라 단위 시험 없음.
- **검증:** 신규 `tests/test_exit_exempt_sell_guard.py` 17건 — 첫 10건은 수정 전 **10 failed**(전부 "면제 종목 SELL 이 `OrderEvent`/emit 이 된다" 단언)로 RED 고정 후 커밋, 수정 후 GREEN. 리뷰 반영분 3건(스로틀 분리·stale 폴백·`on_order` 재검사)은 직전 커밋의 `engine.py` 로 돌려 **3 failed** 확인 후 GREEN, 스케줄러 조기 반환 시험은 기존 가드의 특성화(전후 모두 통과). 재리뷰 반영분 2건(취소 실패 시 pending 유지·취소 중 면제 등록)도 직전 `engine.py` 에서 **2 failed** 확인 후 GREEN, 비면제 폴백 대조군 1건 추가. 브로커 대역은 실제 KIS 계약(취소 성공분만 추적에서 제거, 실패는 0건)을 따른다. 2차 재리뷰 반영분(스케줄러 정리 회귀 시험 신규 + 취소 실패 시험을 고정 시계 59초/61초 전진으로 재작성 — 시각 직접 덮어쓰기 제거)도 직전 제품 코드에서 **2 failed** 확인 후 GREEN. PR #81 과의 병합 트리에서 양쪽 시험 46 passed(당시 16+30건). 실제 `GapAndGoStrategy` → `StrategyManager` → `on_signal` 연결, 발행처 5종 × 중앙 가드, 비면제 SELL 통과·live set 해제 추종, 코어 조기경보(알림 포함)·리밸런싱 폴백·교체(매수 교착 없음). 인접 엔진·batch_analyzer·스케줄러 시험 10파일 UTC/KST 각각 207 passed·격리 0건. 전체 suite 는 PR `verify`(첫 판 1858 passed / 2 xfailed) — 로컬은 다른 세션의 pytest·스왑 포화로 미실행.
- **운영:** 배포·재시작·주문·설정·`.env`·킬스위치 변경 0. 문서 `docs/risk/risk-and-exit.md` 차단 경로 절 갱신.

## 2026-09-21 — ops: main `2a143c6` 운영 반영 (PR #80 병합·배포·재시작)

- **지시·범위:** 사용자 지시로 진행 중인 PR #81 을 제외하고 main 을 운영에 반영했다. 운영 checkout `93c2fbd` → `2a143c6`. 제품 경로 변경은 PR #80 의 `src/execution/broker/kis_kr.py`·`src/utils/kis_rate_limit.py` 뿐이고(그 사이의 #79 는 시험 전용), 기본 `legacy` 에서 요청 본문·헤더·파싱이 전환 전과 같다.
- **병합 전 확인:** #80 head `fa2db75` 의 필수 verify SUCCESS, 교차 공급자 리뷰(Codex, 요청 gpt-6-astra/xhigh) P0 0·P1 0·P2 1 처분 완료, 제품 diff 직접 검토(TR 리터럴 5곳 → `_tr_id`, 시그니처가 바뀐 `_get_tr_id_for_session` 호출처 1곳 동반 갱신, `new` 전용 분기는 전부 `_TR_NEW` 가드 안).
- **배포 전 점검(20:37~20:42 KST, 장 마감 후):** pending `[]`, 브로커 연결, 20:30 진화 잡 종료(거래 0건 스킵), 운영 트리 청결, 설정3파일·킬스위치4경로 지문 기록. 다른 세션의 전체 pytest 가 끝난 뒤 실행(2 vCPU 부하 플레이크로 인한 불필요한 롤백 방지).
- **배포:** `scripts/deploy/local_deploy.sh 2a143c6…` 20:42:30 시작 → verify 통과 → 재시작 → 헬스 통과, 20:44:23 `[완료]`(자동 롤백 없음). 이전 PID3534327(09-19 06:14 기동) → **PID1193531, 20:44:08 기동.** 이후 운영 checkout 을 `main` 브랜치로 복귀(트리 동일, 재시작 없음).
- **사후 점검:** 기동 로그 `KIS API 연결 완료`·`KIS TR 세트: legacy`·`통합 트레이딩 엔진 시작`. ERROR/Traceback 0(종료되던 이전 PID 의 `Unclosed client session` 1건은 기지의 종료 잡음). 199초 시점 `ops_check`: 원장 EGW00215 0·토큰 오류 0, 기동 직후 시세 TR(FHKST01010100) EGW00201 2건은 재시도 성공·반복 없음, 루프 정체·실패 누적 없음, pending `[]`. 지문 7경로 전후 동일. Toss 관측 서비스 PID3335469 무변경.
- **하지 않은 것:** `.env`(`KIS_TR_SET`)·설정·킬스위치·주문·Toss grant/토큰 변경 0. 신 TR 전환은 runbook 의 실계좌 확인 항목이 닫힌 뒤 별도 지시로만 한다. PR #81 은 교차 리뷰(Codex, 병합 불가 → 처분 반영 → 재리뷰 중) 단계라 병합·배포하지 않았다.

## 2026-09-21 — fix(engine): on_signal stale 루프 결함 2건 수정 + 3건 점검 기록 (PR #81 — 23:06 KST 배포는 맨 위 ops 항목)

engine 브랜치의 특성화 시험이 드러낸 main `RiskManager.on_signal` 진입부(90초 SELL 폴백·10분 BUY 정리) 결함 5건을 위험도부터 판단했다. **배포·재시작·주문·설정 변경 0** — 현금 고갈로 봇 매매가 없는 상태라 두 경로 모두 현재는 실행되지 않으며, 매수 재개 시점부터 의미가 있다.

- **고침 ① 동시호가(15:20~15:30) 분기 순서**: 90초 넘은 미체결 SELL 에 `cancel_all_for_symbol` 을 **먼저 보낸 뒤** '지정가 유지'로 빠져, 청산 지정가가 재주문 없이 거래소에서 사라졌다(15:20 이후 낸 매도는 90초 뒤 반드시 취소). 취소보다 앞에서 분기 — 포지션이 남아 있는 SELL 은 동시호가에 취소·재주문·장부 변경이 없다(폴백 상한 도달·포지션이 사라진 pending 의 해제는 종전 순서 그대로: 15:30 이후엔 이 루프가 돌지 않아 정리 주체가 없다). 안쪽의 기존 분기는 삭제(await 사이 포지션이 복구되는 드문 경우는 브로커의 동시호가 시장가 거절이 막는다).
- **고침 ⑤ 10분 BUY 정리의 '취소 0건도 해제'**: 조사 중 확인한 근본 원인 — `KISKRBroker.cancel_all_for_symbol`/`cancel_order` 는 실패를 예외로 올리지 않고 0/False 를 돌려준다. 2026-08-04 P1 의 "0건은 해제, API 예외만 유지-재시도"에서 뒤 절반은 도달한 적이 없고, 0건에 "추적 주문 없음(소멸)"과 "취소 실패(방금 체결/거래소 생존)"가 섞여 예약현금이 풀리고 즉시 재매수가 허용됐다. 이제 0건이면 ⓞ 부분체결로 포지션이 이미 있으면 종전대로 해제(pending 이 그 종목의 손절 신호까지 막으므로 청산 우선) ⓐ 브로커 미추적 → 종전대로 해제(예약 잠김 방지 유지) ⓑ 추적 중 첫 회 → 유지·60초 뒤 재시도(체결이면 5초 주기 FillEvent 가 지움) ⓒ 그 뒤에도 남으면 거래소 실 미체결(TTTC8036R, ExitManager pending 검증자와 같은 조회) — 생존·판단 불가는 유지, 없으면 해제(조회는 첫 페이지만 읽으므로, 종목을 지정한 호출에 한해 '첫 페이지에 없음 + 헤더 `tr_cont` F/M'이면 브로커가 `None` 반환 — 찾은 생존 증거는 버리지 않고, 종목 미지정 호출인 ExitManager 검증자는 종전 동작 그대로) ⓓ 유지 상한은 **연속 판단 불가 15회**(60초 간격, 최소 15분)에만 — 예약현금이 자정까지 잠기지 않게 CRITICAL 로그와 함께 강제 해제. **거래소 생존이 확인된 주문은 상한과 무관하게 유지** ⓔ 유지 중이던 BUY 가 나중에 부분체결되면 `on_fill` 이 즉시 해제하고, FillEvent 없이 잔고 동기화로만 포지션이 반영된 경우는 `_check_exit_signal` 이 pending 검사 직전에 `release_kept_stale_buy` 로 해제(다음 SIGNAL 까지 보유분의 손절 신호가 막히지 않게) ⓕ 0건 해제 시에는 언제나 `block_symbol` 5분(BUY 전용) — '미추적'이 방금 체결(FillEvent 대기)일 수 있어 포지션 반영 전 재매수를 막는다. 새 장부 없이 기존 `_pending_fallback_count` 를 유지 횟수로 같이 쓰고(락 안·pending 존재 확인 후 기록, 새 pending 등록 시 0회로 초기화 — 잔존 값이 SELL 폴백 예산을 깎지 않게), 추가 KIS 호출은 ⓒ 에서만. 60초 스로틀은 pending 시각 되감기라 유지 중 모니터링 경과 표시가 9~10분에 머문다(기록된 한계).
- **두고 기록 ② exit_exempt 가드 없음**: 현재 상태(면제 = 계속 보유 중인 `manual` 087010)에서는 면제 종목이 엔진 SELL pending 에 들어오는 경로를 찾지 못했다(SELL 발행처 전수 확인 — 면제 가드 뒤이거나 `core_holding`/전략 자체 포지션 한정, 수동 매도는 별도 브로커 인스턴스). 이 루프의 가드는 위치도 맞지 않는다(그 시점엔 지정가가 이미 나감). 단 구조적 불변식은 아니다 — 코어 경로에는 면제 가드가 없고, 전략 관리자는 보유 포지션을 모든 활성 전략에 넘기므로 같은 날 갭 후보 등록 뒤 수동 매수된 면제 종목은 `gap_and_go` 가 SELL 을 낼 수 있다(발행처의 공백, 중앙 가드는 후속 과제).
- **두고 기록 ③ 폴백 `submit_order` 예외 시 `clear_pending`**: `KISKRBroker.submit_order` 가 POST 이후 예외를 전부 삼켜 `(False, msg)` 로 돌려주므로 이 `except` 는 POST 전 예외만 닿는다(미발주 확실). 응답 유실은 일반 실패 분기로 들어오는데, `on_order`(즉시 해제)와 달리 폴백의 첫 실패는 횟수만 올리고 다음 SIGNAL 에서 다시 제출한다 — 분할 매도에서는 중복 여지가 남는 잔존 위험. 3상태 구분은 브로커 계약 변경이라 범위 밖.
- **두고 기록 ④ 폴백 상한 뒤 방치**: 횟수는 제출 실패에도 오르므로 '시장가 2건 각 90초 미체결' 또는 '제출 실패 1회 + 시장가 1건 90초 미체결'로 도달. 살아 있는 주문은 브로커가 계속 추적해 체결은 반영되고 전량 중복은 KIS 가 수량 초과로 거절하나 분할 매도 중복은 막지 못한다.
- **교차 공급자 리뷰(Codex, 세션 기록상 gpt-6-astra / xhigh, 정적 — 샌드박스에서 pytest 임시 디렉터리 생성 불가로 실행 실패)**: 판정 **병합 불가**(P0 0 · P1 5 · P2 2). 새 코드에 대한 P1 3건(상한에서 생존 확인된 주문까지 해제 / 부분체결 포지션의 손절 차단 연장 / 첫 페이지만으로 소멸 판정)과 P1-4(미추적 = 방금 체결 경쟁)의 완화, P2 2건(상한 도달 조건·면제 경로 서술 오류)을 위 ⓞⓒⓓⓕ 와 문서 정정으로 반영했다. **재리뷰(같은 요청 모델·effort, 정적)도 병합 불가** — 반영이 만든 순증 위험 P1 2건(유지 후 부분체결 시 다음 SIGNAL 까지 청산 차단 / 브로커가 첫 페이지에서 찾은 생존 증거까지 `None` 으로 낮춰 ExitManager 30분 하드 만료 뒤 재발행 가능)과 P2 1건(상한 카운터가 '연속'이 아님)을 ⓔ·ⓒ 의 종목 지정 3상태·ⓓ 의 연속 횟수로 다시 반영했다. **3회차도 병합 불가**(순증 위험 P1 1건 — 나머지 두 건은 해소 확인): 유지 중 BUY 의 포지션이 FillEvent 없이 잔고 동기화로 먼저 반영되면 `on_fill` 해제가 돌지 않는다 → ⓔ 의 청산 검사 직전 해제로 반영. **4회차: 병합 가능**(신규 순증 위험 P0·P1·P2 0, 대상 `9c9d6dc`·기준 main `d8d78fe`, 세션 기록상 gpt-6-astra/xhigh, 정적). 4회차 뒤 main 에 PR #83(exit_exempt 중앙 가드 — 같은 stale SELL 루프 머리에 면제 분기 추가)이 들어와 병합했다: 텍스트 충돌 0, 면제 취소 분기 → 폴백 상한 → 동시호가 유지 순서라 면제 종목은 동시호가에도 취소가 우선하고 동시호가 유지는 비면제 종목에만 적용된다. 두 PR 의 시험 47건 동시 통과, 결합 상태의 전체 suite 는 PR 의 필수 verify 로 확인(결합 상태에 대한 교차 리뷰는 별도로 받지 않았다). **미반영 잔존**: P1-5 매도 쪽 취소 실패 뒤 재발행(분할 매도 이중 매도 — 엔진 폴백 + 스케줄러 정리, 이번 PR 의 회귀는 아님)과 주문 ID 단위 종료·체결 대사 부재는 매도 경로 재설계 범위라 최우선 후속 과제로 기록. 반영분에 대한 교차 재리뷰 결과는 PR 코멘트.
- **추가 확인(미수정)**: 같은 원인으로 SELL 루프의 "취소 실패 → 재주문 건너뜀"과 `KRScheduler._cleanup_stale_pending` 의 "예외 시 유지"도 도달하지 않는다. 스케줄러 정리(별도 장부, 3분)는 ExitManager 발 매도에서 엔진 폴백 1회 뒤 180초에 양쪽을 초기화·재발행하므로 엔진 폴백 2회차·상한은 그 외 발행처에서만 닿는다. 상세·잔존 위험: `docs/risk/risk-and-exit.md` 첫 절.
- **검증**: RED(목표 3건 실패/회귀 가드 4건 통과) → 수정. 독립 리뷰(claude-opus-5, 요청 effort high·실효 effort 미확인, 같은 제공자라 교차 제공자 리뷰 아님) 조건부 승인 — P1 1건(유지 상한 부재)·P2 중 횟수 기록 경쟁·동시호가 분기 범위·시험 누락을 반영, 시각 되감기 표시 왜곡은 한계로 기록. 재검토 **승인**(P1 해소) — 추가 P2(강제 해제 뒤 즉시 재매수 가능, 공유 장부 누출 시 SELL 폴백 예산 소진) 2건도 각 한 줄로 반영, 예외 경로의 상한 미적용은 한계로 기록. 교차 리뷰 2회 반영 후 `tests/test_engine_stale_pending_fixes.py` UTC/KST 각 30 passed(누적 방어 코드 12곳 변이 시 해당 시험 실패 확인 — 같은 호출의 같은 종목 BUY 차단, `on_fill` 부분체결 해제, 생존 증거 보존, 동기화 반영 포지션의 SIGNAL 없는 손절 발행 포함), 엔진·스케줄러·브로커·ExitManager 의존 시험 561 passed / 2 known xfailed, 격리 위반 0. 교차 리뷰 반영 전 전체 suite KST 1826 passed / 2 known xfailed(기준선 1810 + 신규 16); 반영 후 전체는 PR 의 필수 verify 로 확인.

수정: `src/core/engine.py`, `src/execution/broker/kis_kr.py`(`get_exchange_open_orders(symbol=…)` 종목 지정 3상태, 미지정 호출 동작 불변), `src/schedulers/kr_scheduler.py`(`_check_exit_signal` 의 pending 검사 직전 1호출), `tests/test_engine_stale_pending_fixes.py`(신규), `docs/risk/risk-and-exit.md`
## 2026-09-21 — feat(kis): 구/신 TR 전환 스위치 `KIS_TR_SET` (**무동작 PR — 기본값에서 동작 변경 0**)

- **무엇:** KIS 구 TR 5종(`TTTC0802U`/`TTTC0801U`/`TTTC0803U`/`TTTC8001R`/`TTTC8036R`)과 신 TR 5종(`TTTC0012U`/`TTTC0011U`/`TTTC0013U`/`TTTC0081R`/`TTTC0084R`)의 매핑을 `kis_kr.py` 모듈 상수 한 곳에 모으고, `.env` 의 `KIS_TR_SET=new` + 재시작으로만 전환되게 했다. **기본값 `legacy` 에서는 요청 본문·헤더·응답 파싱이 전환 전과 완전히 같다**(스냅샷 시험으로 고정). 되돌리기는 그 줄 삭제 + 재시작.
- **`new` 모드에서만:** order-cash 본문에 `EXCG_ID_DVSN_CD="KRX"`·`CNDT_PRIC=""`, 정정취소 본문에 `EXCG_ID_DVSN_CD="KRX"` 추가(기존 키 제거 0, hashkey 발급 전에 추가). 정정취소가능조회는 신 TR output 에 `rmn_qty` 가 없어 `psbl_qty` 로 대체하고, **둘 다 없거나 비어 있으면 조용한 0 대신 `None`(판단 불가)** 을 돌려준다 — 호출측(`run_trader.py` pending 검증자)이 pending 을 유지하므로 이중 매도 방지가 끊기지 않는다. 일별조회의 기존 `EXCG_ID_DVSN_CD="ALL"` 은 두 모드 공통으로 유지.
- **주문 접수는 정규장 한정:** 공식 저장소에 NXT 주문 예제가 없어 `pre_market`·`next_market` 세션의 `EXCG_ID_DVSN_CD` 값을 확정할 근거가 없다 → 신 TR·신 본문은 `regular` 세션 접수에만 적용하고, 두 NXT 세션은 `new` 모드에서도 구 TR·구 본문 그대로 나간다. **취소·정정에는 세션 분기가 없어** NXT 세션에서 접수된 주문의 취소에도 `"KRX"` 가 닿는다 — runbook 확인 12·13 번.
- **전환 여부 확인 수단:** 브로커 `connect()` 성공 직후 `KIS TR 세트: legacy|new` 를 `logger.info` 한 줄로 남긴다(두 모드 모두, 주문·본문 무영향). runbook 의 확인 명령을 이 로그 기준으로 고쳤고, "조회 먼저·주문 나중" 두 단계는 **이 스위치 하나로는 불가능**(조회·주문을 동시에 바꾼다)하다는 것을 먼저 적었다 — 분리가 필요하면 별도 PR.
- **리미터:** `LEDGER_TR_IDS` 에 신 TR 둘(`TTTC0081R`·`TTTC0084R`)을 **추가**(구 TR 유지) — 전환/롤백 어느 쪽에서도 계좌 원장(EGW00215) 직렬화가 끊기지 않는다. docstring 의 '게이트웨이 한도 실전 20/s' 전제는 근거가 없어 '실측값' 으로 정정(수치 변경 0).
- **하지 않은 것(전부 별도 PR):** 취소 POST 의 `retry` 정책, 미체결 조회의 페이지 루프(50건 잘림), 요청 헤더 `tr_cont`, `custtype` 헤더, 취소 `ORD_QTY` 의미, 장외 주문구분. 동작 변경이라 이 무동작 PR 에 섞지 않았다.
- **검증:** 신규 `tests/test_kis_tr_switch.py` 36건(가짜 HTTP, 실 KIS 호출 0) — 두 모드 × 5 경로 tr_id 스냅샷, legacy 본문 동일성, new 전용 키, `psbl_qty` 대체와 판단 불가(키 부재·빈 문자열 둘 다), 두 모드 × 세 세션 주문 스냅샷, 접수·정정 POST 의 `retry=False` 고정, `KIS_TR_SET` 해석 8종(자식 프로세스 import — `new` 만 전환), 신 TR 원장 직렬화, `check_fills` 파서 키 계약. 변이 실측(세션 조건 제거·빈 문자열 판정을 `is None` 만으로·`retry=False` 삭제 2곳·`== "new"` → `!= "legacy"`) 전부 kill.
- **운영:** 배포·재시작·`.env` 변경 0. 전환 전 실계좌로만 닫히는 확인 항목 11개와 전환/롤백 절차는 `docs/operations/runbook.md`, TR 표와 저장소 출처(`koreainvestment/open-trading-api@b4e6249`)는 `docs/integrations/external-apis.md`.

## 2026-09-21 — test(toss): 실시간 1~3초 예산 의존 시험을 부하 비의존으로 (시험 전용)

- **증상:** `tests/test_toss_client_boundary.py::test_expired_token_issuance_still_requires_remaining_retry[prefix2-1]` 가 호스트 고부하(2 vCPU·스왑 100%, 전체 suite 와 다른 에이전트 중첩)에서 1건 실패(단독 73 passed). 시험이 `RequestBudget(1)`(기본 `time.monotonic`) 실시간 1초 안에 실제 토큰 발급(파일 잠금·`os.fsync`)과 재시도를 끝내야 했고, 넘기면 `TossRequestError("timeout")` 이 성공 기대를 깼다.
- **원인 실측:** 시험 본문은 그대로 두고 지연만 주입(`os.fsync` 0.4초 동기 지연 / 발급기 1.2초 비동기 지연)해 결정적으로 재현했다. 주입 시계만으로는 부족하다 — 제품이 `budget.remaining()` 을 `asyncio.timeout`(client)·`asyncio.wait_for`(token) **실시간 타이머**에도 넘기므로 "고정 시계 + 1초"는 비동기 지연에서 여전히 `timeout`. "고정 시계 + 30초"만 두 지연 모두 통과. 같은 파일의 기존 선례(`RequestBudget(60, clock=clock)` + "wall-clock 제한은 고착 감시용")와 동일한 조합이다.
- **수정(시험 5파일, 제품 코드 무변경):** `test_toss_client_boundary.py` 에 `frozen_clock()`·`steady_budget(mod, **kwargs)`(고정 주입 시계 + 30초) 추가, `_execute` 를 실제 통과하는 시험과 실제 토큰 스택 시험(`manager.clock = frozen_clock`, 재시작 관리자 `clock=manager.clock`)에 적용. `test_toss_rate_deadline.py` 6곳 동일 적용. 실제 구현 연결이 의도인 `test_toss_offline_boundary.py`·`test_toss_oauth.py` 와 `test_toss_token_contract.py::deadline()` 헬퍼(`test_toss_token_storage.py` 도 공유, 만료 기대 사용처 0)는 시계 주입 대신 2→30초.
- **그대로 둔 것:** 인증 전에 거부되어 예산 시간을 읽지 않는 시험 6곳(`RequestBudget(1)` 유지), 시간이 주제인 시험(주입 시계로 +61/+2 이동, `RequestBudget(0.02)` 실타이머 검증, 명시 `monotonic()+0.06`/`-1` deadline). 단언 삭제·완화 0, 시험 수 불변.
- **검증:** 지연 주입 비교 — 실제 토큰 스택 11케이스×2지연: 수정 전 4 failed/18 passed → 수정 후 22 passed, `offline_boundary` 통합 시험 수정 전 FAIL → 수정 후 PASS. 오프라인 `tests/test_toss_*.py` 전체 UTC/KST 각각 **787 passed**·격리 0건(대상 파일 73 passed), 시험 수 787·단언 수(파일별 assert/raises) 기준선과 동일.
- **잔여(미변경, 별도 판단):** 실시간 벽시계 감시값이 빡빡한 시험 — `test_toss_rate_deadline.py` 의 `wait_for(shield(close()), 0.1)`, `test_toss_runtime.py` 의 worker `start/stop(timeout=…)`, `test_toss_observer_service.py`(.2)·`test_toss_shadow_scheduler.py`(.25). 값 상향이 단언 완화에 해당할 수 있어 이번 범위에서 제외했다. 배포·재시작·운영 설정·Toss observer/토큰/영수증 변경 0.

## 2026-09-20 — docs(ops): 퇴역 작업공간 archive·상시 개발선 2개로 정리

- 후속 독자 정리 지시로 로컬54 heads를 archive refs, 원격7 heads를 같은 SHA의 archive tags로 전환했다. dirty28/staged12를 포함한53개 worktree 원본 전체와 Git admin/index/objects를 mode700 로컬 보관소에 보존했다. 상시 잔여는 main·engine의 local/remote/worktree 각2개(임시 문서 PR 제외), 강제 삭제/reset/전역 prune0.
- 대표3개 독립 복구 시험, 53/53 파일·Git 상태·actual admin 대조, 원격 atomic 생성/삭제·SHA lease·사후 재조회 통과. 독립 검토의 staged-only blob 누락 및 이동 중 index 경쟁 지적을 보완했다. 보관소와 복구 주의사항: `docs/reviews/retired-workspace-archive-2026-09-20.md`.
- 새 KST main 전체1810 passed/2 known xfailed/1 warning(76.92초), exit0·격리0. 종료 후 과거 pytest 임시 디렉터리 정리 경고는 별도 기록했다. 제품 소스·테스트·설정 변경0, 운영 재시작/주문/토큰 변경0. 전체 엔진 운영 승격은 계속 차단하며 Claude 다음 단계는 인계 문서의 B2/B3다.

## 2026-09-20 — docs(ops): 브랜치 정리·운영 checkout 동기화·Claude migration 인계

- 독립 branch/배포 경계 감사 뒤 병합 완료 local166·remote67·clean worktree83개를 정리했다. 정확한 refs/worktree manifest와 검증된 전체 Git bundle, engine ignored SDD archive를 호스트 로컬에 보존했다. dirty28·고유 커밋·비캐시 증거는 삭제하지 않았다. 강제 worktree 제거/reset/커밋 덮어쓰기 없음.
- root main `8ff2f55→465a029` fast-forward, 기존 거래 경로/설정/의존성 diff0·거래 PID3534327/Toss PID3335469·보호7경로 유지. 별도 관측 서비스 소스/문서를 동기화했으며 서비스 재시작·주문·설정·grant/토큰 변경0. 새 엔진 배포로 계산하지 않는다.
- engine 정본 `feature/engine-safety-design-20260917`의 C4 source `ab044c4`는 main보다18커밋 앞서나 전체166파일의 운영 승격은 미완이다. 다음은10B2/B3 실제 qualification/최종 sizing request-bound 인수, 이후 writer/factory/공식 증거/전체 C/F/G/R·독립 broad. `trading_ready=False`·모든 MODIFY 미지원 유지.
- 새 main 기준 전체 KST1810passed/기존xfail2(74.60초), UTC1810/2(70.69초), 각각격리0. engine도 새 직렬 KST4403/2(280.83초)·UTC4403/2(269.10초)를 확인했다. 문서 독립 Astra/xhigh 승인·Sol/high 정리 사후 대조 통과, 문법/비밀정보 검사 통과. 상세 검증/보존 목록: `docs/reviews/branch-consolidation-2026-09-20.md`; Claude 시작 문서: `docs/operations/claude-migration-handoff-2026-09-20.md`. 문서만 변경하며 후속 PR/CI/동기화 상태는 Git 기록과 구분한다.

## 2026-09-17 — ops(T12): 별도 Toss 관측 서비스 ON (기존 거래 봇 유지)

- 사용자 승인 일정09/18·21·22/만료09/22 18:00 KST로 root 보호 release877768e·전용 UID997/GID987·Toss2자격·plan/grant를 설치했다. 자격 없는 전용 UID check-only 성공/시작 전 state 파일0, effective unit 권한·자원 제한 확인 후 **21:47:37 KST 새 서비스1회 시작(PID3335469)**.
- 초기 토큰 generation1/ready·receipt1·sender 소유자1·idle 확인. 장외이므로 가격/캘린더 표본0, 비교/인수 미완·production_eligible=False. 첫 예정은09/18 08:55 캘린더/09:00 가격이다. 자동 재시작 없이 승인 만료에 종료하며 원장 보존 timer만 enable했다.
- 기존 거래 봇 PID3274983/checkout8ff2f55 유지, 보호7경로 지문 동일,21:49 health 연결 정상·pending/stale0. 기존 봇 재시작·주문·설정·venv 변경0. 신규 실행 코드 변경 없이 운영/승인/인계 문서와 설치 테스트의 호스트 계정 격리를 보완한다.
- 사전 KST verify1809 passed/2 known xfailed/1 기존 warning·격리0, Astra/high 운영 절차 GO. systemd 검증의 기존 claude-session KillMode=none 경고는 별도 기록·미변경. 정본: `docs/reviews/toss-observer-service-2026-09-17.md`.
- 설치 후 dry-run 테스트의 실제 계정 조회 의존성을 격리하고 그룹 충돌 거부 대조군을 추가했다. 운영 가드 무변경, 최종 KST verify **1810 passed/2 known xfailed/1 기존 warning(84.86초)**·격리0·비밀정보 검사 통과, Terra/medium 한정 독립 리뷰 승인.

## 2026-09-17 — docs(T12): 독립 관측 서비스 main 병합·운영 대기 인계

- PR #74 head877768e의 required CI1809 passed/2 known xfailed·격리0 성공 후21:34:47 KST main `c2fe787` 병합. 소스/테스트/의존성 변경 없는 후속 상태 문서다.
- 최종 오프라인 봉인 패키지 빌드·system Python 격리 import·설치 dry-run 통과. 실제 설치/자격 복사/토큰 발급/ON은 미실행이며 새 관측 일정(09/18·21·22,09/22 18시만료) 답변 대기다. 기존 거래 봇 PID3274983·checkout8ff2f55 유지,21:34:34 health 정상·pending/stale0. 정본: `docs/reviews/toss-observer-service-2026-09-17.md`.

## 2026-09-17 — feat(T12): 독립 Toss 관측 서비스 구현·로컬 검증·독립 리뷰 완료 (운영 미설치)

- 승인된 상세 설계에 따라 root 보호 launcher/고정 artifact·배치/plan hash 검증, grant당 단일 worker 시작 영수증, 전용 UID 설치와 기존 Toss worker 재사용을 구현한다. 실제 자격/승인 파일은 저장소에 포함하지 않는다.
- 입력은 추가 KIS 호출 없는 기존 loopback `/api/positions` 보유 코드만 사용한다. 빈 보유와 입력 장애를 분리하고 후보·KIS 비교 가격·관측시각을 만들어 넣지 않는다.
- 별도 private 상태는 원장 ACK 및 read-only 대조 뒤 성공을 확정한다. 슬롯/attempt 분모·관측/비교·입력/원장 시각을 구분하며 `production_eligible=False`를 유지한다. 기존 봇 checkout·PID·주문/설정은 바꾸지 않는다.
- 작업별 모델/RED-GREEN·독립 리뷰·UTC/KST 통합검증·설치/ON의 실제 결과는 `docs/reviews/toss-observer-service-2026-09-17.md`에 구분 기록한다. 이 항목만으로 운영 활성화나 3영업일 인수 완료를 의미하지 않는다.
- 최종 UTC/KST 순차 전체 검증 각각 **1809 passed/2 known xfailed/1 기존 warning**, 격리0·비밀정보 검사 통과. 독립 broad 및 후속 테스트 한정 리뷰 C/I/M0. 초기 CI의 시험 Python patch 불일치를 `sys.executable -I -S`로 수정하고 운영 exact-version 거부 검사는 유지했다. CI/main 병합 이력은 PR #74, 실제 ON은 일정 확정 및 운영 인수 후 별도 기록한다.

## 2026-09-17 — docs(T12): 독립 Toss 관측 서비스 상세 설계 (ON 미실행)

- 사용자가 기존 거래 봇을 유지하는 별도 서비스·단일 발급 주체·추가 KIS 조회0·주문 무영향 방식을 선택했다. 09-16 동일 봇 프로세스 배치안은 새 상세 설계의 분리 배치안으로 대체하며 기존 인증/원장 안전 계약은 유지한다.
- root 보호 릴리스/launcher·전용 UID·Toss 자격만 전달·grant당 단일 worker 수명·별도 상태/보존 경계를 제안한다. 플래그만 켜거나 가변 체크아웃 HEAD로 시작 증명을 꾸미지 않는다.
- Astra/high 보안 및 Terra/high 입력 경로를 병렬 조사했다. 기존 `/api/positions`는 추가 KIS 없이 읽을 수 있으나 mutable 캐시 입력이고, `/api/screening`은 마지막 성공 provenance를 보장하지 않는다. 첫 제안은 보유 종목만 관측하며 KIS 가격 비교 제외·insufficient·production_eligible=False를 유지한다.
- 새 격리 작업공간 기준선 verify1684 passed/2 known xfailed/1 기존 pykrx warning(83.71초), 격리0·문법/비밀정보 검사 통과. **새 서비스의 인수 결과가 아니며 구현·운영 설치/설정/발급/GET·재시작은 하지 않았다.** 상세 설계 사용자 확인 후 Plan→Do→See로 진행한다.
- 설계: `docs/superpowers/specs/2026-09-17-toss-observer-service-design.md`.
- 독립 Astra/xhigh 문서 리뷰의 Important 2·Minor 1을 반영: `-I -S`/표준 라이브러리 전용 검증 전 경로, systemd 자격 전달과 application accessor 구분, 관측 슬롯/attempt coverage·실패율·지연·분모0/미완의 판정 계약을 명시했다. 리뷰 결과는 구현 인수와 별개다.

## 2026-09-17 — ops(T12): PR 통합본 배포·재시작 (Toss 기본 OFF 유지)

- #70/#68 정합화와 #72 상태 문서를 main에 병합했다. #72 CI run35117127260 SUCCESS·문서 Terra/medium 한정 리뷰 지적0 후 대상 `84ec1cc30c06e75d375fbba9a3de69f898295e9f`를 배포했다.
- 첫 시도는 env-i로 사용자 Git ignore가 빠져 기존 `.claude/settings.local.json`을 미추적으로 판단한 clean 가드에서 중단(코드 교체/재시작0). 실제 파일 무변경을 대조하고 기존 excludesFile만 명시해 재실행했다. 가드를 끄거나 파일을 삭제하지 않았다.
- 운영 verify **1684 passed/2 known xfailed**(80.05초), 격리0·문법/비밀정보 검사 통과 후 **00:47:47 KST 재시작, PID3274983**. pytest 요약의 기존 pykrx warning1 외에 종료 시 과거 임시 디렉터리 정리 ENOTEMPTY 경고가 별도로 발생했으며 테스트/배포 exit0이다. 원인 미확정·임의 삭제 없음.
- 초기 브로커 정상·pending0·stale0, 설정3개/킬스위치4경로 지문 동일. rollback 없이 같은 Git 트리에서 main으로 복귀했다. 토스 키·플래그·승인 파일·토큰·주문/전략 설정은 변경하지 않았고, Toss 실관측은 아직 시작하지 않았다. 150초 후 관찰·활성화 다음 결정 정본은 `docs/reviews/toss-pr-integration-2026-09-17.md`.
- **00:50:44 KST(150초 이후)** 동일 PID·브로커 정상·pending/stale/연속 실패0, KIS 오류0. 새 PID ERROR/Traceback/Unclosed client session0. 다음 장중/5분 동기화 여러 회차 인수와는 구분한다.

## 2026-09-17 — docs(T12): 열린 PR 통합·중복 #68 정합화

- #68 정합화 head `93570df` 독립 재리뷰 승인·CI run35116712908 SUCCESS 후 main `6ac6ce0` 병합, 당시 열린 PR 0개. 원본 구현을 복구하지 않았으며 #70 대비 실행 코드 diff0을 병합 후에도 확인했다. 운영 배포/활성화 결과는 별도 후속 기록으로 남긴다.
- 사용자 지시로 #70을 main `1c9531c`에 병합했다. 새 KST 전체 검증은 1684 passed/2 known xfailed/1 기존 warning, 격리0·문법/비밀정보 검사 통과다.
- #68 원본 `0b978e0`을 독립 Astra/xhigh로 다시 검토했다. 구형 provider/스케줄러/하트비트는 #70 정본으로 해결하고, 구형 parity 모듈·테스트 2개는 대체된 구현으로 제외한다. 실행 코드·현재 테스트·운영 설정·의존성은 #70과 동일하다. 원본 이력은 merge 부모로 보존하며 강제 push하지 않는다.
- 원본 리뷰 프롬프트는 역사 배너와 함께 보존하고 `.env.example`만 `TOSS_API=0`·빈 자격·별도 승인 필요로 보완했다. 원본의 호가/상하한가/지수·비일봉 래퍼·미배선 일봉 대조는 이번 승인 관측 범위에 포함하지 않는다.
- 사용자는 배포/재시작/토스 활성화와 단일 발급·조회/원장 저장 가능을 확인했다. 이 항목은 배포나 실관측 완료 증거가 아니며, launcher·실제 plan/grant 연결은 아직 미구현이다. 상태 정본: `docs/reviews/toss-pr-integration-2026-09-17.md`.

## 2026-09-16 — feat(T12): 승인 기반 Toss 관측 런타임 (기본 OFF, 실관측 미시작)

- 사용자 승인한 Plan→Do→See로 #67 기반을 보존하며 운영자 read-only 승인 등록부·계획/실행 증명 바인딩, lazy OAuth·bounded GET/POST, 전용 worker·지속 원장·현재가/캘린더 관측과 오프라인 리포트를 추가한다. 실제 승인값·키·launcher 배치는 설치하지 않는다.
- 역할별 격리 병렬 구현(Astra/high 인증·전송, Terra/high 원장→리뷰 후 Astra/high 보강), 별도 Astra/xhigh 리뷰. 토큰 정상 캐시 보존·발급 예산 전검사, 정확한 송신 기한·시계 이동, 원장 fsync/재시작/중복·비교 분모, worker 취소/종료, UTC/KST 하트비트와 optional import 실패를 회귀 테스트로 고정한다.
- KR 스케줄러는 선택적 task 생성과 마지막 성공 후보의 동기 복사만 연결한다. OFF는 승인 파일·worker·잡·키 접근 0, ON도 유효 승인/시작 증명 없으면 실행 거부. 추가 KIS HTTP 0, 기존 주문/청산/사이징·일봉 live·점수/표시 fallback은 미변경이다.
- `auth_max_issues`는 worker 수명당 POST 상한(재시작 합산 아님), bootstrap만 durable 1회다. 관측 성공과 가격 비교는 별도이며 시각/시장 기준 결측은 insufficient; `production_eligible=False` 유지.
- 검증·리뷰 SHA/인수 근거·잔여 한계 정본: `docs/reviews/toss-runtime-2026-09-16.md`. 기존 #68은 보류, #70에서 통합하며 main 병합·SSH·배포/재시작·주문/설정 변경은 하지 않는다.
- 최종 source `984dbdf`: UTC/KST 각각 **1684 passed / 2 known xfailed / 1 기존 warning**, 격리0·문법/비밀정보 검사 통과. 독립 통합 리뷰 P1 client 자격 바인딩·P2 동적 OFF 종료 진단까지 재현 수정·재리뷰 승인(잔여 P0/P1/P2 0). 실제 API 인수가 아닌 합성 HTTP 검증이며 launcher/운영 승인 설치·실자료 최소 영업일 검증은 미실시다.

## 2026-09-16 — docs(T12): PR #68 보류·Codex 인계와 승인 기반 관측 런타임 설계

- 최신 main `c32de93`(#67 기반·#69 리뷰 도구 수정)에서 별도 feature 작업공간을 만들고, 중복 구현 #68 `0b978e0`의 인증/보안·자료 계약·관측 원장/하트비트 리뷰를 인계 문서로 고정했다. #68의 기본 ON·revoked 재발급·불명확 발급 반복·보안 저장/전송·결측 통계·전량 실패 성공 처리 문제를 단순 충돌 해결로 덮지 않는다.
- #67 보존·기본 OFF·별도 승인 등록부/키 로더·실 OAuth 어댑터·Toss 전용 worker·지속 attempt 원장·가격/캘린더 분리 설계를 작성했다. 첫 범위는 추가 KIS 조회0, 시각/시장 미확정은 유효 비교 제외, 일봉 실관측 및 소비자 승격은 별도다. **상세 설계 사용자 확인 대기이며 런타임 구현은 아직 없다.**
- 기준선 KST 전체1378 passed/2 known xfailed/1 기존 warning·격리0·문법/비밀정보 패턴 검사 통과. 신규 설계의 인수 통과나 실자료 검증으로 계산하지 않는다. 작업별 근거는 `docs/reviews/toss-phase1-handoff-2026-09-16.md`.
- 문서만 변경. 실제 자격/운영 토큰/캐시·인증 API·SSH·배포/재시작·주문/설정·#68 상태 변경 없음. Claude의 별도 작업공간을 변경하지 않았다.

## 2026-09-16 — ops(dev): Codex 샌드박스 복구 — 번들 bwrap 용 AppArmor userns 프로파일 (리뷰 스크립트 기본 read-only 복귀)

앞 항목(PR #69)의 후속. 사용자 승인으로 호스트 설정을 바꿨다.
- **원인 재확인**: Ubuntu `kernel.apparmor_restrict_unprivileged_userns=1` 은 프로파일 없는 실행 파일이 userns 를 만들면 `unprivileged_userns` 프로파일로 전이시켜 capability 를 전부 거부한다 → bwrap 이 네임스페이스 안 loopback 을 못 올림.
- **조치**: `/etc/apparmor.d/codex-bwrap` — Codex 번들 bubblewrap(`~/.nvm/.../codex-resources/bwrap`, 노드 버전·플랫폼 글롭)에 `flags=(unconfined) { userns, }` 만 부여(Ubuntu 가 chrome/code 에 쓰는 패턴). 정본 `scripts/ops/apparmor/codex-bwrap`, 설치 `scripts/ops/apparmor/install.sh`. 다른 실행 파일·시스템 sysctl 무변경, AppArmor 거부 로그 0.
- **검증**: 번들 bwrap 직접 실행 `--unshare-user/--unshare-net/--unshare-all` 전부 성공(`lo` 확인). `codex exec --sandbox read-only` 디버그 프로브 9초 완주 — `exec_command success=true`, `SANDBOX_OK`, 번들 bwrap 사용 경고만. 프로파일 직후 1회 180초 무출력 타임아웃이 있었으나 같은 명령 재실행(19초)·디버그 실행(9초) 모두 정상이라 일회성으로 판정(원인 미확정).
- `scripts/dev/codex_review.sh` 기본값을 **read-only 샌드박스**로 복귀(미설정 → read-only + 프로브, 빈 값 → 플래그 없음, 그 외 → 그 모드). 테스트 9건.
- `~/.codex/config.toml` 의 `danger-full-access` 는 **유지** — 다른 Codex 세션이 진행 중이라 전역 기본값 변경은 보류. 리뷰 스크립트는 명시 플래그라 영향 없음. 배포판 `bubblewrap` 미설치(번들본으로 충분).

## 2026-09-16 — fix(dev): Codex 교차 리뷰 연속 실패 원인 확정·수정 (`--sandbox read-only` 가 config 우회를 덮어쓰던 문제)

계기: 8~9월 `scripts/dev/codex_review.sh` 가 매번 `bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted` 로 저장소를 못 읽고 "미검증" 으로 끝났다(T10·T11·T12 전부).
- **근본 원인**: 이 호스트(Ubuntu, `kernel.apparmor_restrict_unprivileged_userns=1`, AppArmor 활성)에서 Codex 번들 bwrap 이 비특권 사용자 네임스페이스 안에서 loopback 을 설정하지 못한다. 시스템 bwrap 은 미설치, 번들 경로 `@openai/codex-linux-x64/vendor/.../codex-resources/bwrap`.
- **직접 원인**: 2026-08-02 에 `~/.codex/config.toml` 에 `sandbox_mode = "danger-full-access"` 우회를 넣어 뒀는데, 리뷰 스크립트가 `--sandbox read-only` 를 **하드코딩**해 CLI 플래그가 config 를 덮어썼다. 플래그 없이 실행하면 즉시 정상(실측: 30초 내 `git log` 까지 성공).
- 수정: 샌드박스 플래그를 기본 비지정으로(config 를 따름), `QWQ_REVIEW_SANDBOX=<mode>` 로 명시할 때만 전달하되 **1회 프로브**로 bwrap 오류를 감지하면 즉시 실패(조용한 미검증 방지). 읽기 전용 계약(파일 수정·git 쓰기·설치·네트워크 금지)은 프롬프트에 명시. 테스트 `tests/dev/test_codex_review.py` 7건(기본 무플래그·env 전달·프로브 실패 fail-fast).
- **수정본을 수정된 스크립트로 실제 Codex 에 리뷰시켜 8월 이후 첫 정상 완주**(gpt-6-astra, 결론까지 출력). Codex 가 낸 P1 1(샌드박스 제거로 쓰기 권한 부여)·P2 2(프로브 pipefail 오판, 프로브 cwd 불일치)를 반영 — 프로브를 1회 호출·rc/출력 분리 판정으로, `cd "$ROOT"` 를 프로브 앞으로, 그리고 **리뷰 전후 작업 트리·HEAD 대조로 변경 시 경고+exit 3**(격리 대체가 아닌 위반 탐지). 테스트 8건.
- 샌드박스 자체를 살리는 것(번들 bwrap 에 `userns` 허용 AppArmor 프로파일 또는 sysctl 완화)은 호스트 보안 설정 변경이라 **별도 승인 대상** — 이번엔 하지 않았다. 문서 `docs/operations/local-development.md` §9.
- 부수: 기존 메모리의 "Codex 는 grounding 인라인 필수" 지침은 스크립트 경로에 한해 더 이상 필요 없다(리뷰 결과의 실코드 대조 원칙은 유지).

## 2026-09-16 — docs: 토스 오프라인 PR 통합·실수집 전 사전점검

- 사용자 요청에 따라 설계 PR #65를 main `a28f12e`에 병합하고 구현 PR #67을 생성했다. 이 항목은 #67 병합 전 기록이며 이후 병합 상태/merge SHA는 해당 PR에서 확인한다. 별도 PR #66의 관측 기록은 모두 보존하며 main과 동기화했다.
- 새 로컬 검증은 구현1375 passed/2 xfailed, 설계 동기화1019 passed/2 xfailed·각 기존 warning1, 격리0·비밀정보 검사 통과. 기존 소스의 독립 리뷰 승인과 새 CI 검증을 구분한다.
- 병렬 사전점검으로 승인 bool/합성 manifest의 실자료 권한 한계, KIS 관측시각 미제공, 프로세스별 한도, live 원장 재시작 계약 공백을 기록했다. 엔진 내부 독립 저우선 작업을 권고 후보로 두며 설계 승인 전 새 구현을 시작하지 않는다.
- 기본 OFF·운영 미배선·실자료 관측 미시작. 토큰 발급·인증 API·주문/설정·배포/재시작 없음. 정본은 `docs/reviews/toss-phase1-offline-2026-09-16.md`의 PR 통합·사전점검 절이다.

## 2026-09-16 — feat: 토스 Phase 1 오프라인 기반 (기본 OFF, 운영 미배선)

- 검토된 설계 PR #65 `2235586` 위 별도 feature 브랜치에서 보안 토큰 저장/상태 머신, 정확한 GET 3경로 조회 client/transport, 공유 deadline·retry/page 예산, 시세/일봉 정규화와 합성 shadow CLI를 구현한다. 실제 OAuth 발급기는 주입 인터페이스뿐이며 기존 broker/core/schedulers·설정·의존성 파일은 바꾸지 않는다.
- 독립 리뷰에서 늦은 revoked 응답/손상 auth 지문, 오래된 요청의 회로 해제/반복 취소 정리, 중복·미래 관측·거래일/시장/페이지 커서, 비교 자료의 관측 나이·정확한 경계/수치범위 문제를 재현하고 회귀 테스트로 보완한다. 진행·재리뷰·최종 검증 수치는 `docs/reviews/toss-phase1-offline-2026-09-16.md`가 정본이다.
- 최종 통합 리뷰의 재시도 예산·페이지 만료 결함을 수정했고, 폐기 응답→첫 await 전 immutable 관측·관측별 해결 증거로 deadline/취소·재시작 우회를 닫았다. 식별자 JSON 크기·세대 번호 도메인 정합화와 반환 직전 deadline 검사를 추가했다. 병렬 실행에서 드러난50ms 테스트 불안정성은 주입 시계/이벤트·task 회수로 수정했으며 운영 시간 정책은 유지한다.
- 최종 소스 `2bf7842`: 독립 코드 리뷰 **Approved**, 미해결 Critical/Important/Minor0. UTC/KST 각각 **1375 passed / 2 xfailed**(기준선 대비356건 증가), 격리0·문법·비밀정보 검사 통과. 당시(설계 PR #65 병합 전)는 브랜치 푸시만 수행했고 main 병합/실자료 관측은 미실행이었다. 후속 PR 통합은 위 별도 항목에서 추적한다.
- 공개 OpenAPI `1.2.17` 원본 SHA와 사용 계약 메타데이터를 고정한다. 파일 입력 CLI는 합성 자료만 처리하며 p95/유효·제외·실패·중복 분모를 보고한다. 합성 수치·fixture 정책을 실자료 승인으로 쓰지 않으며 `production_eligible=False`를 유지한다.
- **실토큰/인증 API·운영 캐시·주문·설정·SSH·배포·재시작 변경 없음.** 모든 런타임 진입은 미배선·기본 OFF. Phase 1의 실자료 3영업일 관측, Phase 2 후보/점수, Phase 3 표시 wrapper는 별도 승인·구현 대상이다.

## 2026-09-15 — docs: 토스 설계 Codex 후속 보완 (T12, 구현 없음)

- Claude 설계 `85a4266`을 최신 main `8849d92`와 공개 OpenAPI `1.2.17`에 대조하고, P1 4개/P2 10개를 문서·향후 인수 명세로 보완했다. 과거 Claude 검토 34건의 완료 수를 재사용하거나 Toss 런타임 결함을 실행 재현했다고 주장하지 않는다.
- **아래 이전 적대적 검토 기록의 잔존 정책은 이 항목과 최신 설계로 대체된다**: revoked 동일 캐시 발급 허용 → mint0/지속 auth 회로; 일반 atomic writer → 전용0600 보안 저장; 브로커 전역 주입 훅/정규장 청산 허용 → 전 세션 KIS 단독·표시 wrapper만; 숫자 결측의0 허용 → 내부 nullable와 legacy 필수 필드 게이트 분리; Phase1 기본on → 모든 기본off/실자료 별도 승인.
- 2봉 당일/전일 오인·200봉52주 모순, 캐시 shadow 누출, 수급/유니버스 의미, 발급/한도/페이지 전체 deadline·총retry1, HTTP allowlist·로그 보안, Phase0 실제 원인/코드 완료와3영업일 관측 분리, manifest 분모/승격 조건을 보완했다. 가격 근접성과 거래소 계약/실행 안전성은 별개다.
- 필수 Codex CLI는 read-only sandbox의 bwrap 오류로 미완료(승인으로 계산 안 함). 별도 병렬 에이전트가 실제 소비 코드/토큰/보안/Git을 읽기 전용 대조했다. 상세 검증·재리뷰 상태는 `docs/reviews/toss-design-codex-2026-09-15.md`에 기록한다.
- **문서만 변경**. Toss 구현·패키지 설치·토큰/인증 조회·운영 배포/재시작·주문·설정 변경 없음. §10 A01~A14는 아직 실행하지 않은 향후 테스트 명세다.

## 2026-09-16 — docs: 배포 3건 장중 1차 관측 (T11·KIS 원장·T12 Phase 0)

09-16 09:00~10:52 장중 읽기 전용 관측. 상세는 `docs/operations/monitoring-checkpoints.md`.

- **T11 팀 근거·EntryPlan shadow**: 10:30 슬롯 원장 6행 append. `success_probability` 6/6 None, `data_sufficiency` partial 6/6, `stance_v2` hold 6/6, `execution_state` candidate 6/6, 기권 0. `shadow_plan_check` 0건 — 현금 0.49% 라 매수 신호가 엔진 현금 검사에서 먼저 걸리므로 **정상**(훅이 그 뒤에 있다).
- **KIS 원장 연속조회 종료**: 같은 시간대 비교로 원장 거절 **236건 → 46건(80% 감소)**. 다만 페이지 수·스냅샷 재사용 로그가 `logger.debug` 라 운영 로그에 안 남아 **직접 증거는 미확보**(간접 증거만). 동기화 잔고 실패 2회는 재시도로 복구.
- **T12 Phase 0 스크리닝**: 거래량 급증 채널이 **0개 → 1~3개로 복구**(배포 전 30일간 2,474회 전부 0). 0개인 경우도 새 계측으로 '응답 30행·게이트 탈락'이 구분된다. 네이버 경고 0건.
  - **정정**: PR #60 본문의 "배포 전 후보 26~27개"는 30일 평균이었고 어제 같은 시간대는 이미 34개였다. 오늘 33개로 **통합 후보 수 증가는 확인되지 않았다.** 개선 효과 판정은 같은 시간대 비교로만 한다(문서에 주의사항 기재).
- 미확인 이월: 16:00 수급 5일 배치 실행 여부(저녁 재확인), 장외 300초 동기화 게이트, 채널별 기여 수 계측.

## 2026-09-15 — ops: MCP 제거 배포·재시작 (PR #63)

- 독립 Codex 리뷰 승인·필수 verify(run34975893319, 1분12초) 성공 후 main `c9923bfac024a5abdd5a44916a6d1242f7132d83` 병합. 장외·pending0·청결·설정 지문 확인 후 `local_deploy.sh`로 적용, 운영 측 verify 1019 passed/2 xfailed·격리 위반0(21.94초).
- **22:37:08 KST 재시작(PID3082563)**. KIS 연결22:37:08·뉴스/DART 검증기 초기화22:37:12·엔진 시작22:37:14. 새 PID MCP 경고0·ERROR/Traceback0·Unclosed client session0(22:38:22 관찰). 패키지 설치·주문·설정·킬스위치 변경 없음(7경로 지문 동일), pending0·daily_trades0·정체/실패 없음.
- 복구 가능한 Git 이력은 보존하며 배포 실패/롤백 없음. main 복귀는 같은 트리에서 CAS fast-forward로 수행해 구버전 파일을 일시 적용하지 않았다. 장외 동기화 300초와 장중 실자료 미관측 한계·후속 관찰은 `docs/reviews/mcp-retirement-2026-09-15.md` 참고.

## 2026-09-15 — refactor: 미사용 MCP 런타임 제거

- 사용자 승인으로 패키지 설치 대신 미사용 연결을 정리한다. `run_trader` 부팅 연결과 `src/utils/mcp_client.py`, StockValidator의 MCP 조회·파싱·캐시·미검증 가산, 전략 수집기의 미소비 업종 조회와 수급 탐지기의 잘못된 MCP 폴백을 제거한다.
- 기존 KIS 투자자 일별 조회·공급자 미주입 시 일일 수급 폴백, 일반 pykrx, 네이버 뉴스·DART 직접 검증은 유지한다. 공개 검증 결과의 수급/공매도/버즈 기본값은 계속 미획득·무가산이며 `approved=True`를 실제 검증 성공이나 위험 해소로 바꾸지 않는다. 확인된 공시 위험 차단·뉴스/공시 조정은 보존한다.
- 운영은 MCP 미연결 상태였으므로 보조 가산을 신규 활성화하지 않는다. 패키지·환경·주문·설정·킬스위치 무변경. 과거 MCP 연결 환경에서는 보조 가산이 사라지는 의미 변경이며 모든 환경의 기준선 동일을 주장하지 않는다.
- 격리 병렬 구현(Astra/high 검증기, Terra/high 전략 공급자), 부모 부팅 배선·문서·통합, Astra/xhigh 독립 리뷰. 테스트 교체·RED/GREEN·검증·리뷰·운영 배포 상태는 `docs/reviews/mcp-retirement-2026-09-15.md`에 기록한다.
- 검증: MCP 전용 20건 폐기·신규 17건 추가, UTC/KST 각각 **1019 passed / 2 xfailed**·격리 위반 0. 독립 리뷰 신규 P0/P1/P2 0·승인. 비차단 테스트 의견 1건(예외에 흡수되는 미호출 검사)은 호출 목록 외부 단언으로 보완·한정 재리뷰 승인·메모리 변이 실패 확인. 아직 미배포.

## 2026-09-15 — docs: 토스증권 도입 설계 적대적 검토 반영 (T12, blocking 11건)

설계서 초안(PR #60 에 함께 들어감)을 4관점 적대적 검토(스펙 정확성·아키텍처 정합성·돈 경로 위험·단계 검증 가능성)에 부쳐 **지적 43건 → 확정 34건(blocking 11)** 을 반영했다. 정본 OpenAPI/AsyncAPI 문서와 실제 저장소 코드로 교차 검증한 결과다.

**blocking 반영**
- **토큰 `401 token-revoked` 처리 방향 반전**(§4.2) — 초안은 "캐시 무효화 후 1회 재발급"이었으나 스펙 권고는 *최신 토큰으로 재시도*다. 이 코드는 "다른 주체가 더 새 토큰을 발급했다"는 신호라, 재발급하면 방금 정당하게 발급된 상대 토큰을 죽여 §6.2 가 막으려던 핑퐁이 그대로 발생한다("1회만"은 각 프로세스가 독립 수행하므로 전역 루프를 못 막는다). 캐시 재읽기 → 다르면 재시도 → 같을 때만 락 잡고 double-check 후 1회 발급으로 교체. `expired-token`/`invalid-token` 과 **에러 코드로 구분**(HTTP 401 만으로 분기 금지).
- **반환 계약에서 `None` 금지**(§4.4) — 초안의 "채울 수 없는 값은 0 이 아니라 None"은 기존 소비자를 죽인다. `quote.get(k, 0)` 방어는 값이 None 이면 default 를 쓰지 않아 `Decimal(str(None))` 이 터지고, 그 예외가 REST 피드의 per-symbol `except → debug` 에 삼켜져 **폴백이 성공했는데 청산 체크가 조용히 스킵**된다. "타입 도메인 불변"으로 교체하고 결측은 `data_status`·`missing_fields` 메타 키로만 전달. 0 금지 규칙은 신규 키에만 적용.
- **일봉 정렬 역전**(§3.3.5) — 토스 `/candles` 는 **최신순 내림차순**, KIS 는 오래된 순. 소비자 9곳이 `[-1]`·`[-200:]` 로 "끝이 최신"을 가정하며 **같은 유형의 역전이 2026-08-07 에 두 번 실사고**를 냈다(섹터 수익률 부호 역전). 날짜 포맷(ISO8601 vs YYYYMMDD)·거래대금 축 부재·`adjusted` 기본값까지 어댑터 정규화 대상으로 명문화.
- **호가 폴백 전면 금지**(§6.1·§3.1·Phase 3) — 호가는 매도 지정가로 직결되는데 토스 호가 응답에 **거래소 식별 필드가 없다.** 통합 최우선 매수호가로 지정가를 내면 KRX 에 미체결로 남아 청산이 지연된다. Phase 3 대상에서 `orderbook` 삭제.
- **랭킹 필드 의미 한정**(§3.3.1) — `changeRate` 는 **소수비율**(0.0125=1.25%)이라 KIS `change_pct`(퍼센트) 자리에 ×100 변환 필수. `tradingVolume` 은 duration 누적이고 `TOSS_SECURITIES_*` 는 토스 체결분만 집계하므로 합성 소스에서 배제. `TOP_GAINERS/LOSERS` 는 기간 등락률이라 배제.
- **Phase 3 진입 임계값 사전 등록**(§5) — "정규장엔 통합=정규장 시세"는 스펙 근거가 없다(토스는 KRX 단독가를 제공하지 않는다). 차이는 제거 불가이며 측정 대상이므로 p95·초과 비율 임계값을 **데이터 보기 전에** 등록하고 측정 후 변경 금지.
- **라우터 배선 축소**(§4.1·Phase 3) — 전역 교체는 `get_quote` 23곳·`get_daily_prices` 12곳이라 과도. `allow_fallback: bool = False` opt-in 으로 바꾸고 청산·사이징·주문 경로는 기본값(KIS 단독) 유지. 브로커에는 토스 import 를 두지 않고 **주입형 훅**으로 배선.
- **OAuth 스코프 부재**(§6.5) — 시세용 토큰이 곧 주문 권한 토큰이고 `X-Tossinvest-Account` 도 비밀이 아니다. "주문 API 를 쓰지 않는다"는 우리 코드 관례일 뿐 권한 경계가 아니며 **실효 경계는 허용 IP 하나뿐**임을 명시. 재발급은 사용자 판단으로 미실시(현재 키 유지).

**advisory 반영**: 상/하한가≠신고가 포착 구분, NXT 시간외 폴백이 청산 직행하는 경로, 매수 유의사항·거래정지 플래그(신규 능력), `timestamp` 조건부 nullable, decimal 문자열 타입, 대시보드가 `source` 를 리터럴로 쓴다는 사실, 파일 락 근거 정정(대시보드는 봇과 동일 프로세스), 토큰 캐시 경로를 생성자 인자로(테스트 격리 가드), 봇 외 발급 금지, **§6.6 폴백 실패 경로의 지연**(타임아웃·재시도 상한·서킷브레이커) 신설, Phase 0 기준선 계측으로 Phase 2 효과 분리, 일봉·수급의 거래소 기준 확정, Phase 4 WebSocket 이 전 세션 통합 시세를 푸시한다는 경고.

- 문서: 설계서 291→310줄, `docs/integrations/external-apis.md` 토스 절에 정렬·토큰·스코프 제약 추가. **구현 없음.**

## 2026-09-15 — ops: Codex 최종 리뷰 후속 배포 (PR #61, 21:56 KST)

- 문서 포함 `4b70a34..9584df4` 독립 Astra/xhigh 최종 리뷰 승인(신규 P0/P1/P2 0). 필수 verify(run34971599511) 성공 후 보호 규칙 우회 없이 main `82b50392f7e4dccbbffdfc60e7ccfce08544d3ec` 병합·배포.
- `local_deploy.sh` 운영 측 검증 1022 passed/2 xfailed·격리 위반0·문법/비밀패턴 통과(21.95초). **21:56:43 KST 재시작**, PID3037106, KIS 연결21:56:44·엔진 시작21:56:51. 이전 checkout `4b70a34`, 배포 실패/롤백 없음.
- 주문·설정·킬스위치 변경 없음: 설정3파일/킬스위치4경로 지문 동일. 위험 사이징/팀 정책 승격·canary 시작 없음. 초기 broker connected·pending0·stale{}; 기존 MCP SDK 부재의 pykrx/naver_search 경고는 남음. 종료된 이전 PID의 Unclosed client session 1건과 새 프로세스 오류를 구분한다.
- main 복귀는 이전 main의 조상 관계 검증 후 compare-and-swap 방식으로 fast-forward하여, 운영 파일을 잠시 구버전으로 되돌리지 않고 동일 트리를 유지했다. 재시작은 추가로 하지 않았다. 지연 관찰·잔여 한계는 `docs/reviews/codex-followups-2026-09-15.md`.
- 21:59:42(+179초)와 22:02:10(+327초) ops-check 모두 KIS 오류0·pending0·정체/실패 없음. portfolio sync 성공21:57:53 확인, daily_trades0. 새 DART/EntryPlan/저녁 CF 실자료 경로는 해당 스케줄 때 추가 관찰하며 투자 성능 검증 완료로 간주하지 않는다.

## 2026-09-15 — fix: Codex 독립 리뷰 후속 CR1~CR4 (원장·DART·replay)

- 사용자 지시로 최종 리뷰를 Claude에서 Codex로 대체. 이전 `1aba7d7..53ea967` 독립 리뷰에서 신규 P2 2건·기존 시각 계약 P2 2건 재현, 후속 수정 기준은 PR #60을 포함한 `4b70a34`. 격리 워크트리 병렬 구현(CF/replay Astra/high, DART Terra/high), 구현과 별도 Astra/xhigh 독립 리뷰. 세 작업의 초기 리뷰에서 추가 P2 2건을 찾아 수정·한정 재리뷰 승인했다.
- **CR1 CF** (`counterfactual_tracker.py`): 저널 일시 읽기 실패 때 기존 BUY의 `entry_px/rN/xN/deliberation_ids`를 삭제하지 않고 `fill_evidence_unknown=True`로 보존·저장. 요약 분모·가격 갱신·보존기간 정리에서 제외하고 미체결 확인 후 원 측정값으로 복귀. 종목/벤치마크의 정확한 표본일 봉이 없으면 뒤 날짜로 대체하지 않는다. 독립 리뷰에서 드러난 오래된 미완성 150건의 예산 독점은 행별 `last_price_attempted_at` 저장·미시도/오래전 시도 우선으로 해결, 재시작 후에도 공정성 유지(150건 상한 불변).
- **CR2 DART** (`dart_checker.py`): 목록/행/비공백 문자열 `report_nm` 검증, 손상은 `fetched=False`·미캐시. 정상 중립/명시적 0건/013·호재·위험 분류 보존. 독립 리뷰의 실제 StockValidator/StockScreener 대조에서 mixed 호재+손상 행이 `fetched=False`인데도 +0.10/+15 가산되는 경계를 수정했다. **불완전 목록의 호재 목록/긍정 가산은 억제, 이미 확인된 위험 차단·감점은 유지**. 실제 신호 의미 변경이며 shadow-only/모든 live 동작 불변이라고 주장하지 않는다. 임계값·설정은 불변.
- **CR3/CR4 replay** (`entry_plan.py`, `team_policy_ab.py`): 만료·호가 비교는 명시 now의 naive=KST/aware=실제 순간, 감사 시각 표현 유지. top/nested `observed_at`의 미래·명시 손상 입력은 보고서 전체 제외하고 다른 정상 보고서는 유지(None/키 없음은 미상 유지). CHECKER_ERROR는 일반 미체결·기회비용과 분리해 선정 수/오류 수/유효 분모를 함께 출력, 모두 오류면 fill_rate=None. 기존 no-now host-local 보고서 호환·manifest·주문/청산 임계값 무변경.
- 새 회귀 파일: `test_codex_cf_preservation.py` 14건, `test_codex_dart_schema.py` 25건, `test_codex_replay_time_contract.py` 55건. 상세 RED/GREEN·통합 검증·최종 리뷰·실제 배포 결과는 `docs/reviews/codex-followups-2026-09-15.md`에 기록한다. 투자 성능 검증·위험 사이징/팀 정책 승격·canary 시작 없음. **주문·설정·킬스위치는 유지**한다.

## 2026-09-15 — fix(screener): 조용히 죽어 있던 발굴 채널 3건 복구 (T12 Phase 0)

계기: 토스증권 API 도입 조사 중 스크리닝 채널 다수가 **에러 없이 0건**을 내고 있던 것이 드러났다. 소스를 바꾸기 전에 자체 버그부터 고쳐야 비교가 오염되지 않는다.

- **거래량 급증 순위 (30일간 2,474회 전부 0개)** — `kr_screener.screen_volume_surge` 의 `FID_COND_SCR_DIV_CODE` 가 `20101` 이었다. 이 TR(FHPST01710000)의 화면코드가 아니라서 KIS 가 `rt_cd=0 "정상처리"` 와 함께 **output 0행**을 돌려줬다(오류 로그가 0건이던 이유). **라이브 프로브로 확정**: 같은 토큰·같은 시각에 `20101` → 0행, `20171` → 30행. `20171`(HTS [0171])로 교정하고 `FID_TRGT_EXLS_CLS_CODE` 10자리·미사용 조건 공백으로 스펙을 맞췄다.
  - 진단이 함께 제안한 `FID_BLNG_CLS_CODE=1`(거래량증가율순)은 **채택하지 않았다** — 같은 프로브에서 증가율순 상위 3종목이 전부 전일 거래량 2~6주짜리 채권형 ETF·ETN(증가율 9999.99%)이었다. 평균거래량순(`0`)을 유지한다.
  - `vol_inrt` 결측·비숫자 시 같은 응답의 `prdy_vol` 로 자체 산출하고, 둘 다 없으면 **1.0 을 지어내지 않고 건너뛴다**(1.0 은 `min_volume_ratio=2.0` 미만이라 조용한 전량 탈락이 된다). 0개일 때 응답 행수·비율산출불가 건수를 WARNING 으로 남겨 "빈 응답"과 "전량 탈락"을 구분한다.
- **전종목 5일 수급 배치 (30일간 0회 실행)** — `kr_scheduler` 가 존재하지 않는 `..data.providers.supply_score_provider` 를 import 해 매 거래일 16:00 `ModuleNotFoundError` 가 나고 `except` 가 WARNING 한 줄로 삼켰다. 실제 모듈은 `supply_score`. 함수 본문 안 lazy import 라 기동 시엔 드러나지 않았다.
- **네이버 금융 크롤링** — (1) `_naver_crawl` 이 `kis_rate_limit.acquire()` 를 호출해 **KIS 초당 예산을 소모**하고 있었다(2026-09-03 에 같은 파일의 진짜 KIS 호출 2곳과 일괄 삽입된 줄). 외부 사이트이므로 제거. (2) 2026-09-11 테이블 구조 변경 이후 파싱 성공 0건(796회), KIS 실패 시 주력으로 승격되는 경로도 29회 전부 0종목이라 `screen_all(use_naver=...)` 기본값을 **False** 로 내렸다. 일 265건의 WARNING 노이즈가 사라진다. 파싱 코드는 토스 도입 작업과 충돌을 피해 남겨 둔다.
- 테스트: `tests/test_phase0_screener_supply_2026_09_15.py` 12건 — 화면코드·정렬·스펙 파라미터 단언, vol_inrt/prdy_vol/비숫자/산출불가 4경로, 네이버 리미터 미사용·기본 OFF, **내부 import 해석 검사**(4개 핵심 파일의 상대 import 를 `find_spec` 으로 전수 확인 — 같은 유형의 오타 재발 차단).
- 돈 경로: 발굴 후보가 늘어나는 방향이라 **신규 매수 후보 수가 바뀐다**. 현재 현금 0.4%로 실주문은 나가지 않지만, 스크리닝 점수 분포 변화는 배포 후 관측 대상.

## 2026-09-15 — docs: 토스증권 Open API 2차 데이터 소스 도입 설계 (T12, 구현 미착수)

계기: KIS 초당 한도·HTTP 500 반복에 더해, 조사 과정에서 **백업 채널이 이미 사망**한 것이 확인됐다 — 거래량 급증 순위 30일간 2,474회 전부 0건(`vol_inrt` 파싱), 신고가 포착 2,469회 전부 0건, 네이버 크롤링 09-11부터 파싱 0건, pykrx WICS 30일 성공 0건, 전종목 수급 배치는 `supply_score_provider` 모듈명 오타로 한 번도 실행되지 않음. 스크리닝 후보가 35개 → 26개로 약 25% 감소.
- 설계서 `docs/superpowers/plans/2026-09-15-toss-securities-fallback.md` 신규 — 경계(주문·잔고는 KIS 단독), 커버리지 매핑, 토큰 단일성·리미터·라우팅 아키텍처, Phase 0~4 단계 도입, 위험(가격 기준 차이·토큰 상호 무효화·세션 자동 교체 금지)·보류 항목.
- 실측 확인(운영 서버에서 직접 호출): 토큰 발급 200(`expires_in` 86399, 클라이언트당 1개), 허용 IP 통과, 시세·캔들·랭킹·수급·지수·캘린더·종목 마스터 전부 200. rate limit 그룹별 TPS 헤더 확인.
- 장 운영시간 실측(KRX+NXT 통합): 프리 08:00~09:00(08:50~ 단일가), 정규 09:00~15:30(15:20~ 종가 단일가), 애프터 15:30~20:00(15:40 단일가 종료). 코드 `utils/session.py` 는 단일가 구간을 휴장으로 빼는 보수적 매핑이라 주문 안전상 어긋나지 않으나 하드코딩이라 캘린더 대조가 필요.
- 문서: `docs/integrations/external-apis.md` 에 토스 절 추가(미구현 명시).
- **구현·배포 없음.** Phase 0(자체 버그 3건)·약관 확인이 선행 조건.

## 2026-09-15 — ops: Codex R1~R8 수정본 배포 (20:47 KST, PR #58)

- 사용자 후속 승인("주문·설정은 유지하고 수정본만 배포")에 따라 PR #58의 필수 verify 성공 후 main `53ea967` 병합·배포. `local_deploy.sh`에서 916 passed / 2 xfailed·격리 위반 0·문법/비밀패턴 통과, 20:47:03 재시작(PID 2925793), KIS 연결·엔진 시작 확인.
- 배포 전 발견한 UTC host-local 시계 회귀는 코드 수정·UTC/KST 각각 전체 916건 통과·Astra/xhigh 한정 리뷰(지적 0)로 해소. R1~R8 전체 Claude 최종 독립 리뷰는 여전히 미실시.
- 초기 헬스 연결 정상·pending 0·하트비트 정체 없음·기동 이후 ERROR/Traceback·EGW00215 0. 설정 3파일·킬스위치 4경로 지문 동일, 주문/설정/킬스위치 변경·정책 승격·canary 시작 없음. 상세 `docs/reviews/codex-remediation-2026-09-15.md` 후속 배포 결과.
- 첫 배포 호출은 격리 환경에서 Git 전역 제외 규칙을 못 읽어 청결 가드에서 중단(checkout·재시작 없음). 기존 XDG_CONFIG_HOME 경로를 명시해 해결했으며 로컬 설정 파일은 편집하지 않았다.
- 20:49:49 ops-check(166초 후)에서도 KIS 오류·ERROR/Traceback 0·pending 0·하트비트 정체/실패 없음. `mcp` 부재로 pykrx·naver_search 연결 경고는 남음(이전 18:31 기동에도 동일, 신규 회귀 아님). 패키지 설치·환경 변경은 하지 않았으며 두 MCP 경로의 정상화로 오인하지 않는다.

## 2026-09-15 — fix: Codex 금일 커밋 리뷰 R1~R8 후속 (PR #58, Claude 리뷰 대기)

기준 `1aba7d7`, `feature/codex-review-fixes-20260915`. 사용자 승인에 따라 병렬 격리 구현(Astra/high: 동기화·A/B, Terra/high: 근거 계약, 주 에이전트: 평가·CF·통합). 최초 구현은 로컬 한정. 후속 사용자 승인으로 PR·main 병합·배포·재시작을 진행하며 **주문·설정·킬스위치는 유지**한다. Claude 독립 최종 리뷰는 아직 미실시이며 배포 승인과 별개다.

- R1 `kr_scheduler`: 장외 300초 수면을 거래일 08:00까지 남은 시간으로 제한. 응답 유실 체결의 동기화 공백을 줄이고 30초/300초 정책 유지.
- R2/R3 `team_policy_ab`, `agents/types·analysts·judgment`: 손절·활성 트레일 갭은 시가 체결. replay 기준은 계획 결정 시각; TTL·감쇠·만료까지 now 전달, naive KST/aware UTC 정합화. 후보일과 다른 계획·미래 보고서/관측은 배제. 미래 관측이 종합 score에 섞인 보고서는 통째로 제외해 항목 필터만으로 점수가 살아남는 누수도 차단. 미상 시각은 null 직렬화. 구형 date-only는 명시적 KST 자정 폴백, no-age 신선 가정 제거. 원본 연구 결과는 재계산하거나 덮어쓰지 않음.
- R4/R5 `stock_validator·dart_checker`: MCP None/isError/파싱·스키마 실패는 미획득·미캐시, 정상 0/중립은 보존. 정상 중립 DART 공시도 fetched=True.
- R6 `FundamentalAnalyst·AnalystReport·judgment`: `validation_pass_bonus`를 독립 보존해 위험 경고 뒤에도 검증 통과 +10을 v2 merit에서 취소. legacy score/주문 임계값 불변; 구버전 필드 None은 기존 추정 폴백.
- R7 `morning_brief_eval`: 유효 전문가 4명 미만 또는 커버리지 미상/무효는 hit=None+사유, 보합 적중률 분모에서 제외.
- R8 `counterfactual_tracker`: 날짜별 불변 심의 원장 우선, 원장 없는 날짜만 최신 판정 파일 호환. 오전 BUY→오후 HOLD 유실 방지, 종목·날짜 1표본 및 deliberation_ids 보존, 재분류 시 가격 성과 보존·체결 대조 재확인·변경만 있어도 저장.
- 테스트: `test_codex_{sync_boundary,evidence_contract,policy_replay,evaluation_sources}.py` 신규 106건, 기존 fixture의 시각·새 원장 경로 격리 보완. 통합 verify **902 passed / 2 xfailed / 기존 pykrx 경고 1**, 문법·비밀패턴 검사 통과, 외부/운영 접근 시도 0. 문서: 기술 문서·CLAUDE.md·MEMORY.md·`docs/reviews/codex-remediation-2026-09-15.md`(최종 검증·Claude 인계). 투자 성능 검증/운영 승격/독립 최종 리뷰 완료를 뜻하지 않음.
- 배포 전 UTC 회귀 보완: `age_minutes_at(now=None)`가 host-local naive 보고서를 9시간 오래된 자료로 읽어 GitHub 검사 19건 실패. `now` 생략 시 naive는 기존 host-local 비교, aware는 실제 현재 순간 비교로 수정하고 명시적 replay의 naive=KST 계약은 유지(Astra/high). 추가 `test_codex_host_clock.py` 14건(UTC RED 5건 확인 후 GREEN), UTC·Asia/Seoul 전체 각각 **916 passed / 2 xfailed**, 운영/외부 접근 0. CI 시간대를 강제로 바꿔 실패를 숨기지 않음.

## 2026-09-15 — feat: 에이전트 팀 근거 정합성 개선 + 조건부 진입계획(EntryPlan) shadow 통합 (T11, F-agent A~E)

계기: 팀이 "BUY 에 합의하는 시스템" 이었다 — 만장일치가 +20·conviction 0.90 으로 확률처럼 쓰이고(A1/A2), Bear 의 ACCEPT(위험 허용)가 매수 찬성과 합쳐지며(B1), 펀더멘털 '검증 통과'·예외가 긍정 근거/approved 로 흡수되고(C1/C2), confidence=0 보고서가 유효 소스 수를 채우고(C4), 거래량 키 불일치로 +15 가 절대 미발동(C5), 시장가 주문이 앞단 상한을 보장하지 않으며(D3/D5), 승인 BUY 가 CF 에서 제외되고(E1) 같은 날 판단이 덮어써졌다(E2). 현 코드(main 3175732) 재확인 결과는 계획서 §1 표.

- **계약**(`src/agents/types.py`, `batch_analyzer.PendingSignal`, `src/execution/entry_plan.py`, `src/agents/team_ledger.py`): `EvidenceItem`(출처·식별자·관측/수집 시각·회계기간·상태·종류·유효기간·dedup_key, T9 DataPoint 재사용), `AnalystReport` 확장(data_status/evidence/positive_basis/risk_clear/observed_at/limitations — 기존 score/confidence/data_as_of 불변), `TeamAssessment`(매수 매력·위험 허용·자료 충분성·진입 조건·합의 수준·근거 품질·success_probability=None+uncalibrated·기권·R1/R2 표·변경 사유), `PendingSignal` 이 EntryPlan 단일 정본, `PlanCheck(allow|wait|reject + 사유 코드)`, append-only 심의 원장(멱등 deliberation_id, 마스킹).
- **A 근거**: 3 분석가가 evidence 를 채우고 '검증 통과' 는 `risk_clear` 만(긍정 근거 아님); `ValidationResult.validated/data_status` 를 하위 검증 실제 획득 여부로 유도(`approved` 불변); 종목 뉴스 dedup(URL/식별자, 종목 경로 한정)·헤드라인 한계 표기; shadow 필드 파싱 예외 격리. **승인된 기존 경로 수정 2건**: `vol_ratio` 소비 키 정정, `evidence_quality` 유효 소스 수에서 confidence=0 제외. 기준선 특성화 `tests/test_t11_evidence_baseline.py`.
- **B 판단**: `judgment.assess`(순수 함수) — evidence 기반 merit(dedup 1회, 만료·오류·conf 0 제외, risk_clear 단독 +10 미가산), Bear ACCEPT 는 `risk_acceptable` 에만, 만장일치는 `consensus_level` 에만, 확률은 항상 미보정, 자료 부족·토론 실패는 기권; R2 변경사유 파싱(`DebateTurn.change_reason`); 재현성 원장 params 정정(reasoning_effort 실제값·seed·temperature·prompt_version). `team.py` 가 shadow 판단을 부착하고 원장에 기록(플래그 `TEAM_ASSESSMENT_V2`, "0" 이면 미계산·미기록). 기존 Trader/PM/conviction 산식 불변(`tests/test_t11_judgment_baseline.py`).
- **C EntryPlan**: `check_entry_plan` 구현(만료·상한 wait·밴드·트리거·setup 필수 입력·급락(severe reject, crash 는 SEPA 만 미러)·무효화·위험/슬롯/한도·비용 반영 손익비 기록); 배치 생성부가 plan 메타를 채우고 변환부가 `Signal.metadata["entry_plan"]` 을 실음(직렬화·이월 왕복 유지); 엔진 Order 생성 직전 **shadow 기록만**(`shadow_plan_check`, 플래그 `ENTRY_PLAN_SHADOW`); 스케줄러가 보유 재평가에 `indicators_as_of`, 팀 후보에 `entry_plan/slot/current_price/quote_as_of/intraday_level` 전달. 주문 유형(시장가) 불변 — `tests/test_t11_money_path_baseline.py`(플래그 on/off × 계획 유무에서 Order 지문 동일).
- **D 원장·화면·CF·평가**: CF 가 체결 증거 없는 승인 BUY 를 `team_buy_unfilled` 로 추적(차단 '적중' 프레이밍과 분리); `/api/team/verdicts` 에 assessment 요약·`execution_state`(candidate/waiting_trigger/plan_rejected/shadow_ready/order_submitted/filled, 뒤 두 단계는 실제 증거 필요)·conviction 라벨 "합의 기반·확률 미보정"; `/engine`·`/office` 카드 '매수(제안)' + shadow 안내; shadow_report/shadow_lab 에 "LLM 프로세스 품질 — P&L 미측정" 라벨(승격 기준 숫자 불변); `scripts/team_policy_ab.py` A/B/C 오프라인 러너(사전 등록 manifest, 만기 청산, 종목-주 클러스터 dedup, 정책 B/C 는 `judgment.assess`; 합성 fixture 로만 검증 → `synthetic_only`).
- **통합 담당**: 팀 후보에 급락 수준 전달, judgment 레거시 폴백을 A 미배선 상태로 한정(evidence 0건 우회 차단), `plan_rejected` 상태 추가.
- **최종 리뷰 후속(blocking 2 + advisory)**: (1) `shadow_plan_check` 행이 `signal_events` 총계·전략별·일별 집계(block_rate 분모)·`/api/signal-events` 기본 조회·SSE 실시간 피드에 섞여 '감점' 으로 오독되던 계측 오염 → 집계·기본 조회는 `event_type IN ('passed','blocked','penalized')` 로 한정, shadow 행은 SSE 미발송(`type=shadow_plan_check` 명시 조회만). (2) `judgment` 의 '검증 통과' +10 취소를 positive_basis 유무와 무관하게 **항상 적용**으로 확정(계약 §2.2 문언, 미결 주석 제거). advisory: 계획으로 읽을 수 없는 입력은 allow 가 아니라 `wait INPUT_MISSING:plan`; 원장 마스킹에서 순수 숫자열 규칙 제거(숫자만인 plan_id 보호, 계좌 8-2 형식·키 기반 마스킹 유지); shadow 검증기에 넘기는 급락 수준은 당일 갱신분만(`intraday_state_as_of` 메타 추가, 기준선 키 `intraday_state` 불변); 죽은 `_quote_at` 제거; `/engine` 카드 `plan_rejected` 라벨; timing 러너 `reports_without_age` 카운터 + 일봉 자정 판정 시각 → PLAN_EXPIRED 한계 명시.
- **상태 구분**: 구현 완료(shadow) / 투자 성능 검증 **미완**(연구용 스냅샷·원장 표본 없음) / 운영 승격 **없음**. 배포·재시작·주문·설정 변경 없음.
- **테스트·리뷰**: 전체 스위트 **775 passed / 2 xfailed**, 테스트 격리 위반 0건. T11 테스트 10파일 215건(계약 6·근거 25+기준선 8·판단 26+기준선 13·EntryPlan 46·돈 경로 기준선 6·원장/평가 25·재현 8·D 독립 인수 14조건 45). 리뷰: 브랜치별 독립 리뷰 A 5라운드·B 3라운드·C 2라운드·D 5라운드 → 통합 2차 → 최종 리뷰 2인(FINAL-2 승인, FINAL-1 blocking 2건 → 본 항목 후속으로 해소, 재검증(opus/xhigh 읽기 전용): blocking 2건 해소·신규 blocking 0·돈 경로 무변경 판정, advisory 6건 중 문서 2건·예외 범위 1건 반영). Codex 교차 리뷰(`scripts/dev/codex_review.sh`)는 bwrap 샌드박스 오류로 **미실행**(승인으로 간주하지 않음, Claude opus/xhigh 독립 리뷰로 대체).

## 2026-09-15 — fix(broker): KIS 원장 8434R 연속조회 종료 판정·잔고 스냅샷 재사용·동기화 세션 게이트 (EGW00215 반복 원인)

계기: 배포 후 ops-check 에서 원장 초당 한도 초과(EGW00215) 경고가 2시간에 200건대로 반복. 4관점 조사(호출자·리미터·기능 영향·이력, 24건 지적 → 적대적 검증 18건 확정)로 원인 확정 — 전부 잔고조회 `TTTC8434R` 이며 호출자는 30초 포트폴리오 동기화 단독.
- **원인 1** (`kis_kr.get_positions`): KIS 는 마지막 페이지에도 `ctx_area_fk100/nk100` 을 채워 보내는데 루프가 키 비움만 종료 조건으로 써서 **보유 1종목 계좌가 8434R 을 페이지 상한 10회까지 호출**(동기화 1틱당 11회). `_api_get` 이 응답 헤더 `tr_cont` 를 `data["_tr_cont"]` 로 실어 D/E(마지막)면 즉시 종료하고, 헤더가 없으면 `get_positions_for_account` 의 동일 ctx 키 가드로 2회에 종료. 체결 조회 `_query_daily_fills`(8001R)에도 같은 종료 판정(주문이 열린 날 원장 포화·체결 인지 지연의 구조적 원인).
- **원인 2** (`get_account_balance`): 2026-09-11 잔고 스냅샷 재사용의 '다음 페이지 있음' 판정이 같은 ctx 키 기반이라 **항상 True → 운영에서 한 번도 발동하지 않음**. 헤더 F/M 로 판정(헤더 없으면 기존 키 기반 유지). 효과: 1틱당 8434R 11회 → 1회.
- **낭비** (`kr_scheduler.run_portfolio_sync`): 세션 게이트 없이 24시간 30초 → 야간·주말 8434R 1,440건/일(일요일에도 거절 315건). **장외 CLOSED(거래일 15:40 이후 NXT 종료 뒤·08:00 이전·휴장일)만 300초**, 전환 직후 1회는 30초 유지. KRSession 이 CLOSED 로 보는 08:50~09:00·15:20~15:40 동시호가 구간은 지정가 이월 체결이 있어 30초를 유지하고, 300초 수면이 09:00 개장을 가로지르지 않는다(리뷰 반영). 장외에서는 `engine.is_trading_hours()` 가 신호 주문을 차단하고 직접 호출 경로(안전자산·미체결 폴백)는 시장가라 브로커가 거부하므로 재정합할 신규 체결이 없다. **채택하지 않은 안**: 장중 pending 유무로 30→180초 연장 — `_pending_orders` 는 POST 성공 응답 뒤에만 등록되므로 응답 유실(체결은 됨) 시나리오에서 정확히 fail-open 하여 미등록 체결이 손절 없이 방치된다.
- 계측: `_api_get` 의 3번째 500 도 EGW00201/00215 분류·리미터 계측·경고 로그를 거친다(이전엔 마지막 시도분이 계측·백오프에서 누락돼 거절 카운트가 실제보다 1/3 적게 집계). **호출자 분기는 불변** — 본문이 파싱되면 그 KIS 오류 본문(rt_cd≠0)을 반환하고 파싱 실패·429/502/503 만 합성 `rt_cd -1`. '포지션 0건' 표현은 `get_positions` 가 rt_cd 실패를 빈 dict 로 돌려주는 기존 계약이며 방어는 동기화의 평가액>0 + 5초 재조회 가드가 담당한다. 매수가능조회(8908R) 실패의 예수금 폴백을 DEBUG→WARNING(그 값이 `portfolio.cash` 에 들어간다).
- 기능 영향(오늘 실측): 3회 소진 4건 → 동기화 스킵 2회, '포지션 0건' 오판 2회(5초 재시도로 복구, 유령 삭제·매수 차단·주문 영향 0). 기각된 가설: 리미터 동시성·acquire 누락·다중 프로세스·백오프 부족(평일 09~15시 거절 잔여분은 KIS 측 요인, 재시도가 흡수).
- 테스트: `tests/test_kis_ledger_pagination_2026_09_15.py` 10건(헤더 D 1회 종료·동일 키 2회 종료·진짜 2페이지 병합·체결 루프 동일·스냅샷 발동/미발동/헤더 없음 폴백·3번째 500 계측·헤더 캡처·동기화 300초 전환 규칙). 문서: runbook 동기화 주기·'해결' 문구 정정, system-overview 주기표.
- **배포**: PR #56 머지 후 18:31 KST `local_deploy.sh 678e132` 성공(verify 796 passed / 2 xfailed) — KIS 연결 18:31:46·엔진 시작 18:31:51, ERROR 0, pending 0, 운영 체크아웃 main 복귀(트리 동일). 재기동 150초 후 ops-check: 재기동 이후 ERROR 0·동기화 경고 0·하트비트 정체/실패 없음·pending 0, **재기동 후 원장 거절(EGW00215) 0건**(재기동 전 같은 날 360건).
- 적대적 리뷰(3관점 15건 → 8건 확정, blocking 0): 동기화 게이트 전제 오류·개장 경계 가로지르기(위 반영), CHANGELOG 과장 문구 정정, 테스트 범위 문구 한정. **후속(별도 PR)**: KR 브로커는 연속조회 요청 헤더 `tr_cont: N` 을 보내지 않아 다중 페이지 계좌(8434R 50건/페이지 초과 보유)의 2페이지 이후를 받은 적이 없다(초기 커밋부터, 현 계좌 ≤9종목이라 미발화) — `_api_get` 에 extra_headers 를 받아 2회차부터 `N` 을 싣고 마지막 페이지가 가득 차면 WARNING. 서버가 커서를 무시 중이면 원장 호출이 늘 수 있어 이 핫픽스와 분리.
- 미채택 advisory(기록): TTTS3007R 원장 셋 추가(해외 미운용), kis_us 공용 리미터 미사용(US 미운용), ledger_busy 예외 누수(10초 타임아웃 방어 존재), 주문 POST 원장 게이트 밖(관측만 제안, 재전송 금지 계약 유지), 로그 문구 2건.

## 2026-09-15 — chore(T11): 재검증 advisory 반영 (테스트·오프라인 러너만, 운영 코드 무변경)

- `tests/test_t11_entry_plan.py`: signal_events 집계의 shadow 행 제외 검사를 소스 문자열 검사에서 **행동 검사**(가짜 pool 로 `get_stats`/`get_recent` 실행, 실행된 모든 SQL 이 event_type 을 실제 판정 3종으로 한정)로 교체 — 미필터 집계 쿼리가 추가되면 잡힌다.
- `scripts/team_policy_ab.py`: `reports_without_age` → `evidence_items_without_age_all_rows` 로 명명 정정(보고서가 아니라 evidence 항목 수, 선정·dedup 이전 입력 전체 기준이라 정책/모드 간 동일한 스냅샷 품질 지표). 사전 등록 manifest 문구 동일 정정.
- 수용(미반영): 원장 마스킹에서 하이픈 없는 10자리 계좌번호가 키 밖 자유 텍스트에 나오면 가려지지 않는 점 — 순수 숫자열 규칙을 되살리면 숫자만인 plan_id·epoch 초가 지워지는 부작용이 더 크고, 원장에 계좌 문자열을 싣는 경로가 없어 수용. 계좌 문자열을 싣는 경로가 생기면 재검토.

## 2026-09-15 — test(T11): 시각 의존 테스트 결정론화 (15:33 배포 verify 실패·자동 롤백 원인)

계기: 15:33 KST 장 마감 후 `local_deploy.sh 04279c6` 의 verify 단계에서 T11 테스트 7건이 실패해 자동 롤백(운영은 `3175732` 유지, 재기동 정상). 테스트가 실제 벽시계를 써서 (a) 배치 실행부 `execute_pending_signals` 가 14:30 이후 SEPA 진입 차단 분기로 빠지고 (b) `_plan()` 만료가 고정 상수(2026-09-15 15:30) 기준이라 엔진 shadow 검증이 15:30 이후 PLAN_EXPIRED 로 갈라졌다. 오전에 작성·검증된 테스트라 배포 창(장 마감 후)에서 처음 드러났다.
- `tests/test_t11_entry_plan.py`: `_freeze_clock` 헬퍼(모듈 `datetime.now()` → NOW 동결)를 `_run_execute`(batch_analyzer)·`_order_env`(engine) 에 적용, 호가 조회 시각·`intraday_state_as_of` 단정을 동결 시계 기준으로 정정. 운영 코드 변경 없음.
- 교훈: 배포 verify 는 배포 창 시각에 돈다 — 시각 게이트(14:30/15:30/장중 여부)를 지나는 경로의 테스트는 반드시 시계를 주입한다.
- **배포**: PR #53 머지 후 15:41 KST `local_deploy.sh 8c27fe8` 성공(verify 779 passed / 2 xfailed) — KIS 연결 15:41:07·엔진 시작 15:41:34, ERROR/Traceback 0, 헬스 정상, pending 0, 운영 체크아웃 main 복귀(트리 동일). 배포 전 `pending_signals.json` 을 `~/.cache/ai_trader/backup_20260915/` 에 백업(구버전 롤백 시 파일 유실 대비). 재기동 150초 후 ops-check: 재기동 이후 ERROR 0·동기화 경고 0·하트비트 정체/실패 없음(harvest_shadow·vol_targeting 은 "재시작 전 완료 복원" 정상)·pending 0.

## 2026-09-15 — fix(T11 배포 전 리뷰): CF 체결 증거 폴백을 실제 거래저널 경로로 정정

계기: PR #51 머지 후 운영 배포 전 5관점 리뷰(부팅·돈 경로·저장소·대시보드·스케줄러 + 적대적 검증)에서 3개 관점이 동일 결함을 지적 — `counterfactual_tracker` 의 콜백 미주입 폴백이 아무도 쓰지 않는 `~/.cache/ai_trader/trade_journal_kr.json` 을 읽어 항상 '판정 불가'였고, 그것을 미체결로 해석해 승인 BUY 전건이 `team_buy_unfilled` 로 등록될 수 있었다(운영 배선은 콜백 없이 생성 — `get_counterfactual_tracker()`).
- `src/analytics/counterfactual_tracker.py`: 폴백 증거원을 실제 저널 규칙 `<TRADE_JOURNAL_DIR|~/.cache/ai_trader/journal>/trades_YYYYMMDD.json`(`trades[].entry_time`)으로 교체. `_has_fill_evidence` 가 True/False/None(판정 불가) 3값 — 저널 디렉터리 부재·손상은 None 이며 이때 `team_buy_unfilled` 등록을 **보류**하고 WARNING + 요약 경고("판정 불가 … 보류 중")를 남긴다(미체결로 오라벨하지 않음). 날짜 파일 없음은 '그날 진입 없음'(=미체결 등록).
- 테스트: `tests/test_t11_ledger_eval.py` 폴백 3건(실제 저널 날짜 파일에서 체결 발견→제외 / 디렉터리만 있고 파일 없음→미체결 등록 / 디렉터리 없음→보류+경고) 추가, 기존 격리 monkeypatch 대상 `_TRADE_JOURNAL_PATH`→`_TRADE_JOURNAL_DIR`(빈 tmp 디렉터리) 교체(인수 조건·재현 테스트 판정 불변).
- 같은 리뷰의 나머지 확정 advisory(코드 변경 없음): ① 분석가 수정 2건(`vol_ratio` 키·confidence=0 유효 소스 제외)은 shadow 플래그 밖의 기존 stance 산식 변경이며 사이징 연결은 운영 `.env` `TEAM_CONVICTION=0`(배포 전 .env·프로세스 환경 모두 확인) + 위험 모드 0.7% 최종 클램프 + 현금 고갈로 3중 차단 ② 보유 재평가에 `indicators_as_of` 가 실제 배선돼 technical 보고서가 45분 TTL 로 만료(지표 캐시는 `invalidate_cache` 호출자 0건이라 결정론적 만료) → 보유 심의가 '근거 부족→HOLD/기권' 으로 기울 수 있음 — 의도된 신선도 세탁 금지이며 주문 무관, 배포 후 기권 비율 관측 항목으로 추적 ③ 3175732 로 수동 롤백 시 새 필드가 기록된 `pending_signals.json` 은 구 `from_dict` 가 파일 단위로 버림(자동 롤백 창에서는 저장 이전이라 무관, 09:01 배치 이후 수동 롤백 시 당일 대기 시그널 소실 가능 — 롤백 전 파일 백업).

## 2026-09-15 — policy: T10 정책값 3건 승인 반영 + 야간선물 세션 공휴일 캘린더 연동·종료 06:00 정정

사용자 승인(2026-09-15): ① KRX 야간선물 세션 as_of 규칙 ② `ExpertOpinion.from_dict` 기본 `unknown`(T9 이전 저장 레코드 집계 제외) ③ 모닝브리프 테마→업종 평가 매핑 2건(AI/반도체→전기전자, 바이오→의약품). ②③ 은 코드 변경 없음(승인 표기만).
- `src/utils/data_freshness.py` `kr_night_futures_as_of`: 세션 존재를 **개시일 기준 KRX 거래일**로 판정(`src.utils.session.is_kr_market_holiday` 연동 — 주말+공휴일, 동적 조회 우선·내장 폴백). 거래일 저녁이면 익일이 공휴일이어도 개장(연휴 전날), 공휴일 당일 저녁은 휴장. 직전 세션 역산·다음 개장 계산도 같은 캘린더를 쓴다. 세션 종료 시각을 05:00→**06:00** 으로 정정(KRX 파생상품시장 야간거래 안내·FAQ 2025-04-28: 거래시간 18:00~익일 06:00, 호가 17:50~) — 사실 정정이며 승인된 규칙 구조는 그대로.
- 의미 변경: 공휴일 전날·당일·연휴 중 조회의 as_of/유효기간이 달력대로 계산된다(예: 추석 09-24 20:00 조회 → as_of 09-24 06:00, 09-28 18:00 까지 유효). 05:00~06:00 구간은 이제 세션 중(실시간)으로 본다.
- 테스트: `tests/test_t10_data_validity.py` 공휴일 사례(추석 전날·당일·연휴 중·한글날·월요일 새벽·05:30/06:30 경계) 추가, 05:00 기대값 3건을 06:00 으로 정정(근거 docstring). 전체 553 passed / 2 xfailed / 격리 0.
- 문서: `docs/agents/expert-system.md` 세션 규칙 절, 계획서 T10 정책 항목 승인 표기. 운영 미배포(별도 승인).

## 2026-09-15 — fix: T9 후속 교차 리뷰 수정 (계획서 T10, F13~F22)

계기: T9(PR #42~#46, main `dcec010`) 이후 교차 리뷰가 "각 단계는 고쳤으나 단계 사이 연결이 끊긴" 결함 10건을 지적(기준 SHA `dcec010`). D(독립 재현)로 실제 코드 경로를 먼저 확인한 뒤 A(레짐 경로)·B(자료 유효성)·C(발송·평가) 세 갈래로 병렬 수정, 통합 브랜치에서 재발견된 잔여 결함 2건을 추가 조치.

- **F13** (`kr_scheduler.py` `_run_llm_regime_classifier`): 정오 재분류가 마지막 봉이 오늘이면 재계산을 건너뛰던 것을 `_today_bar_action`/`_prev_trading_day`로 분기 — 당일 봉이면 **교체**, 직전 거래일이면 **추가**, 날짜 미상·중간 결측이면 최신으로 위장하지 않고 사유 기록. 현재 지수 as_of(`kr_as_of`)와 봉 기반 지표 as_of(`kospi_bars_as_of`)를 분리.
- **F14** (`market_regime.py`/`kr_scheduler.py`): 급락 캡 판단이 감지기의 이전 당일 상태만 보고 이번 조회 실측(`kospi_today_pct`)을 반영하지 않던 것을 공통 순수 함수 `classify_intraday_level`/`max_intraday_level`로 통일해 두 값(및 어댑터 당일 관측, 통합 커밋에서 추가)을 병합. as_of 역순 값은 거부.
- **F15** (`batch_analyzer.py`/`engine.py`): `monitor_positions`가 캐시 원본 LLM 레짐을 ExitManager에 직접 재적용하던 블록을 제거 — 30분 sync(`kr_scheduler._apply_regime_to_exit_manager`) 단일 경로로 일원화. `engine.RiskManager._resolve_market_regime`(G2)는 2분 주기 복사본이 아니라 어댑터의 유효 레짐(`effective_regime`)을 우선한다.
- **F16** (`types.py`/`orchestrator.py`/전문가 6종): `macro_economist`/`us_market_expert`/`kr_economy_expert`/`global_micro_expert`/`weekend_signal_expert`/`kr_market_expert`가 score에 실제 기여하는 입력 기준으로 `data_status`(ok/partial/insufficient)를 판정. `ExpertOpinion.from_dict`는 이 필드가 없는 구 레코드를 "ok"가 아니라 "unknown"으로 남겨 orchestrator 집계 allowlist(ok/partial만 허용)가 자연히 제외.
- **F17** (`data_freshness.py`/`weekend_signal_expert.py`/`kr_market_expert.py`): 야간선물 신호가 숫자 존재만으로 유효 처리되던 것을 `kr_night_futures_as_of(now, session)`(KRX 야간세션 18:00~익일05:00 KST, 요일 가드, 세션 종료 후 as_of=05:00, 유효기간=다음 개장 전, 주말 확장)로 세션·as_of 확인 시에만 집계하도록 변경. NKD 프록시 폴백 경로는 as_of 개념이 없어 기존처럼 값 존재만으로 유효 취급(잔여).
- **F18** (`us_market_data.py`): Yahoo v7/v8 응답에서 VIX 등 지수 값이 없어도 0으로 채우던 것을 `None` + `missing: true` + 사유로 보존(`indices_normalized`, `missing_fields`). 부분 결측 심볼은 quotes에서 제외.
- **F19** (`daily_report.py`/`kr_scheduler.py`): 07:00 생성본에는 `expert_consensus`가 없고 07:30 발송문에만 붙어 저녁 평가가 "미기록"이던 것을 `record_morning_brief_dispatch(kr_date, sent_text, expert_consensus, status, ...)`로 07:30 morning 슬롯 발송 직후 날짜별 아카이브(`morning_brief/<kr_date>.json`)에 기록. `evaluate_morning_brief`는 발송 스냅샷을 우선 읽는다.
- **F20** (`daily_report.py`): 주장 키(AI/반도체·바이오)와 실측 업종명(전기전자·의약품)이 달라 항상 매칭에 실패하던 것을 `BRIEF_THEME_EVAL_TARGETS`(AI/반도체→전기전자, 바이오→의약품만 근거 명시)로 생성 시점에 평가 대상을 고정. `claims["sectors"]`는 테마명 문자열이 아니라 `{theme, eval_targets, agg, supported, reason}` 딕셔너리 목록으로 스키마 변경. 매핑에 없는 테마는 "평가 대상 미합의"로 미평가.
- **F21** (`daily_report.py`): 07:00 고정 문구(`market_msg`, 정상/차트동반/폴백 3경로 공용)가 미국 지수 평균만으로 "한국 관련 테마주 갭업 가능성" 같은 한국 개장 방향을 단정하던 것을 `brief_scope(kr_inputs)`(build_morning_brief의 LLM 스코프 판정과 동일 함수) 기준으로 분리 — 국내 자료 없으면 "미국 세션 마감 요약" 사실만 발송, 한국 판단은 보류 문구.
- **F22** (`daily_report.py`/`morning_brief_eval.py`): 최신 캐시 하나를 매번 덮어써 평가 원장에 원문 참조가 없던 것을 날짜별 아카이브(`generated[]`: raw_text/body_full/제거문장/입력/모델/주장, `dispatch[]`: attempt별 status(sent/failed)·brief_ref)로 원자적 쓰기 보존. 같은 날 재기록 시 생성 원본은 덮어쓰지 않음.
- **통합 브랜치 수정 2건** (마지막 커밋 `a6d81d0`): (1) F14 잔여 — `_apply_regime_to_exit_manager`가 파일 input_meta·감지기만 병합하고 분류기가 어댑터에 넣은 이번 조회 급락 관측(`_adapter_intraday_snapshot()`)은 읽지 않아, input_meta 없는 캐시+감지기 normal이면 trending_bull이 ExitManager에 그대로 적용되던 잔여 결함 → 분류기·30분 sync 양쪽의 `max_intraday_level` 병합에 어댑터 당일 관측 추가(완화 방향 덮어쓰기 없음, 임계값 불변). (2) F19 통합 결함 — `record_morning_brief_dispatch`는 import 시점 상수(`MORNING_BRIEF_ARCHIVE_DIR`)를, save/evaluate는 `path.parent` 유도 경로를 각각 써서 아카이브 경로 규칙이 둘로 갈려 발송 기록이 유실 → `_brief_archive_path` 기본값을 `MORNING_BRIEF_PATH.parent/morning_brief`(호출 시점 전역)로 단일화. 그 외 advisory: 발송 기록은 07:30 morning 슬롯만(`record_dispatch`), `classify_intraday_level` 비숫자/NaN 가드, `set_intraday_risk` as_of 없는 첫 관측 경고 로그, 아카이브 원자적 쓰기+손상본 보존, `daily_report._today()` 시계 훅, v8 nested `prev_close` 0/음수 가드, F16 계획서 산술 오기(+10→+12) 정정. `tests/conftest.py`: yfinance가 curl_cffi(C 레벨 curl이라 socket 패치 우회)로 네트워크 가드를 우회하던 사각지대(D 재현 중 발견)를 차단.
- **통합 최종 리뷰 반영** (INT-1 돈 경로 승인·INT-2 자료→평가 blocking 1건): 지수 4종이 전부 결측(개별 종목만 응답)이면 `avg_pct=0` 이 "미국 지수 평균 +0.00% 보합권 마감" 을 세 발송 경로로 내보내던 0 포장 제거(`⚠️ 지수 시세 미수집 — 마감 방향 판단 불가`, `get_overnight_signal` summary·`indices_missing`), 5분 급락 루프가 등락률 결측(NaN)이면 감지기 이전 상태를 어댑터에 now 로 재각인하지 않음, 07:30 발송 기록 `valid_n` 을 `data_status_summary` 커버리지 기준으로, 아카이브 경로 상수(`MORNING_BRIEF_ARCHIVE_DIR`) 이중 출처 제거. D 통합 E2E `tests/test_t10_e2e_flow.py` 8건(07:00→07:30→12:00→20:30 고정 시계·메모리 공급자, 전일 상태·역순 도착·조회 실패·발송 실패·부분 응답·재시작·curl_cffi 차단).
- **배포 1차 시도 롤백(03:03 KST) → conftest 수정**: 운영 체크아웃에서 `verify.sh` 가 돌 때 pytest 의 rootdir 스캔이 `<prod>/.env/pyvenv.cfg`·`logs/` 를 stat 하는데 격리 가드가 운영 `.env`/logs/results 의 메타데이터 접근까지 차단해 수집이 실패 → `local_deploy.sh` 자동 롤백(de111b7, 서비스 active 유지). 운영 루트 항목은 내용 읽기(open)·변경만 차단하고 stat/scandir 은 허용하도록 정정(`BLOCKED_CONTENT_PREFIXES`), 워크트리에 `.env`/`logs` 를 만들어 `QWQ_PROD_ROOT` 로 재현·검증.
- **테스트**: 전체 스위트 **552 passed / 2 xfailed**, 테스트 격리(`tests/conftest.py`, socket+curl_cffi+운영 상태 파일 차단) 위반 0건. D 독립 재현(`tests/test_t10_repro_{a,b,c}.py`, 기준 SHA `a59e29f`) 14건 통과. Codex 교차 리뷰는 bwrap 샌드박스 오류로 **미실행**(Claude opus/xhigh 독립 리뷰로 대체).
- **실경로 의미 변경**: 급락 캡이 감지기 상태뿐 아니라 이번 조회 실측·어댑터 당일 관측에도 걸림(같은 임계값, 새 차단 아님) / `monitor_positions`의 레짐 재적용 제거 → 30분 sync 단일 경로 / G2가 2분 복사본 대신 어댑터 유효 레짐 우선 / 6명 전문가 `data_status` 판정으로 partial 확신 상한(0.7) 발동 범위 확대, `from_dict` unknown 레코드는 집계에서 제외 / 야간선물은 세션 as_of 확인 시에만 집계(낮 시간 호출·yfinance 프록시 경로는 여전히 다른 취급) / Yahoo 지수 결측이 0이 아니라 None으로 보존 / 07:00 고정 문구의 한국 방향 단정 제거 / `claims.sectors` 스키마 변경(문자열 목록 → 딕셔너리 목록) / 모닝브리프 날짜별 아카이브 신설.
- **정책 결정이 필요한 항목**: 야간선물 세션 규칙(공휴일 미반영, 정책값)·`from_dict` unknown 기본값 채택·테마-업종 매핑 2건(AI/반도체→전기전자, 바이오→의약품)은 근거가 코드 주석에 남아 있으나 사용자 승인 대상.
- **잔여**: yfinance 프록시 폴백(NKD)은 세션 신선도 미적용 / `kr_inputs`(국내 as_of 자료)는 여전히 브리프 프롬프트에 미전달 / canary 원장의 `evaluated=False`는 재시도 없이 영구 고정 / 업종명은 완전일치만 지원(매핑 미등록 테마는 평가 제외).
- 예측 품질(적중률) 개선이 입증됐다는 근거는 없음 — 이번 변경은 연결 경로의 정직성(결측을 0/ok로 위장하지 않음)을 다룬다.
- **배포**: PR #47 머지(main `8c8a6bf`) → 1차 배포 롤백 → PR #48 핫픽스 머지(main `3f6b1bf`) → **2026-09-15 03:08 KST `local_deploy.sh 3f6b1bf` 성공·재기동 검증**(KIS 연결 03:08:57, 엔진 시작 03:09:24, 헬스 통과, ERROR 는 구 프로세스 종료 잡음 1건). 운영 서버는 이제 F1~F22 전부 포함한 `3f6b1bf`. 상세: `docs/reviews/remediation-2026-09-14.md` §11.8, 계획서 T10 절.

## 2026-09-14 — docs: T9 결과 반영 (보고서 §10·CLAUDE.md·계획서 체크)

`docs/reviews/remediation-2026-09-14.md` §10(F9~F12 재현·수정 PR #43~#45·검증 main a5de546 456 passed·실경로 의미 변경·잔여·운영 미배포), CLAUDE.md 리뷰 절 T9 줄, 계획서 T9 요청 1~5 체크. 코드 변경 없음.

## 2026-09-14 — fix: 장중 레짐 입력 신선도·결측 정직성 + B·C 인터페이스 배선 (계획서 T9 A, F9·F10)

계기: 09-14 12:00 장중 레짐 재분류가 08:20 스크리너 메모리(KOSPI 5일 +3.3%/20일 +1.4%)를 재사용해 당일 -3.34% 급락(09:05 crash) 중 `trending_bull` 0.85; LLM 입력이 `SP500/SOX/VIX` 키를 찾지만 공급자는 `S&P500/반도체(SOX)`·VIX 없음 → 0 으로 전달.
- `src/schedulers/kr_scheduler.py`(`_run_llm_regime_classifier` 입력 경로): 12:00 실행은 분류 전 `fetch_index_price` 로 KOSPI/KOSDAQ 당일 등락을 재조회하고 스크리너 종가열에 덧붙여 5/20일 재계산(마지막 봉이 오늘이거나 날짜 미상(KIS 폴백)이면 덧붙이지 않음 — 이중 계상 방지). 조회 실패 시 스크리너 **로드 시각** + "장중 갱신 실패" 표기.
  `_pct_change` 는 표본 부족·기준가 0 을 None 으로(get_kospi_change 의 0.0 불사용) → 빈 캐시는 `missing_fields` `KOSPI_c5/c20`·`스크리너 캐시 없음`. 급락 감지 상태는 `batch_analyzer._intraday_updated_at` 당일 게이트(`_intraday_crash_snapshot`, as_of=갱신 시각; 전일 상태는 결측)로 프롬프트에 포함, crash/severe 면 LLM `trending_bull` 을 적용하지 않음 — `market_regime.cap_regime_by_intraday_risk` 단일 출처(스케줄러 캡 표 삭제), `_resolve_regime_conflict(kospi, llm, crash_level)` 도 동일. 모든 입력에 as_of·source, 결측은 '결측'(0 금지), `llm_regime_today.json` 에 `input_meta`(us/kr as_of·source·kospi_c5/c20·kospi_today_pct·intraday_crash_level·missing_fields)·`regime_capped`·`confidence_raw`(임계값 불변).
- F10: `_index_field(indices, *aliases, fields)` 별칭 조회(없으면 None) + C 의 `overnight["indices_normalized"]` 우선 소비(VIX 는 price, missing 가드), `us_as_of` 를 마감 시각/조회 시각으로 구분 표기.
- 배선: 5분 급락 루프 → `bot.engine._regime_adapter.set_intraday_risk(level, pct, as_of)`(**운영에서 유효 레짐 캡이 처음 활성화** — crash/severe 에서 bull→sideways 강등 전용, 어댑터 `effective_regime` 도 as_of 당일 게이트·시계 주입 `_now`); 07:30 전문가 브리핑에 `build_expert_conflict_note(tone|text, {"score": agg})` 문구(브리프가 이미 붙였으면 중복 방지)·`data_status_summary()`("자료 부족 N명", 커버리지 부족 시 "체제 점수 무보정"); 20:30 진화 잡에 `evaluate_morning_brief(date)` 훅(`asyncio.wait_for` 120초, 하트비트 note, 날짜당 1회). KOFR 안전자산 루프도 당일 게이트 스냅샷 사용.
- 테스트 `tests/test_regime_llm_inputs.py` 27건(수정 전 15건 실패 확인) + regime 1건. runbook "장중 레짐 입력 as_of·결측 확인", system-overview 레짐 입력 흐름, monitoring-checkpoints 항목.
- 의미 불변: 주문·청산·급락 임계값(update_intraday_state 분기)·REGIME_EXIT_PARAMS·게이트 코드 무변경. 12:00 에 KIS 지수 TR 2건 추가(원장 TR 아님). 잔여: `kr_inputs` 미전달(야간선물 시장 시각 없음), swing_screener KIS 폴백은 마지막 봉 날짜 미기록, `_morning_brief_eval_date` 는 타임아웃에도 소진(1일 1회). 운영 미배포.

## 2026-09-14 — feat: 레짐 판단 시간범위 분리·모닝브리프 주장 범위 제한·장전 전망 사후 평가 (계획서 T9 요청 2·3·5, F11)

계기: 09-14 07:01 모닝브리프가 미국 마감 자료만으로 "반도체 중심 상승 갭 출발 가능성 높음" 을 단정(실제 -3.14% 출발), 같은 메시지의 전문가 종합 +2 중립과 충돌 미검토.
- `src/core/market_regime.py`: `RegimeHorizons`(open_expectation·as_of, intraday_risk·as_of·change_pct) + `set_intraday_risk(level, change_pct, as_of)`, `set_open_expectation`(09:30·익일 만료), 순수 함수 `cap_regime_by_intraday_risk`.
  유효 레짐 `effective_regime` — intraday_risk 가 crash/severe 이면 bull→sideways(LLM 어휘 trending_bull→neutral)만 강등, 나머지 원본 유지(새 차단 아님). `regime/params/get_params` 가 유효 레짐을 읽고 기존 호출부 수정 불필요.
  mid_trend 는 실시간 `update_regime` 결과 단일 출처(리뷰 blocking: 오버라이드 세터가 VIX·전문가·LLM 강등 결과를 영구히 가리던 것 제거), `get_summary().horizons` 는 결측을 None+사유로. `llm_morning_diagnosis` 는 결측 지수를 "+0.0%" 대신 "미수집". REGIME_EXIT_PARAMS·apply_regime_params 불변. **호출자(A 배선) 전까지 운영 동작 동일.**
- `src/analytics/daily_report.py`: `build_morning_brief(...)` — 입력 목록(kind/as_of/source/valid)을 기록하고 as_of 있는 국내 자료가 없으면 `scope=us_close_only`·제목 "미국시장 마감 요약"·프롬프트가 한국장 개장 방향/갭/대응 전략을 금지, 응답 후 `sanitize_brief_claims` 가 KR 주어(코스피/KOSPI/국내/오늘 장 등)+개장 단정 문장을 제거·"국내 자료 없음 — 개장 방향 판단 불가." 로 대체(미국 근거가 섞여도 제거, 소수점·`.<b>` 태그 경계 보존).
  `with_kr_inputs` 프롬프트는 관찰 포인트마다 반대 근거 요구. `build_expert_conflict_note(tone_or_text, {"score"|"bias"})` 가 브리프 톤과 전문가 종합판단 상충 시 문구 반환. 캐시 `llm_morning_brief.json` 에 `kr_date/scope/inputs/claims/removed_claims/tone/expert_consensus/expert_conflict/model` 고정 저장(07:30 브리핑이 읽는 `text/generated_at` 불변). `extract_brief_claims` 는 KR 주어 문장만 읽음(미국 마감 서술을 KOSPI 주장으로 기록하지 않음), 09-14 실문장 "상승 갭 출발" 패턴 포함.
- `src/analytics/morning_brief_eval.py`(신규): `evaluate(brief, actual)` — 개장 방향·종가 방향·전문가 종합 방향(±5 밴드)·언급 업종 상대성과 4축, 주장/실측 없으면 hit=None+사유(0 대체 없음), 브리프 kr_date≠평가일이면 evaluated=False. `append_ledger`(JSONL `morning_brief_eval.jsonl`)·`summarize(last_n)`(적중률·표본 수, "하루 결과로 규칙을 바꾸지 않는다")·`summary_line`. `DailyReportGenerator.evaluate_morning_brief(date)` 가 브리프 캐시 + KOSPI/KOSDAQ 시가·종가·업종 수익률로 평가·기록(지수 조회 실패 시 evaluated=False).
- 테스트 65건(`tests/test_market_regime_horizons.py`, `tests/test_morning_brief.py`). 문서: system-overview §10.1/§10.2, monitoring-checkpoints(20건 누적 전 규칙 변경 금지).
- A 배선은 같은 날 후속 항목(장중 레짐 입력 신선도, T9 A)에서 반영: `adapter.set_intraday_risk` 주입, 저녁 `evaluate_morning_brief` 훅, 07:30 결합부 `build_expert_conflict_note`·`data_status_summary` 부착. `kr_inputs` 전달은 미배선(야간선물은 시장 시각이 없어 as_of 없음 → 운영 scope 는 여전히 us_close_only). brief_tone·claims 는 패턴 휴리스틱(없는 주장을 만들지 않는 방향, claims=None 비율로 확장 판단). `update_regime` 의 결측 0 채움(기존 코드)은 별도. 배포 없음.

## 2026-09-14 — fix: 자료 신선도·전문가 결측 상태·수동 거시 만료·VIX 수집 (계획서 T9 요청 4, F12)

계기: 09-14 KR시장 전문가는 수급·공매도 원자료가 전부 비어 있어도 점수 0 중립·기본 confidence 0.4 로 보고됐고, 야간선물 +0.97% 가 아침~장후 반복돼도 관측 시각을 알 수 없었으며, 거시 수동 오버라이드에 5/29 설정이 만료 없이 남아 있었다.
- `src/utils/data_freshness.py`(신규): `DataPoint(value, as_of, source, session, ttl_seconds)`·`is_fresh`·`freshness_label`·`missing` — "조회 성공" 과 "현재 판단에 유효" 를 구분하는 단일 출처. 상수 `CONFIDENCE_CAP_INSUFFICIENT=0.2`, `CONFIDENCE_CAP_PARTIAL=0.7`(bear_consensus 임계와 동일 — 부분 자료로도 방어 합의는 가능, 양방향 완화), `DEFAULT_OVERRIDE_TTL_DAYS=14`.
- 전문가: `ExpertOpinion.data_status`(ok/partial/insufficient)·`missing_inputs`(to_dict/from_dict 하위 호환), confidence 상한은 `ExpertAgent._build_opinion` 한 곳에서 강제. KR시장 전문가는 수급+공매도 모두 결측 → insufficient, 하나만 → partial(findings 에 경고).
  orchestrator: `aggregate_regime_score`·`aggregate_bias` 모두 insufficient 제외(재리뷰 회귀: 전부 제외돼 동표가 되면 dict 첫 키 BULL 로 떨어지던 것 → NEUTRAL 고정), `MIN_VALID_EXPERTS=4` 커버리지 게이트(미만이면 0 무보정 + INFO 로그), `data_status_summary()`("자료 부족 N명", valid_n, insufficient_coverage).
  **실경로 의미 변경**: `apply_expert_adjustment`(2분 주기, shadow 비게이트)의 score 경로가 유효 시장체제 전문가 <4명이면 무발화(bear_consensus 만 동작). 주문·청산·급락 방어·게이트 코드 무변경.
- `macro_economist` 수동 오버라이드: `{value, valid_until}` 스키마(날짜만이면 그날 23:59:59 까지 포함), 구형 flat 항목은 파일 mtime+14일로 만료, 만료 시 경고 로그 후 제외(일정 내용의 과거 여부는 미검사 — 문서 정정). 실제 `~/.cache` 파일은 읽기만.
- 공급자: `us_market_data` `US_INDEX_KEYS` 상수·`^VIX` 수집·`get_overnight_signal()['indices_normalized']`(SP500/NASDAQ/DOW/SOX/VIX 고정 키, 결측 `missing:true+price:None`, `fetched_at` 조회 시각·`as_of` 실제 체결 시각(Yahoo regularMarketTime, 없으면 None+note)); 기존 `indices`(표시명) 스키마는 불변. `kis_market_data.get_night_futures_quote()`에 `fetched_at`·`as_of`(KIS 응답에 체결시각 없어 None+사유)·`value_changed_at`·`value_unchanged_minutes` — 고착 여부를 단정하지 않고 판단 자료만 제공.
- 테스트 33건(`tests/test_data_freshness.py`, `tests/test_expert_missing_inputs.py`), `docs/agents/expert-system.md` 신선도·결측 절.
- 잔여: `data_status_summary` 07:30 브리핑 노출과 `indices_normalized` 소비는 같은 날 T9 A 항목에서 반영(팀 컨텍스트 노출은 미반영); macro/us_market/kr_economy/global_micro/weekend 전문가의 data_status 미설정; v8 spark 폴백의 시장 시각 미매핑. 배포 없음.

## 2026-09-14 — docs: 리뷰 후속 수정·재검증 결과 보고 (`docs/reviews/remediation-2026-09-14.md`)

계획서 §4 형식으로 정리: F1~F8 별 재현 관측·수정 PR/SHA·먼저 실패한 테스트·수정 후·미해결, main `8f5580a` verify 334 passed/2 xfailed, 유효 설정 hash `91a816502f3f`(운영 설정값 변경 없음),
6셀 재검증 요약과 **승격 보류** 판정(대조군 동일 통과·parity 2건), 한계, 운영 변경 없음(운영 서버는 de111b7 — F1·F3·F5 수정 미배포), canary 미시작, 잔여 advisory, 사용자 결정이 필요한 다음 단계 3건.

## 2026-09-14 — feat: 체결 경로 entry_risk 배선 — 초기 위험 확정·원장 병합·부분체결 누적 (계획서 T3 A)

`src/schedulers/kr_scheduler.py`(+ `trade_journal.py`/`trade_storage.py` 의 `update_market_context`, `scripts/export_risk_ledger.py` 매수 leg 보정). 테스트 `tests/test_entry_risk_wiring.py` 15건.
- BUY 체결 → `register_position` 성공 직후 실제 등록 SL(`ExitManager.resolve_stop(dynamic=None, fixed=exit_params.stop_loss_pct, apply_crash_cap=False)`)로 `confirm_initial_risk` → `set_initial_risk`(최초 1회) → `merge_confirmed_risk` 를
  `market_context.entry_risk` 에 병합해 `record_entry`. 스냅샷 없으면 키를 만들지 않음(legacy-unmeasured).
- 부분체결: 주문 단위 lot(`_entry_fill_lots`)에 누적, `check_fills` 직후 미체결 목록에서 사라지면 완결로 보고 1회 확정. 다중 부분체결로 `record_entry` 가 앞선 경우 `update_market_context`(JSON + JSONB UPDATE 큐, 기존 kwargs 시그니처 불변)로 갱신.
  완결 판정 불가·조회 실패는 확정 보류(과소 분모 금지). 주문 종료(취소·일자 전환)로 lot 을 버릴 땐 등록된 종목이면 누적 체결로 확정, 불가면 `[위험계측] … 주문 종료 — 초기 위험 미확정` 경고.
- `_pending_signal_cache` 는 스케줄러가 pop 하지 않고 FillEvent emit 전 복사본을 lot 에 보관(엔진 `on_fill` 의 pop 과 경합 회피). 등록 재시도(`_pending_exit_registrations`) 성공 시 재확정(멱등).
- 계획 SL ≠ 실제 SL 이면 `stop_pct` 는 보존하고 `actual_stop_pct` 에 실제값 → canary `stop_pct_mismatch` 발화(무음 통과 금지).
- 리뷰 반영: 같은 종목 2차 BUY 주문 lot 이 기존 거래의 `entry_risk.initial_risk_amount` 를 덮어쓰던 blocking → `em_confirmed`(set_initial_risk 반환) + `get_trade` 기존값 이중 가드.
  exporter 는 스냅샷 `filled_quantity`/`entry_cost` 로 매수 leg 를 보정(다중 부분체결 canary technical passed). 계측 호출은 try/except 로 격리(계측 예외가 체결·등록·저널·WS 구독을 끊지 않음, 테스트).
- 한계(문서화): 완결 판정이 브로커 인메모리 `_pending_orders` 의존 — 재시작 직후 체결분은 canary `initial_risk_mismatch` 로 사후 확인; 취소 직전 ≤2초 증분 체결은 lot 에 없을 수 있음(무음, 종전보다 나쁘지 않음);
  같은 배치에서 취소+2차 매수가 겹치는 극단 순서 경합(엔진이 보유 종목 BUY 를 차단해 도달성 극히 낮음). 운영 원장의 entry_risk 는 배포 + 매수 재개 후에만 채워짐. canary 미시작, 배포 없음.

## 2026-09-14 — research: 위험 사이징 재검증 (계획서 T7) — 6셀 오프라인 재실행, 승격 보류

통합 SHA 441bfd3 에서 `scripts/ab_exit_policy.py --offline --end-date 2026-09-11 --entry-stop-mode live_policy --slot-policy live_weighted` (유효 설정 builder, 예산 캡 40%).
- 데이터: OHLCV 기존 캐시 60종목(다운로드 0, 구간 포함 캐시를 잘라 재사용·manifest 기록), 레짐은 KOSPI 지수(FDR KS11)만 1회 온라인 생성(개별 종목 금지) — provenance 문서화. KODEX200 캐시 없음 → 초과수익 null(KOSPI 지수 참고치만).
- 결과(`docs/research/risk-sizing-revalidation-2026-09.md`, `results/ab_exit_policy_review_v2/`): 6m nominal -7.45% / risk -1.38% / 대조군14 -1.87%, 12m +4.20% / +11.62% / +6.68%. 기술 필수(point-in-time·게이트·경계값·저장 원장 재계산 6/6) 통과,
  parity xfail 2건 잔존. 운영 게이트 4조건은 risk 양 윈도우 충족 — **그러나 사전 등록 대조군(고정 14%)도 동일 통과**, live_policy 에서 SEPA SL 5% 단일값이라 risk = 고정 14% 명목(상한 18% 미발동) → **승격 보류**.
  검증된 것은 노출 축소 효과(노출·회전·비용·MDD 개선). 전 셀 KOSPI 대비 -26~-96pp, 상위 3건 제외 순손익 전 셀 음수. 결과 후 기준·셀·윈도우 변경 없음(윈도우 시작 1~2일 편차는 러너 산식, 고지).
- 독립 리뷰: raw 파일 재계산 6/6 일치·원본 JSON 무변경·캐시 hash 62/62 일치 → approve. 반영: 판정 표제 "승격 후보"→"조건 충족(승격 보류)", 진입 비중 윈도우 명시, 평균노출 정의, provenance 수동 기록 명시, 대조군 최소금액 결함(parity 항목), 재현 경로.
- 잔여: risk 고유 효과 분리(전략별 SL 이 다른 gap/VCP 그리드 또는 atr_dynamic 연구 축), gap/VCP 백테스터, KODEX200 벤치마크 캐시, `--start-date`/`--regime-online-once` 옵션, T7-D 16셀. canary 미시작. 배포 없음.

## 2026-09-14 — fix: 운영 게이트 기준군을 유효 설정으로·실거래 parity·A/B 러너 옵션 (계획서 T6, F7)

F7(D 재현): BacktestGate baseline 이 기본 BacktestConfig(nominal, TP1 5/0.30, stop 3.5/6, allocation sepa .6/rsi2 .1/core .3)라 `risk.*` 변경이 포지션 금액을 못 바꾸고 무조건 기각, WF 미평가도 승인.
- `src/utils/config.load_effective_config()/effective_config_hash()`(비밀 제외, .env 미로드) + `scripts/backtest_strategies.build_backtest_config_from_effective()` 공용 builder — 게이트·A/B 러너 공용.
  baseline = 유효 설정 deepcopy, candidate = 요청 필드만(0.7→0.8 이 139→159주, 상한 18→10 이 180→100주).
- `GateResult.unsupported`(구조적 미지원: 모사 불가 전략 gap/vcp 등·PARAM_MAP 밖 필드·미지원 유효 설정·배분 0%) vs `errored`(타임아웃·예외·데이터 부족·WF 평가 불가) 분리, 둘 다 passed=False 보류.
  `strategy_evolver._handle_gate_rejection`: unsupported 는 rejected_by_backtest(14일 억제)로 기록, 장애 카운터·알림 미발동(종전 skipped→fail-closed 기각과 동일 효과, 억제 추가). `config_hash`·`diff`·`supported_scope`(allocation_covered_pct)·`coverage`(wf_windows_evaluated) 기록. 판정 함수(총수익 개선·WF 2/3·MDD ≤1pp·거래 ≥10) 불변.
- parity(`tests/test_live_backtest_parity.py`): 백테스터 risk 사이징 = 실엔진 `risk_quantity_cap`(매수수수료 포함, 140→139주), `slot_policy=live_weighted`(실엔진 `_get_position_weight` 대조, 집계 범위는 비코어 전체 vs sepa/rsi2 로 다름),
  `budget_cap`(전략 예산 캡, engine 미러 — 원비율 0.40, 보유 노출은 진입원가×잔여비율 근사). 미해소 2건 xfail(strict): 손절 발동 기준(백테스터 가격 하락률 vs 실엔진 net-pnl, ~0.22%p 선발동), 익절 일봉 고가 접촉 vs 현재가.
- A/B 러너(`scripts/ab_exit_policy.py`): `--offline`(캐시 없으면 종료, 다운로드 없음)/`--end-date 2026-09-11`/`--output-dir`/`--entry-stop-mode live_policy`/`--slot-policy`/`--effective-config`, manifest(통합 SHA·설정 hash·계산기 버전·캐시 hash·missing_tickers·CLI),
  셀별 positions/fills/equity 저장, `--out` 기본 `<output-dir>/summary.json`, 원본 `results/ab_exit_policy_2026-09.json` 은 `--overwrite` 없이 거부. 레짐 캐시 source 태그(지수/개별주 대리).
- 잔여: gap/vcp 백테스터 미구현 → SEPA 단독 부분 검증(유효 배분 65% 중 40% 커버, KR 전체 정책 통과로 해석 불가); 기존 연구 §2 수치는 캡·시점 수정 전 결과 — T7 재계산 필요; `gate_replay` 는 배분 0% 전략 필드를 "재생 불가"로만 표시.

## 2026-09-14 — feat: 진입 위험 스냅샷·원장 연결 — 엔진·저장·exporter 측 (계획서 T3, F4)

F4(D 재현): risk 태그가 원본 Signal.metadata 에만 있고 event.metadata(별개 dict)·주문 캐시·signal_events·체결 원장(market_context)에는 없었다.
- `src/utils/entry_risk.py`(신규): `build_entry_risk_snapshot` / `confirm_initial_risk`(Σ매수 price×qty, 수수료 제외 × **실제 등록 SL**) / `merge_confirmed_risk`(원본 불변·멱등) /
  `planned_vs_filled_delta` / `effective_config_hash`(비밀 제외 allowlist) / `applied_sha`(모듈 로드 시 선계산, 이벤트 루프 내 subprocess 없음). 스냅샷 키 고정
  (version, cohort_id `risk-<전략>-v1`, sizing_mode, strategy, stop_basis, stop_pct, stop_source, stop_crash_active, equity_at_decision, risk_budget_amount, planned_price, planned_quantity, planned_risk_amount, signal_ts, applied_sha, config_hash).
- 엔진: 최종 수량 확정 후 `event.metadata`·`event.signal.metadata` **양쪽 별개 복사본**에 `entry_risk`(수량 0 이면 없음), `_log_sig` allowlist. ExitManager 에 `initial_risk_amount`/`actual_stop_pct` 상태 +
  `set_initial_risk`(최초 1회, 덮어쓰기 거부) + stage 파일 영속·복원 → 재시작·부분매도·레짐 전환에도 R 분모 불변.
- `scripts/export_risk_ledger.py`(신규, 오프라인): 거래 원장 + ExitManager 상태 → `review_risk_canary` 원장. net_pnl 은 저널 누적 pnl, 매도 leg 는 `--source db` 의 trade_events SELL 행에서 복원
  (journal 소스 분할 매도는 `exits_aggregated` → `lots_ambiguous` 로 표본 제외). closed 포지션의 확정 분모는 원장 스냅샷만, ExitManager 상태는 open 한정(종목 키 오귀속 방지). 스냅샷 없음 = legacy-unmeasured.
- 테스트 24건. docs/risk/risk-and-exit.md 에 계약·R 정의·legacy 분류·A 배선 지점.
- **A 배선은 같은 날 후속 PR(체결 경로 entry_risk 배선)로 완료** — 아래 항목 참조. 배선 전(운영 배포본 de111b7) 거래는 전부 legacy-unmeasured. config_hash 는 RiskConfig 만(ExitConfig·전략 SL 미포함), 주문/포지션 식별자는 exporter 의 trade.id 대체. canary 판정 원장은 `--source db`.
  canary 허용치(1원)는 3 leg 이상 분할 매도에서 반올림 누적으로 경계값 — 필요 시 max(1, 0.5×(leg+1)) 검토.
## 2026-09-14 — fix: 하트비트가 성공·실패·유휴를 구분 (계획서 T4, F5)

F5(D 재현): DART 조회 전 beat, REST 실패 후 beat, 진화 evolve() 예외를 삼킨 뒤 beat → 40분 전부 실패해도 정체로 잡히지 않았다.
- `src/utils/loop_heartbeat.py`: `record_attempt/record_success/record_failure/record_idle/set_enabled/annotate` API(`beat()`는 record_success 별칭).
  **last_success 는 record_success 만 갱신**(유휴는 정체 기준 `_beats` 만). `loop_status`(enabled/idle_reason/last_attempt/last_success/consecutive_failures/next_due).
  일일 잡은 `DAILY_SCHEDULE` 예정시각 + 60분 grace(진화는 config `evolution_time` 동기화) — 09-13 "직전 거래일 자정" 규칙 대체.
- kr_scheduler 9개 루프 재배선: DART 전부 실패=실패·일부=degraded(note)·보유 0=유휴·API 키 없음=disabled(초기화 실패는 disabled 로 위장 안 함);
  REST 대상 있음·성공 0=실패, 대상 0/WS 커버=유휴, 분류 후 블록 예외는 note 만; 진화는 evolve() 예외만 실패; 재시작 시 상태 파일로 "오늘 완료" 복원.
- `/api/health` `loop_status`, `ops_check.sh` 실패 누적·degraded 표시·disabled 제외. 테스트 24건(통합 5 + 단위), runbook 경보 창(예정시각+60분~자정) 명시.
- 통합 보완: `annotate` 는 note 덧붙이기, `harvest_shadow.run_daily_shadow_scan` 실패 사유를 failure_reason 에 노출.
- 잔여(advisory): evolve() 이전 단계(품질검증·CF·LLM 복기) 예외 삼킴은 note 미표기, 예정시각 이후 재시작 + 지속 실패는 consecutive_failures 로만 노출,
  harvest/vol/DART 스케줄러는 `_supervised` 없이 create_task(기존). 배포 없음.

## 2026-09-14 — fix: 백테스터 정보 시점·초기 손절 수정 (계획서 T5, F2·F8)

리뷰 후속 계획서 T5 — `scripts/backtest_strategies.py`, 테스트 30건(`tests/test_backtest_point_in_time.py` 신규 16 + exit_policy 갱신). 기존 A/B 결과 JSON 은 보존.
- **F2** T+1 시가 주문의 진입 ATR 이 체결일 전체 봉(당일 고저)을 사용 → `_entry_atr(symbol, day_str)` 는 체결일 **이전** 마지막 확정 봉만(T+0 종가 체결만 당일 포함).
  재현: 미래 고저만 바꾸면 손절 4.4→6.0%, risk 159→116주 → 수정 후 동일.
- **F8** 시가 체결 사이징의 equity 가 당일 종가 평가(nominal 기준군 포함) → `_calc_equity(day_str, phase="open"|"close")` 분리, 시가 체결은 시가(봉 없는 보유 종목은 마지막 확정 종가). 재현: 미래 종가만 바꾸면 250→275주 → 수정 후 250.
- 체결일 봉이 없는 신규 종목은 체결하지 않음(이전 봉 시가 대체 제거). `pending_buys` 에 `signal_date`·`indicator_asof` 기록, 체결일보다 앞서지 않으면 ValueError(fail-closed).
- `entry_stop_mode` 축: `atr_dynamic`(기본 = 기존 동작, 게이트 호환) / `live_policy`(전략별 고정 SL 만, ATR 동적 손절 없음 — 실엔진 신규 fill 미러, 이후 SL 변경은 레짐 전환만).
  진입 시 `initial_risk`(R 분모)·초기 손절을 고정하고 매일 ATR 재계산으로 소급 변경하지 않음. 기본값·CLI·metrics 키 불변을 테스트로 고정.
- 체결 순서 보수 규칙(전 셀 동일): 같은 봉 익절·손절 동시 접촉 → 손절 우선, 갭 관통(시가 ≤ 손절가) → **시가 체결**(종전 ladder 는 손절가 체결 = 낙관 편향), 나머지는 종가 판정.
- 통합 보완(리뷰 advisory): T+1 체결 최고가를 체결일 고가가 아닌 시가로 초기화, `entry_stop_mode` 검증을 `BacktestConfig.__post_init__` 로, 포지션 R = pnl ÷ initial_risk.
- 한계: `atr_dynamic` 모드의 EOD 손절 판정은 기존대로 당일 ATR(연구 축). 이 SHA 이전 게이트 결과·`results/ab_exit_policy_2026-09.json` 과 비교 불가 — 재계산은 T6 parity 후 T7.

## 2026-09-14 — fix: 위험 사이징을 실제 신규 체결 손절 기준으로 정합화 (계획서 T2, F1) + 최종 위험 상한

리뷰 후속 계획서 T2. 09-13 PR #30 의 risk 모드는 분모를 ATR×2(4~8 클램프)로 만들었지만 실제 신규 체결 등록은 price_history 없이
호출돼 ATR 동적 손절이 생기지 않고 전략별 고정 SL(sepa 5 / gap 3.5 / vcp 4)이 적용됐다(F1 재현: SEPA ATR 1% → 175주, 실제 위험 0.875%; ATR 없음 → 2.8 폴백 0.90%).
- `src/utils/stop_policy.py`(신규): `StopDecision` / `resolve_effective_stop`(dynamic(min 하한) > strategy > global, 비코어 급락 cap, 무효값 ValueError) /
  `make_entry_stop_resolver`. `ExitManager.resolve_stop()` 단일 창구 — `update_price` 손절 우선순위 블록만 교체(익절·레짐·보유 규칙·hint 트레일링 불변, 특성화 35건 통과).
- 엔진 risk 모드 분모 = `_resolve_entry_stop(strategy)` 콜백(run_trader 배선, dynamic=None). `_exit_stop_params`·`risk_position_value`·2.8 폴백 제거.
  콜백 미배선·SL 무효는 수량 0(주문·pending 미생성, nominal 자동 복귀 없음).
- **최종 위험 상한** `risk_quantity_cap`: 모든 오버레이·최소금액·3주 보정 뒤 `entry_cost(q)=price×q+매수수수료`, `planned_risk(q)=entry_cost×net SL ≤ equity×0.7%` 로 수량 재클램프
  (1천만·1만원·SL 5% → 139주, 140주는 9.85원 초과; 캘린더 1.1 부스트도 상한 내). 축소 오버레이는 되키우지 않음.
- 통합 보완(리뷰 advisory): ① `update_price` 는 ValueError 를 잡아 기존 우선순위로 폴백 — 설정값 하나가 무효해도 청산 판정을 건너뛰지 않음(사이징은 여전히 거부).
  ② 급락 cap 은 사이징 분모에 미적용(`apply_crash_cap=False`, 메타 `stop_crash_active`) — cap 해제 후 위험이 예산을 넘는 역효과 방지(계획서 '동일 해석' 행의 의도적 보수 편차).
- 신호 메타 `sizing_mode`·`risk_stop_pct`·`stop_source`·`stop_crash_active`. 테스트 76건(stop_policy·risk_sizing·특성화). 문서: risk-and-exit·CLAUDE.md·default.yml 주석.
- 한계: 상한은 주문 시점 보장. 레짐 전환 SL 덮어쓰기·갭·슬리피지는 T3 원장·canary 에서 분류. 재시작 등록의 `price_history` 는 List[Price] 라 ExitManager dict API 와 불일치해 dynamic 손절이 어디서도 생기지 않음(기존 동작, D 재현) — 고정 SL 이 실제 정책.
## 2026-09-14 — fix: 동기화 빈 응답 방어 복구·등록 재시도 정책 통일 (계획서 T1, F3·F6)

리뷰 후속 계획서 T1 — `src/schedulers/kr_scheduler.py`, 특성화 테스트 11→21건, runbook 유령 포지션 절.
- **F3**: 09-13 부분 누락 재시도(`_missing`, 매도 pending 제외)가 "평가액>0·포지션 0건" 전체 빈 응답 방어를 pending 종목에 대해
  우회 → 봇 보유 전부가 매도 pending 이고 KIS 가 빈 응답을 주면 재시도 없이 유령 루프로 가 pending 31분 종목을 강제 삭제(재현).
  재시도 조건을 `empty_inconsistent`(전체 빈 응답, pending 무관) / `partial_missing`(pending 제외) 로 분리, 재조회에도 평가액 양수·0건이면
  `set_sync_status(False)` 로 포지션·익절 단계·현금·pending 전부 보존. pending 시간·좀비 후보는 이 방어 앞에서 우회 불가.
- **F6**: sync 등록 실패의 fill_check 재시도가 `_strategy_exit_params.get(strategy, {})` 로 `_sync` 폴백을 잃어 SL/TS/TP 전부 None 으로
  재등록 → `KRScheduler._resolve_registration_params(strategy)`(복사본, strategy → `_sync` → {}) 를 최초 sync 등록·재시도 양쪽의 단일 조회점으로.
- **대기열 정책**: BUY 체결 `register_position` 예외도 `_pending_exit_registrations` 진입(손절 부재 방치 방지); 재시도 대상은 주기 시작 스냅샷만
  (같은 주기에 넣은 미생성 포지션을 즉시 버리던 결함); 포지션 부재는 **3주기 연속**일 때만 삭제된 것으로 정리(`_pending_exit_registration_misses`,
  엔진 핸들러 지연 대응 — 리뷰 advisory 반영).
- 독립 리뷰 승인(blocking 0). 남은 advisory: BUY 체결 최초 등록 경로는 `.get(strategy, {})` 유지(엔진 사이징 해석기와 동일 규칙, 운영 전략은 전부 테이블에 있어 실효 차이 없음),
  재시도 영구 실패 시 알림 없음(warning 반복만). 배포 없음.

## 2026-09-14 — feat: 위험 사이징 canary 오프라인 리포트 CLI (`scripts/review_risk_canary.py`) + 하위 에이전트 위임 규칙

리뷰 후속 계획서(`docs/superpowers/plans/2026-09-13-review-remediation.md`) T8. 원장 JSON·벤치마크 CSV만 읽는 오프라인 도구 —
주문·설정 변경 기능 없음. R = net_pnl ÷ 최초 진입 확정 위험금액, 벤치마크는 부분청산 수량 가중, 결손 시 null.
status(`insufficient_sample`/`hold_expansion`/`further_review`)와 technical_status 분리, nominal 복귀는 절대 출력하지 않음.
테스트 18건 (`tests/test_risk_canary_report.py`). 원장 exporter 는 T3 에서 구현 예정(스키마는 모듈 docstring 이 계약).
CLAUDE.md 에 "하위 에이전트 위임 규칙"(작업별 모델·effort 명시) 추가.

## 2026-09-13 — feat: 위험 기반 사이징 (`risk.sizing_mode: risk`) — 리뷰 2단계, 백테스트 A/B 승자 축 적용

`docs/research/exit-policy-ab-2026-09.md`(PR #29)에서 두 윈도우 모두 게이트를 통과한 유일 축을 실엔진에 구현.
- `src/utils/sizing.py risk_position_value`: `equity × risk_per_trade_pct / 진입 손절폭`, 손절폭은 `calculate_dynamic_stop_loss`
  (ATR×배수, min~max 클램프)로 ExitManager와 동일 규칙, 상한 `risk_max_position_pct`.
- `engine._calculate_position_size`: `sizing_mode == "risk"`(코어 제외)면 전략 비율·강도 배율 대신 위 값 사용, 메타 `position_multiplier`가
  ATR 배율 그대로면 무시(이중 축소 방지), 신호 메타에 `sizing_mode`/`risk_stop_pct` 태그(canary 계측). 이후 예산 캡·부스트·최소 금액은 기존 동일.
- `run_trader`: ExitConfig(atr_multiplier/min/max_stop)를 `engine.risk_manager._exit_stop_params`로 주입, 기동 로그에 사이징 모드.
- `RiskConfig`/`config.py`/`default.yml kr.risk`: `sizing_mode: risk`, `risk_per_trade_pct: 0.7`, `risk_max_position_pct: 18.0` (US는 nominal 유지).
- `BacktestGate.PARAM_MAP`에 `risk.sizing_mode/risk_per_trade_pct/risk_max_position_pct` 매핑 — 진화 제안도 게이트 경유.
- 테스트 `tests/test_risk_sizing.py` 6건 (헬퍼 클램프·폴백·캡, 엔진 risk vs nominal, 주입 파라미터·강도 무시, 현금·전략 캡).
- 현금 0.4% 상태라 실거래 발동은 매수 재개 후. canary 30건 미달 시 `sizing_mode: nominal` 복귀.

## 2026-09-13 — research: 청산·회전·사이징 2×2×2 백테스트 A/B (리뷰 권고 1~3 동시 검증)

`docs/research/exit-policy-ab-2026-09.md` · 원본 `results/ab_exit_policy_2026-09.json` · 브랜치 `research/exit-policy-ab`.
- **백테스터 3축** (`scripts/backtest_strategies.py`, 기본값 전부 기존 동작 → 진화 게이트 호환): `exit_policy`
  ladder|channel(ATR×2 하드스톱→10/20일 저가 채널, `channel_exit()` = harvest_shadow.exit_step 미러), `holding_policy`
  프리셋 current|extended|none(`apply_holding_policy`), `sizing` nominal|risk(equity×0.7%/stop, 상한 18%, 동시 7).
  ladder 실엔진 미러 옵션 `enable_composite_exit`/`post_exit_stale_days`(기본 off), `min_holding_days`.
  **포지션(왕복) 단위 집계** `ResultAnalyzer.positions()/position_metrics()` (R·PF·최대연패·회전·수수료 드래그),
  `metrics()["position_level"]`. CLI `--exit-policy/--holding-policy/--sizing`.
- **러너** `scripts/ab_exit_policy.py`: 2×2×2(+보충 none) × 6·12개월 × {sepa, sepa+rsi2} = 48셀 437초, WF 3구간
  (`BacktestGate._segment_returns` 재사용), KODEX200 초과수익, 판정(기대값·PF > 기준 AND WF≥2/3 AND MDD 악화 ≤3pp, 전 윈도우).
- **결과**: 본 그리드에서 두 윈도우 모두 통과한 셀은 sepa 단독 **`ladder/current/risk`**(사이징만 위험 기반) 하나 —
  MDD -21.6→-5.9%·-28.7→-11.2%, PF 1.06→1.29·1.17→1.39, 회전 78→34~43배, top3 제외 순손익 양수 유일.
  채널 청산은 현행 보유 규칙과 결합 시 개선 없음, 보유 규칙 해제(none) 시에만 +5~6%/건이나 상위 3건이 이익의 58~72%·
  n 36/77·nominal 쌍둥이 -22~-33% → 채택 불가(shadow 유지). extended(회전 억제)는 ladder에서 전 윈도우 악화 → 기각.
  **권고: 위험 기반 사이징(0.7%/stop, 18%, 7)만 canary·게이트 경유; ExitConfig·REGIME_EXIT_PARAMS 변경 없음.** src/ 무변경.
- 테스트 `tests/test_backtest_exit_policy.py` 8건(갭관통·스탑·채널 이탈·runner 승격·NaN·정책 분기·min_holding·왕복 집계).
  docs/README Research 링크, CLAUDE.md 리뷰 절 갱신. 교훈: sepa 단독+혼합 두 그리드 필수(rsi2 혼합이 승자 뒤집음),
  백테스터 기본 ladder는 실엔진보다 관대(복합·익절후 stale off) — 미러 옵션으로 켜야 함.
## 2026-09-13 — docs: 청산 문서 드리프트 3건 정정 (ExitManager 특성화 테스트가 발견)

`tests/test_exit_manager_characterization.py`(PR #26) 작성 중 코드와 어긋난 문서 — 코드 변경 없음.
- `docs/risk/risk-and-exit.md` 분할 익절 표 1차 +5%/20% → **+10%/10%** (누적 10/55/77.5%), `min_stop_pct` 3.5 → **4.0**,
  본전 보호 -1.5% → **-0.5%**(NONE -2.0%). `CLAUDE.md` ATR 손절 범위 3.5~8 → **4~8**.

## 2026-09-13 — feat: 루프 하트비트 — 살아 있지만 일을 못 하는 스케줄러 루프 정체 알림

> → 09-14 T4/F5 후속으로 API(record_*)·일일 잡 판정 규칙(예정시각+60분 grace)이 대체됨. 아래는 도입 당시 기록.

종합 리뷰(2026-09-13) "조용한 열화" 항목. `_supervised`는 예외로 죽은 루프만 재기동해, 돌지만 성공하지 못하는
루프(HTTP 500 재시도 폭풍 14일·수확 shadow 2일 무동작·daily_bias 7/2 정체)를 못 봤다. 루프 로직 변경 없음.
- `src/utils/loop_heartbeat.py` (신규): `beat(name)` / `snapshot()` / `stale(now, thresholds, floor)` /
  `check()` — `PERIODS`(장중 6개, 정체 = 주기×3·최소 120초) + `DAILY`(3개, 직전 거래일 자정 이후 beat 없음).
  장중 루프는 거래일 정규장 09:00~15:20에만 점검하고 09:00을 기산점으로 삼아 개장 직후 오탐을 막는다.
- `src/schedulers/kr_scheduler.py`: 성공 반복 지점에 `beat` 9곳 — `_sync_portfolio`(sync_status True),
  `run_fill_check`(폴링 완료), `run_screening`(스캔 완료), `run_rest_price_feed`(try 본문 끝),
  `run_market_trend_monitor`(추세 갱신), `run_dart_alert_scheduler`(폴 도달), `run_harvest_shadow_scheduler`·
  `run_vol_targeting_scheduler`(일일 성공), `run_evolution_scheduler`(20:30 블록 완주).
  새 감독 루프 `run_heartbeat_monitor`(`kr_heartbeat_monitor`): 60초마다 `check()` → `[하트비트] <루프> N초 정체`
  WARNING + 루프별 시간당 1회 `send_alert`. 재기동 없음.
- `src/dashboard/data_collector.py`: `/api/health`에 `loops{루프: 경과초}` · `stale_loops{루프: 경과초}` 추가.
- `scripts/dev/ops_check.sh`: 하트비트 줄(정체 루프·최장 대기) 추가.
- `tests/test_loop_heartbeat.py` (신규, 6건): 레지스트리·임계·floor·정규장 창·주말/공휴일 갭·재시작 기산.
- 문서: `docs/operations/runbook.md` 알려진 이슈에 하트비트 절.
## 2026-09-13 — fix: _sync_portfolio 유령 제거 안전화 (exit_exempt 3주기 가드·부분 누락 재시도·등록 실패 대기열)

특성화 테스트(`tests/test_sync_portfolio_characterization.py`, 리뷰 권고 ⑧)가 드러낸 결함 4건 — `src/schedulers/kr_scheduler.py`.
- **exit_exempt 즉시 삭제**: KIS가 부분 응답(평가액>0, 다른 종목은 있음)을 주면 펩트론 087010(자산 99.6%)도 그 자리에서
  `del positions` + `ExitManager.remove_position` → 3주기 연속 누락(`_exempt_missing_count`)에서만 제거, 재등장 시 리셋.
- **부분 누락 미재시도**: 재시도가 "0건 응답"에서만 발동 → 일부 종목 누락(매도 pending 제외)도 5초 후 1회 재시도, 그래도 없으면 유령.
- **등록 실패 전파**: sync 경로 `register_position` 예외가 바깥 except로 올라가 수량·현금 동기화까지 중단 →
  포지션 유지 + `_pending_exit_registrations` 대기열(fill_check 재시도), 나머지 동기화 계속.
- **잔고 실패 후 포지션 조회**: 판정 전에 `get_positions()`까지 호출(원장 TR 낭비) → 잔고 실패면 즉시 반환.
- 테스트 7→11건(xfail 해소), runbook·risk-and-exit 갱신.

## 2026-09-13 — config: 리뷰 1단계 반영 — 배분 재편(core 0·gap 15·sepa 40) + 팀 conviction 부스트 비활성

종합 리뷰 권고 ④·⑤의 즉시 실행분 (사용자 위임 "니가 판단해서 진행").
- `evolved_overrides.yml strategy_allocation`: core_holding 15→**0**, gap_and_go 35→**15**, sepa_trend 30→**40**,
  vcp 10 유지 → 합 65, 잔여 35%p 현금/KOFR. `_meta` 근거 갱신. 복원 기준: 원장 30건+ AND 게이트 통과.
- 운영 `.env`에 `TEAM_CONVICTION=0` (부스트 근거가 베타 혼동, 승인 BUY가 HOLD보다 열위).
- 2단계(청산 단일화·회전 억제·위험 기반 사이징)는 백테스터 `exit_policy` 축 A/B(2×2×2) 후 게이트 경유 적용 예정.
  병행 착수: ExitManager·_sync_portfolio 특성화 테스트, 루프 하트비트 staleness 알림.

## 2026-09-13 — review: 전략·아키텍처 종합 리뷰 + 계측 결함 2건 수정

- **리뷰** `docs/reviews/strategy-architecture-review-2026-09.md` (4개 독립 분석 교차 검증): 실거래 266건
  수수료 전 총손익 ≈ 0(차감 후 -139만, t=-0.18), KOSPI +37% 구간 자산 -7.5%. 구조 원인 5(회전·청산 사다리·
  명목 사이징·근거 없는 배분·레짐 4겹), 게이트 스택 판정의 베타 혼동(04-23 G4 약화·08-20 팀 부스트 근거가
  초과수익으로는 반대), 코드 건전성 4/10. 권고 8건(청산 단일화·회전 억제·위험 기반 사이징·배분 재편·판정 기준
  교체·계측·레짐 단일화·테스트)과 금지 목록.
- **계측 결함 수정** (`src/analytics/`): ① counterfactual 추적기가 삽입순 상위 50건만 처리해 08-24 이후 126건을
  한 번도 가격 조회하지 않던 기아 → 미가격 우선·오래된 순, 상한 150, KODEX200 대비 초과수익 `x1/x5/x20` +
  summary 초과 라인. ② gate_performance가 `penalized`를 제외해 G4 LLM 2차 검증을 한 번도 측정하지 않음(9/13
  `|wiki` 버킷도 도달 불가) → `PEN_<gate>` 버킷, (게이트,종목,일) dedup(G1 5분 재기록 13배 부풀림 제거),
  KODEX200 초과·손절 클립 병기, 판정은 초과수익 기준, 용량 게이트(G5_) 판정 제외, 최소 표본 30.
- 검증 규율 5항 추가(evolution-system.md), CLAUDE.md 리뷰 요약, docs/README Reviews 절. 테스트 3건.

## 2026-09-13 — feat: WikiSkill 정렬 — 기각 원장→제안자 연결, 일일복기 게이트 경유, 런타임 위키 스위치·계측

사용자가 공유한 WikiSkill 논문(Tang et al., Google Research, arXiv 2608.27454) 리뷰를 우리 진화
파이프라인과 대조(3 에이전트, file:line). 3계층·원자적 제안·게이트·롤백·기각 원장·반사실 재생은 이미
논문 이상. 실제 갭 4개를 최소 변경으로 메움 (`docs/evolution/evolution-system.md` "WikiSkill 대조").

- **재제안 억제 소스 무관** (`strategy_evolver.evolve()` 4.5): 14일 내 기각·롤백 파라미터는 규칙·약점·
  일일복기·LLM 어느 경로든 차단(`_recently_decided_against`, 원장 event=suppressed). 실측: gap_and_go
  .min_score 60→65가 5/20·6/8 두 번 제안돼 7/1 롤백된 사례 재발 방지.
- **일일 복기 → 게이트 경유** (`_find_daily_review_trigger`, step 3.7): llm_review의 parameter_suggestions를
  정규 제안으로 소비. `daily_reviewer._save_daily_bias`의 **게이트 우회 점수 부스트 루프 제거**(논문의
  실패 모드 — 검증 없는 지식의 런타임 직접 주입; daily_bias.json은 7/2에 멈춰 있어 현재 무효).
  MEMORY 갭 "LLM 복기→구조화 입력 미연결" 해소.
- **LLM 제안자 입력**: lesson_store 검증 교훈 + 최근 60일 기각·롤백 목록(결정·사유만, 게이트 수치 비공개)
  주입 (`llm_strategist.analyze_and_advise(extra_context=)`).
- **런타임 위키 스위치·계측**: `RUNTIME_WIKI=0`이면 규칙#9 메모리 보정·G4 LLM 2차·팀 심의에 위키/메모리
  비노출(기본 켜짐). 신호 이벤트 metadata에 `memory_adj`·`wiki_context_used`, 팀 verdict에
  `wiki_context_used` → gate_performance G4 `|wiki` 버킷, CF `team_hold|wiki=Y/N` 분리 집계.
  검증 규율 4(CF 표본 기반)에 따라 **측정 후** 끄기 여부 결정.
- 주간 배분 리밸런싱: 최근 4회 이력 프롬프트 주입 + 원장 `allocation_rebalance` 기록; **잠복 버그**
  strategic_swing(8/8 폐지)이 5% 하한으로 되살아나던 것 하드 비활성.
- 정리: 도달 불가 규칙 bad_profit_factor 삭제, `_GATE_VERIFIABLE` rsi2 제외, stale 프롬프트 문구,
  GateResult.wf 구조화, gate_replay 누적 방향 일치율, 롤백 기준 문서 정정(CLAUDE.md·candidate_ledger).
- 테스트 6건 (`tests/test_wikiskill_alignment.py`).

## 2026-09-11 — fix: 동기화의 inquire-balance 중복 호출 제거 (잔고 응답 스냅샷 재사용)

- 9/10 배포한 8434R 2.1초 간격의 9/11 검증: 09~12시 EGW00215 236→171건(−28%; 10·11시 −40%, 09시 불변),
  여전히 전부 `TTTC8434R`. 간격은 부분 원인 — 구조적 원인은 `_sync_portfolio`가 30초마다
  `get_account_balance`(8434R)→`get_positions`(8434R)로 같은 inquire-balance를 두 번 치는 것.
- `kis_kr`: 잔고 응답의 `output1`을 5초 스냅샷(다음 페이지 있으면 미보관) → 바로 이어지는 `get_positions`가
  재호출 없이 파싱(1회용, 5초 후 재시도 경로는 실제 재조회). 파싱 루프는 `_parse_positions()`로 공유.
  테스트 1건(8434R 호출 횟수). 문서: runbook·external-apis.
- 운영 메모: 운영 체크아웃이 다른 세션(`feature/architecture-doc-sync`, 문서 3개 미커밋)에 있어 배포는
  트리가 깨끗해진 뒤 장 마감 후 진행.

## 2026-09-10 — docs: 실행 소스 기준 시스템 아키텍처 최신화

- docs/architecture/system-overview.md를 현재 진입점과 컴포넌트 배선 기준으로 전면 갱신했다.
- KR의 UnifiedEngine 이벤트 경로와 US의 _USEngineBundle·USScheduler 직접 주문 경로를 구분하고,
  MarketContext가 공통 디스패처가 아닌 시장별 의존성 경계임을 명확히 했다.
- default.yml과 evolved_overrides.yml의 병합 규칙, KR batch의 추가 우선순위, 현재 일일·주간
  스케줄과 KR/US 폴링 주기를 실제 조건문 기준으로 정리했다.
- KIS 공용 토큰·호출 제한, 런타임 상태 저장, 대시보드, 전문가·진화·shadow 경계를 추가하고
  쉽게 낡는 파일 줄 수 표를 역할 중심 변경 가이드로 교체했다.
- docs/README.md의 아키텍처 문서 설명을 새 범위에 맞췄다. 실행 코드 변경은 없다.

## 2026-09-10 — fix: 잔고조회 TR 간격 2.1초 — 원장 초과가 "개장 직후만"이 아니라 장중 내내였음 (결론 정정)

- `/ops-check` 하루치 집계에서 EGW00215 996라인 발견 → 시간대 분포 재조사: 9/3부터 매일 09:00~15:30
  시간당 70~140건, 장외 0. 9/8의 "개장 직후 ~20건, 코드로 해결 불가" 결론은 저녁·주말 창만 본 오판이었고
  직렬화(9/7)·백오프(9/8)는 악화도 개선도 아니었다.
- 새 단서: 오늘 495건 **전부 `TTTC8434R`**, 1회 재시도 387·2회 108. 동기화가 30초마다 잔고→포지션으로
  8434R을 두 번 호출(≈780쌍)하고 두 번째가 ~50% 거절 → inquire-balance만 ~2초 간격 규칙 가설.
- `kis_rate_limit.LEDGER_TR_INTERVALS = {"TTTC8434R": 2.1}` (다른 원장 TR은 1.05 유지). 테스트 1건.
  9/11 시간대별 건수로 검증 후 맞으면 `_sync_portfolio`의 8434R 중복 호출 제거.
- runbook 알려진 이슈 정정.

## 2026-09-10 — ops: Claude 환경 정리 — 메모리 압박 해소·플러그인 감사·gh CLI

코드 변경 없음(운영 서버 환경). 3-에이전트 조사(마켓플레이스 후보 / 설치 플러그인 비용·중복 감사 /
`mcp` 패키지 영향) 결과 반영.
- **메모리**: `claude-mem` 상주 bun 워커(36일)가 RSS 1.3GB·스왑 1.3GB로 서버 스왑 2GB 전량 소진, 가용 118MB
  → 플러그인 비활성화 + 데몬 종료 → 가용 1,540MB·스왑 645MB. 봇 무중단.
- **설치**: `gh` 2.45(apt) + `~/.gh_token` 인증 → PR 생성·머지를 서버에서 처리(`/pr-merge`).
  `context7` 사용자 스코프 재설치 — 한투 open-trading-api·pykrx 문서 인덱스(기존 설치는 stale 경로로 꺼져 있었음).
- **설치 안 함**: 한투 kis-quant-plugin(엔진과 중복·Docker 필요), pykrx/krx MCP(venv로 충분), duckdb/dx(주간 사용 불확실),
  `mcp` 파이썬 패키지(소비처 중복·미검증). 감사 결과 `ecc`(플러그인 컨텍스트의 ~90%, 매 툴 호출 훅 spawn,
  4주간 명시 호출 0) · `superpowers@superpowers-marketplace` · `commit-commands` 비활성화 권고 — 사용자 확인 대기.

## 2026-09-10 — fix: 수확 shadow 유니버스 캐시 폴백 — FDR 리스팅 404로 이틀 정지

- 새 `/ops-check` 첫 실행이 잡은 문제: `[수확shadow] 일일 사이클 실패: HTTP Error 404` 가 9/9 08:40부터
  11분 간격 152회, 커서 9/7에서 정지. 원인은 FDR 0.9.110 `StockListing("KRX")`의 업스트림 GitHub
  캐시(`FinanceData/fdr_krx_data_cache`) 소실 — **최신 0.9.202도 동일 404**라 업그레이드로는 불가
  (스크래치패드 venv 실측). 9/3 적대 검증이 예고한 시나리오(FDR issue #277).
- `harvest_shadow._load_universe()`: 성공 시 `harvest_shadow/universe.json` 갱신, 실패 시 마지막
  성공분 사용(14일 초과 경고), 캐시도 없으면 예외 → 스케줄러 재시도 유지. 커서가 있어 복구 시
  놓친 봉을 순서대로 따라잡는다. 첫 캐시는 DB `kr_stock_master`(시총 억원, KOSPI/KOSDAQ,
  1,000~50,000억, 우선주/스팩/리츠 제외, 상위 400)로 부트스트랩. 테스트 1건 추가.
- runbook 알려진 이슈, asymmetric-harvest-strategy §6.7.3 갱신.

## 2026-09-10 — feat: 운영 스킬 3종 (ops-check · deploy-local · pr-merge) + gh CLI

9/3~9/8 운영 리뷰 중 손으로 반복한 절차를 저장소로 고정.
- `scripts/dev/ops_check.sh` + `.claude/skills/ops-check` — journalctl 오류·KIS 거절(EGW00201/00215/
  토큰) 집계, 리미터 계측 분포, 동기화 경고, 아침 잡·토요일 주간 블록 로그, 수확 커서·변동성 캐시,
  포트폴리오/pending을 한 번에. 해석 기준(개장 직후 원장 초과는 관측 유지 등) 포함.
- `scripts/deploy/local_deploy.sh` + `.claude/skills/deploy-local` — 스크래치패드에서 6회 쓰던
  서버 측 배포 스크립트 승격 (fetch → detached checkout → verify → restart → 헬스체크 → 실패 시
  자동 롤백, 장중 금지·pending 가드 명문화).
- `.claude/skills/pr-merge` — `gh` CLI(서버에 apt 설치, `~/.gh_token` 인증) 기반 PR 생성 → verify
  대기 → 머지 → 운영 체크아웃 갱신. `main` 직접 push는 보호 규칙(GH006)으로 거부됨을 명시.
- CLAUDE.md 운영 스킬 절, runbook 코드 변경 프로토콜에 포인터.

## 2026-09-08 — docs: 개장 직후 원장 초과(EGW00215)는 코드로 해결 불가 — 관측 유지 결론

9/3~9/8 KIS 호출 계층 실측의 마무리. 원장 TR 직렬화(응답 후 1.05초)·매수가능조회 원장 세트
편입·유휴 체결확인 15초·EGW00215 2초 백오프까지 적용해 우리 원장 트래픽을 초당 0.2건·완전
직렬로 낮췼는데도 개장 직후(09:00~09:15) `TTTC8434R` 원장 초과는 9/4 18 → 9/7 29 → 9/8 38
라인(이벤트 20건)으로 무관하게 발생했고 그 외 시간대는 0건이다. 원인 후보는 개장 시 KIS 원장
부하 또는 같은 계좌를 조회하는 외부 클라이언트(MTS/HTS 잔고 화면). 영향은 재시도 1~2초와
간헐적 동기화 1회 스킵뿐 → **리미터를 더 손대지 않고 관측 유지**로 결론 (runbook 알려진 이슈).
참고 실측: 게이트웨이 EGW00201은 원장 제거·10/s 페이싱으로 HTTP 500 총량 51→31건/개장 구간.

## 2026-09-03 — fix: 다중 에이전트 적대 검증 반영 — 주문 재전송 금지(P0)·토큰 락아웃·전략 캡 누수 외

같은 날 운영 리뷰의 2차분. 최근 PR(#8~#13) 코드 + 1차 수정 diff를 5개 차원(사이징·섀도우·
스케줄러·브로커·diff)으로 탐색하고 P0/P1 후보 11건을 각 2명의 독립 반박자로 검증
(23 에이전트, 전부 refute 시에만 기각). 확정 P0 1 + P1 6, 미검증 P2 8건 중 값싼 것 동시 반영.

- **P0 주문 POST 재전송** (`kis_kr._api_post`): 타임아웃/연결 끊김/5xx 시 동일 order-cash
  본문을 최대 3회 재전송 → 응답만 유실된 경우 중복 매수/분할익절 이중 매도 가능
  (hashkey는 멱등키가 아님). `retry=False`로 접수/정정은 재전송 금지, 실패 반환 →
  호출자가 pending 해제, 30초 동기화가 실제 체결분을 sync_detected로 정합. 취소는 유지.
- **P1 토큰 회전 락아웃** (`kis_kr`): kis_market_data/kr_screener가 공유 매니저로 토큰을
  회전시키면 브로커는 stale 토큰을 보내 EGW00123 → 무조건 `invalidate()`로 새 토큰까지
  삭제 → 재발급 1분 제한 EGW00133 → ~60초 전 KIS 호출·주문 불능 (8월 6회, 238줄 실측).
  `_get_headers`가 매니저 토큰을 즉시 채택 + `_recover_token()`이 회전 토큰 존재 시 무효화 생략.
- **P1 전략 예산 캡이 미체결 주문 미포함** (`engine`): 장중 자동진입이 0.3초 간격으로
  같은 전략 시그널을 연속 발행하면 체결 전이라 캡이 N배 초과 (gap 35% 캡에 ~50%).
  `_pending_strategy` 귀속 + `_pending_strategy_notional()`을 G5 조기차단·사이징 양쪽에 합산.
- **P1 3주 최소수량 보정이 캡 우회** (`engine.calculate_position_size`): 보정 조건에
  `_strategy_remaining` 추가 (변동성 축소·일손실 반감 뒤 다시 3주로 부풀리던 경로 차단).
- **P1 수확 shadow 드라이버 봉 누락** (`harvest_shadow`): 최신 봉 1개만 판정해 실행이
  하루 빠지면(FDR 장애·봇 다운·유니버스 이탈) 손절·체결·D0가 영구 누락 → `_process()`
  순수 함수로 분리, `cursor.json` 봉 커서 이후 전 봉 순회, 당일 진행 봉 배제
  (`_drop_incomplete_bar`), 보유·대기 종목 유니버스 이탈 시에도 데이터 로드, 10봉 재신호
  억제(백테스트 find_d0_signals 동일). 드라이버 테스트 6건 신설 (`tests/test_harvest_driver.py`).
- **P1 FDR 폴백 동기 경로** (`data_collector`, 1차 수정 diff 지적): `_build_name_cache`의
  루프 위 동기 호출은 `allow_network=False`(로컬 캐시만) — 기존 pykrx 동기 호출도 함께 제거.
- **P2 일괄**: 코어 빈슬롯 예산에 `get_available_cash()` 반영(현금 0원 풀스캔 제거) /
  손절 워치독 exit_exempt 제외(펩트론 상시 오경보) / 변동성 캐시 갱신 실패 시 당일
  재시도(`refresh_vol_state → bool`) / 공시경보 dedup `dart_alerted.json` 영속화(재시작
  재발송 방지) / 동기화가 정상 빈 계좌를 API 오류로 오판하던 것(잔고 stock_value로 구분) /
  매수가능조회 rt_cd 실패 시 예수금 폴백(기동 시 cash=0 방지) / 원장 TR 응답 시각 재스탬프 /
  pykrx 백오프 점진화(15분→×2→6h) / `last_rebalance`는 풀 리밸런싱만 기록(빈슬롯은
  `last_fill_attempt`) / 밸류코어 승격 라인에 조회 실패·픽 없는 주 표시.
- 전문가 calibration 리포트(`shadow_lab.expert_calibration_report`): 하루 3회 저장분이
  같은 5일 창으로 3~5배 중복 집계되던 것 → (전문가, 일자) 1건으로 dedup.
- 테스트 61건 통과 (신규 20건). 미반영: US 스케줄러 부스트 후 현금 재클램프(P2, US 미운용).
- **08:47 실전 점검 후속 — 프로세스 공용 KIS 리미터** (`src/utils/kis_rate_limit.py`):
  배포 후 HTTP 500이 136→23건/시(같은 시간대 전일 대비)으로 줄었으나 잔여분은 전부 시세 TR
  (FHKST01010100/03010100) `EGW00201` — `kis_market_data`·`kr_screener`가 브로커와 별도 세션·
  세마포어로 같은 appkey를 써 버스트가 합산 20/s를 넘긴 것. 시세 모듈은 재시도가 없어 업종지수·
  외국인동향 조회가 그대로 실패했다. 슬라이딩 윈도우 + 원장 간격을 한 모듈로 통합해
  브로커(`_rate_limit` 위임)·시세 10곳·스크리너 3곳이 공유. 15:41 배포 실측: 원장 EGW00215
  0건, 게이트웨이 EGW00201은 재시작 스크리닝 버스트에서 7건/3분(전일 26건) 잔존 → 전송
  기준 18/s 윈도우가 도착 지터로 서버 1초 버킷 20을 넘는 것으로 보고 15/s로 하향 → 그래도
  8건 재현(15:46). 총량이 아니라 **집중도**(gather 버스트가 허용치를 수십 ms에 소진)가 원인
  → 호출 간 최소 간격 페이싱 추가 → 그래도 15:52 스크리닝에서 8건이 1~2초 간격으로 고르게
  재현(~250건 중 3%) → 10/s로 하향 → 스크리닝 21초에 여전히 3건. 송신률이 원인이 아닐
  가능성(일봉 TR 집중) → 거절 시점의 우리 측 밀도(최근 1초 건수·직전 간격)를 `[KIS리미터]`
  경고로 계측 + 거절 후 1초 전역 hold(파일온 방지). 계측 결과(9/3 16~19시, 9/4 08~09시):
  거절 시점 우리 송신이 5~6건/초일 때도 거절 → 송신률 문제 아님(같은 appkey의 다른 소비자
  또는 서버측 한도) — 추가 하향 없이 관측. 시간당 HTTP 500은 전일 대비 −78%.
- **원장 직렬화 (9/4 09:13 점검)**: 개장 직후 09:01~09:13에만 EGW00215 13건 재발 — 잔고 응답이
  1초를 넘기면 전송 간격 1.05초로는 다음 원장 호출이 **응답 전에** 나가 겹친다 →
  `release_ledger()`(응답 수신) 전까지 다음 원장 호출 대기 + 10초 stale 가드.
- `kr_scheduler.run_market_trend_monitor`: LLM 장전 진단 전 `_llm_assessment_date` 미존재로
  매일 08:49 AttributeError(무시) 1회 — 9/1부터 반복되던 기존 버그, `getattr` 처리.
- **토요일 09:30 블록 가시성 (9/5 점검)**: 승격 점검 발송은 INFO로 첫 확인됐으나 🧪 Shadow Lab·
  🌾 수확 shadow 주간 리포트는 성공 무로그·실패 DEBUG — 09:30:29 calibration 가격 조회가 KIS
  거절(EGW00201)을 맞아 🧪 리포트가 조용히 빠졌을 가능성. 두 블록 모두 발송 완료/실패/표본 없음/
  notifier 없음을 INFO·WARNING으로 남기도록 통일 (2026-08-30 승격점검 패턴).
- **개장 직후 원장 초과 (9/7 점검)**: 직렬화 후에도 09:00~09:13에 EGW00215 29건(9/4 18건) —
  우리 원장 간격이 병목이 아니라 개장 시 KIS 원장 부하 또는 같은 계좌를 조회하는 외부 클라이언트
  (MTS/HTS 잔고 화면 등)로 판단. 우리가 줄일 수 있는 것: 체결확인 루프가 미체결 주문 없이도
  5초마다 TTTC8001R을 치던 것을 **유휴 15초**로(주문 있으면 2초 유지), EGW00215 수신 시 원장
  호출 **2초 백오프** + 건수 계측(`[KIS리미터] EGW00215`).
  원장 세트에 매수가능조회
  `TTTC8908R` 추가 (잔고 직후 연속 호출로 `EGW00215` 1건 실측). 토큰 회전(08:23:50)은
  EGW00123/00133 0건으로 채택 경로 정상 확인.
- **배포 (2026-09-03 07:49 KST)**: PR 머지 전 운영 서버에서 `remote_deploy.sh` 절차를 수동
  미러링해 `fe31c7d`를 **detached HEAD**로 체크아웃·검증·재시작 (이전 076ee97, 헬스체크 정상).
  이후 장 마감 후 15:41→15:46→15:51→15:57→16:02 다섯 차례 재배포(a544f03 → efaf91c →
  af9a0cb → fd4adb8 → **4256105 현재 운영**). 재시작 직후 스크리닝 구간 EGW00201: 8·8·8·3·**0**건.
  원장 EGW00215는 15:41 이후 0건, 토큰 락아웃 0건. 다음 판단 근거는 `[KIS리미터]` 계측 로그.
  ⚠️ 운영 체크아웃이 detached 상태 — PR 머지 후 `git checkout main && git pull --ff-only origin main`
  으로 복귀할 것 (deploy 스크립트는 `git reset --hard`라 그대로 써도 동작은 함).

## 2026-09-03 — fix: 운영 리뷰 — KIS 원장 TR HTTP 500 폭주 원인 제거 + 관측 잡음 4건

오랜만의 운영 점검(2026-09-03 01:30 KST). 봇 정상 가동·테스트 41건 통과였으나
저널 경고 48시간 8,746건 중 8,120건이 `[API] HTTP 500, 1회 재시도`(14일 연속
일 ~4,000건)였고, 그 뒤에 아래 구조적 원인이 있었다.

- **P1 KIS 원장 HTTP 500 폭주** (`kis_kr.py`): `run_portfolio_sync`(30초)가
  잔고+포지션을 같은 원장 TR(TTTC8434R)로 연속 호출 → KIS 원장 서버의 계좌당
  초당 1건 제한(EGW00201 "원장에서 허용 가능한 초당 거래건수를 초과")에 걸려
  30초마다 HTTP 500 → 1초 대기 재시도. 전역 초당 18건 리미터는 이를 못 막는다.
  → `_rate_limit(tr_id)`에 원장 TR(잔고/체결/미체결) 1.05초 간격 강제. 주문 POST
  경로는 미적용(청산 지연 회피). 경고 문구에 `tr_id` + 오류 본문(`msg_cd msg1`)
  포함 — 다음 장애는 로그만으로 호출 주체 식별 가능.
- **P2 모니터링 SQL 오차단** (`monitoring_runner.py`): `-- 주석`으로 시작하는
  체크포인트 SQL 3/12건이 read-only 검사(`^SELECT|WITH`)에 매주 차단되던 문제 →
  선행 주석 줄 제거 후 검사 (`_is_read_only_sql`).
- **P2 pykrx 업종분류 반복 실패** (`sector_momentum.py`): KRX 인증/차단으로
  `get_market_sector_classifications`가 항상 JSON 오류 → 5분마다 재시도하며 pykrx
  내부 stderr 스팸(저녁 배치 시간대 시간당 40건). → 실패 시 6시간 백오프
  (키워드/파일 캐시 매핑은 그대로 동작).
- **P2 종목 마스터 폴백 부재** (`dashboard/data_collector.py`): pykrx 실패 + 캐시
  72h 만료 시 `no valid cache` 경고만 남기던 경로에 FDR `StockListing("KRX")`
  폴백 추가 (`storage/stock_master.py`의 2026-04-21 패턴과 동일).
- **P3 캐시 누적** (`utils/logger.py`): `daily_entry_count_*.json`이 3월분부터
  정리 대상에서 빠져 있던 것 → `cleanup_old_cache` 패턴 추가.
- 회귀 테스트 `tests/test_review_fixes_2026_09.py` 10건 (원장 간격/비원장 무간격,
  SQL 주석 허용·쓰기 차단, pykrx 백오프). 전체 51건 통과.

### 운영 상태 기록 (코드 변경 아님 — 판단 필요)
- **현금 78,238원 (자산의 0.4%)** — 펩트론 087010 120주(`manual`, exit_exempt,
  7/1 진입)가 자산 18.98M의 99.6%. 미실현 **-18.3% (-422만)**, 8/31→9/2 자산
  22.06M→18.98M(-14%). 봇 신규 매수는 7월 이후 구조적으로 불가(8·9월 주문 0건,
  감사 원장 파일 없음). 진화·CF·승격 표본 축적이 모두 이 상태에 묶여 있다.
  코어홀딩 스케줄러는 매일 3회 "빈슬롯 매수 시도(예산 잔여 2.9M)"를 로그하지만
  실제 현금이 없어 항상 0건 — 예산이 equity 기준이라 생기는 잡음.
- 섀도우 승격 현황(실측): 규칙#11 CF 9/20건·r5 56%, 밸류코어 3/8주, 수확 G3
  2/30체결(누적 -3.2R), 팩터 버킷 노출 스냅샷은 포지션 0건이라 전부 0% (8/19의
  "2주 후 재판단"은 판단 불가 → 매수 재개 후로 이월).
- 8/29 토요일 승격 점검·주간 shadow 블록은 저널에 흔적 없음 (8/30 가시성 수정이
  9/2 배포됐으므로 **9/5 토요일 09:30 저널/텔레그램으로 첫 확인**).
- `mcp` 패키지 미설치로 pykrx/naver_search MCP 서버 연결 실패(무시 처리됨),
  KOSPI200 야간선물 -3.49%·실현변동성 45%(×0.55 사이징) 고변동 약세 국면.

## 2026-08-30 — fix: 승격 점검 발송 가시성 — INFO 로그 추가

- 배경: 8/22·8/29 토요일 승격 점검이 "발송됐는지" 저널로 확인 불가 —
  텔레그램 발송 성공 로그가 DEBUG 레벨뿐이고(`telegram.py:82`), 승격점검
  블록도 성공 시 무로그였다. 수동 재발송 테스트로 경로 자체는 정상 확인
  (2026-08-30, send_message → True).
- `kr_scheduler` 승격점검 블록: 발송 완료/실패를 리포트 요약과 함께 INFO
  기록, notifier 부재 시 WARNING, 실행 실패도 debug → **warning** 승격
  (조용한 무동작 재발 방지 — audit/G5_factor에서 반복된 패턴).
- 참고: 토요일 09:30 주간 블록에서 KIS API HTTP 500 반복 관측 (주말 KIS
  점검 시간) — CF 성적표·전문가 calibration의 주말 가격 조회 실패 원인.
  비차단이므로 유지하되, 추후 FDR 폴백 검토 대상으로 기록.

## 2026-08-20 — fix: Codex 소급 교차 리뷰 반영 (P1 4건 + P2 3건)

PR #6~#11 + 승격 점검 브랜치 전체(48023ac..HEAD)를 gpt-5.6-terra/xhigh로
소급 리뷰한 결과 반영 (P0 없음).

- **P1 전략 캡 초과**: 부스트(전략 배율/시즈널리티/conviction)가 개별 상한만
  재클램프하고 전략 배분 잔여 한도를 초과 가능 → 부스트 후
  `_strategy_remaining` 재클램프 추가 (`engine.calculate_position_size`).
- **P1 밸류코어 승격 판정 하방 가드 누락**: §9-3(하위 25% ≥ -15%) 미구현 +
  pooled 평균이 종목 수 많은 주를 과대 가중 → `evaluate_vg_history()` 순수
  함수로 재작성 (주 단위 동일 가중 + 하방 가드 필수 조건화, 테스트 주입 가능).
- **P1 회귀 테스트 부재**: `tests/test_sizing_overlays.py` 신설 (11건) —
  변동성 배율 경계값(하한/노후/NaN), conviction 티어(hold/미승인/미달 포함),
  승격 평가(통과/하방차단/동일가중/포워드창 미달). 전체 41건 통과.
- **P1 팀 문서 모순**: `docs/agents/trading-team.md` — conviction 부스트가
  기존 매수 주문 금액을 조정한다는 부분 승격 사실 명기.
- **P2**: falsy/`or` 기본값 패턴 제거 (team_conviction·factor 스냅샷),
  변동성 캐시 NaN/inf fail-open + `[MIN_MULT, 1.0]` clamp,
  docs/README.md 리서치 인덱스 + system-overview 스케줄러 목록 갱신.

## 2026-08-20 — feat: 섀도우 승격 기준 자동 점검 + 밸류코어 주간 이력 보존

"기준 차면 승격 진행" 요청의 기반 작업 — 승격 판단을 사람이 잊지 않도록
엔진이 매주 토요일 기준 충족 여부를 계산해 텔레그램으로 통보한다
(충족 시 🚀 마커, 승격 실행 자체는 지시 후 진행).

- `shadow_lab.promotion_readiness_report()` 신규 — ① 규칙 #11: CF 표본/r5
  정확도 vs 기준(≥20건/≥55%), ② 밸류코어: 이력 주수 + 8주 도달 시 final 픽의
  20영업일 포워드 초과수익(KODEX200 대비, 평가 ≥6주) 자동 평가.
- `kr_scheduler`: 주간 shadow 리포트 블록에 승격 점검 발송 추가.
- **밸류코어 주간 이력 보존**: 기존엔 `value_growth_shadow.json` 최신 1건만
  덮어써 과거 픽의 포워드 성과 평가가 불가능했다(승격 기준 검증 불능 상태) →
  `value_growth_history/YYYY-WNN.json` 주차별 스냅샷 추가.
- `docs/strategies/value-growth-core-design.md` §9 신설 — 실배분 승격 기준
  명문화 (8주 관측 + 픽 초과수익 + 하방 가드 + 자본/배선 전제, 첫 실배분은
  설계값 절반 4%로 시작).

## 2026-08-20 — feat: 팀 심의 conviction 사이징 부스트 + 검증 규율 명문화 (리서치 후속 #4)

- `src/utils/team_conviction.py` 신규 — shadow 팀 심의의 소프트 연결:
  BUY 승인 + conviction ≥0.90 → 신규 매수 ×1.20, ≥0.75 → ×1.10 (**부스트 전용**,
  mtime 캐시로 핫패스 I/O 최소화, `TEAM_CONVICTION=0` 비활성).
  CF 실측(표본 47건)상 HOLD 차단 후보가 5일 평균 +6.31% — 차단/감액 방향은
  손해로 판명되어 역방향(증액)만 연결. 주문 권한 부여 아님 (±20% 배율).
- `engine.calculate_position_size`: 변동성 타게팅 직후 부스트 적용 (상한 재적용).
- **규칙 #11 승격 기준 명문화** (`default.yml` 주석): CF 표본 ≥20건 + r5 방향
  정확도 ≥55% → shadow_mode false 전환 검토 (현재 9건/56% — 표본 부족).
- **검증 규율 명문화** (`docs/evolution/evolution-system.md`): 전략 승격/폐기
  최소 표본 60거래일+30건, LLM 오염 방어(컷오프 이후 구간), 분기 총괄 A/B,
  게이트 승격은 CF 표본 기반.

## 2026-08-20 — feat: 보유 종목 DART 공시 실시간 경보 (리서치 후속 #3)

- `kr_scheduler.run_dart_alert_scheduler` 신규 — 장중~장후(08:00~16:00) 10분
  주기로 **보유 종목**의 당일 신규 위험 공시를 감지해 텔레그램 즉시 경보.
  기존 DartChecker 키워드 분류(BLOCK: 유증·감자·소송 등 / WARNING) 재사용,
  일중 (종목,제목) dedup, 경보 전용 — 자동 매도 없음 (관측 후 승격).
- `dart_checker.check_disclosures`에 `use_cache` 파라미터 추가 (폴러는 30분
  캐시 우회 — 경보 지연 방지).
- 참고: 리서치 #2(수급 팩터)는 감사 결과 **기구현 확인**으로 스킵 —
  supply_trend.py(외국인/기관 연속 순매수 streak·가속), 수급누적 가점(+15),
  크로스검증 규칙 2(동시 순매도 차단)가 이미 커버. SEPA는 RS등급(상대강도)
  기반이라 잔차 모멘텀 취지도 반영돼 있음.
- 문서: docs/integrations/external-apis.md DART 섹션.

## 2026-08-20 — feat: 조건부 변동성 타게팅 사이징 오버레이 (리서치 후속 #1)

`docs/research/ai-trading-research-2026-08.md` 적용 1순위. 모멘텀 계열 전략의
신규 매수 사이징에 KOSPI 실현변동성 기반 축소 배율 적용.

- `src/utils/volatility_targeting.py` 신규 — KOSPI 20일 실현변동성 > 25%
  (전체 거래일의 ~11% 극단 국면)일 때만 모멘텀 계열(sepa/gap/momentum/vcp)
  매수 사이즈 ×(25/vol), 하한 0.4. 축소 전용, 캐시 노후 시 fail-open.
- 검증 (KODEX200 2015~2026.08, shift(1) 룩어헤드 방지): 바이앤홀드 Sharpe
  0.721/MDD -40.8% → 채택안 0.787/-34.8% (CAGR 15.6→13.5%). **주의: 고변동
  국면은 평균 수익이 오히려 높고(반등 포함) 꼬리만 2배 나쁨 — 논문 임계(18%)
  그대로면 CAGR 희생 과다라 25%로 상향** (데이터 근거 조정).
- 일수익률 |12%| 초과 이상치 제외 — FDR 069500에서 +24.2%/일 오염 실측.
  KS11 차단 시 KODEX200 폴백.
- `engine.calculate_position_size`: 시즈널리티 직후 배율 적용.
  `kr_scheduler.run_vol_targeting_scheduler` 신규 (매 거래일 08:30 캐시 갱신).
- 참고: 배포 시점 실측 변동성 75~94%(8월 급변동 장세) — 가동 즉시 ×0.40 적용됨.
- 문서: CLAUDE.md 오버레이 섹션, docs/risk/risk-and-exit.md.

## 2026-08-19 — fix: 6월 손실 부검 후속 T1~T3 (갭 관통 봉인 + 워치독 + 규칙 3-4 교체)

6월 실현손실(-148.6만) 전수 부검 결과의 구조적 결함 수정 3건.
부검 핵심: 손실은 14개 거래(17%)에 집중, 나머지 83%는 +56.4만 흑자.
최대 원인은 미문서화 상태였던 core_holding 결함(-117만)으로 알려진 두 사고
(-44.8만)보다 컸음. 상세 분석은 아래 각 항목 및 docs 참조.

- **T1** `kr_scheduler.run_core_rebalance_scheduler`: 코어홀딩 빈슬롯 매수
  15:00~15:10 윈도우 제거 — 6/5·6/8 종가매수 3건이 익일 갭하락으로 손절선(10%)
  관통(-15.9~-19.2%, 합계 -772k). 종가 진입 금지, 오전~13:30 윈도우만 사용.
- **T2** `kr_scheduler` 저녁 품질검증 잡: 손절선 초과 방치 워치독 신설 —
  미실현 -12% 미만 포지션 감지 시 WARNING + 텔레그램. 6월 sync_detected 급증
  (5월 3건→13건, 코어 2건 5~13일 방치) 재발 감시. 근본 원인(재시작 등록 누락·
  코어 파라미터 소실)은 8월 초 exit_manager 보강으로 기해소 확인.
- **T3** `cross_validator`: 규칙 3-4(gap_and_go 14:30+ 진입 일 2건 캡) **폐지** —
  부검 실측: 14:30+ 진입 5건은 +138k 흑자, 실제 사고(6/11)의 진입은 이틀 전
  오전. 대체: `kr_scheduler`에 **갭EOD 가드** — 15:10 이후 손실(<0%) 상태인
  gap_and_go 포지션 장마감 전 청산 (손실 오버나잇 금지, 수익 포지션은 허용,
  테마EOD와 동일 패턴/pending 등록 포함).
- **리서치**: `docs/research/ai-trading-research-2026-08.md` 신설 — 2024~26
  AI/LLM 트레이딩 문헌 조사 (실증 유효: 변동성 타게팅·수급/잔차 모멘텀·공시
  텍스트 해석 / 무효: 토론 구조 알파·고회전 센티멘트. 적용 Top 5 + 금지 6항).
- 문서: `docs/strategies/kr-strategies.md`(코어 종가매수 금지·갭EOD),
  `docs/risk/risk-and-exit.md`(워치독·규칙 3-4 폐지).

## 2026-08-19 — chore: Manus API 라우팅 비활성 (구독 해지)

- `config/default.yml`: `llm.manus.enabled: false` — Manus 구독 해지에 따라
  배치 LLM 라우팅 중단. 거래 복기(trade_review)·전략 진화(strategy_analysis)는
  기존 API 경로로 회귀: **OpenAI gpt-5.6-sol primary → Gemini 3.1 Pro 폴백**
  (llm.py TASK_CONFIG 기본 체인, 코드 변경 없음 — enabled 플래그가 라우팅 전체를 게이트).
- `manus_client.py`·allowlist 코드는 보존 (재구독 시 enabled만 복원).
- 문서: CLAUDE.md LLM 모델 표·환경변수(MANUS_API_KEY 미사용 표기),
  `docs/integrations/external-apis.md` 비활성 배너.

## 2026-08-19 — chore: 섀도우 관측 전수 점검 후속 (LLM Shadow 비활성 + 팩터 노출 스냅샷)

운영 서버(Lightsail) 섀도우 9개 항목 전수 점검 결과의 후속 조치.
핵심 발견: **8월 매수 주문 0건** (주문가능금액 78,238원, 완전 투자 상태) —
팩터 버킷 초과 로그 0건·규칙 #11/#12 hit 정체·audit 원장 공백은 전부 이것이 원인
(버그 아님).

- `config/default.yml`: `openai_model_light_shadow: ""` — LLM Shadow A/B 비활성화.
  shadow는 primary가 OpenAI light(gpt-5-mini)일 때만 발화하는데, light 작업
  primary는 Gemini Flash이고 배치 작업은 Manus API(8/5)로 이관되어 8/3 이후
  표본 0건. 휴면 설정 정리 (재개 시 발화 조건 재설계 필요).
- `src/core/engine.py`: `RiskManager.log_factor_exposure_snapshot()` 신규 —
  팩터 버킷별 노출(used/cap %)을 `~/.cache/ai_trader/factor_exposure_log.jsonl`에
  일일 기록. 초과 이벤트(G5_factor)는 매수 신호가 있어야만 평가되므로
  "초과 0건"과 "표본 부재"를 구분 못하는 관측 공백을 보완.
- `src/schedulers/kr_scheduler.py`: 저녁 품질검증 잡(counterfactual 갱신 직후)에서
  위 스냅샷 호출. 실패는 삼킴 (매매 비차단).
- `factor_budgets.enforce` 승격 **보류**: 예정(2주 관측)대로면 이번 주 승격이나
  표본이 없어 근거 부족 — 스냅샷 2주 축적 후 재판단.
- 문서: `CLAUDE.md` 섀도우 관측 현황표(9개) 신설, `docs/risk/risk-and-exit.md`
  스냅샷 항목 추가.

## 2026-08-19 — feat(dev): Codex 교차 리뷰 스크립트 + 저장소 정리

- `scripts/dev/codex_review.sh` 신규: Claude Code가 구현한 feature 브랜치를 Codex가
  읽기 전용 샌드박스에서 교차 리뷰(`codex exec --sandbox read-only review --base main`).
  P0/P1/P2 분류, 절대 금지 패턴·Decimal 규칙·문서 동반 갱신 점검을 프롬프트로 강제.
  `--uncommitted` 모드, `QWQ_REVIEW_BASE`/`QWQ_REVIEW_CODEX_BIN` 재정의 지원.
  `main`에서 branch 리뷰 시도 시 거부(fail-closed).
- `tests/dev/test_codex_review.py` 신규 (5건): Codex 미설치 거부 / main 리뷰 거부 /
  read-only·--base 인자 검증(stub) / --uncommitted 통과 / 알 수 없는 옵션 거부.
- `docs/operations/local-development.md` 9절, `AGENTS.md`에 교차 리뷰 절차 문서화.
- `.gitignore`에 `.claude/worktrees/` 추가, 병합 완료된 `.worktrees/` 3개 제거.
- CHANGELOG 소급 기재: 아래 PR #3·#4 항목 (병합 당시 누락).

## 2026-08-19 — fix(deploy): 배포 실패 전파·자동 롤백 강제 (PR #4)

- `scripts/deploy/remote_deploy.sh`: `set -e`가 함수 호출 문맥에서 무효화되어 서버
  테스트 실패가 배포 실패로 전파되지 않던 셸 동작 결함 수정 — `apply_target()`의
  각 단계(`git reset`/의존성/검증/재시작)가 `|| return`으로 실패를 명시 반환.
- 대상 적용 후 실패 시 이전 SHA로 자동 롤백(의존성·서비스 복구 포함), 롤백도
  실패하면 `[긴급]` 경고와 함께 exit 2.
- `tests/deploy/test_deploy_scripts.py`: 검증 실패 시 이전 SHA 복귀 회귀 테스트 추가,
  서버에 전역 Codex가 설치된 환경에서 깨지던 부트스트랩 테스트 격리.

## 2026-08-19 — feat(deploy): Lightsail 안전 배포 워크플로 (PR #3)

- `scripts/deploy/deploy_lightsail.sh` 신규: WSL에서 수동 시작하는 배포 실행기.
  로컬 `main`=`origin/main` 일치 확인 후 `origin/main` SHA를 고정해 서버에 전달.
  기본은 읽기 전용 점검(`--check`), `--deploy`일 때만 변경.
- `scripts/deploy/remote_deploy.sh` 신규: 서버 측 실행기 — `flock` 동시 배포 잠금,
  작업 트리 청결 검사, 대상 SHA 적용, 의존성 동기화, 전체 저장소 검증,
  `qwq-ai-trader.service` 재시작, `/api/health` 확인.
- SSH 개인키는 로컬 WSL에만 보관(기본 `~/.ssh/lightsail_qwq`), GitHub에 저장하지 않음.
- `docs/operations/lightsail-deployment.md` 신규, `docs/README.md` 인덱스 연결.

## 2026-08-19 — ci: GitHub PR 품질 관문 추가

- `.github/workflows/verify.yml`: `main` PR/push에서 Python 3.12 환경을 준비하고
  `scripts/dev/verify.sh`를 실행하는 읽기 전용 `verify` job 추가.
- 동일 PR의 이전 실행 자동 취소, 15분 timeout, pip cache 적용.
- 운영 secret, SSH, systemd, 주문 및 배포 경로는 workflow에서 사용하지 않음.
- `docs/operations/github-quality-gate.md`: 실패 확인·재실행과 `main` 보호 설정 문서화.

## 2026-08-19 — feat(dev): WSL 로컬 개발 Control Plane 구축

운영 서버에서 직접 개발하던 흐름을 WSL2의 로컬 작업본과 feature 브랜치 기반
PR 흐름으로 분리했다. 이번 변경은 개발환경만 다루며 GitHub CI, Lightsail 배포,
운영 systemd 설정은 변경하지 않았다.

- **에이전트 안전 경계**: `AGENTS.md`에 `CLAUDE.md` 우선 참조, 명시되지 않은
  실거래·운영 SSH·`systemctl`·배포 금지, 테스트와 문서 동반 규칙을 추가.
- **재실행 가능한 준비 명령**: `scripts/dev/bootstrap.sh`가 Python 3.11+, Git,
  Node/npm, GitHub CLI, Claude Code, Codex의 실제 실행 가능 여부를 검사하고 기존
  `venv`와 `.env`를 보존한 채 의존성을 설치.
- **단일 검증 명령**: `scripts/dev/verify.sh`가 Git 추적 Python 문법 검사,
  `tests/` pytest, 개인키·AWS 키·GitHub 토큰 패턴 검사를 순서대로 수행. `.env`,
  SSH, systemd, 주문 스크립트는 호출하지 않음.
- **TDD 검증**: `tests/dev/test_bootstrap.py`, `tests/dev/test_verify.py`에 Python
  버전 경계·도구 누락·환경 보존·문법 실패·pytest 실패·비밀 감지 테스트 추가.
- **안전한 설정과 문서**: 비밀값이 비어 있는 `.env.example`과
  `docs/operations/local-development.md`를 추가하고 `docs/README.md`에 연결.
- 검증: `bash scripts/dev/verify.sh` — 21건 통과, 비밀정보 의심 패턴 없음.
  의심 항목 발견 시 값은 숨기고 파일명만 출력하는 회귀 테스트 포함.

## 2026-08-16 — fix(strategy): 수확 shadow 주간 리포트 무소식 문제 (관측 가능성)

토요일 09:00 리포트가 `if _hs_rs:`(주간 청산 ≥1건)일 때만 발송돼, 청산 0건인
동안은 **아무 것도 오지 않았다**. 사용자 입장에서 "표본이 아직 안 쌓인 것"과
"스캐너가 멈춘 것"이 똑같이 침묵으로 보이는 상태 — 8/15 리포트 미발송이 실제
사례였다(정상 동작이었으나 확인에 로그 조회가 필요했음).

- **`harvest_shadow.weekly_progress(now=None)` 신규**: 항상 요약 문자열 반환.
  누적 체결 수(30 게이트 진행률)·보유·대기·금주 성과·**최근 스캔일 stale 가드**
  (3일 초과 또는 기록 없음/파손 시 ⚠️). 리포트가 항상 오게 되므로 스캐너 정지를
  본문에 명시해야 한다.
- **`kr_scheduler`**: 인라인 집계 30줄 → `weekly_progress()` 호출 3줄로 축소.
  스케줄러가 원장 포맷을 알 이유가 없고, 인라인이면 이번에도 테스트 불가였다.
- 기존 코드가 누적을 계산하지 않으면서 "※ G4 승격 기준: 누적 30체결"을 안내하던
  불일치도 해소 (이제 실제 누적 표시).
- 테스트 3건 추가 (총 12건): 청산 0건 발송 / stale 경고(오래됨·기록 없음) /
  누적↔금주 7일 창 분리 + 깨진 원장 줄 무시.
- 검증: pytest 12건 통과, 실제 상태 파일 렌더링 확인(`진행 0/30체결 · 보유 2 ·
  대기 0 / 금주 청산 없음 / 최근 스캔 2026-08-14`), 재시작 정상(traceback 0).

## 2026-08-16 — test(strategy): 수확 shadow — Codex 이월 조건 #1·#3 해소

G3 조건부 승인의 미이행 항목 2건을 테스트로 마감. 그간 검증은 실데이터 스모크
1사이클 + py_compile뿐이었고, 저장소에 `tests/` 디렉토리 자체가 없었다.

- **전제 리팩토링** (`src/strategies/harvest_shadow.py`): 청산 판정이 `_run()`
  안에 인라인이라 검증 불가 → 1봉 판정만 순수 함수 `exit_step(pos, bar)`로
  추출. 동작 동치(호출부 1곳), `pos`의 runner·stop in-place 갱신 계약 불변.
- **`tests/test_harvest_shadow.py` 신규 (9건)**:
  - 조건 #1 청산 parity (6건) — shadow 증분 청산 vs 백테스트 `simulate_exit`
    일괄 청산을 1e-9 이내 대조. 손절·갭관통·채널이탈·runner 승격 골든 케이스
    + **무작위 경로 200개**(고정 시드) + 미청산 시 보유 유지·stop 역행 없음.
  - 조건 #3 실주문 불가 (3건) — 도달 가능 파일 전부(shadow + importlib로 로드
    하는 backtest_t1_gate) AST 파싱, 금지 임포트(broker/execution/exit_manager/
    risk/engine/order/kis 등, 지역 임포트 포함)·주문성 호출명 스캔 + 원장
    `execution_mode="shadow"` 표식 확인. 기존엔 "그런 코드가 없다"는 구조적
    근거뿐이었다.
- **변이 테스트로 실효성 역검증**: 채널 승급 계수 0.999→0.995 / runner 임계
  1.30→1.50 / 갭관통 체결가를 손절선으로 / 브로커 임포트 추가 — 4종 전부 검출.
- 잔여 이월 조건 3건(#2 3파일 트랜잭션성·#4 장중 실측·#5 exit policy 필드)은
  G4 실시간 승격·엔진 병합 시점 과제로 유지.
- 검증: py_compile, pytest 9건 통과, 재시작 정상(traceback 0, shadow 스케줄러
  기동 확인). G4 표본 현황 — 가상 보유 2건, 청산 0건(0/30).

## 2026-08-13 — feat(strategy): 비대칭 수확 G3 — 독립 shadow 실행기 가동

G1·G2 백테스트 통과(진입 B +0.375R, 채널 청산 OOS +0.828R vs 엔진 청산 기각)
후 Codex 협의 반영 구현. **실전 경로 완전 분리** — Codex 최대 우려(경로 오염)
원천 제거: 엔진·exit_manager·risk·position_ledger 무접촉, 주문 구조적 불가.

- **`src/strategies/harvest_shadow.py` 신규**: 매 거래일 08:40, FDR 전일 확정
  일봉 기준 지연 판정. D0 감지(체제 게이트 포함) → D1~D3 상태기계
  (pending.json — detected_date/trigger/val_med20/attempts/status, Codex 조건 3)
  → 가상 체결 → -4% 손절+채널 트레일링 청산 → 전용 shadow ledger
  (조건 2 — 실원장 분리, execution_mode=shadow 명기).
- **정의 단일 원천** (조건 4): 백테스트 모듈(backtest_t1_gate.py)의
  prep/상수를 importlib로 직접 재사용 — 백테스트-실행 정의 불일치 차단.
- kr_scheduler `run_harvest_shadow_scheduler` 태스크 등록 (실전 접촉은 이것뿐).
- is_core 논쟁·피라미딩 리스크 게이트(조건 1·5)는 G5 승격 전 결정으로 이연
  (shadow는 엔진 미접촉이라 해당 없음 — 설계 문서 §7에 기록).
- 검증: 실데이터 스모크 1사이클 (397종목 로드·D0 2건 감지·pending 등록),
  py_compile, 재시작 정상 (스케줄러 기동 로그 확인).

## 2026-08-11 — feat(data): 공시 피드를 매매 LLM 보조 컨텍스트로 확장 (사용자 요청)

아침 브리핑 전용이던 AIK 공시 피드를 종목 단위 보조 소스로 확장.

- **`disclosure_feed.py`**: 종목별 메모리 캐시(TTL 6h) + 동기 getter
  `get_symbol_disclosure_context(code)` (validate 계열이 동기라 async 갱신
  `refresh_disclosure_cache`와 분리 — 배치 스캔 시 갱신). 캐시 미적재 =
  빈 컨텍스트 fail-open.
- **크로스검증 `llm_second_check`**: 프롬프트·적대검증 extra_ctx에
  "최근 공시 (보조 참고)" 한 줄 — 유형·중요도·장구분·일자.
- **배치 LLM 랭킹(Gemini)**: 후보 라인에 `| 공시: [...]` 태그.
- 원칙 유지: **LLM 참고용 한 줄만 — 점수·차단에 직접 사용 금지** (T+1 보조
  소스). 실 엔드포인트 셀프체크 385건 캐시·getter·TTL no-op 통과, 재시작 정상.

## 2026-08-11 — feat(data): 아침 브리핑에 공시 요약 섹션 (AIK Stock Data)

GeekNews 소개 서비스(aikstockdata.com) 검토 후 사용자 승인분만 적용.

- **`disclosure_feed.py` 신규**: 공개 JSON(무키) 공시 피드에서 최근 2일
  중요도 상위 5건 요약 — 유형 라벨·장구분 포함. 개인 운영 무료 서비스라
  **fail-open** (실패 시 빈 문자열, 브리핑 섹션 생략, 매매 비영향).
- **아침 브리핑(07:30 슬롯)**: 섹터 동향 아래 "최근 공시 (중요도 상위)" 섹션.
  뉴스 큐레이터에 없던 공시 스트림 공백 보완.
- 미채택: 시세(T+1 — KIS 실시간 보유), stock master 폴백(1,463종목 커버 부족),
  MCP(봇 무관). 매매 판단 경로 연결 금지 조건 문서화 (external-apis.md).
- 검증: 실 엔드포인트 셀프체크 (실데이터 5건 포맷 확인), py_compile, 재시작 정상.

## 2026-08-11 — fix(harness): 최종 리뷰 2차 — Codex 보류 판정 블로커 2건 해소

diff 원문 기반 Codex 재심(1차 반영분 0ce5ce6에 대해 "보류" 판정) 블로커 수용:

- **블로커 #1 (allowlist 반전)**: 게이트 skip 시 source 무관 **전면 fail-closed**
  — 기존 "weakness/llm만 차단"은 rule·수동·오타 source가 무검증 적용되는 구멍.
  유일한 예외는 사람이 명시적으로 게이트를 끈 경우(`EVOLUTION_BACKTEST_GATE=0`,
  enabled=False — 무검증 진화를 선택한 인간 의도)뿐. 게이트 객체 미주입도
  source 무관 기각. 효과: gap_and_go/theme 등 백테스트 미지원 전략의 내장 rule
  min_score 자동 변경이 이제 기각됨 (candidates.jsonl에 기록되어 토요일 가시화
  — 과거 오염 결정 7건 다수가 바로 이 무게이트 경로였음).
- **블로커 #2 (LessonStore 동시성)**: `threading.Lock`으로 upsert/curate 뮤테이션
  직렬화 + writer별 고유 임시 파일(pid+uuid) — 고정 .tmp 경쟁·lost update 제거.
- 수정 중 자체 P0 1건: upsert lock 리팩토링이 dangling except를 남김 → 즉시 정리
  (curate lock 재들여쓰기 포함).
- Codex "확인 불가" 4항목 실측 완료: trailing_stop_pct 백테스트 소비(line 132·135),
  applied_date 상시 세팅(618·985), _pen 주입 반영 스모크, malformed tail 방어.
- 검증: 스토어 회귀(중복 병합·활성 전이·재로드·tmp 잔존 없음), evolver 소스
  계약 assert, py_compile, 재시작 정상.

## 2026-08-10 — fix(harness): 최종 통합 리뷰 반영 — Codex 교차 리뷰 확정 4건

Codex 정적 리뷰(P0 3·P1 12·P2 5) 전건을 실코드 대조 검증 — 확정 4건 수정,
기각 11건은 실코드로 반증 (예외 격리·중앙 바운드·async 처리 등 기구현 확인).

- **P0-1+P1-5 (보상 해킹 잔여 구멍)**: 게이트가 미지원 파라미터로 skip 시
  **기계 생성 제안(weakness_miner/llm)은 fail-closed 기각** + 후보 원장 기록.
  검증 불가 표면을 기계가 여는 경로 차단. 내장 rule의 skip 허용은 기존 동작
  유지 (변경 시 gap_and_go 등 미지원 전략 진화가 멈춤 — 별도 결정 사항).
- **P0-3**: lessons.json 저장을 temp+os.replace 원자 교체로 — 저장 중 종료 시
  진실 원천 파손 방지.
- **P1-8**: gate_replay `gate_correct` → `directional_agreement` +
  `usage: diagnostic_only` — pit=false 사후 재생을 예측력 증명으로 오용 금지.
- **P2-4**: weakness_miner 공개 API (`classify_position_record`,
  `PATTERN_MECHANISM`) — position_ledger의 private 결합 해소.
- 미채택 (근거와 함께 기각): P0-2 fill 경로 예외 전파(이미 try/except 격리),
  P1-10 토요일 블로킹(전부 async/to_thread), P1-6 바운드 국소성(_clamp_value
  중앙 공유), P1-1 부분기록(malformed tail skip 기존) 등.
- 장기 과제로 이관 (Codex 지적 타당하나 현 규모 초과): 게이트 enum 반환 계약
  전면 개편, evolvable 파라미터 단일 registry, lesson 이벤트 스풀 분리,
  PIT manifest — harness-evolution-design.md 후속 섹션 참조.

## 2026-08-10 — feat(harness): 하네스 Phase 3 — bounded 확장 (전부 shadow/계측)

- **PIT 유니버스 스냅샷**: `batch_analyzer._save_pit_snapshot` — 매 스캔일
  스크리닝 유니버스를 `pit_universe/YYYY-MM-DD.json`으로 동결 (하루 1회).
  생존편향 없는 백테스트의 전제 — 커버리지 축적 후 gate/replay가 소비 예정.
- **validator 감점 폭 외부화**: `CrossStrategyValidator(rule_penalties=)` +
  `_pen()` 헬퍼 — 6개 비안전성 감점(장초반8/SEPA추격10/RSI5/수급10/급등추격15/
  적자고PBR10)을 `default.yml validator.rule_penalties`로 이동 (기본값 동일 —
  동작 불변). 안전성 규칙(차단·킬스위치)은 영구 하드코딩. 자동 진화는
  장기 shadow 후에만 (설계 §3).
- **`shadow_lab.py` 신규** (관측 전용, 주문·설정 불변):
  ① 전문가 calibration — 전문가별 regime_bias의 5거래일 방향 적중률
  (KODEX200 기준, 가중 자동 조정의 전제 데이터)
  ② bandit shadow — 원장 기반 Thompson 샘플링 배분 제안 (일 단위 seed 재현성)
- **REGIME_EXIT shadow 제안**: 체제별 이익반납 패턴(n≥5) → 텔레그램 제안만.
- **토요일 "주간 shadow 리포트"** 텔레그램 신설 (3종 통합).
- 자체 리뷰 P0 수정: `_pen` 도입 편집이 validator `__init__` 후반부(통계·LLM
  한도·패널 캐시 초기화)를 unreachable로 만들던 문제 — 즉시 원복 후 재배치.
- 검증: validator 스모크(기본값/오버라이드/미지 키), bandit 합성 원장
  (75% 전략에 93% 제안), py_compile 6파일, 재시작 정상.

## 2026-08-10 — feat(wiki): 하네스 Phase 2 — Wiki ACE 격상 (정규화 lesson store)

- **`lesson_store.py` 신규**: 정규화 교훈 저장소 — `wiki/lessons.json`이
  진실 원천, Markdown 위키는 projection. identifier =
  pattern|mechanism|전략|체제|v1 (자유문장·종목명 금지). 결정론 dedup
  (동일 키 = 근거·통계만 병합, 설명 재작성 없음 — context collapse 방지).
  지지/반례 evidence 롤링 50, confidence = 0.3 +0.06/지지 -0.1/반례.
- **ACE 역할 배선**:
  Generator — `position_ledger._finalize`가 확정 포지션을 weakness_miner
  분류기로 결정론 분류 → 교훈 후보 등록 (LLM 무관).
  Reflector — 토요일 weakness 집계로 표본·효과크기 갱신.
  Curator — `curate()`: candidate(n<5)→active(n≥5)→deprecated(60일 무보강).
  삭제 없음 (반례 보존).
- **소비**: `trade_wiki.query()`에 active 교훈 추가 — 크로스검증·리밸런스
  LLM 컨텍스트에 검증자 기반 구조화 교훈이 자유 문장보다 우선 공급.
- 팩터 예산 shadow 승격 판단은 관측 대기 (8/24 체크포인트).
- 검증: 스토어 셀프체크 (중복 근거 병합·상태 전이·재로드 영속성·컨텍스트
  필터), py_compile 4파일, 재시작 정상.

## 2026-08-10 — feat(evolution): 하네스 Phase 1 — weakness_miner + 게이트 반사실 재생

- **`src/analytics/weakness_miner.py` 신규**: 원장 확정 레코드의 검증자 기반
  실패 군집화. 2층 구조 — 결정론 cohort(전략×진입체제×패턴) + verifier 판정
  (exit_profit_giveback/fast_stop_cluster/slow_bleed/data_quality). LLM 무관.
  severity(손실합)·recency 별도 축 (빈도 편향 방지, Codex 보완). 표본 3 미만
  미확정, `failures.jsonl` 주간 스냅샷 (일일 트리거 조회는 persist=False).
- **원장 진입 체제 캡처**: `position_ledger.on_buy(regime=)` +
  engine 훅에서 `_market_regime` 전달 — cohort 축 완성.
- **evolve() 3.5단계**: `_find_weakness_trigger()` — 최상위 실패 패턴
  (recent·표본5+)을 bounded 제안 1건으로 변환. 매핑 2종만:
  entry계열→min_score+5 (게이트 검증 가능 전략 한정), exit계열→trailing-0.5
  (신규 바운드 2.0~8.0). 내장 규칙보다 후순위, LLM 자유 제안보다 선순위.
  최근 14일 기각 이력 재시도 차단 (보상 해킹 방어). trigger_failure_ids가
  후보 원장에 연결.
- **`gate_replay.py` 신규**: 만기(future_eval_due_at) 후보의 사후 반사실 재생
  — 결정 이후 구간 A/B 백테스트로 게이트 판단의 방향 적중 여부(calibration)
  축적. 회당 최대 2건, pit=false 명시 (Phase 3 PIT 후 개선).
- **토요일 배선**: 약점 마이닝 요약 + 게이트 재생 결과 텔레그램.
- **P1 (자체 리뷰)**: PARAM_MAP에 전체 전략명 별칭 6키 추가 — 원장 전략명
  (sepa_trend 등)으로 제안 시 게이트 skip→무검증 적용되던 구멍 봉쇄.
- 검증: weakness_miner 합성 원장 셀프체크 (4패턴 분류·severity 정렬·소표본
  보류·top_failure 임계), 게이트 별칭 3케이스, py_compile 6파일, 재시작 정상.

## 2026-08-10 — feat(evolution): 하네스 Phase 0 — 오염 지표 감사 + 진화 후보 불변 원장

하네스 설계(harness-evolution-design.md) 승인 후 Phase 0 착수 (사용자 "가보자~").

- **`candidate_ledger.py` 신규**: evolve()의 모든 후보 결정을
  `~/.cache/ai_trader/evolution/candidates.jsonl`에 append-only 기록
  (applied/rejected_by_backtest/gate_error/rollback/keep). 기존엔
  `total_rejected_by_backtest` 카운터만 남아 기각 상세가 소실됐음.
  candidate_id = sha1(파라미터|old|new|적용일) — rollback/keep이 applied와
  동일 ID로 연결돼 생애주기 추적 가능 (자체 리뷰 P1 수정).
  기각/적용 건은 `future_eval_due_at`(+28일) — Phase 1 반사실 재생 예정일.
- **`scripts/audit_metric_contamination.py`**: 과거 오염 지표 감사 (일회성,
  재실행 안전). 결과: **진화 결정 7건 전부 v1_event(분할익절 부풀림) 지표 기반**
  → `metric_contamination_audit.json` 불변 기록 + **Wiki 전략 페이지 7개에
  경고 배너 삽입** (weekly rebalance LLM이 부풀린 승률을 그대로 소비하지
  않도록 — frontmatter는 불변, 마커 주석으로 idempotent).
  상태 파일 인라인 태깅은 하지 않음 (로더가 미지 필드 폐기 → 저장 시 소실).
- 검증: 원장 셀프체크(3이벤트·decision_type·due date·ID 연속성), 감사 재실행
  idempotent(배너 0개 추가), py_compile, 재시작 정상.

## 2026-08-10 — docs(architecture): 하네스 엔지니어링 적용 설계 (Claude+Codex 협업)

Lilian Weng "Harness Engineering for Self-Improvement" (2026-07-04) 프레임워크를
현 시스템에 대조·적용한 설계 문서 (`docs/architecture/harness-evolution-design.md`).

- 현황: Self-Improving 3단계 중 ②bounded 제안·③백테스트 게이트는 이미 모범적,
  **①약점 마이닝(검증자 기반 실패 군집화)이 최대 갭**.
- 기존 인식 정정: evolve() 호출 경로는 존재 (kr_scheduler 20:30) — 실제 단절은
  LLM 자유서술 복기가 진화 규칙 트리거의 구조화 입력으로 연결되지 않는 것.
- 핵심 설계: weakness_miner(2층: 결정론 cohort + verifier 판정), 진화 후보·기각
  불변 원장 + 사후 반사실 calibration, Wiki ACE 격상(정규화 lesson store +
  결정론 dedup + Reflector), 편집 표면 정책(REGIME_EXIT_PARAMS 1순위,
  프롬프트·게이트·kill switch 영구 금지).
- 로드맵 4페이즈: 측정 신뢰성(+과거 오염 지표 감사) → 실패 분류 → 기억 구조화 →
  bounded 확장 (point-in-time이 표면 확장의 전제).
- 하지 말 것 8항 합의 (Meta-Harness·프롬프트 자동 진화·evolutionary search 등).
- 문서만 — 코드 변경 없음. 사용자 승인 후 Phase 0 착수.

## 2026-08-10 — fix(experts): sector_council 정성 점수 ±50 클램프 (이중 계산 완화)

사용자 제보(반도체 -88 vs 미장 반도체 호조 괴리)로 검증한 결과:

- 정량 축은 정확 — KODEX 반도체(091160) 실측 20일 -26.39% (146,380→107,750원,
  KIS 일봉 재계산 일치). 괴리의 1차 원인은 설계상 미장 신호 미입력 (KR 전용 점수).
- **결함**: 정성 축(Perplexity)이 프롬프트의 "주가 등락 채점 금지" 규칙을 무시하고
  급락 자체를 -70으로 채점 → 정량 -100과 **이중 계산**되어 -88로 증폭
  (재료 기준이면 -60대 중반). 철강·IT·증권 reason도 가격 서술로 동일 위반.
- **수정 (A안, 사용자 선택)**: `_fetch_qual_signals` 파싱 시 정성 점수를
  ±100 → **±50 클램프** — 최종 영향 폭 ±20(×0.4)으로 제한. LLM이 규칙을
  어겨도 이중 계산 피해가 절반 이하.
- 기각 대안: B) 프롬프트 few-shot 보강 (LLM 준수 불확실), C) 현행 유지.

## 2026-08-08 — feat(risk): 팩터 버킷 위험예산 도입 — shadow 관측 모드 (Codex 로드맵 Phase 2 착수)

상관 전략 묶음(추세/퀄리티/역추세)의 총 노출을 팩터 단위로 캡하는 상위
게이트. 개별 전략 캡(G5_budget)의 합(trend 75%)만큼 동시 만석되는 것을 방지.

- **`RiskConfig.factor_budgets`** 신규 필드 + `_build_risk_config` 배선 +
  `default.yml risk.kr.factor_budgets` (trend 65% / quality 20% / reversion 10%)
- **`engine.RiskManager._check_factor_budget()`**: 버킷 전략들 시장가치 합 ≥
  캡이면 사유 반환. on_signal G5_budget 직후 검사 — **enforce=false(현재)면
  shadow 로그만** 남기고 통과, true면 G5_factor 차단 + 시그널 로그 기록.
- fail-open 설계: 설정 부재/오류 시 통과 (개별 캡이 1차 방어선인 관측용
  상위 캡이므로 — 안전자산 루프 fail-closed 교훈과 반대 방향이 맞는 케이스).
- 승격 경로: 2주 shadow 관측(모니터링 체크포인트 등록) → 캡 확정 → enforce.
- 검증: 합성 포트폴리오 셀프체크 5케이스(정확 도달 차단·미달 통과·미소속
  통과·quality 캡·설정 부재 fail-open) 통과, py_compile, 재시작 정상.
- **이로써 2026-08-08 Codex 후속 백로그 4건 전부 완료** (TCA → Swing 오버레이
  → US 원장 훅 → 팩터 위험예산).

## 2026-08-08 — feat(analytics): US 포지션 원장 훅 배선 (Codex 후속, 백로그 완료)

KR과 동일한 포지션 단위 성과 원장을 US 체결 경로에 배선.

- **`us_scheduler.py _on_order_filled()`**: BUY(전략/이름/섹터 세팅 후)·SELL
  (TradeResult 직후) 지점에 `get_position_ledger("US")` 훅 —
  `position_ledger_us.jsonl` / `position_ledger_open_us.json` 축적 시작.
  US는 zero-commission이라 fee=0.
- 한계 (의도): 체결 간주(assumed fill·포트폴리오 기반 감지) 경로는
  `_on_order_filled`를 타지 않아 미기록 — 수량 불일치 발생 시 원장이
  unreliable 처리해 통계에서 자동 배제 (KR 리뷰 P1과 동일 메커니즘).
- US TCA는 보류 — US는 KIS 시장가 미지원(전량 지정가)이라 슬리피지 정보량이
  낮고 현재 US 미운용. US 재가동 시 `_on_order_filled`에 함께 배선.
- engine.py의 "US 훅 후속 작업" 주석 현행화.

## 2026-08-08 — refactor(strategy): Strategic Swing 폐지 → SEPA conviction 오버레이 흡수 (Codex 후속)

Codex 재분류("strategic_swing은 독립 알파가 아니라 SEPA 부분집합") 반영.

- **`batch_analyzer.py`**: `_generate_strategic_signals()` 삭제 →
  `_apply_swing_conviction_overlay()` 신규. 2계층 이상 복합신호(strategic_layers)
  종목의 SEPA 시그널에 +5점 conviction 보너스 (confidence 재계산,
  reasons에 "복합신호 N계층" 추가, metadata.swing_conviction_layers).
  복합신호만 있고 SEPA 후보가 아닌 종목은 의도적으로 미발행 (독립 진입 근거
  없음이 폐지 사유). `_scan_and_build` 반환을 pending 리스트 단일로 단순화
  (시그널 리스트 3종은 하류 미사용이었음). `_strategic_min_score` 제거.
- **배분** (evolved_overrides): strategic_swing 5→0%, sepa_trend 25→30% (합계 90 유지).
- **하위호환 유지**: StrategyType enum·표시명·exit_manager 분기·KOFR 청산
  트리거의 strategic_swing 참조는 기존 보유 포지션/pending 레코드용으로 존치.
- 검증: 오버레이 합성 테스트 (3계층 +5점/1계층 미부스트/비SEPA 버림) 통과,
  py_compile, 재시작 정상.

## 2026-08-08 — feat(analytics): TCA 체결 슬리피지 계측 (Codex 후속 과제②)

주문 결정가 대비 실제 체결가의 비용(bps)을 계측. 우려했던 "엔진 여러 지점
배관"은 불필요 — 모든 KR 주문 경로(엔진·배치·안전자산·수동·폴백)가
`broker.submit_order → _pending_orders → check_fills()`로 수렴하므로
브로커 체결 매칭 지점 한 곳에만 훅.

- **`src/analytics/tca.py` 신규**: `record_fill_tca(order, fill)` —
  cost_bps(+ = 불리, BUY/SELL 부호 통일)·detect_delay_sec·전략·주문유형을
  `~/.cache/ai_trader/tca.jsonl`에 append. 50bps 이상 이탈은 즉시 WARNING.
  `tca_summary(days)` — 전략×방향별 n/평균/최악 bps.
- **`kis_kr.py check_fills()`**: Fill 생성 직후 계측 훅 (부분 체결은 증분마다
  1레코드, 실패는 전부 삼킴 — 매매 비차단). 체결 간주(assumed fill) 경로는
  check_fills를 타지 않아 자연 배제 (실체결가만 계측).
- **`kr_scheduler.py` 토요일 성적표**: counterfactual 성적표 직후 주간 TCA
  요약 텔레그램 발송 (데이터 없으면 침묵).
- 부호 규칙: BUY (fill−decision)/decision, SELL (decision−fill)/decision ×10000.
  SELL 지정가는 decision=매수1호가라 0 근처가 정상, 음수 = 가격 개선.
- US는 `_USEngineBundle` 별도 경로 — US 원장 훅 후속 작업 시 함께 배선 예정.
- 검증: 합성 Order/Fill 셀프체크 (BUY +50bps/SELL 부호/None 가격 스킵/요약
  집계) 통과, py_compile 3파일, 재시작 정상.

## 2026-08-08 — feat(analytics): Codex 전략 리뷰 3대 과제 착수 — 성과 원장·counterfactual·배분 재조정

Codex 딥 다이브 결론("수익 엔진은 Gap/SEPA 규칙, AI 계층은 수익 기여 미증명,
성과 계측이 최우선") 승인 후 실행.

- **과제① 포지션 단위 성과 원장** (`src/analytics/position_ledger.py`):
  분할익절이 매도 이벤트마다 별도 승리로 집계돼 승률·손익비가 부풀려지던 문제
  (위키·진화 입력 오염)의 근본 해결. BUY fill → open 누적(수량가중 평단·수수료) →
  부분매도 누적 → 전량 청산 시 확정 레코드 (`position_ledger.jsonl`, 순손익·
  수수료 총액·MFE·보유일·부분청산 내역). engine fill 경로 훅 (실패 시 매매 비차단).
  `stats_by_strategy()`로 포지션 단위 승률/PF 집계 — 향후 배분·진화 평가의 유일 기준.
- **과제①/③ counterfactual 추적기** (`src/analytics/counterfactual_tracker.py`):
  rule11/12 shadow 차단 후보의 "만약 거래했다면" r1/r5/r20 수익률을 일일 추적
  (품질검증 20:25 잡에 배선, 가상 진입가=감지일 종가). 토요일 주간 성적표 텔레그램 —
  "5일 뒤 하락 적중률"로 AI 게이트의 실제 손실 방어 기여를 증명/반증.
- **과제② 배분 재조정** (evolved_overrides): core_holding 30→15%
  (11건 승률 27%·이벤트 기대값 -2.3% — 신필터 shadow 검증 후 재승격 경로),
  sepa_trend 20→25% (실적 최상위 추세 전략 재배분). 잔여 5%p 현금 버퍼.
  kr-strategies.md 배분 표를 실값으로 동기화 (49.2% 등 낡은 표 폐기).
- 분기 후속 과제 (문서화만): Strategic Swing→SEPA conviction 오버레이 흡수,
  TCA(체결 슬리피지 계측), 팩터 버킷 위험예산, 팀 심의 counterfactual 소스 추가.
- 검증: 원장 오프라인 테스트 (분할 2회→포지션 1건, 순손익·MFE 정확),
  CF추적 합성 테스트 (r1/r5 계산·적중 요약) 통과. 재시작 정상.

## 2026-08-08 — fix: 주말 Codex 심층 리뷰 3단계 일괄 반영 (P0 1 + P1 13 + P2 반영)

주말 Codex(gpt-5.6-sol) 전략·엔진 병렬 심층 리뷰 → 검증된 23건을 3단계로 수정
(사용자 승인 "전체를 순서대로 진행해"). 커밋: 1단계 7dfea88, 2단계 6fd5485, 3단계 본 커밋.

### 1단계 — 이중 매도 계열 (exit_manager, P0+P1 3)
- pending_stage/목표·체결수량 **영속화+복원** — 재시작 직후 거래소에 살아있는 주문
  위에 재발행하던 P0 (기존 주석이 "자동 재발행 보장"이라 명시하던 설계 결함)
- on_fill **부분 체결 누적** — 1주 체결로 단계 승격되던 문제, 목표수량 도달 시에만 승격
- 5분 만료를 **거래소 SELL 미체결 확인 후에만 해제** (`maybe_expire_pending` +
  run_trader 검증자 배선, 판단 불가 시 유지 fail-safe, verifier 없으면 레거시 유지)
- 재시작 정합성: 단계별 누적 예상 잔고로 "가장 깊은 확실한 단계" 강등 (기존: 1차만
  검사 + 무조건 NONE 리셋 → TP1 재발행 위험). 오프라인 시뮬레이션 5종 통과.

### 2단계 — 수익 로직·엔진 P1 10건
- REGIME neutral 익절 12/20 → **15/25** (문서·ExitConfig 계약 정렬), ATR max_stop 7→8
- SEPA 목표가 ×1.5 → **×2.0** (min_rr=2.0 게이트 정합 — ATR 2~3.5% 후보 전멸 해소)
- 스크리너: 첫 소스에도 가중치 적용 (호출 순서 의존 제거), min-max 정규화는
  **최고점 100 초과 시만** (저품질 장에서 1등을 100점 승격시켜 절대 게이트 무력화하던 문제)
- 안전자산(KOFR) 매수 `can_open_position` 게이트 경유 (기존: 리스크 검증 2종 우회)
- 전문가 브리핑 실패 시 3회 재시도 후에만 슬롯 완료 처리 (fail-closed, 8/5 사고 패턴)
- 야간선물 **night(CM) 세션만** 오버나이트 신호로 사용 — F(주간) 폴백이 정규장 중
  "밤사이 신호"로 오용되던 구멍 (스크리닝 + kr_market/weekend 전문가 3곳)
- 섹터 동기 조회 미스 메모이즈 + ETF 전체 실패 2분 네거티브 캐시 (API 폭주 방지)
- 위키 리서치 페이지 카운터 메모리화 (신규 페이지마다 200파일 동기 순회 제거)

### 3단계 — P2 7건 반영 + 2건 반박
- Gap&Go ORB 돌파 보너스: 갱신 전 고점 보존 — `price > price` 비교로 **한 번도
  발동한 적 없던** 보너스 10점 복구
- 최대 보유일 `>` → `>=` (N+1일째 발동하던 오프바이원)
- 실현 일일손익에 매도분 귀속 **매수 수수료 차감** (일일손실 게이트 낙관 보정)
- R/R 게이트 **순비용 기준** (왕복 ~0.227% 반영 — gross 2.0 경계 과대평가 보정,
  US는 zero-commission이라 영향 없음)
- LLM 폴백 호출 계수 추가 (적대검증 실패 후 폴백 미계수), fire-and-forget 태스크
  예외 관찰 콜백 (orchestrator 2곳 + engine 좀비 경보)
- **반박 2건**: PER/PBR 0→None은 의도된 결측 처리 (주석 명시), 정합성 검증의
  0-falsy 지적은 해당 패턴 아님 확인.

## 2026-08-07 — fix/feat: 리포트 점검 후속 4건 — 데이터 순서 감사 + 표기·심의 개선

ETF 시점 역전 발견(직전 커밋) 후속으로 사용자 승인 4건 일괄 처리. 코드리뷰
(python-reviewer) P1 1건·P2 1건 발견 → 전량 반영.

- **④ get_daily_prices(오래된 순) 호출처 9곳 감사**: 정상 5곳(kr_screener 3·
  core_screener·swing_screener — 전부 [-N:] 관례), **결함 3곳 수정**:
  ① `batch_analyzer` MA200이 `[:200]`으로 **가장 오래된 200일** 평균이던 버그 →
  `[-200:]` (코어홀딩 MA200 이탈 경보 정상화).
  ② `batch_analyzer` 코어 stale 거래량 20일 창이 "index 0=최신" 가정으로 옛 구간
  계산 + 당일 제외 무효이던 버그 → 끝 기준 윈도우 (경계 3케이스 리뷰 검증).
  ③ `run_trader._preload_price_history`가 존재하지 않는 `count=` 파라미터로
  **도입 이래 TypeError 무동작** → `days=`. 리뷰가 활성화 회귀 P1 추가 발견:
  봉 timestamp가 전부 now()로 찍혀 당일 덮어쓰기 로직이 시계열을 오염시킬 문제
  → `date`(YYYYMMDD) 파싱, 날짜 없는 봉 제외. 재시작 후 "1종목 사전 로드" 첫 동작 확인.
- **① 환율 기준 표기 통일**: 거시 finding "KRW N원 — 절대수준 1,400 초과" 명시,
  한국경제 LLM 프롬프트에 "기준 없는 강세/약세 표현 금지" 지침 (브리핑 모순 해소).
- **② 브리핑 섹터 동향**: qual_only 시 "(뉴스단독)" 태그 표시.
- **③ 팀 심의 컨텍스트 보강**: `TradingTeam._symbol_context()` — 종목 위키 노트
  (300자) + 섹터 카운슬 점수를 Bull/Bear 토론 컨텍스트에 결합 (캐시 읽기만, 비차단).

## 2026-08-07 — fix(data): ETF 수익률 시점 역전 결함 — get_daily_prices 오름차순 미반영 (P1)

브리핑 리포트 점검 요청("반도체 +64가 맞나") 중 발견. `_calc_etf_returns`(및 전신
`_calc_etf_momentum` — **도입 이래 동일 결함**)가 `get_daily_prices` 반환을
최신순으로 가정했으나 실제는 **오래된 순서**(docstring 명시) → 수익률이 시점
역전된 쓰레기 값. 실측: 반도체 ETF 20세션 -23.4%(KRX)가 +40.5%로 산출.

- 영향: 섹터 카운슬 정량 축(오늘 브리핑 반도체 +64 오염) + **기존 SEPA 섹터
  점수(0~10pt)·스크리닝 로테이션 보너스(상위 3섹터 +10점)도 같은 값 사용** —
  강세/약세 섹터가 뒤집힌 채 가점됐을 수 있음.
- 수정: 최신가=prices[-1], n세션 전=끝에서 n+1번째. 합성 데이터 검증 통과.
  오염 캐시(etf_momentum.json·multi) 삭제 — 다음 갱신 시 정상값 재생성.
- 후속 필요: `get_daily_prices` 다른 호출처 9곳(batch_analyzer·kr_screener·
  core_screener·swing_screener 등)의 순서 가정 감사.

## 2026-08-07 — feat(wiki): 종목별 위키 차원 신설 — 거래 교훈 + 전문가 리서치 노트

사용자 요청("투자 종목별 llm위키 + 전문가 수집 시 투자정보도 축적"). 기존 TradeWiki
(전략/섹터/체제 3차원)에 `wiki/symbols/<종목코드>.md` 4번째 차원 추가.

- **거래 교훈 축**: 매도 ingest 시 종목 페이지에 거래 이력 테이블(전략·수익률·청산유형·
  보유일·체제) + LLM 교훈 기록. 파일명은 종목코드 고정(이름은 frontmatter) —
  이름 미상 시 이중 생성 방지.
- **리서치 노트 축**: `note_research()` — orchestrator가 전문가 9명(뉴스 큐레이터·
  어닝·섹터카운슬 포함)의 `affected_symbols`(전문가당 최대 5종목)를 fire-and-forget
  기록. 같은 날 같은 출처 dedup, 30개 롤링, 리서치 전용 신규 페이지 상한 200
  (거래 페이지는 무제한·상한 계수 제외).
- **매수 검증 주입**: cross_validator LLM 2차 검증 프롬프트에 `query_symbol()`
  (거래 통계 + 교훈 3개 + 최근 리서치 5개, 600자) "종목 노트" 추가 — 과거 교훈과
  최근 리서치가 매수 판단에 직접 반영.
- **크기 관리**: 페이지 200줄 제한 동일, 토요일 Lint가 180일 미갱신 종목 페이지를
  `symbols/archive/`로 이동 (락 보유), 인덱스에 종목 카테고리 추가.
- **배선**: run_trader에서 엔진 TradeWiki 단일 인스턴스를 orchestrator에 공유
  (이중 인스턴스 시 asyncio.Lock 무력화 방지).
- **코드리뷰 (P0 0·P1 2·P2 6 → P1 전량+P2 4건 수정)**: ① 페이지 상한이 거래
  페이지까지 계수해 장기적으로 리서치 생성이 영구 차단되던 결함 → 리서치 전용
  (trade_count=0)만 계수. ② LLM 자유 텍스트의 내부 개행이 마크다운 행 구조를 깨고
  롤링 트림을 우회하던 결함 → 개행 정규화 (기존 `_extract_lesson`도 동일 수정).
  ③ lint 아카이브 rename을 락 보유로 (ingest와 TOCTOU 경합 방지). ④ dedup 마커에
  연도 포함. ⑤ `_append_to_section` 데드코드 제거. ⑥ 드라이브바이: 기존 `query()`가
  "최근 3개 교훈" 주석과 달리 가장 오래된 3개를 집던 정렬 버그 수정.
  보류 P2 2건: ingest 락이 LLM 호출 포함(지연 스멜), query 무락 sync 읽기(기존 패턴).
- 검증: 오프라인 기능 테스트 12항목 (생성·dedup·개행 방어·상한 계수·정렬·인덱스·
  lint) + 재시작 후 "[전문가] 종목 위키 리서치 노트 배선 완료" 확인.

## 2026-08-07 — fix(experts): 섹터 카운슬 점수 개편 — 뉴스 이중계산 제거 + 5/20일 블렌드

반도체 +49 이의 제기(실제 2주 -15~-22% 하락 중) 조사 후속. 원인: ① 테스트 시점 ETF
캐시 부재로 뉴스 단독 점수였고 ② Perplexity가 "주간 반등" 기사로 가격을 재채점(이중
계산). 사용자 승인 2건 + 코드리뷰(P0/P1 없음, P2 2건 반영):

- **뉴스 단독 표기** (1번): scores에 `qual_only` 플래그, finding "뉴스 단독" 표기,
  정량 전멸 시 신뢰도 상한 0.5.
- **정성 축 역할 분리** (2번): 프롬프트에서 주가 등락·수급 강도 채점 금지 —
  뉴스 재료(수주·실적·정책·사고)만 평가. 가격 추세는 정량 축 담당.
- **정량 축 5/20 블렌드** (2번): 단일 20일 → 5일 40% + 20일 60%.
  반도체 실측: 0.4×(+18.5%) + 0.6×(-14.8%) ≈ -1.5% → 약중립 (V자 구간의 정직한 표현).
  60일·이평선은 종목 레벨 MA200 필터와 역할 중복이라 배제.
- **provider 멀티 수익률**: `_calc_etf_returns`(1회 조회로 r5+r20),
  `get_all_sector_momentum_multi()` 신설, 신규 캐시 `etf_momentum_multi.json`.
  레거시 `etf_momentum.json`(20일 float)·`get_sepa_score` 등 기존 소비자 스키마 불변,
  구버전 캐시만 있으면 r20 단독 폴백. 이력 6봉 미만이면 r5 생략 (리뷰 P2 반영).
- 검증: 블렌드 산식 단위 테스트 + 라이브 스모크 (13개 섹터, 신뢰도 상한 동작 확인).

## 2026-08-07 — feat(experts): 섹터 카운슬 전문가 도입 (9번째, 종목 판단 전용) + 코드리뷰 반영

사용자 요청("섹터/업종별 전문가 — 조사 결과를 종목 매수/매도 판단에 반영"). 섹터별
전문가 다수 대신 **단일 전문가가 13개 섹터를 내부 분석**하는 카운슬 설계 — 체제 집계
희석 방지 + 비용 1명분 유지. shadow 관측 후 실반영 예정.

- **신규 `src/experts/sector_council.py`**: 반도체·IT·자동차·2차전지·바이오·건설·조선·
  철강·은행·증권·보험·화학·방산 13개. 섹터당 정량 60%(ETF 20일 모멘텀,
  SectorMomentumProvider 재사용) + 정성 40%(Perplexity 1회 호출 → 섹터별 정규식
  파싱 — 통짜 json.loads는 LLM 응답에서 자주 깨져 부분 복구 방식). valid_hours=3.
- **체제 집계 3종 제외**: `NON_REGIME_EXPERTS` — aggregate_bias·bear_consensus에서
  스킵 (regime_score는 허용목록이라 자동 제외). 브리핑 분포 카운트에서도 제외.
- **cross_validator 규칙#12 (shadow)**: BUY 종목 섹터 점수 ≤ -40이면 감지만 기록
  (`rule12_shadow_log.jsonl`, 일일 dedup). 규칙#11과 동일하게 적중률 관측 후 전환.
- **브리핑 "섹터 동향" 섹션**: 강세/약세 상위 3개 표시 (±15 이상만).
- **SECTOR_ETF_MAP 확장**: KODEX 증권(102970)·보험(140700) + 키워드 폴백 추가.
- **run_trader**: sector_council에 KIS 브로커 주입 (장전 ETF 캐시 만료 대비).
- **코드리뷰 (python-reviewer 에이전트, P0 0건·P1 2건·P2 4건 → P1 전량+P2 2건 수정)**:
  ① 섹터 동기 조회를 `SectorMomentumProvider.sector_of_cached()` 공식 메서드로 승격
  — 파일캐시 히트 시 인메모리 메모이즈 (validate() sync 핫패스 반복 디스크 I/O 제거),
  private 헬퍼(_keyword_sector 등) 크로스모듈 임포트 제거. ② 규칙#12가 규칙#4의
  해석된 sector 변수 재사용. ③ refresh_minutes 주석 정정 (실제 TTL은 valid_hours).
  잔여 P2 2건(provider 이중 인스턴스 ETF 캐시 경합·protected 접근)은 낮은 위험으로 보류.
- 검증: 라이브 스모크 13개 섹터 분석 성공 (qual 파싱 정상), 메모이즈 assert 통과,
  재시작 후 "[전문가] 9명 등록 완료" 확인. 문서: `docs/agents/expert-system.md` 갱신.

## 2026-08-06 — fix(experts): 갭risk 전문가 "데이터 부족" 오표기 + KIS 야간선물 3번째 적용

브리핑 제보("야간 신호 데이터 부족한데 신뢰도 78%?") 조사 — 실제로는 신호 6/7 수집
성공 상태였음. `weekend_signal_expert.py` 3건 수정 (사용자 승인):

- **"데이터 부족" 오표기**: findings는 임계치 초과 신호만 줄이 생기므로 전 신호가
  중립 구간이면 빈 리스트 → 기본 문구가 "데이터 부족"으로 잘못 표기됨.
  수집 ≥3개면 "야간 신호 중립 (수집 n/7)"로 구분, 미만일 때만 "데이터 부족".
- **무표기 감점 분기**: NQ -0.7~-2.0(-6점)·NQ 강세(+8)·KRW 원화강세(+5)·
  VIX 경계(-6)/안정(+5)·BTC risk-on(+5) 분기가 사유 없이 점수만 반영
  → 각각 finding 한 줄 추가 (브리핑의 "-6 · 데이터 부족" 조합 원인이 NQ 분기였음).
- **KR 야간선물 KIS 1순위** (kr_scheduler·kr_market_expert에 이은 3번째 적용):
  죽은 KS200=F를 gather에서 제거, KIS `get_night_futures_quote()` 우선 +
  NKD=F×0.7 프록시는 폴백으로 유지. 프록시 -0.65% vs 실제 -1.63%로
  희석되던 갭다운 신호가 임계(-1.0) 정상 발동.
- 실측: 동일 시장 상황에서 기존 -6·중립·"데이터 부족" → **-26·BEAR + 사유 3줄**
  (S&P -0.54%·NASDAQ -1.57%·KR 야간 -1.63% 갭다운 주의). 재시작 검증 완료.

## 2026-08-06 — fix(experts): 아침 전문가 브리핑 야간선물 누락 — KIS 직접 시세 경로 재사용

전일 KIS 야간선물 수집 복구(051b5e6) 후속. 07:30 전문가 브리핑에 야간선물이 계속 누락된다는
텔레그램 제보 — `kr_market_expert._fetch_kospi200_futures`가 KIS가 아닌 자체 yfinance
체인을 쓰고 있었고 사실상 전멸 상태였음:

- `KS200=F` 상장폐지(HTTP 404), `^KS200`은 현물 시간봉이 3일에 ~18개뿐이라
  24시간 비교(iloc[-24]) 불충족으로 **항상 None** → 니케이 NKD=F 프록시(×0.7)만 잔존.
  프록시 축소값이 ±1% 미만이면 findings 표기 기준에 미달해 리포트에서 누락.
- 수정: KIS `get_night_futures_quote()`(A01609/CM)를 1순위로 재사용 —
  주간 종가 대비 밤사이 변동률 직접 반영, 실패 시 기존 yfinance 체인 폴백 유지.
  반환 스키마(`overnight_chg_pct/source/last`) 불변, source="KIS:A01609"로 식별.
- 실측: 07:51 조회 1025.10 (-1.63%, 세션=night) — 야간장 마감(05:00) 후에도
  CM 구분이 지난밤 마감 데이터를 반환함을 확인 (아침 시간대 동작 검증).

## 2026-08-05 — fix(data): KOSPI200 야간선물 수집 복구 — 종목코드 신형식 + 야간 시장구분 CM

텔레그램 문의("야간선물 제대로 수집되고 있는지")로 조사 — **도입(2026-06-07) 이래 단 한 번도
성공한 적 없었음** (성공 로그 0건, 아침마다 HTTP 500/빈 응답 → US 지수로 무음 폴백).
`src/data/providers/kis_market_data.py` 3중 결함 수정:

- **종목코드 체계 개편 미반영**: 구형 `101{연도문자}{월코드}` 생성 → KRX 개편 후
  신형 `A01 + 연도끝1자리 + 월2자리` (2026년 9월물 = `A01609`).
  KIS 마스터 `fo_idx_code_mts.mst` 실측으로 확인. 구형 코드는 rt_cd=0에 output1 빈 값.
- **야간 세션 시장구분 누락**: `FID_COND_MRKT_DIV_CODE=F`는 주간 시세만 반환.
  야간(18:00~05:00)은 `CM` — CM 우선 조회 후 빈 응답이면 F 폴백.
  야간 응답의 `futs_sdpr`(기준가)=주간 종가라 `futs_prdy_ctrt`가 곧 밤사이 변동률.
- **응답 필드 키 불일치**: `prdy_vrss`/`prdy_ctrt`로 읽었으나 실제 키는
  `futs_prdy_vrss`/`futs_prdy_ctrt` (코드가 맞았어도 변동률 0으로 나왔을 결함).
  구키는 폴백으로 유지. 결과에 `session`(night/day) 필드 추가.
- 실측 검증: `A01609` 야간 1028.75 (-1.28%, 주간종가 1042.05 대비) — 외부 제보값
  (야간 시가 1023.75, 주간 대비 -1%대 조정)과 일치. 재시작 검증 완료.
- 소비처: `kr_scheduler.py` 아침 스크리닝(선행지표, US 지수보다 우선) + `scripts/futures_monitor.py`
  — 익일 아침 로그의 `[KIS] KOSPI200 야간선물` 라인으로 최종 확인 예정.

## 2026-08-05 — feat(llm): 배치 LLM 라우팅 Codex CLI → Manus API 전환

GPT를 API가 아닌 client(로컬 Codex CLI, ChatGPT 구독)로 쓰던 배치 경로를
Manus API v2로 교체. 실 API 스모크 테스트(11.9s, manus-1.6-lite) + 재시작 검증 완료.

- **신규 `src/utils/manus_client.py`**: task.create → task.listMessages 폴링(5s) →
  `agent_status=stopped` 시 assistant_message / structured_output_result 추출.
  기존 CodexResponse 호환 인터페이스(`complete(prompt, input_data, output_schema)`,
  `.json()`) 유지. waiting(추가 입력 요구)·타임아웃 시 task.stop으로 크레딧 낭비 방지,
  실패 시 기존 OpenAI/Gemini API 경로로 자동 폴백 (fail-open 라우팅은 기존과 동일).
- **`src/utils/llm.py`**: `_try_codex` → `_try_manus`, `LLMConfig` codex_* →
  manus_*(enabled/agent_profile/timeout_sec/tasks), `CODEX_ALLOWED_TASKS` →
  `MANUS_ALLOWED_TASKS` (allowlist 동일: trade_review/strategy_analysis/market_analysis).
  통계 키 `codex_count` → `manus_count`, 모델 라벨 `manus:<profile>`.
- **`config/default.yml`**: `llm.codex` → `llm.manus` (agent_profile manus-1.6,
  timeout 600s — 태스크 기반 비동기라 Codex 240s보다 여유). evolved_overrides에
  codex 키 없음 확인 (머지 충돌 없음).
- **삭제**: `src/utils/codex_client.py` (참조처 llm.py 1곳뿐이었음)
- **.env**: `MANUS_API_KEY` 추가 (인증 헤더 `x-manus-api-key`)
- 실시간 매매 경로 금지 원칙 유지 — 응답이 수십 초~수 분이라 배치 전용.
- 문서: `docs/integrations/external-apis.md` Manus 섹션 추가

## 2026-08-05 — fix(scheduler): 엔진 모니터링 발견 P2 3건 수정 (안전자산 영구 비활성·텔레그램 HTML·시장추세 AttributeError)

텔레그램 요청 엔진 모니터링에서 발견된 경고 3건 수정. 재시작 검증 완료.

- **안전자산 루프 일시 장애 → 영구 비활성 오판** (`kr_scheduler.py run_safe_asset_loop`):
  09:33 KIS HTTP 500 장애 시점에 후보 4종목 이름 조회가 전부 실패하자 키워드 미매칭과
  동일하게 취급해 루프를 영구 종료. `_names_fetched` 카운터 추가 — 이름 조회 0건이면
  일시 장애로 간주해 다음 5분 주기 재검증, 영구 비활성은 이름 조회 성공 후 키워드
  미매칭인 경우에만 발동. 후보 검증 예외 로그 debug→warning 승격.
- **텔레그램 HTML 파싱 실패로 알림 유실** (`utils/telegram.py`, `kr_scheduler.py` 팀심의):
  팀심의 요약 알림의 배분 거부 사유(`최소 포지션 금액 미달 (0 < 200,000)`)와 LLM 요약의
  원시 `<`가 Telegram HTML 파서를 깨뜨려 11:31/13:00/14:01 3건 전량 유실 (400
  can't parse entities는 재시도 3회도 동일 실패). ① 팀심의 알림 동적 필드
  `html.escape()` 적용, ② `send_message`/`send_alert` 공통: 해당 400 감지 시
  `parse_mode` 제거 후 plain text 폴백 재발송 (전 발신 경로 안전망).
- **시장추세 갱신 AttributeError** (`kr_scheduler.py run_market_trend_monitor`):
  `bot.engine.risk_manager`(engine.py 신호 관리자)에서 `update_market_trend`를 호출
  — 해당 메서드는 `risk/manager.py`의 RiskManager(`bot.risk_manager`) 소속 (동명
  클래스 혼동, MEMORY.md 기록 패턴). 2분 주기 KOSPI/KOSDAQ 장중 추세 갱신이 계속
  no-op이었음 → 참조 수정으로 recovering/하락세 판정 정상화.
- 문서: `docs/integrations/external-apis.md`(텔레그램 폴백),
  `docs/operations/monitoring-checkpoints.md`(안전자산 재검증 정책)

## 2026-08-05 — fix(engine): P2 일괄 처리 32건 + rsi2 폐지 완결 + trade_events market (c66e9da)

같은 날 P1 커밋(79ce79c)의 후속. 사용자 지시로 P2 전량 수정 → 최종 적대적 리뷰
(신규 P0/P1 없음, 지적 P2 1건 반영) → 재시작 검증 완료.

### 정책 조사 결과 2건 (사용자 요청)
- **rsi2 `strategy_allocation: 0.0`은 의도된 폐지가 맞음**: evolved `_meta` 2026-08-02
  기록 확인 (단독 -15.44%/손익비 0.98, 제거 시 +26.16%; core 30/sepa 20 재배분 동반).
  실거래도 폐지 후 0건 (마지막 6/23). 단 배치 T+1 라인이 `enabled`를 무시해 이론상
  시그널 생성 가능 + allocation 0.0=무제한이라 상한도 없던 이중 부실
  → **배치 라인에 enabled 게이트 추가** (키 부재 시 경고 후 비활성 취급, fail-closed).
  0.0=통과 시맨틱 자체는 strategic_swing 용례가 있어 전역 변경하지 않음.
  CLAUDE.md 전략 표에 폐지 표기 (17.5% 기재는 낡은 문서였음).
- **trade_events.market 컬럼 부재**: us_scheduler 직접 INSERT 2곳(부분 익절·전량 청산
  SELL)이 부재 컬럼 참조로 무음 실패 중이었음 → `_ensure_tables()`에 ALTER 마이그레이션
  추가 + 라이브 DB 즉시 적용 + 기존 US 심볼 행 399건 market='US' 백필.

### engine.py (11건)
교체 축출 entry_signal_score 부착(fill 시 시그널 캐시 score) / 매도 폴백 submit_order
반환 검사(실패 시 재시도, 2회 초과 CRITICAL) / 부분체결 예약현금 비례 차감 / 사이징
available에 코어 예약 차감(G3 정합 — "축소 대신 전면 거부" 제거) / 배율 축소의
min_position_value 바닥 클램프 / realized_pnl sell_qty 사용 / DB 백필 기준선 재설정
(_daily_stats_restored 플래그) / SELL 쿨다운 면제(BUY 한정) / daily_max_trades pending
BUY 합산(TOCTOU) / RiskManager 쪽 죽은 _pending_sector_map 제거 / _counted_buy_order_ids
JSON 영속화

### risk·유틸 (5건)
`_stop_loss_rebound_used` 파일 영속화(재시작 시 1회 제한 우회 방지) / daily_stats·
stop_loss_today·exited_today 원자적 쓰기 / atomic_io fsync+tmp 정리 / config_persistence
_save 예외 재전파(persist-first 롤백 데드코드 활성화) / `_LOSS_EXIT_TYPES`·trade_memory
손실 패턴에 emergency_stop 추가

### 청산·US (7건)
US ExitConfig 6필드 배선(min/max_stop·stale·ATR — 기존엔 YAML 무시하고 dataclass 기본값)
/ 재시작 등록 전략별 max_holding 배선 / 추가매수 시 initial_quantity 갱신(재시작 정합성
오탐→TP1 이중 발행 차단) / breakeven 분기 급락 TS 판정 시점 캡 / US sync 수량 보정 시
ExitManager remaining 동기화(**감소 방향만** — stale 스냅샷 상향 복원 race 차단, 최종
리뷰 반영) / earnings_drift 기본값 fail-closed / kis_kr.modify_order 최소 방어

### KR 스케줄러·검증 (7건)
코어 빈슬롯 pending 집계 실데이터화(_pending_orders set+시그널 캐시) / 코어 스케줄러
섹션 순서 교체(빈슬롯 continue가 금요 트림·초과비중 경고를 스킵하던 것) / 장중품질 RT
재확인에 ATR 동적 상한 적용 / cross_validator.validate(count_stats) — 팀 심의 shadow가
게이트 통계 오염하던 것 / 수동매수 15:30 이후 기동 시 다음 영업일 대기 /
_classify_exit_type에 emergency_stop 분류 복원(긴급 전량 매도가 manual로 오분류) /
asset_growth fs_div 이중 API 호출 제거(DART 호출량 절반)

### 보류 1건
- US 취소실패=체결 추정의 사유 구분: kis_us.cancel_order가 msg_cd를 반환하지 않아 구분
  불가. 현행(체결 추정 on_fill)이 이중 매도 방지 방향으로 보수적이므로 유지.
  kis_us.py에 msg_cd 반환 추가 시 재검토.

수정: `src/core/engine.py`, `src/risk/manager.py`, `src/utils/atomic_io.py`,
`src/core/evolution/config_persistence.py`, `src/core/evolution/trade_memory.py`,
`src/strategies/exit_manager.py`, `scripts/run_trader.py`, `src/schedulers/us_scheduler.py`,
`src/schedulers/kr_scheduler.py`, `src/core/cross_validator.py`, `src/core/batch_analyzer.py`,
`src/execution/broker/kis_kr.py`, `src/signals/fundamentals/asset_growth.py`,
`src/data/storage/trade_storage.py`, `config/default.yml`

## 2026-08-05 — fix(engine): 전체 엔진 재리뷰 — P1 14건 + 재리뷰 P1 2건·P2 2건 수정 (79ce79c)

5개 영역(엔진 시그널·주문 / 청산 ExitManager / KR 스케줄러 / US 스케줄러·run_trader /
리스크·검증·유틸) 병렬 심층 리뷰 → 전 P1을 본 세션에서 코드 재검증 후 수정 →
적대적 재리뷰로 수정분 검증(발견 P1 2건 즉시 반영) → 재시작·로그 확인 완료.

### A. 이중/과잉 매도 방지 (4건)
1. **batch monitor 분할 익절이 전량 매도로 변질** (`batch_analyzer.py`): position_monitor
   경로의 SELL Signal에 `metadata.quantity` 누락 → engine이 전량 폴백. WS 공백 구간에서
   30분 모니터가 먼저 +10% 감지 시 10% 대신 100% 매도되던 것 → metadata 추가
2. **US 체결 간주 경로의 on_fill 누락 → 이중 부분 매도** (`us_scheduler.py`): 포지션
   소멸(→`remove_position`)·수량 감소(→감소분 `on_fill`)·취소 실패=체결 추정(→주문수량
   `on_fill`) 3경로 모두 ExitManager 미반영 → pending 5분 만료 후 동일 익절 재발행이던 것.
   부수: 매도 취소 후 폴백 재제출 시 stage 롤백을 "재제출 포기 시에만"으로 이동
   (즉시 롤백 시 폴백 체결 후 stage 미승격 → 익절 중복 발동), 폴백 pending에
   `orig_qty`/`exit_type` 전파
3. **KR stale pending 취소 예외 시 무조건 해제 → 이중 매도 경로** (`kr_scheduler.py`):
   취소 API 예외(원 주문 생존 가능) 시 pending 유지-재시도로 전환 (0건 취소=해제 유지,
   15분 초과 시 강제 해제). 재리뷰 반영: WS 틱마다 재호출되는 함수라 **60초 스로틀**
   추가 (KIS rate limit 자가 소진 방지)
4. **US 재시작 정합성 리셋이 restore_stages에 의해 무효화** (`exit_manager.py`):
   register의 "익절 미실행 감지 → NONE 리셋"을 hp_cache 복원이 업그레이드로 되돌리던 것
   → `_integrity_reset_symbols` 마킹 후 restore_stages 스킵

### B. 스케줄러 슈퍼바이저 무효화 (kr_scheduler.py)
- 8/4 신설된 `_supervised()`가 실제로는 **10개 중 1개 루프만** 재기동 가능했다 —
  나머지 9개는 outer `except Exception`이 예외를 삼키고 정상 반환 → "종료 의도"로 간주.
  9곳 전부 `raise` 추가 (자정 리셋 루프 영구 사망 = 다음 날 일일손실 게이트 왜곡 방지)
- 미래핑 루프 6개 추가 래핑: fill_check / screening / rest_price_feed / market_trend /
  team_deliberation / health_monitor (+ health_monitor·team_deliberation outer except
  raise — 후자는 적대적 재리뷰 발견분)

### C. daily_trades 정합 (engine.py — 8/4 daily_max_trades 재도입의 후속 결함)
1. **부분체결 중복 카운트**: FillEvent 증분마다 +1이던 것 → `_counted_buy_order_ids`로
   주문 단위 카운트 (자정 리셋 clear)
2. **BUY 미영속 + 백필의 SELL 종속**: BUY 체결 시에도 `_save_daily_stats()`, DB 백필을
   SELL 존재·JSON 복원 여부와 독립 실행 (매수만 있던 날 재시작 시 브레이크 유실 방지)
3. **백필 쿼리 market 미구분**: trade_events에 market 컬럼이 없어 US 야간 거래
   건수/USD pnl이 KR에 혼입 가능 → KR 6자리 심볼 필터 (`symbol ~ '^[0-9]{6}$'`)

### D. 재진입 게이트 (risk/manager.py + kr_scheduler.py)
1. **V자 반등 1회권이 검증 시점에 소모**: can_open_position 통과 직후 마킹 → 후속
   게이트(현금/포지션 수/브로커 거부)에서 매수 무산 시에도 당일 영구 차단이던 것
   → `on_buy_filled()` 신설, 체결 확인 시점(fill_check BUY + KR sync 신규 포지션)에 소모
2. **`_stop_loss_today` 등록이 저널 성공에 종속**: 유일한 라이브 등록 경로가 저널
   record_exit 이후 같은 try 안 → 저널 예외(과거 TypeError 사고 전례) 시 손절 재진입
   차단 통째로 무음 실패 → 저널 앞 독립 블록으로 이동 + `is_full_exit` 전달
   (스냅샷 수량 비교 + on_fill 후 상태 소멸 보강, 기존 이중 호출 2곳 제거)

### E. US·레짐 (us_scheduler.py + exit_manager.py)
1. **KR 정규장 US WS 강제 종료가 no-op**: `_maybe_stop_us_price_ws()`가 포지션 보유 시
   즉시 반환 — 오버나이트 US 포지션 보유 시 매 KR 장마다 approval_key 충돌 방치
   → `force=True` 파라미터
2. **config_raw 경로 오류 2곳**: `config_raw`는 이미 us: 섹션인데 `.get("us")` 재호출
   → excluded_symbols(IXC/GUSH 등) 가드가 항상 빈 집합
3. **sync 선점 등록 파라미터 고착**: 매수 pending 중 KIS 이력 빈 응답 시 sync가 먼저
   포지션 생성 → "_sync" 타이트 파라미터(SL3/TS2/stale2일)로 등록되고 이후 복원 불가
   → 매수 pending 감지 시 전략 파라미터로 등록
4. **레짐 TS 적용이 ATR 연동 소실** (8/4 수정이 만든 역방향 버그): effective TS를
   레짐값으로 단순 치환 → `min(max(레짐TS, ATR×mult), cap)` 재계산으로 전환

### 기록만 (P2 잔여 — 후속 배치 처리 대상)
- **[우선] trade_events US INSERT가 부재 컬럼(market) 참조** — US SELL 이벤트 기록이
  전부 실패 중일 가능성 (적대적 재리뷰가 라이브 DB로 확인, 기존 버그)
- **[의도 확인 필요] evolved_overrides `rsi2_reversal: 0.0`** — 코드상 0.0은 "예산 무제한"
  (문서상 17.5%와 배치). 폐지 의도였다면 정반대 동작
- 엔진: entry_signal_score 항상 0(축출 점수 게이트 무력)·폴백 submit_order 반환 미확인·
  부분체결 예약금 미차감·코어 예약 사이징/게이트 불일치·LLM soft-reject 소액 전락·
  SELL 쿨다운 사이드 무관·daily_max TOCTOU·백필 기준선 0 저장·daily stats 복원의
  evolution 종속·`_counted_buy_order_ids` 미영속
- ExitManager: US ExitConfig 배선 누락(min/max_stop, stale)·추가매수 initial_qty 미갱신·
  breakeven 분기 crash TS 무력화·KR/US sync 수량 보정의 remaining 미반영·US 취소실패
  on_fill 오판 가능성(사유 미구분)
- 리스크/유틸: rebound_used 미영속·emergency_stop 데드 조건·atomic_io fsync 부재·
  daily_stats/stop_loss_today 비원자 쓰기·config_persistence 롤백 데드코드·
  asset_growth fs_div 중복 호출·modify_order 데드코드·밸류코어 스캔 시각 주석 불일치
- KR 스케줄러: 코어 빈슬롯 pending 오참조(set을 dict로)·섹션3 continue 스킵(금요 트림
  불능)·장중품질 RT cap 무효화·팀심의 cv 통계 오염·수동매수 장마감 후 즉시 제출
- US: run_trader 재시작 등록 max_holding 미배선·earnings_drift 기본값 True footgun

수정: `src/core/engine.py`, `src/core/batch_analyzer.py`, `src/schedulers/kr_scheduler.py`,
`src/schedulers/us_scheduler.py`, `src/strategies/exit_manager.py`, `src/risk/manager.py`

## 2026-08-05 — docs: /doctor 문서 정리 — CLAUDE.md 트림 + 지연 로딩 마이그레이션 (미커밋)

코드 변경 없음. 세션마다 로드되는 CLAUDE.md에서 코드로 파생 가능한 내용을 제거해
상주 컨텍스트 est. ~1.9k 토큰 절감.

- **CLAUDE.md**: 아키텍처 다이어그램·스케줄러 표·디렉토리 구조·WebSocket 피드·
  운영 모니터링 표·의존성 목록·에이전트 명단 상세 삭제 (docs/ 및 소스로 파생 가능,
  포인터로 대체). `/home/user/...` 낡은 경로 3곳 → `/home/ubuntu/...` 수정.
  트러블슈팅 → `docs/operations/runbook.md` 포인터로 교체.
  대시보드 개발 패턴 → `.claude/skills/dashboard-feature/SKILL.md` 신설 이전.
- **docs/operations/runbook.md**: CLAUDE.md에만 있던 트러블슈팅 2건 병합
  (WebSocket 중복 프로세스, 유령 포지션/포트폴리오 동기화).
- **.claude/skills/dashboard-feature/SKILL.md**: 신설 (대시보드 작업 시에만 로드).

## 2026-08-04 — fix(engine): 수정분 적대적 재리뷰 반영 — P1 4건 + P2 3건

같은 날 P0/P1·P2 수정 커밋(2988646, edc5b67)에 대한 재검증 리뷰 결과 반영.

### P1 (수정이 만든 문제 / 미달 수정)
1. **장중 리셋 가드의 기준선 공백**: "새 거래일 + 장중 첫 기동"(정상 시나리오)도 가드에
   걸려 `daily_start_unrealized_pnl=0` 잔류 → 누적 미실현 전체가 당일 손익으로 계산되어
   일일손실 한도 오발동 → 가드 스킵 시 기동 시점 미실현으로 기준선 재설정
2. **급락 dynamic SL 조임의 영구 잔류**: 해제 경로에 복원 로직이 없어 ATR 손절이
   조여진 채 보유 종료까지 잔류 → 상태 변형 제거
3. **급락 SL이 min_stop 클램프에 여전히 무효** (ATR 포지션): check_exit **판정 시점 캡**
   방식으로 전환 — 급락 활성 중 크래시 SL(2.0~3.0%)이 클램프 우회로 실효,
   해제 시 자동 원복 (2·3번은 동일 원인의 재설계)
4. **daily_trades DB 백필 의미 불일치**: 매도 건수로 백필돼 재도입된 daily_max_trades
   게이트가 부당 소진 → BUY 건수 별도 조회로 백필

### P2
- `atomic_io` encoding="utf-8" 명시 (locale 의존 제거)
- 팀 심의 allocator의 `bot.portfolio` 오참조 잔존 1건 → `bot.engine.portfolio`
- 슈퍼바이저 재기동 백오프 (60초→최대 30분 배증 — 즉시 재발 예외의 알림 스팸 방지)

### 재리뷰 통과 확인 (16개 수정 항목 중 나머지)
폴백 수량(_pending_quantities 부분체결 갱신과 정합)·exit_exempt 주입 순서·섹터맵
라이프사이클·pending 만료의 이중매도 안전성(엔진 pending 가드가 차단)·rollback no-op
전환(호출자 6곳 반환값 미사용)·batch_signal 이월 유지·KOFR 언패킹·철강 117680 등 통과.
잔존 기록: cancel_all 인메모리 의존(P2)·급락 중 레짐 재분류 시 effective TS 완화(P2)·
영문 reason "stop" 오분류 잠재 경로(현재 KR reason 전부 한국어라 무해)

수정: `src/core/engine.py`, `src/strategies/exit_manager.py`,
`src/schedulers/kr_scheduler.py`, `src/utils/atomic_io.py`

## 2026-08-04 — fix(engine): 리뷰 잔여분 일괄 처리 — 보류 정책 2건 + P2 12건

전체 엔진 리뷰(같은 날 P0/P1 커밋)의 후속. 사용자 지시로 잔여 건 전부 진행.

### 정책 결정 2건
- **daily_max_trades 재도입**: 과거 "가용 현금이 게이트"로 제거됐으나 문서·대시보드가
  계속 한도를 표기 → 문서화된 동작으로 복원. BUY만 차단, 청산 무제한 (`engine.py`)
- **배치 T+1 시그널의 09:30~10:30 -8 페널티 면제**: `metadata.batch_signal` 마커 기반
  (sepa/rsi2/vcp 09:30 집행은 설계상 정상 — core_holding 면제와 동일 근거).
  장중 자동진입 sepa는 마커가 없어 페널티 유지. neutral 장 sepa 하드 차단(규칙 3-3)은
  **변경 보류** — 매수 빈도에 직접 영향이라 별도 데이터 검토 필요

### P2 수정 12건
- 진화 스케줄러 실행일 영속화 (`evolution_state.json`) — 20:30 윈도우 재시작 중복 방지
- 안전자산(KOFR) 매수/매도 제출 결과 확인 — 실패 시 상태 저장/clear 금지
- `SECTOR_ETF_MAP` 철강 069500(KODEX 200!) → **117680**(KODEX 철강) — 시장 전체
  상승을 철강 급등으로 오인하던 매핑 오류
- 대시보드 정산 수수료율 하드코딩 제거 → `FeeConfig` 파생 (0.000141→0.000140527)
- `modify_order` 킬스위치 검사 추가 (매수 정정 추격 차단) + `or` falsy 패턴 제거
- `position_multiplier` 적용 후 max_value 재클램프 — 부스트가 G3 전체 거부로
  변질되던 것 (시즈널리티 경로와 동일 패턴)
- **원자적 쓰기 헬퍼** `src/utils/atomic_io.py` 신설 → `evolved_overrides.yml`·
  exit stage 파일·`pending_signals.json`·`core_holding_state.json` 적용
  (파손 시 진화 파라미터 default 회귀/stage 소실 방지)
- ExitManager: ① 당일 매수 후 당일 익절 포지션의 initial_qty 영속화 폴백
  ② rollback_stage 레거시 다운그레이드 제거 (sell_all 실패 시 stage 부당 하락 →
  1차 익절 중복 매도 경로 차단) ③ **pending_stage 5분 자동 만료** (`pending_since`
  신설 — rollback 미호출 경로에서 분할 익절 영구 불능이던 무음 실패 해소)

수정: `src/core/engine.py`, `src/core/cross_validator.py`, `src/core/batch_analyzer.py`,
`src/core/evolution/config_persistence.py`, `src/schedulers/kr_scheduler.py`,
`src/strategies/exit_manager.py`, `src/execution/broker/kis_kr.py`,
`src/dashboard/data_collector.py`, `src/data/providers/sector_momentum.py`,
`src/utils/atomic_io.py`(신규)

## 2026-08-04 — fix(engine): 전체 엔진 흐름 합동 리뷰 — P0 4건 + P1 8건 수정

4개 영역(시그널 경로·청산 경로·스케줄러·리스크) 병렬 심층 리뷰 → 전 P0/핵심 P1을
본 세션에서 직접 코드 재검증 후 수정. 공통 패턴: **"로그에는 작동하는 것처럼 보이지만
실제로는 꺼져 있는 무음 실패"**.

### P0 (4건 — 전건 검증 후 수정)
1. **매도 폴백 전량 청산** (`engine.py`): 부분 매도(분할익절 10%·코어 트림) 지정가가
   90초 미체결 시 시장가 폴백 수량이 `pos.quantity` 전량 하드코딩
   → `_pending_quantities` 원 주문 수량으로 클램프
2. **포지션 교체 축출의 exit_exempt 가드 부재** (`engine.py`): 7개 청산 가드 중
   유일하게 누락. 자동매도 금지 087010(펩트론)이 정렬상 1순위 축출 후보였다
   → `exit_manager._exit_exempt` live set을 엔진 RiskManager에 주입 + 후보 제외
3. **당일 손절 재진입 금지 전면 미작동** (`risk/manager.py`): `_stop_loss_today` 등록
   코드의 호출자가 0건 (영속 파일이 디스크에 존재한 적 없음이 물증). V자 재돌파 요구·
   당일 1회 제한·스크리닝 제외 3중 방어가 전부 데드 코드
   → `record_exit(exit_type=stop_loss)`에서 등록 + 스크리닝 제외 참조를
   `bot.risk_manager`(실데이터)로 교정 (기존엔 항상 빈 engine 쪽 set 참조)
4. **daily_stats 파손 시 장중 풀 리셋** (`engine.py` + `kr_scheduler.py`): 비원자적
   쓰기 파일이 파손되면 재시작 시 일일손실 기준선 0 리셋 + 미체결 전량 취소 강행
   → 원자적 쓰기(tmp+os.replace) + 장중(08:50~15:40) 복원 실패 시 리셋 생략 fail-safe

### P1 (8건 수정)
- **min_stop_pct 클램프 축소** (`exit_manager.py`): 4% 하한이 급락 오버라이드(2.0~3.0%)·
  전략별 타이트 손절까지 무력화 → ATR 산출값(dynamic)에만 적용
- **장중급락 파라미터의 None TypeError + effective 트레일링 미동기화**: None 가드 추가,
  dynamic SL·effective TS 동시 조임, 레짐 적용 시 effective TS 동기화,
  vcp_breakout `_strategy_exit_params` 등록(기존 None 등록이 TypeError 원인)
- **섹터 맵 누수** (`engine.py`): 등록을 전 체크 통과 후로 이동 + 거부/clear_pending
  경로에서 엔진 맵 pop + 자정 리셋 clear (누적 시 섹터 한도 오차단)
- **`_idx_change` 데드코드** (`kr_scheduler.py`): 가중 등락률 대입 — 약세 주의구간
  (-0.5~-1.0%) "85점 컷 강화"가 4개월+ 미작동이었다
- **stale 매도 pending 잠김**: 취소 0건(이미 소멸)을 실패로 취급해 예약현금 1.015배가
  익일까지 잠기던 것 → 0건은 해제, API 예외만 유지-재시도
- **휴장일 from-import 스테일**: 월간 갱신이 낡은 스냅샷과 병합해 직전 갱신분 유실
  (2개월+ 무중단 시 추석 등 소실) → 모듈 속성 참조로 교체
- **스케줄러 루프 슈퍼바이저 신설**: outer-except 패턴 10개 루프(자정 리셋·배치 등)가
  예외 1건에 조용히 영구 사망 → `_supervised()` 래퍼로 60초 후 재기동 + 텔레그램 경보
- **팀 심의 배선 2건**: `bot.portfolio`(부재 속성)→`bot.engine.portfolio`,
  `engine._cross_validator`(오참조)→`engine.risk_manager._cross_validator`
  — shadow 표본이 "전 후보 게이트 차단"으로 무효 수집되고 있었다
- **ExitManager stage 파일**: 파일명을 저장 시점 날짜로 재계산(7일+ 무중단 후 재시작 시
  전량 소실 방지) + 빈 파일을 유효 상태로 취급(전일 stale stage 오복원 방지)

### 기록만 (수정 보류)
- `daily_max_trades`(10회) 미강제 — engine.py:753에 의도적 제거 주석 존재, 실제 제동은
  현금 게이트+max_daily_new_buys(5). 정책 재확인 필요
- 배치 T+1 전략(sepa/rsi2/vcp)의 09:30 실행 -8 페널티, neutral/sideways sepa 하드 차단
  (레짐 체계 이원화) — 설계 의도 확인 필요한 정책 사안
- P2 약 30건 상세는 리뷰 보고 참조 (수수료 하드코딩, 캐시 축적, 비원자 쓰기 잔여 등)

수정: `src/core/engine.py`, `src/risk/manager.py`, `src/schedulers/kr_scheduler.py`,
`src/strategies/exit_manager.py`, `scripts/run_trader.py`

## 2026-08-04 — feat(kr): 밸류코어(가치·성장 장기보유) 신설 — shadow 관측 개시

사용자 요청("가치주·성장주 30~40% 투자, 장기 보유")로 신규 라인 구축.
설계 문서: `docs/strategies/value-growth-core-design.md` (LLM 정성 검증 단계 포함 승인).

### Phase 0 — 백테스트 검증 (`quick_backtest --idea kr_value / kr_growth` 신설)
KOSPI 시총 상위 300 × 5개년(2021~2025 매년 4/1 리밸런스, 12개월 보유), DART 실데이터
1,282 종목-연도 관측치 (⚠️ 현재 시점 유니버스 — 생존 편향, 상대 비교 한정):
- **성장 버킷 채택**: 매출≥15%+영익≥25%+PER<25 → **+33.7% vs 베이스라인 +26.0%
  (+7.7%p, t=3.04, 연도승 4/5)**
- **가치 버킷 조건부**: B/M 최저평가 승률 61.7% vs 고평가 46.3% (구조 확인)이나
  평균 초과 +0.9%p로 약함, 퀄리티 결합 연도승 2/5 → shadow 관측으로 최종 판단
- 발견: 성장 버킷에서 "2년 흑자" 필터가 +34.1%→+24.9%로 수익 절삭 (턴어라운드 배제)
  — min_profit_years 완화는 shadow 관측 후 재검토
- pykrx 히스토리 펀더는 KRX 인증 장애로 불가 → DART+FDR+yfinance 조합 (실운용과 동일 소스)

### 구현 (Phase 1~3)
- **`src/signals/fundamentals/financials.py`** — `FinancialsProvider`:
  fnlttSinglAcnt 1콜 = 3개년 매출/영익/순익/자산/부채/자본 + 파생지표(YoY/ROE/부채비율/
  흑자연수/마진개선). 30일 캐시(실패 1일), asset_growth 패턴 미러링
  - ⚠️ DART 실측 함정 2건: 순이익 계정명 **"당기순이익(손실)"**(접두 매칭 필수),
    **fs_div 파라미터 무시**(항상 CFS+OFS 동시 반환 → 파싱에서 행 필터).
    1차 백테스트에서 이 버그로 퀄리티 표본 0건 → 수정 후 재실행
- **`src/signals/screener/value_growth_screener.py`** — CoreScreener 상속.
  사전필터(유동성·MA200×0.9·60일≥-15%·금융/지주 제외) → DART 재무 fail-closed →
  자격필터(2년 흑자·부채<200%) → 가치/성장 2버킷 스코어링(각 100점, 컷 70) →
  섹터 캡(업종당 1, 저PBR 쏠림 방지). PBR/PER은 후보군 내 상대 분위 배점
- **`src/signals/fundamentals/value_qualitative.py`** — LLM 정성 검증 (gpt-5.4):
  사이클 피크/이익의 질/디스카운트 성격/재평가 촉매 4항목×25점, 컷 60, fail-closed.
  판정은 `~/.cache/ai_trader/value_qualitative/`에 영속 (다음 분기 컨텍스트 재사용)
- **스케줄러**: `run_value_growth_shadow_scheduler` (kr_scheduler) — 매주 월 10:40,
  스캔→LLM→`~/.cache/ai_trader/value_growth_shadow.json` 저장→텔레그램 보고. **주문 없음**
- **`kis_market_data.fetch_stock_valuation`**: 업종명(`bstp_kor_isnm`) 필드 추가 (섹터 캡용)
- **`config/default.yml`**: `kr.strategies.value_growth_core` 블록 (shadow_mode: true)

### 운영 계획 (설계 §2·§8)
- shadow 2~4주 → 실배분 15% → 1분기 후 30% (배분 재편은 실배분 전환 시:
  gap 35→20, core 30→25, sepa 20→15, swing 5→0 — 전환 시점에 최종 재확인)
- 실배분 전환 시 필수: 주문 배선 + ExitManager 레짐 제외 등록(REGIME_EXIT_PARAMS
  덮어쓰기 사고 방지) + cross_validator 수급 규칙 예외 + strategy_allocation 키 등록

### 코드리뷰 반영 (P0 0 · P1 3 · P2 8 — P1 전건 + P2 5건 수정)
P1은 모두 "shadow 관측 데이터의 대표성" 훼손 유형이라 관측 시작 전 수정:
- **P1-1 유니버스**: 상속받은 `get_top_stocks(150)`이 설계(시총 3000억+)보다 좁음
  → `universe_limit` 설정화, 밸류코어 300 (코어홀딩은 기존 150 유지)
- **P1-2 배당 10점 미배선**: DIV 소스 부재로 실효 만점 90점이던 것을 배점 재분배
  (PBR 분위 20→25, 이익 안정성 10→15). 소스 확보 시 재도입 주석 명기
- **P1-3 LLM 대상 버킷 쏠림**: 글로벌 top-8 → **버킷별 top-4** (상대분위 기반 가치
  버킷이 구조적으로 고득점해 성장 버킷이 관측에서 밀리는 문제)
- P2: `x and x/1e8` 금지 패턴 제거 · 캐시 스키마 변경 시 TypeError → 무효화 처리 ·
  reasons 버킷 혼재 분리 · 월요일 공휴일 시 ISO 주 기준 다음 영업일 폴백 ·
  스캔 윈도우 10:40(장중) → **16:10(장외)** 이동 (KIS rate limit 경합 회피) ·
  LLM max_tokens 300→1000 (reasoning 토큰 절단으로 인한 오탈락 방지)
- 미수정 P2 (기록): `_FIN_MAX_CONSEC_FAIL` 가드가 사실상 불활성 (프로바이더가 예외를
  삼키고 None 반환 — 시간 예산 가드가 실질 방어선, fail-closed 방향이라 안전) ·
  quick_backtest 연구 스크립트 내 0-falsy 패턴 잔존

수정: `scripts/quick_backtest.py`, `src/signals/fundamentals/financials.py`(신규),
`src/signals/fundamentals/value_qualitative.py`(신규),
`src/signals/screener/value_growth_screener.py`(신규), `src/signals/screener/core_screener.py`,
`src/data/providers/kis_market_data.py`, `src/core/batch_analyzer.py`,
`src/schedulers/kr_scheduler.py`, `config/default.yml`
문서: `docs/strategies/value-growth-core-design.md`(신규), `docs/strategies/kr-strategies.md`,
`CLAUDE.md`

## 2026-08-03 — chore(us): earnings_drift 재활성화 **보류 종결** (pending-decisions #6)

EPS 서프라이즈 가드 배선 + 통계 검증까지 마쳤으나 **활성화하지 않고 종결**한다.

### 검증은 통과했다 (`quick_backtest.py --idea earnings_drift` 신설)
24개월 S&P500 3,561 이벤트 / 반응일 종가 매수 후 10일 보유:
- 갭≥3%만(EPS 무관, 기존 프록시 방식) **+0.39% < 베이스라인 +0.76%** —
  2026-04-18 비활성 사유("갭만 보면 sell-the-news 무방비")를 데이터가 확인
- **EPS beat≥10% + 갭≥5% + 갭유지 +1.71% · 승률 61.0% (t=2.13, n=123)** — 조건부 통과
- 원본: `results/quickbt_earnings_drift_20260803.csv`

### 그럼에도 보류한 이유 2가지
1. **US 미운용** — 사용자가 미국 시장 투자 계획 없음을 확인. 실제로 systemd 서비스는
   `--market kr`이라 US 스케줄러가 기동조차 하지 않는다. 켜도 실행되지 않는 코드였다
2. **finnhub EPS 커버리지 부족** — 실측(2026-08-03) 어제~오늘 발표분 중
   actual+estimate를 모두 가진 종목이 **18개뿐**(전부 S&P500 밖), 원본 재조회 시 504.
   가드가 fail-closed라 켜도 거의 발화하지 못한다. 재활성화 전 선결 과제로 기록

### 남긴 것 / 되돌린 것
- **되돌림**: `config/default.yml` earnings_drift `enabled: true → false`
- **유지**: `EarningsProvider.get_recent_surprises()`(finnhub 어제~오늘 EPS 서프라이즈,
  1일 캐시, |estimate|<0.01 제외), 스케줄러 스캔 경로 2곳의 fail-closed 가드,
  `_USEngineBundle._earnings_surprise`, quick_backtest 검증 아이디어,
  튜닝값(min_gap_pct 5.0 / max_holding_days 10) — 재개 시 그대로 사용
- 봇 재시작 불필요: 현재 서비스는 KR 전용이라 US 전략 설정이 로드되지 않는다

수정: `config/default.yml`, `scripts/quick_backtest.py`, `scripts/run_trader.py`,
`src/data/providers/earnings.py`, `src/schedulers/us_scheduler.py`
문서: `docs/strategies/us-strategies.md`, `docs/strategies/pending-decisions.md`, `CLAUDE.md`

## 2026-08-03 — feat(agents): 심의 슬롯 2→4 확대 + 4개월 잠자던 NameError 발굴

### 슬롯 확대 (10:30 / 11:30 / 13:00 / 14:00)
승격 기준 200표본까지 ~17영업일이 걸려 관측 기간 단축 목적.
~12건/일 → ~24건/일, 200표본까지 **~8영업일**.
- 슬롯 창(분+10, 시 경계) 겹침 없음 자체 검증. `done_today` set이 슬롯별 중복 방지.
- 13:00은 13:50 자본활용률 체크·13:30 빈슬롯 윈도우와 무관 (심의는 shadow).

### 리뷰 중 발굴 — `run_market_trend_monitor` NameError (P1)
Pyright 지적을 추적하니 실제 버그였다. `now`가 정의된 적 없는 스코프에서
`now.strftime(...)` 호출 (`e92e829`, 2026-03-30 도입).
바깥 `except Exception → logger.debug`가 삼켜서 저널에 한 줄도 남지 않았고,
그 뒤에 있는 **08:50 LLM 장전 진단이 4개월간 한 번도 실행되지 않았다**
(로그 grep 실측 0건). 체제 갱신 자체는 NameError 이전에 완료돼 무사했다.
- `now = datetime.now()` 정의 추가.
- 삼킨 핸들러를 debug→warning + 예외 타입 포함으로 격상 —
  debug 레벨은 NameError를 4개월 숨겼다.

### 검증
- Codex 리뷰: P2 1건(주석 "장중 2회" 잔존)만 지적 → 반영. 그 외 이상 없음 확인.
- 슬롯 창 겹침·시 경계 자체 검증 통과, py_compile 통과, 재시작 에러 0건.


## 2026-08-03 — fix(us-exit): 전략별 max_holding_days 배선 갭 해소

P2 리뷰에서 발견한 기존 갭의 후속 정리. US 전략 config의 `max_holding_days`
(SEPA 20일 등)가 ExitManager에 전달되지 않아 **전 전략이 글로벌 기본 10영업일**로
강제 청산되고 있었다. earnings_reversal 한정 임시 배선을 일반화했다.

- `us_scheduler._strategy_max_holding()` 헬퍼 신설 — strategy 문자열로 전략
  인스턴스의 max_holding_days 조회 (미매칭/미설정 None → 글로벌, **0은 무제한
  의미라 falsy 판정 없이 그대로 전달**)
- 배선 2곳: 매수 체결 등록 + 재시작 복구 재등록(pos.strategy → _symbol_strategy
  폴백). 상태 파일이 max_holding을 영속화하므로 재시작에도 유지
- sync_detected(전략 불명 외부 진입)는 의도적으로 글로벌 유지 — 주석 명시
- **행동 변화**: SEPA 신규 매수 보유 한도 10→20영업일 (config 의도값 복원).
  momentum은 config 미설정이라 종전대로 10일. 기존 오픈 포지션은 저장된 상태
  유지(신규 매수부터 적용)
- 검증: 헬퍼 단위 7케이스(0=무제한 포함) + 재시작 후 에러 0건

수정: `src/schedulers/us_scheduler.py` / 문서: `docs/risk/risk-and-exit.md`

## 2026-08-03 — feat(quant): P2 3건 — 연구 백테스터·어닝 리버설(비활성)·자산증가율 감점

P0/P1(ae22214)에 이어 awesome-systematic-trading 검토의 P2 항목 구현.
핵심 설계: **"아이디어 → quick_backtest 1차 검증 → 정식 백테스터 → BacktestGate"
3단 깔때기**를 만들고, 신규 전략은 검증 통과 전 활성화하지 않는다.

### P2-3. 신규 전략 1차 스크리닝 도구 (`scripts/quick_backtest.py` 신설)
- **연구 전용 venv 분리** (`venv-research/`, gitignore): vectorbt+numba를 운영 venv에
  설치하면 numpy(2.4.4) 충돌로 실거래 엔진이 깨질 수 있어 완전 격리
- 내장 아이디어 3종 + 실행 결과:
  - `tom` (turn-of-month): **10년 유효** (SPY 윈도우 일평균 +0.092% vs +0.052%,
    KOSPI/QQQ 동일 방향) but **최근 3년 소멸** → P1-1 오버레이는 소폭(×1.10)이므로
    유지하되 분기 재검증 필요 항목으로 문서화
  - `lowvol` (KR 저변동성 quintile): **P1-2 강한 지지** — Q5 고변동군 20일 포워드
    +0.41%·승률 39.6% vs Q1 +5.63%·66.1%. 감점 임계 σ≥4% = Q5 경계와 일치
  - `earnings_reversal`: **기각** — 아래 P2-1 참조
- 판정 가이드가 출력에 포함됨 (채택/기각 기준 명시)

### P2-1. US 어닝 리버설 전략 — 구현 후 **검증 기각** (`us/earnings_reversal.py`, enabled: false 고정)
- 발표 전 5거래일 낙폭 ≥5% → 발표 전 매수 → 발표 후 3일 내 청산 (드리프트의 거울)
- `eng._earnings_upcoming` 신설 (finnhub 캘린더 오늘~+2일, 일 1회 갱신) —
  스케줄러 양쪽 스캔 경로에서 발표 예정 종목만 평가 허용, **캘린더 없으면 발화 금지
  (fail-closed)**. 발표 관통 갭 리스크로 사이징 ATR×0.5 고정 절반
- **검증 결과 (깔때기가 첫 실전에서 작동)**: finnhub 소표본(90건)은 방향성 지지처럼
  보였으나(낙폭군 +2.99%), yfinance 어닝 이력으로 표본을 3,711건으로 늘리자
  **낙폭과대군 -0.33%·승률 46.8% < 베이스라인 +0.36% — 리버설 엣지 없음, 기각.**
  오히려 급등군 +0.97%(t=2.01)로 드리프트 방향이 유효 → earnings_drift 재활성화
  (EPS surprise 가드 부착) 검토 근거로 기록
- 코드·캘린더 인프라는 유지 (레짐 변화 대비 + 어닝 데이터 파이프라인 재사용).
  전용 StrategyType.EARNINGS_REVERSAL 추가 (EARNINGS_DRIFT 재사용 시 재시작 복원과
  청산 설정이 드리프트로 오귀속되는 버그 — 리뷰에서 발견·수정)

### P2-2. 코어홀딩 자산 확장 감점 (`fundamentals/asset_growth.py` 신설)
- DART `fnlttSinglAcnt` 자산총계(당기/전기) → 전년 대비 증가율. CFS→OFS 폴백,
  30일 디스크 캐시, corp_code 맵은 기존 DartChecker 재사용
- 감점 전용: ≥50% → -5 / ≥30% → -3 (데이터 없으면 0, fail-open)
- `run_full_scan` 4.5단계 `_enrich_asset_growth` (수급 보강과 동일 패턴)
- 실조회 검증: 삼성전자 +10.2%(감점 없음), SK하이닉스 +46.9%(-3), 카카오 +7.8%

수정: `scripts/quick_backtest.py`(신설), `src/strategies/us/earnings_reversal.py`(신설),
`src/signals/fundamentals/asset_growth.py`(신설), `src/signals/screener/core_screener.py`,
`src/schedulers/us_scheduler.py`, `scripts/run_trader.py`, `config/default.yml`, `.gitignore`
문서: `docs/strategies/kr-strategies.md`, `docs/strategies/us-strategies.md`,
`docs/operations/runbook.md`, `CLAUDE.md`

## 2026-08-03 — fix(agents): Bear 판정 기준 캘리브레이션 — 매수 경로 병목의 실체

입력 기아 수정(fdba63c) 후 전체 사이클을 정밀 추적한 결과, 더 깊은 병목이 나왔다.

### 매수 문턱의 산수
BUY_THRESHOLD=20 기준, 토론 결과별 필요 분석가 종합: 만장일치 지지(+20)면 ≥0,
분열(-10)이면 ≥30, 만장일치 반대(-40)면 ≥60. 그런데 분석가 종합의 **이론 상단이
~52**(fund≤40/tech≤55/news 실측≤61의 가중평균)라서:
- 만장일치 반대 = 절대 거부권 (문턱 60 > 상단 52) — 의도된 fail-closed
- 실질 매수 경로 = 만장일치 지지 단 하나 (분열 경로는 "좋은 날"만 턱걸이)

### 병목의 실체 — Bear는 ACCEPT를 낼 수 없었다
실측 **19/19 REJECT** (프로덕션 13 + 실험 6). 근거 최상 케이스(어닝서프라이즈+
동반순매수+기술적 건전, 종합 52)에서도 REJECT. 원인은 프롬프트 비대칭:
- Bear: "문제 없음은 허용되지 않는다"(양보 금지) + ACCEPT 판정 기준 부재
- Bull: "부실하면 솔직히 인정하고 반대하라"(양보 장려)
- R2 Bear: "리스크가 **해소**됐다면 ACCEPT" — 불가능한 문턱
모델은 지시대로 실패 서사를 쓴 뒤 자기 서사에 설득돼 REJECT한다.

연쇄: 만장일치 지지 폐쇄 → conviction≥0.75 불가 → **PM 오버라이드 죽은 조항**
→ shadow 관측이 BUY 표본을 못 얻어 "매수 판정 품질" 측정 자체가 불가능.
따라서 이 수정은 임계값 튜닝이 아니라 **측정 도구 수리**다.

### 수정 (`src/agents/researchers.py`)
실패 시나리오 제시 의무는 유지하고 판정 기준만 명시:
일반론(차익실현·변동성·선반영)에만 기댄 시나리오 → ACCEPT,
근거의 핵심을 무너뜨리는 구체적 사실 → REJECT.
R2 "해소됐다면" → R1과 같은 기준(치명적 vs 감수 가능)으로 정합화.

### 검증 — 근거 사다리 5단계 (실제 LLM, seed 고정)
| | 분석가 | Bull | Bear | 합의 | total | 판정 |
|---|---|---|---|---|---|---|
| A 최상 | 52 | 지지 | ACCEPT | +20 | 72 | BUY |
| B 좋음 | 33 | 지지 | ACCEPT | +20 | 53 | BUY |
| C 보통 | 20 | 반대 | ACCEPT | -10 | 10 | HOLD |
| D 약함 | 10 | 반대 | ACCEPT | -10 | 0 | HOLD |
| E 악재 | -20 | 반대 | REJECT | -40 | -60 | HOLD |

완전한 단조 사다리. 역할도 올바르게 재배치 — **Bear는 위험을 감지하고(E),
Bull은 매력을 요구한다(C·D는 Bull이 거른다)**. 캘리브레이션 전에는 Bear가
모든 걸 걸렀고(구분 없이), Bull의 인정 조항은 작동할 기회가 없었다.

### 정합성
- 재현성 원장: prompt_hash가 system 포함 sha256이라 변경 전후가 자동 분리 — 일치율 오염 없음.
- -40/BUY_THRESHOLD: 유지. Bear가 판별력을 가진 지금 만장일치 반대는 진짜 악재에서만
  나온다. 표본 누적 후 재검토.
- 표본 속도: ~12건/일 → 승격 기준 200표본까지 약 17영업일.


## 2026-08-03 — feat(quant): awesome-systematic-trading 검토 반영 4건 (P0×2 + P1×2)

[paperswithbacktest/awesome-systematic-trading](https://github.com/paperswithbacktest/awesome-systematic-trading)
(논문 전략 40여 개 재현 백테스트 + 라이브러리 카탈로그)를 전체 분석한 뒤,
우리 제약(KR 왕복 수수료 0.227%, 공매도 불가, 소자본, T+1)에 맞는 것만 선별 도입.
Qlib/FinRL 등 RL 계열·pairs trading·프레임워크 교체는 명시적으로 기각
(LLM 진화 시스템과의 해석가능성 충돌, 수수료 구조 불일치).

### P0-1. quantstats 성과 tear sheet (`src/analytics/quantstats_report.py` 신설)
- equity 스냅샷 108일치의 `daily_pnl_pct` → 일별 수익률 시계열 → quantstats HTML 리포트
  (자산 곡선 차분이 아니므로 입출금/외부계좌 편입에 왜곡 없음)
- 벤치마크: FDR KOSPI 1차 → pykrx 폴백 (KRX 인증 이슈는 2026-04-21 stock_master 사고와 동일 패턴)
- API: `GET /api/performance/quantstats`(6h 캐시, `?refresh=1`), `/status` — `kr_api.py`
- `/performance` 페이지에 📊 퀀트 리포트 버튼. `requirements.txt`에 quantstats 추가
- 검증: 생성 4.4초/393KB, 엔드포인트 200 확인

### P0-2. BacktestGate walk-forward 확장 (`backtest_gate.py`)
- 기간 3→6개월, 판정에 **구간승 기준 추가**: 2개월×3구간 중 2구간 이상 baseline 초과
- 단일 구간 총수익률만 보면 특정 레짐에 우연히 맞은 파라미터가 통과하는
  과적합 취약점(López de Prado) 보완. 한 구간에 개선이 몰린 후보는 총수익률이 좋아도 기각
- `_run_once`가 `_equity_curve`를 회수(외부 직렬화에는 미노출), `_segment_returns` 정적 메서드
- 타임아웃 600→900s. 실측: 6개월×2회 49초(캐시 워밍). 합성 곡선 단위 검증 +
  실데이터 e2e 검증(sepa.min_score 60→65 후보를 -28.5%p로 정상 기각) 완료

### P1-1. 캘린더 시즈널리티 오버레이 (`src/utils/calendar_seasonality.py` 신설)
- 독립 전략이 아닌 **사이징 배율 오버레이**: turn-of-month(월말 2+월초 3거래일) KR/US ×1.10,
  US 옵션만기주(3째 금요일 주) ×1.05. 부스트만 있고 차단/축소 없음
- KR: `engine.py` 사이징에 적용 후 max_position_pct 상한 재적용.
  US: `us_scheduler.py` ATR×체제×캘린더 통합(최대 ×1.155로 35% 상한 이내), 미 동부 날짜 기준
- KR 옵션만기주는 미적용 (논문 근거가 미국 시장). `CALENDAR_SEASONALITY=0`으로 비활성화
- 검증: 2026-07/08 경계일 11케이스 판정 정확

### P1-2. 코어홀딩 저변동성 감점 (`core_screener.py`)
- 일별 수익률 60일 σ(`ret_vol_60d`) 신설 — 기존 volatility_20d는 가격 수준 분산이라
  추세 종목에서 과대평가됨
- 감점 전용(σ≥4% -10 / ≥3% -6 / ≥2.5% -3): min_score 보정을 흔들지 않고 급등락형만 배제.
  2026-06-04 코어홀딩 -263k 사고(급락형 종목 stale 사각지대)의 진입 단계 예방
- reasons에 `고변동성 σx.x%(-N)` 태그 → 대시보드에서 감점 사유 확인 가능

수정: `src/analytics/quantstats_report.py`(신설), `src/utils/calendar_seasonality.py`(신설),
`src/core/evolution/backtest_gate.py`, `src/core/engine.py`, `src/schedulers/us_scheduler.py`,
`src/signals/screener/core_screener.py`, `src/dashboard/kr_api.py`,
`src/dashboard/templates/performance.html`, `requirements.txt`
문서: `docs/evolution/evolution-system.md`, `docs/strategies/kr-strategies.md`,
`docs/strategies/us-strategies.md`, `docs/operations/runbook.md`

## 2026-08-03 — fix(agents): 팀 심의가 매수로 이어지지 않던 원인 2건 (입력 기아)

심의 13건(8/2~8/3)이 전부 `stance=hold`, 신규 매수 0건이었다.
**예산 문제가 아니다** — `TraderAgent.propose()`에는 현금이 인자로도 들어가지 않는다.
분석가 입력이 굶고 있었다.

### 인과 사슬
지표 미전달 + 펀더멘탈 no-op → 유효 근거가 news 하나뿐 → Bull이 "근거 없음"을
이유로 REJECT(13/13) → 만장일치 반대 → `debate_adj = -40` → 총점 < `BUY_THRESHOLD(20)`.
분석가 점수만 보면 **3/9건이 이미 매수 기준을 넘겼는데** 토론 -40에 전부 뒤집혔다.

### 버그 1 — 지표가 한 번도 전달되지 않았다 (`kr_scheduler.py`)
```python
"indicators": (getattr(s, "indicators", None)
               or getattr(s, "metadata", {}).get("indicators")
               if hasattr(s, "metadata") else None),
```
파이썬은 `(A or B) if hasattr(...) else None`으로 묶는다. `SwingCandidate`에는
`metadata`가 없어서 **indicators를 갖고 있어도 항상 None**이었다.
기술적 분석가가 "지표 없음"으로 전량 실패(8/3 9건 중 9건). 보유 종목은 아예
`"indicators": None` 하드코딩.
→ `객체 → metadata → 스크리너 지표 캐시` 순으로 추출. 보유 종목도 캐시에서 채운다.

### 버그 2 — 펀더멘탈 분석가가 필드명을 전부 잘못 읽었다 (`analysts.py`)
`passed`/`reason`/`supply_demand`/`short_selling` → 실제는
`approved`/`block_reason`/`supply_demand_result`/`short_selling_result`.
하위 필드도 숫자가 아니라 bool(`foreign_net_buying`, `in_top50`)이었다.
`getattr(obj, name, default)`가 조용히 삼켜서 **항상 score=0**을 내면서
`confidence=0.7`을 주장했다 — 실패보다 나쁘다. 가중평균에서 뉴스 점수를
절반으로 희석시키기만 하는 유령 근거였다(13건 전부 score 0).
→ 실제 스키마로 재작성. 순매도 감점은 제거(bool은 "순매수 아님"까지만 말해준다).

### 실측 — 토론은 근거에 반응한다
동일 종목·프롬프트로 근거만 바꿔 실제 LLM 토론을 돌렸다.

| 근거 | Bull | Bear | 판정 | 보정 |
|---|---|---|---|---|
| fund 0 + news만 (수정 전 재현) | 반대 | 반대 | 만장일치 반대 | **-40** |
| fund 40 + tech 35 + news 61 | 지지 | 반대 | 의견 분열 | **-10** |

30점 스윙. 8/3 9건 재계산 시 1건이 HOLD→BUY(삼성E&A, total -10 → 22).

### ⚠️ 남은 구조적 제약 (설계 판단 필요, 이번에 건드리지 않음)
`-40`은 현실적 분석가 점수 범위(0~40)보다 크다. **만장일치 반대가 나오면 어떤
근거로도 매수가 불가능**하다. 의도된 fail-closed지만 캘리브레이션 재검토가 필요하다.
입력을 고쳤으니 며칠 관측 후 판단할 것 — 표본 없이 임계값부터 낮추면
검증 계층을 무력화하는 것과 같다.

### 검증
- 삼항 우선순위 버그 실증: `SwingCandidate`에 지표가 있어도 구버전은 `None` 반환.
- 수정 후 기술적 분석가가 `score=35 conf=0.7` 정상 산출.
- 펀더멘탈 5개 시나리오(기본/동반순매수/한쪽/공매도상위/검증실패) 점수 정상 분기.
- 봇 재시작 에러 0건.


## 2026-08-03 — feat(office): 에이전트 활동 타임라인 + 캐릭터 상세 + SSE 실시간 브리지

"가상 오피스에 인터랙션이 없고 실제 에이전트가 뭘 하는지 안 보인다"는 지적에서 출발.
점검해 보니 **배관은 멀쩡하고 내용이 비어 있었다** — API·SSE·정적 자산 모두 200이고
폴링도 정상인데, 보여주는 게 엔진 컴포넌트 8개의 한 줄 상태뿐이었다.

정작 트레이딩 팀은 매일 심의를 돌리고 있었다. 2026-08-03 기준 9건, 파일 101KB.
분석가 3인 채점 → Bull·Bear 토론(서로 다른 모델) → 트레이더 제안 → PM 승인.
이게 오피스에 한 글자도 안 나왔다.

### (B) 에이전트 활동 타임라인 — `/office` 하단
- `GET /api/team/verdict/detail` 신설 — Bull/Bear 발언 원문, 분석가 리포트(점수·확신도·데이터 신선도).
  목록 API는 `detail_available: true`를 반환하면서 정작 상세 경로가 없었다.
- `GET /api/team/verdicts`에 `date` 파라미터 + `dates`(보관 일자) 추가.
  `TradingTeam.load_date()` / `available_dates()` 신설, `load_today`는 그 위에 얹었다.
- 카드 클릭 시 상세 조회(지연 로딩). 토론 라운드별 발언을 Bull(초록)/Bear(빨강)로 구분,
  사용 모델(`gpt-5-mini` / `gemini-3.1-flash-lite`)까지 표시.
- 분석가 리포트는 `age_minutes > 60`이면 노란색 — 오래된 데이터로 매긴 점수임을 드러낸다.

### (A) 캐릭터 상세 — 클릭해도 빈칸이던 문제
상위 앱은 `label`(번들 116회 참조)·`reasonCode`·`hint`·`activeFile`·`skill`을 상세 패널에 쓰는데
우리는 `hint`만 가끔 채우고 나머지는 항상 null이었다. `office.html`은 "캐릭터를 클릭하면
상세 상태가 열립니다"라고 안내하고 있었다.
- `_team_snapshot()` 신설 — 심의 파일을 **mtime 기준 캐시**(SSE가 2초마다 파생을 호출한다).
- `qa` 검증관 = 팀 심의 결과(종목·토론 요약·합의 여부), `res` 전문가팀 = 분석가 채점 내역.
- `arch`·`dev`·`designer`에 `skill` 부여. `workflow`에 심의 건수, `mood`에 "매수 0건" 반영.

### (SSE) 실시간 브리지
iframe 번들에 `protocol==='https:' && hostname!=='localhost' → EventSource 비활성` 가드가 있어
공개 도메인에서는 앱이 **SSE를 스스로 끄고** 폴링만 쓰고 있었다(유휴 시 백오프까지).
서버 `/api/office/status/stream`은 멀쩡히 동작 중이었다.
- 부모 창이 SSE를 받아 iframe으로 `postMessage`. 앱 리스너가 `source===window.parent`를
  허용하므로 번들 수정 없이 우회된다. 재연결은 지수 백오프(2초→최대 30초).
- 상단에 라이브 배지 추가. iframe 자체 폴링은 백업으로 유지된다.

### ⚠️ 표기 정정 — 승인 ≠ 매수
심의 9건이 전부 `approved=true`인데 `stance`는 전부 `hold`였다.
`approved`는 "PM이 제안을 승인했다"는 뜻이고, `hold` 제안을 승인해도 **신규 매수는 0건**이다.
초안은 이를 "승인 9 · 거부 0"으로 표시했는데 매수 9건으로 오독된다.
→ 목록·캐릭터 모두 **stance 기준**으로 바꿨다: `매수 0 · 보류 9 · 거부 0`.
`mood`의 "일은 했는데 성과 없음" 판정도 `approved==0`에서 `buys==0`으로 정정했다.

### 검증
- `/office`·`/api/office/status/stream`·`/api/team/verdicts`·`/api/team/verdict/detail`
  전부 공개 도메인에서 200, SSE 실수신 확인.
- 상세 API가 토론 4턴(라운드별 Bull/Bear + 모델명)과 분석가 리포트 3건을 정상 반환.
- HTML 구조 검증(미닫힌 태그 0), 봇 재시작 에러 0건.


## 2026-08-03 — fix(batch): 대기 시그널 이월을 스킵 사유별로 분리 (13:50 윈도우 복구)

직전 커밋(`b27790b`)에서 돌파 대기분만 이월했는데, 남은 문제를 사유별로 마저 정리했다.

### 문제
`execute_pending_signals()`가 끝에서 pending을 비우므로, 09:01 이후 윈도우
(12:30 낮스캔·13:50 자본활용률 체크)는 사실상 빈 파일을 읽었다.
특히 **13:50은 스캔 없이 execute만 호출**해서 "자본 미활용 시 추가 진입"이
SEPA/RSI2 등 모든 전략에서 한 번도 동작한 적이 없다.

전량 이월은 위험하다 — 갭다운으로 걸러진 신호를 오후에 재시도하면 게이트의
취지를 정면으로 뒤집는다. 그래서 사유별로 나눴다.

### 분류 기준 — "상태가 바뀌면 통과할 수 있는가"
`batch_analyzer.CARRY_REASONS`에 정의. 루프 내 스킵 지점 **12곳 전부** 분류했다.

| 이월 (7) | 폐기 (4 + 상한 초과) |
|---|---|
| `quote_fail` 조회 실패 — 일시적 API 장애 | 만료 — 시간이 지나면 더 확실히 만료 |
| `breakout_wait` 돌파 미달 — 장중 돌파 가능 | SEPA 14:30+ — 이후 시각은 더 늦어질 뿐 |
| `above_band` 밴드 상단 초과 — 눌리면 복귀 | 갭다운 — 악재 의심 종목은 당일 손대지 않는다 |
| `gap_up_score` 갭업 점수 미달 — 갭 축소 시 통과 | 이미 보유 중 — 재시도 대상 아님 |
| `intraday_gate` 급락 게이트 — 해제 시 통과 | |
| `strategy_limit` 전략 한도 — 청산 시 슬롯 | |
| `error` 실행 예외 — 일시적 | |

- **갭다운을 폐기로 둔 이유**: 오후에 반등해도 진입 근거(전일 종가 기준 스캔)는
  이미 무효다. 게이트가 막으려던 상황을 몇 시간 뒤에 통과시키는 셈이 된다.
- **SEPA 14:30+를 폐기로 둔 이유**: 오늘 안엔 절대 통과할 수 없고, 익일로 넘기면
  하루 지난 근거로 진입하게 된다.

### 안전장치
- `PendingSignal.retry_count` 신설 + `MAX_CARRY_RETRIES = 8`.
  재시작이 반복되면 윈도우 수와 무관하게 재시도가 누적될 수 있어 둔 폭주 방지선이다.
  만료(익영업일 15:30)가 1차 방어선, 이건 그 안에서의 2차선.
- 중복 매수는 기존 "이미 보유 중" 체크가 막는다 — 이월분도 매번 통과해야 한다.
- 이월 건수를 사유별로 로깅: `[배치분석] 다음 윈도우 이월 N개 (사유 n, ...)`.

### 부수 효과 (개선)
재시작 시 `pending_signals.json`이 비어 있으면 스케줄러가 "장 시작 후 스캔 미실행"으로
오판해 풀백 스캔 + 재실행을 돌렸다(`last_execute_date`가 메모리라 재시작 후 초기화됨).
이월로 파일이 유지되면서 이 중복 실행 경로가 줄어든다.

### 검증
- 스킵 지점 정적 감사: 12곳 전부 분류 확인 (이월 8 / 폐기 4).
- 정책 단위 테스트: 11개 사유 판정, 상한 8회 차단, 만료 건 제외,
  `retry_count` 비영값 JSON 왕복 보존.
- 구버전 JSON 하위호환 (`retry_count` setdefault).
- 봇 재시작 에러 0건, 종료 `Stopping`→`Stopped` 동일 초.

### 남은 제약 (코드 문제 아님)
13:50 추가 진입은 `현금 비중 > 25%` 조건이 붙어 있다. 현재 현금은 자본의 0.5%라
이월분이 있어도 이 경로는 실행되지 않는다 — 자금 확보 시점부터 실효가 생긴다.


## 2026-08-03 — fix(discovery): VCP 돌파 대기 시그널이 첫 윈도우에서 삭제되던 문제

`19c8e1a`(선행 발굴 라인) 리뷰 중 발견. 조건부 돌파 진입의 핵심 전제가 깨져 있었다.

### 문제
`execute_pending_signals()`는 끝에서 `self._pending = []` → `_save_json()`으로
대기 시그널 파일을 통째로 비운다. 돌파 트리거 미달로 스킵한 시그널도 여기 휩쓸려
삭제됐다. 코드 주석과 문서는 "pending을 유지한 채 스킵 → 09:01/12:30/13:50 재확인"이라고
적혀 있었지만, 실제로는 **첫 실행 윈도우에서 사라졌다**.

결과적으로 VCP 시그널은 "09:01 시점에 이미 트리거를 넘긴 경우"에만 진입할 수 있었다.
아직 안 움직인 종목을 돌파 순간에 잡겠다는 라인의 목적 자체가 무력화된 상태였다.
(12:30 낮 스캔이 `run_morning_scan()`으로 재탐지하므로 완전히 죽지는 않았으나,
같은 날 장중 돌파를 잡는 경로는 없었다)

### 수정 (`src/core/batch_analyzer.py`)
- `carry_over` 목록 추가 — 돌파 대기로 스킵한 시그널만 담는다.
- 종료 시 `self._pending = [s for s in carry_over if not s.is_expired()]`.
  전량 삭제 → 대기분만 이월. 만료(익영업일 15:30) 건은 제외.
- 재진입 중복은 기존 "이미 보유 중" 체크(`batch_analyzer.py:1086`)가 막으므로
  이월로 인한 중복 매수는 발생하지 않는다.

### 검증
- 하위호환: 구버전 JSON(entry_mode 키 없음) 로드 시 `close`/`0.0` 기본값 정상 주입.
- 이월 필터: 만료 1건 + 유효 1건 중 유효분만 유지. `to_dict()`↔`from_dict()` round-trip 일치.
- 봇 재시작 후 에러 0건. 종료도 `Stopping`→`Stopped` 동일 초 완료(SIGKILL 없음)로
  `19c8e1a`의 종료 경로 수정이 실측 확인됐다.

### 부수 정리
- `config/evolved_overrides.yml` `_meta`에 `strategy_allocation.vcp_breakout` 이력 추가.
  배분 합계가 90% → 100%가 됐는데(다른 전략 축소 없이 미배분분에 얹음) 근거가
  기록되지 않아 추적이 끊겼다. 이 저장소는 배분 변경 근거를 `_meta`에 남기는 규약이다.
- `docs/strategies/kr-strategies.md` — 진입 밴드 상단(`max_entry_price`)과 이월 규칙 명시.

### 함께 확인된 것 (이번 변경 아님, 별도 판단 필요)
13:50 자본활용률 체크는 스캔 없이 `execute_pending_signals()`만 호출하는데,
직전 윈도우가 pending을 비우므로 **모든 전략에서 사실상 빈 파일을 읽는다**.
이번 수정으로 돌파 대기분은 13:50에 재확인되지만, SEPA/RSI2의 "자본 미활용 시 추가 진입"은
여전히 동작하지 않는다. 스킵 사유(갭다운·점수미달 등)별로 재시도 가치가 달라
일괄 이월은 위험하므로 별도 결정이 필요하다.


## 2026-08-03 — feat(discovery): 선행 발굴 라인 신설 + 재시작 SIGKILL/코어 과다스캔 수정

### 배경 — 발굴 파이프라인 진단
"상승 가능성이 높은 종목을 미리 찾는다"는 관점에서 발굴 경로를 전수 점검한 결과,
**후보 유입 통로가 전부 후행적**이었다.

- 실시간 스크리닝(5분)의 1차 소스 8개가 전부 "이미 움직인 종목의 순위표"
  (거래량 급증 / 등락률 / 신고가 / 기관·외국인 순매수 / 네이버 순위 / 뉴스 호재)
- 배치 스캔 유니버스 218개 = 시총 상위 200 + 등락률 50 + 수급 100 → **시총 200위 밖
  종목은 이미 급등해야만 유니버스에 진입** (전체 2,800종목의 7.8%)
- VCP(변동성 수축 = 돌파 직전 패턴)는 이미 구현돼 잘 작동했으나 **오버레이 가점으로만**
  사용 — `candidate.score < 50`이면 스킵, RSI2/SEPA 필터 통과자에만 적용.
  VCP는 정의상 "아직 안 움직이고 거래량도 줄어드는" 패턴이라 그 두 필터를 통과하기 어렵다.
  실측 7/31: **VCP 12종목 탐지 → 오버레이 반영 2종목**

### P1. VCP 독립 발굴 라인 (`vcp_breakout`)
- `swing_screener._filter_vcp_breakout()` 신설 — RSI2/SEPA와 무관하게 독립 후보 생성
- VCP 탐지를 복합 점수 계산 **이전**으로 이동 (VCP 후보도 수급/재무 점수를 받도록)
- 진입은 종가가 아니라 **20일 고점 +0.5% 돌파 확인가**, 손절은 수축 저점(최대 -8%)
- `StrategyType.VCP_BREAKOUT` 신설, allocation 10% (default.yml + evolved_overrides.yml 양쪽)
- 하락장에서는 SEPA와 동일하게 차단, 주의장에서는 동일하게 기준 상향
- 오버레이 Layer 3(VCP 가점)은 `strategy == "vcp_breakout"`이면 스킵 (이중 가점 방지)
- **임계값을 실측으로 조정**: 초안 min_score=70은 실측 분포상 하루 1~5개뿐이라
  라인이 사실상 죽는다. MA정배열·거래량감소·수축2회를 별도로 강제하므로 이중 게이트 →
  **60으로 하향**. 우선주(종목코드 끝자리≠0)는 유동성 문제로 배제
- 탈락 사유 집계 로그 추가 — "왜 후보가 안 나오는가"를 추측이 아니라 수치로 확인

### P2. 유니버스 선행 통로
- 시총 상위 조회 **200 → 350** (설정 `kr.universe_leading.top_cap_limit`)
- 수급 누적(SupplyTrendDetector) / 직전 스캔 VCP 수축 종목을 유니버스에 편입
  (순위 API에 안 잡히는 수축 종목이 다음날 유니버스에서 탈락하는 것 방지)
- **실측: 유니버스 218 → 358종목 (+64%), SEPA 후보 9~11 → 18개**

### P3. 조건부 돌파 진입
- `PendingSignal.entry_mode / breakout_trigger` 추가 (JSON 하위호환 setdefault)
- `entry_mode="breakout"`이면 현재가가 트리거를 넘을 때만 발행, 아니면 pending 유지
- 프리장 검증(갭다운 취소 / 반등 취소 / R-R 재계산)은 entry=종가를 전제하므로
  돌파 모드에서는 건너뜀 — 안 그러면 트리거 대비 항상 음수라 전량 오취소된다
- ⚠️ 리뷰 정정: "08:20~19:30 11시간 공백"은 오독이었다. 낮 추가 스캔(12:30) +
  13:50 자본활용률 재실행이 **이미 존재**한다. 장중 스캔 신설은 하지 않았다.

### 운영 이슈 2건
1. **재시작마다 90초 SIGKILL** (최소 30시간 이상 모든 재시작이 이 경로)
   - 원인: `stop()`이 `running=False`만 세팅하고 태스크를 취소하지 않아
     `gather()`가 스케줄러 `sleep(5~10분)`과 대시보드 SSE 루프를 끝까지 기다림
   - 수정: `asyncio.Event` 기반 즉시 취소 경로 + 15초 타임아웃 후 강제 진행
   - **초기화 중 SIGTERM도 무시되던 구멍**을 별도로 발견해 수정
     (`_stop_event`를 `initialize()` 앞에서 생성 + 초기화 후 재확인)
   - 대시보드 `AppRunner(shutdown_timeout=5)` — 기본 60초라 마지막까지 남던 태스크
   - **실측: 90초 SIGKILL → 15초 정상 종료**
2. **CoreScreener 과다 실행** — 7/31 15:00~15:09에 유니버스 146종목 풀스캔 7회
   - 원인: fill_window가 4~10분 구간인데 루프는 1분 주기. 매수가 성사돼야만
     `last_fill_date`가 설정되므로 현금 부족 시 윈도우 내내 매분 재스캔
   - 수정: 윈도우 단위 시도 키(`last_attempt_key`)로 리밸런싱/빈슬롯 각 1회 제한

### 검증
- 실서비스 스캔 2회 실행: 유니버스 358종목, VCP 탐지 18종목,
  독립 라인 계측 `채택 0개 (중복 7, 점수미달 7, MA비정배열 2, 거래량미감소 1, 우선주 1)`
- 과거 5일 VCP 캐시로 라인 검증: **평균 4.0개/일 통과** (중복 제외 전),
  실측 중복률 39% 적용 시 실질 2~3개/일. 8/3 채택 0개는 하락장(KOSPI 20일 −13.8%)
  + 상위 종목이 SEPA와 겹친 결과이며 라인 자체는 정상 동작
- 재시작 3회 모두 SIGKILL 없이 15초 내 종료

### Codex 독립 리뷰 반영 (P1 3건 / P2 4건)
| 지적 | 판정 | 조치 |
|---|---|---|
| caution 레짐 VCP 기준이 SEPA config에 종속 (`sepa.min_score+10`) | **실제** | VCP 자체 `min_signal_score+10`로 분리. SEPA 튜닝이 VCP 문턱을 바꾸던 결합 제거 |
| `atr_14`로 통과시키고 metadata엔 `atr_pct=0` 저장 | **실제** | `calculate_all()`은 `atr_pct`를 만들지 않음을 확인 → **모든 VCP 시그널이 atr_pct=0**이었다. 확인한 값을 그대로 전달 (둘 다 % 단위라 환산 불필요 — Codex의 "가격으로 나누라"는 제안은 오히려 틀림) |
| VCP 점수 60~69 구간에서 복합점수 **음수 보정** | **실제** | 기준점 70→60으로 재정렬 + 하한 클램프 (편입 직후 감점되던 모순) |
| `detect_all()` 동기 호출로 이벤트 루프 블로킹 | **실제** | `asyncio.to_thread` 래핑 (유니버스 확대로 블로킹 시간도 함께 증가) |
| 리밸런싱/빈슬롯이 `last_attempt_key` 공유 | **실제** | 키 분리 — 뒤 경로가 앞 경로의 시도 상태를 지우던 문제 |
| 취소한 `gather_task`/`stop_waiter` 미회수 | **실제** | 자식 태스크 정리가 끝난 `finally` 시점에 회수. 초안대로 취소 직후 3초만 기다리면 그때는 아직 `done`이 아니라 회수가 안 된다(실측으로 확인) |
| default.yml ↔ evolved_overrides.yml **경로 불일치** | **오탐** | `config.py:240`이 `risk_config → kr.risk`로 매핑. 기존 키 전부 같은 규약 |

**검증 중 추가로 드러난 2건 (종료 경로가 정상화되며 노출)**
- `DashboardServer.stop()` 이중 호출 → `Site is not registered in runner` 오류.
  `run()`의 finally와 봇 `shutdown()`이 각각 호출하는데, 전에는 SIGKILL이 먼저 나서
  두 번째 호출이 도달하지 않아 가려져 있었다. → `_stopped` 멱등 가드
- `_GatheringFuture exception was never retrieved` → 위 회수 로직으로 해소
- **최종 실측: 종료 10초, SIGKILL·경고 0건**

**미반영 2건 (의도된 트레이드오프, 문서화로 대체)**
1. VCP 후보를 RSI2/SEPA와 **사전** 중복 제거 → 그 종목이 최종 시그널을 못 만들어도 VCP로 복구되지 않음.
   지적 자체는 정확하나, 제안된 "exclude 제거 후 최종 단계 dedupe"는 이 시점 후보 점수가 전부 0이라
   먼저 들어온 쪽이 이기게 되어 실효가 없다. 동일 종목 이중 노출 차단이라는 기존 설계를 유지한다.
   실측 중복률 39%(18개 중 7개)를 계측 로그로 상시 관측 가능.
2. 돌파 모드가 프리장 검증(갭다운 취소/반등 취소/R-R)을 우회 → 검증들이 전부 `entry=전일종가`를
   전제하므로 트리거 대비로는 항상 음수가 나와 전량 오취소된다. 트리거 통과 자체가 상승 확인이고
   `max_entry_price` 상한이 추격을 막으므로 현 단계에서는 수용.

> ⚠️ 현재 현금 78,238원(자본의 0.5%) — 발굴 개선분은 자금 확보 시점부터 실효가 발생한다.
> 대표 결정에 따라 펩트론 포지션은 그대로 유지.

## 2026-08-03 — refactor(principles): CORE PRINCIPLES 전면 개정(21→28) + 검증값 미적용 버그 3건

### 배경
전략이 단타 → 스윙/코어 중심으로 바뀌었는데 `CORE_PRINCIPLES`는 예전 문구 그대로였다.
Codex 교차 검증에 붙여 보니 **원칙이 코드보다 강하게 쓰여 있었다** —
"예외 없이", "전면 중단", "SEPA만", "필수"가 전부 실제 동작과 달랐다.
원칙은 LLM 크로스검증 컨텍스트로 주입되므로, 틀린 원칙은 그대로 잘못된 판단 근거가 된다.

### 원칙 개정 (`src/core/evolution/trading_principles.py`, 21 → 28개)
- 헤더에 **"원칙은 불변이 아니다"** 명시 — 전략이 바뀌면 원칙도 바뀐다. 다만 근거 없이는 못 바꾼다.
- 폐지 전략(`rsi2_reversal`·`theme_chasing`) 전제 원칙 삭제, 코어홀딩·팀 합의·진화 게이트 원칙 신설.
- 코드와 어긋난 서술 정정 (Codex 3라운드 지적 반영):
  | 원칙 | 개정 전 (사실과 다름) | 개정 후 |
  |------|------|------|
  | CORE-001 | "예외 없이 즉시 청산" | `exit_exempt`·`KILL_SWITCH_ALL` 2가지 예외 명시 |
  | CORE-002 | "-5% 초과 시 전면 중단" | **시장 회복세일 때만** 방어 전략 허용, -12.5% 이하 전면 중단 |
  | CORE-004 | universal | KR 전용 (ATR 1.2배 하드차단은 KR 자동진입 경로만, US엔 없음) |
  | CORE-029 | "동시 보유 8종목" | 비코어 8슬롯(잔여비율 가중) **+ 코어 3개 별도** — 실제 보유는 11개 초과 가능 |
- `scope="universal"` 8건을 `KR`로 분리 — US는 일일손실 -3%·10종목·35%·현금 10%로 값이 다르다.

### 실효 버그 3건 (원칙 검증 과정에서 발견)
1. **SEPA 1차 익절이 검증값을 한 번도 안 썼다** (`scripts/run_trader.py`)
   2026-08-02 백테스트로 `+10%/10%`를 검증하고 `default.yml`을 고쳤는데,
   `_strategy_exit_params["sepa_trend"]`에 `+5%/20%` 하드코딩이 남아 config를 덮어쓰고 있었다.
   → 해당 키 제거, `register_position(first_exit_pct=None)` → config 상속.
   (현재 보유는 `087010`(exit_exempt) 1건뿐이라 기존 포지션 영향 없음)
2. **SEPA 14:30 차단이 15:00~15:29를 통과시켰다** (`src/core/batch_analyzer.py`)
   `now.hour >= 14 and now.minute >= 30` → `minute=0 < 30`이라 15:00대가 거짓.
   → `(now.hour, now.minute) >= (14, 30)` 튜플 비교로 수정. 오버나이트 갭 리스크 노출 구멍이었다.
3. **폐지 전략이 손실한도 예외 목록에 잔류** (`src/risk/manager.py`)
   `defensive_strategies`에 `rsi2_reversal`이 남아 있었다. 지금은 `enabled=false`라 무해하지만,
   재활성화 시 -5% 초과 구간에서 조용히 허용된다. → 제거.

### 대시보드 — 원칙 하드코딩 제거 (`/principles`)
`principles.html`이 원칙 21개를 HTML에 직접 박아 두어 개정 전 상태로 굳어 있었다
(삭제된 CORE-005/009/017/019 표시, 신규 22~032 누락).
- `GET /api/principles` 신설 (`src/dashboard/kr_api.py`) — `CORE_PRINCIPLES` 원문 반환.
- 카드 목록을 JS 동적 렌더링으로 교체. 카테고리 미등록 값도 자동 그룹 생성, 모든 문자열 `esc()` 이스케이프.
- **코드가 단일 소스** — 앞으로 원칙을 고치면 대시보드가 자동으로 따라온다.
- 청산/게이트 설명 섹션의 낡은 수치 2건도 정정 (`-1.5%` → `-0.5%`(코어 -2.0%), "전면 중단" → "방어 전략만 허용").

### 문서
- `docs/risk/risk-and-exit.md`
  - 분할익절 변경 시 고칠 곳 **4 → 5곳** (`run_trader.py`의 `_strategy_exit_params` 추가).
    이번 버그가 정확히 이 5번째를 놓쳐서 생겼다.
  - 레짐별 파라미터 표를 실제 `REGIME_EXIT_PARAMS` 값으로 갱신 (표가 2026-08-02 이전 값이었다).

### 검증
- Codex 3라운드 교차 검증 (지적 → 수정 → 재검증). 마지막 라운드 지적 4건 전부 코드로 확인 후 반영.
- Codex 오판 1건 확인: `daily_exit_cooldown_threshold`가 "기본 0이라 비활성"이라는 지적은 사실과 다름
  (`RiskConfig` dataclass 기본값은 3, 분기 정상 동작).
- 봇 재시작 후 에러 0건, `/api/principles` 28개 정상 서빙.


## 2026-08-03 — feat(dashboard): 가상 오피스 — 엔진 상태 픽셀아트 시각화 (`/office`)

### 배경
숫자 카드로는 "지금 봇이 뭘 하고 있는지"가 한눈에 안 들어온다.
[KbWen/agent-virtual-office](https://github.com/KbWen/agent-virtual-office)(MIT)를 붙여
엔진 상태를 **8명 캐릭터가 있는 사무실 한 장면**으로 보여준다.

### 통합 방식 — 정적 번들 + Python 브릿지
원본은 React 19 + Vite + 자체 node 서버(5174)다. 그대로 띄우면 프로세스와 포트가 늘어나
**단일 포트 8080 원칙**이 깨진다. 그래서 한 번 빌드해 정적 파일로 넣고 상태 API만
aiohttp로 다시 구현했다 — **런타임에 node 프로세스 없음**.

| 파일 | 내용 |
|---|---|
| `src/dashboard/office_api.py` (신규) | 상태 브릿지. 엔진 파생 + POST + Claude Code 훅 파일 3소스 병합 |
| `src/dashboard/templates/office.html` (신규) | `/office` 페이지 (nav + 역할 범례 + iframe) |
| `src/dashboard/static/office/` (신규) | 빌드 산출물 (upstream `685e767`, v1.6.4) |
| `tools/office/` (신규) | `build.sh` + `ko.json` — 재현 가능한 재빌드 |
| `src/dashboard/server.py` | `/office` 라우트 + `/api/office/*` 등록, `/static/office/assets/` 캐시 예외 |
| 템플릿 8개 + `mobile-v2.js` | 네비게이션에 "오피스" 추가 (상단 pill + 모바일 하단 nav) |

### 역할 매핑 (운영 8명 + 전문가 7명 → 캐릭터 8명)
| role | 캐릭터 | 소스 |
|---|---|---|
| pm | 총괄 | `bot.running` / `engine.paused` / 세션 |
| arch | 체제분석 | `market_regime` (+LLM 코멘트) |
| dev | 스크리너 | `screener._last_screened`, `signals_generated` |
| qa | 검증관 | `cross_validator.get_stats()` |
| ops | 집행관 | `_pending_orders`, `orders_submitted/filled`, KILL_SWITCH_ALL |
| res | 전문가팀 | `expert_orchestrator.agents`, `theme_detector._themes` |
| gate | 리스크 | `can_trade`, 킬스위치, 일일손실 |
| designer | 진화 | `evolution/advice_*.json` → 없으면 `evolution_state.json` |

mood는 킬스위치/일일손실/체결대기 건수로 결정 (`frustrated`/`stuck`/`intense`/`smooth`/`idle`).

### upstream 패치 3가지
1. **API 경로** `/api/status` → `/api/office/status` — 대시보드가 이미 `/api/status`를
   KR 봇 상태로 쓰고 있어 **이름이 정면 충돌**했다.
2. **한국어 로케일** `ko.json` 추가 + 기본 언어 `ko`. 캐릭터 이름도 트레이딩 역할명으로 교체
   (개발자→스크리너, 문지기→리스크, 디자이너→진화 …). 말풍선도 트레이딩 맥락으로 다시 씀.
3. `index.html` 제목/설명 한국어화 + 외부 OG 이미지 메타 제거.

### 외부 신호 (Claude Code / CI)
- `POST /api/office/status` — shorthand `{"dev":"working"}` / full format 모두 허용.
  알 수 없는 role 폐기, 잘못된 status는 `idle`로 강등, 16KB 초과 413.
  `OFFICE_STATUS_TOKEN` 설정 시 Bearer 인증 요구.
- upstream 훅은 HTTP가 아니라 **파일**(`~/.claude/office-status*.json`)로 상태를 남긴다.
  브릿지가 이 디렉토리를 스캔해 자동 병합하므로 훅 등록만 하면 된다.
- 외부 신호는 **역할별 5분 TTL** — 만료되면 엔진 파생 상태로 자동 복귀.

### 성능
- GET은 ETag/304 지원 + 내용 무변경 시 `_seq` 유지 → 프론트 중복 렌더 없음
- 파생 계산 3초 캐시, 훅 스캔 2초 캐시, 진화 파일 확인 60초 캐시
- SSE는 변경 시에만 전송 (그 외 keepalive)
- `/static/office/assets/`는 파일명 해시가 있어 `immutable` 캐시 허용 (500KB 재다운로드 방지)

### 검증
- 단독 aiohttp 서버로 9개 시나리오 통과 (GET/304/shorthand/full/병합/잘못된 JSON/lang/SSE/훅 파일)
- 실서비스 재시작 후 `/office` 200, 8역할 실데이터 표시 (`장 마감 · 체제 중립`, 포지션 1/3, 전문가 8명, 테마 4건)
- headless Chromium 렌더 확인 — 콘솔 오류 0건

> 상세: `docs/operations/virtual-office.md`

## 2026-08-03 — fix: LLM 재현성 50% → 100% (seed 고정 + 빈 응답 제거)

원장을 만들자마자 드러난 재현성 미달을 해결했다. 원인이 **둘**이었고 각각 다르게 잡았다.

### 원인 ① 빈 응답 — `success=True`인데 `content=''`
- 직접 API 호출 20회에서는 재현되지 않았고, `LLMManager` 경유 6회 중 1회 발생.
  예산·rate limit 문제가 아니라 gpt-5 계열이 200에 빈 본문을 주는 경우였다.
- **해결**: `reasoning_effort` `"low"` → `"minimal"` + 빈 응답 시 1회 재시도.
  실측(각 5회): low는 reasoning 128~320토큰/총 236~437, minimal은 reasoning 0/총 112~156.
  품질 차이 없이 토큰만 줄었고 빈 응답 여지도 함께 줄었다.
- `LLMManager.complete_with(retry_on_empty=)` 신설 (기본 0 = 기존 동작 유지).

### 원인 ② 샘플링 비결정성 — 같은 입력에 판정이 뒤집힘
빈 응답을 없앤 뒤에도 6회 중 1회 판정이 반전됐다. 이게 본질적 원인이었다.

| 설정 | 동일 입력 6회 |
|---|---|
| OpenAI seed 없음 | REJECT×5, **APPROVE×1** → 불일치 |
| **OpenAI seed 고정** | **REJECT×6 → 일치** |
| Gemini temp 0.3 / 0.0 | 둘 다 일치 |

- **gpt-5 계열은 temperature 커스텀이 막혀 있어 seed 말고는 고정 수단이 없다.**
- **해결**: `OpenAIClient`에 `seed` 전달 추가, `DEBATE_SEED` 고정.
  Gemini는 `temperature=0.0`. `adversarial_validator`에도 동일 적용.

### 결과
**일치율 50% → 100%** (동일 입력 6회, 응답 문구까지 동일). 빈 응답 0/12건.
승격 기준(80%) 충족.

## 2026-08-03 — feat(agents): LLM 재현성 원장 — 판단 근거 append-only 기록

### 배경
토론 결과는 Trader 점수를 `+20/-40` 바꾸고 매수 여부를 가른다. 그런데 LLM은 같은 입력에도
다른 답을 낼 수 있다. 기록이 없으면 **"그날 왜 샀나"를 사후에 설명할 수 없고**,
모델 교체 전후를 같은 전략으로 비교할 수 없으며, shadow 성과가 실력인지 운인지 구분할 수 없다.
승격 기준의 "재현성 80%"는 측정 수단 없이는 확인 자체가 불가능했다.

### 신규 `src/agents/reproducibility.py`
`~/.cache/ai_trader/llm_ledger/llm_YYYYMMDD.jsonl` (append-only)

| 필드 | 용도 |
|---|---|
| `prompt` / `response` | **전문** — 요약본으로는 재실행 비교가 불가능하다 |
| `prompt_hash` | 재실행 시 입력 동일성 확인 (문자열 전체 비교 없이) |
| `model` / `provider` | **실제 응답 모델** — 폴백으로 요청과 달라질 수 있다 |
| `params` | max_tokens / reasoning_effort / weight |
| `input_snapshot_hash` | 분석가 보고서 스냅샷. **나이는 제외** — 매번 변해 비교 불가 |
| `verdict` / `latency_ms` | 판정·지연 |

- `LLMLedger.agreement_rate()` — `prompt_hash`로 묶어 동일 입력의 판정 일치율 계산.
  입력이 다르면 판정이 달라도 비재현이 아니므로 제외한다.
- `LLMLedger.model_usage()` — 모델 교체·폴백 발생 추적.

### 연결
- `researchers._ask`가 문자열 대신 메타(dict) 반환 — 기존엔 **실제 응답 모델 ID와 지연이 유실**됐다.
- `DebateTurn`에 `model`/`provider` 추가 → verdict 파일만 봐도 어느 모델이 판단했는지 안다.
- turns 직렬화 200자 → 500자 (전문은 원장에 있으므로 요약은 이 정도면 충분).
- `TradingTeam.get_stats()`에 `reproducibility` / `model_usage` 노출.

### ⚠️ 첫 실측에서 바로 문제가 드러났다
동일 입력 3회 실행 → **판정 일치율 50%** (승격 기준 80% 미달).
Bull(`gpt-5-mini`)이 3회 중 1회 무응답이었다 — 추론 모델의 빈 응답 문제가
재현성까지 갉아먹고 있다. **승격 전 해결 필요.**
(최종 consensus는 3회 모두 동일했으나, 개별 호출 수준에서는 재현되지 않았다.)

## 2026-08-03 — feat(agents): 포트폴리오 배분기 — 동시 승인분 섹터 집중 차단

### 배경
적대적 리뷰의 최우선 지적: "이름과 달리 PortfolioManager가 포트폴리오를 관리하지 않는다."
종목별 심의는 서로를 보지 못해 **후보 5개가 전부 같은 섹터여도 각각 승인**될 수 있었다.

`cross_validator`의 섹터 규칙(규칙4)은 **이미 보유 중인** 포지션만 센다.
같은 배치에서 동시에 승인된 후보들끼리는 서로를 볼 방법이 없었다.

### 신규 `src/agents/allocator.py`
심의 이후·주문 이전에 후보 **전체를 한 번에** 배분한다.
- 확신도 높은 순으로 배정하며 배정할 때마다 누적 상태(섹터·현금·슬롯)를 즉시 갱신 (원자적 적용)
- **한도는 새로 만들지 않는다** — `RiskConfig`(max_positions, max_position_pct,
  min_cash_reserve_pct, max_daily_new_buys, max_positions_per_sector, min_position_value)와
  `RiskManager._get_available_cash()`를 그대로 재사용. 숫자를 두 곳에 두면 언젠가 어긋난다.
- **allocator 거부는 오버라이드 불가** — 포트폴리오 제약은 계좌 생존에 직결된다.

### 연결
- `kr_scheduler._run_team_deliberation_once`: 심의 → **배분** → 알림 순서로 연결
- 후보에 `sector`를 실어 보내 `AnalystReport.metrics["sector"]`로 전달
- 텔레그램 요약에 배분 승인/거부 내역 추가

### 검증 (실측)
| 시나리오 | 결과 |
|---|---|
| 반도체 4 + 바이오 1 동시 승인 | 반도체 **2건만 승인**, 2건 "동시 승인분 포함" 차단 |
| 가용현금 300만 / 후보 4 | 예산 300만 초과 안 함, 나머지 최소금액 미달 거부 |
| 일일 매수 5/5 소진 | 전건 거부 |
| 포지션 7/8 보유 | 잔여 슬롯 1건만 승인 |

## 2026-08-03 — fix(P0): 적대적 리뷰 반영 — 신선도 fail-closed, PM 오버라이드 차단, 섹터 전달

Codex(gpt-5.6-sol) 적대적 **설계** 리뷰 결과를 검증해 타당한 6건을 반영했다.
판정은 "재설계 필요"였고, 지적 중 2건은 실측으로 사실 확인됐다.

### 🐞 P0-① 신선도 감쇠가 가중평균에서 상쇄됨 (수학적 결함)
- `aggregate_score`가 `Σ(score×w)/Σ(w)`라서 **모든 근거가 함께 낡으면 감쇠가 완전히 상쇄**된다.
  실측: 전부 신선 `+62` / 전부 4시간 전 `+62` — **동일**.
- ⚠️ 2026-08-02에 "+10 → +72로 개선"이라 보고한 검증은 *한쪽만* 낡은 경우였다.
  전부 낡은 경우를 테스트하지 않은 **검증 부실**이었다.
- **수정**: 소스별 hard TTL(`technical` 45분 / `fundamental`·`news` 180분) 초과분은 집계에서 제외.
  `evidence_quality()` 신설 — 유효 소스 ≥2개 + 감쇠 후 가중치 합 ≥0.5 미달이면 **신규 매수 금지**.
- 검증: 전부 4시간 전 → 종합 `+0`, 근거 `0.00`, `BUY→HOLD` 차단 확인.

### 🐞 P0-② 섹터 집중 규칙이 통째로 스킵됨
- `cross_validator` 규칙4는 `metadata.get("sector")`로만 동작하는데,
  팀의 `gate_checker`가 **`metadata={}`를 넘겨** 섹터 검사가 한 번도 실행되지 않았다.
  → 같은 섹터 5개가 전부 승인될 수 있는 상태였다.
- **수정**: 후보에 `sector`·`indicators`를 실어 `cv.validate(metadata=...)`로 전달.

### P0-③ PM 게이트 오버라이드 기본 비활성화
- 게이트 유효성은 실측됐지만(차단 신호 20영업일 -3.7%~-13.2%),
  **"LLM 만장일치가 그 성과를 역전한다"는 증거는 없다.**
- 게다가 만장일치면 `conviction 0.9`가 자동 부여돼 `MIN_CONVICTION=0.75`가 자동 충족 —
  조건이 걸림돌 역할을 못 했다.
- **수정**: `allow_pm_override: false`. shadow 표본으로 우위가 확인된 뒤 게이트별로 열 것.

### P0-④ 시장 컨텍스트 전부 만료 시 fail-open
- 만료 의견을 거르는 것까지는 맞았으나, **전부 만료면 빈 문자열을 반환**해
  "중립 시장"과 구분되지 않은 채 심의가 계속됐다.
- **수정**: "시장 컨텍스트 없음 — 보수적으로 판단하라"를 프롬프트에 명시 + WARNING 로그.

### P1-① 토론 실패가 매수에 fail-open
- 토론을 "안전 검증 계층"으로 도입했는데 장애 시 사이징만 줄여 통과시켰다 — 도입 목적과 모순.
- **수정**: 토론 실패 시 신규 BUY 차단(HOLD). 보유 종목 판단에는 계속 사용.

### P1-② Codex 라우팅 allowlist를 코드로 강제
- config 주석("실시간 태스크 금지")은 강제력이 없었다.
- **수정**: `CODEX_ALLOWED_TASKS` frozenset — config에 실수로 `quick_*`/`theme_*`를 넣어도 차단.

### 문서 — shadow → 실주문 승격 기준 명문화
"며칠 관측"을 표본 200건·레짐별 30건·비용 반영 P&L·재현성 80%·장애 시 주문 0건 등
7개 항목으로 대체 (`docs/agents/trading-team.md`). 자동 승격 금지.

### 반영하지 않은 지적 (판단)
- **포트폴리오 allocator 신설** — 타당하나 shadow 단계에 과도한 재설계.
  섹터 metadata 전달로 기존 게이트를 살리는 것을 우선하고, 실주문 연결 전 필수 과제로 문서화.
- **LLM을 주문 점수에서 완전 제거** — 설계 근간 변경이라 보류.
  대신 오버라이드 차단 + fail-closed 전환으로 위험을 축소했다.

## 2026-08-02 — feat(llm): 로컬 Codex CLI 라우팅 — 배치 작업 API 과금 → 구독 한도

### 배경
`codex exec`는 비대화형 실행을 지원하고 **최종 응답만 stdout으로** 내보낸다(진행 로그는 stderr).
배치성 LLM 작업을 여기로 넘기면 **API 과금이 ChatGPT 구독 한도로 대체**된다.

### 신규 — `src/utils/codex_client.py`
- `codex exec` async subprocess 래퍼. `--ephemeral`(세션 미저장) 사용.
- **`--output-schema` 지원** — JSON Schema로 응답 구조를 강제해 파싱 실패가 없다.
  기존 정규식 파싱(`_extract_json`)보다 훨씬 안정적.
- `input_data`를 stdin으로 넘기면 `<stdin>` 블록으로 첨부된다 (거래 내역 JSON 등 큰 입력용).

### 라우팅 — `LLMManager.complete()`
- config `llm.codex.tasks`에 있는 LLMTask만 Codex로 보낸다. **실패하면 기존 API로 자동 폴백.**
- 기본 대상: `trade_review`(거래 복기), `strategy_analysis`(전략 진화·주간 복기)
- Codex는 별도 프로세스라 API 토큰 통계·예산에 잡히지 않는다 (과금이 없으므로 daily_usage 미반영).

### ⚠️ 실시간 경로에는 쓰지 않는다
프로세스 기동 2~3초 + 응답 7~12초. 실측 비교:
| 경로 | 처리 | 지연 |
|---|---|---|
| `strategy_analysis` (배치) | **Codex** | 8.9초 |
| `quick_classify` (실시간) | API (Gemini) | 0.7초 |

Bull/Bear 토론은 종목당 2~4회 × 다수 종목이라 Codex로 돌리면 수 분이 걸린다.
`cross_validator` 2차 검증도 10초 타임아웃이라 프로세스 기동만으로 초과한다.
→ `codex.tasks`에 `quick_*` / `theme_*` 계열을 넣지 말 것.

### 실행 시 함정 (실측으로 확인, 코드 주석에도 기록)
1. **stdin을 안 써도 반드시 닫아야 한다.** 안 그러면 `Reading additional input from stdin...`
   상태로 무한 대기한다 (배경 실행에서 25분 소실).
2. stdout/stderr를 합치지 말 것 — 합치면 진행 로그가 응답에 섞인다.
3. 파일 접근이 필요하면 이 호스트에선 `danger-full-access` 필요(bubblewrap 차단).
   데이터를 stdin으로 넘기는 순수 분석이면 `read-only`로 충분.

### 검증
- 배치 → `model=codex:gpt-5.6-sol`, 실시간 → API 라우팅 분리 확인
- 폴백 2경로 실측: ① codex 실행파일 없음 ② 잘못된 모델 → 둘 다 API로 정상 폴백
- 구조화 출력: 거래 복기 JSON 스키마 준수 확인 (7~12초)

## 2026-08-02 — fix: Codex(gpt-5.6-sol) 2차 리뷰 P1 4건/P2 2건 + LLM heavy 모델 교체

### Codex gpt-5.6-sol 2차 리뷰 반영
1차 리뷰(gpt-5.4)가 놓친 것을 상위 모델이 추가로 잡았다. 기존 수정 6건은 "모두 올바름" 확인.
- **P1 `portfolio_manager.py`**: `gate_passed=True`인데 `blocked_gates`가 차 있으면
  하드게이트(킬스위치·손실한도)가 걸린 건도 "통과" 플래그 하나로 **fail-open**됐다.
  앞서 고친 P0(빈 목록 fail-closed)의 정반대 방향 구멍. → 모순은 차단으로 해석.
- **P1 `portfolio_manager.py`**: `confidence`/`conviction`이 `NaN`이면 `<` 비교가 전부 거짓이라
  **오버라이드 조건을 그냥 통과**하고 `size_multiplier`까지 NaN으로 번졌다.
  → `math.isfinite()` + `[0,1]` 범위 검증, 위반 시 거부. 사이징도 폴백값 적용.
- **P1 `team.py`**: 저장 락이 인스턴스별이라 `TradingTeam`이 둘이면 같은 파일·같은 `.tmp`를
  동시에 read-modify-write. → 모듈 전역 `_SAVE_LOCK` + 임시파일명에 pid/uuid 부여.
- **P1 `types.py`**: `data_as_of`가 tz-aware면 naive `datetime.now()`와 뺄셈에서 **TypeError**.
  `age_minutes`는 점수·프롬프트·저장 전 경로에서 쓰여 심의가 통째로 실패한다.
  → tzinfo 정규화, 계산 불가 시 `inf`(=가중치 0)로 처리.
- **P2 `analysts.py`**: `price_provider` 조회 시 `data_as_of`가 조회 시각이라 일봉이 실시간으로
  표시됐다. → DataFrame 마지막 관측 시각 사용.
- **P2 `team.py`**: `load_today(limit=0)`이 `rows[-0:]`라 전체 반환. → `limit<=0`이면 `[]`.

### LLM heavy 모델 교체 (gpt-5.4 → gpt-5.6-sol)
- `gpt-5.4`는 deprecated 예정(Codex `models_cache`의 `upgrade.model = gpt-5.6-terra`).
- `gpt-5.6-sol`(priority 1)이 **일반 OpenAI API에서도 동작**함을 실측 확인
  (sol / terra / 5.5 / 5.4 / 5-mini 전부 200 응답).
- **heavy만 교체**: `MARKET_ANALYSIS` / `TRADE_REVIEW` / `STRATEGY_ANALYSIS` —
  거래 복기·전략 진화 등 하루 수십 회 수준의 중요 판단.
- **light는 유지**(`gpt-5-mini`): Bull/Bear 토론이 종목당 2~4회씩 부르므로 호출량이 크다.
  frontier 모델로 올리면 비용이 급증한다. (2026-12-10 deprecation 예정이라 후속 검토 필요)
- ※ `.claude/agents/` 13개는 Claude Code 서브에이전트라 **Claude 모델만 지원**(haiku/sonnet/opus).
  gpt로 대체 불가하며, Codex가 필요하면 `codex exec` 위임 경로를 쓴다.

## 2026-08-02 — feat/fix: 에이전트 데이터 신선도 관리 + Codex 독립 리뷰 반영

### 데이터 신선도 (모든 에이전트가 최신 정보로 판단하도록)
- 🐞 **`orchestrator.snapshot()`이 만료 의견을 그대로 반환**했다.
  `ExpertAgent.cached()`는 주석부터 "만료 무관"이고 `ExpertOpinion.is_valid`는 아무도 쓰지 않았다.
  전문가 의견 TTL이 6~24시간이라, 팀이 토론 프롬프트에 **어제 만들어진 시장 진단**을
  "현재 상황"으로 주입할 수 있었다.
- **수정 4가지**:
  1. `team._market_context()` — `is_valid` 필터, 전부 만료면 컨텍스트 생략, 의견 나이 표기
  2. `AnalystReport.data_as_of` + `freshness_decayed_confidence()` — 반감기 60분 지수 감쇠
     (실측: 30분 0.57배 / 2시간 0.25배 / 6시간 0.016배)
  3. 토론 프롬프트에 근거별 나이 명시 + "오래된 근거는 할인해서 판단하라" 지시
  4. `bot._last_screened_at` → `indicators_as_of` 전달로 지표 나이 실측
- 효과 실측: 신선한 지표(+80)와 4시간 전 수급(-60) 조합에서 종합 점수 **+10 → +72**
  (과거가 현재를 상쇄하던 문제 해소)
- **축적형은 감쇠하지 않는다** — `trade_memory`(L1→L2→L3), `trade_wiki` 교훈은
  오래됐다고 가치가 떨어지지 않는다. 감쇠는 시황성 데이터(시세·수급·뉴스·레짐)에만 적용.

### Codex(gpt-5.4) 독립 리뷰 반영 — P0 1 / P1 1 / P2 2
1차 리뷰에서 놓친 결함을 외부 모델이 지적했다. 전부 실제 결함이라 수정했다.
- **P0 `portfolio_manager.py`**: `gate_passed=False`인데 `blocked_gates`가 비어 있으면
  하드게이트 가드와 화이트리스트 검사가 **빈 컬렉션이라 전부 통과**해 PM이 게이트를 그냥 뚫었다.
  → 근거 불명 차단은 fail-closed 거부. 정상 soft 게이트 오버라이드는 유지됨을 실측 확인.
- **P1 `team.py`**: `_deliberate()`가 `Exception`만 잡아 `asyncio.CancelledError`(타임아웃)에서
  verdict 저장이 통째로 건너뛰어졌다. 이미 증가한 공유 통계만 남아 오염.
  → `CancelledError` 별도 처리 + `asyncio.shield`로 저장 후 재전파.
- **P2 `researchers.py`**: 라운드 간 `bull_text`/`bear_text` 재사용으로, 응답이 빈 라운드에
  직전 텍스트가 그대로 turn에 기록돼 토론 이력이 오염됐다.
  → 라운드 원시 응답 분리, 무응답은 `(응답 없음)`/`stance=None`으로 명시.
- **P2 `team.py`**: `deliberate_many()` 예외 폴백만 `decision=None`이라 결과 shape이 깨졌다.
  → 기본 `PMDecision(approved=False, HOLD)` 채움.

### Codex CLI 연동 (참고)
실패 원인이 매번 달랐다 — 재현 시 참고:
1. bubblewrap 샌드박스 차단(`bwrap: loopback: Failed RTM_NEWADDR`) → `-s danger-full-access`
2. **stdin 대기로 25분 무한 정지** → `< /dev/null` 필수 (백그라운드 실행 시).
   출력도 `| tail`로 파이프하면 버퍼링돼 통째로 사라지므로 파일로 직접 리다이렉트할 것.
3. 모델 거부 `The 'gpt-5.6-sol' model is not supported when using Codex with a ChatGPT account`
   → **일시적 현상이었다.** 로그인 직후 계정 정보 전파 전에만 발생하며,
   이후 재확인 시 `gpt-5.6-sol / terra / luna / gpt-5.5` 모두 정상 동작.
   영구 제약으로 단정하지 말고 재시도할 것.
- ⚠️ 플러그인 companion(`codex-companion.mjs`)은 `sandbox: "read-only"`를 하드코딩하므로
  `~/.codex/config.toml`의 `sandbox_mode`가 무시된다. 이 환경에서는 `codex exec` 직접 호출이 필요.
- ⚠️ `gpt-5.4`는 deprecated 예정(`upgrade.model = gpt-5.6-terra`). 기본·권장은 **`gpt-5.6-sol`**(priority 1).

## 2026-08-02 — fix(P0): 전문가 8명 LLM 미연결 + Core Holding 비중 확대

### 🐞 P0 — 전문가 시스템의 LLM이 통째로 죽어 있었다
- `run_trader.py:601`이 `ExpertOrchestrator(llm_manager=getattr(self, "llm_manager", None))`인데
  **`self.llm_manager`는 어디에서도 설정되지 않는다** → 항상 `None` 주입.
- 영향 (전문가 4명의 LLM 기능 무력화):
  | 대상 | 증상 |
  |---|---|
  | `news_curator._classify_batch` | `llm_manager is None` → **즉시 return. 종목별 뉴스 sentiment 분류 자체가 미동작** |
  | `macro_economist._llm_synthesize` | 빈 문자열 반환 (거시 종합 없음) |
  | `global_micro_expert` / `kr_economy_expert` | 동일 패턴 |
- `get_symbol_sentiment()`가 항상 중립(score 0 / tags 없음)을 반환해 왔고,
  이를 소비하는 신규 `NewsAnalyst`까지 연쇄로 무력화될 상황이었다.
- **수정**: `get_llm_manager()` 싱글턴 직접 주입 + 초기화 로그에 `LLM=연결` 표기.
- 검증: 수정 전 `llm_manager=None`(분류 불가) → 수정 후 `LLMManager`(분류 가능) 실측 대조.

### Core Holding 비중 확대 (25% → 30%, sepa 25% → 20%)
- ⚠️ 직전 보고에서 "백테스트상 50%까지 적정, 현재 25%"라고 한 것은 **단위 혼동**이었다.
  백테스트의 50%는 3전략 내 상대비중, 25%는 전체 배분 중 비중이다.
  RSI2 폐지분을 양분하면서 상대비중은 이미 50:50에 도달해 있었다.
- RSI2 제거 상태에서 재측정 (6개월 × 60·120종목):
  | sepa : core | 6개월/120 | 6개월/60 | 손익비 |
  |---|---|---|---|
  | 60 : 40 | -3.74% | +1.82% | 2.51 / 2.39 |
  | 50 : 50 (기존) | +26.16% | +16.21% | 2.38 / 2.70 |
  | **40 : 60 (채택)** | **+26.84%** | **+32.40%** | 2.40 / **2.98** |
  | 30 : 70 | +31.96% | +31.85% | 2.46 / 2.98 |
- 30:70이 백테스트상 최고였으나 core가 전체 35%가 되어 단일 전략 집중도가
  gap_and_go(35%)와 동급이 된다 → **40:60(core 30%)으로 억제**. 두 시나리오 모두 개선.
- ※ `gap_and_go`(35%)와 `strategic_swing`(5%)은 백테스트가 지원하지 않아 이 비교에서 빠져 있다.
  전체 배분 최적화가 아니라 **3전략 내 상대비중 최적화**임에 유의.

## 2026-08-02 — feat: 종목 단위 에이전트 팀 (`src/agents/`) — TradingAgents 구조 도입

### 배경
- 참고: TauricResearch/TradingAgents, revfactory/harness.
- 기존 `src/experts/` 8명은 **시장·섹터 레벨**만 판단했다. 개별 종목에 대해
  "사도 되는가 / 계속 보유할 것인가"를 팀으로 논의하는 계층이 없었다.
- ⚠️ **층 구분**: harness는 `.claude/agents/`(개발 보조, 13개 기존)를 만드는 플러그인이고,
  이번 작업은 `src/`(런타임 매매)다. 서로 다른 층이다. harness의 6개 아키텍처 패턴은
  런타임 팀 설계 언어로 차용했다.

### 구조 (harness 패턴 매핑)
```
[전문가 풀]   도메인 전문가 8명 → 시장 컨텍스트     (기존 재사용)
[팬아웃/팬인] Analyst 3인 병렬                      LLM 미사용
[생성-검증]   Bull(OpenAI)/Bear(Gemini) 2R 토론     LLM 2~4회
[감독자]      Trader 종합 → 방향+사이징             결정론적
[생성-검증]   Risk게이트(11규칙) → PM 승인
```
- Analyst/Trader에 LLM을 쓰지 않은 이유: 지표 계산·점수 합산은 답이 정해진 일이라
  확률적 모델을 넣으면 백테스트·감사·회귀 테스트가 불가능해진다.

### 신규 파일
- `src/agents/{types,analysts,researchers,trader,portfolio_manager,team}.py`
- `docs/agents/trading-team.md`
- 대시보드: `/api/team/verdicts`, `/api/team/stats` + `/engine` 페이지 카드

### 코드리뷰 후 수정 (P0 3건 / P1 5건)
- **P0-① 단독 응답 편향** (`researchers.py`): Bull이 죽고 Bear만 남으면 그 판정이 합의가 됐다.
  Bear는 "실패 시나리오를 찾아라"는 역할이라 구조적 반대 편향이고, 반대로 Bear의 ACCEPT는
  "감수 가능한 리스크"지 매수 추천이 아니다. **실측에서 실제 오판 발생**.
  → 단독 반대는 존중(consensus=False), 단독 긍정은 합의 미승격(None, conf 0.3)으로 비대칭 처리.
- **P0-② exit_exempt SELL 누출** (`portfolio_manager.py`): stance!=BUY면 게이트를 아예 보지 않아
  자동매도 금지 종목(087010 펩트론)의 SELL 제안이 승인됐다. → PM이 무효화하도록 수정.
- **P0-③ 결과 저장 race** (`team.py`): 동시 심의 3건이 같은 파일을 read-modify-write.
  → asyncio.Lock + 임시파일 원자적 교체.
- **P1**: NewsAnalyst가 실제 스키마(`{score,tags,items}`)와 어긋나 headlines를 찾던 문제 +
  스케일 추정(`abs<=1이면 ×100`)이 0.5를 50으로 증폭시키는 위험 제거 /
  데이터 소스 없는 분석가가 confidence 0.3으로 집계에 참여하던 문제(→0.0) /
  토론 실패 시 사이징 무제한(→×0.7 상한) / 대시보드 CSS 클래스 오타(`badge-g`→`badge-green`)

### 검증
- 편측 응답 4케이스, exit_exempt SELL 차단, 토론실패 사이징 축소 각각 실측 확인.
- 통합 실행: 2라운드 토론 정상(입장 변경 감지), one_sided=0, 회귀 없음.

### 스케줄러 연결 (같은 날 추가)
- **`kr_scheduler.run_team_deliberation`** — 장중 10:30 / 14:00 2회.
  매수 후보 상위 5(`_last_screened`) + 보유 종목 전체 재평가.
- **`run_trader.py`**: `self.trading_team` 초기화 (stock_validator·dart_checker·
  expert_orchestrator·exit_manager 주입). 초기화 실패해도 매매 무영향
  (팀이 None이면 스케줄러 태스크를 띄우지 않음).
- **config `kr.trading_team`** 신설 (enabled / debate_rounds / allow_pm_override / max_concurrent).
- 🐞 연결 중 발견: `self.llm_manager`는 어디에서도 설정되지 않아
  `getattr(self, "llm_manager", None)`이 항상 None을 반환한다 →
  팀에는 `get_llm_manager()` 싱글턴을 직접 주입. (expert_orchestrator도 같은 패턴을
  쓰고 있어 별도 점검 필요.)

> ⚠️ **shadow 단계 — 주문을 내지 않는다.** 심의·기록·알림만 수행.
> 팀이 신설이라 실전 데이터가 없고 첫 통합 테스트에서 P0 3건이 나왔으므로,
> 며칠 관측 후 주문 경로 연결을 판단한다.

### 재시작 반영
이 재시작으로 앞선 커밋의 미적용분(RSI2 폐지, 배분 sepa 25/core 25, 1차 익절 +10%/10%)이
함께 적용됐다. 실측 확인: `rsi2_reversal alloc=0.0% enabled=False`,
`first_exit_pct=10.0 / ratio=0.1`, `exit_exempt 087010 복원`, 스케줄러 태스크 21개.

## 2026-08-02 — fix/tune: 백테스트-실제 엔진 동기화 + 1차 익절 재조정 (백테스트 검증 기반)

### 배경 — 백테스트가 실제 엔진과 달랐다
- 실제 `exit_manager.py`는 **ATR 연동 트레일링**을 쓴다:
  `effective_ts = min( max(config_ts, ATR% × 1.2), 6.0 )`, 코어홀딩 제외.
- 그런데 `scripts/backtest_strategies.py`는 **고정 `trailing_stop_pct=3.0`**만 썼고,
  기본값도 evolved 적용 전 값(익절비중 0.30, min/max stop 3.5/6.0)이었다.
- 결과적으로 백테스트가 실제보다 **비관적**으로 나왔다 (SEPA 3개월 -12.02% vs 실제 설정 -7.19%).
- ⚠️ 이 상태로 두면 신설 백테스트 게이트가 **실제와 다른 조건으로 A/B 판정**을 내렸을 것이다.

### 수정 1) 백테스트 엔진 동기화
- **scripts/backtest_strategies.py**:
  - `BacktestConfig`에 `enable_atr_linked_trailing`(True) / `atr_link_multiplier`(1.2) / `atr_link_cap_pct`(6.0) 추가
  - `BTExitManager.check_exit`에 실제 엔진과 동일한 ATR 연동 트레일링 공식 이식 (코어홀딩 제외)
  - `BTPosition.atr_pct` 필드 추가 — `atr_stop_pct`는 min/max로 clamp돼 원본 ATR 역산이 불가능하므로 별도 보관

### 수정 2) 1차 익절 재조정 (5.0%/20% → 10.0%/10%)
- **근거**: SEPA 81건 청산 사유 분해 결과
  | 청산 사유 | 비중 | 평균 손익 | 평균 보유 |
  |---|---|---|---|
  | 손절 | 39.5% | **-6.21%** | 2.2일 |
  | 1차 익절 (+5%) | 27.2% | +5.20% | **1.9일** |
  | 트레일링 | 25.9% | +6.26% | 2.6일 |
  | 2차 익절 (+15%) | 3.7% | **+23.21%** | 3.3일 |
  - 익절 +5.20% < 손절 -6.21% — "이익은 짧게, 손실은 길게"의 정반대 구조.
  - 2차 익절까지 살아남은 소수가 +23.21% → 추세를 태우면 크게 번다.
- **검증** (3·6개월 × 60·120종목 4개 시나리오): **손익비 전부 개선**
  1.53→1.85 / 1.67→2.01 / 1.98→2.21 / 2.03→2.70, 수익률 3/4 개선
  (6개월·60종목은 -3.87% → **+1.68%**로 전환). 3개월·120종목만 -19.67%→-21.41%로 악화.
- **트레일링 완화는 백테스트가 반증** — TS 5.5/6.0%로 넓히니 오히려 악화(-7.28%, -7.56%).
  현재 4.5% + cap 6.0%가 적정이므로 **변경하지 않음**.
- **적용 지점** (4곳 모두 동기화 필요):
  - `config/default.yml` `kr.exit_manager`: 5.0/0.30 → 10.0/0.10
  - `config/evolved_overrides.yml` `exit_manager`: 5.0/0.2 → 10.0/0.1 (+ `_meta` 근거 기록)
  - `src/strategies/exit_manager.py` `ExitConfig` 기본값: 10.0/0.10
  - `src/strategies/exit_manager.py` `REGIME_EXIT_PARAMS` (레짐별 오버라이드가 config를 덮으므로 필수):
    trending_bull 5→10, neutral 5→10, ranging 4→8, turning_point 4→8,
    trending_bear 3→**5** (약세장은 조기 실현이 합리적이라 보수적 상향)

### 검증
- `AppConfig.load()`로 최종 병합값 확인: `first_exit_pct=10.0`, `first_exit_ratio=0.1`,
  `trailing_stop_pct=4.5`, `max_stop_pct=8.0` (evolved_overrides 정상 오버라이드).
- 재시작 후 ExitManager 정상 초기화, `exit_exempt`(087010 펩트론) 보호 유지 확인.

### 한계 (정직한 기록)
- 검증 구간이 2026-05~08 하락장에 집중돼 있다. 상승장 표본이 없다.
- 3개월·120종목 시나리오에서는 악화했다 — 만능 개선이 아니다.
- 손익비가 4/4에서 개선된 점을 근거로 채택했으나, **상승장 도래 시 재검증 필요**.

## 2026-08-02 — feat: 킬스위치·감사원장·백테스트 게이트·게이트성능·적대적 검증 (외부 레포 벤치마킹)

### 배경
- 참고: HKUDS/Vibe-Trading, gameworkerkim/vibe-investing, maj34/financial-agent.
- 비교 결과 에이전트 구성·메모리(trade_memory 3-Layer, Trade Wiki)·게이트(11규칙)는 우리가 더 깊었고,
  실제 갭은 ①백테스트가 진화와 단절 ②킬스위치/감사원장 부재 ③확증 편향(단일 LLM `승인하시겠습니까?`)
  ④차단 신호의 사후 검증 부재 4가지였다.

### 1) 킬스위치 + 감사 원장 (Vibe-Trading의 mandate/kill switch 차용)
- **src/risk/kill_switch.py** (신규): 파일 존재만으로 주문 차단. 봇 재시작 불필요.
  - `~/.cache/ai_trader/KILL_SWITCH` → 신규 매수만 차단(청산 허용)
  - `~/.cache/ai_trader/KILL_SWITCH_ALL` → 전면 동결
  - 시장별 접미사(`_KR`/`_US`) 지원, 파일 내용은 차단 사유로 로그에 표시, TTL 2초 캐시
  - 파일시스템 오류 시 차단하지 않음(오탐으로 거래 정지 방지)
- **src/utils/audit_log.py** (신규): append-only JSONL 월별 감사 원장
  (`~/.cache/ai_trader/audit/audit_YYYYMM.jsonl`). submit/accept/reject/blocked 기록.
- **kis_kr.py `submit_order` / kis_us.py `_submit_order`**: 모든 주문이 통과하는 유일한 두 지점에 가드 삽입.
- ⚠️ `KILL_SWITCH_ALL`은 손절까지 막으므로 하락 노출이 무한정 열린다. 포지션 정리 후 사용할 것.

### 2) 백테스트 ↔ 진화 연결 (Research Autopilot 차용)
- 기존 문제: `scripts/backtest_strategies.py`(1,580줄)가 존재하지만 `strategy_evolver`가 호출하지 않아
  **실거래 5영업일/10건 표본만으로 파라미터를 변경** → 노이즈 학습 위험.
- **src/core/evolution/backtest_gate.py** (신규): 변경 적용 전 동일 기간 A/B 백테스트
  (baseline=현재값, candidate=제안값, 3개월/60종목 ≈ 42초).
  - 통과 조건: 총수익률 개선 + MDD 악화 ≤1%p + 후보 거래 ≥10건
  - 실패 시 **fail-closed**(변경 보류) — 검증 못 한 변경을 적용하느니 하루 미룬다
  - `PARAM_MAP`으로 진화 파라미터 → BacktestConfig 필드 매핑, 미지원 파라미터는 게이트 생략
  - `EVOLUTION_BACKTEST_GATE=0` 으로 비활성화 가능
- **scripts/backtest_strategies.py**: `ResultAnalyzer.metrics()` 분리, `run(save_results=)` 결과 dict 반환
  (기존 CLI 동작은 그대로).
- **strategy_evolver.py**: `evolve()`에 게이트 연결, `EvolutionState`에 `total_rejected_by_backtest`,
  `consecutive_gate_errors` 추가. 게이트 장애 3회 연속 시 텔레그램 알림(진화가 조용히 멈추는 것 방지).

### 3) 게이트 성능 분석 (Shadow Account 차용)
- **src/analytics/gate_performance.py** (신규): 차단된 신호의 20영업일 사후 수익률을 게이트별 집계.
  post-exit review가 "판 뒤 올랐나"를 본다면 이건 "막은 게 옳았나"를 본다.
- 토요일 09:30 `run_post_exit_review_scheduler`에 연결, 텔레그램 리포트.
- **초회 실측 (최근 90일, 5,259건)**:
  | 게이트 | 건수 | 차단 신호 20일 평균 | 회피성공 |
  |---|---|---|---|
  | G1_regime | 4,600 | **-9.28%** | 62% |
  | G3_risk | 209 | -11.24% | 65% |
  | G2_cross | 57 | **-13.21%** | 74% |
  | G5_cash | 64 | -10.95% | 70% |
  | G_intraday | 62 | -0.83% | 48% |
  | **PASSED(대조군)** | **120** | **-2.88%** | 57% |
  - 모든 게이트가 유효(차단 신호가 크게 하락). 특히 G2_cross가 가장 정확.
  - ⚠️ **다만 통과 신호조차 20영업일 평균 -2.88%** — 게이트가 아니라 진입 전략의 문제.
  - G_intraday만 효과 불명확(-0.83%, 기회손실 39%) → 재검토 대상.

### 4) 적대적 검증 + 멀티 LLM 합의 (vibe-investing 차용)
- 기존 `llm_second_check` 프롬프트는 "이 매수 시그널을 승인하시겠습니까?" — 승인을 기본값으로 깔아 확증 편향 유발.
- **src/core/adversarial_validator.py** (신규): 역할 분리 + 교차 검증
  - Bull(OpenAI): 지지 근거 평가 / Bear(Gemini): **실패 시나리오 제시 강제**("문제 없음" 답변 금지)
  - 만장일치 승인/거부 → confidence 1.0, 불일치 → 0.5(기본은 통과, `STRICT_ON_DISAGREEMENT`로 전환 가능)
  - fail-open: LLM 장애 시 기존 단일 LLM 경로로 폴백
- **src/utils/llm.py**: `complete_with(provider=...)` 추가(폴백 없이 provider 고정 — 모델 간 비교용),
  gpt-5 계열 `reasoning_effort` 파라미터 지원.
- ⚠️ **중요 발견**: gpt-5-mini는 추론 모델이라 `max_tokens`가 작으면 추론 토큰만 쓰고
  **본문이 빈 문자열로 온다(success=True, content='')**. 실측 120·400 모두 빈 응답 →
  `reasoning_effort="low"` + `MAX_TOKENS=400`으로 해결. 이 값을 줄이지 말 것.
- **cross_validator.py**: 적대검증 연결. LLM을 2회 호출하므로 일일 한도 카운터도 2회 증가시킴.

### 5) 리뷰에서 발견한 기존 버그 수정 (P0)
- **trade_memory.py:578 / trading_principles.py:329**: `from ..utils.llm import LLMTask` →
  `src/core/evolution/`에서 `..utils`는 `src.core.utils`(존재하지 않음) → **호출 시마다 ImportError**.
  `...utils`로 수정. 영향: 주간 L1→L2→L3 메모리 압축(`_llm_structured_review`)과
  주간 원칙 인사이트(`_generate_llm_weekly_insight`)가 그동안 동작하지 않았음.

### 검증
- 전체 py_compile 통과, 봇 재시작 후 `[진화] 백테스트 게이트 활성` 확인, DB/임포트 에러 없음.
- 킬스위치: 매수만 차단/전면 동결/해제 3케이스 실측 확인.
- 적대검증: 과열 신호(RSI 78.5, MA200 +32%, bear) → 만장일치 거부 / 건전 신호 → 만장일치 승인.

## 2026-08-02 — chore: 스토리지 정리 (DB 레거시 테이블 제거 + journald 상한 + retention 자동화)

### 배경
- 장기 미관리로 스토리지 누적: `ai_db` 1.34GB, journald 1.8GB (상한 미설정).
- DB에는 구 프로젝트 잔재 스키마(`ai`/`market`/`marts`/`ref`/`sim`)와 `public` 레거시 테이블이 남아 있었음.
  현 봇 코드가 실제 참조하는 테이블은 7개(`trades`, `trade_events`, `kr_stock_master`, `news_articles`,
  `theme_history`, `theme_stocks`, `signal_events`)뿐이며, 레거시 테이블은 마지막 데이터 2026-01 이전 + 인덱스 스캔 0회로 확인.

### 수정
- **DB (`ai_db`)** — 사용자 승인 후 백업 없이 DROP:
  - 스키마 전체 제거: `ai`, `market`, `marts`, `ref`, `sim` (CASCADE)
  - `public` 레거시 제거: `krx_minute`(539MB), `ats_trades`(102MB), `candles`, `market_context`,
    `cli_summaries`, `daily_factors`, `strategy_audit`, `strategy_config`, `tech_filter_scores`,
    `scouting_candidates`, `fundamental_reports`, `research_reports`, `kr_trading_calendar`,
    `account_snapshot`, `assets`, 뷰 `bars`/`fills`
  - 보존 기간 180일 적용: `news_articles` 20,466행 / `theme_history` 5,144행 삭제
    (조회 코드의 기본 범위는 7일이라 180일이면 충분)
  - 잔존 7개 테이블 `VACUUM FULL ANALYZE`
- **pg_cron** (`postgres` DB의 `cron.job`):
  - jobid 4·7 — 삭제된 테이블(`krx_minute`/`ats_trades`/`candles`) ANALYZE 참조 제거 → 잔존 테이블로 교체
  - jobid 8 `retention-180d` 신규 등록 (매일 02:30, `schedule_in_database(... ,'ai_db')`) — 180일 초과 뉴스/테마 자동 삭제
- **journald**: `/etc/systemd/journald.conf.d/99-qwq-limit.conf` 신규
  (`SystemMaxUse=500M`, `MaxRetentionSec=30day`, `SystemMaxFileSize=50M`) + `--vacuum-size=500M` 1회 수행

### 결과
- `ai_db` 1.34GB → **318MB**, journald 1.8GB → **410MB**, 루트 파티션 12GB → **9.0GB** (16% → 12%)
- 봇 무중단(재시작 없음), 정리 후 로그에 DB 관련 에러 없음
- ⚠️ 미해결: `logs/` 날짜 디렉토리가 봇 기동일 기준으로 고정되어 여러 날 로그가 한 폴더에 누적됨
  (예: `logs/20260729/`에 07-30~08-01 로그 존재). 용량은 14MB로 경미하나 로테이션 로직 점검 필요.

## 2026-06-23 — fix: 선제 stale 청산 SignalEvent import 버그 (폭락 방어 불능)

### 배경
- 6/23 KOSPI -9.99% 폭락 로그에서 발견: `batch_analyzer._preemptive_stale_exit_on_bear`가
  `from ..core.types import ... SignalEvent ...`로 잘못 import → `SignalEvent`는 `core.event`에 있어 ImportError.
- 결과: 약세장 진입 시 정체 손실 포지션 선제 청산 방어가 매번 예외로 실패(무해하나 방어 불능).

### 수정
- **src/core/batch_analyzer.py:1266**: 중복·오류 로컬 import 제거 (StrategyType/OrderSide/Signal/SignalStrength/SignalEvent는 이미 모듈 상단에서 정상 import됨).

## 2026-06-23 — 종목별 "절대 자동매도 금지(exit_exempt)" + 수동 풀매수 config화 (펩트론 087010)

### 배경
- 사용자 지시: 펩트론(087010)을 가용현금 전액 매수 + 손절 등 모든 자동매도 영구 면제(코어보다 강한 보호).
- 기존 `exit_exempt`(ExitManager)는 손절/트레일링/익절/stale만 차단하고, ExitManager를 거치지 않는 매도 경로(RSI2·보유기간·선제stale·LLM 종가점검·WS 실시간)는 막지 못함. 또 in-memory라 재시작 시 소실.

### 수정
- **config/default.yml (kr)**: `no_auto_exit_symbols: ['087010']` 추가 (재시작에도 유지되는 자동매도 금지 화이트리스트). `manual_buy_orders` 키 추가(로드용, 매수 후 비움).
- **scripts/run_trader.py**: 기동 시 `kr.no_auto_exit_symbols`를 읽어 `exit_manager.add_exit_exempt()` 복원 (재시작 보호 유지).
- **src/schedulers/kr_scheduler.py**:
  - `__init__`: `_manual_buy_orders`를 `config.kr.manual_buy_orders`에서 로드
  - `run_manual_buy_orders`: ①이미 보유 시 매수 스킵(재시작 안전) ②시장가→marketable 지정가(현재가+0.6%, KIS가 시장가 주문가능금액을 상한가 기준으로 계산해 전액 매수 불가했던 문제 해결) ③`send_alert(force=...)` 잘못된 kwarg 제거(기존 버그)
  - `_check_exit_signal`(WS 실시간): exit_exempt 종목 즉시 return
  - `_run_position_eod_llm_check`: exit_exempt 종목 LLM 청산 제외
- **src/core/batch_analyzer.py**: `monitor_positions` 루프 + `_preemptive_stale_exit_on_bear`에 exit_exempt 가드 (RSI2·보유기간초과·선제stale 차단)

### 결과
- 087010 85주 @ 194,982원 체결(2026-06-23 12:56), exit_exempt 등록. 7개 자동매도 경로 전부 차단 확인.
- ⚠️ 손절 부재 = 하락 100% 노출. 청산은 수동 판단 전용.

## 2026-06-23 — 일일 손익률 분모를 total_equity로 통일 (외부 계좌 합산 시 왜곡 수정)

### 배경
- 외부 계좌(KIS_EXT_ACCOUNTS) 합산 시 실제 운용 자본은 23.7M이지만, `.env` `INITIAL_CAPITAL=500,000` 이 분모로 사용되어 일일 손익률이 약 47배 부풀려 표시됨 (실제 -0.5% → 표시 -25%, 한도 5% 대비 사용률 500%).
- 동일 분모를 사용하는 리스크 매니저의 일일 손실 차단 로직도 함께 오작동 가능.

### 수정
- **src/dashboard/data_collector.py**: `get_portfolio()` `daily_pnl_pct`, `get_risk()` `daily_loss_pct` — 분모 `portfolio.initial_capital` → `portfolio.total_equity`
- **src/risk/manager.py:790-794**: `_is_daily_loss_limit_hit()` 분모 통일 (`initial_capital` → `total_equity`). 주석도 신정책으로 갱신.
- **src/dashboard/us_api.py:83-84**: US `handle_portfolio` `daily_pnl_pct` — `total_value` 기준
- **src/dashboard/sse.py:433-434**: US SSE `us_portfolio` 이벤트 — `total_value` 기준
- **src/analytics/equity_tracker.py:90,142**: 폴백 경로 분모를 `total_equity` 기준으로 통일 (주 경로는 이미 `prev_snapshot.total_equity` 사용)

### 영향
- 대시보드 "오늘 -25.00%" 표시가 실제 비율(-0.5%대)로 정상화
- 한도 -5% 차단 로직이 실제 자산 기준으로 동작 (이전엔 500k 기준으로 작은 손실에도 차단)
- 외부 계좌 미사용 환경에선 `initial_capital ≈ total_equity` 이므로 행동 변화 없음

## 2026-06-17 — LLM 마이그레이션 자동화 (Phase 3→4 자동 전환 모니터)

### 추가
- **scripts/llm_migration_monitor.py**: 일일 자동 실행 스크립트
  - 최근 7일 shadow 분석 → 텔레그램 일일 요약 발송
  - Shadow 시작 후 7일+ 경과 시 자동 전환 검토
    - 기준: both_success ≥95%, key_overlap ≥85%, shadow_failed ≤5%, n≥50
    - 충족 시: `evolved_overrides.yml`에 `llm.openai_model_light: gpt-5.4-mini` 추가 + 봇 자동 재시작
    - 미충족 시: 텔레그램 경고 + 사유 명시 + 수동 결정 요청
  - 전환 후 7일 안정성 모니터 → Phase 5 (shadow 비활성) 권장 알림
  - 상태 파일: `~/.cache/ai_trader/llm_migration_state.json`
- **cron 등록**: `0 22 * * *` (매일 22:00 KST)
  - 명령: `/home/ubuntu/projects/qwq-ai-trader/venv/bin/python /home/ubuntu/projects/qwq-ai-trader/scripts/llm_migration_monitor.py`
  - 로그: `~/.cache/ai_trader/llm_migration_monitor.log`

### 자동 진행 흐름
1. 6/17~6/23: 매일 22:00 일일 요약 (shadow 데이터 누적 보고)
2. 6/24~: 매일 22:00 전환 기준 평가 → 충족 시 즉시 자동 전환
3. 전환 후: 매일 새 모델 모니터, 7일 안정 시 Phase 5 알림
4. 모든 단계에서 텔레그램 통보 → 사용자 개입 없이 진행

### 안전장치
- 기준 미충족 시 자동 변경 안 함
- 봇 재시작 실패해도 evolved_overrides.yml 변경은 다음 정기 재시작 시 자동 적용
- 롤백: evolved_overrides.yml의 `llm.openai_model_light` 키 제거 → 기본값(gpt-5-mini) 복귀

## 2026-06-17 — Phase 3 Shadow A/B 활성화 (gpt-5-mini vs gpt-5.4-mini, 1주 비교)

### 배경
- Phase 2에서 `gpt-5.4-mini` 가용 확인
- 즉시 전환 전에 1주 Shadow 비교로 응답 품질·지연·토큰 사용 검증

### 변경
- **src/utils/llm.py**:
  - `LLMConfig.openai_model_light_shadow: str = ""` 신규 (빈 문자열=비활성)
  - `_maybe_fire_shadow()`: primary가 `openai_model_light`였을 때만 트리거
  - `_fire_shadow()`: 동일 프롬프트로 shadow_model 호출 (fire-and-forget), 비교 로그 기록
  - 로그: `~/.cache/ai_trader/llm_shadow/YYYYMMDD.jsonl`
  - 필드: `pair_id`, `task`, `primary.{model, success, content, in/out_tokens}`, `shadow.{..., error, latency_ms}`
- **config/default.yml**: `openai_model_light_shadow: "gpt-5.4-mini"` 활성
- **scripts/run_trader.py**: 시작 로그에 shadow 모델 표시
  - 신규 로그: `[LLM] 모델 설정: ..., openai_light=gpt-5-mini, shadow=gpt-5.4-mini, ...`
- **scripts/analyze_shadow.py**: shadow 로그 비교 분석 스크립트
  - 성공률, JSON 파싱율, key overlap, 응답 크기/토큰/지연 비교
  - `--days N`, `--json out.json` 옵션

### 영향
- light OpenAI 호출 시 추가 OpenAI 호출 1건 발생 (fire-and-forget, 본 응답 차단 없음)
- 베이스라인 286건/주 → 추가 비용 estimated $0.3~0.6/주 (gpt-5.4-mini ≈ gpt-5-mini 단가 가정)
- 비교 데이터 1주 누적 후 Phase 4 전환 결정

### 검증
- py_compile + restart 정상
- 시작 로그: `[LLM] 모델 설정: ..., shadow=gpt-5.4-mini, ...` 확인

## 2026-06-17 — ✅ Phase 2 후속 모델 가용성 프로브: gpt-5.4-mini 확인 (마이그레이션 경로 확정)

### 추가
- **scripts/probe_openai_models.py**: light/heavy 후속 모델 후보 14개를 OpenAI API에 실제 호출하여 가용성 + resolved snapshot 확인

### 프로브 결과 (2026-06-17)

**Light 가용** (gpt-5-mini 대체 경로):
| Alias | Resolved Snapshot | 비고 |
|-------|-------------------|------|
| ✅ gpt-5.4-mini | gpt-5.4-mini-2026-03-17 | **권장 — 같은 family 후속** |
| ✅ gpt-5.4-nano | gpt-5.4-nano-2026-03-17 | 저비용 대안 |

**Heavy 가용** (gpt-5.4 미래 대비):
| Alias | Resolved Snapshot |
|-------|-------------------|
| ✅ gpt-5.5 | gpt-5.5-2026-04-23 |

**기타 시도 → 모두 404 model_not_found**:
gpt-5.5-mini, gpt-5.6-mini, gpt-6-mini, gpt-6-nano, gpt-5.5-nano, gpt-5-mini-2026-03-05, gpt-5-mini-latest, gpt-5.6, gpt-6, gpt-6-pro, gpt-5.4-pro

### 마이그레이션 경로 확정
- `gpt-5-mini` (🔴 deprecated 2026-12-10) → **`gpt-5.4-mini`** (안전, 같은 family 후속)
- `gpt-5.4` (🟢 안전) → 유지, 필요 시 `gpt-5.5`로 업그레이드 가능

## 2026-06-17 — 🔴 GPT-5 alias→snapshot 캡처: gpt-5-mini가 Deprecation 대상으로 해석 (Phase 1 후속)

### 추가
- **scripts/capture_openai_snapshots.py**: config의 OpenAI alias 호출 → 응답 `model` 필드에서 실제 snapshot ID 추출

### 캡처 결과 (2026-06-17 첫 실행)
| Alias | Resolved Snapshot | Deprecation |
|-------|-------------------|-------------|
| gpt-5-mini | **gpt-5-mini-2025-08-07** | 🔴 **YES (2026-12-10 셧다운)** |
| gpt-5.4 | gpt-5.4-2026-03-05 | 🟢 NO |

### 영향 평가
- 사용 중인 `gpt-5-mini` alias가 deprecation 직접 대상 snapshot으로 해석됨
- OpenAI가 alias를 newer snapshot으로 auto-roll 하지 않으면 **12/10 셧다운 시 즉시 호출 실패**
- 베이스라인 286건/주 → 폴백(Gemini)으로 100% 전환 시 라우팅 변화 + 비용 증가 가능

### 긴급도 상승
- Phase 2 (후속 모델 조사) **즉시 진입 필요**
- 후보:
  - `gpt-5.4-mini` 또는 신규 `gpt-6-mini` 가용성 확인
  - 임시 폴백 강화 (Gemini로 사전 트래픽 이전)

## 2026-06-17 — quick_analysis 실패율 33% 원인 해결 (max_tokens 부족)

### 배경
- Phase 1 베이스라인 분석에서 quick_analysis task 실패율 33% (gpt-5-mini) / 31.6% (gemini) 발견
- 로그 분석:
  - **gemini 6건 실패**: 8개 포지션 응답이 ~860~900 bytes에서 JSON 닫히지 않고 잘림
  - **gpt-5-mini 2건 실패**: raw 빈 응답 — reasoning 모델이 reasoning에 토큰 소진
- 원인:
  1. `kr_scheduler.py:1210` 포지션 15:00 LLM `max_tokens=400` — 8개 포지션 응답에 부족
  2. `kr_scheduler.py:1565` 진입 검증 LLM `max_tokens=120` — GPT-5 reasoning 토큰 보장 안 됨

### 변경
- **`src/schedulers/kr_scheduler.py:1210`**: `max_tokens=400` → `max(600, len(pos_lines) * 150)` 동적 계산
  - 8개 포지션 시 1200 tokens 보장 (실제 응답 860~900 bytes 여유 확보)
- **`src/schedulers/kr_scheduler.py:1565`**: `max_tokens=120` → `600`
  - GPT-5 reasoning 모델은 reasoning에 토큰 소진 → 출력 짧아도 여유 필요

### 검증
- py_compile + restart 정상
- 후속 모니터링: 다음 7일 베이스라인 재실행으로 quick_analysis 성공률 ≥95% 회복 확인

## 2026-06-16 — LLM 베이스라인 수집 스크립트 (GPT-5 마이그레이션 Phase 1 후속)

### 추가
- **scripts/llm_baseline.py**: `~/.cache/ai_trader/llm_responses/*.jsonl`에서 task×model별 통계 집계
  - 호출수, 성공률, raw 응답 크기 (토큰 미기록 → bytes proxy)
  - Deprecation 대상 snapshot ID(`gpt-5-2025-08-07` 등) 직접 사용 감지
  - `--days N`, `--json out.json` 옵션
- 초기 베이스라인 (최근 7일):
  - 총 1,149건 호출
  - gemini-3.1-flash-lite-preview: 858건 (75%) — theme_detection, quick_analysis
  - gpt-5-mini: 286건 (25%) — theme_detection, quick_analysis
  - gpt-5.4: 5건 — strategy_analysis (heavy)
  - **Deprecation snapshot 직접 사용 0건** (alias만 사용)

### 마이그레이션 우선순위 (분석 결과)
1. **gpt-5-mini** (286건/주, alias) — 영향 최대, Shadow A/B 우선
2. **gpt-5.4** (5건/주, heavy) — 영향 작지만 품질 중요
3. Gemini 무관

## 2026-06-16 — LLM 모델명 config override (GPT-5 deprecation 마이그레이션 Phase 1)

### 배경
- OpenAI 발표: GPT-5/mini/nano/pro 2025-08-07 snapshot은 2026-12-10 셧다운
- 현재 사용: `gpt-5.4`(heavy), `gpt-5-mini`(light) — alias 형태 사용 중
- 코드 수정 없이 모델 교체 가능한 사전 작업 필요 (Phase 1)

### 변경
- **config/default.yml**: `llm:` 섹션에 모델명 키 4개 추가
  - `openai_model_heavy`, `openai_model_light`
  - `gemini_model_heavy`, `gemini_model_light`
- **src/utils/llm.py**:
  - `LLMConfig.from_config(cls, cfg)`: env(API키) + YAML(모델명) 결합 로드
  - `set_llm_config(cfg)`: 전역 LLM 설정 등록 함수 추가
  - `get_llm_manager()`: 등록된 설정 우선 사용 (없으면 from_env 폴백)
- **scripts/run_trader.py**: AppConfig 로드 직후 `set_llm_config()` 호출
  - 시작 로그: `[LLM] 모델 설정: openai_heavy=..., openai_light=..., gemini_heavy=..., gemini_light=...`

### 효과
- 모델 교체 시 코드 변경 불필요 — `config/default.yml` 또는 `evolved_overrides.yml`에서 키만 바꾸면 적용
- Shadow A/B 단계(Phase 3)에서 신구 모델 동시 사용 기반 마련
- 빈 문자열/키 없음 시 dataclass 기본값 폴백 (backward compat)

### 검증
- py_compile 통과
- restart 후 `[LLM] 모델 설정: openai_heavy=gpt-5.4, openai_light=gpt-5-mini, ...` 로그 확인

## 2026-06-16 (확장) — SECOND/THIRD 익절 단계도 0.7x 추가 디스카운트

### 배경
- 사용자 추가 지적: 2차/3차 익절 종목도 절반 이상 자금 회수된 상태 → 슬롯 양보 정당
- TRAILING만 디스카운트하면 분할익절 진행 중 종목은 잔여비율로만 가중 → 양보 부족

### 변경 (src/risk/manager.py:_get_position_weight)
- SECOND/THIRD 단계: 기존 weight에 추가 **× 0.7** 곱셈
- SECOND/THIRD 전용 floor: 0.2 → **0.15**
- NONE/FIRST는 변경 없음 (1차 익절은 잔여 80%로 아직 큰 포지션)
- TRAILING은 0.5x 유지 (직전 변경)

### 효과 (예시)
- 8개 모두 SECOND(잔여 48%) 시
  - 기존: max(0.2, 0.48) × 8 = 3.84 → 신규 4.16
  - 신규: max(0.15, 0.48×0.7) × 8 = 2.69 → **신규 5.31** (+1.15)
- 8개 모두 THIRD(잔여 31%) 시
  - 기존: max(0.2, 0.31) × 8 = 2.48 → 신규 5.52
  - 신규: max(0.15, 0.31×0.7) × 8 = 1.74 → **신규 6.26** (+0.74)

## 2026-06-16 — TRAILING 단계 슬롯 가중치 추가 디스카운트 (상승장 신규 매수 기회 확보)

### 배경
- 사용자 지적: 상승장에 1차/2차 익절 후 트레일링 진입 종목이 많아지면 max_positions 한계로 신규 매수 기회 상실 우려
- 기존 메커니즘(2026-05-06): 잔여 비율(`remain/orig`) 기반 가중 카운트, floor 0.2
- 라이브 검증 (현재 11개 포지션): raw=8(max 도달) → weighted=6.38 → 신규 1.62 슬롯 여유
- 기존 메커니즘이 50%는 커버하나, TRAILING 단계는 별도 디스카운트 없어 사용자 우려 일부 유효

### 변경 (src/risk/manager.py:_get_position_weight)
- TRAILING 단계 포지션: 기존 `weight = remain/orig`에 추가 **× 0.5** 곱셈
- TRAILING 전용 floor: 0.2 → **0.1** 완화 (완전 제외는 risk 노출 과다)
- 기존 NONE/FIRST/SECOND/THIRD 단계는 floor 0.2 유지 (변경 없음)
- 정당화: TRAILING은 +5% 이상 확정 이익 + 고점 추적 모드 → 신규 슬롯 우선 양보

### 효과 (예시)
- 8개 포지션 모두 TRAILING + 잔여 30% 가정:
  - 기존: max(0.2, 0.3) × 8 = 2.4 슬롯 → 5.6 여유
  - 신규: max(0.1, 0.3×0.5) × 8 = 1.2 슬롯 → **6.8 여유**
- 차이: 신규 슬롯 1.2개 추가 확보

### 검증
- py_compile 통과
- systemctl restart 후 active

## 2026-06-14 — 크로스검증 3건 패치 (rule11 dedup + SEPA 횡보 차단 + gap_and_go 장막판 캡)

### 배경
- 6/10~6/13 KR 거래 -507,756원, 승률 42%, 일별 악화 추세 (-58k → -175k → -273k)
- 단일 최대 손실 SK하이닉스 SEPA -272,868원 — sideways 레짐에 추세 전략 진입 부정합
- 6/12 14:09~14:57 gap_and_go 5건 집중 진입 → 다음날 오버나잇 손실 -175k 사고
- rule11 shadow log 5건이 전부 동일 종목·날짜(000810, 6/8) 중복 → 통계 의미 상실

### 변경 (src/core/cross_validator.py)
- **규칙 3-3 신규**: KR sideways/neutral 레짐 + sepa_trend → 매수 차단
  - 근거: 6/12 SK하이닉스 단일 -272k 사고, SEPA는 추세 추종 전략으로 횡보장 부정합
- **규칙 3-4 신규**: KR 14:30 이후 gap_and_go 신규 진입 일 2건 캡
  - `_gap_late_count` 일일 카운터, 통과 시점에 증가, 한도 도달 시 차단
  - 근거: 6/12 장막판 5건 집중 → 오버나잇 갭하락 노출 패턴
- **rule11 hit dedup**: `_log_rule11_hit`에 (date, symbol) 키셋 추가
  - 5분 주기 스크리닝이 동일 hit을 다회 기록하던 문제 해결
  - 진짜 unique 표본 카운트로 shadow → 활성화 결정 데이터 정합화
- `__init__`에 `_rule11_logged_today`, `_rule11_dedup_date`, `_gap_late_count`, `_gap_late_count_date` 신규
- `validate()` 입구에 일일 리셋 + `_late_gap_entry` 플래그 추가, 통과 종점에서 카운터 증가

### 보류 (W24 권고)
- gap_and_go.min_stop_pct 4.0% → 4.4% 완화 권고 — `evolution_state.active_change`(6/8 min_score 60→65) 평가 종료 후 적용 ("1건 변경 원칙" 준수)

### 검증
- py_compile 통과
- systemctl restart 후 active 확인, 에러 로그 없음

## 2026-06-09 — 좀비 포지션 자동 감지·정리 (KIS fill 수신 실패 대응)

### 배경
- 2026-06-08 사고: 032830 삼성생명이 KIS에서는 매도 체결됐는데 엔진 fill_check 미수신 → 엔진은 5주 보유로 인식, KIS는 0주
- 결과: 5분 주기로 매도 시도 19회 반복, KIS는 "주문 가능한 수량을 초과" 거부, _sync_portfolio는 "매도 pending 중" 보호 로직에 걸려 유령 정리 못함
- 사용자 수동 확인 후 봇 재시작으로만 정리 가능했던 사각지대

### 변경
- **`src/core/engine.py::RiskManager`**:
  - `_kis_qty_mismatch_count: Dict[str, int]` + `_zombie_candidate_symbols: Set[str]` 신규
  - `on_order` 실패 핸들러: 에러 메시지에 `APBK0400` 또는 `주문 가능한 수량` 포함 시 종목별 카운터 증가
  - 카운터 ≥2 + 매도 주문이면 `_zombie_candidate_symbols`에 추가 + 텔레그램 ⚠️ 알람 (비차단)
- **`src/schedulers/kr_scheduler.py::_sync_portfolio`**:
  - `_zombie_candidate_symbols`에 있는 종목은 pending 상태 무시하고 즉시 유령 정리
  - 추가 안전망: pending 시간이 1800초(30분) 이상 stale이면 강제 유령 처리
  - 정리 후 카운터·마킹 자동 클리어

### 효과
- KIS 잔고와 엔진 인식 불일치 자동 감지 (수동 재시작 불필요)
- 무한 매도 재시도 루프 차단
- 운영자에게 텔레그램 실시간 경고

## 2026-06-07 — 야간·주말 갭 risk 캡처 시스템 (전문가 시스템 확장)

### 배경
- 사용자 지적: "한국 선물·미장 반도체 약세인데 월요일 분위기 안 좋을 듯. 전문가가 catch up 해야 한다"
- 기존 전문가 시스템(07:30/13:00/16:30)은 야간/주말 미동작, KOSPI 야간선물·SOX 단기 변동 미반영

### A안 — 기존 전문가 보강
- **`src/experts/kr_market_expert.py`**:
  - `_fetch_kospi200_futures()` 추가 (KS200=F → ^KS200 → NKD=F 폴백)
  - score 룰: 야간선물 -2%+ → -18점 (월요일 갭다운 위험), -1%+ → -10점, +2%+ → +15점
- **`src/experts/us_market_expert.py`**:
  - `_fetch_semis_state()` 추가 (^SOX, SMH의 1일/5일 변동)
  - score 룰: SOX 5일 -3%+ → -18점 (KR 직격), SOX 당일 -2%+ → -10점
- **`src/experts/macro_economist.py`**:
  - `_fetch_semis_basket_5d()` 추가 (^SOX/SMH/NVDA/AMD/TSM 5일 평균)
  - 약한 가중치(-8/+5) — us_market_expert와 중복 회피

### B안 — 신규 슬롯 + 임계 완화
- **`src/schedulers/kr_scheduler.py::run_expert_briefing`**:
  - `sunday_evening` 22:00 (일요일만), `monday_premarket` 06:00 (월요일만) 슬롯 추가
  - 요일 가드(`slot_weekday_filter`)로 발화 제한
  - 주말 슬롯 한정 BEAR 합의 임계 완화 (`confidence ≥0.6`, 1명) — 주말 데이터 적어 신뢰도 자연 낮음
  - 새 슬롯은 morning과 동일하게 채널(report_chat_id) 발송

### C안 — 신규 전문가 (8번째)
- **`src/experts/weekend_signal_expert.py`** (신규):
  - 데이터: ES=F, NQ=F, KS200=F/NKD=F, KRW=X, ^VIX, BTC-USD, ZB=F
  - 룰: 야간 US 선물·KR 야간선물·원/달러·VIX·BTC 종합 점수 (-100~+100)
  - refresh 30분, valid 2시간 (시장 변동 빠름 반영)
  - `weights=1.2` (갭 risk 캐치용, 종합 score 우선)
- **`src/experts/orchestrator.py::register_all`**: 8번째로 등록, `market_experts` 튜플 포함
- **`src/experts/types.py`**: agents/weights dict에 `weekend_signal_expert` 추가
- **`scripts/run_trader.py`**: 등록 인원 하드코딩 "7명" → `len(orchestrator.agents)` 동적

### 효과
- 매주 일요일 22:00 KST + 월요일 06:00 KST에 갭 risk 자동 브리핑 (텔레그램 채널)
- 평일 슬롯에도 SOX/야간선물 정보가 us_market/kr_market 점수에 자동 반영
- 월요일 시가 갭다운 위험을 시스템이 사전 감지 → 사용자 매매 판단 우선순위 정보 제공

### 검증
- 봇 재시작 후 "전문가 8명 등록 완료" 확인
- 다음 sunday_evening 슬롯: 2026-06-07 22:00 KST (오늘 50분 후)

## 2026-06-05 — 모닝브리프 + 전문가 브리핑 통합 발송

### 변경
- `src/analytics/daily_report.py`:
  - 07:00 미국 마감 후 생성되는 LLM 모닝브리프를 별도 발송에서 **파일 캐시**로 전환
  - 캐시: `~/.cache/ai_trader/llm_morning_brief.json` (text + generated_at)
- `src/schedulers/kr_scheduler.py::_send_expert_briefing_telegram`:
  - morning 슬롯(07:30)에서 LLM 모닝브리프 캐시 prepend (cache age < 6h 가드)
  - 단일 통합 메시지로 채널 발송 (≥4096자 시 send_report 자동 분할)

### 효과
- 종전: 07:00 LLM 모닝브리프 1개, 07:30 전문가 브리핑 1개 — 두 메시지 분산
- 변경 후: 07:30에 모닝브리프 + 구분선 + 전문가 브리핑 = 단일 통합 메시지
- 첫 적용일: 2026-06-06 (06/05 캐시는 변경 전 코드로 미저장)

## 2026-06-05 — 전문가 브리핑 메시지 상세화

### 변경
- `src/schedulers/kr_scheduler.py::_send_expert_briefing_telegram`:
  - 종합 score 해석 라벨 추가 (강세 우위/약상승/중립/약하락/약세 우위)
  - bull/neutral/bear 분포 카운트 (총 N명 중 N/N/N)
  - BEAR 합의 기준 명시 (신뢰도 ≥70% + 2명 이상)
  - 신뢰도가 "데이터 충실도"임을 안내 (LLM 자기평가 아님)
  - 시장체제 전문가 5명만 종합 score에 반영됨을 표시 (뉴스/실적은 `(종합 미반영)` 태그)
  - 모든 슬롯에 전문가별 핵심 발견 1개씩 인라인 표시 (이전: morning만 별도 섹션)
  - morning 슬롯엔 "추가 인사이트" 섹션으로 두 번째 발견 첨부

### 의도
- 사용자 요청 (2026-06-04 23:39 KST): "레포트 더 상세하게 설명"
- 종합 score가 산출된 맥락(어떤 분포에서 나왔는지)을 한 메시지로 파악 가능
- 신뢰도 해석 오류 방지 (모델 확신이 아닌 데이터 양 기반임)

## 2026-06-04 — 코어홀딩 추세 진입 실패 손절 + stale 룰/예산 정상화

### 배경
- 사용자 질의: "수익률 별로인 코어를 계속 들고 가는 게 의미가 있냐"
- 진단: 오리온(-5.4%, 32영업일 보유)·SK(-6.9%, 6영업일 보유) 모두 진입 후 highest<avg
  → 추세 캐처 컨셉의 진입 실패형. stale 사각지대(±3% 밴드)에 갇혀 자동청산 불가

### 실행 (4단계 패키지)
1. **종목 매도** (`scripts/sell_specific.py` 신규):
   - 271560 오리온 16주 매도 → -118k (-5.4%)
   - 034730 SK 3주 매도 → -145k (-6.9%)
   - 합계 -263k 손절, 현금 4,036k 회수
2. **stale 룰 강화** (`config/evolved_overrides.yml`):
   - `core_stale_pnl_band_pct`: 3.0 → 7.0
   - `core_stale_strict_band_pct`: 2.0 → 5.0
   - 향후 -5~7% "느린 손실" 패턴 자동 컷
3. **코어 예산 정상화** (`config/evolved_overrides.yml`):
   - `risk_config.strategy_allocation.core_holding`: 10.0 → 20.0
   - `strategic_swing`: 38.4 → 28.4 (상쇄, 총합 98%)
   - 근거: KOSPI 5일 +9.4%/20일 +33.4% 강세장 + 6/4 매도 후 빈슬롯 즉시 활용
4. **봇 재시작 + 검증**: 09개 포지션 정상 로드, 코어홀딩스케줄러 정상 가동
5. **6/5 빈슬롯 매수 자동 가동 예정**: 09:10~10:00 첫 윈도우

### 영향
- 즉시: 사각지대 손실 누적 차단, 4M 현금 회수
- 1주: 강세장 코어 2~3종 신규 진입 가능
- 장기: 같은 패턴 시스템 자동 컷 → 매매 인지 비용 절감

## 2026-05-31 — 전문가 모닝 브리핑 → 미장 레포트 채널 라우팅

### 변경
- `src/schedulers/kr_scheduler.py`:
  - `_send_expert_briefing_telegram(use_report_channel=False)` 인자 추가
  - **morning 슬롯 (07:30)** → `report_chat_id` (-1003374679062, LLM 모닝브리프 채널)
  - **midday/after 슬롯** → 기본 DM (TELEGRAM_CHAT_ID 1754899925)
- 아침 슬롯 전용으로 **핵심 발견** 섹션 추가 (각 전문가 key_findings[0] 첨부)
- HTML parse mode 적용 (bold/italic)

### 의도
- 미장 마감 모닝브리프와 같은 채널에서 전문가 7명 의견 함께 받음
- 채널 구독자가 통합 시장 진단 (US 마감 + 전문가 진단) 한 곳에서 확인
- 장중/장후 브리핑은 개인 DM으로 분리 (운영자 전용)

### 검증
- py_compile OK, 봇 재시작 active
- 라이브 send_report 테스트 → True (채널 전송 성공)
- 다음 브리핑: 6/1 (월) 07:30 → 미장 채널 첫 전송

## 2026-05-30 — trailing_stop_pct 완화 (3.0 → 4.5, +50%)

### 배경
- 주간 매도 후속 복기 보고서 (n=66):
  - trailing 평균 매도후% **+22.54%** (가장 큰 놓침 패턴)
  - 놓친 상위 종목: 삼성전기, LG이노텍, SK하이닉스, LG전자 (반도체/IT 추세)
  - 추세 캐치 종목에서 trailing 조기컷이 반복

### 의사결정 분석
- 보고서 원안: 3.0 → 6.0 (+100%, "4% → 6%로 잘못 인용된 +50%")
- 보고서 daily_max 계산 부적절: trailing은 익절 단계라 손실 한도와 무관
- 결정: **보수적 단계 채택 (A안)** — 3.0 → 4.5 (+50%)
- 1주일 후 재평가 후 6.0 추가 확대 검토

### 변경
- `config/evolved_overrides.yml:43` — `trailing_stop_pct: 3.0 → 4.5`
- 인라인 주석: 변경 근거, 재평가 일자(2026-06-06) 명시

### 영향 범위
- 모든 전략의 trailing exit (단계적이므로 안전)
- trailing_activate_pct (5%)는 미변경 — CLAUDE.md "최대 1개 파라미터만 변경" 규칙 준수

### 검증
- yaml 파싱 OK
- 봇 재시작 active
- ExitManager stage 복원 8종목 정상
- trailing 관련 ERROR 0건

### 재평가 (2026-06-06 예정)
- trailing 평균 매도후% 다시 측정
- 개선(< +15%) 시 6.0% 추가 확대 검토
- 악화 시 즉시 5.0%로 후퇴

## 2026-05-29 — 전문가 시스템 운영 강화 (Shadow + 모니터링 + 매크로 캘린더)

### 1. 첫 거래일 모니터링
- `run_expert_briefing()` — 텔레그램 브리핑 전송 (07:30/13:00/16:30)
  - 종합 점수, bear_consensus, 7명 개별 score/confidence 이모지로 시각화
- `quality_validator` 결과 텔레그램 알림 (20:25)
  - 발행 수, 평균 신뢰도, bull/bear 분포, 주간 발행

### 2. Shadow Mode (규칙 #11)
- `ExpertConfig.shadow_mode` 신규 (기본 true)
- shadow_mode=true: BEAR 합의 감지 시 **차단하지 않고** hit_log에 기록만
- `~/.cache/ai_trader/rule11_shadow_log.jsonl` — 종목, 전문가 의견 시점 영속화
- `scripts/analyze_rule11_shadow.py` — 주간 hit rate 분석 (yfinance로 후속 가격 검증)
  - hit rate ≥60% → shadow_mode: false 권장
  - 50~60% → 1주일 추가 관찰
  - <50% → 규칙 비활성 유지

### 3. 수동 매크로 오버라이드 (FOMC/CPI/PCE/NFP 캘린더)
- `~/.cache/ai_trader/manual_macro_overrides.json` 작성
- 출처: Federal Reserve, BLS, BEA, Bank of Korea 공식 사이트
- 포함:
  - BOK 기준금리: 2.5% (2026-05-28 동결, 8회 연속)
  - Fed Funds Rate Target: 4.25~4.50%
  - **다음 발표 캘린더**:
    - 2026-06-05 NFP (5월분, 08:30 ET)
    - 2026-06-10 CPI (5월분, 08:30 ET)
    - 2026-06-17 FOMC (dot plot 갱신, 14:00 ET)
    - 2026-06-25 PCE (5월분, 08:30 ET)
    - 2026-07-10 BOK 금통위
- 발표 직후 사용자가 cpi_yoy 등 직접 갱신 권장

### 검증
- py_compile 전체 통과
- 봇 재시작 후 7명 등록 + 브리핑 스케줄러 시작 + ERROR 0건
- shadow_mode=True 확인 (config + 코드)

## 2026-05-29 — 전문가 시스템 P2 정리 (코드 품질)

리뷰 P2 항목 7건 정리. 운영 영향은 없으나 일관성·유지보수 향상.

- **P2-1** `__init__.py` docstring에서 존재하지 않는 perplexity.py 언급 제거 + wiki.py 추가
- **P2-2** `_build_opinion` issued_at/valid_until을 동일 now() 기준으로 통일 (시차 제거)
- **P2-3** `us2y` → `us_short_yield`로 이름 정정 (^IRX는 13주 T-bill, 2년물 아님)
- **P2-4** 거시 종합 LLM Task QUICK_ANALYSIS → MARKET_ANALYSIS (heavy 모델)
- **P2-5** `engine._expert_orchestrator` → public `engine.expert_orchestrator`
- **P2-6** `ExpertOpinion.from_dict` ValueError/TypeError 안전 파싱
- **P2-7** quality_validator 미설치 시 info → warning (집계 누락 방지)
- **Pyright 보강**: orchestrator.py `result` 타입 isinstance 분기 추가
- yfinance gold 정상범위 1000~4000 → 1000~4500 (2026 시점 시세 반영)

검증: py_compile 전체 통과, 봇 재시작 후 7명 등록 + ERROR 0건.

## 2026-05-29 — 전문가 시스템 P0/P1 후속 수정 (코드리뷰 28건 대응)

리뷰에서 발견된 P0 6건 + P1 7건 즉시 수정.

### P0 (치명적, 매매 동결 위험)
- **P0-1 (cross_validator.py:437)** BEAR 합의 게이트가 표본 부족 시 매매 영구 차단
  - 유효 의견 ≥4명일 때만 게이트 활성화
  - fail_open=true 존중 (평가 실패 시 통과)
- **P0-2 (quality_validator.py)** 동기 I/O가 메인 루프 stall 가능 → async + to_thread 전환
- **P0-3 (base.py)** _analyze가 dict 등 잘못된 타입 반환 시 AttributeError → isinstance 체크
- **P0-4 (orchestrator.py)** 음수 confidence/가중치로 score 부호 역전 → max(0, ...) 클램프
- **P0-6 (base.py)** yfinance 7명 병렬 호출 429 위험 → YFINANCE_SEMAPHORE(4) throttle
- **P0-7 (base.py)** 만료된 캐시 영구 재사용 → is_valid 체크 후에만 사용

### P1 (중요)
- **P1-1 (orchestrator.py)** aiohttp 세션 누수 → close_all() 메서드 추가
- **P1-3 (macro_economist.py)** yfinance 비정상값 → 지표별 정상 범위 (_VALID_RANGES) 검증
  - 검증 동작 확인: gold=4529 ($/oz) 정상범위[1000,4000] 이탈 자동 폐기
- **P1-4 (news_curator.py)** get_symbol_sentiment LLM 호출이 budget 우회 → _check_budget/inc_call 적용
- **P1-5 (news_curator.py)** LLM 응답 형식 변화 silent fail → warning 로그
- **P1-6 (market_regime.py)** apply_expert_adjustment이 pending_regime 메커니즘 무시
  → 10분 확인 시간 도입 (페이크 BEAR 변동 방지)
- **P1-7 (market_regime.py)** bear → bull 회복 경로 부재 → score≥10 + bear 해소 시 sideways 격상
- **P1-8 (kr_market_expert.py)** 공매도 휴일 미처리 → is_kr_market_holiday로 영업일 회피
- **P1-10 (earnings_expert.py)** DART API 미사용 (docstring 거짓) → 실제 호출 구현
  → 잠정실적/연결재무 키워드 필터, 10건 이상 시 score +5
- **P1-11** 영문 로그 prefix → 한국어 통일
  ([macro]→[거시], [kr-market]→[KR시장], [news_curator]→[뉴스큐레이터] 등)

### 검증
- P0-1: 표본 2명 + BEAR → 게이트 비활성 (정상)
- P0-4: 음수 confidence 무시 (정상)
- P1-1: close_all() 호출 성공
- P1-3: gold 4529 폐기 로그 확인
- 봇 재시작 후 7명 등록 OK + ERROR 0건

## 2026-05-29 — 전문가 시스템 도입 (7명 도메인 전문가)

### 배경
- 기존 6명 운영/분석 에이전트는 가격·수급·체결 중심
- 약점: 거시·뉴스·섹터·실적 등 **외부 정보 입력이 빈약**
- 글로벌 매크로(Fed/CPI/환율), 뉴스 sentiment, 산업 사이클을 자동 흡수하는 도메인 전문가 7명 추가

### 도입 전문가
| 전문가 | 역할 | 데이터 소스 | 주기 |
|--------|------|-------------|------|
| news-curator | 종목/섹터 sentiment + 이벤트 태그 | 네이버 + Finnhub + Perplexity | 30분 |
| macro-economist | Fed/금리/환율/원자재 거시 진단 | yfinance + Perplexity | 일 3회 |
| kr-market-expert | KOSPI 수급·섹터 로테이션 | pykrx + yfinance | 일 3회 |
| us-market-expert | SPY/QQQ/VIX/섹터 ETF/어닝 | yfinance + Finnhub | 일 3회 |
| kr-economy-expert | 한국 거시 (한은/수출입/PF) | Perplexity + yfinance | 일 2회 |
| global-micro-expert | 반도체·2차전지·바이오·조선 공급망 | Perplexity + yfinance | 일 2회 |
| earnings-expert | 어닝 캘린더·서프라이즈·드리프트 | Finnhub + DART | 일 2회 |

### 새 코드 (src/experts/, 약 2,500줄)
- `types.py` — ExpertOpinion, RegimeBias, ExpertConfig
- `base.py` — ExpertAgent (캐시·예산·에러 핸들링)
- `orchestrator.py` — 7명 조율, 병렬 실행, aggregate_regime_score, bear_consensus
- `opinion_store.py` — ~/.cache/ai_trader/experts/ 일별 영속화
- `wiki.py` — ~/.cache/ai_trader/wiki/experts/ 마크다운 누적 + 토요일 lint
- 7개 전문가 모듈

### 엔진 통합
1. `src/core/market_regime.py` — `apply_expert_adjustment()` 메서드
   - BEAR 합의 → bull/sideways/neutral → bear 강등
   - 강한 BULL(score≥+20) → sideways → bull 격상
2. `src/core/cross_validator.py` — **규칙 #11 (전문가 BEAR 합의 게이트)**
   - confidence≥0.7인 BEAR 의견 2명 이상 → BUY 신호 즉시 차단
3. `src/core/engine.py` — CrossValidator init에 expert_orchestrator 전달
4. `src/core/evolution/daily_reviewer.py` — LLM 프롬프트에 7명 의견 주입
5. `src/core/evolution/quality_validator.py` — `_check_expert_output()` 일일 신뢰도 체크
6. `src/schedulers/kr_scheduler.py` — `run_expert_briefing()` 07:30/13:00/16:30
7. `src/schedulers/us_scheduler.py` — `us_expert_loop()` ET 08:30/12:30/16:30
8. `scripts/run_trader.py` — bot.expert_orchestrator 초기화 + engine 주입

### 설정 (config/default.yml)
```yaml
experts:
  enabled: true
  fail_open: true
  daily_call_budget: 50
  cache_ttl_hours: 6
  agents: {...각 on/off}
  weights: {...품질 가중치}
```

### 신규 API 키 발급: **0개**
- NAVER/FINNHUB/PERPLEXITY/DART 모두 이미 보유
- FRED → yfinance ^TNX 등으로 우회
- ECOS(한은) → Perplexity 자연어 검색으로 우회
- 수동 입력 슬롯: `~/.cache/ai_trader/manual_macro_overrides.json`

### 안전장치
- **fail_open**: 전문가 오류 시 매매 차단 안 함 (기본값)
- **graceful degradation**: 모든 _analyze 예외 → NEUTRAL 의견 반환
- **마스터 스위치**: `experts.enabled: false`
- **개별 on/off**: agents.{name}: false
- **호출 예산**: 에이전트당 일 50회 상한, 초과 시 캐시 의존

### 검증
- 7명 병렬 분석 7/7 유효 (dry-run)
- aggregate_regime_score +3 neutral / bear_consensus False
- US bull score=+25 (SPY MA50+7.5%, 어닝 +10.7%) 정상 식별
- market_regime.apply_expert_adjustment dry-run OK
- cross_validator 규칙 #11 BUY 차단 동작 확인

### 알려진 제약
- pykrx 수급 데이터: KRX_ID/PW 미설정으로 일부 fail (graceful fallback)
- yfinance KRW=X 일부 stale 값 가능 → 수동 오버라이드 권장
- Perplexity 호출 빈도 증가 → Pro 한도(월 $20) 내

## 2026-05-11 — 코어 A안 재정의 + P0-1 계측 보강

### 1) 코어홀딩 "장기 추세 캐처" A안 (3~6개월 +30~50% 노림)

**배경**: 최근 6주 코어 12건 청산 분석 — 큰 수익(+14~30%)은 전부 "추세 캐치"(SK스퀘어/SKT/HD현대일렉). 점수 체계 "안정성 60% + 모멘텀 20%" 가중치가 박스권 대형주(KT/오리온/통신주) 선호 → 1차 익절 후 본전 회귀 사례 다수. 사용자 요청: "코어 종목 선택 로직 재점검, 보유 종목 너무 구림".

**변경 1: 진입 모멘텀 필터 (`core_screener._apply_base_filter`)**
- 60일 수익률 ≥ +5% (박스권 대형주 자동 배제)
- 신고가 80% 이내 (from_52w_high ≥ -20%)
- 기존: MA200 위, PER>0, 거래대금 유지

**변경 2: 점수 가중치 재배분 (`core_screener._score_*`)**
- 추세 안정성: 30 → **20점** (저변동성 가중치 제거, 박스권 신호 컷)
- 펀더멘탈: 30 → **20점** (코어 역할: 펀더보다 모멘텀 우선)
- 수급 추세: 20점 유지
- 모멘텀 품질: 20 → **30점** (60일 가중 단계별, 신고가 근접 추가, 모멘텀 가속 추가)
- RS 등급: **신규 +10점** (rs_rating 또는 mrs 백분위)

**변경 3: ExitManager 코어 분기 (`scripts/run_trader.py`)**
- stop_loss_pct: 15 → **10%** (조기 손절 강화)
- trailing_stop_pct: 8 → **12%** (느슨한 트레일링, 큰 추세 추종)
- 분할익절 ratio: 0/0/0 (이미 OFF, 유지)
- 효과: SK스퀘어 +38→+30 8%p 회귀 사례 방지, +30% 후 -12% trail까지 보호

**변경 4: stale 임계 단축 (`config/evolved_overrides.yml`)**
- Tier 1 알림: 30 → **20영업일** + ±3%
- Tier 2 자동매도(시간): 45 → **30영업일** + ±3%
- Tier 2 자동매도(조건): 30 → **20영업일** + ±2% + 거래량 50% 미만
- 쿨다운: 7일 → 5일

**변경 5: 격주 리밸런싱 (`kr_scheduler.run_core_holding_scheduler`)**
- rebalance_interval_weeks=2 (월 1회 → 격주 1회)
- last_rebalance_date 기반 트리거 (월별 트래킹과 병존)
- 토요일 갱신 → 박스권 종목 빠른 회수

**기대 효과**
- 오리온/KT급 박스권 종목 진입 자체 차단 (60일+5% 미달)
- 보유 중 박스권 → 5/19~5/30 자동 컷
- SK스퀘어급 추세 종목은 분할익절 OFF로 끝까지 가져감

### 2) P0-1 계측 보강 (수급 델타 영속화)

**배경**: 5/11 자동 cron 검증 → 수급 델타 진입 0건. `trades.entry_reason`에 'buy_signal'만 저장, supply_trend reasons는 메모리에서만 사용. 효과 측정 트레이스 zero. 5/18 재검증 예약(job c8ee3cd0).

**변경**
- `supply_trend.SupplyTrendStock`: `delta_ratio: float = 0.0` 필드 추가
- `_analyze_supply_trend`: 반환 객체에 `delta_ratio=round(delta_ratio, 2)` 주입
- `swing_screener._apply_strategic_overlays`: `candidate.indicators["supply_delta_ratio"]` 영속화 + reasons 표시
- `kr_scheduler._check_orders`: `_sig_metadata['indicators']['supply_delta_ratio']` → `_indicators["supply_delta_ratio"]` 추출 → `trade_journal.record_entry`로 `indicators_at_entry` 영속화

**검증 SQL (5/18 재시도)**
```sql
SELECT t.symbol, t.entry_strategy, t.entry_time::date,
       (t.indicators_at_entry->>'supply_delta_ratio')::float AS delta,
       t.pnl_pct
FROM trades t
WHERE t.market='KR' AND t.entry_time >= '2026-05-11'
  AND (t.indicators_at_entry->>'supply_delta_ratio')::float >= 3
ORDER BY t.entry_time DESC;
```

### 코드 리뷰 결과 (P0/P1/P2)
- **P0**: 0건
- **P1**: 0건 (ATR-linked trailing은 `not is_core` 가드 검증 완료 — 12% trailing 정상 적용)
- **P2 (모니터링)**:
  - 가중치 변경 시 점수 분포 변화로 min_score=70 통과 종목 변동 가능 → 첫 격주 리밸런싱 결과 점검
  - last_rebalance_date 파싱 시 짧은 "YYYY-MM" 형식 폴백 — 안전 try/except 처리됨
  - 새 점수 분포 모니터링: 30영업일 운영 후 통계 비교

## 2026-05-10 — 사전징후 P0-1: 수급 델타 보너스

### 배경
4-전문가 분석(strategy/market/trade/general-purpose) 결과, 급등 사전징후 포착 부족의 핵심 원인은 **수급 1차 미분(가속도)** 누락. 5/4 SK하이닉스 사례:
- 4/30~5/4 외국인 누적 412만주
- 5/4 단독 289만주 → 직전 5일 평균 대비 **약 3.5배 점프**
- 우리 봇은 이를 인식하지 못해 09:21 차단 + 진입가 한도 차단 → +31% 폭등 미포착

### 변경 (`src/signals/strategic/supply_trend.py`)
- `_analyze_supply_trend`에 `delta_ratio` 계산 추가
  - `today_net = foreign_daily[-1] + inst_daily[-1]`
  - `prev_5_avg = mean(직전 5일 외국인+기관)`
  - `delta_ratio = today_net / prev_5_avg`
- `_calculate_trend_score`에 `delta_ratio` 파라미터 추가
  - `≥5x` (폭증): **+30점**
  - `≥3x` (점프): **+20점**
- reasons에 "수급 델타 점프(N.Nx)" 표시

### 효과 가설 (5영업일 + 5건 평가)
- 5/4 SK하이닉스급 시그널 사전 포착 (delta_ratio ~3.5x → +20점)
- 진입 종목 D+1 평균 수익률 비적용 대비 **+0.5%p 개선**
- 외국인 5일 누적 + 델타 점프 조합 시 강한 시그널 (스코어 100 도달 가능)

### 안전 마진
- daily_max -5% 영향 0 (점수 보너스만, 진입 게이트 그대로)
- cross_validator 누적 감점 cap -15 그대로
- 추격매수 hard block(R6 -15) 그대로
- 점수 상승 → 진입 빈도 증가는 max_positions/daily_max_new_buys 한도로 통제

### 미반영 (보류 — 5영업일 평가 후)
- P0-2 장초반 -8 감점 bull 체제 분기
- P1 거래량/가격 다이버전스, BB Squeeze, 호가 체결강도, 섹터 동시 강세
- P2 텔레그램 채널 Phase 1 (수동 forward)

### 검증
- py_compile 통과
- 봇 재시작 정상
- monitoring-checkpoints.md에 5/16 평가 항목 등록

## 2026-05-09 — W19 monitoring 분석 + theme_chasing 5% 자동할당 P0 버그 수정

### 배경
5/9 00:00 weekly_rebalance 실행 후 W19 monitoring 자동 검증(SQL 9건) 분석 결과:
- **P0 버그**: `theme_chasing.enabled:false`인데 LLM rebalance가 **5% 자동 할당**
- 원인: `strategy_evolver._apply_allocation_guardrails`의 `self._config` 미주입 → enabled 체크 분기 무력화 → momentum_breakout만 0% 강제됨

### F-3 효과 검증 (5/4 이후 5영업일, 16건 거래)
| 전략 | n | 승률 | 평균 PnL | 총 손익 |
|------|---|------|---------|---------|
| core_holding | 1 | 100% | +30.22% | +741k (SK스퀘어) |
| sepa_trend | 4 | 75% | +5.05% | +221k |
| strategic_swing | 5 | 60% | +1.09% | +168k |
| gap_and_go | 4 | 75% | +1.63% | +107k |
| rsi2_reversal | 2 | 50% | -0.13% | -8k |
| **합계** | 16 | - | - | **+1,229k** |

→ F-3 자본 회전 + 패널 통합 + 슬리피지 분기 효과 양호.

### 변경

**P0: `_apply_allocation_guardrails` evolved_overrides 직접 읽기**
- `self._config` 미주입 회귀 방어
- `get_evolved_config_manager().get_overrides()` 호출
- enabled:false 전략을 _disabled set에 추가
- self._config 폴백 경로도 보존 (외부 주입 시)

**evolved_overrides.yml 즉시 환원**
- `strategy_allocation.theme_chasing: 5.0 → 0.0`
- `strategy_allocation.sepa_trend: 47.3 → 52.3` (재배분)
- `_meta`: source=manual_review_locked, 5/9 P0 버그 수정 사유 명기

### W19 monitoring 검증 결과 (9건 SQL)
✅ 누적 감점 cap -15: sepa 66.7%/+6.42%, gap/core 100% — 정상
✅ rsi2/gap 1차 익절 4%×0.40: gap 4건 first_tp 2 (50% 도달)
✅ core 트레일링 -8%: SK스퀘어 +30.22% / HD현대일렉 +14.6% 재확인
✅ theme_chasing 폐지 효과: 진입 0건 ✓
✅ SQL 화이트리스트: SELECT/WITH만 통과 (보안 정상)
⚠️ 패널 추천 효과: 추천 1건(+10.15%) vs 비추천 15건(+3.47%) — 표본 부족
⚠️ 슬리피지 SQL: market_regime 컬럼 없음 (DB 스키마 보강 필요, 별도 P1)

### 검증
- py_compile 통과
- 봇 재시작 정상
- 다음 weekly(5/16) theme_chasing 0% 유지 확인 예정

## 2026-05-07 — 코어 stale D안 하이브리드 자동매도 + P0/P1 코드리뷰

### 변경
- `_check_core_stale_alert` D안 하이브리드 자동매도 추가
  - **Tier 1 (알림)**: 30영업일+ ±3% (기존)
  - **Tier 2 (자동매도)**:
    - 시간 기반: 45영업일+ ±3%
    - 조건 기반: 30영업일+ ±2% + 거래량 50% 미만 5일+
- 자동매도 시 SignalEvent.SELL emit (조기경보와 동일 경로)
- 거래량: `broker.get_daily_prices(days=25)` → 당일 제외 후 5/20일 평균 비율
- `config/default.yml core_holding` 신규 6 파라미터

### 코드리뷰 P0/P1 즉시 수정 (4건)

**P0-1: `_pending_sells`/`exclude_symbols` 가드** (batch_analyzer.py)
- `_check_core_stale_alert`에 같은 사이클 중복 SELL 차단
- 호출자(_monitor_core_positions)가 exclude_symbols 전달

**P0-2: 정확한 KR 영업일 계산**
- `int(elapsed_days * 5/7)` 단순 환산 → `_kr_business_days(start, end)` 헬퍼
- `is_kr_market_holiday` 활용 (휴일 정확 반영)
- 자동매도 시점 1주 일찍 당겨지는 회귀 방지

**P0-3: daily_prices 정렬 + 당일 제외**
- 첫 인덱스 date 비교 → 당일이면 offset=1
- `len(volumes) == 20` 검증 강화
- 장 시작 직후 당일 거래량 0 왜곡 회피

**P1-4: rebalance_exclude 화이트리스트**
- 사용자가 `core_holding.rebalance_exclude` 설정한 종목은 자동매도 면제
- 운영자 보호 의지 일관성 (월 리밸런싱 + stale 자동매도 동일)

**P1-1: emit 실패 시 분기 분리**
- 발행 실패 시 텔레그램 재통지 + Tier 1 알림 경로 폴백
- 운영자가 자동매도 실패 인지 보장

### 안전 마진
- daily_max -5% 그대로 (자동매도는 SELL이라 신규 진입 한도 무관)
- ATR 트레일링 -8%, 조기경보 -12%, MA200 그대로
- 모든 안전 장치 4중 보존

### 검증
- py_compile 통과 (3 파일)
- 봇 재시작 정상

## 2026-05-07 — 코어홀딩 stale_alert (자동매도 X, 텔레그램만)

### 배경
strategy-advisor 분석 결과 **core_holding은 모든 stale 청산 로직에서 명시 제외** → ±5% 박스권으로 영원히 머물러도 자동 청산 0건. 자본 묶임 위험.

현 보유 코어:
- 271560 오리온: ±0.5% 박스권 5+영업일 (트리거 전부 휴면)
- 009540 HD한국조선해양: -3.4% (트레일링 미활성)

### 변경
- `src/core/batch_analyzer.py`:
  - 신규 `_check_core_stale_alert(core_positions)` 메서드
  - `_monitor_core_positions` 끝에서 호출
  - 조건: 30영업일+ 보유 + |PnL| ≤ 3% → 텔레그램 경보
  - 알림 후 7일 쿨다운 (재발송 방지)
  - 자동매도 X (사용자 결정 보존)
  - cache: `~/.cache/ai_trader/core_stale_alerts.json`
- `config/default.yml core_holding`:
  - `stale_alert_enabled: true`
  - `core_stale_days: 30`
  - `core_stale_pnl_band_pct: 3.0`
  - `core_stale_cooldown_days: 7`

### 안전 마진 (자동매도 안 함)
- daily_max -5% 영향 0
- ATR 트레일링 -8%, 조기경보 -12%, MA200 이탈 그대로
- 사용자가 알림 받고 다음 월초 리밸런싱에서 결정

### 효과 가설 (3개월 운용)
- H1: alert 발동 종목의 30일 후 PnL이 미발동 코어보다 저조 (Mann-Whitney U test)
- H2: 사용자 청산 결정 시 회수 자본의 다음 코어 후보 진입 IRR > 보유 지속 IRR

### 롤백 트리거
- 발동 종목이 30일 내 신고가 50%+ 돌파 → 임계 너무 빡빡 → 35영업일/±2% 완화
- 사용자 5회 모두 "보유 지속" 선택 → 임계 완화
- 첫 3건 알림 후 손익 악영향 → 비활성화

### 검증
- py_compile 통과
- 봇 재시작 정상

## 2026-05-06 — F-3 코드리뷰 P0/P1 즉시 수정

### 배경
F-3 변경(cc16461) 코드리뷰 결과 P0 2건 + P1 3건 발견. 즉시 수정.

### 변경

**P0-1: `max_daily_new_buys` 데드 키 강제** (`src/risk/manager.py:can_open_position`)
- F-3에 7건 한도 추가했으나 **코드 어디에도 강제 안 됨** (데드 키워드)
- can_open_position에 신규 카운트 로직 추가:
  ```python
  if side == BUY and strategy != core_holding:
      today_buy_count = sum(1 for p in positions if p.entry_time.date() == today)
      if today_buy_count >= config.max_daily_new_buys:
          return False
  ```
- 차단 메시지: "일일 신규 매수 한도 도달 (X/7, 코어 제외)"

**P0-2: capital_check 영속화** (`src/schedulers/kr_scheduler.py:4699-4740`)
- `last_capital_check_date` 인메모리만 → 봇 재시작 시 같은 날 중복 실행 가능
- `_capital_checked_<date>.flag` 파일 추가 (lunchtime과 동일 패턴)
- 실행 시각: 14:00 → **13:50** (sepa 14:30 차단 안전망 정렬)

**P1-3: execute_pending_signals 14:30 SEPA 차단** (`src/core/batch_analyzer.py:840`)
- `sepa_trend.generate_batch_signals`은 14:30 차단하나, pending에 저장된 시그널은 미적용
- 13:50 capital_check이 sepa 시그널을 14:30 윈도우에 강제 진입시킬 위험
- execute_pending_signals 루프 내 추가:
  ```python
  if sig.strategy == "sepa_trend" and now.hour >= 14 and now.minute >= 30:
      skip
  ```

**P1-4: capital_check None 방어**
- `getattr(portfolio, "total_equity", None)` 가드
- equity/cash None 시 warning 로그 + 다음 분에 재시도 가능
- `last_capital_check_date = today`를 성공 분기 안으로 이동 (예외 시 재시도 보장)

**P2-8: 로그 텍스트 잔존 정정**
- "12:30 윈도우" → 실제 시간 반영

### 검증
- py_compile 통과 (3 파일)
- 봇 재시작 정상

## 2026-05-06 — F-3 자본 회전 효율 개편 (한방 적용)

### 배경
4-전문가(engine-monitor + strategy-advisor + param-optimizer + market-analyst) 분석 결과:
- 사용자 우려 일부는 오해 (시그널 매일 가능, weekly = allocation 조정만)
- 일부는 사실: sepa 일평균 0.77건(이상치 1.0~1.5), 빈 평일 7%, 5/6 시점 현금 35.7%
- strategy-advisor 권고: **옵션 F (08:20 후보 큐 + 익절 트리거)** P0
- market-analyst 권고: **12:30 → 13:30 lunchtime 이동** (기관 오후 수급 반영)
- 사용자 결정: **"한방에 F-3"**

### 변경 (5건)

**1. `config/evolved_overrides.yml batch.strategy_limits 한도 확대**
- sepa_trend: 5 → **10** (이상치 일평균 1.0~1.5건 확보)
- rsi2_reversal: 3 → 5
- strategic_swing: 신규 명시 5
- gap_and_go: 2 → 3
- theme_chasing: 0 (폐지 5/4)

**2. `batch.min_score`: 60.0 → 55.0**
- engine-monitor 권고 (시장 수급 약세일 시그널 부족 해소)
- cross_validator 4중 안전망 그대로 → 추격매수 위험 미증가

**3. `batch.daily_max_new_buys`: 5 → 7**
- 자본 회전 가속 (기존 max_positions+flex 8+2=10 그대로)

**4. `batch.lunchtime_scan.time`: '12:30' → '13:30'**
- 기관 오후 수급 반영 시점 (market-analyst 권고)
- 14:00 자본활용률 체크와 30분 간격 두어 단계적 활용

**5. `src/schedulers/kr_scheduler.py` 14:00 자본활용률 체크 task 신규**
- 현금 비율 > 25% 시 `execute_pending_signals()` 자동 호출
- lunchtime_scan(13:30) 후 30분 후 재진입 트리거
- 추격매수 4중 안전망 그대로 (cross_validator -15, max_positions 가중, 14:30 sepa 차단, regime)

### 안전 마진 보존
- daily_max -5% 그대로 (4건 동시손절 4.48% < 5%)
- max_position_pct 28% 그대로
- max_positions 8 + flex 2 = 10 그대로
- cross_validator 누적 감점 cap -15 그대로
- 09:00~09:29 장초반 차단 그대로
- 14:30 이후 sepa 진입 차단 그대로

### 효과 가설 (5영업일 평가)
| 지표 | 현재 | 목표 |
|------|------|------|
| 현금 비중 | 35.7% | 18~20% |
| sepa 비중 | 19.7% | 35~40% |
| 일평균 sepa 진입 | 0.77건 | 1.5~2건 |
| 일평균 swing 진입 | 0.80건 | 1.2~1.5건 |
| 월 추가 수익 | - | +94~141k |

### 롤백 트리거
- 5영업일 daily_max -5% 도달 1회 이상 → 즉시 롤백
- 추격매수 손익비 -10% 악화 → min_score 55→58 단계 환원
- raw 보유 종목 12+ → 14:00 체크 임계 25% → 35% 상향

### 검증
- py_compile 통과
- 봇 재시작 정상 (active)
- monitoring-checkpoints.md에 5/13 평가 항목 등록 예정

## 2026-05-06 — max_positions 잔여 비율 가중 카운트

### 배경
사용자 지적: 1차/2차 익절로 잔여 작아진 포지션도 max_positions 카운트에서 1슬롯 차지 → 자본 충분한데 신규 진입 차단.

분할 익절 단계별 잔여:
- NONE 100% / FIRST 80% / SECOND 48% / THIRD 31% / TRAILING ~31%

### 변경
- `src/risk/manager.py`:
  - 신규 `set_exit_manager(em)` setter
  - 신규 `_get_position_weight(symbol)`: ExitManager의 `remaining_quantity / original_quantity` 비율 반환
    - 0.2 floor (트레일링 잔여라도 최소 1/5 슬롯 — 남용 방지)
    - ExitManager 미연결 시 1.0 폴백 (기존 동작)
  - `can_open_position` 비코어 카운트 변경:
    - 단순 `len(positions) - core_count` → `sum(weight)` 가중 합산
    - 차단 메시지에 raw count 함께 표시 (디버깅 가시성)
- `scripts/run_trader.py:610`:
  - ExitManager 초기화 직후 `risk_manager.set_exit_manager(exit_manager)` 호출
  - 로그: "RiskManager ↔ ExitManager 연결 (max_positions 가중 카운트)"

### 안전 장치
- max 슬롯 8 + flex 2 = **10 그대로 유지**
- 가중 합산이 10 초과 못 함
- 0.2 floor로 트레일링 잔여 무한 진입 방지
- 다른 게이트(현금, daily_max, 섹터, 전략 budget) 그대로

### 효과
- 자본 충분 + 1차 익절 진행된 포지션 다수 시 신규 슬롯 여유 확보
- 예: 5건 보유 중 3건이 FIRST(0.8) → 4.4 슬롯 사용 → 3.6 슬롯 여유 (이전 단순 카운트는 5)

### 검증
- py_compile 통과
- 봇 재시작 정상
- 로그 "RiskManager ↔ ExitManager 연결" 확인

## 2026-05-05 — 슬리피지 체제 분기 (bull 5% / neutral·bear 3%)

### 배경
2026-05-04 추천 10종 80% 적중 / 평균 +5.91% vs 우리 +2.39% → -3.5%p (~90만원) 기회비용. 차단 사유: `max_entry_slippage_pct = 3.0%` 갭업 컷이 강세장 폭등 종목 차단.

### 3-전문가 검증
- **trade-analyst**: "갭업 = 손해" 거짓 (DB 136건). +5~10% 구간 승률 53.8% (vs 전체 46.3%). 단, 점수 95-100점 37.9%/-0.58% + 09:00~09:29 진입 31.3%/-740k 패턴은 데이터 지지.
- **market-analyst**: 갭업 후속은 체제 의존. bull + 거래량 동반 = 추세 시작 신호.
- **strategy-advisor**: bull 한정 완화가 안전 (옵션 ②). 사용자 우려(추격매수 재발)는 bear/neutral에서 발생 → 그 영역은 보수 유지.

### 변경
- `config/evolved_overrides.yml batch.max_entry_slippage_pct`:
  - 단일 float `3.0` → dict `{bull: 5.0, neutral: 3.0, caution: 3.0, bear: 3.0}`
  - bull에서만 +2%p 완화, 나머지는 그대로
- `src/core/batch_analyzer.py:166-185, 308-312`:
  - dict 로드 + 하위 호환 (단일 float도 허용)
  - `_slippage_by_regime` 신규 attribute
  - PendingSignal 생성 시 `self._market_regime` 기반 lookup

### 효과 가설 (5영업일 + 5건 평가)
- bull 레짐 신규 통과 종목 평균 PnL ≥ 0%
- bear/neutral 거래는 변경 전 대비 ±2%p 이내
- 일일 -5% 도달 0~1회

### 안전 마진
- bear/sideways 3% 유지 (사용자 우려 보존)
- cross_validator 추격매수 -15 (등락률/ATR>1.5)는 그대로 — 5/4 삼성증권 +25% 갭은 어차피 차단
- 09:00~09:29 장초반 차단 그대로 (-740k 패턴 데이터)
- 누적 감점 cap -15 그대로

### 롤백 트리거
- bull 갭업 통과 종목 3건 이상 -7%↓ 손절 → 24h 내 환원
- 5영업일 누적 손익비 < 1.0 → bull 5→4%

### 검증
- py_compile 통과
- 봇 재시작 정상
- monitoring-checkpoints.md에 5/12 검증 항목 등록

## 2026-05-04 — theme_chasing 폐지 + 3-에이전트 검증 P0/P1 일괄

### 배경
2026-05-03 11건 변경 후 3-에이전트 통합 검증(risk-auditor + param-optimizer + 코드리뷰).

### theme_chasing 전략 폐지 (param-optimizer 검증 결과)
- **이전 변경(min_score 65→75)이 역효과 판명**:
  - DB 75-80점: 21.4% 승률 / -1.01% (최악 구간)
  - DB 80-85점: 11.1% 승률 / -1.08% (최악2)
  - DB 70-75점(차단되는 구간): 75% 승률(n=4) — 임계가 정반대 작용
- 누적 44건 -300k 손실, 보유 0일 78%, manual 청산 67% — 구조적 부적합
- 1일+ 잔류 4건만 75% 승률 → 점수 아닌 **보유 기간**이 진짜 구분자

**조치**:
- `theme_chasing.enabled: true → false`
- `strategy_allocation.theme_chasing: 5.0 → 0.0`, `sepa_trend: 44.2 → 49.2` (재배분)
- 재활성화 조건: 보유 기간 필터(4일+) 또는 80+ 임계 + 강세 테마장 한정

### 코드리뷰 P0/P1 즉시 수정 (5건)

**P0-A: V자 재진입 1회 제한** (`src/risk/manager.py`)
- 시나리오: 손절 → V자 +5% 재진입 → 재손절 → 또 V자 → 무한 재진입 가능
- daily_max worst case: 1종목 2회 손절 = 2.5%p, 4건 동반 시 6.25% (5% 한도 초과)
- 신규 `_stop_loss_rebound_used` set: V자 재진입 사용 마킹 → 재손절 시 당일 영구 차단

**P1-2: 패널 보너스 side==BUY 분기** (`src/core/cross_validator.py`)
- 매도 시그널에도 패널 보너스가 적용되어 청산 점수 부풀림 → 게이트 통과율 인위 증가
- `is_buy_signal = str(side).upper().endswith("BUY")` 가드 추가

**P1-3: 패널 21일 폐기 + freshness <0.5 보너스 0**
- 14일 후 신선도 0.3 floor에 의해 영구 +2 보너스 → stale 추천이 게이트 우회
- 21일 초과 시 보너스 미적용
- freshness < 0.5 시 보너스 미적용 (시장 상황 변화 반영)

**P1-1: stale lock 단축** (`_load_panel_outlook`)
- 일요 갱신 직후 첫 호출 실패 시 6시간 stale lock → 월요일 패널 미적용
- 실패/None lock 30분으로 단축, 성공 lock은 6시간 유지

**P2-5: panel_risks 빈 시 LLM 가이드 미출력**
- "위 매크로 리스크가..." 문구가 컨텍스트 없이 부유 → 헛된 NO 편향 가능
- `risk_guide` 변수로 조건부 출력

### 토큰 cap 완화 (사용자 요청 2~3배)
- `_build_wiki_context` 5KB → **12KB**
- 전략별 wiki 교훈 600자 → **1200자**
- 직전 주 매도후 복기 1500자 → **3000자**
- 직전 주 monitoring 1200자 → **2500자**
- panel_risks 3건/120자 → **5건/250자**

### 검증
- py_compile 통과 (3개 파일)
- 봇 재시작 정상
- monitoring-checkpoints.md에 검증 항목 등록

### param-optimizer 추가 발견 (모니터링)
- strategic_swing 18.8%: trending_bull에서 28.6% 승률(!) — bull 전환 시 위험. ranging 한정 우수
- 누적 cap -15: 60-75점 67.9% 승률 합산 — 합리적이나 영향 작음 (5건만 cap 적용)
- rsi2 4%×0.40: 단기 회전 적합 검증 (보유 28h vs SEPA 70h)
- rsi2 12.5%: 진입 빈도 변화 효과 제한적

## 2026-05-03 — 전문가 패널 통합 (P0+P1+P2 일괄)

### 배경
사용자 요청: "전문가 패널 분석을 단순 리포트 아닌 전략 활용까지 확대 + 리스크 팩터 반영".

기존 활용:
- swing_screener: 추천 종목 +25점 보너스 (SEPA만)
- kr_scheduler 장중 LLM 검증: 패널 regime으로 통과 기준 차등화

활용 한계:
- kr_screener(일반 스크리너) 미연동 — 모멘텀/테마/RSI2/갭 후보는 보너스 X
- risk_factors 미활용
- LLM regime + 패널 regime 이중 시스템, 우선순위 미정의

### 변경 (`src/core/cross_validator.py`)

**P0: 모든 전략 진입 시 패널 추천 보너스**
- 신규 메서드 `_load_panel_outlook()` (6시간 캐시)
- 규칙 10 추가: `symbol in self._panel_recommended` → `+max(2, conv × 10 × freshness)` 보너스
- swing_screener의 +25점과 별도로, 모든 전략에 일관 적용 (보수 보너스 +5~+10)
- 14일까지 신선도 0.3까지 감소

**P1: risk_factors → LLM 2차 검증 컨텍스트 주입**
- `llm_second_check`에 `📌 주간 매크로 리스크` 섹션 추가
- 상위 3건만 (토큰 절약), 각 120자 제한
- LLM에게 "리스크가 종목/전략에 직접 영향 가능 시 보수적 NO" 가이드

**P2: regime 이중 시스템 보수적 결합**
- 신규 메서드 `_combine_regime(llm_regime)`:
  - llm + panel 모두 bull → bull 유지
  - 둘 중 하나가 bear → bear 우선 (보수)
  - 그 외 neutral
- LLM 2차 검증 프롬프트에 `(LLM+패널 결합={panel_combined_regime})` 표시

### 검증
- py_compile 통과
- 봇 재시작 정상

### 모니터링
- 일요일 21:00 패널 갱신 후 cross_validator가 6시간 내 자동 흡수
- 다음 LLM 2차 검증부터 risk_factors 반영 시작
- 효과 측정: 패널 추천 종목 vs 미추천 종목 진입 후 실현 PnL 비교 (5/9 후속복기)

## 2026-05-03 — 엔진 P0 적용 (감점 cap + 단기 회전 1차 익절)

### 배경
strategy-advisor 엔진 흐름 진단에서 P0 2건 발견. 사용자 승인 후 일괄 적용.

### 변경

**P0-1: cross_validator 누적 감점 cap -15** (`src/core/cross_validator.py`)
- 시간대 -8 + 지표결손 -8 + MA200 -5 + 극단PER -5 = 최대 -26 누적 가능 → 60-70점대 종목 자동 차단(91.7% 승률 영역) 역설
- `TOTAL_PENALTY_CAP=15` 도입, 누적 감점 초과 시 capped
- Hard block 예외 화이트리스트: "추격매수", "RSI과매수", "적자+고PBR" — 단독 차단 의도 보존
- 가설: 60-75점대 차단율 30%↓, 통과 종목 승률 보존

**P0-2: rsi2_reversal/gap_and_go 1차 익절 분기** (`scripts/run_trader.py:_strategy_exit_params`)
- 단기 회전(평균 보유 1.5일) 전략은 SEPA(5-7일)와 같은 5%×0.20 비율 부적합
- rsi2_reversal: first_exit_pct 5.0→**4.0**, first_exit_ratio 0.20→**0.40**
- gap_and_go: first_exit_pct ~2.4→**4.0**, first_exit_ratio 0.20→**0.40**
- 가설: 거래당 평균 PnL +0.3%p 개선, 1차 도달율 증가, 잔여 손절률 감소

### 모니터링 체크포인트 등록
- `docs/operations/monitoring-checkpoints.md` 활성 섹션에 2건 추가 (검증 SQL + 롤백 트리거 포함)
- 5영업일(2026-05-08) 후 1차 평가

### 검증
- py_compile 통과
- 봇 재시작 정상

## 2026-05-03 — Phase 2+3 + 통합 코드리뷰 P0/P1 반영

### 배경
사용자 요청: Phase 2+3 진행 후 상세 코드리뷰. 두 에이전트 통합 리뷰 결과:
- Phase 1+2+3 코드리뷰: P0 3건(SQL 안전성, DB 누수, multi-statement) + P1 7건
- 엔진 전체 흐름 진단: P0 2건(누적 감점 cap, 분할익절 분기) + P1 5건

### Phase 2 신규 — 모니터링 자동 검증
- `src/analytics/monitoring_runner.py` 신규
  - `MonitoringRunner.run_weekly()`:
    - `docs/operations/monitoring-checkpoints.md` 활성 섹션 파싱
    - 활성 체크포인트의 SQL 코드블록 자동 추출 + 실행
    - 결과를 `~/.cache/ai_trader/wiki/monitoring/{iso_year}-W{iso_week:02d}.md`에 영속화
    - 텔레그램 요약 메시지
- `src/schedulers/kr_scheduler.py:4117-4135`
  - 토 09:30 post-exit 직후 monitoring_runner 자동 실행 hook

### Phase 3 — Wiki 컨텍스트에 monitoring 결과 통합
- `src/core/evolution/strategy_evolver.py:_build_wiki_context`
  - 직전 주 `wiki/monitoring/*.md` 추출 (~1200자) 추가
  - 다음 weekly_rebalance LLM 자동 흡수 → 의사결정 루프 닫힘

### 코드리뷰 P0/P1 반영
- **P0-3 SQL 화이트리스트** (`monitoring_runner.py:_execute_checkpoint`)
  - SELECT/WITH 시작만 허용 (DROP/DELETE/TRUNCATE/UPDATE 차단)
  - md 편집 실수로 인한 운영 DB 파괴 방지
- **P0-1 DB 연결 누수 보호**
  - `conn = None` 초기화 + finally close 패턴
  - `asyncio.CancelledError`는 명시적 raise (graceful shutdown 보장)
- **P1-4 monitoring 파일 정렬 mtime → 파일명**
  - `key=lambda p: p.name` (YYYY-WNN.md 정렬 가능)
  - 백업 복원 시 mtime 흐트러짐 방어
- **P1-6 monitoring 실패 텔레그램 알림 격상**
  - logger.warning → logger.error + `_send_error_alert`
  - 운영자가 stale 컨텍스트 인지 가능
- **P2 이모지 제거** (CLAUDE.md 규칙)
  - `❌` → `[ERROR]`

### 검증
- py_compile 3파일 통과
- 봇 재시작 정상

### 미반영 (사용자 결정 대기)
- 엔진 P0-1: cross_validator 누적 감점 cap -15 (60-70점대 종목 차단율 30%↓ 가설)
- 엔진 P0-2: rsi2_reversal/gap_and_go 1차 익절 5%×0.20 → 4%×0.40 (단기 회전 분기)

## 2026-05-03 — Phase 1: Wiki + Post-Exit → Rebalance LLM 컨텍스트 통합

### 배경
사용자 요청: "llm위키와 모니터링이 서로 연동되서 누적하며 리밸런싱 및 우리 전략판단에 도움이 되도록 하자".

기존 진단:
- Trade Wiki는 cross_validator(진입 게이트)에만 활용
- Strategy Evolver(rebalance)는 단순 통계만 보고 LLM 결정 — "왜 부진/양호한지" 인사이트 없음
- weekly_post_exit_*.md 페이지는 작성만 되고 흡수 약속만 있음

3단계 통합 설계 중 Phase 1 즉시 구현 (다음 5/9 weekly_rebalance에서 첫 반영).

### 변경
- `src/core/evolution/strategy_evolver.py`
  - **`_build_wiki_context(strategies)` 신규 메서드**:
    - `~/.cache/ai_trader/wiki/strategies/{strategy}.md`에서 "## 교훈" 섹션 추출 (전략당 ~600자)
    - 직전 주 `weekly_post_exit_*.md`의 LLM 분석 섹션 추출 (~1500자)
    - 마크다운 결합, 최대 5KB
  - **`rebalance_strategy_allocation` 통합**:
    - LLM 호출 직전 wiki_ctx 빌드
    - user_prompt에 "📚 누적 교훈 (Trade Wiki + 직전 주 매도후 복기)" 섹션 추가
  - **system_prompt 가이드 추가**:
    - "통계만 보지 말고 누적 교훈과 함께 판단"
    - "직전 주 매도후 복기 LLM 분석은 단기 신호 보조, 90일 누적 우선"
    - "Wiki 교훈에 명시된 패턴이 있으면 reasoning에 인용"
  - reasoning 필드 의무화: "1주/30일/90일 시계열 비교 + 누적 교훈 인용 명시"

### 검증
- 스모크 테스트: `_build_wiki_context` 2700자 정상 생성 (sepa/swing/rsi2/theme/core 5전략 교훈 + 직전 주 후속복기)
- py_compile 통과
- 봇 재시작 정상

### 미반영 (Phase 2, 3)
- Phase 2: Monitoring 체크포인트 자동 검증 (활성 SQL 자동 실행 → wiki/monitoring/*.md)
- Phase 3: 매일 evolve(20:30)와 cross_validator에도 통합

### 다음 검증
- 5/9 토 00:00 weekly_rebalance에서 LLM reasoning에 "Wiki 교훈 인용" 포함 여부 확인
- monitoring-checkpoints.md 갱신

## 2026-05-03 — 거래 원칙 리포트 분석 후속 + 코드리뷰 P0+P1 반영

### 배경
2026-05-03 주간 거래 원칙 리포트 분석 결과:
- L3 경험 원칙(67% 승률) vs 5/2 LLM rebalance(rsi2 9.5% 감액) 모순
- 단일 시점 표본(4월 7건) 과적합 의심
- theme_chasing 누적 -300k (44건, 승률 34.1%)

3건 권고 일괄 진행 후 통합 코드 리뷰에서 P0 2건 + P1 4건 발견.

### 변경

**A: rebalance LLM 시계열 90일 추가** (`src/core/evolution/strategy_evolver.py`)
- review_period(7) + (30) + **(90)** 3시계열
- system_prompt: 누적 90일 우선, 30일 vs 90일 부호 불일치 시 체제 전환 의심
- reasoning에 1주/30일/90일 비교 명시 의무화
- **P0-2 수정**: `sync_from_db(days=7)` → `sync_from_db(days=90)` (90일 표본 누락 방지)

**B: rsi2_reversal allocation 9.5 → 12.5** (`config/evolved_overrides.yml`)
- sepa_trend 47.2 → 44.2 (합계 100%)
- 근거: 누적 60% 승률 + L3 경험 67%/+1점 — 4월 7건 표본 과적합 보정
- `_meta`에 manual_review + 사유 명기

**C: theme_chasing.min_score 65 → 75** (`config/evolved_overrides.yml`)
- L1 18건 분석: 0일 보유 78%, manual 청산 67%, 1일+ 보유 4건만 승률 75%/+2.14%
- 65점은 테마 검출만 통과되는 낮은 게이트 — 75 상향으로 초기확산 구간(2-4%)+테마확산 5종목+ 강제
- 효과 가설: 거래 빈도 60-70% 감소, 승률 34→45-50%, 평균 PnL +0.5~1.0%p 개선

**P0-1 수정: FILL 라벨링 trade_journal 폴백** (`src/core/engine.py:386-440`)
- `tj.get_open_trades(symbol)` → `tj.get_open_trades()` + symbol 필터 + entry_time DESC 정렬
- 메서드 시그니처 인자 미지원 → TypeError로 폴백 무력화 → 정렬 명시로 최신 trade 보장
- `Fill.avg_price` 데드 폴백 제거 (Fill 데이터클래스에 해당 필드 없음)

**P1-3 수정: V자 반등 통과 시 단축 평가** (`src/risk/manager.py:251-269`)
- stop_loss V자 반등 통과 시 `stop_loss_rebound_passed = True` 플래그
- 다음 `_exited_today` 분기에서 단축 통과 (이미 +5% 재돌파 검증됨)
- 두 게이트 직렬 차단 회귀 방지

**P1-4 수정: 부분 청산 시 `_exited_today` 등록 금지** (`src/risk/manager.py:479-487`)
- `is_full_exit=False`면 등록 안 함
- 잔여분 손절 시 잘못된 기준선(첫 부분 청산가) 사용 방지

### 검증
- py_compile 통과 (3개 파일)
- 봇 재시작 정상 (active)
- 다음 weekly_rebalance(5/9 토 00:00)부터 90일 시계열 자동 반영

### 미반영 (의도적 보류)
- P2-11 (90일 review 빈 경우 system_prompt 동적 약화): 5/9 첫 실행 후 결과 보고 검토
- rsi2_reversal 12.5%: per-position 25%보다 낮아 진입 시 12.5%로 축소된 포지션 — 자본금 충분 (25.4M × 12.5% = 3.18M > 200k min_position_value) 시 정상 작동
- strategic_swing 18.8% bull 편향 가드: 5/9 결과 후 결정

## 2026-05-02 — 통합 코드 리뷰 P0+P1+P2 일괄 반영

### 배경
3-에이전트 통합 코드 리뷰(general-purpose + risk-auditor + engine-monitor)에서 P0 2건, P1 3건, P2 1건 발견. A안(stop_loss V자 반등 재진입 허용) 채택 후 일괄 수정.

### 변경

**P0-1: FILL 라벨링 강건성** (`src/core/engine.py:386-440`)
- 마지막 분할청산 시 portfolio.positions에서 종목이 제거된 후라면 라벨이 "매도"로 폴백되던 문제
- 폴백 체인: portfolio.positions → trade_journal 오픈 trade → fill 객체의 avg_price
- `except Exception: pass` → 좁은 예외(`InvalidOperation, ZeroDivisionError, TypeError, ValueError`) + 디버그 로그
- `from decimal import Decimal, InvalidOperation` 추가

**P0-2: 재진입 A안 — stop_loss 종목 V자 반등 재진입 허용** (`src/risk/manager.py:251-265, 478-518`)
- 신규 메서드 `_check_stop_loss_rebound(symbol, current_price)`:
  - 30분 쿨다운 충족
  - 청산가 대비 +5% 이상 재돌파
- 기존 `_stop_loss_today` 무조건 차단 → 위 조건 충족 시 차단 해제
- 근거: W18 후속복기 stop_loss 24건 중 17건(71%)이 매도 후 +3%↑ 상승

**P1-3: PostExitReviewer 09:00 → 09:30 KST** (`src/schedulers/kr_scheduler.py:4087-4092`)
- weekly_rebalance(00:00) + KIS API 폭주 회피 (70종목 14초+)
- 윈도우: 토 09:30~09:44

**P1-5: data_collector keywords type-only 매칭** (`src/dashboard/data_collector.py:1123-1136`)
- 기존: type 또는 message 부분 매치 → "신규 매수 cooldown" 같은 리스크 메시지 오염
- 변경: type 정확 매치만 (`set in` 검사)

**P2-6: CLAUDE.md 절대 금지 패턴 4건 수정**
- `src/core/evolution/trade_reviewer.py:222`, `:574`
  - `float(t.pnl_pct or 0)` → `float(pnl_pct_val) if pnl_pct_val is not None else 0`
  - `sum(float(t.pnl or 0) for ...)` → `sum(float(t.pnl) for ... if t.pnl is not None)`
- `src/analytics/post_exit_review.py:133-135, 155`
  - `float(r[...] or 0)` 4건 → `float(...) if ... is not None else 0.0` 명시 None 체크

### 검증
- py_compile 통과 (6개 파일)
- 봇 재시작 정상 (active)
- 기존 검증: W18 후속복기 71건 표본은 그대로 유지

### 미반영 (의도적 보류)
- **rsi2_reversal 9.5% 사실상 비활성**: per-position 20% > allocation 9.5%. 다음 weekly_rebalance에서 LLM 자동 조정 기대
- **strategic_swing 18.8% bull 편향 가드**: 5/9 LLM rebalance 결과 검토 후 결정

## 2026-05-02 — 재진입 가격 조건 완화 (V자 반등 포착)

### 배경
주간 매도 후속 복기 (W18) 분석 결과:
- stop_loss 24건 중 17건(71%)이 매도 후 +3%↑ 상승 (KEC +36%, 후성 +35.5%, 롯데쇼핑 +35.3%)
- exit_type별 매도후 평균: stop_loss +9.91%, trailing +9.66%
- 강세장에서 손절 후 V자 반등을 놓치는 패턴 다수

GPT-5.4가 제안한 `stop_reentry_cooldown 5→2영업일`은 실제 코드에 존재하지 않는 파라미터 (LLM 사실 오류). 실제 KR 재진입 로직은:
- 당일 손절 차단 (다음날 자동 해제)
- 당일 청산 후 30분 쿨다운 + 가격 조건 (-3%~+3% 또는 +3% 초과)

### 변경
- `src/risk/manager.py:506-513` — `check_reentry_condition` 가격 조건 완화
  - 눌림/횡보 허용 범위: `-3% ≤ from_exit ≤ 3%` → **`-5% ≤ from_exit ≤ 5%`**
  - 재돌파 임계: `from_exit > 3%` → `from_exit > 5%`
  - 급락 차단 임계: `< -3%` → `< -5%`
  - 영향: 당일 청산 종목의 30분 쿨다운 후 더 넓은 가격대에서 재진입 가능

### 안전 장치
- 당일 한정 변경 (다음날 자동 해제 메커니즘 그대로)
- 30분 쿨다운 유지 (즉시 추격 진입 방지)
- 급락 -5% 미만은 여전히 차단 (추격 손절 방지)

### 검증
- py_compile 통과
- 효과 측정: N≥5 누적 후 stop_loss 24건 → 다음 주 후속복기에서 매도후 추세 변화 확인

## 2026-05-02 — 주간 리밸런싱 Decimal+float TypeError 재발 방지

### 배경
2026-05-02 00:00:10 주간 리밸런싱 실행 중 `unsupported operand type(s) for +=: 'float' and 'decimal.Decimal'` 에러 발생. ISO week 18 상태 저장 후 실패 → 이번 주 리밸런싱 미실행.

### 근본 원인
`trade_reviewer.py:_calculate_max_drawdown`:
- `cumulative = 0` (int) 초기화 후 `cumulative += trade.pnl_pct`
- DB sync 경로에서 `pnl_pct`가 Decimal로 들어오면 첫 iter에서 cumulative가 Decimal로 변환되지만, 일부 trade가 float일 경우 두 번째 iter에서 Decimal+float 충돌.
- `_generate_summary_for_llm`의 `total_pnl = sum(t.pnl for t in trades)` 도 동일 패턴.

### 수정
- `src/core/evolution/trade_reviewer.py:210-230` — `_calculate_max_drawdown`:
  - 초기값 `0` → `0.0` (명시적 float)
  - `cumulative += trade.pnl_pct` → `cumulative += float(trade.pnl_pct or 0)`
- `src/core/evolution/trade_reviewer.py:573` — `_generate_summary_for_llm`:
  - `sum(t.pnl for t in trades)` → `sum(float(t.pnl or 0) for t in trades)`

### 검증
- 스모크 테스트: review_period(7) 8건/win 37.5%/pf 0.38/dd 10.58% / review_period(30) 58건/win 41.4%/pf 1.40/dd 26.56% 모두 정상 계산.
- 봇 재시작 정상.

### 미실행 리밸런싱
- 2026-05-02 ISO week 18 상태가 이미 저장되어 다음 토요일(2026-05-09)까지 자동 재시도 없음.
- 수동 트리거 원하면 `~/.cache/ai_trader/last_rebalance.json` 삭제 후 봇 재시작 권장 (장 마감 후 안전 시간).

## 2026-04-28 — 검증 차단 해소 (좀비 포지션 + allocation 재조정)

### 배경
09:30~09:32 매수 시그널 5건 모두 차단. 진단 결과:
- 010140 삼성중공업 (점수 98→87, LLM soft-reject 통과) → "전략 예산 소진: strategic_swing 한도=2,588,146 사용=2,731,000"
- 005930 삼성전자 (점수 93) → 동일 사유
- 175330 / 032640 / 012750 → 자동 -14점 감점(장초반 -8, 지표결손 -6)으로 50점 미만

근본 원인:
1. 034020 두산에너빌리티 strategic_swing 좀비 포지션 2건 (3/16 55주 + 3/26 28주, 합계 5,940,000+2,884,000=8.82M)이 DB OPEN으로 잔존. 실제 KIS 보유 0주 (3/27 sepa_trend stop_loss 통합 매도 시 strategic_swing이 정리 안 됨)
2. 봇이 일부 포지션의 `pos.strategy` 필드를 "strategic_swing"으로 복원 못 해 사용액을 한도 초과 상태로 인식
3. cross_validator 장초반 -8 페널티가 batch 전략(strategic_swing)에도 적용

### 변경
- **DB cleanup**:
  ```
  UPDATE trades SET exit_time='2026-03-27 15:30:00',
    exit_quantity=entry_quantity, exit_price=entry_price,
    pnl=0, pnl_pct=0, exit_type='sync_reconcile',
    exit_reason='좀비 정리 (KIS 실제 보유 0주, 다른 trade로 청산 통합 추정)'
  WHERE symbol='034020' AND exit_time IS NULL;
  ```
  - 2 rows updated. `exit_type='sync_reconcile'` 사용 (기존 enum 재활용 — `trade_journal._sync_exit_types`에 이미 등록되어 review/evolve 모집단에서 자동 제외)
- `config/evolved_overrides.yml`:
  - `risk_config.strategy_allocation.strategic_swing`: 10.0 → **15.0**
  - `risk_config.strategy_allocation.sepa_trend`: 50.0 → **45.0**
  - 합계 100% 유지 (gap_and_go 10 + theme_chasing 5 + rsi2_reversal 15 + core_holding 10)
  - `_meta` 갱신 (manual_review, timestamp 2026-04-28T14:40:00)
- `src/core/cross_validator.py:134-137`:
  - 09:30~10:30 -8점 페널티 예외에 `strategic_swing` 추가 (배치 T+1 전략은 09:30 진입이 정상)
  - 코드 주석에 "장중 진입 추가 시 재검토 필수" 가드 명기

### 코드 리뷰 P0 반영
- **P0**: `exit_type='cleanup'` 신규 enum 사용 시 `trade_journal._sync_exit_types` 미인식 → strategic_swing 승률 75%→64% 즉시 왜곡. → `sync_reconcile`(기존 enum)으로 재변경하여 회피.
- JSON 저널: 3/16, 3/26은 30일 retention 외 (4/13~ 만 잔존) → 메모리 부활 위험 없음 ✓.

### 데이터 검증
- 4월 KR 거래 통계 (전략별):
  - strategic_swing: 12건 75% 승률 +1.40M
  - core_holding: 6건 67% +0.37M
  - sepa_trend: 17건 65% +0.11M
  - rsi2_reversal: 7건 43% -0.002M
  - theme_chasing: 27건 30% **-0.12M** (5% 캡 유지 정당화)
- daily_max 안전 마진: `min_stop_pct 4.0% × max_position_pct 28% × 4건 동시손절 = 4.48% < 5%` 유지 ✓
- 표본 한계: strategic_swing 12건은 95% CI ±24%p (bull 편향 가능) — `_meta`에 명기

### 미해결 (의도된 동작)
- 장중 자동진입(theme_chasing 강제 매핑) + theme_chasing 5% 잔여 < min_position_value 200k → 0주 차단. 의도된 손실 통제(승률 30%) → 변경 불필요.

## 2026-04-28 — 대시보드 주문 이벤트 매수/매도/익절/손절 구분

### 배경
홈 화면 "주문 이벤트 로그"에서 매수/매도가 모두 "체결" 단일 라벨로만 표시되어, 익절/손절 시각 구분 불가. 사용자 요청으로 4단계 분류 추가.

### 변경
- `src/core/engine.py:386-417` — FILL 이벤트 핸들러 분류 로직
  - BUY 체결 → 라벨 "매수" (badge-blue)
  - SELL 체결 + gross PnL > +0.25% → "익절" (badge-green)
  - SELL 체결 + gross PnL < -0.25% → "손절" (badge-red)
  - SELL 체결 + ±0.25% 이내 → "매도" (badge-gray, 수수료 임계 동가)
  - 메시지에 PnL% 포함 (예: "삼성SDI 매도 5주 @ 614,000 (-4.95%)")
  - OrderSide enum + 문자열 직렬화 양쪽 안전 (`endswith("BUY")` 폴백)
  - avg_price=None/0 폴백 시 "매도" 라벨 + PnL 미표시
- `src/dashboard/data_collector.py:1123-1131` — `get_order_history` keywords에 매수/익절/손절/매도 추가
- `src/dashboard/static/js/dashboard.js:592-672` — 배지 매핑 4타입 추가 + 메시지 색상 분기 (익절 green / 손절 red / 매수 blue / 매도 gray) + "체결" fallback 유지 (재시작 전 잔존 이벤트 호환)
- `src/dashboard/templates/index.html:219-221` — `.badge-purple` `.badge-gray` CSS 정의 추가

### 코드 리뷰 반영 (P1+P2)
- P1-1: OrderSide enum 비교에 문자열 폴백 추가
- P1-2: 수수료 임계값 ±0.25% 도입 (KR 왕복 0.227% 근사)
- P1-3: docstring에 "가중평균 기준 라벨" 명시
- P2-1: `if avg_px is not None and avg_px > 0` (CLAUDE.md "절대 금지 패턴" 준수)
- P2-2: Decimal 일관 사용 (마지막 표시만 float)
- P2-4: typeColors 룩업 단순화 (`typeColors[evtType] || 'badge-blue'`)

### 검증
- py_compile 통과 (engine.py, data_collector.py)
- 봇 재시작 정상 (active)
- 백워드 컴팩트: 재시작 전 잔존 "체결" 이벤트는 dashboard.js fallback으로 처리

## 2026-04-28 — 주간 매도 후속 복기 시스템 (Post-Exit Review)

### 배경
4/27 사용자 분석: 최근 2주간 매도 16건 중 10건이 매도 후 평균 +10.5% 추가 상승, 5건만 -5.8% 회피 성공 (강세장 효과 ~60% 설명). 매도 후 추세를 매주 자동 추적해 전략 진화 사이클에 반영하는 시스템 필요.

### 추가
- `src/analytics/post_exit_review.py` — `PostExitReviewer` 클래스 신규
  - DB `trades`에서 최근 30일 KR 매도 거래 조회 (asyncpg pool 활용)
  - 종목별 KIS `get_quote()` 호출 (rate limit 0.2s sleep)
  - 매도 후 변동률 계산 + 분류 (놓침 ≥+3%, 회피 ≤-3%, 타당)
  - 전략 × exit_type 매트릭스 집계 (count, missed, avoided, avg_post_exit, avg_pnl_pct)
  - GPT-5.4 (LLMTask.STRATEGY_ANALYSIS, fallback Gemini Pro)로 인과 추론 + 검증 가능 가설 생성
  - JSON 리포트: `~/.cache/ai_trader/journal/post_exit_review_YYYYMMDD.json`
  - Wiki 페이지: `~/.cache/ai_trader/wiki/weekly_post_exit_YYYY-WNN.md` → 다음 weekly rebalance 시 LLM 컨텍스트로 자동 흡수
  - 텔레그램 리포트: Top 5 놓침/회피 + 전략별 평균 + LLM 인사이트
- `src/schedulers/kr_scheduler.py`
  - `run_post_exit_review_scheduler()` 메서드 추가 (토요일 09:00 KST 실행)
  - ISO week 기반 중복 실행 방지 (`last_post_exit_review.json` 영속화)
  - `create_tasks()`에 `kr_post_exit_review` 등록

### 안전 장치
- 표본 < 5건 시 LLM 호출 스킵 (결론 도출 불가)
- 거래정지/상폐 종목 시세 0 시 skip + 로그
- API 실패 시 종목별 retry 후 skip (전체 중단 방지)
- 진화 시스템 1건 변경 원칙 — LLM 출력 강제 가이드라인에 명시

### 검증
- 스모크 테스트: DB 77건 조회, 분류/집계/저장/위키/텔레그램 포맷 모두 정상
- py_compile 통과 (post_exit_review.py, kr_scheduler.py)
- 봇 재시작 후 `kr_post_exit_review` 태스크 정상 등록

## 2026-04-22 — 거래 로그 누락 복구 + 재시작 메타 복원 (P0)

### 배경
대시보드에 당일 KR 매매 내역 7건 중 5건 누락 (67% 유실) — KIS API 체결내역 대조 결과:
- 누락된 매수 2건: S-Oil(010950) 09:30, LG디스플레이(034220) 11:50
- 누락된 매도 3건: HJ중공업(097230) 2차/3차 부분매도 (09:32, 11:20, 11:38, 총 28주)

### 근본 원인 분석
1. **재시작 후 `pos.trade_id` 미복원** — `_restore_position_metadata`가 strategy/entry_time만 복원하고 trade_id는 복원 안 함. 따라서 어제 진입 포지션은 모두 trade_id=None 상태로 등록 → SELL 체결 시 "DB 직접 기록" 폴백 경로로 빠짐.
2. **`TradeStorage.record_entry()` 시그니처 불일치** — kr_scheduler가 `entry_reasons`/`score_breakdown` kwarg를 넘겼지만 Wrapper 시그니처에 없어 TypeError → BUY 저널 기록 전량 실패.
3. **"DB 직접 기록" 부분매도 처리 오류** — `UPDATE trades SET exit_time=... WHERE exit_time IS NULL`이 1차 익절만으로 trade row를 완전 닫음. 이후 2차/3차 매도 시 `WHERE exit_time IS NULL`로 조회 실패 → "오픈 포지션 없음".
4. **`sync_from_kis` DB 쿼리 누락** — `WHERE entry_time::date = today OR (exit_time IS NULL AND entry_time < today)` 조건이 "어제 진입·오늘 부분청산" 케이스(exit_time NOT NULL, exit_qty<entry_qty)를 제외.
5. **`_find_recovery_target` 우선순위 누락** — 부분청산된 과거 trade를 recovery 대상에서 제외.
6. **`bot.engine.strategies` AttributeError** — `theme_chasing` 확산 체크 시 존재하지 않는 속성 접근 (correct: `bot.strategy_manager.strategies`). 청산 체크 루프마다 에러 스택 로깅.

### 수정
- `src/data/storage/trade_storage.py`
  - **`record_entry()` 시그니처 확장**: `entry_reasons`, `score_breakdown` kwarg 추가 + 기본 `market` kwarg도 journal로 forward.
  - **`_find_recovery_target()` 우선순위 5 추가**: 잔여 수량 있는 부분청산 trade도 매칭 (entry_date 제한 없음, 최근 순).
  - **`sync_from_kis()` DB trade_rows 쿼리 확장**: `COALESCE(exit_quantity,0) < entry_quantity AND entry_time >= today-30d` 조건 추가하여 어제 진입·오늘 부분청산 케이스 포함.
- `src/schedulers/kr_scheduler.py`
  - **DB 직접 기록 경로 부분매도 처리**: `remaining_after = _sell_pos_snap.quantity - fill.quantity` 판정으로 전량 청산 시에만 `exit_time` 세팅. 부분매도는 `exit_quantity`/`pnl`만 누적 UPDATE. SELECT 조건도 `OR exit_quantity < entry_quantity`로 완화.
  - **`theme_chasing` strategies 참조 수정**: `bot.engine.strategies` → `bot.strategy_manager.strategies`.
- `scripts/run_trader.py`
  - **KR `_restore_position_metadata()`**: `pos.trade_id` 복원 추가. 쿼리 조건도 `exit_time IS NULL OR exit_quantity < entry_quantity`로 완화하여 부분청산 trade도 매칭.
  - **US `_initialize_us()` 메타 복원**: 동일 패턴 적용 — `trade_id` 복원 + 부분청산 매칭.

### 재발 방지 체크리스트
- [ ] 신규 kwarg 추가 시 Wrapper(TradeStorage)도 반드시 동시 수정
- [ ] 부분매도 지원 필요한 경로는 모두 `WHERE exit_time IS NULL OR exit_qty < entry_qty` 패턴 사용
- [ ] 재시작 복원 로직은 strategy/entry_time/trade_id 3종 세트 복원 (KR/US 공통)
- [ ] 종료 후 KIS API 체결내역 vs trade_events DB 카운트 자동 대조 (TODO: 일일 리포트에 추가)

### 추가 수정 (2차 검증 후, user 피드백)
KIS 앱 체결내역 화면과 비교 결과 **개별 fill 가격이 DB와 불일치**하는 문제 발견.

**원인 7**: `sync_from_kis` 매도 복구가 `sell_fills[-1]`(사실상 가장 오래된 fill) 가격 + `missing_qty` 총합으로 단일 이벤트 기록. 예: HJ중공업 4개 fill(6@28400, 11@29550, 5@31150, 12@30650)에서 첫 6주는 정상 기록됐지만 나머지 28주는 "28주 @ 28,400" 단일 이벤트로 기록 → 가격/PnL 대폭 부정확.

**원인 8**: `_reconcile_pnl`이 `sell_count==1`일 때 trade_events의 price 컬럼까지 KIS 가중평균으로 UPDATE → 개별 매도 체결가가 소실. 예: 6주 @ 28,400 이벤트가 weighted avg 29,970.59로 덮어써짐.

**수정**
- `src/data/storage/trade_storage.py` `sync_from_kis` 매도 복구:
  - KIS 체결을 `ord_tmd` 기준 오름차순 정렬
  - `kis_order_no` 기준 idempotency — 이미 기록된 ODNO 스킵
  - `already_sold` 수량만큼 오래된 fill 순으로 선행 skip (부분 skip 지원)
  - 나머지를 fill별로 개별 `record_exit` 호출 (가격/시간/ODNO 각각 정확)
- `_reconcile_pnl`: trade_events 개별 price UPDATE 제거. trades 집계 row만 보정.

**결과 (HJ중공업 097230 backfill 후)**
- 09:02:41 6주 @ 28,400 pnl=+6,814 (4.17%)
- 09:32:29 11주 @ 29,550 pnl=+25,115 (8.39%)
- 11:20:47 5주 @ 31,150 pnl=+19,399 (14.26%)
- 11:38:53 12주 @ 30,650 pnl=+40,570 (12.43%)
- 합계 34주 net pnl=+91,898원 (기존 오기록 64,233원 대비 +27,665원 상향)

## 2026-04-25 — 종목 발굴/진입 타이밍 P0+P1+P2 일괄 (3인 합동 분석 기반)

### 배경
3인 전문가(strategy-advisor/trade-analyst/market-analyst) 합동 분석 결과:
- 30일 거래에서 09시 진입 -440k (승률 26.7%, 76%가 theme_chasing)
- 12시 진입 +1.08M (승률 69.6%, strategic_swing 위주)
- 60-70점 sepa_trend 91.7% 승률 / 80-90점 31.8% 승률 역설
- 단기/중기 보유(<6h) -2.96M / 장기(>6h) +2.97M 단조성

### 수정 (5건)

**P0-1. 진입 시간대 가드** (`src/core/cross_validator.py`)
- 09:00~09:29: 모든 매수 신호 하드 차단 (core_holding 제외)
- 09:30~10:30: -8점 페널티 (변동성 방향 미확정)
- 12:30~13:00: +5 보너스 (점심 sweet spot)
- 기대: 월 +200~300k

**P0-2. 12시 sweet spot 보너스** (P0-1과 같은 변경에 포함)

**P1-1. SEPA 90+ 추격매수 페널티**
- sepa_trend 90점 이상 진입 시 -10점 페널티
- 근거: 80~90점 구간 -636k vs 60~70점 +937k 데이터 역설

**P1-2. 보유시간 정책 완화** (`config/evolved_overrides.yml`)
- `exit_manager.min_stop_pct` 3.5 → 4.5 상향
- 단기/중기 노이즈 손절 차단

**P2. 외국인 5일 누적 매수 상위 섹터 overlay**
- cross_validator 규칙 5-2 추가: `metadata["foreign_top_sectors"]`에 sector 포함 시 +5점
- (upstream 데이터 wiring은 후속 작업으로, 룰만 dormant 활성)

### 후속 (남은 P2 항목)
- 매크로 캘린더 (FOMC/한은/옵션만기) max_daily_new_buys=1 — 데이터 소스 결정 후
- DART 블록딜 공시 진입 차단 — RSS 파서 확장 필요
- 외국인 섹터 데이터 metadata 주입 (현재 룰은 활성화돼 있으나 입력 데이터 없음)

### 합산 기대 효과
월 +500k ~ +1M 개선 (3인 분석 기반 추정).

## 2026-04-24 — 당일 청산 쿨다운 오탐 제거 (손실청산 + Net Loss 게이트)

### 배경
기존 `daily_exit_cooldown_threshold=3` 규칙은 청산 종류 무관 카운트 → 수익 익절 3건으로도 신규 매수 전면 차단. 오늘(4/24) 실제 증상:
- 09:00/09:18/09:51 청산 3건 (PnL +1.58% 수익 중)
- 10:03~10:34 8건 유효 시그널 차단 (086790, 034020, 009540 등)
- 현금 19% 유휴 상태 기회 상실

4/14 -8.42% 사고 방지라는 원 의도(손실 연쇄 시 복구매수 차단)는 유지하되, 수익 상태 오탐 제거.

### 수정 (src/risk/manager.py + src/schedulers/kr_scheduler.py)
1. **`record_exit(exit_type=...)` 시그니처 확장**
   - `_LOSS_EXIT_TYPES = {"stop_loss", "breakeven"}` 클래스 상수
   - `is_new_exit AND is_loss_exit` 일 때만 `_daily_exit_count` 증가
   - 익절/트레일링/stale은 디버그 로그만, 카운트 제외
2. **`can_open_position` 쿨다운 체크 조건 확장**
   - 기존: `_daily_exit_count >= threshold` → 차단
   - 신규: `_daily_exit_count >= threshold AND daily_pnl_pct < -1%` → 차단
   - 수익 상태(≥-1%)면 쿨다운 도달해도 `매수 허용` 로그 후 통과
3. **호출자 업데이트** (`kr_scheduler.py` 2곳)
   - 정상 fill 경로 + DB 직접 기록 경로 모두 `exit_type=_etype` 전달

### 보존 로직
- `_exited_today` 동일 심볼 재진입 제한(30분 쿨다운)은 그대로
- 분할매도 중복 카운트 방지는 그대로 (심볼별 최초 1회)

## 2026-04-23 (후속 7) — 대시보드 Mobile-First v2 (70% 모바일 트래픽 최적화)

### 배경
모바일 사용 비중 70%, 데스크톱 20%. 기존 대시보드는 데스크톱 중심 설계 + 기본 반응형 땜빵만 적용돼 있어 모바일 UX가 저해됨. 페이지별 리디자인.

### 구현 (P1~P5 일괄)
- **신규 파일**:
  - `src/dashboard/static/css/mobile-v2.css` (300+줄) — 모바일 전용 오버라이드
  - `src/dashboard/static/js/mobile-v2.js` (330+줄) — 동적 UI 구성
- **서버 주입**: `server.py:_serve_page`에서 모든 HTML 응답에 `<link>` + `<script>` 자동 주입 + viewport meta `viewport-fit=cover`

### P1. 하단 Fixed Navigation + 스티키 요약 바
- 모바일에서만 상단 pill 네비 숨김, 하단 고정 5탭 nav (홈/거래/성과/테마/엔진) + safe-area-inset-bottom 대응
- 스티키 요약 바 (홈 전용): 총자산/오늘%/포지션 수 — 스크롤해도 항상 노출
- 44×44px 최소 터치 타겟 + 활성 탭 gradient 하이라이트

### P1-C. 홈 Quick KPI 그리드
- 2×2 카드: 총자산 / 오늘 손익 / 일일 리스크 / 포지션
- 10초마다 `/api/portfolio` + `/api/risk` 자동 갱신
- 기존 `.mc-equity-val`은 모바일 홈에서 숨김 (Quick KPI와 중복)

### P1-D. 포지션 스와이프 카드
- 가로 스크롤 스냅 (scroll-snap-type: x mandatory)
- 각 카드: 종목명 + 손익률 + 수량·전략
- 데스크톱 포지션 테이블은 모바일에선 숨김

### P2. Trades 카드 스택
- 기존 테이블 tbody를 MutationObserver로 감시, 카드 스택으로 재렌더
- 매수/매도 컬러 코딩 (cyan/red), PnL 오른쪽 배치
- 모바일에서 원본 테이블 `:has(#trades-body)` CSS로 숨김

### P3. Performance 탭 분할
- 섹션 헤더 텍스트 자동 감지 (요약/전략별/일별/차트) → 탭 버튼 생성
- 모바일 전용, `.perf-section.mv2-active`만 노출
- 라운드 탭 버튼 + 활성 하이라이트

### P4. 터치 타겟 / 폰트 강화
- 인터랙티브 요소 모두 `min-height: 44px`
- 핵심 라벨 최소 `0.7rem` 보장
- `.hide-scrollbar` 유틸 추가

### P5. Skeleton Loading
- `.mv2-skel` 클래스 — 로드 전 shimmer 애니메이션
- 데이터 바인딩 시 자동 제거

### 데스크톱 무영향
- 모든 규칙 `@media (max-width: 768px)` scoped → 20% 데스크톱 사용자는 기존 UI 그대로 유지

## 2026-04-23 (후속 6) — 시스템 리소스 모니터링 (인프라 다운사이징 검토용)

### 배경
AWS Lightsail $24 플랜 사용 중 — 오버스펙 여부 검토 위해 CPU/RAM/Disk 사용량 히스토리 수집.

### 구성
- `sysstat` 설치·활성화 (이미 설치돼 있었음, retention 7→31일로 확장)
- cron으로 10분 간격 자동 샘플링 (이미 활성)
- 새 API: `src/dashboard/system_api.py`
  - GET `/api/system/resources` — 현재 상태 + 최근 N일 p50/p95/peak + 다운사이징 힌트
  - GET `/api/system/history?metric=cpu|mem&days=N` — 시계열 (최대 500샘플)
- 대시보드 `엔진` 탭에 "시스템 리소스" 섹션 추가 (3카드: 현재/7일통계/다운사이징 힌트)
- 자동 힌트 룰 (보수적):
  - CPU: p95<30% AND peak<70% AND vCPU≥2 → 1 vCPU 감축 검토
  - Memory: p95<50% AND peak<60% → RAM 한 단계 감축 검토
  - Memory: peak>85% → 현 스펙 유지 권장 (OOM 리스크)
  - Disk: 사용률<40% → 더 작은 SSD 검토

### 초기 관측 결과 (지난 7일, 533 샘플)
- CPU: avg 4.8% / p95 11.8% / peak 28.4% — **과다 여유**
- Memory: avg 30.5% / p95 37.1% / peak 41.2% — 여유 충분
- Disk: 13.4% (10.2/76.4GB) — 극심 저사용

### 후속
- 1~2주 추가 관측 → RAM 감축 가능 여부 최종 판단 (현재 4GB → 2GB 시 peak 환산 ~82% 위험)
- Lightsail 플랜 비교: 현재 2vCPU/4GB/80GB vs $14 (1vCPU/2GB/60GB)

## 2026-04-23 (후속 5) — 포지션 교체 로직 + YAML 튜닝 이관

### B. 포지션 만석 자동 교체 (engine.py)
- G3_risk "최대 포지션 수 도달(8/8)" 차단 시 가장 약한 비코어 포지션 자동 매도 시그널 발행
- 선정 기준:
  1. core_holding 제외 (코어 보호)
  2. 수익 중인 포지션 제외 (승자 킬 금지)
  3. pending 제외 (이미 청산 진행 중)
  4. 10분 쿨다운 (같은 포지션 반복 축출 방지)
  5. 진입 점수 낮은 순(1순위) + 손실 큰 순(2순위)
  6. 신규 점수가 기존 점수 대비 최소 +5점 우위 필요
- 매도 시그널만 발행 → 다음 screening cycle에서 새 후보 자연 진입 (TOCTOU 안전)
- 근거: 거래분석 — 포지션 만석 차단 20건 재진입 시 avg +0.95% (기회비용 제한적이지만 자동 교체로 확장 가능)

### C. YAML 튜닝 이관 (config/default.yml + engine.py + cross_validator.py)
- `kr.validator` 섹션 신설 — 9개 튜닝 파라미터 YAML 토글 가능
  - `min_pass_score`, `missing_indicator_penalty_step/cap`, `llm_daily_max`
  - `llm_check_score_min`, `llm_bypass_score`, `llm_reject_size_mult`
  - `replacement_min_score`, `replacement_cooldown_sec`
- `CrossStrategyValidator.__init__` kwargs로 주입
- `RiskManager.__init__`에 `validator_config` kwarg 추가, run_trader.py가 YAML 읽어 전달
- 결과: 진화 시스템이 이 값들을 자가 학습 가능 (`evolved_overrides.yml`로 override 가능)

### 검증 (재시작 후 로그)
- `[KR] 엔진 리스크 매니저 등록 완료 (validator: LLM 범위=85~95, 교체 임계=85)` ← YAML 로드 확인

## 2026-04-23 (후속 4) — PER/PBR 파이프라인 연결 (R8 활성화)

### 수정
- `src/signals/screener/kr_screener.py` `ScreenedStock`에 `per`, `pbr` Optional[float] 필드 추가
- `fetch_batch_valuations()` 결과를 각 ScreenedStock에 보존
- `src/schedulers/kr_scheduler.py` live_screening signal metadata.indicators에 per/pbr 주입

### 결과 (기대)
- R8(적자+고PBR, PER>50 감점) 규칙 활성화
- 지표결손 감점 완전 제거 예상 (ATR + 수급 + PER/PBR 모두 공급)

## 2026-04-23 (후속 3) — 수급 데이터 파이프라인 연결 (R2 활성화)

### 배경
지난 리뷰에서 수급(기관/외국인) 지표 결손률 78.6%로 cross_validator R2(기관+외국인 동시 순매도 차단) 규칙이 사실상 비활성 상태. 이번 작업으로 파이프라인 연결.

### 수정
1. **theme_chasing**: 시그널 metadata.indicators에 `foreign_net_buy`/`inst_net_buy` 주입
   - `_foreign_cache`, `_institution_cache`에서 실시간 값 조회
   - theme_chasing은 원래 수급 데이터를 자체 봤지만 신호 external 전달이 누락됨 → cross_validator가 보지 못함
2. **kr_scheduler live_screening**: 시그널 metadata.indicators에 수급 주입
   - `~/.cache/ai_trader/supply_demand_YYYYMMDD.json` 로드 → per-symbol `foreign_net_buy`/`inst_net_buy` 전달
   - 수급 캐시는 `run_supply_demand_cache()`가 5분 주기로 저장 (78종목)

### 결과 (기대)
- R2 규칙 활성: 기관+외국인 동시 순매도 신호가 정확히 차단
- 지표결손 감점 빈도 추가 감소 (ATR에 이어 수급도 결손 리스트에서 제외)

### 남은 후속
- PER/PBR 파이프라인 (R8 활성화) — ScreenedStock에 필드 추가 필요 (edge-case 영향)

## 2026-04-23 (후속 2) — 지표 결손 근본 해결 + 매직넘버 상수화

### 수정
1. **BaseStrategy ATR 계산 추가** (`src/strategies/base.py`)
   - `_calculate_atr_pct()` 메서드 신설 (True Range 평균 / 현재가 × 100)
   - `_calculate_indicators()`에서 history ≥ 15 시 ATR_14 계산 → `indicators["atr_14"]` + `indicators["atr_pct"]`
   - 결과: 시그널 생성 시 ATR 자동 포함 → R6(추격매수 감지) 규칙 활성

2. **cross_validator 지표 결손 체크에 metadata fallback** (`src/core/cross_validator.py`)
   - 기존: `indicators.get("atr_pct")` 만 확인 → 스크리너가 top-level metadata에 세팅한 ATR 놓침
   - 수정: `indicators.get("atr_pct")` OR `metadata.get("atr_pct")` 양쪽 체크
   - PER/PBR, 수급도 동일 패턴 적용

3. **theme_chasing 매직넘버 config 화** (`src/strategies/kr/theme_chasing.py`)
   - `high_score_threshold: 90.0`, `high_score_size_mult: 0.5` 추가
   - 진화 시스템이 자가 학습으로 조정 가능

4. **cross_validator 매직넘버 상수화** (`src/core/cross_validator.py`)
   - `_MISSING_IND_PENALTY_STEP: 2`, `_MISSING_IND_PENALTY_CAP: 8` 상수

5. **engine.py G4_llm 매직넘버 상수화** (`src/core/engine.py`)
   - `self._LLM_CHECK_MIN = 85`, `self._LLM_BYPASS_AT = 95`, `self._LLM_REJECT_SIZE_MULT = 0.5`

### 남은 후속 과제
- PER/PBR: KIS market_data 프로바이더 pipeline 연결 필요
- 수급(기관/외국인): KR 전용, 별도 프로바이더 연결
- 클래스 상수들을 YAML 토글로 완전 이관 (진화 시스템과 연동 강화)

## 2026-04-23 (후속) — 지표 결손 근본 해결 (ATR 계산 BaseStrategy에 탑재)

### 배경
P0+P1 6건 수정 후 후속: cross_validator에 "지표 결손 시 -2점×개수, 최대 -8점" 감점 로직은 **임시 방편**이었음. 근본 문제는 BaseStrategy._calculate_indicators가 ATR을 계산하지 않아 78.6% 시그널이 R6(추격매수) 규칙을 우회하던 것.

### 수정
- `src/strategies/base.py`:
  - `_calculate_atr_pct()` 메서드 신설 (True Range 평균 / 현재가 × 100)
  - `_calculate_indicators()`에서 history ≥ 15 시 ATR_14 계산 → `indicators["atr_14"]` + `indicators["atr_pct"]`
  - cross_validator가 양쪽 키 모두 참조하므로 호환성 확보
- 결과: 시그널 생성 시 ATR 자동 포함 → R6(추격매수 감지) 규칙 활성 → 지표 결손 감점 빈도 감소 예상

### 관찰 지표
- 재시작 후 "지표결손(ATR,...)" 감점 빈도 감소 여부 (7일 모니터링)
- R6 "추격매수(등락/ATR=X.Xx) -15" 로그 발생률 증가 여부

### 남은 후속 과제
- PER/PBR: KIS market_data 프로바이더에서 제공 중이나 BaseStrategy에 pipeline 미연결
- 수급(기관/외국인): KR 전용, 별도 프로바이더 연결 필요
- 매직넘버 YAML 토글화 (0.5 / 85 / 90 / 95 / -2·-8 등)

## 2026-04-23 — 주문 파이프라인 전면 개선 (P0+P1 6건 일괄)

### 배경
3명 합동 리뷰(strategy-advisor/risk-auditor/trade-analyst) + general-purpose 코드 재리뷰 결과, 매수 시그널 게이트 파이프라인에서 수익성을 저해하는 6개 이슈 발견. 월간 +200k~350k원 수익 방어 목적으로 일괄 조치.

### P0 수정

#### 1. `src/strategies/kr/theme_chasing.py` — 시간대 필터 + 고점수 사이즈 축소
- 09:00~09:30 진입 차단 추가 (기존 14:00+ 차단은 유지)
- score≥90 시 `_pos_mult *= 0.5` 사이즈 50% 축소
- 근거: 거래분석 — 09시/14시 진입 각 2건 0승 전패, 고점수(≥85) avg -0.82% (고점수가 더 손실)

#### 2. `src/core/cross_validator.py` — 지표 결손 보수적 감점
- ATR/PER/PBR/수급(KR) 결손 시 -2점 × 결손 개수, 최대 -8점
- 근거: 지표 결손률 78~88% → R6/R7/R8/R2 사실상 비활성 상태 교정
- 장기 해결(screener 지표 필수 공급)은 후속 작업

#### 3. `src/core/engine.py:can_open_position` — 섹터 TOCTOU 수정
- `_pending_sector_map`의 pending 종목 섹터를 카운트에 포함
- 근거: 동일 섹터 2종목이 동시에 pending 상태일 때 `max_positions_per_sector=2` 우회 가능했음

### P1 수정

#### 4. `src/core/engine.py:_log_sig` — adjusted_score 로깅 버그 수정
- 기존엔 `event.score`를 mutation 후 `_log_sig` 호출 → DB의 `score`와 `adjusted_score` 둘 다 감점 후 값이 기록돼 원본 소실
- `original_score` 인자 추가 + `metadata["original_score"]` 폴백 로직
- G2_cross penalized/blocked 호출 시 원본+조정 모두 전달
- 검증: 재시작 후 DB에서 `score=83.65, adjusted_score=72.65` (-11점) 정확히 분리 기록 확인

#### 5. `src/core/engine.py` — G4_llm 재설계 (차단→축소)
- 변경 전: score≥85 & 비강세장 → LLM 호출, 거부 시 차단
- 변경 후:
  - score≥95: LLM 우회 (강한 모멘텀은 검증 건너뜀)
  - 85≤score<95: LLM 호출, 거부 시 position_multiplier × 0.5로 완화 (차단 X)
- 근거: trade-analyst — LLM 차단 40건이 재진입 시 avg +5.72% (차단이 기회 손실)
- 방어: SK하이닉스·하나금융 등 93~99점 강한 종목을 LLM이 잘못 차단하던 패턴 제거

#### 6. `src/core/cross_validator.py` — LLM 일일 한도 소진 로그 승격
- debug → warning 로그 승격 (기존엔 조용히 통과되어 보호 상실 인지 지연)

### 코드 리뷰 보강 (general-purpose agent)

- **metadata None 방어**: `event.signal.metadata is None` 시에도 dict 초기화 후 축소 적용 (치명 P1)
- 하드코딩 매직넘버(0.5/85/90/95/결손 2·8)는 후속 YAML 토글 대상으로 기록

### 관찰 지표 (1주일)
- G2 감점 통과율 변화 (결손 -8 전/후)
- G4 "soft-reject 축소" 트리거 후 승률 (기존 차단 후 재진입 +5.72% 대비)
- theme_chasing score≥90 진입의 승률/평균손익 (고점수 축소가 수익 개선 기여?)

### 수정 목록
- `src/strategies/kr/theme_chasing.py` — 시간대 필터 + 고점수 사이즈 축소
- `src/core/cross_validator.py` — 지표 결손 감점 + LLM 한도 로그 승격
- `src/core/engine.py` — _log_sig original_score, 섹터 TOCTOU, G4_llm 재설계

## 2026-04-22 (후속 2) — US 엔진 및 대시보드 UI 당분간 정지

### 배경
사용자 요청: "미국 엔진 당분간 기능 정지, 대시보드 US 관련 전부 숨김. 미국 투자 전략과 매수매도도 전부 정지."

### 수정
- systemd 유닛 `qwq-ai-trader.service`: `--market both` → `--market kr`
  - US 엔진/전략/브로커/WS/스크리너 전부 미초기화
  - US 주문/체결 경로 자동 비활성
- `src/dashboard/server.py`:
  - `self.us_engine is None` 시 모든 서빙 HTML 응답에 `</head>` 앞에 CSS/JS snippet 주입
  - US 관련 DOM 요소 전역 숨김 (IDs: `us-market-card`, `us-positions-full`, `us-trades-section`, `us-themes-section`, `us-performance-section`, `us-*-body`, `.mf-btn[data-val="us"/"all"]`, `.nav-pill[data-page="us"]`, `[data-market="us"]`, `.card:has(#cfg-us-market)` 등)
  - markets-grid를 1열로 전환하여 KR 카드가 전폭 확장
  - `window.US_ENABLED=false` 설정 + `loadUSData` noop 덮어쓰기 + `localStorage.market_filter=us|all` → `kr` 강제

### 되돌리기
- systemd 유닛 `--market kr` → `--market both`, `daemon-reload` + restart
- 서버 코드 변경 없음 (`us_engine`이 주입되면 자동 감지하여 snippet 미주입)

### 유의
- 기존 US 포지션 8건은 **수동 관리 필요** (봇이 자동 청산/트레일링 하지 않음)
- US 오버나이트 시세는 여전히 `kr_theme_detector`에서 KR 테마 점수 보정용으로 사용 (KR 측 분석 입력)

## 2026-04-22 (후속) — KIS WebSocket 즉시 끊김 서킷브레이커 수정

### 배경
오늘 09:00~14:10 (KR 정규장 거의 전부) 동안 WS가 5초 간격으로 연결→즉시 close_code=1006→재연결을 **3,685회 반복**. MEMORY에는 "approval_key 1개 제약 — KR↔US 시간 분리"로 mitigation 기록돼 있으나 당일 US WS는 꺼져 있었고 재접속 전에 서킷브레이커(3회 연속 즉시 끊김 → approval_key 강제 재발급)가 **한 번도 동작하지 않음**.

### 근본 원인
`_message_count == _msg_before`로 "즉시 끊김"을 판정하는데, KIS 서버가 연결을 버리기 전에 구독 ack/에러 응답(TEXT message) 1건이라도 보내면 `_message_count` 증가 → 카운터 reset → 서킷브레이커 영영 미동작. 실제 시세 데이터는 0건이지만 control 메시지 때문에 탐지 실패.

### 수정
- `src/data/feeds/kis_websocket.py` run 루프:
  - 즉시 끊김 판정을 `_price_data_count`(실제 시세 데이터)로 변경. 구독 ack는 반영 안 됨.
  - 연결 시작 시간 기록 → `duration < 10s AND 시세 0건`을 "즉시 끊김"으로 판정.
  - 서킷브레이커 발동 시 30초 sleep 추가 (KIS rate limit 회피).
  - 로그에 `duration=Xs, 시세수신=N건` 추가하여 진단 용이.

### 효과
오늘 같은 loop 발생 시 최대 15초 내 서킷브레이커 동작 → approval_key 강제 재발급 → 30초 대기 후 재연결. 추가 재발 방지.

## 2026-04-21 — 진입 근거 표준화 + theme_chasing 확산 검증 (P0 #1+#2)

### 배경
오늘 거래 복기(N=2) + strategy-advisor 검증 결과:
- SK하이닉스 거래의 entry_reason이 "buy_signal" placeholder로만 기록됨 → 사후 복기/진화 학습 입력 데이터 무력화
- LLM 복기: "theme_chasing은 '올랐다'보다 '계속 확산될 근거가 있다'가 핵심" — 진입 후 확산 검증 부재
- 단일 일자 N=2는 통계적 결정 불가 → 데이터 인프라 보강을 모든 파라미터 튜닝의 전제로 결정

### 수정 #1 — Signal 진입 근거 표준화 (shadow 모드)
- `src/core/types.py` Signal 데이터클래스:
  - `reasons: List[str]` (구조화 진입 근거, 최소 2개 권장) 필드 추가
  - `score_breakdown: Dict[str, float]` (전략별 핵심 메트릭) 필드 추가
  - `context_snapshot: Dict[str, Any]` (시장 체제, 섹터 강도 등) 필드 추가
  - `effective_reasons()` 헬퍼: reasons → reason 폴백 로직
- `src/core/engine.py` RiskManager.on_signal:
  - BUY 시그널 placeholder 검증 (shadow 모드 — 경고만, 1주일 후 hard-reject 전환)
  - placeholder terms: `{"buy_signal", "auto_buy", "signal", ""}`
  - 미충족 시 `metadata.flags.append("weak_reason")` + WARNING 로깅
- `src/core/engine.py` `_pending_signal_cache` 확장: reasons/score_breakdown/context_snapshot 보존
- `src/core/evolution/trade_journal.py` TradeRecord:
  - `entry_reasons: List[str]`, `score_breakdown: Dict[str, float]` 필드 추가
  - `record_entry()` 신규 인자 + placeholder 검증 (shadow 모드)
  - reason 문자열 → reasons 리스트 자동 폴백 (쉼표/세미콜론 분리)
- `src/schedulers/kr_scheduler.py` run_fill_check:
  - 캐시 reasons/score_breakdown/context_snapshot 추출 → record_entry 전달
  - context_snapshot은 market_context에 병합

### 수정 #2 — theme_chasing 진입 후 확산 검증 (shadow 모드)
- `src/strategies/kr/theme_chasing.py`:
  - generate_signal에서 reasons/score_breakdown/context_snapshot 채우기 시범 적용
  - `check_post_entry_diffusion()` 신규 메서드:
    - 진입 +30~60분 윈도우만 검증 (1회성)
    - (a) 동테마 동반상승 종목 ≥ min_theme_breadth 유지
    - (b) 진입가 대비 -1.5% 미만 보유 중
    - 두 조건 모두 미충족 시 WARNING 로깅 (자동 청산 X)
- `src/schedulers/kr_scheduler.py` _check_exit_signal:
  - position.strategy == "theme_chasing" 일 때 check_post_entry_diffusion 호출
  - REST 피드 주기(20초)마다 평가 → 진입 +30~60분에만 1회 동작

### 적용 범위
- theme_chasing만 새 reasons 필드 활용 (예시)
- 나머지 4개 KR 전략(momentum, sepa_trend, rsi2_reversal, gap_and_go)은 기존 reason: str 사용
  → effective_reasons() 폴백으로 backward compat
- 점진 적용 권장 (strategy-advisor): 1주일 shadow 데이터 누적 후 다른 전략도 reasons 표준화

### 보류된 항목 (4건)
- `docs/strategies/pending-decisions.md` 등록
- 트리거 조건: 전략별 ≥10건 + 5영업일 / Evolver 자동 평가 / 일평균 ±2% 5일

### 검증
- `python3 -m py_compile src/core/types.py src/core/engine.py src/core/evolution/trade_journal.py src/schedulers/kr_scheduler.py src/strategies/kr/theme_chasing.py` → ALL OK
- 백워드 호환: 기존 Signal(reason="...") 패턴 그대로 작동
- placeholder 차단 비활성 (shadow 모드)이라 정상 매매 흐름 영향 없음

---

## 2026-04-21 — kr_stock_master FDR 폴백 추가 + US WS 라이프사이클 개선

### 사고 로그
- 04-21 09:30 KR 장 개시 후 매수 0건 (스크리닝 후보 0개)
- WebSocket close_code=1006 무한 재연결 루프 (KR ↔ US WS approval_key 충돌)
- DB 직접 조회: kospi500_yn='Y' 1개, KOSDAQ 시총 1,000억 이상 0개 — `kr_stock_master` 손상
- → 모든 우량주가 "비우량/소형주"로 필터링되어 매수 차단

### 근본 원인
1. **stock_master 손상**: 04-20 18:00 일일 갱신 시 pykrx가 KRX_ID/KRX_PW 환경변수 미설정으로 시가총액 빈값 반환 → DB가 0으로 덮어써짐
2. **WS approval_key 충돌**: US WS가 after_hours 세션에 계속 연결되어 KR 장 개시 시 단일 approval_key를 두고 충돌 → 매 5초 close_code=1006

### 수정
- `src/data/storage/stock_master.py` `_sync_load_index_members`:
  - pykrx 시총 100건 미만 시 FDR(`KRX-MARCAP`) 자동 폴백 추가
  - KOSPI500/KOSDAQ150도 FDR 시총 상위로 폴백
  - KRX 인증 환경변수 의존성 제거
- `src/schedulers/us_scheduler.py` `ws_market_loop`:
  - KR 정규장 시간(KST 08:50~15:30) 진입 시 US WS 강제 종료 (포지션 유무 무관)
  - approval_key 충돌 사전 차단

### 즉시 조치 (사고 대응)
- FDR로 `kr_stock_master` 임시 재구축: KOSPI500 501개, KOSDAQ150 150개, market_cap>0 2,782개 복원
- 봇 재시작으로 WS 데드락 해소
- 10:35 매수 흐름 정상 복원 (SK하이닉스 첫 체결)

### 검증
- `python3 -m py_compile src/data/storage/stock_master.py src/schedulers/us_scheduler.py` → OK
- DB 복구 후 다음 스크리닝 사이클: 통합 후보 38개 정상 통과
- 자동 매수 1건 체결 (000660 SK하이닉스)

---

## 2026-04-20 — RiskManager._pending_sector_map 초기화 누락 버그 수정

### 사고 로그
`08:00:16 | ERROR | src.core.engine:on_order:1583 | [리스크] 주문 제출 오류: 017670 — 'RiskManager' object has no attribute '_pending_sector_map'`

### 근본 원인
- `_pending_sector_map`은 UnifiedEngine.__init__ (line 181)에만 초기화되어 있음
- 하지만 RiskManager의 `clear_pending()` (line 1552), `_on_order_failure` (line 1475, 1492)에서 참조
- 주문 제출 예외 시 `clear_pending()` 호출 경로에서 AttributeError 발생 → 오전 8:00 장 개시 시 주문 2건 실패

### 수정
- `src/core/engine.py` RiskManager.__init__ (line ~1031 부근): `self._pending_sector_map: Dict[str, str] = {}` 추가

### 검증
- `python3 -m py_compile src/core/engine.py` → OK
- 재시작 후 로그에 AttributeError 재현 없음

---

## 2026-04-20 — KR 보유 포지션 UI 개선 (심볼코드 숨김)

### 변경
- `src/dashboard/static/js/dashboard.js` (line 185): KR 포지션 행에서 종목코드(예: 071050) 숨김 — 종목명 + 전략 뱃지만 표시
- 국내 종목은 한글 종목명이 직관적이므로 6자리 코드 생략이 가독성에 유리
- US 포지션은 ticker(AAPL 등)가 primary 식별자이므로 유지

---

## 2026-04-20 — 코어홀딩 is_core 플래그 정합성 버그 수정 (SK텔레콤/KT/삼성생명 사고)

### 사고 요약
재시작 후 코어 3종목(017670 SK텔레콤, 030200 KT, 032830 삼성생명)이 ExitManager에서 is_core=False로 잘못 등록 → WS 첫 체결가 수신 시 일반 분할 익절 규칙 적용 → 연쇄 매도 발생.

**실현 내역**:
- 017670: 29주 전량 → +553,424원 (1차+2차+3차 연속 트리거)
- 030200: 7주 (09:00 1차) + 30주 KIS 계좌 잔존 의심 (재시작 후 portfolio 누락)
- 032830: 2주 (09:34 1차) + 8주 (MA5 복합트레일링 연쇄 전량) → +266,322원

### 근본 원인
1. **run_trader.py 초기화 순서 버그** (주요): 
   - Step 10 `exit_manager.register_position` 호출 시점에 `pos.strategy=None`
   - Step 11에서야 DB 연결 + `_restore_position_metadata` 실행
   - 결과: `is_core = (pos.strategy == "core_holding")` 체크가 False로 평가되어 일반 포지션으로 등록
2. **trade_storage 설계 부작용**: 1차 익절만으로도 `trades.exit_time`이 기록되어 잔여 수량 있는데도 "closed"로 분류 → `WHERE exit_time IS NULL` 쿼리에서 누락 → `_restore_position_metadata` 도 strategy 복원 실패
3. **register_position 조기 리턴**: 동일 심볼 재등록 시 early return → 후속 portfolio sync에서 올바른 is_core=True가 와도 반영 못함

### 수정 파일
- `scripts/run_trader.py` (line 601~624): 
  - 신규 Step 10-0 추가: ExitManager register_position **이전**에 DB 연결 + `_restore_position_metadata` 실행
  - Step 11의 DB 재-연결 로직은 fallback으로 단순화
- `src/strategies/exit_manager.py` (line 399~): 
  - 재등록 시 `is_core=True`가 오면 기존 False 상태 승격 + 관련 파라미터(SL/TS/ratio) 동기 복사 + `_persist_states()` 즉시 저장
  - 대시보드(pos.strategy)와 ExitManager(is_core) 두 진실 불일치 방지

### 사용자 결정 사항
- 현재 보유 중 코어 분류 포지션 모두 일반 포지션으로 재분류 (원복 없이 초기화)
- 기존 `core_holding` 매수 로직이 빈 슬롯(3개)을 다시 채우도록 허용

### 검증
- `python3 -m py_compile` scripts/run_trader.py, src/strategies/exit_manager.py → OK
- 재시작 로그 확인:
  - `[KR] DB 선-연결 + 포지션 전략 복원 완료 (ExitManager 등록 전)` (Step 10-0 작동)
  - `[KR] 포지션 전략 복원 (DB): 3개` 먼저 출력
  - `[KR] 기존 포지션 8개 ExitManager 등록 완료 (코어: 0개)` — 사용자 의도대로 코어 0 인식

### 추가 조사 필요
- `030200 KT` 누락 30주 재동기화 (KIS 실계좌 확인 필요 — HTS 수동 체크)
- trade_storage의 partial-sell exit_time 덮어쓰기 로직 개선 검토 (별건)

---

## 2026-04-19 — 당일 청산 누적 D+1 쿨다운 규칙 추가

### 배경
4/14 -8.42% 사고 — 단일일에 다수 청산 + 다수 신규 매수가 동시 발생해 SK하이닉스 저점 청산 후 +16% 반등을 놓침.
"청산 당일은 현금 유지, 다음 거래일에 신규 진입" 규칙(D+1 분리)을 도입해 저점 청산 직후 같은 자금으로 급하게 새 종목에 들어가는 패턴을 차단.

### 변경 파일
- `src/risk/manager.py`
  - `_daily_exit_count: int = 0`, `_daily_exit_count_date: Optional[date]`, `_last_exit_cooldown_log: Dict[str, datetime]` 필드 추가
  - `record_exit()` — 카운터 +1 + 날짜 롤오버 자동 리셋 + `[리스크] 당일 청산 누적: n/threshold` 로그
  - `can_open_position()` — 섹터 제한 뒤(8단계)에 `_daily_exit_count >= threshold` 차단 로직 추가 (기존 차단이 우선)
  - `reset_daily_stats()` — 날짜 변경 시 카운터 리셋 경로 보강
- `src/core/types.py` — `RiskConfig.daily_exit_cooldown_threshold: int = 3` (0이면 비활성 안전장치)
- `docs/risk/risk-and-exit.md` — "당일 청산 누적 쿨다운 (D+1 분리)" 섹션 신규

### 구현 포인트
- **호출점 재사용**: `record_exit()`는 이미 `kr_scheduler.py` fill_check SELL 체결 두 경로(1420, 1542 라인)에서 호출 중이라 신규 삽입 없음 — 리스크 최소
- **시그니처 호환성 유지**: `can_open_position()` 파라미터/반환값 변경 없음
- **스팸 방지**: 심볼별 60초 로그 쿨다운 (동기화 차단과 동일 패턴)
- **evolved_overrides 튜닝 가능**: YAML에서 `risk.daily_exit_cooldown_threshold` 조정 가능

### 검증
- `python3 -m py_compile` src/risk/manager.py, src/core/types.py → OK
- 단위 시나리오:
  - 3건 청산 후 4번째 매수 → `(False, "당일 청산 3건 누적, 다음 거래일 재개")` 차단 확인
  - threshold=0 → 4건 청산해도 차단 없음 확인
  - 날짜 롤오버 → `_daily_exit_count` 0으로 리셋 + 매수 허용 확인
- 기존 차단 로직(동기화/일일손실/포지션수)이 모두 신규 규칙보다 앞에 위치 → 회귀 없음

### 봇 재시작
- **미반영** — 사용자 일괄 배포 예정

---

## 2026-04-19 — ExitManager ATR 연동 트레일링 스탑 (매크로 노이즈 방어)

### 배경
SK하이닉스 4/13 일시 저점에서 고정 3% 트레일링에 조기 청산 → 4/14~ +16% 반등 누락.
고정 트레일링이 고변동 종목의 매크로 노이즈에 과민하게 반응하는 문제를 해결.

### 변경 파일
- `src/strategies/exit_manager.py` — ATR-linked 트레일링 계산 + effective_trailing_stop_pct 상태 저장
- `src/schedulers/kr_scheduler.py` — 체결/리트라이/sync 3개 register_position 호출에 `atr_pct_hint` 전달
- `docs/risk/risk-and-exit.md` — "ATR 연동 트레일링 (ATR-linked trailing)" 섹션 신규

### 구현 상세
- **ExitConfig 신규 필드**:
  - `enable_atr_linked_trailing: bool = True`
  - `atr_link_multiplier: float = 1.2`
  - `atr_link_cap_pct: float = 6.0`
- **PositionExitState 신규 필드**: `effective_trailing_stop_pct: Optional[float]`
- **공식**: `effective_ts = min( max(config_ts, ATR_pct × 1.2), 6.0 )`
  - 하한: REGIME/전략별 `trailing_stop_pct` 존중
  - 상한: 6.0% (손실 확대 방지)
- **register_position 신규 파라미터**: `atr_pct_hint: Optional[float] = None`
  - price_history 계산 실패/코어홀딩 케이스 대비 외부 hint 수용
  - hint 없으면 기존 방식 fallback (effective_trailing_stop_pct=None)
- **update_price 트레일링 블록**: breakeven 활성/비활성 양쪽 모두 `effective_trailing_stop_pct` 우선 사용, 로그에 "ATR-linked trailing" 표시
- **호출 경로 3곳 (kr_scheduler)**:
  - fill 체결 (1569) — `_pending_signal_cache[symbol].metadata.atr_pct` pop 없이 조회
  - retry (1744) — 동일 캐시에서 hint 추출
  - portfolio sync (542) — `_ep.get("atr_pct")` 시 전달 (현재 dict에 키 없으면 None, 확장 여지)

### 검증
- `python3 -m py_compile` src/strategies/exit_manager.py, src/schedulers/kr_scheduler.py → OK
- 단위 시나리오 6개 모두 통과:
  - ATR=5% → 6.0% (상한 도달)
  - ATR=2% → 3.0% (config 하한 유지, 기존 방식)
  - ATR=None → None (fallback)
  - ATR=10% → 6.0% (상한 clamp)
  - strategy_ts=4.0, ATR=2% → 4.0% (전략 하한 존중)
  - is_core=True → None (코어홀딩 제외)
- 봇 재시작은 후속 작업(현재 세션 커밋 단계로 보고)

### 기대 효과
- 고변동 종목(ATR 4%+)은 트레일링 자동 확대 → 일시 저점 노이즈 흡수
- 저변동 종목(ATR 2% 이하)은 기존 3%/전략별 값 유지 → 보수적 수익 보호 유지
- 상한 6%로 비정상 고ATR 종목에서 손실 확대 방지

## 2026-04-19 — 시장 체제 VIX 보조지표 (경량)

### 배경
4/8 이란 휴전 랠리(KOSPI +6.87%)에서 MA20 후행 판단으로 bear 유지 → 4월 α -15.51%p 미스매치.
VIX 급변동 지표를 보조로 도입하여 체제 전환 타이밍을 개선.

### 변경 파일
- `src/core/market_regime.py` — VIX 조회/캐시/조정 로직 추가 (신규 파일 없음)
- `docs/strategies/kr-strategies.md` — "시장 체제 판단 보조지표 (VIX 경량 패널)" 섹션 추가

### 구현 상세
- **신규 상수**: `_VIX_CACHE_PATH`, `_VIX_CACHE_TTL_SEC=21600`, `_VIX_FEAR_THRESHOLD=30.0`, `_VIX_COMPLACENCY_THRESHOLD=15.0`
- **신규 메서드**:
  - `_load_vix_cache_or_refresh()` — JSON 캐시 읽기, 만료 시 백그라운드 fetch 예약
  - `_fetch_vix()` (async) — `asyncio.to_thread`로 yfinance 동기 호출 래핑 + 캐시 저장
  - `_fetch_vix_sync()` (static) — `yf.Ticker("^VIX").history(period="2d")`
  - `_classify_vix()` — fear/complacency/normal 라벨링
  - `_apply_vix_adjustment()` — bull → sideways 강등 (Fear 시)
- **`update_regime()` 동작 변경**:
  - 진입 직후 `_load_vix_cache_or_refresh()` 호출
  - `confirm_delay_sec` 변수로 bull 확인 지연 조건부 단축 (complacency 시 1800→600초)
  - bear 전환 지연은 안전 우선으로 기존 1800초 유지
  - `_regime_data`에 `vix`, `vix_state` 필드 추가
- **실패 안전성**: 네트워크/yfinance 예외는 `logger.debug`만 기록, 기존 MA20 로직 그대로 fallback

### 검증
- `python3 -m py_compile src/core/market_regime.py` → OK
- yfinance 실제 VIX 조회 성공 (17.48 @ 2026-04-17)
- Fear 시뮬(VIX=35, bull) → sideways 강등 확인
- Complacency 시뮬(VIX=12) → 10분 후 bull 전환 확인
- 캐시 파일 `~/.cache/ai_trader/vix_cache.json` 자동 생성 확인

### 제약
- `REGIME_PARAMS` 테이블 자체는 미변경 (별도 Phase)
- 첫 봇 기동 시 캐시 부재 → 첫 호출은 VIX 미반영, 두 번째 호출부터 적용

## 2026-04-19 — KIS 동기화 복구 중 신규 매수 차단 강화 (trading_lock)

### 배경
- 과거 대형 손실 10건 중 **7건**이 동일 패턴: KIS API 일시 응답 지연 → 포트폴리오 동기화 복구 과정에서 비정상 상태로 신규 진입
- 대표 사례: 03-27 DB손해보험 -14%, SK하이닉스 -11.89%

### 변경
- **`src/risk/manager.py`**
  - 기존 `_sync_healthy` 차단 로직 활용 + 타임아웃 안전장치 추가
  - 신규 필드: `_sync_unhealthy_since` (차단 시작 시각), `_sync_timeout_minutes=10`, `_last_sync_block_log` (심볼별 로그 쿨다운)
  - `can_open_position()` 1.5단계: 차단 시 `"[리스크] 동기화 복구 중 신규 매수 차단 ({symbol})"` 로그 + 심볼별 60초 쿨다운
  - 10분 초과 차단 유지 시 **CRITICAL 로그 + 강제 해제** (운영 영구 블로킹 방지)
  - `set_sync_status()`: 복구 시 타임스탬프 초기화 + 지속 분 로깅
- **`docs/risk/risk-and-exit.md`**: trading_lock 섹션 상세화

### 영향 범위
- KR 전용 (US 스케줄러는 `set_sync_status` 미호출 — 영향 없음)
- 호출 경로: `kr_scheduler._sync_portfolio()` → `risk_manager.set_sync_status()` → `engine.on_signal → _risk_validator.can_open_position` 게이트
- 기존 차단 규칙 변경 없음, 로그 명확화 + 타임아웃 안전장치만 추가
- 수정 파일: `src/risk/manager.py`, `docs/risk/risk-and-exit.md`, `CHANGELOG.md`

## 2026-04-18 — 대시보드 + 모바일앱 UI/UX 전면 개선 (Phase A~F)

### Phase A: 웹 P0 5건 (트레이더 의사결정 즉시 향상)
- **P0-1 + Impact1**: 포지션 테이블 "청산단계" 컬럼을 projection 위젯으로 확장
  - `index.html`: `.stage-proj` / `.stage-proj-bar` / `.stage-proj-lbl` 스타일 추가
  - `dashboard.js:renderStageProjection()` 신규 — SL~nextTP 구간 미니바 + "SL +X%p / TP1 -X%p" 라벨
  - KR/US 포지션 테이블 양쪽 적용
- **P0-2**: 일일 손실 한도 게이지바 — 숫자 표시에 색상 게이지 추가
  - `.risk-gauge-track/fill` + `.gauge-green/amber/red` 스타일
  - JS: >90% 빨강, >60% 주황, 그 외 초록. aria-valuenow 라이브 업데이트
- **P0-3**: WS 구독 라벨 "0" → "N종목" 명확화 + 장중 0일 때 경고색
- **P0-4**: pnl fallback NaN 가드 — `_rawPnl` isFinite 체크 + console.warn
- **P0-5**: 전략 특수 뱃지 확장 — 코어/테마/갭/RSI2 각각 `.sb-core/sb-theme/sb-gap/sb-rsi2` 추가

### Phase B: 웹 P1 (효율성)
- **P1-1**: 정렬 활성 컬럼 시각 피드백 — `.sortable-th.asc/desc` 배경색 + 하단 inset 박스 섀도
- **P1-3**: 성과 페이지 탭 전환 로딩 UI — `_showPerfLoading()` 상단 shimmer 오버레이

### Phase C: 웹 P2 디자인 시스템 & 접근성
- `dashboard.css` **31 → 120줄** 확장
  - 디자인 토큰: `--fs-xs~2xl`, `--sp-1~5`, `--t-fast/med/slow`
  - 1024/768/640/380 반응형 4단계
  - `:focus-visible` 키보드 네비 outline
  - `@media (prefers-reduced-motion)` 감속 모드
  - `.sr-only` 스크린리더 전용 클래스
- `index.html` 게이지에 `role="progressbar" aria-label` 적용

### Phase D: 보안 XSS 감사
- `common.js:esc()` 강화 — &/</>/"/'//  모두 escape (속성 폭주 방지)
- `common.js:safeUrl()` 신규 — javascript:/data:/vbscript: 스킴 차단
- `themes.js` 뉴스 URL에 `safeUrl()` + `rel="noopener noreferrer"` 강화
- `dashboard.js` 신호 이벤트 렌더링 — ev.name/symbol/strategy/block_reason 전건 esc() 적용

### Phase E: Impact 기능 2·3
- **LLM Signal Rationale**: 신호로그 차단 사유 → tooltip 확장 + 게이트 번호 title
- **Regime Exit Timeline**: KR 마켓 카드에 "체제별 청산 규칙" 토글 테이블
  - bull/neutral/sideways/bear 4개 체제 × SL/TS/TP1~3 한눈에
  - 현재 체제 행 자동 하이라이트 (regime 변경 시 동기화)
  - "bear 전환 시 RSI2/momentum 전면 차단" 명시
  - 키보드 접근성(Enter/Space 토글)

### Phase F: 모바일앱 동등 개선 (`/home/user/projects/ai-trader-mobile`)
- `app/(tabs)/index.tsx`:
  - `RiskGauge`: 임계값을 웹과 동일 60/90% 로 통일 + 손실 텍스트 색상 단계
  - `STRATEGY_LABELS`: rsi2_reversal/strategic_swing/core_holding 추가
  - `STRATEGY_BADGE`: 코어/테마/갭/RSI2 특수 배지 4종
  - `getStageProjection()`: 웹 `renderStageProjection`과 동일 로직
  - `PositionCard`: 전략 배지 + 청산 projection 미니바 + SL/TP 거리 표시
  - `accessibilityRole="progressbar"` 추가
- `EXIT_STATE_COLORS`에 `first/second/third` 상태 추가 (웹 동등)

### 검증
- `python3 -m py_compile` 전체 OK (엔진 변경 없음 — 대시보드 정적 자산만)
- `systemctl restart qwq-ai-trader` → active, 에러 없음
- 모바일 `tsc --noEmit` — 기존 demo-data.ts 타입 오류만, 금번 수정 관련 오류 0건

---

## 2026-04-18 — 3인 합동 전체 검증(코드/전략/데이터/종목선정) P0~P2 18건 일괄 수정

7개 전문 에이전트(engine-monitor, risk-auditor, trade-analyst, market-analyst, strategy-advisor, param-optimizer, Explore) 병렬 리뷰 + 교차 검증 후 일괄 수정.

### P0 — 치명적 (5건)
- **P0-1**: `src/core/cross_validator.py:125` — `_bear_block` 튜플에 `rsi2_reversal`, `momentum_breakout` 추가. Connors 원전 RSI(2) 규칙(지수 약세 시 역추세 진입 금지) 준수. 2020-03/2022-09 폭락 시 칼떨어지는 칼 진입 무방비였음.
- **P0-2**: `config/evolved_overrides.yml` — 3회 중복 리밸런싱(2026-04-18 02:00~02:06)으로 rsi2 15→40%, sepa 35→10%까지 편향된 것을 rsi2=25%, sepa=25%로 롤백. 근거가 표본 1건(4/17 +4.75%)뿐이었음.
- **P0-3**: `src/schedulers/kr_scheduler.py:3744` — `last_rebalance_week`를 `~/.cache/ai_trader/last_rebalance.json`에 영속화. 재시작 시 같은 주 중복 실행 방지 가드.
- **P0-4**: `config/default.yml:62` — `strategy_allocation`에 `strategic_swing: 0.0` 키 추가. `engine.G5_budget` 게이트 통과에 필요한 키가 default에 없어서 evolved 머지 실패 시 신호 전량 차단 위험.
- **P0-5**: `src/signals/screener/swing_screener.py:78` — RSI2/SEPA 후보 중복 제거(dedupe). 동일 종목이 양쪽 통과 시 score 높은 전략만 유지. 중복 시 단일 종목에 50%+ 집중 노출 위험.

### P1 — 중요 (8건)
- **P1-1**: `src/risk/manager.py:452` — 일일 손실 % 분모를 `total_equity`에서 `initial_capital`로 통일. 대시보드 표시값과 차단 기준 불일치로 "표시값 -4.9%인데 이미 차단" 혼선 제거.
- **P1-2**: `src/risk/manager.py:686` — `reset_daily_stats()`에 `self._consecutive_losses = 0` 추가. 전일 4연패 상태가 익일 포지션 사이징에 잔존하는 문제 해결.
- **P1-3**: `src/core/cross_validator.py:235-243` — docstring "5회" → "10회"로 실제 값 정정 + fail-open 정책 의도 주석 추가.
- **P1-4**: `src/signals/sentiment/kr_theme_detector.py:95-105` — 테마 매핑 오류 정리. 034730(SK 지주)이 건설테마 잘못 매핑 → GS건설(006360) 교체. 에스원(012750) 방산 오탐 → 한화시스템(272210). 게임주를 인터넷/플랫폼 테마에서 분리. "인터넷/플랫폼/건설/자동차" THEME_KEYWORDS 추가.
- **P1-5**: `src/strategies/base.py:363` — 52주 고가 계산을 명시적 250영업일 슬라이스로 변경. 기존 `history` 전체 max 방식은 history 길이가 200일이면 "200일 신고가"로 오작동, SEPA Stage 2 판정 오차.
- **P1-6**: `src/signals/screener/us_screener.py:253` — 섹터 ETF 모멘텀 계산만 하고 점수 미반영이던 것을 종목 score에 ±10 보너스 적용. bear 국면에서 XLP/XLV 방어 섹터 가산, XLY/XLK 약세 감점.
- **P1-7**: `config/default.yml:355` — `earnings_drift.enabled: false`. EPS surprise / 매출 성장률 API 미연동 상태에서 갭+거래량 프록시만으로 운용하면 sell-the-news 위험 무방비.
- **P1-8**: `src/data/storage/trade_storage.py:137` — writer 큐 shutdown timeout을 큐 크기 기반 동적 산정(10~60초)으로 변경. 대량 청산 시 데이터 손실 방지.

### P2 — 개선 (4건)
- **P2-1**: `config/evolved_overrides.yml` — `theme_chasing.min_score` 57→65 롤백. low_frequency 룰 자동 하향이 `before_win_rate=0.0` 기록 버그로 평가 불가 상태였음.
- **P2-2**: `src/data/providers/kis_market_data.py:30-58` — 캐시 maxsize=2000 + 타임스탬프 기반 간이 LRU 추가. 메모리 무한 증가 방지.
- **P2-3**: `src/utils/config.py:109-110` — fallback 수수료를 FeeCalculator(FeeConfig) 단일 소스와 일치(0.000140527 / 0.002130527). 설정 파싱 실패 시 수수료 이중 기준 방지.
- **P2-4**: `src/core/cross_validator.py:98-108,177-184` — 규칙1(RSI>70)과 규칙7(MA200 하방) 감점을 -10 → -5로 축소. 스크리너와 이중 감점 폭을 -20 → -15로 완화. 규칙1은 bull 체제 시 감점 생략.

### 검증
- `python3 -m py_compile` 전체 OK
- `systemctl restart qwq-ai-trader` → active, 31개 태스크 기동, 에러 없음
- US 시장 체제 neutral → bull 갱신, 테마 탐지 뉴스 76건 수집, 업종지수 조회 38개 정상

---

## 2026-04-15 — 리밸런싱 DB 기반 전환 + JSON flush 즉시 저장

### 수정 1: 리밸런싱 DB 동기화
- `src/core/evolution/trade_journal.py` — `sync_from_db()` 비동기 메서드 추가: DB `trades` 테이블에서 JSON에 누락된 거래 기록을 `_trades` dict에 보강
- `src/core/evolution/trade_journal.py` — `_row_to_trade_record()`, `_async_fetch_trade()`, `_recover_trade_from_db_sync()`, `_fetch_trade_from_db()` 헬퍼 추가
- `src/core/evolution/strategy_evolver.py` — `rebalance_strategy_allocation()` 시작 시 `await self.journal.sync_from_db(days=7)` 호출 추가

### 수정 2: record_exit 폴백 레코드 생성
- `src/core/evolution/trade_journal.py` — `record_exit()`에 optional 파라미터 `symbol`, `name`, `entry_price`, `entry_strategy` 추가
- 메모리에 trade_id가 없을 때: (1) DB에서 복원 시도 → (2) symbol 제공 시 최소 레코드 생성 → (3) 둘 다 실패 시 기존 None 반환
- `src/data/storage/trade_storage.py` — `record_exit()`에 동일 optional 파라미터 추가, `_journal.record_exit()`로 전달

---

## 2026-04-15 — P1/P2 엔진·스케줄러·브로커 계열 수정

### P1-1: `_pending_sector_map` clear_pending에서 정리 누락
- `src/core/engine.py` — `clear_pending()`에 `self._pending_sector_map.pop(symbol, None)` 추가

### P1-2: US `_sync_portfolio` Lock 미사용
- `src/schedulers/us_scheduler.py` — `_portfolio_lock` (asyncio.Lock) 추가, 포지션 제거 블록을 Lock으로 보호

### P1-3: US `_execute_exit` setattr 동적 속성 → Dict 전환
- `src/schedulers/us_scheduler.py` — `_sell_fail_counts: Dict[str, int]` 추가, `setattr/getattr/delattr/hasattr` → dict 접근으로 전환

### P1-4: `_USEngineBundle` running 플래그 이중관리 해소
- `scripts/run_trader.py` — `_running` 제거, `running` 단일 플래그만 사용

### P1-5: 이벤트 큐 포화 시 중요 이벤트 보존
- `src/core/engine.py` — `_purge_queue()` 메서드 추가, FILL/ORDER 이벤트는 큐 정리 시 절대 폐기하지 않음

### P2-1: 시그널 핸들러 중복 등록 제거
- `src/core/engine.py` — `_setup_signal_handlers()` 메서드 및 `import signal` 제거 (봇이 자체 핸들러로 덮어씀)

### P2-2: `_get_current_session()` 함수 내 import 의도 주석
- `src/core/engine.py` — 지연 임포트(순환 참조 방지) 의도 주석 추가

### P2-3: KIS US `available_cash=0` 처리 — P0-7에서 수정 완료 확인

### P2-4: `_log_sig` 연속 실패 경고 + or 패턴 수정
- `src/core/engine.py` — `event.score or 0` / `adjusted_score or event.score or 0` → None 체크 분리, 연속 10회 실패 시 WARNING 로그

### P2-5: `_screening_signal_cooldown` 크기 방어
- `src/schedulers/kr_scheduler.py` — 500 초과 시 최신 300건만 보존하는 방어 로직 추가

---

## 2026-04-15 — P1/P2 전략·청산·진화·설정 계열 수정

### P1-A: ExitManager FIRST stage 본전보호 버퍼 조정
- `src/strategies/exit_manager.py` — `sell_fee_buffer = -1.5` → `-0.5` (first_exit_ratio=0.2 기준 순손실 방지)

### P1-B: ExitManager first_exit_ratio 주석 보정
- `src/strategies/exit_manager.py:145` — 주석을 evolved_overrides에서 0.2로 오버라이드되는 것을 명시

### P1-C: gap_and_go ATR 가드 순서 수정
- `src/strategies/kr/gap_and_go.py` — ATR 가드를 "진입 신호" 로그 출력 전으로 이동 (모니터링 혼선 방지)

### P1-D: ExitManager eod_close 필드 주석 보강
- `src/strategies/exit_manager.py:192` — ExitManager 내부 미사용, us_scheduler가 직접 처리함을 주석에 명시

### P1-E: trade_memory Layer 2 태그 오류 수정
- `src/core/evolution/trade_memory.py:171` — `foreign_net_buy > 0`일 때 "기관매수" → "외국인매수" 정정

### P2-1: 어닝스 드리프트 target 하드코딩 제거
- `src/strategies/us/earnings_drift.py` — `close * 1.15` → `close * (1 + self.take_profit_pct / 100)` (config 참조)

### P2-2: US SEPA rs_val 중복 조회 제거
- `src/strategies/us/sepa_trend.py:139` — 2번째 `rs_val = indicators.get('rs_rating')` 제거, 첫 번째 결과 재사용

### P2-3: 테마 대형주 심볼 하드코딩 주석 보강
- `src/strategies/kr/theme_chasing.py:259` — 정적 목록 + 주기적 갱신 필요 + 종목명 주석 추가

### P2-4: 크로스검증 최소 점수 상수화
- `src/core/cross_validator.py` — 하드코딩 50 → `_MIN_PASS_SCORE = 50` 클래스 상수화

### P2-5: KR SEPA 스코어 문서 보정
- `docs/strategies/kr-strategies.md` — "100점 만점" → "100점 만점, overlay 포함 후 100점 클램핑" 명시

### P2-6: CLAUDE.md 청산 관리 설명 정확화
- `CLAUDE.md` — 2차 +15%, 3차 +25%, ATR 범위 3.5~8% 등 evolved_overrides 실제값 반영

---

## 2026-04-15 — P0 치명적 이슈 7건 수정

### P0-1: ExitManager restore_stages() NameError 수정
- `src/strategies/exit_manager.py` — `restore_stages()`에서 지역변수 `stage_order` 참조 → `self.STAGE_ORDER`로 수정

### P0-2: 수수료 하드코딩 제거 (kr_scheduler.py)
- `src/schedulers/kr_scheduler.py` — 하드코딩 수수료율(0.000131, 0.002, 0.000141) → `FeeCalculator.calculate_net_pnl()` 사용

### P0-3: `or` 패턴 위반 3곳 수정
- `src/strategies/kr/sepa_trend.py:68` — `supply_data_age or 0` → `None` 체크 분리
- `src/strategies/kr/rsi2_reversal.py:131` — `vcp_score or overlay_bonus or 0` → `None` 체크 체인
- `src/strategies/kr/theme_chasing.py:244` — `high or stck_hgpr or 0` → `None` 체크 체인

### P0-4: position_multiplier 이중 적용 확인
- 확인 완료: kr_scheduler에서 metadata에 설정만 하고, engine._calculate_position_size에서만 적용 → 이중 적용 없음

### P0-5: fill_check ExitManager 미등록 종목 재시도
- `src/schedulers/kr_scheduler.py` — `_pending_exit_registrations` set 추가, 포지션 대기 실패 시 다음 fill_check 주기에 재시도
- 경고 로그 레벨 WARNING → ERROR 상향

### P0-6: is_kr_market_holiday 동적+FALLBACK 이중 체크 제거
- `src/core/engine.py` — 동적 데이터 있으면 동적만 신뢰, 없을 때만 FALLBACK 사용

### P0-7: KIS US available_cash=0 시 None 반환 수정
- `src/execution/broker/kis_us.py` — `available_cash > 0` → `available_cash >= 0` (0원 정상 처리)

## 2026-04-17 — Phase 3: P1 하위 5건 + P2 주요 8건 수정

### P1-A: cooldown dict 무한 증가 방지
- `src/core/engine.py` — `_order_fail_cooldown`, `_last_signal_time` dict 크기 500 초과 시 일괄 정리 가드 추가

### P1-B: sector_map 고아 정리
- `src/core/engine.py` — 주문 거절(can_trade=False) 시 `_pending_sector_map.pop()` 추가 (2곳: 리스크 검증 + can_open_position)

### P1-C: run_trader.py finally에서 task cancel
- `scripts/run_trader.py` — finally 블록에서 모든 tasks cancel + await 처리 추가

### P1-D: strategic_swing ATR 가드 추가
- `src/core/batch_analyzer.py` — `_generate_strategic_signals()`에서 ATR=0/None 시 continue 가드 추가

### P1-E: 진화 param_bounds 범위 조정
- `src/core/evolution/strategy_evolver.py` — `min_score: (30,90)→(40,85)`, `max_atr_pct: (3.0,15.0)→(3.0,8.0)`

### P2-1: fire-and-forget task 예외 처리
- `src/core/engine.py` — `_log_sig()` create_task에 done_callback 추가 (unhandled exception 경고 방지)

### P2-2: 테마 max_change_pct 하드코딩 제거
- `src/strategies/kr/theme_chasing.py` — `min(..., 7.0)` → config 값 그대로 사용

### P2-3: CLAUDE.md 문서 오류 수정
- US 최대 포지션 수 4개→10개, 평가 기간 3영업일+5건→5영업일+10건, 1차 익절 30%→20%

### P2-4: config_persistence note 필드 저장
- `src/core/evolution/config_persistence.py` — `save_override()`에 `note` 파라미터 추가 (선택적, _meta에 저장)

### 문서 업데이트
- `CLAUDE.md` — 최종 업데이트 2026-04-17, US 리스크/진화/청산 실제값 반영
- `docs/evolution/evolution-system.md` — param_bounds min_score max 90→85 반영
- `docs/risk/risk-and-exit.md` — 갱신일 업데이트
- `docs/architecture/system-overview.md` — 갱신일 업데이트

---

## 2026-04-15 — P1 상위 중요 이슈 7건 수정

### P1-1: KR SEPA R/R 기준 통일
- `src/strategies/kr/sepa_trend.py` — `min_rr=1.5` → `min_rr=2.0` (US SEPA와 동일 기준)

### P1-2: RSI2 급락 감점 추가
- `src/strategies/kr/rsi2_reversal.py` — `change_5d < -15%` 시 -5점 감점 (추세 붕괴 위험)

### P1-3: CrossValidator 규칙2 — sepa_trend 수급 감점
- `src/core/cross_validator.py` — 기관+외국인 동시 순매도 시 sepa_trend는 차단 대신 -10점 감점 (배치 T+1 특성 반영)

### P1-4: US SEPA RS Rating 진입 차단
- `src/strategies/us/sepa_trend.py` — `rs_rating < min_rs_rating(70)` 시 return None (기존 감점 → 완전 차단)

### P1-5: 진화 잠금에 stop_loss_pct 추가
- `src/core/evolution/strategy_evolver.py` — `_locked_params`에 `stop_loss_pct` 추가

### P1-6: RSI2/Strategic Swing 3차 익절 상향
- `scripts/run_trader.py` — `rsi2_reversal` + `strategic_swing`의 `third_exit_pct: 12.0` → `20.0`

### P1-7: gap_and_go stop_loss 통일
- `config/evolved_overrides.yml` — `gap_and_go.stop_loss_pct: 2.5` → `3.5` (min_stop_pct와 일치)

### 문서 업데이트
- `docs/strategies/kr-strategies.md` — RSI2 5일 하락 점수 기준 변경 반영
- `docs/strategies/us-strategies.md` — US SEPA RS Rating 차단 기준 반영
- `docs/evolution/evolution-system.md` — 잠금 파라미터 목록 추가 (stop_loss_pct 포함)
- `docs/risk/risk-and-exit.md` — 크로스검증 규칙2 sepa_trend 감점 처리 반영

## 2026-04-15 — US 전략 3개 P0 진입 로직 강화

### P0-5: US SEPA MA200 데이터 부족 시 자동 통과 차단
- `src/strategies/us/sepa_trend.py` — MA200 상향 판정 시 데이터 220봉 미만이면 `sepa_pass += 1` (자동 통과) 제거
- 데이터 부족 시 기준 미통과로 처리 + debug 로그 추가

### P0-6: US 어닝스 드리프트 — 프록시 기반 명시 + 필터 강화
- `src/strategies/us/earnings_drift.py`
  - 클래스 docstring에 "현재 버전: 갭+거래량 프록시 기반, 실적 확인 API 미연동" 명시
  - `generate_signal()` 상단에 1회성 debug 경고 로그 추가
  - `min_gap_pct` 기본값 5.0% → 7.0% (일반 뉴스 갭 필터링 강화)
  - `min_volume_surge` 기본값 신설 3.5x (기존 하드코딩 2.5x → 설정 기반 3.5x)
- `config/default.yml` — US earnings_drift 섹션 `min_gap_pct: 7.0`, `min_volume_surge: 3.5` 반영

### P0-7: US 모멘텀 min_breakout_pct / volume_surge_ratio 상향
- `src/strategies/us/momentum.py` — 기본값 `min_breakout_pct` 0.8 → 2.0, `volume_surge_ratio` 2.0 → 2.5
- `config/default.yml` — US momentum 섹션 `min_breakout_pct: 2.0`, `volume_surge_ratio: 2.5` 반영

### 문서 업데이트
- `docs/strategies/us-strategies.md` — 3개 전략 변경사항 반영

## 2026-04-15 — P0 버그 수정: 섹터 하드코딩 + 진화 전략 미구분

### P0-11: cross_validator 섹터 집중도 하드코딩 → 설정 참조
- `src/core/cross_validator.py` — `same_sector_count >= 3` 하드코딩을 `self._max_sector_positions`로 교체
- `__init__`에 `max_sector_positions` 파라미터 추가 (기본값 2)
- `src/core/engine.py` — KR 엔진 호출 시 `config.max_positions_per_sector` 전달
- `scripts/run_trader.py` — US 엔진 호출 시 `trading_config.risk.max_positions_per_sector` 전달
- KR=2, US=3 설정값이 정상 적용됨

### P0-12: 진화 low_frequency 규칙 전략 미구분 수정
- `src/core/evolution/strategy_evolver.py` — `_find_triggered_rule()`에서 low_frequency 규칙 트리거 시 `review.strategy_performance` 활용
- `_narrow_targets_by_lowest_trades()` 메서드 추가: 와일드카드 `*.min_score` 타겟 중 거래가 가장 적은 전략만 선택
- 기존 문제: sepa 거래 부족인데 theme_chasing.min_score가 변경되는 현상 해결

## 2026-04-16 — 코어홀딩 초과 비중 관리 시스템

### P0: 초과 비중 감지 + 텔레그램 경고
- `src/schedulers/kr_scheduler.py` — 코어 비중 >= 35% 시 텔레그램 경고 (24시간 쿨다운)
- 종목별 평가금/비중/수익률 상세 포함

### P1: 비코어 pool_equity 보호
- `src/core/engine.py` — 코어 30% 초과 시 비코어 pool_equity에서 코어 실점유분 차감
- `_get_core_actual_value()` 메서드 추가
- 코어 39% 점유 → 비코어 pool = equity의 61% (기존: 100%)

### P1-2: 주간 트림 (부분 익절)
- `src/schedulers/kr_scheduler.py` — 매주 금요일 14:00 실행
- 코어 비중 >= 40% → 초과분의 50% 트림
- 개별 종목 >= 20% → max_position_pct(15%)까지 축소
- 가장 많이 오른 종목부터 부분 매도 (metadata.quantity로 수량 전달)
- 최소 트림 20만원 (수수료 대비), rebalance_exclude 종목 제외

### P2: config 파라미터 확장
- `config/default.yml` — overweight_alert_pct, trim_threshold_pct, trim_ratio, trim_min_value, individual_max_pct 추가

### 리뷰 수정 (P0×2, P2×3)
- P0-1: trim_qty → quantity 키 변경 (전량 매도 방지)
- P0-2: _send_telegram → send_alert 교체 (미존재 메서드)
- P2-1: 루프 내 불필요 import 제거
- P2-2: 하드코딩 비율(30%, 10%, 15%) → config 값 참조
- P2-4: _get_core_actual_value() 이중 호출 제거

### 수정 파일
- `src/core/engine.py` — pool_equity 보호 + _get_core_actual_value()
- `src/schedulers/kr_scheduler.py` — 경고 + 트림 로직
- `config/default.yml` — 코어 초과 비중 파라미터 5개

## 2026-04-15 — evolve() 호출 경로 복원 + 4/7~4/15 복기 기반 10대 개선

### evolve() 자동 호출 복원
- `src/schedulers/kr_scheduler.py` — 20:30 LLM 복기 직후 `strategy_evolver.evolve(days=7)` 호출 추가
- CLAUDE.md 설계("TradeReviewer → DailyReviewer → StrategyEvolver")대로 경로 복원
- 기존 가드레일 유지: 1개 파라미터/5영업일+10건 평가/악화 시 즉시 롤백
- 이전: LLM이 7일간 max_atr_pct를 반복 권고했으나 evolve() 미호출로 자동 반영 불가

## 2026-04-15 — 4/7~4/15 복기 기반 10대 개선

### P0: 즉시 조치 (3건)

#### SEPA max_atr_pct 가드 추가
- `src/strategies/kr/sepa_trend.py` — ATR 6% 초과 종목 진입 차단
- 기간 손실 Top 5 중 4건이 ATR 6%+ 종목 (LIG넥스원, 후성, KEC 등)
- `self.config.params.get("max_atr_pct", 6.0)` — 설정 파일로 조정 가능

#### Theme max_atr_pct 5.5 + min_change_pct 2.5%
- `src/strategies/kr/theme_chasing.py` — max_atr_pct 기본값 8.0→5.5
- `config/evolved_overrides.yml` — max_atr_pct: 5.5, min_change_pct: 2.5
- `config/default.yml` — 동기화

#### 장초반 진입 금지 30분 확대
- `config/default.yml` — batch execute_time: "09:01"→"09:30"
- `config/evolved_overrides.yml` — theme trading_start_time: "09:10"→"09:30"
- `src/strategies/kr/theme_chasing.py` — trading_start_time 기본값 "09:05"→"09:30"
- 4/7~4/8 장초반 15분 이내 4건 진입 모두 손절 (승률 0%)

### P1: 중요 개선 (4건)

#### 동일 섹터 추가 진입 경고 로그
- `src/core/engine.py` — 동일 섹터 2번째 진입 시 WARNING 로그 추가
- 기존 max_positions_per_sector=2 제한은 이미 구현됨

#### RSI2 max_atr_pct 8.0 가드 추가
- `src/strategies/kr/rsi2_reversal.py` — ATR 8% 초과 종목 역추세 진입 차단
- KEC(ATR 15.73%) 손절 -5.14% 사례 방지

#### 1차 익절 비율 (관찰)
- first_exit_ratio 이미 0.2(20%)로 축소됨
- PF 문제의 근본 원인은 고ATR 진입 → P0 ATR 가드로 해결 예상

### P2: 관찰/버그 수정 (3건)

#### equity 스냅샷 비정상 데이터 가드
- `src/analytics/equity_tracker.py` — 재시작 직후 동기화 전 상태 감지 시 저장 스킵
- 4/13 equity 파일 오류 원인: 봇 재시작 후 포트폴리오 미동기화 상태에서 backfill 실행

#### US sync 미청산 레코드
- 5건 존재하나 exit_time 기반 필터링으로 이미 무시됨 → 정리 불필요

#### 진화 시스템 max_atr_pct 자동 진화 지원
- `src/core/evolution/strategy_evolver.py` — _param_bounds에 max_atr_pct, min_change_pct, min_volume_ratio 등록
- 기존: _param_bounds 미등록 → LLM 권고 파라미터 자동 적용 불가

### 수정 파일
- `src/strategies/kr/sepa_trend.py` — max_atr_pct 가드
- `src/strategies/kr/theme_chasing.py` — max_atr_pct 5.5, trading_start_time 09:30
- `src/strategies/kr/rsi2_reversal.py` — max_atr_pct 가드
- `src/core/engine.py` — 섹터 중복 경고 로그
- `src/analytics/equity_tracker.py` — 비정상 데이터 가드
- `src/core/evolution/strategy_evolver.py` — _param_bounds 확장
- `config/default.yml` — execute_time 09:30, theme max_atr_pct 5.5
- `config/evolved_overrides.yml` — theme 파라미터 업데이트

## 2026-04-06 — Trade Wiki 시스템 (Karpathy LLM Wiki 패턴)

### Trade Wiki 구현 (22dad71, 6d0b301)
- **Karpathy LLM Wiki 패턴** 적용 — 거래 교훈을 전략/섹터/시장체제별 마크다운 위키로 축적
- `src/core/evolution/trade_wiki.py` 신규 (TradeWiki 클래스, ~350줄)
- 3가지 오퍼레이션:
  - **Ingest**: 매도 체결 → 전략/섹터/체제 위키 3~5개 페이지 자동 업데이트 + LLM 교훈 추출 (Gemini Flash)
  - **Query**: 크로스검증 시 관련 위키 교훈 컨텍스트 반환 (파일 읽기, <1ms)
  - **Lint**: 주간(토요일) 헬스체크 — stale 페이지, 저조 승률 감지
- 위키 구조: `~/.cache/ai_trader/wiki/{strategies,sectors,regimes}/*.md` + `index.md` + `log.md`
- 동시성: `asyncio.Lock` 보호, fire-and-forget (매매 비차단)
- 통합: KR/US 양쪽 SELL 체결 시 ingest, LLM 이중검증 프롬프트에 wiki 교훈 주입

### 리뷰 수정 (6d0b301)
- P0: LLM `generate()` → `complete()` + `resp.content` 접근
- P0: US 엔진에 TradeWiki 인스턴스 전달 (run_trader.py)
- P1: 비테이블(교훈) 섹션 max_rows 불릿 행 인식
- P1: `asyncio.Lock` 동시 ingest 방지
- P1: ingest 메서드 들여쓰기 정합성

### 최종 종합 리뷰 PASS
- P0: 0건 / P1: 0건 / P2: 3건 (경미, 기능 무해)
- 13개 검증 항목 전체 PASS (wiki 경로, import, ATR 가드, 배분 합계 등)

## 2026-04-04 — LLM 복기 반영 + 종합 리뷰 수정 + strategic_swing 승격

### LLM 복기 반영 (a073c03)
- ATR 동적 손절 범위 확대: `max_stop_pct` 6→8% (ATR 6%+ 종목 조기 손절 방지)
- 1차 익절 비율 축소: `first_exit_ratio` 30→20% (수익 거래 80% 추세 추종 잔류)
- theme_chasing 재설계: 급등률 상한 7%, 14:00+ 진입 차단, +5% 급등 시 눌림 1%+ 필수

### strategic_swing 정식 승격 (039ad2d)
- `_VALID_STRATEGIES`에 추가, 예산 10% 배분 (sepa 25%, rsi2 25%, core 30%)
- 복합 시그널(2계층+) 기반 고conviction 진입, 7건 57.1%/+2.50% 최고 성과

### RLAY 무한 루프 수정 (039ad2d)
- 매도 수량 > 실제 보유 → 자동 클램핑
- 연속 3회 실패 → 포트폴리오 동기화 강제 + 카운터 리셋

### 배치 indicators 누락 수정 (039ad2d, d4a5f6c)
- execute_pending_signals에서 스크리너 캐시 indicators 주입
- LLM 이중검증 "지표 비어있어 거부" → 정상 검증 가능
- position_multiplier 배치 경로 재계산 주입

### 종합 리뷰 수정 (ea56d5d, d4a5f6c, 0af09ec)
- P0: US sepa_trend logger 미임포트, 시장체제 항상 sideways 고정, theme_chasing high키 폴백
- P1: US 크로스검증 빈 indicators → indicator_cache 주입
- P1: US 시장체제 PARAMS 실제 적용 (min_score_adj, max_buys, position_mult_boost)
- P1: RSI2 데드코드, or 0 패턴, 매도실패 카운터 정리

## 2026-04-02 — US 엔진 고도화: KR 엔진 3대 기능 이식

### Phase 1: ATR 기반 포지션 사이징
- US 3개 전략(모멘텀, SEPA, 어닝스드리프트)에 `atr_position_multiplier` 적용
- ATR=0/None 시 모멘텀/SEPA 진입 차단 (데이터 품질 가드)
- `_process_signal()`에서 `position_multiplier` 메타데이터 읽어 수량 조정
- 고점수(85+) 배율 완화: min 0.75x 보장

### Phase 2: 시장 체제 인식 (SPY/QQQ 기반)
- `src/core/us_market_regime.py` 신규 생성
- SPY 60% + QQQ 40% 가중 평균 등락률 기반 bull/bear/sideways/neutral 판단
- 임계값: US 시장 특성 반영 (bull > +0.7%, bear < -0.7%)
- 체제별 파라미터: min_score_adj, max_daily_new_buys, position_mult_boost
- heartbeat_loop(5분)에서 Yahoo Finance로 SPY/QQQ 데이터 갱신

### Phase 3: 크로스 검증 게이트
- `CrossStrategyValidator`에 `market="US"` 파라미터 추가
- US 적용 규칙 6개: RSI과매수, 약세장차단(모멘텀만), 섹터과집중, 추격매수, MA200하방, 밸류에이션
- US 제외 규칙 3개: 수급(데이터없음), 동일섹터손절(전면차단으로 불필요), 거래메모리(미구현)
- US bear 시 earnings_drift는 허용 (어닝 서프라이즈 특성)
- `_process_signal()`에 검증 게이트 삽입 (포지션 사이징 전)

### 수정 파일
- `src/core/us_market_regime.py` — 신규: US 시장 체제 판단
- `src/core/cross_validator.py` — market 파라미터 + US 규칙 분기
- `src/strategies/us/momentum.py` — ATR 사이징 + ATR=0 가드
- `src/strategies/us/sepa_trend.py` — ATR 사이징 + ATR=0 가드
- `src/strategies/us/earnings_drift.py` — ATR 사이징
- `src/schedulers/us_scheduler.py` — 크로스검증 게이트 + ATR 사이징 적용 + 시장체제 업데이트
- `scripts/run_trader.py` — _USEngineBundle에 market_regime, cross_validator 추가

## 2026-04-01 — SEPA 복기 기반 5대 회피 패턴 차단

### ATR 데이터 품질 가드
- `atr_14=0.0` 또는 `None` 시 SEPA 진입 차단 (기존: 기본값 5% 적용 → 위험)
- 변동성 지표 누락 상태에서 정상 검증 없이 진입하는 패턴 원천 방지

### 종목 리더십(MRS) 검증 강화
- MRS < 0 (종목 RS 음수) → -5점 감점 (기존: 감점 없음)
- 섹터 강세만 보고 RS 낮은 종목 편입 방지

### MA50 최소 거리 요구
- 가격이 MA50 대비 +2% 미만 → -5점 감점
- 애매한 추세(MA50 겨우 상회) 진입 패턴 차단

### 거래량 최소 게이트
- vol_ratio 1.0~1.2 구간 보너스 제거 (기존 +4점 → 0점)
- vol_ratio < 0.8 → -5점 감점 (거래량 부족 시 돌파 확인 불가)

### 장중 후반(14:30+) 진입 차단
- 14:30 이후 SEPA 신규 시그널 생성 차단
- 익일 장초반 갭 손절 노출 방지 (오버나이트 갭 리스크)

### LLM 복기 반영 (추가 4건)
- **LLM 이중검증 한도 확대**: 5회 → 10회/일 (`cross_validator.py`)
- **RSI2/Gap&Go ATR=0 가드**: 전 전략 통일 (기존 SEPA만 적용)
- **RSI2 비중 확대**: 10% → 15% (SEPA 45% → 40%) — 과매도 반전 기회 포착 강화
- **고점수 포지션 사이징 완화**: 80+ 최소 0.65배, 85+ 0.75배, 90+ 0.85배 보장

### 수정 파일
- `src/strategies/kr/sepa_trend.py` — 5대 회피 패턴 + 포지션 사이징 완화
- `src/strategies/kr/rsi2_reversal.py` — ATR=0 진입 차단
- `src/strategies/kr/gap_and_go.py` — ATR=0 진입 차단
- `src/core/cross_validator.py` — LLM 한도 5→10회
- `config/evolved_overrides.yml` — RSI2 15%, SEPA 40%

## 2026-03-31 — 대시보드 개선 5~6: 벤치마크 비교 + 전략 카드

### 성과 차트: 포트폴리오 vs KOSPI 벤치마크
- **벤치마크 비교 차트** 추가 (`performance.html`, `performance.js`)
  - 포트폴리오 누적 수익률 vs KOSPI 누적 수익률 시계열 오버레이
  - Alpha(초과수익) 자동 계산 + 헤더에 색상 표시
  - 기간 선택 연동 (1주/1개월/3개월/전체)
- **벤치마크 API** 추가 (`kr_api.py`)
  - `/api/benchmark?days=N` — KOSPI 일별 종가 (Yahoo Finance, 10분 캐시)

### 전략별 성과 카드
- **전략 카드 그리드** 추가 (`performance.html`, `performance.js`)
  - 전략별 승률 프로그레스 바 + 평균 수익률 + 총 손익 + 승/패
  - 전략 컬러 코딩 (SEPA=green, 테마=amber, RSI2=red 등)
  - 자동 레이아웃 (auto-fill, 최소 220px)

### 모바일 반응형 개선 (개선 7)
- **responsive.css v5**: 3단계 브레이크포인트 (768px/480px/360px)
- **차트 높이 축소**: 태블릿 220px, 폰 180px (기존 320px)
- **카드 패딩 축소**: 태블릿 16px, 폰 12px (기존 24px)
- **테이블 컬럼 자동 숨기기**: 성과 일별 테이블(현금/포지션), KR/US 비교(변동액)
  - `:has()` 셀렉터 활용 (Chrome 105+)
- **전략 카드 반응형**: 태블릿 170px, 폰 2열, 초소형 1열
- **티커 스트립 축소**: 폰에서 .5rem 글씨, 패딩 축소
- **입력/버튼 축소**: date input, filter-tab, btn-primary 폰 사이즈 최적화
- **CSS 버전 v=5**: 전체 HTML 템플릿 캐시 갱신

### 수정 파일
- `src/dashboard/kr_api.py` — `/api/benchmark` 엔드포인트 + 10분 캐시
- `src/dashboard/templates/performance.html` — 벤치마크 차트 카드 + 전략 카드 컨테이너
- `src/dashboard/static/js/performance.js` — `fetchBenchmark`, `renderBenchmarkChart`, `renderStrategyCards`
- `src/dashboard/static/css/responsive.css` — Mobile Enhancement v5 (3단계 브레이크포인트)
- `src/dashboard/templates/*.html` — CSS 버전 v=5 갱신 (7개 파일)

### AI 판단 로그 (개선 8)
- **엔진 페이지에 AI 판단 섹션** 추가 (`engine.html`, `engine.js`)
  - 크로스 검증 현황 (통과/차단/감점 + 통과율 게이지)
  - 시장 체제 + LLM 장전 진단 (bull/bear/sideways + 진단 텍스트)
  - 활성 거래 원칙 목록 (L1/L2/L3 건수 + delta/confidence)
  - 60초 자동 갱신

### 거래 일지 (개선 9)
- **거래 페이지에 Daily Review 카드** 추가 (`trades.html`, `trades.js`)
  - 날짜 선택 연동 — 해당 날짜의 AI 복기 자동 로드
  - 성공 패턴, 실패 패턴, 교훈 구조화 표시
  - `/api/daily-review` 엔드포인트 활용

### 전략 구성 히트맵 (개선 10)
- **성과 페이지에 Plotly Treemap** 추가 (`performance.html`, `performance.js`)
  - 전략별 거래 수 기반 면적 + 평균 수익률 기반 색상 (적/녹)
  - 전략명, 거래수, 승률, 평균 수익률 호버 표시
  - 기간 선택 탭 연동

### 알림 설정 (개선 11)
- **설정 페이지에 알림 설정 카드** 추가 (`settings.html`)
  - 텔레그램 연결 상태, 일일 손실 알림 한도, 최대 거래 알림
  - 매수/매도 체결 알림, 장전 LLM 진단, 주간 원칙 리포트 스케줄 표시

### 코드 리뷰 수정
- `common.js` 캐시 버전 v=5 전체 통일 (evolution, themes, settlement, settings, index)
- `engine.js` 중복 `esc()` 함수 제거 (common.js 전역 함수 사용)

### 전체 수정 파일
- `src/dashboard/kr_api.py` — `/api/benchmark` 벤치마크 API
- `src/dashboard/templates/performance.html` — 벤치마크 + 전략카드 + 트리맵
- `src/dashboard/templates/engine.html` — AI 판단 로그 섹션
- `src/dashboard/templates/trades.html` — 거래 일지 카드
- `src/dashboard/templates/settings.html` — 알림 설정 카드
- `src/dashboard/static/js/performance.js` — 벤치마크/카드/트리맵 렌더링
- `src/dashboard/static/js/engine.js` — fetchAILog + 중복 esc 제거
- `src/dashboard/static/js/trades.js` — loadDailyJournal
- `src/dashboard/static/css/responsive.css` — Mobile Enhancement v5
- `src/dashboard/templates/*.html` — CSS/JS 캐시 버전 통일

## 2026-03-30 — Phase 1~6: 에이전트 팀 아키텍처 + PRISM 채용

### 거래 원칙 시스템 + 대시보드 개선 (428f063~606cecf)
- **거래 원칙 21개**: 리스크(4), 진입(8), 청산(4), 포트폴리오(5) — 모든 원칙에 source(구현 코드) 참조
- **주간 리포트**: 매주 토요일 00:00 텔레그램 전송 (메모리 현황 + LLM 인사이트 + 원칙 리마인더)
- **대시보드 AI 엔진 카드**: 시장 체제 배지 + 크로스 검증 통과/차단 + 거래 원칙 수 + LLM 진단

### 17라운드 전체 리뷰 (ff44ad5)
- neutral 고착 방지 (혼조→sideways), market_level Layer 2 전달, 진화 프롬프트 가드레일 일치
- 장전 진단 텔레그램 전송 (AI판단+체제+넥스트장+테마+뉴스)

### 3곳 LLM 통합 + 데이터 소스 확장 (e92e829~b290ce7)
- **매수 전 LLM 2차 검증**: GPT-5.4, 하루 5회, 고점수(85+) 비강세장만
- **저녁 LLM 구조화 복기**: AVOID/FOCUS 원칙 자동 생성 → Layer 3 환류
- **장전 LLM 시장 진단**: 08:50 [공격/중립/방어] 판단 + 체제 미세 조정
- **Perplexity 실시간 매크로 검색**: Sonar 모델, $0.005/회
- **넥스트장 시세 연동**: 보유 종목 5개 get_overtime_price() graceful
- **뉴스 헤드라인 5건**: theme_detector 최근 뉴스 주입
- **리뷰 수정**: task=STRATEGY_ANALYSIS 명시, LLM 상태 lazy 초기화

### 최종 리뷰 수정 (77270d7)
- 크로스검증 `or` 패턴 → `is None` 체크 (CLAUDE.md 규칙 준수)
- `_kospi_level` 5구간 레벨 계산 + `record_outcome` 전달 (시장 변곡점 학습 활성화)

### Phase 6: PRISM 우위 영역 채용 (87ed14d)
1. **펀더멘탈 밸류에이션 필터**: 적자+고PBR -10점, 극단PER(>50) -5점
2. **시장 지수 레벨 학습**: TradeMemory에 KOSPI 레벨 구간별 승률 → 원칙 추출
3. **LLM 종합 판단**: 고점수(85+) 비강세장에서 선택적 2차 검증 (fail-open)
4. **LLM 보조 회고**: 주간 압축 시 손실 패턴 LLM 분석 (선택적)

### Phase 1~5 통합 리뷰 수정 (988f096)
- P0: 크로스검증 규칙5 섹터 정확 비교 (record_exit에 sector 추가)
- P1: score 원본 보존, RSI 안전 변환, 설정 절대경로, entry_indicators 복원

### Phase 1~5 완료: 에이전트 팀 아키텍처

### Phase 1: 크로스 전략 검증 게이트 (`cross_validator.py`)
- 8개 교차 검증 규칙 (RSI과매수, 수급불일치, 체제부적합, 섹터과집중, 추격매수, 거래메모리 등)
- engine.py `on_signal()`에 게이트 삽입 — 감점 후 50점 미만 차단

### Phase 2: 시장 체제 사전 적응 (`market_regime.py`)
- bull/bear/sideways/neutral 4단계 체제 판단
- KOSPI+KOSDAQ 기반 2분마다 갱신 → engine._market_regime으로 크로스 검증 연동

### Phase 3: 거래 메모리 시스템 (`trade_memory.py`)
- Layer 1: 원시 기록 (진입/청산 지표, 시장 체제, 전략, 섹터)
- Layer 2: 요약 압축 (7일 이후, 패턴 → 결과)
- Layer 3: 원칙 추출 (승률/PnL 기반 score ±3 보정, 90일 미검증 비활성)
- kr_scheduler 매도 체결 시 자동 기록 + 크로스 검증에서 점수 보정 활용

### Phase 4: 품질 검증 파이프라인 (`quality_validator.py`)
- 매일 20:30 evolve 직전 자동 실행
- 거래 성과 + 설정 일관성 + 크로스 통계 + 포지션 집중도 검증
- 금요일 거래 메모리 주간 압축 자동 트리거

### Phase 5: 에이전트 팀 8명 구성
- trade-analyst, market-analyst, strategy-advisor, engine-monitor
- risk-auditor, param-optimizer + code-reviewer, debugger
- `.claude/agents/*.md` 6개 신규 + CLAUDE.md 위임 규칙 갱신

### 로드맵 (`docs/ROADMAP_AGENT_TEAM.md`)
- PRISM-INSIGHT 분석 기반 6-Phase 로드맵 수립
- Phase 6(LLM 종합 판단) 후속 예정

---

## 2026-03-28 — 16라운드: 진화 시스템 가드레일 강화 (d03dc26)

- **P0-1**: 비활성 전략(momentum_breakout) 예산 0% 강제 — 진화가 12.5% 배정한 것 차단
- **P0-2**: 합계 상한 105%→100%, 단일 전략 70%→60%, 주당 변동 15→10%p
- **P1-2**: daily_max_trades 30→10 복원
- 가드레일에 합계 재검증 루프 + 비활성 전략 _disabled 세트 추가
- evolved_overrides 복원: sepa 45%, rsi2 10%, theme 10%, gap 5%, momentum 0%

---

## 2026-03-27 — 15라운드 전체 리뷰 + 회피 패턴 + 집중 기회

### 15라운드 전체 리뷰 수정 (1bbe7dd)
- **P0-1**: very_strong 신호 배율 2.0→1.3 (단일 종목 28% 과잉 집중 방지)
- **P0-2**: 전략 배분 합계 105%→100% (비활성 momentum 5%→0%)
- **P0-3**: stop_loss_pct=3.0→3.5 (min_stop_pct=3.5 정합성)
- **P1-1**: daily_pnl_pct 기준 initial_capital→total_equity 통일
- **P1-5**: Gap&Go ATR position_multiplier 적용 (고변동 갭 종목 사이징 누락)
- **P1-8**: KR 섹터 집중도 제한 작동 — can_open_position에 sector 전달
- **P1-9**: 본전보호 FIRST -2.5%→-1.5% (1차 익절 후 순손실 방지)
- **P2-2**: check_rr_ratio risk≤0 → False (잘못된 손절가 차단)
- **P2-8**: ATR sizing 계단함수→선형 보간 (불연속 점프 제거)

### 회피 패턴 5건 + 집중 기회 3건 (d6f1ba4)

### 회피 패턴
1. **장초반 추격 방지**: theme_chasing 시간대별 max_change 차등 (09~10시: 4%, 이후: 8%)
2. **대형주 테마 차단**: 시총 상위 20종목 theme_chasing 제외
3. **기대수익 미검증 차단**: 장중 자동진입 R/R≥1.5 체크 추가
4. **theme EOD 갭리스크**: 15:10 이후 수익률 +1% 미만 theme 포지션 강제 청산
5. **고점 추격 차단**: 등락률/ATR >1.2x 시 장중 자동진입 거부 + 시간대별 등락률 상한

### 집중 기회
- **theme 등락률 세분화**: 2~4%(초기확산) 20점 / 4~6% 14점 / 6~8% 8점

### 기타
- US 매도 trade_events DB 기록 누락 수정 (c1cd60b)
- US 마켓 필터 시 코어홀딩 섹션 숨김 (979848f)

---

## 2026-03-25 — 14라운드 리뷰 + 집중 기회 5건 + US 대시보드 개선

### 14라운드 리뷰 수정 (7e524ad)
- **P0-1**: 재진입 +1%~+3% 데드존 해소 → -3%~+3% 통합 허용, -3% 미만만 급락차단
- **P1-1**: SEPA 고점수+고ATR 시 최소 비중 보장 (`min→max`, score≥90: 0.8배 최소)
- **P1-2**: `_exited_today` JSON 영속화 + 재시작 복원 + 분할매도 최초가격 보존
- **P1-3**: RSI2 VCP — `vcp_score` 우선 사용 + `overlay_bonus` 폴백, None 안전 체크
- **P1-4**: theme_chasing MA20 15% → 25% 완화 (테마 단기급등 특성 반영)

### 집중 기회 구현 (74e5fe0)
1. **SEPA 우선 배분**: score 90+ → 1.4배, 85+ & MRS>0 → 1.2배 position_multiplier
2. **RSI2 + VCP 결합**: MA200 상방 + overlay_bonus≥3 → 1.3배 배율, ATR 사이징 추가
3. **트레일링 연장**: FIRST 본전보호 -1.5% → -2.5% (눌림목 조기 청산 방지)
4. **theme_chasing 과열 차단**: RSI>75 차단, MA20 대비 +15% 초과 차단
5. **재진입 제한**: 당일 청산 종목 30분 쿨다운 + 눌림(-3%~+1%)/재돌파(+3%) 확인형

### US 대시보드 개선 (782545f)

- 통계 카드 5개 추가 (실현손익, 미실현손익, 매수건수, 매도건수, 승/패)
- 보유 현황 테이블 추가 (종목명, 수량, 평균/현재가, 평가손익, 전략, 단계)
- 전체/매수/매도 필터 탭 + 건수 카운트
- 종목명 표시 (코드 + 한글명), 전략명 한글화
- 상태 배지 세분화 (손절/익절/분할익절/트레일링/EOD)
- KR 동기화 set_sync_status 접근 경로 수정 (6a3197a)

---

## 2026-03-24 — 복기 기반 트레이딩 개선 7건 + 리뷰 P1 수정

### 리뷰 수정 (c697353)
- **P1-1**: `sepa_trend.py` — score 음수 방지 `max(0, min(score, 100))`
- **P1-2**: ATR→position_multiplier 매핑 3곳 중복 → `utils/sizing.py` 공통 헬퍼 추출
- **P1-4**: `kr_scheduler.py` — ATR 파싱을 `stock.atr_pct` 직접 접근으로 변경 (reason 파싱 폴백 유지)
- **P2-5**: `sepa_trend.py` — close 변수 재선언 제거

### 개선 7건 (d524679)

### 1. theme_chasing max_holding_days 3일 제한 (`run_trader.py`)
- theme_chasing exit_params에 `max_holding_days: 3` 추가 — 단기 테마 전략 보유기간 제한

### 2. 지표 추가: ma200_distance_pct + high_20d/low_20d (`technical.py`)
- MA200 대비 거리(%) — 과확장 필터용
- 20일 고저 — 눌림 보너스/추격 감점용

### 3. 60일 급등 과확장 필터 (`sepa_trend.py`, `swing_screener.py`)
- SEPA generate_batch_signals: MA200 대비 +80% 이상 → 후보 차단
- _calculate_sepa_score: MA200 +50% → -10점, +30% → -5점
- swing_screener _base_technical_score(sepa_trend): 동일 감점 적용

### 4. SEPA 눌림 보너스 / 추격 감점 (`sepa_trend.py`)
- 20일 고점 대비 -3%~-7% 눌림 → +5점 보너스
- 20일 고가 돌파 직후 → -5점 추격 감점

### 5. ATR 진입 필터 (`theme_chasing.py`, `kr_scheduler.py`, `default.yml`)
- ThemeChasingConfig에 `max_atr_pct: 8.0` 추가
- theme_chasing _check_entry_signal: ATR > max_atr_pct → 진입 차단
- kr_scheduler 장중 스크리닝: ATR > 10% → 종목 제외
- config/default.yml에 기본값 추가

### 6. ATR 기반 포지션 사이징 (`sepa_trend.py`, `theme_chasing.py`, `kr_scheduler.py`)
- ATR ≤3%: 1.0배 / 3~5%: 0.8배 / 5~8%: 0.6배 / >8%: 0.4배
- sepa_trend: signal.metadata에 position_multiplier 추가
- theme_chasing: Signal 직접 생성으로 변경 + atr_pct, position_multiplier, theme_name metadata
- kr_scheduler 장중 시그널: ATR 배율과 오버나이트 배율 중 min() 적용, 최소 0.4배 클램핑

### 7. 동기화 장애 시 매수 차단 프로토콜 (`risk/manager.py`, `kr_scheduler.py`)
- RiskManager에 `_sync_healthy`, `_sync_fail_count` 추가
- `set_sync_status(healthy)`: 연속 3회 실패 → 매수 차단, 성공 1회 → 즉시 복구
- `can_open_position()`: sync 장애 시 매수 거부
- kr_scheduler `_sync_portfolio`: 성공/실패/재시도실패 시 상태 갱신
- `run_portfolio_sync` 루프 예외에서도 갱신

---

## 2026-03-23 — 13라운드 코드 리뷰: P0 1건 + P1 2건 수정

### P0: engine.py vs RiskManager 일일 손실 기준 불일치 → 스마트 사이드카 무력화 (`engine.py`)
- **문제**: engine.py는 `daily_pnl`(실현만) -5%에서 무조건 차단, RiskManager는 `effective_daily_pnl`(미실현 포함)으로 스마트 사이드카 적용 → RiskManager가 "허용"해도 engine이 막거나, 미실현 -4.7%를 engine이 감지 못해 통과시키는 이중 불일치
- **수정**: engine.py의 소프트 체크(실현 -5%) 제거 → 하드캡만 유지, `effective_daily_pnl` 기준 + 하드캡을 RiskManager와 동일(2.5×=12.5%)로 통일. 세밀한 판단은 RiskManager 스마트 사이드카에 위임.

### P1-1: `run_market_trend_monitor` 장외시간 60초 sleep 루프 (`kr_scheduler.py`)
- **문제**: NEXT/CLOSED 세션에서 `continue` 후 60초 sleep → 120초에 도달 못 함
- **수정**: 장외 시간에도 120초 sleep으로 통일

### P1-2: `update_market_trend` 빈 dict 시 추세 왜곡 (`risk/manager.py`)
- **문제**: kospi={}, kosdaq={} 입력 시 모두 0 → avg_change=0 → 회복세 오판
- **수정**: 양쪽 price 모두 없으면 early return

### 수정 파일
| 파일 | 수정 내용 |
|------|-----------|
| `src/core/engine.py` | 소프트 체크 제거 → 하드캡만 유지 (effective_daily_pnl 기준, 12.5%) |
| `src/risk/manager.py` | update_market_trend 빈 dict 가드 |
| `src/schedulers/kr_scheduler.py` | 장외 시간 sleep 120초 통일 |

## 2026-03-23 — 리뷰: 사이드카 경고 구간 분리 + 지수 OHLC 추세 판단

### P1 수정: 경고 구간 조기 진입 + 2단계 분리 (`risk/manager.py`)
- **문제**: 기존 경고 구간이 -5%~-12.5%로, 미실현 -4.7% 상황에서 진입 못함 → 매수 차단 안 됨
- **수정**: 2단계로 분리
  - 경고 구간(-3.5%~-5%): 시장 회복세 → 전면 허용 / 하락세 → 사이드카 차단
  - 한도 초과(-5%~-12.5%): 시장 회복세 → 방어적 전략만 / 하락세 → 전면 차단
  - 하드 스탑(-12.5%+): 무조건 전면 차단

### 개선: 지수 OHLC 기반 추세 판단 (`kis_market_data.py`, `risk/manager.py`)
- KIS API(FHPUP02100000)에서 시가/고가/저가 필드 추가 파싱
- 추세 판단 3지표: 전일대비 등락률 + 시가대비 방향 + 장중 위치(고저 내 현재가 비율)
- 혼조세 시 이전 상태 유지 (잦은 ON/OFF 전환 방지)

### 수정 파일
| 파일 | 수정 내용 |
|------|-----------|
| `src/risk/manager.py` | 경고 구간 -3.5% 조기 진입 + 2단계 분리 + OHLC 추세 판단 |
| `src/data/providers/kis_market_data.py` | fetch_index_price에 open/high/low 필드 추가 |
| `src/schedulers/kr_scheduler.py` | update_market_trend에 dict 전체 전달 |

## 2026-03-23 — 로그 분석 기반 개선 2건: 스마트 사이드카 + 유령 포지션 레이스 컨디션

### Feature: 시장 추세 연동 스마트 사이드카 (`risk/manager.py`, `kr_scheduler.py`)
- **문제**: 일일 손실 -4.7% 상태에서 개별 종목 손실인데도 전체 매수가 차단되지 않거나, 반대로 시장 반등 시에도 일괄 차단되는 비효율
- **설계**: 일일 손실 경고 구간(-5%~-12.5%)에서 KOSPI/KOSDAQ 장중 등락률 기반 판단
  - 시장 하락세(평균 < -0.3%) → 사이드카 ON (전면 차단)
  - 시장 회복세(평균 >= -0.3%) → 사이드카 OFF (SEPA/RSI2/코어홀딩 허용)
  - 추세 정보 없음 → 기존 차등 리스크 유지 (방어적 전략만)
- `run_market_trend_monitor()` 2분 주기로 KOSPI/KOSDAQ 지수 조회 → `RiskManager.update_market_trend()` 갱신
- 하드 스탑(-12.5%) 초과 시 시장 추세 무관 전면 차단

### Fix: 유령 포지션 레이스 컨디션 (`kr_scheduler.py`)
- **문제**: 매도 주문 제출(12:59:31) → KIS 체결 반영 → 동기화(12:59:37)에서 유령 제거 → fill 수신(12:59:38) 시 포지션 없음 → daily_pnl 미반영
- **수정**: `_sync_portfolio()`에서 `_exit_pending_symbols`에 포함된 종목은 유령 판정 보류

### 수정 파일
| 파일 | 수정 내용 |
|------|-----------|
| `src/risk/manager.py` | `update_market_trend()` + `_is_daily_loss_limit_hit` 시장 추세 연동 |
| `src/schedulers/kr_scheduler.py` | `run_market_trend_monitor()` 2분 주기 + 유령 포지션 pending 보호 |

## 2026-03-23 — 신규 TR 커밋 리뷰: P1 1건 수정

### P1: `fetch_investor_trend_estimate` or-chain에서 0값 무시 (`kis_market_data.py`)
- **문제**: `output.get("frgn_ntby_qty") or output.get(...)` — 순매수 0주일 때 falsy → 다음 키(잔고수량 등)로 폴백 → 수급 데이터 왜곡
- **수정**: `is not None` 체크로 교체 — 0 값 정상 보존
- CLAUDE.md 절대 금지 패턴 (`value or default` — value=0이면 default 반환) 해당

### 수정 파일
| 파일 | 수정 내용 |
|------|-----------|
| `src/data/providers/kis_market_data.py` | or-chain → is not None 순차 체크 |

## 2026-03-22 — 12라운드 코드 리뷰: P1 1건 수정

### P1: `_fill_composite_single` 실패 시 무한 재시도 (`kr_scheduler.py`, `batch_analyzer.py`)
- **문제**: pykrx 빈 응답(장외시간) 또는 예외 시 캐시에 미추가 → 다음 20초 틱에 재호출 → 장외시간 동안 수백 회 불필요한 pykrx 호출 (KRX rate limit 위험)
- **수정**: 실패/빈 응답 시에도 `self._ma5_cache[symbol] = None` sentinel 등록 → 재시도 방지
- ExitManager의 `_check_composite_trailing`은 `ma5 is not None` 체크로 sentinel 안전 처리

### 수정 파일
| 파일 | 수정 내용 |
|------|-----------|
| `src/schedulers/kr_scheduler.py` | `_fill_composite_single` 실패 시 sentinel 캐시 등록 |
| `src/core/batch_analyzer.py` | 동일 수정 |

## 2026-03-20 — 11라운드 코드 리뷰: P0 1건 + P1 4건 수정

### P0: 복합 트레일링 breakeven 미활성 시 미작동 (`exit_manager.py`)
- **문제**: `_check_composite_trailing()`이 `breakeven_activated=True` 블록 내부에서만 호출 → 1차 익절 직후 가격 하락으로 breakeven 미활성 시 MA5/전일저가 청산 불가
- **수정**: 복합 트레일링 호출을 breakeven 블록 밖으로 이동, stage >= min_stage이면 독립 실행

### P1-1: 테마 확산도 장 초반 전면 차단 (`theme_chasing.py`)
- **문제**: `get_indicators(ts)` 캐시 미스(장 초반) → 모든 종목 None → breadth_count=0 → min_theme_breadth 미충족
- **수정**: 캐시된 종목 2개 미만이면 확산도 체크 스킵 (다른 필터로 품질 보장)

### P1-2: 장중 신규 매수 종목 복합캐시 미포함 (`kr_scheduler.py`, `batch_analyzer.py`)
- **문제**: `_refresh_composite_cache()` 일 1회 실행 → 장중 진입 종목 캐시 없음 → 복합 트레일링 무효
- **수정**: `_fill_composite_single()` 추가 — REST 피드에서 캐시 미스 발견 시 해당 종목만 즉시 갱신

### P1-3: 복합캐시 메모리 누수 (`kr_scheduler.py`, `batch_analyzer.py`)
- **문제**: `_ma5_cache`/`_prev_low_cache`에 추가만 하고 삭제 없음 → 장기 운영 시 점진적 증가
- **수정**: 날짜 변경 시 `clear()` 후 재구축

### P1-4: STAGE_ORDER 중복 정의 통일 (`exit_manager.py`)
- **문제**: 동일 stage 리스트가 클래스 속성 + 메서드 내 로컬 변수로 4곳 중복 → 불일치 위험
- **수정**: `ExitManager.STAGE_ORDER` 클래스 상수로 통일, 메서드 내 로컬 변수 참조로 교체

### 수정 파일
| 파일 | 수정 내용 |
|------|-----------|
| `src/strategies/exit_manager.py` | 복합 트레일링 위치 이동 + STAGE_ORDER 통일 |
| `src/strategies/kr/theme_chasing.py` | 테마 확산도 캐시 미스 보정 |
| `src/schedulers/kr_scheduler.py` | `_fill_composite_single()` + 캐시 clear() |
| `src/core/batch_analyzer.py` | `_fill_composite_single()` + 캐시 clear() |

## 2026-03-19 — 성과 개선 후속 3건: 본전보호 완화 + 저효율 청산 + 거래 기록 품질

### Fix 1: 본전 보호 Stage별 차등 버퍼 (`exit_manager.py`)
- **문제**: 1차 익절(+5%) 후 정상 눌림목에서 +0.25%까지 하락 시 잔여 80% 전량 청산 → 추세 조기 포기
- **수정**: Stage별 버퍼 차등 적용
  - FIRST: -1.5% (20% 이미 수익 확보, 추세 추종 여유)
  - SECOND: -0.5% (추가 수익 확보, 버퍼 축소)
  - THIRD/TRAILING: +0.25% (기존 유지, 수수료 보호)
  - 코어홀딩: -2.0% (기존 유지)

### Fix 2: 익절 후 저효율 포지션 청산 (`exit_manager.py`)
- **문제**: 기존 횡보 청산은 `stage=NONE`에서만 작동 → 1차 익절 후 +3%에서 5일 이상 체류하는 저효율 포지션 방치
- **수정**: `post_exit_stale_days=5`, `post_exit_stale_pnl_pct=3.0%` 추가
  - stage >= FIRST & 5영업일+ 보유 & 수익률 < 3% & 신고가 3일 이상 미갱신 → 전량 청산
  - 신고가 갱신 중이면 추세 진행으로 판단 → 스킵

### Fix 3: KR 거래 기록 품질 강화 (`kr_scheduler.py`)
- **문제**: `record_entry()` 호출 시 `indicators`, `market_context`, `theme_info` 미전달 → 복기 데이터 부실
- **수정**: 매수 체결 시 자동 수집하여 전달
  - `indicators`: ATR, RSI, volume_ratio, change_pct
  - `market_context`: 시장 레짐(llm_regime_today), 세션, 시그널 소스
  - `theme_info`: 테마명, 테마 점수

### 수정 파일
| 파일 | 수정 내용 |
|------|-----------|
| `src/strategies/exit_manager.py` | ExitConfig 필드 + 본전보호 차등 버퍼 + 익절후 저효율 청산 |
| `src/schedulers/kr_scheduler.py` | record_entry에 indicators/market_context/theme_info 전달 |
| `config/default.yml` | post_exit_stale_days/pnl_pct 기본값 |

## 2026-03-18 — 성과 개선 2건: 복합 트레일링 스탑 + 테마 추종 진입 품질 강화

### Feature 1: 복합 트레일링 스탑 (MA5 + 전일저가)
- **ExitManager.update_price()** 시그니처 확장: `market_data` 파라미터 추가 (하위 호환)
- **ExitConfig** 4개 필드 추가: `enable_composite_trailing`, `composite_trail_min_stage`, `composite_ma5_buffer_pct`, `composite_prev_low_enabled`
- **복합 트레일링 로직**: 1차 익절 이후 MA5 - 0.5% 이탈 또는 전일저가 이탈 시 전량 청산 (코어홀딩 제외)
- **KR 스케줄러**: `_refresh_composite_cache()` — pykrx 기반 MA5/전일저가 일 1회 캐시
- **BatchAnalyzer**: `monitor_positions()`에서도 동일 복합 트레일링 데이터 전달
- 기존 ATR 트레일링과 OR 관계 — 어느 하나라도 발동 시 청산

### Feature 2: 테마 추종 진입 품질 강화
- **ThemeChasingConfig** 4개 필드 추가: `min_trading_value`(5억), `min_theme_breadth`(3종목), `theme_breadth_change_pct`(1%), `max_high_retreat_pct`(3%)
- **거래대금 필터**: 당일 누적 거래대금 < 5억원 종목 차단
- **테마 확산도**: 동일 테마 내 동반 상승 종목 3개 미만 시 차단 (고립 상승 배제)
- **장중 고점 후퇴**: 고점 대비 3% 초과 후퇴 시 차단 (이미 꺾인 종목 배제)
- **스코어링 재분배**: 테마 40 + 등락률 20 + 거래량 15 + 확산도 15 + 고점유지 10 = 100점

### 수정 파일
| 파일 | 수정 내용 |
|------|-----------|
| `src/strategies/exit_manager.py` | ExitConfig 필드 + update_price 시그니처 + _check_composite_trailing() |
| `src/strategies/kr/theme_chasing.py` | Config 필드 + 필터 3종 + 스코어링 확장 |
| `src/schedulers/kr_scheduler.py` | MA5/전일저가 캐시 + _check_exit_signal market_data 전달 |
| `src/core/batch_analyzer.py` | monitor_positions 복합캐시 + market_data 전달 |
| `config/default.yml` | 복합 트레일링 + 테마 품질 파라미터 기본값 |

## 2026-03-18 — 커밋 리뷰 P1/P2 수정 5건

### P1: 부분 매도 체결 오탐 (`us_scheduler.py:2044`)
- **문제**: `orig_qty` 없는 구버전 pending에서 fallback `pos.quantity + expected_qty` → 항상 True → 30초 후 오탐
- **수정**: `"orig_qty" in pending` 존재 시에만 부분 매도 감지

### P2: 코드 품질 4건
- `_retry_key` 미사용 변수 제거 (`us_scheduler.py:2109`)
- `inspect.signature` → 직접 kwarg 전달로 단순화 (`trade_storage.py:259`)
- `if True:` 불필요한 감싸기 제거 + 들여쓰기 정리 (`us_scheduler.py:1469`)
- `signals.index(sig)` O(n) → `enumerate` O(1) (`us_scheduler.py:867`)

## 2026-03-18 — 일일 리뷰 개선 2건

### P1: KR entry_signal_score 전량 0 기록 버그 (`kr_scheduler.py:1364`)
- **문제**: `getattr(bot.engine, '_pending_signal_cache', {})` — `_pending_signal_cache`는 `engine.risk_manager`에 위치하나 `engine` 자체에서 조회 → 항상 `{}` 반환 → 모든 KR 거래의 signal_score=0
- **수정**: `getattr(bot.engine.risk_manager, '_pending_signal_cache', {})`로 올바른 경로 참조

### P2: US 스크리닝 자금 부족 연속 실패 시 조기 종료 (`us_scheduler.py`)
- **문제**: 자금 부족(25건/일) 시에도 나머지 시그널 전부 순회 → 불필요한 API 호출 낭비
- **수정**: `_consecutive_fund_fail` 카운터 추가, 연속 3건 자금 부족 시 스크리닝 루프 break
- **범위**: `_process_signal` 내 qty≤0 + submit_buy_order 실패("주문가능금액") 양쪽 모두 사유 기록

### 수정 파일
| 파일 | 수정 내용 |
|------|-----------|
| `src/schedulers/kr_scheduler.py` | signal_cache 경로 수정 (engine → risk_manager) |
| `src/schedulers/us_scheduler.py` | 자금 부족 연속 실패 조기 종료 + reject_reason 기록 |

## 2026-03-18 — 10라운드 코드 리뷰 P0 수정 7건

### P0-1: Cash=0 sync skip (`us_scheduler.py:1446`)
- **문제**: `cash_val > 0` 조건으로 cash=0 상태(전액 투자)를 skip → portfolio.cash 미갱신
- **수정**: `cash_val >= 0`으로 변경, 0도 유효한 값으로 동기화

### P0-2: 전략 exit 실패 시 ExitManager 손절 차단 (`us_scheduler.py:1269-1289`)
- **문제**: `strategy_exit_attempted=True`가 전략 exit 시도만으로 설정 → 실패해도 ExitManager 완전 skip → 손절 미발동
- **수정**: `strategy_exit_submitted=bool(exit_ok)`로 변경, 매도 주문 성공 시에만 ExitManager skip

### P0-3: WS+REST exit 체크 레이스 컨디션 (`us_scheduler.py`)
- **문제**: `_on_us_ws_price`와 `_check_exits`가 동시에 같은 포지션에서 exit 시그널 발생 → 이중 매도
- **수정**: per-symbol `asyncio.Lock` 추가, 한쪽이 처리 중이면 다른 쪽 skip

### P0-4: RSI2 ATR=None 시 stop/target 미설정 (`rsi2_reversal.py:86-93`)
- **문제**: ATR 미제공 시 스크리너 기본값(-5%/+5%, R:R 1:1) 유지 → `check_rr_ratio(min_rr=2.0)` 실패 → 시그널 전부 탈락
- **수정**: ATR=None일 때 기본 stop=5%, target=10% (R:R 2:1) 폴백 추가

### P0-5: EOD close price=0 시장가 실패 (`us_scheduler.py:_eod_close`)
- **문제**: DAY 포지션 마감 청산에 `price=0` (시장가) 사용 → KIS US API 거부
- **수정**: 현재가 × 0.98 aggressive limit으로 변경

### P0-6: 매도 폴백 무한 재시도 루프 (`us_scheduler.py:_check_orders`)
- **문제**: 매도 취소 → 폴백 → 재취소 → 무한 반복 가능
- **수정**: `_sell_retry_count[symbol]` per-symbol 최대 3회 제한, 초과 시 수동 확인 알림

### P0-7: equity≤0 시 일일 손실 한도 bypass (`risk/manager.py:265`)
- **문제**: `equity <= 0`일 때 `return False` → 손실 한도 미도달 판정 → 추가 매수 가능
- **수정**: `return True`로 변경 (equity 0 이하 → 거래 차단)

### 수정 파일
| 파일 | 수정 내용 |
|------|-----------|
| `src/schedulers/us_scheduler.py` | P0-1,2,3,5,6 |
| `src/strategies/kr/rsi2_reversal.py` | P0-4 |
| `src/risk/manager.py` | P0-7 |

## 2026-03-18 — US WS 통합 + 매도 폴백 수정 (`us_scheduler.py`)

### WS approval_key 충돌 해소
- **문제**: `kis_us_ws`(체결통보) + `kis_us_price_ws`(가격) 두 개가 approval_key 경쟁 → "ALREADY IN USE appkey" → `price_ws=off`
- **수정**: `us_price_ws`에 체결통보(H0GSCNI0) 통합 구독, 별도 `kis_ws`는 `us_price_ws` 없을 때만 폴백
- **결과**: 단일 WS에서 가격+체결통보 동시 처리, 충돌 해소

## 2026-03-18 — US 매도 폴백: 시장가→적극지정가 (`us_scheduler.py`)

### 문제
- IMMX 1차 익절 지정가 미체결 → 2분 타임아웃 → 시장가(`price=0`) 폴백 → KIS US API "주문단가를 입력 하십시오" 에러
- KIS 해외주식 API는 시장가 주문을 지원하지 않음 (ORD_DVSN="00"에서 price=0 불가)
- 2번 연속 같은 실패 패턴 반복

### 수정
- 2곳의 시장가 폴백 → **적극지정가 폴백** (현재가 -2% 지정가)으로 변경
  1. `_check_orders` inquire-ccnl 미확인 타임아웃 후 폴백 (line ~1970)
  2. `_check_orders` pending status 타임아웃 후 폴백 (line ~2070)
- 현재가 조회 실패 시 원래 pending price를 기반으로 -2% 설정

## 2026-03-17 — US 엔진 P0/P1/P2 3건 수정 (WS 연결, 거래소 매핑, 매도 감지)

### P0: US WebSocket 전혀 연결 안됨 (치명적)
- **원인**: `minutes_to_open()` → 장중에 `None` 반환 → `None <= 10` → TypeError → 코루틴 사망
- **영향**: 실시간 가격 피드 없음, EXIT 체크가 REST 폴링에만 의존 (15초 지연)
- **수정**: `us_scheduler.py` 3곳에서 `_mto is not None and _mto <= 10` 패턴 적용
- **추가**: `ws_market_loop` 초기화 섹션 try/except 추가 (silent crash 방지)
- **결과**: `price_ws=ok(8)` — WS 정상 연결, 보유 종목 실시간 구독

### P1: 22개 종목 현재가 조회 실패 (매 스크리닝)
- **원인**: `yfinance.get_info()`가 `exchange` 필드 미반환 → 모든 종목이 `NASD` 기본값 → NYSE/AMEX 종목 KIS API 실패
- **수정**: `src/data/providers/yfinance.py` `get_info()`에 `'exchange': info.get('exchange', '')` 추가
- **결과**: SEI(NYSE), EC(NYSE), BP(NYSE) 등 정상 조회 (`NYSESEI` 정확히 매핑)

### P2: 매도 pending 2분 지연 감지
- **원인**: `inquire-ccnl` 빈 결과 반복 → 2분 타임아웃 후에야 취소 시도로 감지
- **수정**: 매수뿐 아니라 매도도 포트폴리오 기반 체결 감지 추가
  - 전량 매도: 포지션 소멸 → 즉시 pending 정리
  - 부분 매도: `orig_qty` 대비 수량 감소 → 체결 간주
- **pending에 `orig_qty` 필드 추가** (매도 주문 시 원래 보유 수량 기록)

## 2026-03-16 — US 당일 재매수 차단 강화 (`us_scheduler.py`)

### 문제
- ORKA: 익절 매도 후 같은 날 동일 종목 재진입 → 하락으로 손실
- `_stopped_today`가 `stop_loss`/`trailing` 매도만 차단, 익절은 미차단
- 봇 재시작 시 `_stopped_today` 메모리 초기화 → 파일은 저장하지만 로드하지 않음

### 수정
1. **모든 매도 유형 재매수 차단**: `if exit_type in ("stop_loss", "trailing"):` → `if True:` (익절 포함)
2. **재시작 시 파일 복원**: 일일 리셋에서 `stopped_today_{YYYYMMDD}.json` 파일 로드 추가
   - 파일 위치: `~/.cache/ai_trader_us/stopped_today_{YYYYMMDD}.json`
   - 새 거래일이면 파일 없음 → 빈 set (정상)
   - 장중 재시작이면 파일 존재 → 이전 청산 종목 복원

### 효과
- 동일 종목 당일 재진입 완전 차단 (매도 사유 무관)
- 봇 재시작해도 차단 목록 유지

## 2026-03-16 — US 프리마켓 가격 괴리 방지 2중 게이트 (`us_scheduler.py`)

### 문제
- AXTI 매수 직후 1분만에 -5.99% 손절: 스크리닝이 yfinance 전일종가 기반 → 프리마켓 가격 괴리 무시
- `_run_screening()` 시그널 생성 시점에 당일 가격 변동 체크 없음
- `_process_signal()` 주문 직전에도 시그널가 vs 현재가 갭 체크 없음

### 수정 1: Finviz 실시간 가격 사전 필터 (`_run_screening()` 내)
- 시그널 생성 후, 주문 전에 **Finviz `get_intraday_scan()` 배치 조회** (1회 API 호출로 전체 시그널 종목)
- 당일 변동률 ≤ -3% → 시그널 제거 (하락 종목 매수 차단)
- Finviz 실시간가 vs 시그널 평가가 괴리 ≥ 5% → 시그널 제거

### 수정 2: KIS 현재가 갭 체크 (`_process_signal()` 내)
- 주문 직전 `get_quote()` 현재가 vs `signal.price` 비교
- 현재가 < 시그널가 -3% → "가격 괴리 차단"
- 현재가 > 시그널가 +5% → "추격매수 차단"

### 효과
- 2중 게이트: ① Finviz 배치(효율적) → ② KIS 개별(정확) → 프리마켓 함정 매수 차단

## 2026-03-16 — 코어홀딩 예산 예약 + 빈슬롯 즉시 매수 (2개 파일)

### 문제
- `strategy_allocation.core_holding: 30%`가 **상한(cap)**으로만 작동, **예약(reservation)**이 아님
- SEPA 등 비코어 전략이 전체 자산에서 포지션 계산 → 코어 30% 예산까지 소진
- 코어 매수는 월초 첫 영업일에만 가능 → 빈 슬롯이 한 달간 방치

### 수정 1: 코어 예산 예약 (`src/core/engine.py`)
- `_get_core_reserve()` 메서드 추가: `equity × 30% - 현재코어포지션가치 = 예약금`
- `on_signal()`: 비코어 매수 시 가용현금에서 코어 예약금 차감
- `_calculate_position_size()`: 비코어 전략의 `pool_equity = equity - core_reserve`
- 코어 전략은 전체 equity 기준 유지

### 수정 2: 빈슬롯 즉시 매수 (`src/schedulers/kr_scheduler.py`)
- 기존: 월초 첫 영업일 09:05~13:04 윈도우에서만 리밸런싱
- 변경: 매일 장중 코어 포지션 < max(3) && 예산 잔여 시 즉시 스캔+매수
- 빈슬롯 매수 윈도우: 09:10~09:14, 10:00~10:04, 13:30~13:34
- 일일 1회 시도 제한 (last_fill_date 추적)
- 월초 풀 리밸런싱(교체 판단)은 기존대로 유지

### 리뷰 후 추가 수정 (P1 3건, P2 1건)
- **P1-1**: `_calculate_position_size()` available에서 코어 예약 이중 차감 제거 (pool_equity에서 이미 반영)
- **P1-2**: 하이브리드 모드에서도 비코어 전략에 코어 예약 적용 (현재 비활성이나 방어적 추가)
- **P1-3**: `can_open_position()` 호출 시 `reserved_cash`에 코어 예약금 포함하여 2차 검증 강화
- **P2-3**: 빈슬롯 매수 실패 시 `last_fill_date` 미설정 → 다음 윈도우에서 재시도 허용

### 동작 예시 (자본 50만원)
| 시점 | 기존 | 변경 후 |
|------|------|---------|
| SEPA 매수 시 | pool=50만 → 25% = 12.5만 | pool=35만(코어15만 예약) → 25% = 8.75만 |
| 코어 빈 슬롯 | 다음달 초까지 대기 | 당일 09:10 스캔 → 즉시 매수 |

## 2026-03-15 — US/KR 뉴스 중복제거 개선 (2개 파일)

### 문제
- `us_theme_detector.py`: `seen_hashes`가 `Set[str]`로 영구 누적 → 봇 기동 후 수 시간 내 RSS 70건 중 68건 차단 → 뉴스 2건만 통과 → LLM 분석 스킵 (min_news_count=3 미달)
- `kr_theme_detector.py`: scikit-learn 미설치로 TF-IDF 유사도 중복제거 비활성화 → 유사 기사 53건이 LLM 프롬프트에 중복 유입

### 수정: US 뉴스 중복제거 2단계 구조 (`us_theme_detector.py`)
- **1차 SHA1**: `Set[str]` → `Dict[str, datetime]` TTL 2시간 기반 — 2시간 지난 기사 해시 만료, 재수집 허용
- **2차 TF-IDF 유사도**: `_is_similar_to_existing()` 추가 — 영문 기사 코사인 유사도 ≥ 0.85 중복 판정
  - `sklearn.feature_extraction.text.TfidfVectorizer` (max_features=200, ngram_range=(1,2))
  - 인메모리 슬라이딩 캐시 최대 500건, TTL 4시간 자동 만료
- 로그 포맷 KR과 통일: `전체=N, SHA1제거=N, 유사도제거=N, 최종=N`

### 수정: KR 뉴스 유사도 중복제거 활성화
- `requirements.txt`: `scikit-learn>=1.4.0` 추가 (venv 설치 완료)
- 효과: `유사도제거=0 → 53건` 추가 제거, 최종 98건 → 46건으로 품질 향상

### 추가 수정 (2차)
- `us_theme_detector.py`: 뉴스 부족(0건) 시 `_cleanup_stale()` 스킵 → 기존 테마 보존
  - 원인: SHA1 TTL 2h 내 재수집 시 0건 → 즉시 cleanup → 테마 삭제 → "뉴스 부족" 루프
- `us_theme_detector.py`: `_cleanup_stale()` stale 타임아웃 1h → 4h (SHA1 TTL 2h + 버퍼 커버)
- `kr_theme_detector.py`: `_cache_days` 7일 → 1일
  - 원인: 7일치 500건 DB 로드 → 신규 기사 97% 유사도 차단 → 최종 5건만 통과

### 수치 비교

| | 수정 전 | 수정 후 |
|---|---|---|
| US 뉴스 최종 통과 | 2~3건 (기동 후 수시간) | 60+건 |
| US 활성 테마 | 1개 (stale, 반복 삭제) | 2개 (4시간 유지) |
| KR 유사도 제거 후 최종 | 5~15건 (과필터) | 61건 |

## 2026-03-14 — KR 전략 백테스트 엔진 구현

### 신규 파일
- `scripts/backtest_strategies.py` (~870줄): SEPA, RSI-2, Core Holding 전략 백테스트 엔진

### 주요 기능
- **3전략 미러링**: 실제 전략의 100점 스코어링 로직 (SEPA/RSI-2/Core) 충실 재현
- **청산 시뮬레이션**: 3단계 분할 익절 + ATR 동적 손절 + 트레일링 + 횡보/추세 무효화 청산
- **리스크 관리**: 전략별 배분 (SEPA 60%/RSI-2 10%/Core 30%), 포지션 수 제한, 일일 손실 제한
- **T+1 실행**: 시그널 당일 생성 → 익일 시가 체결 (look-ahead bias 방지)
- **레짐 필터**: KOSPI/삼성전자 MA 기반 BULLISH/NEUTRAL/BEARISH 판단, BEARISH 시 SEPA 차단
- **설정 연동**: `default.yml` + `evolved_overrides.yml` 자동 머지
- **pykrx OHLCV**: pickle 캐싱, 2차 실행 시 데이터 로드 5초 이내
- **결과 출력**: 콘솔 요약 + CSV (거래 내역, 자산 추이, 요약)

### 6개월 백테스트 결과 (2025-09 ~ 2026-03, 150종목)
- 총 수익률: -8.81%, MDD: -17.49%, 승률: 58.8%, 손익비: 1.57
- SEPA -9.5% (약세장 손실 주도), RSI-2 +1.4% (유일 수익), Core -0.7% (1건 발동)

### CLI
```bash
python scripts/backtest_strategies.py --months 6 --strategies sepa,rsi2,core
python scripts/backtest_strategies.py --months 1 --universe-size 30  # 스모크 테스트
```

## 2026-03-14 (9차) — 전수 코드 리뷰 P0 7건 + P1 3건 수정 (6개 파일)

### P0 수정 (7건)
- `batch_analyzer.py`: `sig.metadata` None 접근 방어 (`(sig.metadata or {}).get(...)`) — 스캔 크래시 방지
- `batch_analyzer.py`: 프리장 R/R 재검증 `downside` 계산에 `abs()` 추가 — 프리장 급락 시 R/R 부호 오류 수정
- `batch_analyzer.py`: 코어 조기경보 중복 신호 방지 — `_exited_symbols` 세트로 이미 청산 발행된 종목 제외
- `batch_analyzer.py`: 텔레그램 알림 실패 silent swallow → 경고 로그 추가
- `risk/manager.py`: `get_risk_metrics()`에서 `effective_daily_pnl` AttributeError 방어 (`getattr` 패턴)
- `risk/manager.py`: `calculate_position_size()` 가용현금 음수 방어 (`max(0, cash - reserve)`)
- `exit_manager.py`: 재시작 정합성 검증에 부분체결 허용 버퍼 5% 추가 — 중복 매도 방지

### P1 수정 (3건)
- `strategy_evolver.py`: 진화 평가 거래 필터에 `entry_time >= applied` 조건 추가 — 변경 이전 진입 거래 제외
- `strategy_evolver.py`: `_clamp_value()` float 파라미터 타입 보존 — int 캐스팅 소수점 손실 방지
- `strategy_evolver.py`: 데이터 부족 시 자동 "keep" → "rollback" (보수적) — 미검증 파라미터 영구 정착 방지

### 기타 개선
- `types.py`: `RiskConfig.max_core_positions` 필드 추가 (기본 3) — max_core 하드코딩 제거
- `risk/manager.py`: 코어홀딩 상한 검증에서 config 참조 (`getattr(self.config, 'max_core_positions', 3)`)
- `exit_manager.py`: `highest_price` 영속화 시 `float()` → `str()` — Decimal 정밀도 보존

## 2026-03-14 — LLM 모델 업그레이드 + 프리장 시그널 재검증 (3개 파일)

### LLM 모델 업그레이드
- `src/utils/llm.py`: GPT 5.2→5.4, Gemini 3.0→3.1 (flash-lite-preview, pro-preview) 업그레이드

### 프리장 가격 기반 시그널 재검증 (NXT 대상 종목)
- `src/core/batch_analyzer.py`: `_premarket_revalidate()` 메서드 추가 — 08:20 스캔 후 09:01 실행 전 프리장 가격 변동 반영
  - 공통: 프리장 급락 ≤-5% → 시그널 취소 (악재 의심)
  - RSI-2: 프리장 반등 ≥+3% → 시그널 취소 (평균회귀 소멸)
  - SEPA/코어홀딩: 프리장 가격 기준 R/R < 1.3 → 시그널 취소
- `config/default.yml`: `premarket_revalidation` 설정 섹션 추가 (rsi2_bounce_cancel_pct, gap_down_cancel_pct, min_rr_ratio)

## 2026-03-14 — P0/P1/P2 개선 4개 항목 구현 (5개 파일)

### P0: 레짐 충돌 가드 (Regime Conflict Guard)
- `kr_scheduler.py`: `_resolve_regime_conflict()` 메서드 추가 — KOSPI 기술 레짐(bear/caution)이 LLM 레짐(trending_bull 등)과 충돌 시 안전한 쪽으로 조정
- `kr_scheduler.py`: `_apply_regime_to_exit_manager()`에서 충돌 해소 로직 적용
- `default.yml`: `regime_conflict_guard_enabled` 설정 추가 (기본 true)

### P1: 09:01 슬라이딩 윈도우 (시그널 분산 실행)
- `batch_analyzer.py`: `execute_pending_signals()`에 `signal_interval_sec` 간격 분산 실행 적용 — 장 초반 슬리피지 위험 분산
- `default.yml`: `kr.batch.signal_interval_sec: 30` 설정 추가

### P2: 코어홀딩 이벤트 기반 조기 경보
- `batch_analyzer.py`: `_monitor_core_positions()` 메서드 추가 — 수익률 -12% 조기경보, MA200 이탈 연속 3일 시 즉시 매도 시그널
- `batch_analyzer.py`: `monitor_positions()` 끝에 코어 조기경보 호출 추가
- `default.yml`: `early_ma200_alert_days`, `early_loss_alert_pct`, `early_rescore_alert` 설정 추가

### P1: 파라미터 민감도 분석 스크립트
- `scripts/sensitivity_analysis.py`: 신규 — 주요 전략 파라미터(점수, 익절, 트레일링) ±변동 시 과거 시그널/거래 영향 분석 도구

## 2026-03-14 (8차) — 코드+전략 심층 리뷰 P0 1건 + P1 3건 수정 (3개 파일)

### P0 수정 (1건)
- `strategy_evolver.py`: 진화 평가에서 `t.exit_time.date() > applied` → `>=` (적용 당일 거래 누락 → wait 상태 장기화 방지)

### P1 수정 (3건)
- `risk/manager.py`: core_holding `can_open_position`에서 3개 상한 가드 추가 — 리밸런싱 외 경로 코어 초과 진입 차단
- `strategy_evolver.py`: 진화 평가 PF 계산에서 `total_loss or 1` → `min(..., 99.9)` 상한 적용 (loss=0 시 PF 왜곡 방지)
- `us_scheduler.py`: `_check_exits` 전략 매도 실패 시 `strategy_exit_attempted=True` 고정 — ExitManager 폴백 중복 주문 차단

## 2026-03-14 — 동기화 포지션 분리 (정합성 이벤트 vs 전략 거래)

### 배경
동기화/복구로 생성된 포지션(entry_reason="sync_detected", SYNC_* ID)이 전략 통계(승률, 손익비, 진화)를 왜곡하는 문제. 의사결정 없는 포지션을 '정합성 이벤트'로 분류하고 리포트에서 분리.

### 변경 (5개 파일)
- `trade_journal.py`: `TradeRecord.is_sync` 프로퍼티 추가 — `entry_reason=="sync_detected"` 또는 `id.startswith("SYNC_")` 판별
- `trade_journal.py`: `get_statistics(exclude_sync=True)` — 통계에서 동기화 거래 기본 제외
- `trade_reviewer.py`: `review_period()` 시작 시 sync 거래 필터링 + 제외 건수 로깅
- `daily_reviewer.py`: `generate_trade_report()` — sync 거래 분리, `sync_events` 섹션으로 이력 보존 (통계 미포함)
- `strategy_evolver.py`: `_evaluate_active_change()` — 진화 평가 거래에서 sync 제외
- `data_collector.py`: `get_trade_events()` — 각 이벤트에 `is_sync` 플래그 추가 (대시보드 UI 분리용)

## 2026-03-14 (7차) — 코어홀딩 심층 코드+전략 리뷰 P0 1건 + P1 5건 수정 (4개 파일)
> commit: f568cce

### P0 수정 (1건)
- `strategy_evolver.py`: 주간 리밸런싱 비례 축소 시 core_holding도 함께 축소되던 버그 — 비대상 전략(core_holding)을 total에서 제외하고 valid 전략만 축소

### P1 수정 (5건)
- `exit_manager.py`: 코어 breakeven 활성화 시 `highest_price`를 현재가로 리셋 — 활성화 직후 고점 괴리로 즉시 트레일링(-8%) 발동 방지
- `exit_manager.py`: 코어 본전보호 버퍼 `0.25%`→`-2.0%` — +10% 도달 후 조정 시 장기 보유 허용
- `batch_analyzer.py`: 리밸런싱 손절 판단 3곳 `unrealized_pnl_pct`→`unrealized_pnl_net_pct` (수수료 포함, 대시보드와 일치)
- `batch_analyzer.py`: `buy_candidates` 전체 `portfolio.positions` 체크 — 스윙+코어 이중 보유 방지 (ExitManager state 충돌)
- `kr_scheduler.py`: 리밸런싱 오후 윈도우 `13:00-13:04` 추가 — 오전 3회 전부 실패 시 fallback

## 2026-03-14 (6차) — 코어홀딩 심층 코드+전략 리뷰 P0 4건 + P1 6건 수정 (6개 파일)
> commit: 018f390

### P0 수정 (4건)
- `batch_analyzer.py`: `monitor_positions()` 보유기간 10일 강제청산에서 코어홀딩 제외 — 11일째부터 매 30분 청산 시그널 발행 방지
- `batch_analyzer.py`: pending_buys 재시도 시 매도 미체결 확인 + 2일 초과 pending 자동 폐기 (가격 괴리 위험)
- `strategy_evolver.py`: `_apply_allocation_guardrails`에서 진화 비대상 전략(core_holding) 보존 — 주간 리밸런싱이 코어 30% 삭제하던 버그
- `evolved_overrides.yml`: `core_holding: 30.0` 명시 + `_meta`에 `manual_review_locked` 잠금

### P1 수정 (6건)
- `core_screener.py`: 배당 무조건 5점→0점 (데이터 미조회 시 변별력 없는 중립 방지)
- `core_screener.py`: PER 범위 확대 (5-20 5점, ≤35 3점, ≤60 1점) — 한국 대형 성장주 반영
- `data_collector.py`: `rebalance_day > 28` 가드 (2월 등 짧은 달 `ValueError` 방지)
- `data_collector.py`: 대시보드 수익률 `unrealized_pnl_pct`→`unrealized_pnl_net_pct` (수수료 포함)
- `run_trader.py`: `is_core` fallback — `position.strategy == "core_holding"` 직접 판별 (stage 파일 만료 시 안전)
- `batch_analyzer.py`: 스캔 후보 0건 시 기존 포지션 -10% 손실 체크만 별도 수행 (하락장 리밸런싱 불가 방지)

## 2026-03-14 (5차) — 코어홀딩 심층 코드+전략 리뷰 P0 5건 + P1 5건 수정 (5개 파일)
> commit: 43d7aa8

### P0 수정 (5건)
- `exit_manager.py`: 코어 트레일링스탑 미발동 — stage=NONE 고착(ratio=0 → 분할익절 없음 → stage 영구 NONE) → `or state.is_core` 조건 추가로 전량 매도 경로 확보
- `exit_manager.py`: 코어 본전보호 미작동 — `stage != NONE` 조건에 걸려 코어 본전보호 불가 → `or state.is_core` 추가
- `core_screener.py`: 시총 필터 dead code — `_min_market_cap_b` 설정만 있고 실제 필터링 없음 → StockMaster DB에서 시총 직접 조회 + 필터 적용 + 시총 순위 정렬
- `core_screener.py`: 수급 바이너리 스코어링 — 순매수면 10점/순매도면 1점 → 금액 기반 구간별 배점 (500억+/100억+/30억+ 각각 10/8/6점)
- `batch_analyzer.py`: 매도+매수 동시 발행 충돌 — 매도 미체결 상태에서 매수 발행 시 현금 부족 → 2단계 리밸런싱 (매도 선행 → pending_core_buys 저장 → 다음 윈도우에서 매수)

### P1 수정 (5건)
- `exit_manager.py`: 코어 exit ratio 미영속화/복원 — 재시작 시 글로벌 기본값(0.3) 적용 → `_persist_states`/`register_position`에 ratio 저장/복원 추가
- `exit_manager.py`: `_check_partial_exit`에 `is_core` 가드 추가 — ratio 복원 실패 시에도 분할 익절 안전 차단
- `core_screener.py`: PER=0 통과 + API 실패 점수 역설 — `per != 0 and per < 0` → `per <= 0`; 데이터 미조회 8점 > 소규모 매도 2점 역설 → 동일 2점
- `config.py`: evolved_overrides 전략파라미터 → `kr.strategies.{component}`에도 동시 머지 (theme_chasing enabled 등 미적용 해결)
- `config.py`: fallback strategy_allocation에 `core_holding: 30.0`, `strategic_swing: 0.0` 추가
- `risk/manager.py`: `defensive_strategies` 실제 전략명으로 수정 (`mean_reversion` 등 미사용 → `rsi2_reversal`, `core_holding`)

## 2026-03-13 (4차) — 코어홀딩 심층 코드+전략 리뷰 P0 2건 + P1 8건 수정 (8개 파일)

### P0 수정 (2건)
- `core_screener.py`: MA200 rolling 계산 수정 — 고정 MA200 대신 각 날짜별 rolling MA200으로 비교 (ma200_below_days 정확도)
- `kis_kr.py`: `fid_org_adj_prc: "0"→"1"` 수정주가 반영 (액면분할/무상증자 종목 MA200·수익률 왜곡 해결)

### P1 수정 (8건)
- `batch_analyzer.py`: 코어 매수 시그널 strength STRONG→NORMAL (1.5x 곱연산으로 2종목만 도달하는 문제 해결)
- `exit_manager.py`: 코어홀딩 본전보호 활성화 경로 추가 (is_core=True → trailing_activate_pct 도달 시 직접 활성화)
- `config.py`: evolved_overrides `exit_manager` → `kr.exit_manager` 동시 머지 추가
- `kr_scheduler.py`: 코어 리밸런싱 첫 윈도우 09:01→09:05 (기존 배치 실행과 시간 충돌 방지)
- `risk/manager.py`: max_positions에서 코어 포지션 제외 — 코어/단기 슬롯 경쟁 해소
- `core_screener.py`: 펀더멘탈 배당 중립 3→5점 (만점 30 달성 가능), StockMaster 장애 로그 ERROR 격상
- `core_screener.py`: `_score_trend`/`_score_momentum` 서브스코어 클램프 추가 (30/20점 상한)
- `types.py`: strategy_allocation에 strategic_swing 키 추가 (US SEPA cap 적용 가능)

## 2026-03-13 (3차) — 코어홀딩 최종 리뷰 P0/P1 6건 수정 (4개 파일)

- `batch_analyzer.py`: MA200 이탈 1일→연속 N일 체크, remaining_slots 음수 방어
- `batch_analyzer.py`: replace_threshold 1:1 매칭(과다 매도 방지), bool 반환
- `core_screener.py`: ma200_below_days 지표 추가, 수급 실패 시 중립 4점
- `kr_scheduler.py`: 리밸런싱 반환값 기반 재시도
- `types.py`: strategy_allocation default_factory에 core_holding 추가

## 2026-03-13 (2차) — 코어홀딩 P0/P1 버그 20건 일괄 수정 (9개 파일)

### P0 수정 (7건)
- `batch_analyzer.py`: remaining_slots 교체 매도 반영 (매도 후 빈 슬롯에 매수 가능)
- `batch_analyzer.py`: replace_threshold(+15점 교체)/ma200_break_days(MA200 이탈) 구현
- `core_screener.py`: 펀더멘탈 스코어 8→30점 확장 (ROE추정, EPS>0, 시총순위, PBR구간)
- `core_screener.py`: fetch_batch_valuations 30건→배치루프, 수급 순차→병렬 처리
- `config.py`: evolved_overrides risk_config→kr.risk 동시 머지 (전략배분 미적용 해결)
- `data_collector.py`: AppConfig 객체 접근 수정 (isinstance dict→hasattr trading)

### P1 수정 (13건)
- `core_holding.py`: stop_price 15% 하드코딩→config.stop_loss_pct, exc_info 추가
- `exit_manager.py`: stale_high is_core 가드, 코어 파라미터 영속화+복원
- `core_screener.py`: truthy패턴(or 0), 수급점수역전, 미사용코드, PER필터 수정
- `dashboard.js`: 예산 30% 하드코딩→서버 alloc_pct
- `kr_scheduler.py`: 리밸런싱 재시도 윈도우(09:01/09:30/10:00), 독스트링 수정
- `sse.py`: core_holdings 주기 10→30초

## 2026-03-13 — 코어홀딩 전체 흐름 검증 + P0/P1 수정 (7개 파일)

### P0 수정 (3건)
- **`src/strategies/exit_manager.py`**
  - `trailing_activate_pct` 포지션별 오버라이드 추가 (PositionExitState 필드 + register_position 파라미터 + update_price에서 사용). 코어 10%로 설정되나 글로벌 5%가 적용되던 문제 해결
  - 횡보 조기 청산(`stale_exit_days`)에 `not state.is_core` 가드 추가. 코어 포지션 5영업일 후 전량 청산 방지
  - 코어 포지션 ATR 동적 손절 비활성화 (`is_core`일 때 dynamic_stop 계산 건너뛰기). 15% 고정 손절이 6~7% ATR로 덮어씌워지던 문제 해결
- **`src/core/engine.py`** — `strategy_position_pct`에 `CORE_HOLDING: 10.0` 추가 (30%예산÷3종목). 25% 폴백으로 과대 사이징 방지

### P1 수정 (5건)
- **`src/core/batch_analyzer.py`** — `execute_core_rebalance()` 빈 슬롯만 매수 (교체 매도 미체결 상태에서 매수 시도 방지)
- **`src/schedulers/kr_scheduler.py`** — 08:20 불필요 스캔 제거 (09:01이 독립적으로 스캔하므로 API 2회 호출 낭비 해소)
- **`src/dashboard/static/js/dashboard.js`** — `applyMarketFilter()`에 코어홀딩 섹션 추가 (US 필터 시 숨김)
- **`src/dashboard/data_collector.py`** — budget 30%/max_positions 3 하드코딩 → 설정에서 읽도록 변경, batch_analyzer 중복 선언 정리
- **3개 register_position call site** — `trailing_activate_pct` 파라미터 전달 추가 (kr_scheduler.py ×2, run_trader.py ×1)

## 2026-03-13 — 코어홀딩 P0/P1 버그 수정 (4개 파일)

### P0 수정 (5건)
- **`src/signals/screener/core_screener.py`** — 전면 재작성
  - `StockMaster.get_all_stocks()` → `get_top_stocks(limit=150)` 사용 (기존 메서드 존재하지 않음)
  - `KISMarketData.get_market_cap_top()` 제거 → `fetch_batch_valuations()` 사용
  - `broker.get_daily_candles()` → `broker.get_daily_prices(symbol, days=250)` 사용
  - `KISMarketData.get_daily_prices()` 폴백 제거 (해당 메서드 없음)
  - dead ternary (`_get_daily_candles_sync` 분기) 제거 (P1 #7)
  - 수급 데이터 별도 `_enrich_supply_demand()` 메서드로 분리 (`fetch_stock_investor_daily()` 사용)
- **`src/schedulers/kr_scheduler.py`** — 2개 `register_position()` call site에 `is_core`/`max_holding_days` 전달 추가
- **`scripts/run_trader.py`** — 1개 `register_position()` call site에 `is_core`/`max_holding_days` 전달 추가

### P1 수정 (2건)
- **`src/signals/screener/core_screener.py`** — PBR 스코어링 순서 수정 (pbr<3 → 3점, pbr<5 → 2점, 좁은 범위 먼저)
- **`src/core/batch_analyzer.py`** — `execute_core_rebalance()`: 스캔에 포함되지 않은 종목은 유지 (스캔 실패 ≠ 기본 필터 미달)

## 2026-03-13 — KR 코어홀딩(Core Holding) 중장기 전략 구현 (17개 파일)

### 신규 파일 (2개)
- **`src/strategies/kr/core_holding.py`** — CoreHoldingStrategy (배치 시그널 생성, 100점 스코어링)
- **`src/signals/screener/core_screener.py`** — CoreScreener (대형주 유니버스→지표→스코어링)

### 핵심 변경
- **`src/core/types.py`** — `StrategyType.CORE_HOLDING`, `TimeHorizon.MEDIUM_TERM` 추가
- **`src/strategies/exit_manager.py`** — `PositionExitState`에 `is_core`/`max_holding_days` 추가, ratio=0 분할익절 비활성화 가드, `apply_regime_params()` 코어 포지션 스킵, 포지션별 max_holding_days 우선 적용
- **`config/default.yml`** — `kr.strategies.core_holding` 섹션 추가, `max_positions` 5→8, `strategy_allocation`에 `core_holding: 30.0`
- **`config/evolved_overrides.yml`** — `strategy_allocation` 재조정 (core_holding 30%, sepa 42%, rsi2 17.5%, theme 7%, gap 3.5%), `max_positions` 8
- **`scripts/run_trader.py`** — `_strategy_exit_params`에 core_holding 엔트리 추가 (SL 15%, TS 8%, 분할익절 비활성화), BatchAnalyzer에 core_holding config 전달
- **`src/core/batch_analyzer.py`** — 코어홀딩 전략/스크리너 초기화, `run_core_scan()`, `execute_core_rebalance()` 메서드 추가
- **`src/schedulers/kr_scheduler.py`** — `run_core_rebalance_scheduler()` 월초 리밸런싱 태스크 추가

### 대시보드
- **`src/dashboard/data_collector.py`** — `get_core_holdings()` 메서드 (코어 포지션, 요약, 리밸런싱 일정)
- **`src/dashboard/kr_api.py`** — `/api/core-holdings` GET 라우트
- **`src/dashboard/sse.py`** — `core_holdings` 이벤트 (10초 주기)
- **`src/dashboard/static/js/common.js`** — SSE eventTypes에 `core_holdings` 추가
- **`src/dashboard/templates/index.html`** — 코어홀딩 카드형 섹션 (KR 포지션 위)
- **`src/dashboard/static/js/dashboard.js`** — `renderCoreHoldings()` 함수 (카드형 레이아웃, 빈 슬롯, 비중 바)

### 설계 요약
- 전체 자본의 30%(~690만), 최대 3종목, 월 1회 리밸런싱
- 분할 익절 비활성화, 손절 -15%, 트레일링 고점 -8% (활성화: +10%)
- 시총 5000억+, 주가 5000원+, MA200 위, PER>0 필터
- ExitManager 코어 포지션: 레짐 오버라이드 제외, 보유기간 무제한
- 교체: 재스코어 < 55 또는 수익률 -10% 시 리밸런싱 매도

---

## 2026-03-13 — 2차 전체 코드 리뷰 + 전략 리뷰 일괄 수정 (19개 파일)

### P0 코드 수정 (5건)

- **`execution/broker/base.py:138`** — `from src.utils...` 절대 import → `from ...utils...` 상대 import (ModuleNotFoundError 방지)
- **`core/engine.py:1221`** — BUY 주문 `event.strategy.value` None 방어 누락 → `if event.strategy else "unknown"` 추가
- **`data/providers/kis_market_data.py:427`** — 캐시 타임스탬프 `time.time()`→`datetime.now()` (타입 불일치 TypeError 방지)
- **`core/engine.py:1134`** — `now` 변수 섀도잉 → `cash_warn_now` 분리 (stale 쿨다운 방지)
- **`scripts/futures_monitor.py:285`** — deprecated `asyncio.get_event_loop()` → `get_running_loop()`

### P1 코드 수정 (12건)

- **`core/evolution/daily_reviewer.py:186-187`** — `round(float(pnl))` 제거 (US $0.50 소수점 손익 보존)
- **`core/engine.py:1348`** — `event.quantity=None` 시 경고 로그 + pending 전체 해제 (영구 잠금 방지)
- **`core/engine.py:1337`** — Fill 폴백 생성 시 `strategy` 메타데이터 전달 추가
- **`core/engine.py:1036`** — `time_val` 중복 계산 삭제 (1001행과 중복)
- **`core/evolution/strategy_evolver.py:286`** — `_save_state()` try/except 래핑 (디스크 풀 시 크래시 방지)
- **`signals/screener/us_screener.py:344`** — RSI 계산 SMA→Wilder's Smoothing 교체 (전략 모듈과 일관성)
- **`strategies/kr/theme_chasing.py:187,195`** — ThemeInfo 객체 `.get()` 호출 전 `isinstance(dict)` 타입 체크
- **`data/feeds/kis_websocket.py:258`** — `create_task` fire-and-forget → `_rebuild_task` 인스턴스 변수 + done_callback
- **`strategies/us/sepa_trend.py:68`** — `sepa_pass += 0.5` → `+= 1` (int/float 혼합 방지)
- **`dashboard/kr_api.py`** — Yahoo Finance `ClientSession` 매 호출 생성 → 함수 레벨 1회 생성/재사용
- **`dashboard/sse.py`** — SSE `_http_session` lazy 생성/재사용 + `stop()` async 전환
- **`dashboard/server.py:148`** — `sse_manager.stop()` → `await sse_manager.stop()` (async 호환)

### P0 전략 수정 (3건)

| 항목 | 변경 전 | 변경 후 | 파일 |
|------|--------|--------|------|
| KR exit second/third_exit_pct | 10%/12% | 15%/25% | `default.yml` (코드 기본값 동기화) |
| KR min_stop_pct | 2.5% | 3.5% | `evolved_overrides.yml` (whipsaw 방지) |
| KR max_positions | 7(evolved)/10(default) | 5/5 | 양쪽 동기화 (자본 대비 현실적) |

### P1 전략 수정 (8건)

| 항목 | 변경 전 | 변경 후 | 파일 |
|------|--------|--------|------|
| KR 모멘텀 stop/tp/trailing | 2%/5%/1.5% | 5%/15%/3% | `kr/momentum.py` (ExitManager 정렬) |
| 테마추종 stop_loss | 2.5% | 3.5% | `evolved_overrides.yml` |
| US 모멘텀 min_score | 50 | 65 | `default.yml` |
| US 어닝스 stop_loss | 8.0% | 5.5% | `default.yml` |
| 진화 stop 하한 | 1.5% | 3.0% | `strategy_evolver.py` |
| 갭앤고 entry_end_time | 11:30 | 10:30 | `gap_and_go.py` |
| SEPA T-2 min_score 하한 | 45 | 50 | `sepa_trend.py` |
| trending_bear stop | 2.5% | 3.5% | `exit_manager.py` |

---

## 2026-03-11 — 전체 코드 리뷰 + 전략 리뷰 일괄 수정 (22개 파일)

### P0 코드 수정 (치명적)

**`src/strategies/exit_manager.py`** — `or` 금지 패턴 전면 교체 (16곳)
- `first/second/third_exit_pct or config` → `is not None` 패턴 (분할 익절 0.0 무시 방지)
- `dynamic_stop_pct or stop_loss_pct or config` → 3단 `is not None` 체인 (손절률)
- `trailing_stop_pct or config` → `is not None` (트레일링)
- `current_price or avg_price` → `is not None and > 0` (고점 추적 오동작 방지)
- `atr_pct or 2.0` → `is not None` (ATR 기본값)
- `initial_quantity` 0 falsy → `is not None` (재시작 정합성)
- ATR 승수 `* 1.5` 하드코딩 → `ExitConfig.atr_trailing_multiplier` 필드

**`src/risk/manager.py`** — 손절/익절 0.0 falsy 방지
- `if position.stop_loss and ...` → `is not None and ...` (3곳)
- `can_open_position()` 일일 손실: `daily_pnl` → `effective_daily_pnl` (미실현 포함)

**`src/utils/telegram.py`** — 이벤트 루프 내 `asyncio.run()` 충돌 수정
- `send_sync/send_alert_sync`: 실행 중 루프 감지 → `create_task()` / `asyncio.run()` 분기

**deprecated `asyncio.get_event_loop()`** → `get_running_loop()` 교체
- `stock_master.py`, `kr_scheduler.py`, `batch_analyzer.py`

**`scripts/run_trader.py`** — fire-and-forget Task 예외 소실 방지
- `create_task()` 반환값 저장 + `add_done_callback()`

**`src/schedulers/kr_scheduler.py`** — Decimal×float 혼합 방지
- `pnl_pct` 계산에 `float()` 명시 변환

### P1 코드 수정 (중요)

- **`engine.py`**: `on_market_data/on_theme` 반환값 `None` → `[]`, `or 0` 패턴 5곳 수정
- **`us_scheduler.py`**: bare `except Exception: pass` → 최소 로깅 (10곳), `or` 패턴 6곳
- **`kr_scheduler.py`**: `or` 금지 패턴 4곳 수정
- **`llm.py`**: `model or config` → `is not None` (빈 문자열 보호)
- **`data_collector.py`**: pykrx 최상단 import → lazy import
- **`us_screener.py`**: `scan_date: date = None` → `Optional[date]`
- **`swing_screener.py`**: `if ma200 and close` 금지 패턴 4곳 수정

### 전략 파라미터 조정

| 항목 | 변경 전 | 변경 후 | 파일 |
|------|--------|--------|------|
| KR 테마 max_change_pct | 12% | 8% | `theme_chasing.py` |
| US 모멘텀 min_breakout_pct | 0.3% | 1.0% | `default.yml` |
| US base_position_pct | 40% | 25% | `default.yml` |
| US max_position_pct | 50% | 35% | `default.yml` |
| KR max_positions_per_sector | 3 | 2 | `default.yml` |
| ranging 레짐 stop_loss | 3.0% | 4.0% | `exit_manager.py` |
| ranging 레짐 trailing_stop | 2.0% | 2.5% | `exit_manager.py` |
| 진화 최소 거래 수 | 5건 | 10건 | `strategy_evolver.py` |
| 진화 평가 기간 | 3일 | 5일 | `strategy_evolver.py` |

### 전략 코드 수정

- **`us/momentum.py`**: RS Ranking 감점을 min_score 체크 이전으로 이동
- **`kr/sepa_trend.py`**: 적자(PER<0) -5점, 고PBR(>10) -3점 감점 추가
- **`kr/gap_and_go.py`**: Decimal vs int 비교 → `Decimal(str(...))` 명시
- **`kr/momentum.py`**: float vs int 비교 → `float(...)` 명시
- **`kr/sepa_trend.py`, `kr/rsi2_reversal.py`**: `or 0` 금지 패턴 8곳 수정

---

## 2026-03-11 — 대시보드 전광판 US 지수 표시 수정

**`src/dashboard/sse.py`**
- `import aiohttp` 누락 수정 — `from aiohttp import web`만 있어 `aiohttp.ClientSession`/`ClientTimeout` NameError 발생
- Yahoo Finance API 호출이 silent fail → US 지수(S&P500, NASDAQ, DOW) 전광판 미표시 원인
- 수정 후 KOSPI, KOSDAQ, S&P500, NASDAQ, DOW, 개별주 모두 정상 표시

---

## 2026-03-11 — fetch_index_price TR 수정 (commit `edd809b`)

`fetch_index_price()`에서 잘못된 TR 사용 수정:
- `FHKUP03500100` → **`FHPUP02100000`** (업종지수 현재가 API)
- `FID_COND_MRKT_DIV_CODE="U"` = 업종(業種) 코드, US시장 코드가 아님
- KOSPI `0001` / KOSDAQ `1001` 모두 실시간 정상 반환 확인

---

## 2026-03-11 — 재시작 익절 미실행 버그 수정 + 대시보드 지수 실시간화 (commit `2b1b36a`)

### 문제
봇 재시작 시 분할 익절 stage가 파일에 먼저 기록된 뒤 주문/체결 이전에 종료되면,
다음 기동 시 stage=FIRST(혹은 그 이상)지만 실제 매도는 없는 불일치 상태 발생.
→ 1차 익절 등 이전 단계가 영구 스킵됨.

### 핵심 수정 — ExitManager pending_stage 패턴

**`src/strategies/exit_manager.py`**

- **`pending_stage` 필드 추가** (`PositionExitState`): fill 확인 전 임시 목표 stage 보관.
  파일에 저장 안 함 → 재시작 시 None → current_stage=NONE → 1차 익절 자동 재발행.
- **`update_price()`**: `state.current_stage = ExitStage.FIRST` 대신 `state.pending_stage = ExitStage.FIRST`.
  stage가 파일에 저장되는 시점을 fill 이후로 이연.
- **`on_fill()`**: fill 확인 후 `pending_stage → current_stage` 승격. stage advance의 유일한 지점.
- **`rollback_stage()`**: pending_stage 먼저 클리어 (fill 미수신). 없으면 current_stage 한 단계 롤백 (레거시).

### 재시작 정합성 검증 (initial_qty)

- **`_persist_states()`**: `initial_qty` 추가 저장.
  - stage=NONE: 현재 수량 기록 (최초 진입 수량).
  - stage>NONE: 기존 파일 값 보존 (부분 매도 후 재시작 시 post-sell qty 덮어쓰기 방지).
- **`register_position()`**: 파일의 `initial_qty` 로드 후 정합성 검증.
  `stage≠NONE AND KIS_qty > expected_after_1st` → stage NONE 리셋 → 자동 재발행.

### 대시보드 지수 실시간화

**`src/data/providers/kis_market_data.py`**
- `fetch_index_price(index_code)` 추가: KIS `FHKUP03500100` KOSPI(0001)/KOSDAQ(1001) 실시간 조회.
  10초 캐시, 실패 시 Yahoo Finance 폴백.

**`src/dashboard/sse.py`**
- `_fetch_market_indices()` 추가: KIS 실시간 → Yahoo Finance 폴백 (5종목 통합).
  결과를 `/api/market/indices` HTTP 캐시와 동기화.
- 브로드캐스트 루프에 `market_indices` 이벤트 추가 (10초 주기 push).

**`src/dashboard/static/js/common.js`**
- `SSEClient` 이벤트 타입에 `market_indices` 추가.
- `_applyTickerData()` 공통 함수 분리 (SSE/HTTP 폴링 공유).
- `fetchNavIndices()` 폴링 주기: 30s → 60s (SSE가 주채널).

**`src/dashboard/kr_api.py`**
- `/api/market/indices` HTTP 캐시 TTL: 30s → 10s.

---

## 2026-03-11 — SEPA 코어+트레이더 청산 구조 + 추세 무효화 시간 스탑

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `src/strategies/exit_manager.py` | 전략별 분할 비율(ratio) 지원 + 신고가 실패 시간 스탑(stale_high_days) 추가 |
| `scripts/run_trader.py` | SEPA 코어+트레이더 프로필 + sync_detected 보수적 리스크 프로필 |
| `src/schedulers/kr_scheduler.py` | 체결/동기화 시 전략별 ratio/stale_high_days 파라미터 전달 |
| `src/schedulers/us_scheduler.py` | sync 포지션 등록 시 보수적 리스크 파라미터 적용 |

### 상세

**1. SEPA 코어+트레이더 구조 (큰 추세 수익 극대화)**
- 기존: 1차(30%) → 2차(50%) → 3차(50%) = 원래 수량의 ~82%가 12% 이전 청산
- 변경: 1차(20%) → 2차(25%) → 3차(25%) = ~42%만 고정 TP로 청산, 나머지 코어는 트레일링
- 3차 익절 목표: 12% → 15%로 상향
- PositionExitState에 전략별 `first/second/third_exit_ratio` 필드 추가

**2. 신고가 실패 시간 스탑 (추세 무효화 감지)**
- ExitConfig에 `stale_high_days`, `stale_high_min_pnl_pct` 추가
- PositionExitState에 `last_new_high_date`, `stale_high_days` 추가
- SEPA: 3영업일 신고가 갱신 실패 + PnL < 3% → 전량 청산
- 기회비용 절감: 장기 방치 손실 방지

**3. sync_detected 보수적 리스크 (회피 패턴 방지)**
- `_sync` 전략 프로필 신설: SL=3%, TS=2%, TP1=3%/TP2=5%/TP3=8%
- sync 포지션은 2영업일 신고가 실패 시 즉시 청산
- KR/US 동기화 경로 모두 적용

---

## 2026-03-10 — RS Ranking pykrx → yfinance 전환

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `src/signals/screener/kr_screener.py` | `_apply_rs_ranking_bonus`: pykrx `get_index_ohlcv` → yfinance `^KS11` |

### 상세

**pykrx `get_index_ohlcv` KeyError: '지수명'**
- 원인: KRX 웹사이트 데이터 형식 변경 → pykrx 1.2.4 내부 `IndexTicker.get_name()` 실패
- 영향: 5분마다 `[Screener] RS Ranking 보너스 오류 (무시): '지수명'` 반복 (하루 200회+)
- 수정: KOSPI 벤치마크 조회를 yfinance `^KS11`로 전환, MultiIndex 컬럼 처리 추가
- pykrx는 다른 용도(종목 마스터 등)에서 여전히 사용 중이나 index OHLCV는 yfinance로 대체

---

## 2026-03-10 — US entry_time DB 복원 + 횡보 종목 조기 청산

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `scripts/run_trader.py` | US 포지션 entry_time을 trades 테이블에서 복원 (datetime.now() → 실제 매수 시점) |

### 상세

**US entry_time 재시작 시 리셋 문제**
- 기존: `_initialize_us`에서 `entry_time=datetime.now()` → 매번 보유기간 0일로 초기화
- 수정: TradeStorage 초기화 후 DB(trades 테이블)에서 실제 매수 시점 복원
- KR과 동일 패턴 (`_restore_position_metadata` 방식)
- 효과: 보유기간 초과 청산 + 횡보 청산이 재시작 후에도 정상 동작

---

## 2026-03-10 — 횡보 종목 조기 청산 로직 추가

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `src/strategies/exit_manager.py` | `stale_exit_days` / `stale_exit_pnl_pct` 설정 + 횡보 청산 로직 |
| `config/default.yml` | KR: 5영업일/±2%, US: 7영업일/±3% 기본값 |

### 상세

**횡보 조기 청산**
- 조건: N영업일 이상 보유 & |수익률| < X% & 1차 익절 전(stage=NONE)
- KR: 5영업일 보유 & ±2% 이내 → 전량 매도
- US: 7영업일 보유 & ±3% 이내 → 전량 매도
- 1차 익절 완료 후에는 적용 안 됨 (수익 중인 포지션 보호)
- 기존 보유기간 초과(KR 10일/US 20일)와 손절은 별도로 동작
- `evolved_overrides.yml`에서 오버라이드 가능

---

## 2026-03-10 — US 미체결 주문 타임아웃 누수 수정

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `src/schedulers/us_scheduler.py` | `_check_orders` history 비어있을 때 즉시 return 제거 → 타임아웃 항상 체크 |
| `src/schedulers/us_scheduler.py` | pending 타임아웃 시 매도 stage 롤백 + 시장가 재시도 로직 추가 |
| `src/schedulers/us_scheduler.py` | `_recover_pending_orders` 고아 주문 감지/취소 + nccs 폴백 추가 |
| `src/execution/broker/kis_us.py` | `get_outstanding_orders()` 미체결 전용 API (inquire-nccs) 추가 |
| `src/execution/broker/kis_us.py` | `get_order_history` output1 비어있을 때 응답 키 디버그 로깅 |

### 상세

**P0: _check_orders history 빈 결과 시 pending 영구 잔류**
- `get_order_history()`가 빈 결과 반환 시 `if not history: return`으로 즉시 종료
- 이후 모든 타임아웃 로직(매도 2분, 매수 10분, 부분체결, 시장가 폴백)에 도달 불가
- 수정: `history = history or []`로 처리, 빈 history에서도 pending 타임아웃 체크 진행

**P1: 매수 주문 포트폴리오 기반 체결 감지**
- 매수 pending인데 포지션에 이미 존재 → 체결로 간주하여 pending 즉시 정리
- 30초 유예 후 감지 (포트폴리오 동기화 시차 고려)

**P1: 매도 타임아웃 시 stage 롤백 누락**
- 매도 pending이 타임아웃/취소로 정리될 때 ExitManager stage 롤백 미호출
- 수정: `rollback_stage()` 호출 + 정규장에서 시장가 재주문

**P1: 고아 주문 감지 부재 (재시작 시)**
- `_recover_pending_orders`에서 고아 매도 주문 발견 시 취소 + stage 롤백
- `inquire-ccnl` 빈 결과 시 `inquire-nccs` (TTTS3018R) 미체결 전용 API 폴백

---

## 2026-03-09 — 전체 코드 리뷰 P1 잔여 이슈 8건 수정

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `src/strategies/exit_manager.py` | 보유기간 달력일→영업일 변환 + `_count_business_days()` 메서드 추가 |
| `src/schedulers/kr_scheduler.py` | 매도 체결 시 `exit_manager.on_fill()` 호출 추가 (remaining_quantity 즉시 갱신) |
| `src/schedulers/us_scheduler.py` | 매도 체결 시 `on_fill()` 호출 + exit_check_loop stage 복원 전 대기 |
| `src/data/feeds/kis_us_price_ws.py` | approval_key 무효화 감지 (즉시 끊김 3회) + backoff 리셋 조건 수정 |
| `scripts/run_trader.py` | `_USEngineBundle._running = True`로 통일 |
| `src/risk/manager.py` | `_consecutive_losses` 재시작 시 daily_stats에서 복원 |
| `src/dashboard/static/js/common.js` | SSE eventTypes에서 미전송 `health_checks` 제거 |

### 상세

**P1-1: on_fill 미호출 → remaining_quantity 30초 지연 문제**
- KR: 매도 체결(fill_check) 시 `exit_manager.on_fill()` 즉시 호출
- US: 매도 체결(_check_orders) 시 `on_fill()` 호출 (on_position_closed 전)
- 효과: 분할 매도 후 다음 update_price까지 중복 시그널 방지

**P1-3: 보유기간 달력일→영업일**
- KR: `is_kr_market_holiday()` 사용 (주말+공휴일 제외)
- US: 주말 제외 (exchange_calendars 의존성 회피)

**P1-6: US exit_check_loop stage 복원 전 실행 방지**
- `_exit_stages_restored` 플래그 확인, 미복원 시 5초 대기 후 continue

**P1-7+8: US WS approval_key 무효화 감지 + backoff 수정**
- KR WS와 동일 패턴: 메시지 0개 수신 후 3회 연속 즉시 끊김 감지 → 키 초기화
- backoff 리셋: 메시지 수신 성공 시에만 BASE로 리셋 (비정상 종료 시 지수 백오프 유지)

**P1-9: _USEngineBundle running 불일치**
- `_running = False` → `_running = True`로 수정 (running과 동일)

**P1-11: _consecutive_losses 재시작 미복원**
- `_load_daily_stats()`에서 `daily_stats.consecutive_losses` → `_consecutive_losses` 동기화

**P1-12: SSE health_checks 미전송 이벤트 정리**
- common.js eventTypes에서 제거 (REST 폴링으로 정상 동작)

## 2026-03-09 — 전체 코드 리뷰 P0/P1 이슈 수정

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `src/schedulers/us_scheduler.py` | P0: `_execute_exit` 반환값(bool) 추가 — 매도 실패 시 stage 롤백 + ExitManager 폴백 허용 |
| `src/strategies/exit_manager.py` | P1: `rollback_stage()`에 `_persist_states()` 추가, `remove_position()`에 영속화+_persisted 정리 추가 |
| `src/schedulers/kr_scheduler.py` | P1: 유령 포지션 제거 시 `_states.pop()` → `remove_position()` 호출로 변경 (영속화 포함) |
| `src/analytics/daily_report.py` | P0: 야간선물 dict 키 안전 접근 (`nf["key"]` → `nf.get("key")`) |

### 상세

**P0-1: US 매도 주문 실패 시 ExitManager stage 롤백 누락**
- 문제: `_execute_exit` 실패 시 stage만 올라가고 실제 매도 안 됨 → 해당 익절 단계 영구 건너뜀
- 수정: 실패 시 `rollback_stage()` 호출 + `return False`

**P0-2: US 전략 exit 실패 시 ExitManager 폴백 누락**
- 문제: `strategy_exit_attempted=True`인데 주문 실패 → 손절/ExitManager 체크 모두 스킵
- 수정: `_execute_exit` 반환값으로 실제 성공 여부 판단, 실패 시 ExitManager 폴백

**P0-3: 야간선물 dict KeyError**
- 문제: `nf["price"]`, `nf["change_pct"]` 직접 접근 → 키 누락 시 레포트 전체 실패
- 수정: `nf.get()` 패턴으로 안전 접근, None 시 조기 반환

**P1-2: rollback_stage 영속화 누락**
- 문제: 롤백 후 재시작 시 롤백 전 stage가 복원됨
- 수정: `_persist_states()` 호출 추가

**P1-5: 유령 포지션 정리 불완전**
- 문제: KR `_states.pop()` 직접 사용 → `_entry_times`, `_persisted`, stage 파일 미정리
- 수정: `remove_position()` 호출로 통일 (영속화 포함)

## 2026-03-09 — 대시보드 성과+자산 탭 통합

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `src/dashboard/templates/performance.html` | 성과+자산 탭 통합 레이아웃 (6 요약카드 + 총자산 차트 + 전략/청산 분석 + 일별 히스토리 + KR/US 비교) |
| `src/dashboard/static/js/performance.js` | 통합 JS (equity.js 기능 흡수: 일별 포지션 확장, KR/US 비교 차트/테이블) |
| `src/dashboard/server.py` | `/equity` → `/performance` 리다이렉트 |
| `src/dashboard/templates/*.html` (7개) | 네비게이션에서 "자산" 링크 제거 (8탭→7탭) |
| `src/dashboard/templates/equity.html` | **삭제** |
| `src/dashboard/static/js/equity.js` | **삭제** |

### 상세

**성과 탭 통합 레이아웃**
- ① 6개 요약 카드: 총자산, 기간수익률, MDD, 거래수, 승률, PF
- ② 총자산 추이 차트 (Plotly, 일별 손익 바 포함)
- ③ 전략별 승률/거래수 차트 + 청산유형별 평균수익률 차트
- ④ 전략별 성과 테이블
- ⑤ 일별 히스토리 테이블 (expandable 포지션 상세)
- ⑥ KR/US 비교 (수익률 차트 + 일별 대조 테이블)
- 기간 탭: 1주/1개월/3개월/전체
- 마켓 필터: 통합/국내/미국

**네비 정리**
- "자산" 탭 제거, `/equity` 접속 시 `/performance`로 자동 리다이렉트
- 7개 탭: 실시간 → 거래 → 성과 → 테마 → 복기 → 엔진 → 설정

## 2026-03-09 — 텔레그램 아침 레포트에 KOSPI200 야간선물 등락률 추가

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `src/analytics/daily_report.py` | 07:00 US 마감 레포트에 야간선물 섹션 추가 + 08:00 아침 레포트 US 요약에 1줄 추가 |

### 상세

**07:00 미국증시 마감 레포트 (`generate_us_market_report`)**
- 주요 지수 섹션 바로 뒤에 "■ KOSPI200 야간선물" 섹션 추가
- `get_night_futures_quote()` 호출 → `🔼 +1.23% (345.67pt) 강세` 형태 표시
- 조회 실패 시 해당 섹션 skip (나머지 레포트 정상 발송)

**08:00 아침 레포트 (`_fetch_us_market_summary`)**
- US 시장 요약 끝에 `KOSPI200 야간선물 ▲1.23%` 1줄 추가
- 조회 실패 시 skip

**헬퍼 메서드 추가**
- `_get_night_futures_quote()`: KISMarketData 인스턴스 획득 + 야간선물 시세 조회
- `_fetch_night_futures_section()`: 07:00 레포트용 HTML 포맷 섹션 생성

## 2026-03-09 — ExitManager 분할 익절 로직 개선 (3건)

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `src/strategies/exit_manager.py` | ATR트레일링 조기 전량 청산 방지 + 재시작 시 고점 보정 + max_holding_days config 주입 |

### 상세

**P1: ATR트레일링 분할 익절 전 조기 전량 청산 방지**
- 문제: breakeven 활성화 후 ATR트레일링이 stage에 관계없이 전량 매도 → 1차 익절 직후 2차/3차 기회 소멸
- 사례: 삼성중공업 09:06 1차 익절(60주) → 09:15 ATR트레일링 전량 청산(142주), 9분 만에 분할 종료
- 수정: THIRD/TRAILING stage에서만 ATR트레일링 전량 매도, FIRST/SECOND에서는 고점을 현재가로 리셋하여 분할 익절 우선

**P1: 재시작 시 highest_price 과도 괴리 보정**
- 문제: 저장된 고점이 현재가보다 5% 초과 높으면 첫 가격 업데이트에서 즉시 트레일링 발동
- 수정: register_position() 복원 시 괴리 5% 초과면 현재가로 리셋 + WARNING 로그

**P2: max_holding_days config 주입**
- 문제: ExitManager._max_holding_days가 10일 하드코딩, 외부 설정 불가
- 수정: ExitConfig.max_holding_days 필드 추가, config에서 주입 가능

## 2026-03-08 — 엔진 탭 대시보드 구현

### 개요
- 자가수정 에이전트 상태 + 엔진 로그 + LLM 운영 루프를 통합 표시하는 "엔진" 탭 신규 추가
- 기존 7개 탭 → 8개 탭 (실시간/거래/성과/자산/테마/복기/**엔진**/설정)

### 신규 파일
| 파일 | 설명 |
|------|------|
| `src/dashboard/engine_api.py` | `/api/engine/*` REST API 6개 엔드포인트 |
| `src/dashboard/templates/engine.html` | 엔진 탭 HTML (5섹션 레이아웃) |
| `src/dashboard/static/js/engine.js` | API 호출 + 렌더링 + 자동 폴링 |

### 수정 파일
| 파일 | 변경 내용 |
|------|----------|
| `server.py` | engine_api import + `/engine` 라우트 + API 등록 |
| `index.html` | nav에 "엔진" 탭 추가 |
| `trades.html` | nav에 "엔진" 탭 추가 |
| `performance.html` | nav에 "엔진" 탭 추가 |
| `equity.html` | nav에 "엔진" 탭 추가 |
| `themes.html` | nav에 "엔진" 탭 추가 |
| `evolution.html` | nav에 "엔진" 탭 추가 |
| `settings.html` | nav에 "엔진" 탭 추가 |

### API 엔드포인트
| 엔드포인트 | 설명 |
|-----------|------|
| `GET /api/engine/healer/status` | self-healer 서비스 상태 (5초 캐시) |
| `GET /api/engine/healer/history` | 수정 이력 (최근 50건) |
| `GET /api/engine/logs` | 엔진 로그 (NOISE 필터, 레벨 화이트리스트) |
| `GET /api/engine/llm-regime` | LLM 레짐 분류 현황 |
| `GET /api/engine/daily-bias` | Daily Bias 보정값 |
| `GET /api/engine/false-negatives` | False Negative 분석 |

### 설계 문서
- `docs/engine-tab-design.md` 기반 구현
- P0 리뷰 반영: 비동기 subprocess, 입력 화이트리스트, 메모리 캐시

---

## 2026-03-08 — P0/P1 보안·안전성 패치 (코드 리뷰 후속)

### Batch 1: 보안 긴급 수정 (self-healer)
| 파일 | 이슈 | 수정 내용 |
|------|------|----------|
| `rollback.py` | P0-1: sudo 비밀번호 하드코딩 | `sudo -n` (NOPASSWD sudoers) 전환, 비밀번호 제거 |
| `rollback.py` | P0-3: proc.kill() 후 wait() 미호출 | 모든 kill() 후 wait() 추가, 좀비 프로세스 방지 |
| `rollback.py` | P0-4: re.compile(user_input) ReDoS | 정규식 → 단순 `in` 문자열 매칭 전환 |
| `healer_agent.py` | P0-2: --dangerously-skip-permissions | `--allowedTools` 화이트리스트 전환 (Read,Edit,Write,Glob,Grep + git/py_compile) |
| `healer_agent.py` | P0-2: git add -A 무차별 스테이징 | 프롬프트에서 수정 파일만 add 지시 (.env 등 방지) |
| `error_watcher.py` | P1-5: 동기 tail_journal 이벤트루프 블로킹 | `asyncio.create_subprocess_exec` + `async for` 비동기 전환 |
| `error_watcher.py` | P1-6: T3 무제한 LLM 호출 | `can_fix()` 일일 한도 체크 추가 |

### Batch 2: 거래 안전성 (kr_scheduler.py)
| 이슈 | 수정 내용 |
|------|----------|
| P0-5: LLM exit_today 무검증 SELL | 가격 데이터 검증 + 수익 3%+ 포지션은 ExitManager 위임 |
| P1-2: trailing_stop_pct None TypeError | None 시 기본값 3.0% 적용 |
| P1-3: Decimal/float 혼합 | `pos.entry_price` 등 None 체크를 `is not None`으로 통일 |

### Batch 3: 코드 품질
| 파일 | 이슈 | 수정 내용 |
|------|------|----------|
| `daily_reviewer.py` | P1-7: `current and suggested` 금지 패턴 | `is not None` 패턴으로 수정 |

### 인프라
- `/etc/sudoers.d/qwq-self-healer` NOPASSWD 규칙 설정 완료

---

## 2026-03-08 — 자가수정 에이전트 (Self-Healer) 구현
> `scripts/self_healer/` 전체 신규

### 개요
- journalctl 실시간 감시 → 오류 발생 시 Claude Code 자동 호출 → 코드 분석·수정·재배포
- 3티어 분류: T1(자동수정), T2(승인 후 배포), T3(분석만 보고)

### 신규 파일
| 파일 | 설명 |
|------|------|
| `error_watcher.py` | 메인 데몬 — journalctl tail + 패턴 매칭 + 디바운싱(30초) |
| `error_classifier.py` | 오류 분류 + 스택트레이스에서 파일/라인 추출 |
| `healer_agent.py` | Claude Code `--dangerously-skip-permissions -p` 호출 + 결과 파싱 |
| `rollback.py` | pre-fix 해시 저장 + 60초 검증 + git revert 자동 롤백 |
| `notifier.py` | 텔레그램 알림 (T1 완료/T2 승인/T3 보고) + 승인 폴링 |
| `patterns.yaml` | 오류 패턴 라이브러리 (NOISE 15개 + T1 10개 + T2 10개 + T3 10개) |
| `state.json` | 일일 수정 카운터 + 쿨다운 상태 |
| `qwq-self-healer.service` | systemd 서비스 파일 |

### 안전장치
- 하루 최대 3회 자동 수정, 수정 간 5분 쿨다운
- 수정 후 60초 모니터링 → 동일 오류 재발 시 자동 롤백
- T1 반복 3회 → T2 승격 (텔레그램 승인 필요)
- 프로세스 락 파일로 동시 실행 방지

---

## 2026-03-08 — LLM 운영 루프 고도화 (6개 기능 추가)
> `kr_scheduler.py`, `batch_analyzer.py`, `daily_reviewer.py`, `strategy_evolver.py`, `default.yml`

### 1. daily_bias.json 피드백 루프
- `DailyReviewer._save_daily_bias()`: 매일 20:30 LLM 리뷰 후 운영 바이어스 추출
- assessment, sepa/rsi2 score boost, avoid_entry_before, top_lesson 저장
- 익일 배치 스캔에서 자동 반영 (피드백 루프 단절 해소)

### 2. 08:10 LLM 시장 레짐 분류기
- `_run_llm_regime_classifier()`: US 마감 + KOSPI 5일/20일 + 전날 bias 기반
- Gemini Flash로 trending_bull/ranging/trending_bear/turning_point 분류
- `llm_regime_today.json` 저장 → 배치 스캔에서 전략 우선순위 반영

### 3. 배치 스캔 후 LLM 컨텍스트 필터
- `BatchAnalyzer._llm_rank_candidates()`: 배치 후보에 LLM 필터 적용
- regime → lead_strategy 기반 전략별 score 조정
- daily_bias → sepa/rsi2 score boost 적용
- 5개+ 후보 시 Gemini Flash 우선순위 재조정 (priority +3, exclude -8)

### 4. 15:00 포지션 LLM 종가 점검
- `_run_position_eod_llm_check()`: 장 마감 전 보유 포지션 LLM 판단
- action: exit_today → 즉시 SELL 시그널, tighten → 트레일링 -0.5%, hold → 유지
- 텔레그램 간단 보고

### 5. LLM Verify 재설계 (score 구간별 차등)
- 90점+ → 항상 LLM 검증
- 75~89점 → 거래대금 급증(vol_ratio≥2.0) OR 외인 순매수 시에만 검증
- 75점 미만 → LLM 검증 없음 (기존: 95점 이상만)

### 6. False Negative 분석 (주간)
- `_analyze_false_negatives()`: 주간 리밸런싱 시 놓친 폭등(+8%↑) 종목 분석
- pykrx 상승 종목 vs 배치 스캔 결과 비교 → LLM 패턴 분석
- `false_negative_patterns.json` 누적 저장

### 진화 로직 충돌 방지
- `StrategyEvolver` docstring에 daily_bias/regime/진화 우선순위 명시
- daily_bias는 일시적 score 보정(당일 한정), 진화는 영속적 변경 → 충돌 없음

### config 추가
- `kr.llm_ops`: 6개 기능 모두 on/off 가능 (기본: true)

---

## 2026-03-07 — KR 손익비 최적화 + 전광판 전탭 통합 + 진화 잠금
> `bda3986` | `evolved_overrides.yml`, `strategy_evolver.py`, `common.js`, `dashboard.js`

### 손익비(R:R) 파라미터 조정
- `base_position_pct`: 10% → **25%** (포지션 크기 복원, 수익 레버리지 확보)
- `trailing_activate_pct`: 2.5% → **5.0%** (1차 익절과 동일, 분할 익절 우선 보장)
- `trailing_stop_pct`: 2.5% → **3.0%** (noise 탈출 방지)
- `max_positions`: 10 → **7** (집중도 향상)

### 진화 잠금 시스템
- `strategy_evolver._locked_params`: 4개 파라미터 진화 대상 영구 제외
  - `base_position_pct`, `trailing_stop_pct`, `trailing_activate_pct`, `first_exit_pct`
- 규칙 기반 + LLM 기반 양쪽 모두에서 잠금 체크 적용
- 수동 분석 후에만 조정 가능 (실거래 데이터 축적 후 재평가)

### 전광판 전탭 통합
- `_tickerColor`, `_buildTickerHTML`, `fetchNavIndices` → `common.js`로 이관
- 모든 탭(거래내역, 성과분석, 테마 등)에서 실시간 전광판 30초 갱신
- 데이터 로드 전 숨김 → 로드 후 fade-in 효과

---

## 2026-03-07 — 구조적 한계 3종 극복 (시장 레짐 감지 + 신선도 할인)
> `fe35f32` | `swing_screener.py`, `sepa_trend.py`, `batch_analyzer.py`

### 1. KOSPI 기반 시장 레짐 감지 + 하락장 보호
- **`SwingScreener.get_market_regime()`**: KOSPI 5일/20일 변화율 기반 레짐 판단
  - `bear`: 5일≤-3% OR 20일≤-5% / `caution`: 5일≤-1.5% OR 20일≤-2.5%
  - `bull`: 5일≥+1% AND 20일≥0% / `neutral`: 그 외
- **`batch_analyzer._scan_and_build()`**: 레짐별 시그널 필터링
  - `bear`: SEPA/STRATEGIC_SWING 전면 차단, RSI2(score≥70)만 허용
  - `caution`: SEPA 기준 +10pt 상향
- **`execute_pending_signals()`**: 레짐별 강도/손절 조정
  - `bear`: SignalStrength.NORMAL (포지션 축소), 손절 -3.5% 타이트
  - `caution`: 손절 -2.5% 소폭 타이트
- **`monitor_positions()`**: 레짐별 트레일링 스탑 자동 조정
  - `bear`: 3%→2%, 활성화 5%→3% / `caution`: 2.5%/4% / 회복 시 자동 복구
- **아침 스캔 알림**: 레짐 이모지 (🔴BEAR/🟡CAUTION/🟢BULL) + 경고 메시지 포함

### 2. 전문가 패널 신선도 할인
- `created_at` 기반 days_old 계산
- `freshness = max(0.3, 1.0 - days_old / 14)` → Day0=100%, Day7=50%, Day14=30%
- Layer1 보너스에 freshness 곱셈 (최소 3pt 보장), reasons에 신선도 % 표시

### 3. 수급 데이터 신선도 추적 + LCI 할인
- `supply_data_age`: 0=당일KIS, 1=T-1pykrx, 2=캐시파일 → `candidate.indicators`에 저장
- `lci_discount = max(0.7, 1.0 - age * 0.15)` → T-1: 15% 할인, T-2: 30% 할인
- SEPA 점수 계산 시 LCI/수급 점수에 discount 적용

---

## 2026-03-07 — 오버레이 점수 SEPA/RSI2 최종 점수 반영
> `a682150` | `sepa_trend.py`, `rsi2_reversal.py`, `swing_screener.py`

### 구조 갭 수정
- **문제**: `swing_screener._apply_strategic_overlay`가 `candidate.score`에 overlay 가산하지만,
  `generate_batch_signals`에서 `_calculate_sepa_score()`로 **완전 재계산** → overlay 무시
  - 예: base=58 + VCP(+15) = 73 → 재계산 시 58 → min_score=60 탈락
- **수정**: overlay 합산값을 `candidate.indicators["overlay_bonus"]`에 저장
- **`sepa_trend._calculate_sepa_score`**: 마지막에 `overlay_bonus` 가산
- **`rsi2_reversal._calculate_rsi2_score`**: 동일 처리
- **효과**: 경계선 종목(score 55~65)에서 VCP/패널/수급 있으면 SEPA/RSI2 정상 포착

---

## 2026-03-07 — 전략 흐름 분석 후 버그 3종 수정 + 갭다운 필터 완화
> `d55c72f` | `kr_scheduler.py`, `batch_analyzer.py`, `engine.py`, `evolved_overrides.yml`

### Bug 1: RSI2 장중 탐지 무동작 (제거)
- `ScreenedStock`에 `indicators` 속성 없음 → 모든 종목에서 AttributeError → 완전 무동작
- RSI(2)는 일봉 전용 → 진입은 08:20 + 12:30 배치 스캔(SwingScreener)으로만 처리

### Bug 2: RSI2 exit `_check_exit_signal` 무동작 (이전)
- `ScreenedStock.indicators.rsi_2` 없음 → None 반환 → 청산 로직 미작동
- `batch_analyzer.monitor_positions`에 `_calc_rsi2_from_fdr()` 추가
  - FDR 30일 일봉 다운로드 후 Wilder's RSI(2) 계산 (동기 함수, `run_in_executor`)
  - RSI(2) > 70이면 청산 시그널 (30분마다 체크)

### Bug 3: STRATEGIC_SWING 포지션 크기 10% 폴백
- `engine.py strategy_position_pct` dict에 `STRATEGIC_SWING` 누락 → `base_position_pct=10%` 폴백
- 25% 추가 (복합 3계층 시그널이므로 SEPA와 동일 배분)

### 갭다운 필터 완화
- `evolved_overrides.yml gap_down_skip_pct: -2.0 → -3.5`
- 장 시작 -2~3% 오실레이션 후 반등하는 SEPA 강세 종목 포착

---

## 2026-03-07 — 주간 5% 달성 2단계 개선 + 스캔 확장
> `f5da22c`, `aba0626` | `kr_scheduler.py`, `batch_analyzer.py`, `config.py`, `strategy_evolver.py`

### RSI2 개선 (aba0626)
- 12:30 낮 추가 스캔: `run_morning_scan()` + `execute_pending_signals()` (장중 2번째 기회)
- RSI2 배치 스캔만 사용 (장중 탐지는 ScreenedStock 구조 제약으로 불가 — 이후 Bug1로 제거)

### 진화 시스템 보호 (f5da22c)
- `strategy_evolver`: `base_position_pct` 하한 5%→20% (진화 알고리즘 과보수화 방지)
- `strategy_evolver`: `daily_max_loss_pct` 상한 5%→8%
- `config.py`: `section_map`에 `batch` 추가 (evolved_overrides.batch 정상 적용)
- `strategy_limits`: sepa 3→5개, rsi2 3개 (config 이관)

---

## 2026-03-07 — A-3 revert + 2차 코드리뷰 버그 수정
> `5faf787`, `14c370c` | `engine.py`, `batch_analyzer.py`

### A-3 revert (5faf787)
- 진화 알고리즘이 `base_position_pct`를 10%로 보수화 → 하드코딩 dict 유지
- `CLAUDE.md` 기준값: SEPA 25%, RSI2 20%, STRATEGIC_SWING 25%
- `MOMENTUM_BREAKOUT: 0.0` 완전 차단 추가 (`return 0` 분기)

### 2차 코드리뷰 수정 (14c370c)
- KR fill signal_score 수정 (strategy 타입 기반 fallback)
- batch fallback: `MOMENTUM_BREAKOUT` → `SEPA_TREND` (비활성 전략 폴백)
- `strategy_limits` config 이관 완료

---

## 2026-03-07 — 코드레벨 리뷰 A-1~A-4 수정 + 거래·엔진 종합 개선
> `a943c23`, `28957c3` | `exit_manager.py`, `engine.py`, `batch_analyzer.py`, `evolved_overrides.yml`

### A-1: 1차 익절 수량 수정 (a943c23)
- `_check_partial_exit`: `original_quantity * first_exit_ratio` → `remaining_quantity` 기준으로 통일
- sync 복원 시 over-sell 위험 해소

### A-2: trailing/breakeven 순서 충돌 수정 (a943c23)
- `breakeven_activated` 후 `ExitStage.FIRST` 완료 전에는 본전 보호 미적용
- TNGX 조기청산(1차 익절 전 breakeven 조건 도달 즉시 청산) 원인 수정

### A-4: stage 리셋 조건 강화 (a943c23)
- qty 10% 이상 증가만 NONE 리셋 (소량 sync 오차 무시, US sync 이중 익절 방지)

### 거래·엔진 종합 개선 (28957c3)
- `evolved_overrides`: `momentum_breakout.enabled: false`, strategy_allocation 재배분
  (sepa_trend 60%, rsi2_reversal 25%, momentum_breakout 0%)
- 유령 포지션 6건 DB 정리 (018250, 034020×3, 004020, 024110 — 15일 경과)
- `_reconcile_ghost_us_trades`: exit_type 추론 로직 추가
- `_on_order_filled`: SYNC_ 중복 방지 (기존 entry UPDATE)
- LLM `complete_json`: Invalid JSON 1회 retry
- `Trade.holding_time`: max(0, delta) 음수 방지
- `max_positions`: 7→10

---

## 2026-03-07 — 야간 로그 분석 기반 6가지 안정성 개선
> `5dd61f1` | `run_trader.py`, `us_scheduler.py`, `kis_us.py`, `dart_checker.py`
- systemd MemoryMax 1G→3G, TimeoutStopSec 30→60 (OOM 연쇄 재시작 방지)
- `_stopped_today` 파일 영속화 (`~/.cache/ai_trader_us/stopped_today_YYYYMMDD.json`)
  → 재시작 후 손절/트레일링 청산 종목 즉시 재매수 방지 (TNGX 3사이클 반복 원인)
- `_order_fail_blacklist`: ETP미신청/매수불가 종목 당일 재시도 차단 (FTGC, PDBC, PAA)
- `get_volume_surge` MINX 오류: MINX 없이 retry + WARNING→DEBUG 다운그레이드
- `_quote_fail_count`: 현재가 3회 실패 종목 세션 내 블랙리스트 (CVE, BNO, GUSH 등)
- DART corpCode BadZipFile 오류 → 만료 캐시 폴백 강화

## 2026-03-07 — US 거래량급증 API 오타 + 보유종목 중복매수 방지 + 3차익절 표기
> `30c8fa2` | `kis_us.py`, `us_scheduler.py`, `dashboard.js`

### 수정 내용
1. **kis_us.py**: volume-surge API 파라미터 `MIXN` → `MINX` 수정 (철자 뒤바뀜으로 NAS/NYS/AMS 전체 오류)
2. **us_scheduler.py**: 스크리닝 루프에서 기보유 종목 스킵 추가 (KR과 동일하게 추가 매수 방지)
3. **dashboard.js**: `exitStageLabel`에 `'third'` → `'3차익절'` 매핑 누락 수정

---

## 2026-03-06 — US 거래내역 대시보드 매수+매도 통합 표시
> `bc564a6` | `us_api.py`

### 문제
- US 거래내역이 매수 중심으로만 표시 (매도 누락)

### 원인 및 수정
1. **`created_at::date` → `event_time::date`**: DB 삽입 시각이 아닌 실제 거래 시각 기준으로 필터
2. **`trades JOIN market='US'`**: symbol 패턴 필터 제거 → 정확한 마켓 분리
3. **`trades` 테이블 SELL 보완**: `trade_events`에 SELL 레코드 없을 때 `trades.exit_time/exit_price` 로 SELL 행 합성
4. **미청산 BUY 현재가 보강**: 오픈 포지션 `current_price/pnl/pnl_pct` 실시간 주입
5. KR `get_trade_events()` 와 동일한 구조로 통일 (2단계 조회 패턴)

---

## 2026-03-06 — 프리장/넥스트장 시세수신 버그 수정
> `ecb34af` | `kis_websocket.py`, `kr_scheduler.py`, `run_trader.py`

### 문제
- 프리장(08:00–08:50)에서 KIS WS close_code=1006 5초 루프 반복
- 넥스트장(15:30–18:00)에서 정규장 종가(정적) 를 시세로 사용

### 원인
- `_subscribe_symbol()`이 모든 보유종목에 `H0NXCNT0` 전송
  → TIGER 레버리지 ETF 등 NXT 비대상 종목 구독 시 KIS 서버 즉시 1006 차단
- NXT 종목 목록을 WS에 전달하는 코드 없음 (`_nxt_symbols` 항상 공집합)

### 수정
1. **`kis_websocket._subscribe_symbol()`**: 프리/넥스트장 + NXT 비대상 종목 → 구독 건너뜀 (REST 폴링 커버)
2. **`kis_websocket._apply_subscriptions()`**: 보유종목도 NXT 필터 적용
3. **`run_trader.py`**: 시작 시 `broker.get_nxt_symbols()` → `ws_feed.set_nxt_symbols()` (650개 로드)
4. **`kr_scheduler.run_rest_price_feed()`**: 넥스트장 세션 감지 시 `ovtm_untp_prpr`(시간외단일가) 사용

---

## 2026-03-06 — US 해외주식 KIS 체결 동기화 (sync_from_kis_us)
> `b35ec2a` | `kis_us.py`, `trade_storage.py`, `us_scheduler.py`

### 신규 기능
KR의 `sync_from_kis` 와 동일하게, 장 마감 후 KIS TTTS3035R 체결 내역을 DB와 대조해 누락 거래 복구

### 구현
1. **`kis_us.get_all_fills_for_date()`**: `get_order_history()` 래퍼 — KR broker와 동일 포맷 반환
2. **`trade_storage.calc_pnl_us()`**: zero-commission PnL 계산 (USD float 반환)
3. **`trade_storage.sync_from_kis_us()`**: 누락 매수/매도 DB 복구 (`market='US'` 필터)
4. **`trade_storage._reconcile_pnl_us()`**: KIS 실체결가 기준 PnL 보정 ($0.01 이하 무시)
5. **`us_scheduler.eod_close_loop`**: 매 거래일 16:20 ET 이후 1회 자동 실행

### KR sync_from_kis 와의 차이
- `market='US'` 조건 DB 조회 (KR 거래와 완전 분리)
- zero-commission (수수료·세금 0)
- PnL 단위: USD float (KR은 KRW int)

---

## 2026-03-06 — US 대시보드 거래내역 표시 수정 + KIS API 날짜 기준 수정
> `1157f63`, `982d5a7` | `us_api.py`, `us_scheduler.py`, `trades.html`, `trades.js`

### 수정 내용
1. **`us_api.py`**: trades 쿼리를 `trades` 테이블(exit_time IS NOT NULL 필터로 미청산 누락) → `trade_events` 테이블로 변경
   - `metadata` 컬럼 참조 제거 (존재하지 않음) → 개별 컬럼(strategy, pnl 등) 직접 조회
   - asyncpg `$1::date` 바인딩에 `datetime.date` 객체 전달 (str은 toordinal 에러)
   - 날짜별 조회 지원 (`?date=YYYY-MM-DD`)
2. **`us_scheduler.py`**: KIS API 주문 조회 날짜 기준 ET→KST 수정 (KIS는 KST 기준)
3. **`trades.html`/`trades.js`**: US 거래 섹션에 날짜 선택 UI 추가

---

## 2026-03-06 — US 거래 기록 누락 + 재시작 시 미체결 주문 복원
> `0e858cc` | `us_scheduler.py`, `trade_storage.py`, `us_api.py`, `exit_manager.py`, `run_trader.py`

### 핵심 수정
1. **`us_scheduler.py`**: `_sync_portfolio`에서 수량 변화 감지 → 거래 기록 보완
   - 재시작 후 `_pending_orders` 비어있으면 `_check_orders` 스킵 → 체결 기록 누락
   - `_prev_qty_snapshot` 비교로 수량 감소 시 exit 기록, 신규 감지 시 entry 기록
2. **`us_scheduler.py`**: `_recover_pending_orders` 추가 — 재시작 시 KIS 미체결 주문 복원
   - `order_check_loop` 시작 시 1회 실행 (전일+당일 조회)
3. **`us_scheduler.py`**: 매도 실패 5분 쿨다운 (`_sell_fail_cooldown`) 추가
   - "가능수량 부족" 반복 매도 시도 방지
4. **`trade_storage.py`**: `market` 컬럼 추가 (`KR`/`US` 분리), 마이그레이션 포함
5. **`us_api.py`**: trades 엔드포인트 → `market='US'` 직접 SQL 필터 (심볼 기반 필터 제거)
6. **`exit_manager.py`**: stage 변경 시 `_persist_states()` 즉시 호출 (재시작 시 복원 보장)
7. **`us_scheduler.py`**: hp_cache에 `entry_times`, `strategies` 추가 (재시작 시 메타데이터 복원)
8. **`run_trader.py`**: Position `entry_time=datetime.now()` 초기화 누락 수정

---

## 2026-03-06 — US ExitManager 분할 익절 완전 수정 (P0 4건)

### 근본 원인
US 포지션의 분할 익절(1차/2차/3차)이 전혀 동작하지 않았음. 복합 버그 4건이 동시에 작용.

### P0 수정 4건

1. **`scripts/run_trader.py`**: `get_positions()` 반환 키 불일치 — `"qty"` vs `"quantity"`
   - `pos.get("quantity", 0)` → `pos.get("qty") or pos.get("quantity") or 0`
   - 포지션 quantity=0으로 등록 → `remaining_quantity=0` → `update_price` 항상 skip

2. **`scripts/run_trader.py`**: `restore_stages()` 순서 버그 — `_states` 비어있는 상태에서 복원 시도
   - `register_position` → `restore_stages` 순서로 변경 (이전: 역순)

3. **`scripts/run_trader.py`**: `ExitManager(config=..., market="US")` — `market` 파라미터 누락
   - 기본값 `"KR"`로 동작 → stage 파일명/수수료 계산 오류

4. **`src/schedulers/us_scheduler.py`**: 재시작 후 기존 포지션 ExitManager 미등록
   - `_sync_portfolio` 기존 포지션 업데이트 시 `register_position` 누락 → `_states` 비어있음
   - `if symbol not in eng.exit_manager._states:` 조건 추가하여 자동 재등록

### 기타
- `us_scheduler.py`: `restore_stages`를 포지션 루프 뒤로 이동 (동일 순서 버그)
- `exit_stages_us_*.json` 파일명 정상화 (market suffix 적용)
- 과도한 진단 로그 정리 (INFO → DEBUG)

---

## 2026-03-05 — 전체 코드 리뷰 + US coroutine 버그 수정

### P1 수정 3건
- `kr_scheduler.py`: `_overnight_sentiment` 변수를 try 블록 전에 초기화 (스코프 안전성)
- `kr_scheduler.py`: f-string 삼항 연산자 → if/else 분리 (가독성)
- `kis_market_data.py`: 야간선물 장외시간 네거티브 캐시 60초 (불필요 API 호출 방지)

### US coroutine never awaited 수정
- `us_screener.py`: `scan_premarket_gap` → `async def`로 변경
- `us_screener.py:483`: `get_intraday_scan` 호출에 `await` + `[symbol]` 리스트 전달
- `us_scheduler.py:407`: `await` 추가

---

## 2026-03-05 — US 오버나이트 + KOSPI200 야간선물 레짐 연동

### 1. screen_all에 오버나이트 레짐 직접 연동
- **`src/signals/screener/kr_screener.py`**: `screen_all()`에 `overnight_sentiment`, `overnight_volatility` 파라미터 추가
  - 7-7 단계: bearish → 수급 없는 종목 -20pt, 수급 있는 종목 -5pt
  - bullish → 기관/외국인 수급 종목 +10pt
- **`src/schedulers/kr_scheduler.py`**: 스크리닝 루프에서 `get_overnight_signal()` 호출 → screen_all에 전달

### 2. 변동성 기반 동적 포지션 사이징
- **`src/schedulers/kr_scheduler.py`**: 자동 진입 시 오버나이트 변동성에 따른 조정
  - bearish → min_score=85, 일일진입=1회
  - 변동성 2~3% → min_score +3, position_multiplier=0.7
  - 변동성 3%+ → min_score +5, position_multiplier=0.5
  - `metadata.position_multiplier`로 엔진 포지션 사이징에 반영 (기존 메커니즘 활용)

### 3. KOSPI200 야간선물(KRX) 현재가 조회
- **`src/data/providers/kis_market_data.py`**: `get_night_futures_quote()` 신규 메서드
  - KIS API TR ID: `FHMIF10000000`, 종목코드: `101W09` (KOSPI200 근월물)
  - 등락률 ±1% 기준 bullish/bearish/neutral 판정
  - 5분 캐시, price/change_pct/volume/sentiment 반환
- **`src/schedulers/kr_scheduler.py`**: US 지수보다 야간선물 sentiment 우선 적용
  - 야간선물 데이터가 있고 neutral이 아니면 US 지수 sentiment를 덮어씀

### 수정 파일
- `src/signals/screener/kr_screener.py`
- `src/schedulers/kr_scheduler.py`
- `src/data/providers/kis_market_data.py`

---

## 2026-03-05 — KR 종목 선별 고도화 3종 (대장주/재료소멸/수급)

### 1. 테마 대장주 독식 필터 (Winner Takes All)
- **`src/signals/screener/kr_screener.py`**: `screen_all()` 7-5 단계 추가
  - 같은 테마 내 여러 종목이 올라왔을 때 점수 기준 1등(대장주)에 +10pt 보너스
  - 2등 이하 종목에 -25pt 감점 + "테마[X] 2등주 감점 (대장: Y)" 사유 태깅
  - theme_detector의 stock_sentiments에서 테마 그룹핑

### 2. 재료 생애주기 필터 (Buy the rumor, Sell the news)
- **`src/signals/sentiment/kr_theme_detector.py`**: LLM 프롬프트에 `catalyst_phase` 필드 추가
  - `rumor`: 기대감/루머/검토 단계 → 스크리너에서 +8pt 보너스
  - `confirmed`: 확정/완료 단계 → 급등(+5%) 시 -30pt, 상승(+2%) 시 -15pt 감점
  - `_stock_sentiments` 저장 구조에 `catalyst_phase` 필드 추가
- **`src/signals/screener/kr_screener.py`**: 7-5b 재료 생애주기 필터 단계 추가

### 3. 개인 단독 매수 감점 필터
- **`src/signals/screener/kr_screener.py`**: 7-6 단계 추가
  - 상승(+3%) 중인데 기관/외국인 수급이 없는 종목에 -15pt 감점
  - "개인단독매수 의심" 사유 태깅

### 수정 파일
- `src/signals/screener/kr_screener.py`
- `src/signals/sentiment/kr_theme_detector.py`

---

## 2026-03-05 — 종목 필터링 재검증 (P0 1건 + P1 3건 수정)

### P0 수정 (1건)
- **`src/strategies/us/momentum.py:34`**: 최소 주가 $5 필터 누락 → `close < 5.0` 체크 추가
- **`src/strategies/us/sepa_trend.py:35`**: 동일 — $5 필터 추가
- **`src/strategies/us/earnings_drift.py:42`**: 동일 — $5 필터 추가
  - 스크리너 우회 경로(거래량급증, 동적유니버스)로 penny stock 진입 가능했음

### P1 수정 (3건)
- **`src/signals/screener/kr_screener.py:1748`**: `screen_all()` min_price 기본값 `0` → `1000` (호출처 미지정 시 1,000원 미만 종목 우회 방지)
- **`src/strategies/base.py:301`, `src/indicators/technical.py:361`**: vol_ratio 기본값 `0` → `1.0` (중립값) — 거래량 데이터 없을 때 0이면 의미없는 차단/통과 발생
- **`src/strategies/us/sepa_trend.py:47,83`**: `if not all([ma50, ...])` → `any(v is None or v <= 0 ...)` + `if ma5 > 0` → `if ma5 is not None` (0값 False 버그 수정)

### 수정 파일
- `src/strategies/us/momentum.py`, `src/strategies/us/sepa_trend.py`, `src/strategies/us/earnings_drift.py`
- `src/signals/screener/kr_screener.py`, `src/strategies/base.py`, `src/indicators/technical.py`

---

## 2026-03-05 — US KIS WS 체결통보 콜백 구현

### 수정: `scripts/run_trader.py`
- **`_on_kis_fill()`**: placeholder → 실제 구현
  - 체결 즉시 상세 로그 출력 (종목, 수량, 가격, 전략, 주문번호)
  - 텔레그램 즉시 알림 (REST 폴링 10초 대기 없이 WS Push 시점에 발송)
  - pending 주문 매칭하여 전략명 포함
  - 실제 포지션 처리는 기존 `order_check_loop`이 담당 (중복 처리 방지)

---

## 2026-03-05 — 전체 코드 복기 P0+P1 수정 (16건)

### P0 수정 (9건)
- **`src/core/engine.py:1296`**: 시장가 주문 `order.price=None` 포맷 크래시 → price_str 분기 처리
- **`src/core/engine.py:1084`**: `RiskConfig`에 없는 `pre_market_slippage_buffer_pct` → `engine.config`에서 getattr로 접근
- **`src/risk/manager.py:218-227`**: KR에서 `max_positions`/`min_cash_reserve` 체크 누락 → KR+US 공통 적용
- **`src/schedulers/kr_scheduler.py:345`**: 청산 pending 예외 시 `discard()` 미호출 → 교착 방지 추가
- **`src/schedulers/kr_scheduler.py:834`**: 포트폴리오 동기화 120초 → 30초 (설계 일치)
- **`src/schedulers/kr_scheduler.py:55`**: 수동매수 하드코딩 `_manual_buy_orders` 비우기 (1회 실행 완료)
- **`src/schedulers/us_scheduler.py:1014`**: 일일 통계 리셋 레이스 컨디션 → `portfolio_sync_loop` 중복 제거
- **`src/strategies/kr/momentum.py:293-309`**: `if ma5 and ma20` → `if ma5 is not None and ma20 is not None` (0값 False 방지)
- **`src/dashboard/kr_api.py:370`**: `os._exit(0)` → `sys.exit(0)` (graceful shutdown)

### P1 수정 (7건)
- **`src/strategies/kr/rsi2_reversal.py`**: `check_rr_ratio()` R/R 필터 추가 + `if close and` 패턴 수정(2건)
- **`src/strategies/kr/gap_and_go.py:98`**: `min_price` 필터 추가 (동전주 진입 차단)
- **`src/core/engine.py:522`**: `if not pos.strategy` → `if pos.strategy is None` 패턴 수정
- **`src/core/engine.py:562`**: 음수 수량 포지션 경고 + 0 보정 후 제거
- **`src/data/providers/supply_score.py:32`**: 영업일 계산에 `is_kr_market_holiday()` 적용
- **`src/strategies/exit_manager.py:401`**: 본전 이탈 판정에 매도 수수료 버퍼 0.25% 추가
- **`src/schedulers/kr_scheduler.py:1498`**: 수급캐시 루프에 공휴일 체크 추가

### 수정 파일
- `src/core/engine.py`, `src/risk/manager.py`
- `src/schedulers/kr_scheduler.py`, `src/schedulers/us_scheduler.py`
- `src/strategies/kr/momentum.py`, `src/strategies/kr/rsi2_reversal.py`, `src/strategies/kr/gap_and_go.py`
- `src/strategies/exit_manager.py`
- `src/dashboard/kr_api.py`, `src/data/providers/supply_score.py`

---

## 2026-03-05 — US 테마/섹터 탐지기 구현 + 수동매수/청산예외 기능

### 신규: `src/signals/sentiment/us_theme_detector.py`
- **RSS 뉴스 수집**: MarketWatch, CNBC, Yahoo Finance RSS (무료, API 키 불필요)
- **Finnhub 뉴스**: API 키 있으면 보너스 소스로 활용
- **LLM 테마 추출**: Gemini Flash로 영문 뉴스 → 테마/종목 임팩트 JSON 추출
- **섹터 ETF 모멘텀**: SPDR 11개 섹터 ETF (XLK~XLC) 1일 수익률로 테마 점수 보정 (±15점)
- **12개 테마**: AI/Semiconductors, Cloud/SaaS, EV/Clean Energy, Biotech/Pharma, Fintech/Payments, Cybersecurity, Space/Defense, Nuclear Energy, Quantum Computing, Robotics/Automation, Streaming/Media, Cannabis
- **종목 센티멘트**: impact(-10~+10), direction, theme, reason (1시간 유효)
- **대시보드 연동**: `/api/us/themes` 엔드포인트 정상 동작

### 수정: `scripts/run_trader.py`
- finnhub_key 조건 제거 → RSS+LLM 기반이므로 항상 USThemeDetector 초기화

### 신규: 수동 매수 예약 + 청산 예외 기능
- **`src/strategies/exit_manager.py`**: `_exit_exempt` 셋 추가 — `add_exit_exempt()`, `remove_exit_exempt()`, `is_exit_exempt()` 메서드
- **`src/schedulers/kr_scheduler.py`**: `run_manual_buy_orders()` — 09:00 장 시작 시 수동 시장가 매수 + 청산 예외 등록
- **적용**: 123320 TIGER 레버리지 ETF 가용예산 풀매수, 익절/손절 비활성화

---

## 2026-03-04 — 스크리닝 시스템 8가지 개선 (KR+US 공통)

### 1. 인트라데이 전략 재활성화
- **`config/evolved_overrides.yml`**: gap_and_go, momentum_breakout, theme_chasing → `enabled: true`
- **배분 조정**: SEPA 30%, Momentum 25%, RSI2 20%, Gap&Go 15%, Theme 10%

### 2. RS Ranking 통합
- **`src/signals/screener/us_screener.py`**: SPY 벤치마크 기반 RS 보너스 (RS≥80: +15pt, RS≥70: +10pt, RS<30: -10pt)
- **`src/signals/screener/kr_screener.py`**: KOSPI 지수 대비 상대강도 `_apply_rs_ranking_bonus()` 필터 추가
- **`src/strategies/us/sepa_trend.py`, `us/momentum.py`**: RS rating 점수 반영 (최대 +10pt)
- **`src/strategies/base.py`**: USBaseStrategy에 `set_benchmark()` + `_get_indicators()`에 RS 자동 계산
- **`src/schedulers/us_scheduler.py`**: SPY 벤치마크 전략 자동 주입

### 3. R/R 비율 필터
- **`src/strategies/base.py`**: `check_rr_ratio()` 헬퍼 (KR BaseStrategy + US USBaseStrategy)
- **적용**: SEPA(KR+US), Momentum(US), EarningsDrift(US), Gap&Go(KR) — min R/R 2.0
- **`config/default.yml`**: `min_rr_ratio: 2.0` 설정 추가

### 4. 프리마켓 갭 스캔
- **`src/signals/screener/kr_screener.py`**: `screen_premarket_gap()` — 08:30~09:00 갭상승 종목 탐지
- **`src/signals/screener/us_screener.py`**: `scan_premarket_gap()` — Finviz 프리마켓 데이터 활용
- **`screen_all()`**: 08~09시 자동 프리마켓 갭 스캔 통합
- **`us_scheduler.py`**: 프리마켓 갭 종목 스크리닝 최우선 삽입

### 5. 촉매 스캔 (DART + Earnings)
- **`src/signals/screener/kr_screener.py`**: `_apply_dart_catalyst()` — DART 공시 긍정/위험/차단 자동 처리
- **`src/signals/screener/us_screener.py`**: 어닝스 촉매 보너스 (갭상승+3%: +15pt, +1%: +8pt)
- **`us_scheduler.py`**: earnings_today → screener 자동 주입

### 6. ORB (Opening Range Breakout) 확인 매수
- **`src/strategies/kr/gap_and_go.py`**: ORB 범위(고/저) 추적, 상단 돌파 시 +10pt 보너스
- **`src/strategies/us/momentum.py`**: 전일 고가 돌파 + 갭업 ORB 보너스 +5pt

### 7. 섹터 로테이션 시그널
- **`src/signals/screener/kr_screener.py`**: `_apply_sector_rotation_bonus()` — SectorMomentumProvider 활용, 강세섹터 +10pt, 약세섹터 -10pt
- **`src/signals/screener/us_screener.py`**: SPDR 섹터 ETF (XLK, XLF, XLV 등) 20일 모멘텀 계산

### 8. 동적 유니버스 확장
- **`src/schedulers/us_scheduler.py`**: screener 상위 50종목(score≥60) 자동 유니버스 편입 (최대 30개/사이클)

### 수정 파일
- `config/evolved_overrides.yml`, `config/default.yml`
- `src/strategies/base.py`, `src/strategies/kr/sepa_trend.py`, `src/strategies/kr/gap_and_go.py`
- `src/strategies/us/sepa_trend.py`, `src/strategies/us/momentum.py`, `src/strategies/us/earnings_drift.py`
- `src/signals/screener/kr_screener.py`, `src/signals/screener/us_screener.py`
- `src/schedulers/us_scheduler.py`
- `src/indicators/technical.py` (기존 `rs_rating()` 활용)

---

## 2026-03-04 — US 엔진 7가지 버그 수정 (장 오픈 대비)

### P0: initial_capital 매 동기화 덮어쓰기 → 최초 1회만 설정
- **`src/schedulers/us_scheduler.py`**: `_sync_portfolio()`에서 `initial_capital`을 `total_equity`로 30초마다 덮어쓰던 문제 수정
- **영향**: `total_pnl`(총 손익)이 항상 0에 수렴하여 수익 추적 불가 + 리스크 판단 왜곡

### P0: exit_stages 반복 복원 → 초기화 시 1회만
- **`src/schedulers/us_scheduler.py`**: `_sync_portfolio()`에서 `exit_stages` 캐시를 매 동기화마다 복원하던 문제 → `_exit_stages_restored` 플래그로 1회만 실행
- **영향**: 런타임 중 진행된 익절 단계(FIRST→SECOND)가 캐시의 이전 값으로 롤백되어 중복 분할매도 발생 가능

### P0: 전략 exit 실패 시 ExitManager 손절 누락 방지
- **`src/schedulers/us_scheduler.py`**: `_check_exits()`에서 전략별 `check_exit()` 호출 후 `_execute_exit` 실패 시에도 `break`로 ExitManager 체크를 건너뛰던 문제 → `strategy_exit_attempted` 플래그로 전략 exit 미발동 시 ExitManager 정상 실행

### P1: 부분체결(partial) 교착 상태 해소
- **`src/schedulers/us_scheduler.py`**: `_check_orders()`에서 `partial` 상태에 로그만 남기고 교착되던 문제 → 부분체결 타임아웃 추가 (매도 3분, 매수 15분), 타임아웃 시 잔여 취소 + 체결분 반영

### P1: EOD 청산 중복 실행 방지
- **`src/schedulers/us_scheduler.py`**: `eod_close_loop()`에서 마감 15분간 30초마다 `_eod_close()` 반복 호출되던 문제 → `_eod_close_done` 날짜 플래그로 당일 1회만 실행

### P1: 매수 체결 시 기존 포지션 수량/평균가 갱신
- **`src/schedulers/us_scheduler.py`**: `_on_order_filled()` 매수 체결 시 sync에서 이미 생성된 포지션의 수량/평균가를 체결 정보로 갱신하지 않던 문제 수정

### P1: API 빈 응답 방어 강화
- **`src/schedulers/us_scheduler.py`**: `_sync_portfolio()`에서 account_info는 있지만 positions만 빈 배열로 반환된 경우 로컬 포지션 급감 방어 로직 추가

### P1: 스크리너 캐시 주말 무효화 방지
- **`src/signals/screener/us_screener.py`**: 캐시 유효기간 1일→3일 (금요일 스캔 → 월요일 사용 가능)

## 2026-03-04 — stock_master 안정화 + WS 장시간 제어

### P0: pykrx stock_master 로딩 실패 해결
- **`src/dashboard/data_collector.py`**: pykrx 실패 시 StockMaster DB(`kr_stock_master` 테이블)에서 종목명 폴백 로드 (3708개 종목)
- **`src/dashboard/data_collector.py`**: pykrx 재시도 횟수 제한 (최대 3회) — 무한 반복 WARNING 방지
- **`src/dashboard/data_collector.py`**: 캐시 파일 단일화 (`stock_master.json`), TTL 72시간으로 확장
- **원인**: pykrx `get_market_ticker_list()`가 장 마감 후 KRX 서버에서 빈 응답 반환 → `index -1` 에러

### P1: KR WebSocket 장 마감 후 불필요한 연결 방지
- **`src/data/feeds/kis_websocket.py`**: `_is_market_active()` 메서드 추가 — `KRSession`으로 장외 시간 판별
- **`src/data/feeds/kis_websocket.py`**: `run()` 루프에서 장 마감(CLOSED) 시 WS 연결 해제 + 대기, 장 시작 시 자동 재연결
- **효과**: 장 마감 후 2분마다 끊기던 WS 재연결 사이클 완전 제거

## 2026-03-04 — CLAUDE.md 대폭 업데이트

### 문서: CLAUDE.md 상세화 (ai-trader-v2 참고)
- **`CLAUDE.md`**: 79줄 → 300줄+ 대폭 확장
  - 세션 시작 필수 읽기 설명 보강 (중복 작업 방지, 맥락 파악)
  - Git & GitHub 섹션 신규 추가
  - 코드 리뷰 프로토콜 추가 (P0/P1/P2 분류)
  - 매매 전략 상세 (KR 5개 + US 3개 나열, ExitManager 파라미터)
  - 리스크 관리 테이블 (KR/US 분리, 상세 파라미터)
  - 수수료 정보 (KR 왕복 0.227%, US Zero-commission)
  - 실행 흐름 상세 (KR 스케줄러 7태스크 + US 스케줄러 9태스크)
  - WebSocket 피드 정보 (KR H0STCNT0, US HDFSCNT0)
  - 대시보드 개발 패턴, 운영 모니터링 계층
  - 코딩 규칙 금지 패턴 코드 예시
  - 설정 주의사항 (evolved_overrides 머지)
  - 의존성, LLM 모델 선택, 진화 시스템 상세
  - 트러블슈팅 가이드 (5개 시나리오)
  - 실행 방법 (--market kr|us|both)

## 2026-03-04 — WS 실시간 포지션 모니터링 + 스캔 품질 개선 + 전략 다변화

### P0: WS 실시간 보유 포지션 모니터링 구현
- **`scripts/run_trader.py`**: `_load_existing_positions()` 후 `ws_feed.set_priority_symbols()` + `subscribe()` 호출하여 보유 종목 WS 자동 구독
- **`scripts/run_trader.py`**: `_on_market_data()` 콜백에서 보유 종목 수신 시 `kr_scheduler._check_exit_signal()` 즉시 호출 (WS 실시간 청산 체크)
- **`scripts/run_trader.py`**: `kr_scheduler` 인스턴스를 봇 속성으로 저장 (WS 콜백 접근용)
- **`src/schedulers/kr_scheduler.py`**: `run_fill_check()` BUY 체결 시 WS priority symbols 갱신 + 신규 심볼 구독
- **`src/schedulers/kr_scheduler.py`**: `run_rest_price_feed()` 폴링 간격 45초 → 20초 (WS 백업 역할 강화)

### P1: FDR 조회 타임아웃 개선
- **`src/signals/screener/swing_screener.py`**: `_calculate_all_indicators()` 타임아웃 10초 → 15초, 실패 시 1회 재시도
- **`src/signals/screener/swing_screener.py`**: `_load_benchmark_index()` FDR 실패 시 KIS API (`broker.get_daily_prices("0001")`) 폴백

### P2: SEPA 전략 점수 완화 + 전략 다변화
- **`src/core/batch_analyzer.py`**: `execute_pending_signals()` 전략별 최대 포지션 수 제한 추가 (`rsi2_reversal` 최대 3개, `sepa_trend` 최대 3개, 기타 2개)
- `config/default.yml` sepa_trend min_score는 이미 55 (변경 불필요)

### P3: 포지션 모니터링 간격 단축
- **`config/default.yml`**: `position_update_interval` 30 → 10분
- **`src/schedulers/kr_scheduler.py`**: 기본값 30 → 10분

### P4: US 포트폴리오 초기화 None 비교 버그
- **`scripts/run_trader.py`**: `_initialize_us()` 잔고 조회 시 `balance.get('total_equity') or 0` + `is not None` 가드 추가

### P5: stock_master 로컬 캐시 폴백
- **`src/dashboard/data_collector.py`**: `_load_stock_master_sync()` pykrx 성공 시 `~/.cache/ai_trader/stock_master_kospi.json` 캐시 저장, 실패 시 캐시 로드 (TTL 48시간)

## 2026-03-04 — 버그 상세 리뷰 + 수정 (2차)

### 수정 완료
- **재시작 중복 매수 방지** (`kr_scheduler.py`): `last_execute_date` 플래그 파일 영속화 (`~/.cache/ai_trader/executed_YYYY-MM-DD.flag`). 풀백/catch-up/정규 실행 3곳 모두 적용. 오래된 플래그 자동 정리
- **config 경로 전수 수정** (`kr_scheduler.py`): `bot.config.get("scheduler")` → `bot.config.get("kr", "scheduler")` 등 6곳. `intraday_buy`, `momentum_breakout` 포함. 기존엔 항상 기본값 폴백되던 문제 해결
- **portfolio guard 추가** (`batch_analyzer.py`): `execute_pending_signals()` 시작 시 포지션 비어있으면 `broker.get_positions()` 호출하여 복구
- **VCP timedelta import** (`vcp_detector.py`): `_cleanup_old_cache`에서 `timedelta` 미정의 → import 추가

### 확인 완료 (문제없음)
- **get_positions 타입**: KR scheduler, data_collector 모두 KR broker(`Dict[str, Position]`) 사용. US broker와 혼용 없음
- **pykrx 동기 호출**: `supply_score.py`, `sector_momentum.py`, `swing_screener.py` 모두 `asyncio.to_thread()` 정상 래핑

## 2026-03-04 — 코드 리뷰 + 전략 흐름 검증

### P0 수정 (Critical)
- **KR ORDER 핸들러 누락**: `EventType.ORDER` 핸들러가 미등록 → 매수/매도 주문이 이벤트 큐에서 드롭됨. `RiskManager.on_order()` 추가하여 `broker.submit_order()` 호출
- **ExitManager 메서드명 불일치**: `check_exit()` → `update_price()` 변경. KR 손절/익절 불가 해결
- **대시보드 SSE 미실행**: `dashboard.start()` → `dashboard.run()` (브로드캐스트 루프 포함)
- **RiskManager daily loss**: `daily_pnl` → `effective_daily_pnl` (미실현 손익 반영)
- **KR MarketContext session 누락**: `KRSession()` 인스턴스 추가

### US 거래소 코드 수정
- 현재가 조회: `NASD` → `NAS`, `NYSE` → `NYS`, `AMEX` → `AMS` 변환 (`_EXCD_QUOTE_MAP`)
- FRMI 시세 조회 실패 → 해결, 60주 매도 체결 완료
- 매도 수량: `float` → `int` 변환 누락 수정
- US 잔고: `output2.frcr_dncl_amt`(예수금) + `frcr_evlu_amt`(주식평가금) 사용

### 프론트엔드 수정
- JS: `/api/us-proxy/api/us/` → `/api/us/` (프록시 제거)
- SSE: `us_status`, `us_portfolio`, `us_positions`, `us_risk` 이벤트 구독 추가
- HTML 템플릿(8개) 누락 복사
- `rm._config` → `rm.config` (AttributeError 수정, 3곳)

### 2차 심층 리뷰 (P0×3 + P1×3 추가 수정)
- **P0**: on_fill에서 `update_position(fill)` 호출 추가 (체결 즉시 포트폴리오 갱신)
- **P0**: ExitManager에 float 대신 Decimal 전달 (TypeError 해결)
- **P0**: on_order에서 `event.order` 직접 사용 (order_type/strategy 보존)
- **P1**: 매수 체결 시 ExitManager 즉시 등록 (2분 지연 → 즉시)
- **P1**: 매도 체결 시 `_exit_pending_symbols` 즉시 해제 (3분 지연 → 즉시)

### 최종 검증 결과
| 흐름 | 상태 |
|------|------|
| KR 장중 스크리닝 → 매수 | PASS (ORDER 핸들러 + event.order) |
| KR 체결 확인 → 포지션 등록 | PASS (on_fill에서 update_position + ExitManager 등록) |
| KR 분할 익절/손절 → 매도 | PASS (update_price + Decimal) |
| US 스크리닝 → 매수 | PASS |
| US 청산 → 매도 | PASS |
| KR 배치 스캔 → T+1 실행 | PASS (ORDER 핸들러) |

---

## 2026-03-03 — 초기 구조 (Phase 0-6)
**커밋**: `4790280` feat: KR+US 통합 트레이딩 엔진 초기 구조

### 프로젝트 생성
- GitHub 리포: `qwq-partners/qwq-ai-trader` (private)
- 기존 `ai-trader-v2` (KR)와 `ai-trader-us` (US)를 하나로 통합
- 근본 원인: 같은 KIS appkey로 두 프로세스 → HTTP 500 토큰 충돌

### 생성된 파일 (103개, 38,538줄)
**핵심 아키텍처**:
- `src/core/engine.py` — UnifiedEngine (KR+US 단일 이벤트 루프)
- `src/core/market_context.py` — MarketContext (시장별 컴포넌트 번들)
- `src/core/types.py` — 통합 도메인 타입 (Market, Position, Portfolio, Signal + market 필드)
- `src/core/event.py` — 통합 이벤트 시스템 (15개 EventType)

**유틸리티**:
- `src/utils/token_manager.py` — KISTokenManager (단일 인스턴스, 핵심!)
- `src/utils/config.py` — 통합 YAML 로더 (kr: + us: 섹션)
- `src/utils/session.py` — KRSession + USSession + USMarketCalendar
- `src/utils/logger.py`, `telegram.py`, `llm.py`, `fee_calculator.py`

**브로커**:
- `src/execution/broker/kis_kr.py` — KR 국내주식 (1,731줄)
- `src/execution/broker/kis_us.py` — US 해외주식 (1,018줄)
- 공유 토큰 매니저 주입 패턴

**전략 (7개)**:
- KR: Momentum, Theme, Gap&Go, SEPA (src/strategies/kr/)
- US: Momentum, SEPA, EarningsDrift (src/strategies/us/)
- 통합 ExitManager + RiskManager (시장별 설정 분기)

**데이터 레이어**:
- feeds: KIS WS, Finnhub WS, KIS US WS
- providers: yfinance, finviz, earnings, sector_momentum, supply_score, kis_market_data
- storage: stock_master, trade_storage
- screeners: kr_screener, us_screener, swing_screener

**스케줄러**:
- `src/schedulers/kr_scheduler.py` — KR 18개 백그라운드 작업
- `src/schedulers/us_scheduler.py` — US 10개 백그라운드 태스크

**대시보드 (포트 8080 통합)**:
- `src/dashboard/server.py` — 통합 aiohttp 서버
- `src/dashboard/kr_api.py` — KR REST API (/api/*)
- `src/dashboard/us_api.py` — US REST API (/api/us/*)
- `src/dashboard/sse.py` — 통합 SSE (KR+US 이벤트)
- `src/dashboard/data_collector.py` — KR 데이터 수집기
- static/ — HTML/JS/CSS

**진화 시스템**:
- trade_journal, trade_reviewer, llm_strategist, strategy_evolver, config_persistence

**설정**:
- `config/default.yml` — 통합 설정 (kr: + us: 섹션)
- `config/evolved_overrides.yml` — KR 진화 오버라이드

### 남은 작업 (Phase 7)
- [ ] systemd 유닛 작성 (qwq-ai-trader.service)
- [ ] import 경로 불일치 수정 (런타임 테스트)
- [ ] --dry-run 실행 테스트
- [ ] 기존 ai-trader + ai-trader-us 서비스 교체
- [ ] 모바일 앱 API 엔드포인트 업데이트
