#!/bin/bash
# Wait for a pushed commit to be deployed, then check the live service.
#
#   .claude/scripts/deploy-check.sh [sha]       production (branch main), default: HEAD
#   .claude/scripts/deploy-check.sh dev [sha]   the dev site (branch dev)
#
# Waits up to 15 minutes for the deploy log to show the commit, then reports the
# deploy result, the service state, the database's migration version and any
# errors in the service log since the deploy.
set -uo pipefail
cd "$(dirname "$0")/../.."
if [[ "${1:-}" == dev ]]; then
    shift
    LOG=/var/lib/harithma-deploy-dev/history.jsonl SERVICE=harithma-pos-dev DB=harithma_dev
    LOGIN_URL=http://127.0.0.1:8081/app/login   # the public address asks for the dev password first
else
    LOG=/var/lib/harithma-deploy/history.jsonl SERVICE=harithma-pos DB=harithma_pos
    LOGIN_URL=https://harithma.lk/app/login
fi
sha=$(git rev-parse "${1:-HEAD}")
short=${sha:0:7}

echo "Waiting for the deploy of $short ..."
for _ in $(seq 1 60); do
    grep -qs "\"to\":\"$short" "$LOG" && break
    sleep 15
done
line=$(grep -s "\"to\":\"$short" "$LOG" | tail -1)
if [[ -z "$line" ]]; then
    echo "No deploy of $short after 15 minutes. Check the GitHub Actions run (tests may have failed)."
    exit 1
fi

python3 - "$line" <<'PY'
import json, sys
d = json.loads(sys.argv[1])
print(f"Deploy: {d.get('result')} at {d.get('time')} ({d.get('from','')[:7]} -> {d.get('to','')[:7]}), "
      f"tests passed {d.get('tests_passed')}, failed {d.get('tests_failed')}, backup {d.get('backup')}")
PY
deployed_at=$(date -d "$(python3 -c 'import json,sys; print(json.loads(sys.argv[1])["time"])' "$line")" '+%Y-%m-%d %H:%M:%S')

echo "Service: $(systemctl is-active $SERVICE)"
echo "Database migration: $(cd /tmp && sudo -u postgres psql -d $DB -Atc 'select version_num from alembic_version')"
# Web request lines (gunicorn's access log) are left out: bots ask for URLs like /logs/error.log.
app_log() { journalctl -u $SERVICE --since "$deployed_at" --no-pager 2>/dev/null | grep -v -E '"(GET|POST|HEAD|PUT|DELETE|OPTIONS|PATCH) [^"]* HTTP/[0-9.]+"'; }
errors=$(app_log | grep -cE 'Traceback|\bERROR\b|\bCRITICAL\b|Exception')
echo "Errors in the service log since the deploy: $errors"
[[ "$errors" -gt 0 ]] && app_log | grep -E -A3 'Traceback|\bERROR\b|\bCRITICAL\b|Exception' | tail -30
code=$(curl -s -o /dev/null -w '%{http_code}' "$LOGIN_URL")
echo "Login page: HTTP $code"
grep -q '"result":"success"' <<<"$line" && [[ "$code" == 200 ]] && [[ "$errors" -eq 0 ]]
