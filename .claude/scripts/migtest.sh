#!/bin/bash
# Test migrations on a throwaway copy of the live database, never the live one.
#
#   .claude/scripts/migtest.sh            copy, upgrade, downgrade one step, upgrade, drop the copy
#   .claude/scripts/migtest.sh keep       same, but keep the copy (harithma_migtest) for queries
#   .claude/scripts/migtest.sh db <args>  run `flask db <args>` against an existing copy
#   .claude/scripts/migtest.sh drop       drop the copy
#
# MIGTEST_FROM=dev copies the dev site's database (harithma_dev) instead: it has more data in it.
#
# Prints no secret values. Refuses to run unless the database address names the copy.
set -euo pipefail
cd "$(dirname "$0")/../.."
COPY_DB=harithma_migtest
LIVE_DB=harithma_pos            # the name in production's .env, swapped for the copy's
SOURCE_DB=$LIVE_DB
[[ "${MIGTEST_FROM:-}" == dev ]] && SOURCE_DB=harithma_dev

psql_as_postgres() { (cd /tmp && sudo -u postgres "$@"); }

flask_db_on_copy() {
    set -a; . /opt/harithma-pos/.env; set +a
    local live="$HARITHMA_DATABASE_URI"
    local copy="${live/\/$LIVE_DB/\/$COPY_DB}"
    if [[ "$copy" == "$live" || "$copy" != *"/$COPY_DB"* ]]; then
        echo "REFUSING: could not point the database address at $COPY_DB" >&2
        exit 2
    fi
    HARITHMA_DATABASE_URI="$copy" venv/bin/python -I - <<'PY'
import os, sys
from urllib.parse import urlparse
name = urlparse(os.environ['HARITHMA_DATABASE_URI']).path.lstrip('/')
if name != 'harithma_migtest':
    sys.exit(f"REFUSING: the address names {name!r}, not harithma_migtest")
PY
    local out status
    out=$(HARITHMA_DATABASE_URI="$copy" FLASK_APP=app.py venv/bin/flask db "$@" 2>&1) && status=0 || status=$?
    printf '%s\n' "$out" | grep -v -E 'Context impl|Will assume' || true
    [[ -z "$(printf '%s' "$out" | grep -E 'Running (upgrade|downgrade)')" && "$1" =~ ^(upgrade|downgrade)$ ]] && echo "(nothing to run)"
    return $status
}

live_version() { psql_as_postgres psql -d "$SOURCE_DB" -Atc 'select version_num from alembic_version'; }

make_copy() {
    psql_as_postgres dropdb --if-exists "$COPY_DB" 2>/dev/null || true
    psql_as_postgres createdb -O harithma_user "$COPY_DB"
    # "errors ignored on restore: 2" is expected (ownership of extensions) and harmless.
    psql_as_postgres pg_dump -Fc "$SOURCE_DB" | (cd /tmp && sudo -u postgres pg_restore -d "$COPY_DB" --no-owner --role=harithma_user) 2>&1 | tail -1 || true
}

case "${1:-}" in
    db)   shift; flask_db_on_copy "$@" ;;
    drop) psql_as_postgres dropdb --if-exists "$COPY_DB" && echo "Copy dropped." ;;
    ""|keep)
        before=$(live_version)
        echo "$SOURCE_DB is at $before."
        make_copy
        failed=""
        echo "--- heads"; flask_db_on_copy heads || failed="heads"
        if [[ -z "$failed" ]]; then echo "--- upgrade"; flask_db_on_copy upgrade || failed="upgrade"; fi
        # A downgrade may refuse on purpose (its own data checks); that is reported, not fatal.
        if [[ -z "$failed" ]]; then
            echo "--- downgrade one step"
            if flask_db_on_copy downgrade; then
                echo "--- upgrade again"; flask_db_on_copy upgrade || failed="upgrade again"
            else
                echo "(the downgrade refused: read its message above; fine if the migration guards live data on purpose)"
            fi
        fi
        echo "Copy is at $(psql_as_postgres psql -d "$COPY_DB" -Atc 'select version_num from alembic_version')."
        after=$(live_version)
        [[ "$after" == "$before" ]] && echo "$SOURCE_DB unchanged ($after)." || echo "WARNING: $SOURCE_DB changed: $before -> $after"
        if [[ "${1:-}" == keep ]]; then
            echo "Copy kept as $COPY_DB. Drop it with: .claude/scripts/migtest.sh drop"
        else
            psql_as_postgres dropdb "$COPY_DB" && echo "Copy dropped."
        fi
        if [[ -n "$failed" ]]; then echo "FAILED at: $failed"; exit 1; fi
        echo "OK"
        ;;
    *) echo "Usage: $0 [keep | db <flask db args> | drop]" >&2; exit 1 ;;
esac
