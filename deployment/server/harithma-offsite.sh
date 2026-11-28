#!/bin/bash
# Copies the production database backups to Google Drive, encrypted, so they survive
# the loss of this server. Run by harithma-backup after each nightly backup.
#
# Installed as /usr/local/bin/harithma-offsite (root-owned copy):
#   sudo install -o root -g root -m 755 deployment/server/harithma-offsite.sh /usr/local/bin/harithma-offsite
# Connect it once with harithma-offsite-connect (docs/DEPLOYMENT.md section 4, "Google Drive backups").
#
# In Drive (folder HarithmaPOS-backups, file names and contents encrypted by rclone crypt):
#   nightly/   every nightly backup for 31 days, then the 1st of each month for 400 days
#   releases/  the backup taken before each production deploy, for 90 days
# Deleted copies go to Drive's bin, which Google empties after 30 days.
#
# Writes the result to /var/lib/harithma-backup/offsite.json for the developer page.
# Prints no secrets. Exit 0 = copied and checked, 1 = failed, 3 = not connected yet.
set -uo pipefail

REMOTE=gdrive-crypt:
NIGHTLY_DIR=/root/backups/nightly
RELEASE_DIR=/root/backups/predeploy
STATUS_DIR=${HARITHMA_OFFSITE_STATUS_DIR:-/var/lib/harithma-backup}   # the variables are for tests
STATUS=$STATUS_DIR/offsite.json
export RCLONE_CONFIG=${HARITHMA_RCLONE_CONFIG:-/root/.config/rclone/rclone.conf}   # overridable for tests
RC=(rclone --config "$RCLONE_CONFIG" --contimeout 30s --timeout 5m --retries 3 --low-level-retries 5 --stats 0 --log-level ERROR)

mkdir -p "$STATUS_DIR" && chmod 755 "$STATUS_DIR"
exec 9>"$STATUS_DIR/offsite.lock"
flock -n 9 || { echo "An off-site copy is already running."; exit 1; }

say() { echo "[$(date -u +%FT%TZ)] $*"; }

status() {   # $1 = result (ok | failed | not_connected), $2 = note, $3 = newest nightly name
    python3 - "$1" "$2" "${3:-}" "$STATUS" <<'PY'
import json, os, sys, datetime
result, note, newest, path = sys.argv[1:5]
data = {}
try:
    with open(path) as f:
        data = json.load(f)
except (OSError, ValueError):
    pass
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
data.update({'last_run': now, 'result': result, 'note': note})
if result == 'ok':
    data.update({'last_success': now, 'newest_nightly': newest})
tmp = path + '.tmp'
with open(tmp, 'w') as f:
    json.dump(data, f)
os.chmod(tmp, 0o644)
os.replace(tmp, path)
PY
}

fail() { say "Off-site copy FAILED: $1"; status failed "$1"; exit 1; }

if ! grep -qs '^\[gdrive-crypt\]' "$RCLONE_CONFIG"; then
    say "Off-site copy is not connected yet: run harithma-offsite-connect (docs/DEPLOYMENT.md)."
    status not_connected "Not connected to Google Drive yet."
    exit 3
fi

newest=$(ls -1t "$NIGHTLY_DIR"/harithma_pos_*.dump 2>/dev/null | head -1)
[[ -n "$newest" ]] || fail "No nightly backup found in $NIGHTLY_DIR."

# Copy whatever Drive doesn't have yet. The age limits stay under the tidy-up ages below,
# so a copy removed from Drive is never uploaded again.
"${RC[@]}" copy "$NIGHTLY_DIR" "${REMOTE}nightly" --include 'harithma_pos_*.dump' --max-age 30d \
    || fail "Uploading the nightly backups did not work."
if [[ -d "$RELEASE_DIR" ]]; then
    "${RC[@]}" copy "$RELEASE_DIR" "${REMOTE}releases" --include 'predeploy_*.dump' --max-age 89d \
        || fail "Uploading the release backups did not work."
fi

# Check the newest copy really is in Drive and matches (cryptcheck compares the
# encrypted file with the local one).
"${RC[@]}" cryptcheck "$NIGHTLY_DIR" "${REMOTE}nightly" --include "$(basename "$newest")" --one-way \
    || fail "The copy of $(basename "$newest") in Drive does not match."

# Tidy up. Keep the 1st of each month for a year; never touch anything newer than 31 days.
"${RC[@]}" delete "${REMOTE}nightly" --min-age 31d --exclude 'harithma_pos_??????01_*.dump' \
    || say "Warning: could not remove old nightly copies."
"${RC[@]}" delete "${REMOTE}nightly" --min-age 400d || say "Warning: could not remove old monthly copies."
"${RC[@]}" delete "${REMOTE}releases" --min-age 90d || say "Warning: could not remove old release copies."

count=$("${RC[@]}" lsf "${REMOTE}nightly" 2>/dev/null | wc -l)
say "Off-site copy OK: $(basename "$newest") is in Google Drive ($count nightly copies there)."
status ok "$count nightly copies in Google Drive." "$(basename "$newest")"
