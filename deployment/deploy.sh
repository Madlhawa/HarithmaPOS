#!/bin/bash
# Sets up Harithma POS on a new Ubuntu 22.04 server: production, optionally the dev
# site, nightly backups with an encrypted copy in Google Drive, and the GitHub deploys.
# docs/DEPLOYMENT.md walks through it step by step, with the manual parts.
#
#   sudo bash deploy.sh --domain harithma.lk [options]
#
# Where production's data comes from (pick one; without any, it starts empty):
#   --restore FILE            a pg_dump -Fc backup file on this server
#   --restore-from-drive WHICH
#                             a backup from the Google Drive copy: "latest" (the newest
#                             nightly or pre-release backup) or a file name such as
#                             harithma_pos_20261128_210001.dump. Asks you to connect Drive
#                             first if it isn't connected yet.
#
# Options:
#   --domain NAME        Production site name. Gets an HTTPS certificate once DNS points here.
#                        Leave it out to serve plain HTTP by IP address (testing only).
#   --dev-domain NAME    Also set up the dev site (branch dev) on this name, behind its own
#                        password, e.g. dev.harithma.lk.
#   --dev-data copy|empty
#                        The dev site's starting data: a copy of production (default; SMS
#                        details removed) or empty.
#   --email ADDRESS      Contact address for Let's Encrypt expiry notices (optional).
#   --developer EMAILS   Who may open the developer page (comma-separated app emails).
#   --deploy-key "KEY"   Public half of the GitHub Actions deploy key (ssh-ed25519 ...).
#                        It is locked so it can only run the deploy script.
#   --branch NAME        Production branch (default main).
#   --no-swap            Do not add a 2 GB swap file.
#
# Safe to run again: it never deletes the app folders, the databases or the .env files,
# and never loads a backup into a database that already has tables. Run it again after
# doing an "ACTION NEEDED" step (DNS, Drive, ...) to pick up where it left off.
#
# Every step you must do by hand is printed as "ACTION NEEDED" where it comes up, and
# all of them again, numbered, at the end. It stops only when it can't go on without
# you (exit code 3), and says what to do and what to run next.
set -euo pipefail

APP_USER=harithma
APP_DIR=/opt/harithma-pos
GIT_REPO=https://github.com/Madlhawa/HarithmaPOS.git
DB_NAME=harithma_pos
DB_USER=harithma_user
SERVICE=harithma-pos

DEV_USER=harithmadev
DEV_DIR=/opt/harithma-pos-dev
DEV_DB=harithma_dev
DEV_DB_USER=harithma_dev_user
DEV_SERVICE=harithma-pos-dev
DEV_BRANCH=dev
DEV_HTPASSWD=/etc/nginx/harithma-dev.htpasswd

RCLONE_CONF=/root/.config/rclone/rclone.conf
RESTORE_DIR=/root/backups/restore

DOMAIN=""; DEV_DOMAIN=""; DEV_DATA=copy; EMAIL=""; DEVELOPERS=""; RESTORE=""; FROM_DRIVE=""
DEPLOY_KEY=""; BRANCH=main; SWAP=yes
ARGS=("$@")
while [[ $# -gt 0 ]]; do
    case "$1" in
        --domain) DOMAIN=${2:?}; shift 2 ;;
        --dev-domain) DEV_DOMAIN=${2:?}; shift 2 ;;
        --dev-data) DEV_DATA=${2:?}; shift 2 ;;
        --email) EMAIL=${2:?}; shift 2 ;;
        --developer) DEVELOPERS=${2:?}; shift 2 ;;
        --restore) RESTORE=${2:?}; shift 2 ;;
        --restore-from-drive) FROM_DRIVE=${2:?}; shift 2 ;;
        --deploy-key) DEPLOY_KEY=${2:?}; shift 2 ;;
        --branch) BRANCH=${2:?}; shift 2 ;;
        --no-swap) SWAP=no; shift ;;
        -h|--help) sed -n '2,38p' "$0"; exit 0 ;;
        *) echo "Unknown option: $1 (see --help)"; exit 2 ;;
    esac
done

[[ $EUID -eq 0 ]] || { echo "Run as root: sudo bash $0 ..."; exit 1; }
name_ok() { [[ -z "$1" || "$1" =~ ^[a-z0-9.-]+\.[a-z]{2,}$ ]]; }
name_ok "$DOMAIN" || { echo "--domain must be a plain name like harithma.lk"; exit 2; }
name_ok "$DEV_DOMAIN" || { echo "--dev-domain must be a plain name like dev.harithma.lk"; exit 2; }
[[ -z "$DEV_DOMAIN" || "$DEV_DOMAIN" != "$DOMAIN" ]] || { echo "--dev-domain must differ from --domain"; exit 2; }
[[ "$DEV_DATA" =~ ^(copy|empty)$ ]] || { echo "--dev-data must be copy or empty"; exit 2; }
if [[ -n "$EMAIL" && ! "$EMAIL" =~ ^[^@[:space:]]+@[^@[:space:]]+\.[a-z]{2,}$ ]]; then echo "--email must be an email address"; exit 2; fi
if [[ "$EMAIL" =~ @(example\.(com|org|net)|localhost)$ ]]; then
    echo "--email $EMAIL: Let's Encrypt refuses example addresses. Give a real one, or leave --email out."; exit 2
fi
[[ -z "$RESTORE" || -z "$FROM_DRIVE" ]] || { echo "Use either --restore or --restore-from-drive, not both."; exit 2; }
[[ -z "$RESTORE" || -r "$RESTORE" ]] || { echo "Cannot read $RESTORE"; exit 2; }
[[ -z "$FROM_DRIVE" || "$FROM_DRIVE" == latest || "$FROM_DRIVE" =~ ^[A-Za-z0-9_.-]+\.dump$ ]] \
    || { echo "--restore-from-drive takes \"latest\" or a backup file name ending in .dump"; exit 2; }
if [[ -n "$DEPLOY_KEY" && ! "$DEPLOY_KEY" =~ ^ssh-(ed25519|rsa)\ [A-Za-z0-9+/=]+(\ .*)?$ ]]; then
    echo "--deploy-key must be a public key line (ssh-ed25519 AAAA...)"; exit 2
fi
RESTORE=${RESTORE:+$(realpath "$RESTORE")}
. /etc/os-release
[[ "${VERSION_ID:-}" == "22.04" ]] || echo "Note: tested on Ubuntu 22.04 (Python 3.10); this is ${PRETTY_NAME:-unknown}."

# ---------------------------------------------------------------- helpers
SCRIPT_START=$(date -u +%FT%TZ)
RERUN="sudo bash $APP_DIR/deployment/deploy.sh $(printf '%q ' "${ARGS[@]}")"
TODO=()
step() { echo; echo "==> $*"; }
# A manual step that can wait: shown now and again in the list at the end.
need() { TODO+=("$1"); echo; echo "  >> ACTION NEEDED: $1"; }
# A manual step the script can't go past: say what to do, how to continue, and stop.
stop_for() {
    echo
    echo "  >> STOPPED, ACTION NEEDED: $1"
    echo "  >> Then run this script again; it continues from here:"
    echo "       $RERUN"
    exit 3
}
interactive() { [[ -t 0 && -t 1 ]]; }
as_app() { su -s /bin/bash - "$APP_USER" -c "cd $APP_DIR && $1"; }
as_dev() { su -s /bin/bash - "$DEV_USER" -c "cd $DEV_DIR && $1"; }
psql_root() { (cd /tmp && sudo -u postgres psql -v ON_ERROR_STOP=1 -Atq "$@"); }
db_exists() { [[ -n "$(psql_root -c "select 1 from pg_database where datname='$1'")" ]]; }
db_has_tables() { [[ -n "$(psql_root -d "$1" -c "select 1 from pg_tables where schemaname='public' limit 1")" ]]; }
env_set() {   # $1 = .env file, $2 = key, $3 = value: add or replace one line
    if grep -q "^$2=" "$1"; then sed -i "s|^$2=.*|$2=$3|" "$1"; else echo "$2=$3" >> "$1"; fi
}
env_get() { grep -m1 "^$2=" "$1" 2>/dev/null | cut -d= -f2- || true; }
flask_upgrade() {   # $1 = as_app | as_dev: run the migrations; stop if they fail
    local out
    if out=$("$1" "set -a && . ./.env && set +a && venv/bin/flask db upgrade" 2>&1); then
        printf '%s\n' "$out" | grep -vE 'Context impl|Will assume' || true
    else
        printf '%s\n' "$out" | tail -20
        echo "The database update (flask db upgrade) failed: see the error above. Nothing else was changed after it."
        exit 1
    fi
}
wait_for() {   # $1 = URL, $2 = service: up to 40 s
    for _ in $(seq 1 20); do
        sleep 2
        curl -fsS -o /dev/null --max-time 5 "$1" && { echo "$2 is answering."; return 0; }
    done
    echo "$2 did not start. See: journalctl -u $2 -n 50"; return 1
}
reaches_here() {   # $1 = name: does http://name/ reach this server? (serves a random file)
    local token got
    token=check-$(openssl rand -hex 8)
    mkdir -p /var/www/html/.well-known/acme-challenge
    echo "$token" > "/var/www/html/.well-known/acme-challenge/$token"
    got=$(curl -fsS --max-time 10 "http://$1/.well-known/acme-challenge/$token" 2>/dev/null || true)
    rm -f "/var/www/html/.well-known/acme-challenge/$token"
    [[ "$got" == "$token" ]]
}
SERVER_IP=$(hostname -I | awk '{print $1}')
SRC=$APP_DIR/deployment/server
drive_connected() { grep -qs '^\[gdrive-crypt\]' "$RCLONE_CONF"; }
CONNECT_HELP="Connect the Google Drive backup copy: docs/DEPLOYMENT.md section 4 (\"Google Drive backups\"): steps 1-6 in Google Cloud and on your computer (skip 1-5 if you already have the Client ID and secret), then run: sudo harithma-offsite-connect"

# ---------------------------------------------------------------- system
step "System packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get upgrade -yq
apt-get install -yq python3 python3-venv python3-pip python3-dev libpq-dev \
    postgresql postgresql-contrib nginx git curl ufw unattended-upgrades \
    certbot python3-certbot-nginx

step "Automatic security updates"
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
EOF

step "Firewall: SSH, HTTP and HTTPS only"
ufw limit OpenSSH >/dev/null   # allowed, but an address opening 6+ connections in 30 s is blocked
ufw allow 80/tcp >/dev/null
ufw allow 443/tcp >/dev/null
ufw --force enable >/dev/null
ufw status | head -3

if [[ $SWAP == yes ]] && ! swapon --show | grep -q .; then
    step "2 GB swap file"
    fallocate -l 2G /swapfile
    chmod 600 /swapfile
    mkswap /swapfile >/dev/null
    swapon /swapfile
    grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

step "rclone (copies the backups to Google Drive)"
if command -v rclone >/dev/null; then
    rclone version | head -1
else
    # The official package, checked against the checksum list published with it.
    TMP=$(mktemp -d)
    V=$(curl -fsS https://downloads.rclone.org/version.txt | awk '{print $2}')
    F=rclone-$V-linux-$(dpkg --print-architecture).deb
    curl -fsS -o "$TMP/$F" "https://downloads.rclone.org/$V/$F"
    curl -fsS -o "$TMP/SHA256SUMS" "https://downloads.rclone.org/$V/SHA256SUMS"
    (cd "$TMP" && grep " $F\$" SHA256SUMS | sha256sum -c -)
    dpkg -i "$TMP/$F" >/dev/null
    rm -rf "$TMP"
    rclone version | head -1
fi

step "GitHub command-line tool (gh), for Claude Code's releases"
if ! command -v gh >/dev/null; then
    install -d -m 755 /etc/apt/keyrings
    curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg -o /etc/apt/keyrings/githubcli-archive-keyring.gpg
    chmod 644 /etc/apt/keyrings/githubcli-archive-keyring.gpg
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" \
        > /etc/apt/sources.list.d/github-cli.list
    apt-get update -q
    apt-get install -yq gh
fi
gh --version | head -1
if gh auth status >/dev/null 2>&1; then
    echo "gh is signed in."
else
    need "Optional, only if Claude Code works on this server: sign gh in to GitHub with a fine-grained token (docs/DEPLOYMENT.md section 5, step 5)."
fi

# ---------------------------------------------------------------- production code
step "App user and code ($APP_DIR, branch $BRANCH)"
id "$APP_USER" &>/dev/null || useradd --system --shell /bin/bash --home-dir "$APP_DIR" --user-group "$APP_USER"
mkdir -p "$APP_DIR"
chown "$APP_USER:$APP_USER" "$APP_DIR"
if [[ -d "$APP_DIR/.git" ]]; then
    echo "Code already here; updating to origin/$BRANCH."
    as_app "git fetch --quiet origin && git checkout --quiet $BRANCH && git reset --hard --quiet origin/$BRANCH"
elif [[ -z "$(ls -A "$APP_DIR")" ]]; then
    as_app "git clone --quiet -b $BRANCH $GIT_REPO $APP_DIR"
else
    echo "$APP_DIR has files but is not a git checkout. Move them away and run again."; exit 1
fi
as_app "git log -1 --format='Code is at %h %s'"

step "Python packages"
[[ -x "$APP_DIR/venv/bin/python" ]] || as_app "python3 -m venv venv"
as_app "venv/bin/pip install --quiet --upgrade pip && venv/bin/pip install --quiet -r requirements.txt"

step "Backup scripts"
install -o root -g root -m 755 "$SRC/harithma-backup.sh" /usr/local/bin/harithma-backup
install -o root -g root -m 755 "$SRC/harithma-offsite.sh" /usr/local/bin/harithma-offsite
install -o root -g root -m 755 "$SRC/harithma-offsite-connect.sh" /usr/local/bin/harithma-offsite-connect
install -o root -g root -m 644 "$SRC/harithma-backup.cron" /etc/cron.d/harithma-backup
echo "Nightly backup at 21:00 UTC, then the Google Drive copy."

# ---------------------------------------------------------------- production database
step "Production database ($DB_NAME)"
systemctl enable --now postgresql >/dev/null
if [[ ! -f "$APP_DIR/.env" ]]; then
    DB_PASSWORD=$(openssl rand -hex 24)
    if [[ -n "$(psql_root -c "select 1 from pg_roles where rolname='$DB_USER'")" ]]; then
        psql_root -c "alter role $DB_USER with login password '$DB_PASSWORD'"
    else
        psql_root -c "create role $DB_USER with login password '$DB_PASSWORD'"
    fi
    psql_root -c "alter role $DB_USER set timezone to 'UTC'"
    (umask 077; cat > "$APP_DIR/.env" <<EOF
HARITHMA_DATABASE_URI=postgresql://$DB_USER:$DB_PASSWORD@localhost:5432/$DB_NAME
HARITHMA_SECRET_KEY=$(openssl rand -hex 32)
FLASK_APP=app.py
FLASK_ENV=production
# Secure cookies need HTTPS; deploy.sh turns this on once the certificate is in place.
HARITHMA_COOKIE_SECURE=false
HARITHMA_DEVELOPER_EMAILS=
# Optional: the email account for password-reset emails. It can also be set on the
# Settings page once signed in. (SMS is set on the Settings page.)
HARITHMA_EMAIL=
HARITHMA_PASSWORD=
EOF
    )
    echo "Wrote $APP_DIR/.env with a new database password and secret key (not shown)."
else
    echo "Keeping the existing $APP_DIR/.env."
fi
chown "$APP_USER:$APP_USER" "$APP_DIR/.env"
chmod 600 "$APP_DIR/.env"
[[ -z "$DEVELOPERS" ]] || env_set "$APP_DIR/.env" HARITHMA_DEVELOPER_EMAILS "$DEVELOPERS"
db_exists "$DB_NAME" || psql_root -c "create database $DB_NAME owner $DB_USER"

if [[ -n "$FROM_DRIVE" ]] && db_has_tables "$DB_NAME"; then
    echo "The database already has tables, so nothing is fetched from Google Drive (it never overwrites data)."
elif [[ -n "$FROM_DRIVE" ]]; then
    step "Fetching the backup from Google Drive"
    if ! drive_connected; then
        if interactive; then
            echo "Google Drive isn't connected on this server yet. You need, from docs/DEPLOYMENT.md"
            echo "section 4 (\"Google Drive backups\"): the Client ID and secret (steps 1-5, or the ones you"
            echo "already have), rclone on your computer (step 6), and the SAME backup password"
            echo "the backups were made with."
            read -rp "Connect now? [Y/n] " answer
            if [[ ! "$answer" =~ ^[nN] ]]; then harithma-offsite-connect || true; fi
        fi
        drive_connected || stop_for "$CONNECT_HELP. Use the same backup password as before, or the backups in Drive can't be opened."
    fi
    LIST=$(mktemp)
    for dir in nightly releases; do
        rclone --config "$RCLONE_CONF" lsf --format tp --files-only "gdrive-crypt:$dir" 2>/dev/null \
            | sed "s|;|;$dir/|" >> "$LIST" || true
    done
    if [[ "$FROM_DRIVE" == latest ]]; then
        PICK=$(sort -r "$LIST" | head -1 | cut -d';' -f2)
    else
        PICK=$(cut -d';' -f2 "$LIST" | grep -m1 "/$FROM_DRIVE\$" || true)
    fi
    rm -f "$LIST"
    if [[ -z "$PICK" ]]; then
        echo "Backups in Google Drive:"
        for dir in nightly releases; do rclone --config "$RCLONE_CONF" lsf "gdrive-crypt:$dir" 2>/dev/null | sed "s|^|  $dir/|" | tail -5; done
        stop_for "No backup \"$FROM_DRIVE\" was found in Google Drive (newest ones listed above). If the list is empty, the backup password used when connecting may differ from the one the backups were made with: run sudo harithma-offsite-connect again with the right one."
    fi
    install -d -m 700 "$RESTORE_DIR"
    echo "Downloading and decrypting $PICK ..."
    rclone --config "$RCLONE_CONF" copy "gdrive-crypt:$PICK" "$RESTORE_DIR/" --log-level ERROR
    RESTORE="$RESTORE_DIR/$(basename "$PICK")"
    pg_restore --list "$RESTORE" > /dev/null \
        || stop_for "$RESTORE did not decrypt into a readable backup. Check the backup password: run sudo harithma-offsite-connect again with the one the backups were made with."
    echo "Got $RESTORE ($(du -h "$RESTORE" | cut -f1))."
fi

if [[ -n "$RESTORE" ]]; then
    if db_has_tables "$DB_NAME"; then
        echo "The database already has tables, so $(basename "$RESTORE") was NOT loaded (it never overwrites data)."
    else
        echo "Loading $(basename "$RESTORE") ..."
        (cd /tmp && sudo -u postgres pg_restore --no-owner --no-privileges --role="$DB_USER" -d "$DB_NAME" < "$RESTORE") \
            || echo "pg_restore reported warnings (usually harmless ownership notices); the checks below show whether the data is there."
        echo "Restored: $(psql_root -d "$DB_NAME" -c "select count(*) from invoice_head") invoices, $(psql_root -d "$DB_NAME" -c "select count(*) from customer") customers, $(psql_root -d "$DB_NAME" -c "select count(*) from \"user\"") user accounts."
    fi
fi
echo "Bringing the database structure up to date ..."
flask_upgrade as_app
FRESH_DB=no
[[ -n "$(psql_root -d "$DB_NAME" -c 'select 1 from "user" limit 1')" ]] || FRESH_DB=yes

# ---------------------------------------------------------------- production service
step "App service ($SERVICE, port 8080)"
install -m 644 "$SRC/harithma-pos.service" /etc/systemd/system/harithma-pos.service
systemctl daemon-reload
systemctl enable "$SERVICE" >/dev/null
systemctl restart "$SERVICE"
wait_for http://127.0.0.1:8080/app/login "$SERVICE" || exit 1

if [[ $FRESH_DB == yes ]]; then
    step "First owner account"
    CREATE_USER="su -s /bin/bash - $APP_USER -c 'cd $APP_DIR && set -a && . ./.env && set +a && venv/bin/flask create-user'"
    if interactive; then
        echo "The database has no user accounts yet. Create the owner's account now"
        echo "(name, email, password; the password isn't shown)."
        as_app "set -a && . ./.env && set +a && venv/bin/flask create-user" || true
    fi
    if [[ -z "$(psql_root -d "$DB_NAME" -c 'select 1 from "user" limit 1')" ]]; then
        need "Create the first owner account: $CREATE_USER"
    fi
fi

# ---------------------------------------------------------------- nginx and HTTPS
step "Web server"
mkdir -p /var/www/harithma /var/www/html
install -m 644 "$SRC/429.html" /var/www/harithma/429.html
rm -f /etc/nginx/sites-enabled/default
nginx_apply() {   # $1 = template, $2 = site name, $3 = sed expression: install, check, reload; undo if nginx refuses it
    local target=/etc/nginx/sites-available/$2 backup
    backup=$(mktemp)
    [[ -f "$target" ]] && cp -p "$target" "$backup" || : > "$backup"
    sed "$3" "$SRC/$1" > "$target"
    ln -sf "$target" "/etc/nginx/sites-enabled/$2"
    if nginx -t -q 2>/tmp/nginx-test.$$; then
        rm -f "$backup" /tmp/nginx-test.$$
        systemctl reload nginx || systemctl restart nginx
        return 0
    fi
    cat /tmp/nginx-test.$$; rm -f /tmp/nginx-test.$$
    if [[ -s "$backup" ]]; then mv "$backup" "$target"; else rm -f "$target" "/etc/nginx/sites-enabled/$2" "$backup"; fi
    need "nginx refused the new $2 settings ($1; error above), so the previous ones were kept. Fix it, then run this script again."
    return 1
}
nginx_site() { nginx_apply "$1" harithma-pos "s/__DOMAIN__/${DOMAIN:-_}/g"; }
# The TLS settings nginx-https.conf and nginx-dev.conf include. certbot's nginx method
# writes them; the webroot method used here doesn't, so copy certbot's own defaults.
CERTBOT_LIB=/usr/lib/python3/dist-packages
[[ -f /etc/letsencrypt/options-ssl-nginx.conf ]] || install -D -m 644 \
    "$CERTBOT_LIB/certbot_nginx/_internal/tls_configs/options-ssl-nginx.conf" /etc/letsencrypt/options-ssl-nginx.conf
[[ -f /etc/letsencrypt/ssl-dhparams.pem ]] || install -D -m 644 "$CERTBOT_LIB/certbot/ssl-dhparams.pem" /etc/letsencrypt/ssl-dhparams.pem
certificate() {   # $1 = name: get a Let's Encrypt certificate (webroot; nginx serves the challenge)
    local contact=(--register-unsafely-without-email) out
    [[ -z "$EMAIL" ]] || contact=(-m "$EMAIL")
    if out=$(certbot certonly --webroot -w /var/www/html -d "$1" --non-interactive --agree-tos "${contact[@]}" 2>&1); then
        printf '%s\n' "$out" | grep -E 'Successfully|Certificate not yet due|expires on' || true
        return 0
    fi
    printf '%s\n' "$out" | grep -vE '^\s*$|Saving debug log|^Ask for help' | sed 's/^/  certbot: /'
    local seen
    seen=$(printf '%s\n' "$out" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+:' | head -1 | tr -d :)
    if [[ -n "$seen" && "$seen" != "$SERVER_IP" ]]; then
        need "Let's Encrypt still sees $1 at $seen, not this server ($SERVER_IP): the DNS change hasn't reached everywhere yet. Check the A record points to $SERVER_IP, wait up to an hour (records are cached), then run this script again. Let's Encrypt allows only 5 failed tries an hour per name, so don't retry straight away."
    else
        need "certbot could not get a certificate for $1 (its message is above, marked certbot:). Fix it, then run this script again."
    fi
    return 1
}
install -d -m 755 /etc/letsencrypt/renewal-hooks/deploy
printf '#!/bin/sh\n# Load renewed certificates.\nsystemctl reload nginx\n' > /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh
chmod 755 /etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh

HTTPS=no
if [[ -n "$DOMAIN" && -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" ]]; then
    HTTPS=yes
else
    nginx_site nginx-http.conf || true
fi
if [[ -z "$DOMAIN" ]]; then
    need "No --domain given: the site is plain HTTP on http://$SERVER_IP (testing only). For the real site, point the domain's DNS here and run again with --domain NAME."
elif [[ $HTTPS == no ]]; then
    if reaches_here "$DOMAIN"; then
        step "HTTPS certificate for $DOMAIN"
        certificate "$DOMAIN" && HTTPS=yes || true
    else
        need "DNS: http://$DOMAIN does not reach this server yet. At your DNS provider (DigitalOcean: Networking → Domains), make the A record for $DOMAIN point to $SERVER_IP (docs/DEPLOYMENT.md section 2), wait a few minutes, then run this script again. Until then the site is plain HTTP on http://$SERVER_IP."
    fi
fi
if [[ $HTTPS == yes ]] && ! nginx_site nginx-https.conf; then
    HTTPS=no
fi
if [[ $HTTPS == yes ]]; then
    if [[ "$(env_get "$APP_DIR/.env" HARITHMA_COOKIE_SECURE)" != true ]]; then
        env_set "$APP_DIR/.env" HARITHMA_COOKIE_SECURE true
        systemctl restart "$SERVICE"
        wait_for http://127.0.0.1:8080/app/login "$SERVICE" || exit 1
    fi
    echo "https://$DOMAIN is set up."
fi

# ---------------------------------------------------------------- dev site
if [[ -n "$DEV_DOMAIN" ]]; then
    step "Dev site: user and code ($DEV_DIR, branch $DEV_BRANCH)"
    id "$DEV_USER" &>/dev/null || useradd --system --shell /usr/sbin/nologin --home-dir "$DEV_DIR" --user-group "$DEV_USER"
    install -d -o "$DEV_USER" -g "$DEV_USER" -m 750 "$DEV_DIR"
    if ! git ls-remote --exit-code --heads "$GIT_REPO" "$DEV_BRANCH" >/dev/null 2>&1; then
        DEV_BRANCH=$BRANCH
        echo "There is no dev branch on GitHub yet; the dev site uses $BRANCH for now."
        need "Create the dev branch on GitHub (from main) so changes reach the dev site first: git push origin main:dev (from a checkout), then run this script again."
    fi
    if [[ -d "$DEV_DIR/.git" ]]; then
        echo "Code already here; leaving it where GitHub's last dev deploy put it."
    elif [[ -z "$(ls -A "$DEV_DIR")" ]]; then
        as_dev "git clone --quiet -b $DEV_BRANCH $GIT_REPO $DEV_DIR"
    else
        echo "$DEV_DIR has files but is not a git checkout. Move them away and run again."; exit 1
    fi
    as_dev "git log -1 --format='Code is at %h %s'"
    [[ -x "$DEV_DIR/venv/bin/python" ]] || as_dev "python3 -m venv venv"
    as_dev "venv/bin/pip install --quiet --upgrade pip && venv/bin/pip install --quiet -r requirements.txt"

    step "Dev site: database ($DEV_DB)"
    if [[ ! -f "$DEV_DIR/.env" ]]; then
        DEV_PASSWORD=$(openssl rand -hex 24)
        if [[ -n "$(psql_root -c "select 1 from pg_roles where rolname='$DEV_DB_USER'")" ]]; then
            psql_root -c "alter role $DEV_DB_USER with login password '$DEV_PASSWORD'"
        else
            psql_root -c "create role $DEV_DB_USER with login password '$DEV_PASSWORD'"
        fi
        psql_root -c "alter role $DEV_DB_USER set timezone to 'UTC'"
        (umask 077; cat > "$DEV_DIR/.env" <<EOF
# The dev site ($DEV_DOMAIN). HARITHMA_ENVIRONMENT=dev shows a "Dev site" bar on every
# page and never sends SMS.
HARITHMA_ENVIRONMENT=dev
HARITHMA_DATABASE_URI=postgresql://$DEV_DB_USER:$DEV_PASSWORD@localhost:5432/$DEV_DB
HARITHMA_SECRET_KEY=$(openssl rand -hex 32)
FLASK_APP=app.py
HARITHMA_COOKIE_SECURE=false
HARITHMA_DEVELOPER_EMAILS=$(env_get "$APP_DIR/.env" HARITHMA_DEVELOPER_EMAILS)
EOF
        )
        echo "Wrote $DEV_DIR/.env with its own database password and secret key (not shown)."
    else
        echo "Keeping the existing $DEV_DIR/.env."
    fi
    chown "$DEV_USER:$DEV_USER" "$DEV_DIR/.env"
    chmod 600 "$DEV_DIR/.env"
    if ! db_exists "$DEV_DB"; then
        psql_root -c "create database $DEV_DB owner $DEV_DB_USER"
        psql_root -c "revoke connect on database $DEV_DB from public"
    fi
    if db_has_tables "$DEV_DB"; then
        echo "The dev database already has data; leaving it."
    elif [[ $DEV_DATA == copy ]]; then
        echo "Copying production's data into the dev database ..."
        (cd /tmp && sudo -u postgres pg_dump -Fc "$DB_NAME" | sudo -u postgres pg_restore --no-owner --no-privileges --role="$DEV_DB_USER" -d "$DEV_DB") \
            || echo "pg_restore reported warnings (usually harmless ownership notices)."
        # The copy must never text real customers or use the shop's SMS account.
        psql_root -d "$DEV_DB" -c "update setting set value='' where key in ('notifylk_api_key','notifylk_user_id'); update setting set value='false' where key='sms_enabled'"
        echo "Copied ($(psql_root -d "$DEV_DB" -c "select count(*) from invoice_head") invoices); SMS details removed from the copy."
    fi
    flask_upgrade as_dev
    if [[ -z "$(psql_root -d "$DEV_DB" -c 'select 1 from "user" limit 1')" ]]; then
        need "The dev site has no user accounts. Create one: su -s /bin/bash - $DEV_USER -c 'cd $DEV_DIR && set -a && . ./.env && set +a && venv/bin/flask create-user'"
    fi

    step "Dev site: service ($DEV_SERVICE, port 8081)"
    install -m 644 "$SRC/harithma-pos-dev.service" /etc/systemd/system/harithma-pos-dev.service
    systemctl daemon-reload
    systemctl enable "$DEV_SERVICE" >/dev/null
    systemctl restart "$DEV_SERVICE"
    wait_for http://127.0.0.1:8081/app/login "$DEV_SERVICE" || exit 1

    step "Dev site: password and HTTPS ($DEV_DOMAIN)"
    if [[ ! -s "$DEV_HTPASSWD" ]]; then
        if interactive; then
            echo "Choose the dev site's password. The browser will ask for user \"dev\" and this password."
            PW=$(openssl passwd -apr1) || PW=""
            [[ -z "$PW" ]] || printf 'dev:%s\n' "$PW" > "$DEV_HTPASSWD"
        fi
        if [[ ! -s "$DEV_HTPASSWD" ]]; then
            : > "$DEV_HTPASSWD"   # empty: nobody can get in until a password is set
            need "Set the dev site's password (until then nobody can open it): printf 'dev:%s\\n' \"\$(openssl passwd -apr1)\" | sudo tee $DEV_HTPASSWD > /dev/null"
        fi
    fi
    chown root:www-data "$DEV_HTPASSWD"
    chmod 640 "$DEV_HTPASSWD"
    dev_site() { nginx_apply "$1" harithma-pos-dev "s/__DEV_DOMAIN__/$DEV_DOMAIN/g"; }   # never falls through to production
    DEV_HTTPS=no
    if [[ -f "/etc/letsencrypt/live/$DEV_DOMAIN/fullchain.pem" ]]; then
        DEV_HTTPS=yes
    else
        dev_site nginx-dev-http.conf || true   # plain HTTP, behind the password, until the certificate exists
        if reaches_here "$DEV_DOMAIN"; then
            certificate "$DEV_DOMAIN" && DEV_HTTPS=yes || true
        else
            need "DNS: http://$DEV_DOMAIN does not reach this server yet. Add an A record for $DEV_DOMAIN pointing to $SERVER_IP at your DNS provider (docs/DEPLOYMENT.md section 2), wait a few minutes, then run this script again. Until then the dev site is plain HTTP."
        fi
    fi
    if [[ $DEV_HTTPS == yes ]] && ! dev_site nginx-dev.conf; then
        DEV_HTTPS=no
    fi
    if [[ $DEV_HTTPS == yes ]]; then
        if [[ "$(env_get "$DEV_DIR/.env" HARITHMA_COOKIE_SECURE)" != true ]]; then
            env_set "$DEV_DIR/.env" HARITHMA_COOKIE_SECURE true
            systemctl restart "$DEV_SERVICE"
            wait_for http://127.0.0.1:8081/app/login "$DEV_SERVICE" || exit 1
        fi
        echo "https://$DEV_DOMAIN is set up (behind its password)."
    fi
    install -d -m 755 /var/lib/harithma-deploy-dev
    as_dev "git rev-parse HEAD" > /var/lib/harithma-deploy-dev/current
fi

# ---------------------------------------------------------------- root scripts and timers
step "SSH: keys only, fewer guesses"
install -o root -g root -m 644 "$SRC/sshd-harithma.conf" /etc/ssh/sshd_config.d/10-harithma.conf
if sshd -t; then systemctl reload ssh; else rm -f /etc/ssh/sshd_config.d/10-harithma.conf; echo "SSH settings rejected; left unchanged."; fi

step "Monitoring and the deploy script"
install -o root -g root -m 755 "$APP_DIR/deployment/ci-deploy.sh" /usr/local/bin/harithma-ci-deploy
install -o root -g root -m 755 "$APP_DIR/deployment/monitor-collect.py" /usr/local/bin/harithma-monitor-collect
install -o root -g root -m 644 "$SRC/harithma-monitor.cron" /etc/cron.d/harithma-monitor
install -d -m 755 /var/lib/harithma-deploy
as_app "git rev-parse HEAD" > /var/lib/harithma-deploy/current
install -d -m 750 -o root -g "$APP_USER" /var/lib/harithma-monitor

if [[ -n "$DEPLOY_KEY" ]]; then
    step "GitHub deploy key"
    install -d -m 700 /root/.ssh
    touch /root/.ssh/authorized_keys
    chmod 600 /root/.ssh/authorized_keys
    KEY_BODY=$(awk '{print $2}' <<< "$DEPLOY_KEY")
    if grep -qF "$KEY_BODY" /root/.ssh/authorized_keys; then
        echo "Already installed."
    else
        echo "restrict,command=\"/usr/local/bin/harithma-ci-deploy\" $DEPLOY_KEY" >> /root/.ssh/authorized_keys
        echo "Installed; it can only run the deploy script."
    fi
elif ! grep -qs 'command="/usr/local/bin/harithma-ci-deploy"' /root/.ssh/authorized_keys; then
    need "GitHub can't deploy here yet: run this script again with --deploy-key \"<public half of the DEPLOY_SSH_KEY secret>\" (docs/DEPLOYMENT.md section 5, steps 1-2)."
fi

# ---------------------------------------------------------------- backups
step "First backup and the Google Drive copy"
LOG_FROM=$(( $(wc -l < /var/log/harithma-backup.log 2>/dev/null || echo 0) + 1 ))
if /usr/local/bin/harithma-backup >> /var/log/harithma-backup.log 2>&1; then
    tail -n +"$LOG_FROM" /var/log/harithma-backup.log | sed 's/^/  /'
else
    tail -n +"$LOG_FROM" /var/log/harithma-backup.log | tail -n 8 | sed 's/^/  /'
    need "The first backup failed: see /var/log/harithma-backup.log"
fi
if ! drive_connected; then
    need "$CONNECT_HELP. Then copy the backups at once with: sudo harithma-offsite (it also runs every night by itself)."
elif [[ "$(python3 -c 'import json;print(json.load(open("/var/lib/harithma-backup/offsite.json")).get("result"))' 2>/dev/null)" != ok ]]; then
    need "The Google Drive copy did not work: see /var/log/harithma-backup.log, fix it, then run: sudo harithma-offsite"
fi
/usr/local/bin/harithma-monitor-collect >> /var/log/harithma-monitor.log 2>&1 \
    && echo "Developer page data collected." || echo "The collector failed: see /var/log/harithma-monitor.log"

# ---------------------------------------------------------------- summary
DEPLOY_HOST=${DOMAIN:-$SERVER_IP}
HOST_KEY=$(awk '{print $1" "$2}' /etc/ssh/ssh_host_ed25519_key.pub)
URL=$([[ $HTTPS == yes ]] && echo "https://$DOMAIN" || echo "http://${DOMAIN:-$SERVER_IP}")
cat <<EOF

================================================================================
Done ($SCRIPT_START → $(date -u +%FT%TZ)).
  Production: $URL/app/login
EOF
[[ -z "$DEV_DOMAIN" ]] || echo "  Dev site:   $([[ ${DEV_HTTPS:-no} == yes ]] && echo https || echo http)://$DEV_DOMAIN/app/login  (asks for the dev password first)"
TODO+=("Point GitHub's deploys at this server (skip if they already point here): in the repository, Settings → Secrets and variables → Actions → Variables, set DEPLOY_HOST = $DEPLOY_HOST and DEPLOY_HOST_KEY = $HOST_KEY (docs/DEPLOYMENT.md section 5, step 3)")
echo
if [[ ${#TODO[@]} -eq 0 ]]; then
    echo "Nothing left to do by hand."
else
    echo "STILL TO DO BY HAND (${#TODO[@]}):"
    i=0
    for item in "${TODO[@]}"; do i=$((i + 1)); echo; echo "  $i. $item" | fold -s -w 100 | sed '2,$s/^/     /'; done
fi
echo
echo "The full guide, with each of these steps: $APP_DIR/docs/DEPLOYMENT.md"
