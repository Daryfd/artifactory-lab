#!/usr/bin/env bash
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${LAB_HOST:-} == github-hosted ]]
[[ $GITHUB_RUN_ID =~ ^[0-9]+$ && $GITHUB_RUN_ATTEMPT =~ ^[0-9]+$ ]]
export COMPOSE_PROJECT_NAME="ci${GITHUB_RUN_ID}x${GITHUB_RUN_ATTEMPT}"
work="${RUNNER_TEMP:?}/$COMPOSE_PROJECT_NAME"
export WORK="$work" DB_PASSWORD
umask 077
if [[ $1 == task01 ]]; then
  mkdir "$work" "$work/results"
  openssl rand -hex 24 > "$work/db"
  for account in admin developer; do
    printf 'Lab9!%s' "$(openssl rand -hex 18)" > "$work/$account"
  done
fi
if [[ $1 == teardown ]]; then
  trap 'rm -f -- "$work/db" "$work/admin" "$work/developer"' EXIT
  if [[ -s $work/db ]]; then
    DB_PASSWORD=$(cat "$work/db")
    docker compose down --volumes --timeout 40
  fi
  exit
fi
DB_PASSWORD=$(cat "$work/db")
router=http://127.0.0.1:18082
case "$1" in
  task01)
    free -h
    df -h /
    docker compose up -d
    docker compose ps
    docker compose exec -T postgres pg_isready -U artifactory
    test "$(docker compose ps --status running -q | wc -l)" -eq 2
    ;;
  task02)
    ready=false
    for i in {1..50}; do
      if curl -fsS --max-time 8 "$router/router/api/v1/system/health" -o "$work/health" &&
         jq -e '.router.state == "HEALTHY" and (.services|length>0) and all(.services[]; .state=="HEALTHY")' "$work/health"; then
        ready=true
        break
      fi
      sleep 12
    done
    [[ $ready == true ]]
    jq '{router:.router.state,services:[.services[].state]}' "$work/health"
    code=$(curl -sS -o /dev/null -w '%{http_code}' "$router/ui/")
    echo "UI HTTP $code"
    [[ $code == 200 ]]
    ;;
  *)
    export NODE_PATH="$work/node_modules"
    python3 ci/integration.py "$1"
    ;;
esac
