#!/bin/bash
# One-time setup: connects the off-server backup copy (harithma-offsite) to Google Drive.
# Run it yourself on the server, as root:  sudo harithma-offsite-connect
#
# It asks for the Google client ID and secret, prints the one command to run on a
# computer with a browser, takes the code that command prints, and asks for the
# backup password. Nothing you type is shown or logged. It then uploads a small test
# file, reads it back and deletes it.
#
# Installed as /usr/local/bin/harithma-offsite-connect:
#   sudo install -o root -g root -m 755 deployment/server/harithma-offsite-connect.sh /usr/local/bin/harithma-offsite-connect
set -euo pipefail
umask 077
CONF_DIR=/root/.config/rclone
CONF=$CONF_DIR/rclone.conf
FOLDER=HarithmaPOS-backups

[[ $EUID -eq 0 ]] || { echo "Run it as root: sudo harithma-offsite-connect"; exit 1; }
command -v rclone >/dev/null || { echo "rclone is not installed."; exit 1; }
if grep -qs '^\[gdrive' "$CONF"; then
    read -rp "Google Drive is already connected. Replace that connection? [y/N] " again
    [[ "$again" =~ ^[yY] ]] || exit 0
fi

echo
echo "Step 1 of 3: the Google client (from Google Cloud Console → Clients)."
read -rp  "  Client ID: " CLIENT_ID
read -rsp "  Client secret (hidden): " CLIENT_SECRET; echo
[[ "$CLIENT_ID" == *.apps.googleusercontent.com && -n "$CLIENT_SECRET" ]] \
    || { echo "That doesn't look like a Google client ID (it ends in .apps.googleusercontent.com)."; exit 1; }

BLOB=$(CLIENT_ID="$CLIENT_ID" CLIENT_SECRET="$CLIENT_SECRET" python3 -c '
import base64, json, os
print(base64.urlsafe_b64encode(json.dumps({"client_id": os.environ["CLIENT_ID"],
      "client_secret": os.environ["CLIENT_SECRET"], "scope": "drive.file"}).encode()).decode().rstrip("="))')

echo
echo "Step 2 of 3: on your own computer, in the folder where you unzipped rclone, run:"
echo
echo "    rclone authorize \"drive\" \"$BLOB\""
echo
echo "  (on Windows: .\\rclone.exe authorize ... in PowerShell)."
echo "  Sign in as the shop's Google account and allow access. rclone then prints a long"
echo "  line between \"Paste the following\" and \"<---End paste\" (it starts with eyJ0b2tl;"
echo "  older rclone versions print {\"access_token\": ... instead). Copy that whole line."
printf '  Paste it here (hidden), then press Enter twice: '
PASTED=""
while IFS= read -rs line; do [[ -z "$line" ]] && break; PASTED+="$line"; done; echo
# rclone 1.6x+ prints the token wrapped as base64 JSON {"token": "<token json>"};
# older versions print the token JSON itself. Accept both; keep only the token JSON.
TOKEN=$(PASTED="$PASTED" python3 - 2>/dev/null <<'PY2'
import base64, json, os
text = ''.join(os.environ['PASTED'].split())          # drop spaces / line breaks from copying
if not text.startswith('{'):
    text = base64.urlsafe_b64decode(text + '=' * (-len(text) % 4)).decode()
data = json.loads(text)
if isinstance(data, dict) and 'token' in data and 'refresh_token' not in data:
    data = data['token']
    data = json.loads(data) if isinstance(data, str) else data
assert isinstance(data, dict) and data.get('refresh_token')
print(json.dumps(data, separators=(',', ':')))
PY2
) || TOKEN=""
unset PASTED
[[ -n "$TOKEN" ]] || { echo "That isn't what rclone printed. Copy the whole line between \"Paste the following\" and \"<---End paste\", then run harithma-offsite-connect again."; exit 1; }

echo
echo "Step 3 of 3: the backup password. It encrypts the files in Drive."
echo "  WRITE IT DOWN somewhere safe off this server. Without it, the copies in Drive can't be opened."
while true; do
    read -rsp "  Backup password (at least 12 characters, hidden): " P1; echo
    read -rsp "  Same again: " P2; echo
    [[ "$P1" == "$P2" ]] || { echo "  They don't match, try again."; continue; }
    [[ ${#P1} -ge 12 ]] || { echo "  Too short, try again."; continue; }
    break
done
OBSCURED=$(printf '%s' "$P1" | rclone obscure -)
unset P1 P2

mkdir -p "$CONF_DIR" && chmod 700 "$CONF_DIR"
NEW=$(mktemp "$CONF_DIR/rclone.conf.XXXX")
# Keep any other rclone connections; replace only ours.
if [[ -f "$CONF" ]]; then
    awk '/^\[/{skip = ($0 == "[gdrive]" || $0 == "[gdrive-crypt]")} !skip' "$CONF" > "$NEW"
fi
cat >> "$NEW" <<EOF
[gdrive]
type = drive
client_id = $CLIENT_ID
client_secret = $CLIENT_SECRET
scope = drive.file
token = $TOKEN

[gdrive-crypt]
type = crypt
remote = gdrive:$FOLDER
filename_encryption = standard
directory_name_encryption = true
password = $OBSCURED

EOF
chmod 600 "$NEW" && mv "$NEW" "$CONF"
unset CLIENT_SECRET TOKEN OBSCURED

echo
echo "Testing: upload a small file, read it back, delete it ..."
TEST=$(mktemp); date -u +%FT%TZ > "$TEST"
if rclone --config "$CONF" copyto "$TEST" gdrive-crypt:connect-test.txt --log-level ERROR \
   && cmp -s "$TEST" <(rclone --config "$CONF" cat gdrive-crypt:connect-test.txt --log-level ERROR) \
   && rclone --config "$CONF" deletefile gdrive-crypt:connect-test.txt --log-level ERROR; then
    rm -f "$TEST"
    echo "Connected. A folder \"$FOLDER\" is now in that Google Drive."
    echo "Backups go there every night after the nightly backup. To copy now: sudo harithma-offsite"
else
    rm -f "$TEST"
    echo "The test did not work: see the error above. Run harithma-offsite-connect again to retry."
    exit 1
fi
