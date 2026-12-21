#!/usr/bin/env bash
# Only a fresh GitHub-hosted VM. Never operate on the student's local stack.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_ENVIRONMENT:-} == github-hosted ]]
export COMPOSE_PROJECT_NAME="ci${GITHUB_RUN_ID}x${GITHUB_RUN_ATTEMPT}"
work="$RUNNER_TEMP/$COMPOSE_PROJECT_NAME"
export DB_PASSWORD
if [[ $1 == task01 ]]; then
  umask 077
  mkdir "$work"
  openssl rand -hex 24 > "$work/db"
  # The disposable image starts with the public first-login value from task03.
  initial=$(awk -F '`' '/^- Password:/{print $2}' task03-login/README.md)
  [[ -n $initial ]]
  printf 'machine 127.0.0.1 login admin password %s\n' "$initial" > "$work/auth"
fi
DB_PASSWORD=$(cat "$work/db")
base=http://127.0.0.1:18081/artifactory
router=http://127.0.0.1:18082
repo=example-repo-local
path="ci-$GITHUB_RUN_ID/myapp/1.3.0"
file=myapp-1.3.0.tar.gz
url="$base/$repo/$path/$file"
storage="$base/api/storage/$repo/$path/$file"
request=(curl -sS --max-time 45 --netrc-file "$work/auth")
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
  task03)
    printf '%s\n' "$GITHUB_RUN_ID" > "$work/identity.txt"
    code=$("${request[@]}" -T "$work/identity.txt" -o "$work/identity.json" -w '%{http_code}' "$base/$repo/ci-$GITHUB_RUN_ID/identity.txt")
    echo "Authenticated PUT HTTP $code"
    [[ $code == 201 ]]
    jq -e '.createdBy == "admin" and .repo == "example-repo-local"' "$work/identity.json"
    ;;
  task05)
    "${request[@]}" -f "$base/api/repositories" | jq -e '.[] | select(.key=="example-repo-local" and .type=="LOCAL" and .packageType=="Generic")'
    ;;
  task07)
    tar -czf "$work/$file" -C pro02-publish/myapp VERSION main.py
    code=$("${request[@]}" -T "$work/$file" -o "$work/upload" -w '%{http_code}' "$url")
    echo "PUT HTTP $code"
    [[ $code == 201 ]]
    jq -e --arg repo "$repo" '.repo==$repo and (.checksums.sha256|length==64)' "$work/upload"
    ;;
  task09)
    "${request[@]}" -f "$url" -o "$work/download"
    cmp "$work/$file" "$work/download"
    tar -tzf "$work/download"
    ;;
  task10)
    actual=$(sha256sum "$work/download" | cut -d' ' -f1)
    expected=$("${request[@]}" -f "$storage" | jq -er .checksums.sha256)
    echo "download $actual / API $expected"
    [[ $actual == "$expected" ]]
    ;;
  task12)
    "${request[@]}" -f "$storage" | jq -e --arg path "/$path/$file" '.path==$path and (.size|tonumber)>0'
    ;;
  task14)
    sum=$(sha256sum "$work/$file" | cut -d' ' -f1)
    for mode in valid invalid; do
      if [[ $mode == valid ]]; then expected=201; else expected=409; sum=0000; fi
      code=$("${request[@]}" -H "X-Checksum-Sha256:$sum" -T "$work/$file" -o "$work/$mode" -w '%{http_code}' "$base/$repo/$mode/$file")
      echo "$mode PUT HTTP $code"
      [[ $code == "$expected" ]]
    done
    code=$("${request[@]}" -o /dev/null -w '%{http_code}' "$base/api/storage/$repo/invalid/$file")
    echo "rejected path HTTP $code"
    [[ $code == 404 ]]
    ;;
  task15)
    query=$(jq -nc --arg repo "$repo" --arg path "$path" '{repo:$repo,path:$path}')
    "${request[@]}" -f -H 'Content-Type: text/plain' -d "items.find($query)" "$base/api/search/aql" |
      jq -e --arg file "$file" '(.results|length)==1 and .results[0].name==$file'
    ;;
  *) exit 2 ;;
esac
