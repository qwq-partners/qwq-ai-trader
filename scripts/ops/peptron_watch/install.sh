#!/usr/bin/env bash
# 펩트론 수집 API 설치·갱신: 고정 커밋을 /opt/peptron-watch 에 풀어 systemd 서비스로 띄운다.
# 봇의 checkout·설정·서비스는 바꾸지 않는다(.env 는 처음 한 번 읽기만 한다). 되돌리기 = 이전 커밋으로 다시 실행.
#   처음: PEPTRON_RECIPIENTS="첫째,둘째" PEPTRON_PUBLIC_URL=https://… bash scripts/ops/peptron_watch/install.sh <커밋>
#   이후: bash scripts/ops/peptron_watch/install.sh <커밋>
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../../.."
sha=$(git rev-parse --verify "${1:?사용법: install.sh <커밋>}^{commit}")
app=/opt/peptron-watch
conf=/etc/peptron-watch/env
unit=peptron-watch.service
bot_env=/home/ubuntu/projects/qwq-ai-trader/.env

if ! sudo test -s "$conf"; then
  : "${PEPTRON_RECIPIENTS:?처음 설치할 때는 PEPTRON_RECIPIENTS 에 알림 수신자를 보낼 순서대로 적으세요}"
  : "${PEPTRON_PUBLIC_URL:?처음 설치할 때는 PEPTRON_PUBLIC_URL 에 에이전트가 부를 주소를 적으세요(명세에 들어간다)}"
  # 필요한 다섯 개만 옮긴다(계좌번호·텔레그램 토큰은 옮기지 않는다). 따옴표와 줄 끝 CR 은 뗀다. 하나도 없으면 여기서 멈춘다
  keys=$(grep -E '^(DART_API_KEY|NAVER_CLIENT_ID|NAVER_CLIENT_SECRET|KIS_APPKEY|KIS_APPSECRET)=.' "$bot_env" | tr -d "\r\"'")
  api_key=$(openssl rand -hex 24)
  sudo install -d -m 700 "$(dirname "$conf")"
  printf '%s\n' "PEPTRON_API_KEY=$api_key" "PEPTRON_RECIPIENTS=$PEPTRON_RECIPIENTS" "PEPTRON_PUBLIC_URL=$PEPTRON_PUBLIC_URL" "$keys" |
    sudo install -m 600 /dev/stdin "$conf"
  echo "[설정] $conf 생성: 봇 .env 에서 키 $(wc -l <<< "$keys")/5개 복사 (API 키 확인: sudo grep PEPTRON_API_KEY $conf)"
fi

sudo install -d "$app/$sha"
git archive "$sha" src tools/peptron_watch | sudo tar -x -C "$app/$sha"
git show "$sha:scripts/ops/peptron_watch/$unit" | sudo install -m 644 /dev/stdin "/etc/systemd/system/$unit"
sudo ln -sfn "$app/$sha" "$app/current"
sudo systemctl daemon-reload
sudo systemctl enable --quiet "$unit"
sudo systemctl restart "$unit"

for _ in $(seq 30); do
  if curl -fsS -m 2 -o /dev/null http://127.0.0.1:8787/v1/peptron/openapi.json 2>/dev/null; then
    echo "[완료] ${sha:0:8} 실행 중"
    exit 0
  fi
  sleep 1
done
echo "[실패] 30초 안에 응답이 없음 — 이전 커밋으로 다시 실행하면 되돌아간다"
sudo journalctl -u "$unit" -n 20 --no-pager
exit 1
