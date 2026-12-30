# Deploying Harithma POS

One server runs everything: the shop's site (**production**), the **dev site** where changes are tried first, nightly backups with an encrypted copy in **Google Drive**, and the automatic **GitHub** deploys. `deployment/deploy.sh` builds all of it on a new server in one run. This guide is the whole process, including the parts only you can do (DNS, Google, GitHub, passwords).

| | Production | Dev site |
|---|---|---|
| Address | https://harithma.lk | https://dev.harithma.lk (asks for its own password first) |
| Branch | `main` | `dev` |
| Folder / Linux user | `/opt/harithma-pos` / `harithma` | `/opt/harithma-pos-dev` / `harithmadev` |
| Service / port | `harithma-pos` / 8080 (2 workers) | `harithma-pos-dev` / 8081 (1 worker, at most 300 MB) |
| Database / login | `harithma_pos` / `harithma_user` | `harithma_dev` / `harithma_dev_user` |
| Settings file | `/opt/harithma-pos/.env` | `/opt/harithma-pos-dev/.env` (has `HARITHMA_ENVIRONMENT=dev`: a yellow "Dev site" bar, and **no SMS ever**) |
| Deploy log and history | `/var/log/harithma-deploy.log`, `/var/lib/harithma-deploy/` | `/var/log/harithma-deploy-dev.log`, `/var/lib/harithma-deploy-dev/` |

---

## 1. Before you start

Have these ready:

- **A server:** Ubuntu **22.04**, 1 GB memory is enough (DigitalOcean's smallest droplet), with your SSH key for root.
- **DNS access** for the domain (harithma.lk is at DigitalOcean: *Networking → Domains*).
- **GitHub:** admin access to the repository (Madlhawa/HarithmaPOS).
- **Google Drive backups:** the shop's Google account (harithmasolutions@gmail.com), and
  - for a server that **restores from Drive**: the **backup password**, plus the Google **Client ID and secret** (or make a new client, section 4 steps 1-5);
  - for a **brand-new** setup: nothing yet; you'll create them in section 4.
- **Your computer:** rclone for Windows (section 4, step 6), used once to sign in to Google.

**Where the data comes from.** Pick one:

| Start with | Option | Use it when |
|---|---|---|
| An empty database | *(none)* | A new shop. You create the owner's account at the end. |
| The latest backup in Google Drive | `--restore-from-drive latest` | The old server is gone, or moving servers (see section 6). |
| A particular backup in Drive | `--restore-from-drive harithma_pos_20261128_210001.dump` | Going back to a given night. |
| A backup file on the server | `--restore /root/harithma_pos_move.dump` | You copied a backup over yourself. |

## 2. Point the names at the server (DNS)

At your DNS provider, add (or change) two **A records** to the new server's IP address:

| Hostname | Points to |
|---|---|
| `@` (harithma.lk) | the server's IP |
| `dev` (dev.harithma.lk) | the server's IP |

They usually work within a few minutes. The script checks: if a name doesn't reach the server yet, it carries on over plain HTTP and says **ACTION NEEDED**; run the script again once DNS works and it adds HTTPS. When moving from an old server, change DNS only at the switch-over (section 6).

## 3. Run the deploy script

On the new server, as root:

```bash
curl -fsSLo deploy.sh https://raw.githubusercontent.com/Madlhawa/HarithmaPOS/main/deployment/deploy.sh
```

Then run it, with the data option you picked in section 1. For example, restoring the latest backup from Google Drive:

```bash
sudo bash deploy.sh --domain harithma.lk --dev-domain dev.harithma.lk --restore-from-drive latest --developer you@example.com --email you@example.com --deploy-key "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIItRF0RcRzYO0X43G/sliz8rIh2XWzcEtsiAC1Dv9Og7 github-actions-deploy harithma.lk"
```

| Option | What it does |
|---|---|
| `--domain NAME` | Production's name; HTTPS once DNS points here. |
| `--dev-domain NAME` | Also sets up the dev site on that name. Leave it out for production only (GitHub's dev deploys then fail; that's harmless). |
| `--dev-data copy\|empty` | The dev site starts as a copy of production (default; SMS details removed) or empty. |
| `--restore-from-drive latest\|FILE` / `--restore FILE` | Where production's data comes from (section 1). Without either, it starts empty. |
| `--developer EMAILS` | Who may open the developer page (app sign-in emails, comma-separated). |
| `--email ADDRESS` | Let's Encrypt sends certificate expiry warnings here. |
| `--deploy-key "KEY"` | The public half of GitHub's deploy key (section 5, step 1). The one above is the current key. |
| `--no-swap` | Don't add the 2 GB swap file. |

It takes 10-15 minutes. **It asks you a few things when you run it in a terminal**, and says **ACTION NEEDED** for anything it can't do itself:

- **Restoring from Drive on a server that isn't connected yet:** it offers to run the Drive connection (section 4, steps 7-8) on the spot. Have the Client ID and secret, rclone on your computer and the **same backup password** ready. If you say no, it stops and tells you to connect, then to run the same command again.
- **Empty database:** it asks you to create the owner's account (name, email, password).
- **Dev site:** it asks you to choose the dev site's password (browser user `dev`). Until one is set, nobody can open the dev site.

The script is **safe to run again** with the same command: it never deletes the app folders, the databases or the `.env` files, and never loads a backup into a database that already has data. Run it again after each ACTION NEEDED step that says so (DNS, Drive).

At the end it prints **STILL TO DO BY HAND**: a numbered list of everything left, each with what to do. A first run on a new server typically lists:

1. Connect Google Drive (section 4), if it isn't yet.
2. Point GitHub at the server (section 5, step 3).
3. DNS, if a name didn't reach the server yet (section 2), then run the script again.
4. Sign `gh` in to GitHub (section 5, step 5), only if Claude Code works on this server.

## 4. Google Drive backups

Every night (21:00 UTC, 02:30 Sri Lanka) the server backs up production's database, then `harithma-offsite` copies the backup, and the ones taken before each release, to the shop's Google Drive. The files are **encrypted**: names and contents can't be read without the backup password.

| In Drive, folder `HarithmaPOS-backups` | Kept |
|---|---|
| `nightly/` | every night for 31 days, then the 1st of each month for 400 days |
| `releases/` | 90 days |

On the server: nightly backups in `/root/backups/nightly` (14 days), pre-deploy backups in `/root/backups/predeploy` (the last 20). Removed Drive copies go to Drive's bin, which Google empties after 30 days. rclone gets only "see and change the files it created" access to the Drive.

**Connecting (once per server).** It's free. rclone's shared Google sign-in is being retired, so the shop uses its own Google "client". Steps 1-5 are done once: a new server can reuse the same client.

1. Open https://console.cloud.google.com signed in as the shop's Google account (accept the terms the first time). Project list at the top → **New project** → `Harithma backups` → **Create**, then select it.
2. Open https://console.cloud.google.com/apis/library/drive.googleapis.com → **Enable**.
3. Open https://console.cloud.google.com/auth/overview → **Get started**: app name `Harithma backups`, support email the shop's address → Audience **External** → contact email the shop's address → agree → **Create**. Then on **Branding**: application home page `https://harithma.lk`, privacy policy `https://harithma.lk/privacy`, authorized domain `harithma.lk`; **no logo** (a logo means Google must review the app). **Save**.
4. Open https://console.cloud.google.com/auth/audience → **Publish app** → **Confirm** (status *In production*). Without this Google cuts the connection after 7 days. No review is needed for this kind of access.
5. Open https://console.cloud.google.com/auth/clients → **Create client** → **Desktop app**, name `harithma-server` → **Create**. Keep the **Client ID** and **Client secret** somewhere safe (a password manager).
6. On your computer, download rclone from https://rclone.org/downloads/ (Windows: *Intel/AMD 64 Bit*) and unzip it. Nothing to install.
7. On the server: `sudo harithma-offsite-connect`. It asks for the Client ID and secret, then shows a command: run it in **PowerShell** in the rclone folder as `.\rclone.exe authorize "drive" "..."`. The browser opens: sign in as the shop's account; Google warns the app isn't verified (it's your own): **Advanced → Go to Harithma backups → Continue**. Back in PowerShell, copy the whole long line between `Paste the following into your remote machine --->` and `<---End paste`, paste it into the server, and press **Enter twice**. Don't share that line or a screenshot of it: it opens the backup folder.
8. Choose the **backup password** (12+ characters). **Write it down away from the server.** Without it the copies in Drive can't be opened. A server restoring old backups must use the **same** password they were made with.
9. It uploads a test file, reads it back and deletes it, then says **Connected**. Copy the backups straight away with `sudo harithma-offsite` (it also runs every night by itself).

**Checking it:** the developer page shows "Google Drive copy" (when it last worked) and warns if it hasn't worked for two days. The log is `/var/log/harithma-backup.log`. List what's in Drive: `sudo rclone lsf gdrive-crypt:nightly`.

**A test or spare server** connected to Drive copies its own nightly backups into the same folder, and `--restore-from-drive latest` could later pick one of them. Before keeping such a server running, disconnect it: `sudo rm /root/.config/rclone/rclone.conf` on that server (the live server's connection is separate and keeps working). Delete any test copies from the Drive folder by name: `sudo rclone deletefile gdrive-crypt:nightly/<name>`.

**If a code was shared by mistake:** signed in as the shop's account, open https://myaccount.google.com/connections → *Harithma backups* → delete the connection, then run `sudo harithma-offsite-connect` again.

**Restoring by hand** (the deploy script does this for you with `--restore-from-drive`):

```bash
sudo rclone copy gdrive-crypt:nightly/harithma_pos_YYYYMMDD_HHMMSS.dump /root/restore/
```

The file is an ordinary `pg_dump -Fc` backup once rclone has decrypted it: load it into an **empty** database with `sudo -u postgres pg_restore -d harithma_pos --no-owner --role=harithma_user < /root/restore/harithma_pos_YYYYMMDD_HHMMSS.dump`.

## 5. GitHub

1. **The deploy key.** GitHub deploys by logging in to the server with a key pair. The private half is the repository secret `DEPLOY_SSH_KEY` (Settings → Secrets and variables → Actions → *Secrets*). The public half is the `--deploy-key` value in section 3; it's safe to publish. On the server it's locked with `restrict,command="/usr/local/bin/harithma-ci-deploy"`: no shell, only "deploy a commit" or "roll back". **To replace it** (if the private half leaked): `ssh-keygen -t ed25519 -N "" -C github-actions-deploy -f deploy_key` on your computer, put the contents of `deploy_key` in the secret, run the deploy script again with `--deploy-key "$(cat deploy_key.pub)"`, remove the old line from the server's `/root/.ssh/authorized_keys`, delete the `deploy_key` file, and update the key in section 3.
2. **Install it on the server:** the deploy script does, with `--deploy-key`. If you forgot it, run the script again with it.
3. **Point GitHub at the server:** Settings → Secrets and variables → Actions → *Variables*: `DEPLOY_HOST` (e.g. `harithma.lk`) and `DEPLOY_HOST_KEY` (`ssh-ed25519 AAAA...`). The script prints both at the end. Until they match the new server, GitHub refuses to deploy to it (safely).
4. **Protect `main`:** Settings → Rules → Rulesets → *New branch ruleset*, target `main`:
   - **Restrict deletions** and **Block force pushes**;
   - **Require a pull request before merging**, with **Required approvals 0** (GitHub never lets you approve your own pull request, so 1 would block every release);
   - **Require status checks to pass**: `Tests`;
   - **Require deployments to succeed**: `dev`.
5. **Optional, for Claude Code on the server:** sign `gh` in. On GitHub: your picture → *Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token*: name `harithma-server-claude`, expiry 90 days, **Only select repositories → HarithmaPOS**, permissions **Pull requests: Read and write**, **Actions: Read and write**, **Commit statuses: Read-only**, **Contents: Read-only**, nothing else. Then on the server (the token isn't shown while you paste):

   ```bash
   read -rs GH_T && printf '%s' "$GH_T" | gh auth login --with-token; unset GH_T; gh auth status
   ```

   With Contents read-only, the token can't merge into `main`: releases stay yours.

## 6. Moving from an old server

1. On the **old** server, stop the shop's app so no sales are made after the last backup, then back up and copy to Drive:

   ```bash
   sudo systemctl stop harithma-pos && sudo harithma-backup && sudo harithma-offsite
   ```

2. Set up the **new** server: sections 3-5 with `--restore-from-drive latest` (it takes the backup from step 1). Leave DNS on the old server for now; check the new one at `http://<new IP>/app/login`.
3. **Switch DNS** (section 2) to the new server's IP. Wait a few minutes, then run the deploy script again with the same command: it adds HTTPS.
4. Point GitHub at the new server (section 5, step 3), then check (section 7).
5. Keep the old server, switched off, for a few days before deleting it.

## 7. Check it works

- Open https://harithma.lk/app/login and sign in. With restored data, the dashboard shows the shop's invoices.
- Open https://dev.harithma.lk: the browser asks for the dev password, then the app; every page has the yellow "Dev site" bar.
- *Menu → Developer → Monitor*: no red items under "Needs attention"; "Google Drive copy" shows a time.
- GitHub → *Actions* → *Test and deploy* → **Run workflow** on `dev`: it should test and deploy to the dev site.
- **Settings page** (production): check the shop details, SMS (notify.lk) and email settings. A restored database keeps them; a new one starts with defaults.

---

## Day to day

### How a change reaches the shop

1. Push to `dev` → GitHub tests it → the dev site updates (`deploy-dev`).
2. Try it on https://dev.harithma.lk.
3. When it's right, open a pull request from `dev` to `main`. It shows the test result from step 1; it isn't tested again.
4. **Merge** it → GitHub tests once more → production is backed up and updated. Production only accepts commits that are on `main`.

Every push is tested and deployed, documentation-only changes included, so every `dev` commit has a test result a release can use.

On the server, each deploy (`/usr/local/bin/harithma-ci-deploy`, a root-owned copy of `deployment/ci-deploy.sh`):
- checks the commit exists (nothing changes if not) and, for production, that it is on `main`;
- backs up the database (production: `/root/backups/predeploy/`, last 20; dev: `/root/backups/predeploy-dev/`, last 5);
- checks out that exact commit, installs requirements and runs `flask db upgrade`;
- restarts the service and checks its login page for up to 40 seconds;
- if anything fails, puts the previous commit back and restarts. Database changes are not undone; restore the backup if needed.

Each deploy and rollback adds a line to `history.jsonl` in its deploy history folder; the developer page shows production's.

**Rolling back:** GitHub → Actions → *Roll back* → *Run workflow*, pick the site, and leave the commit empty for the version before the last deploy (or enter one). On the server: `sudo bash /opt/harithma-pos/deployment/rollback.sh [commit]`. **Deploying by hand** when GitHub is down: `sudo bash /opt/harithma-pos/deployment/update.sh` (same backup, health check and recovery, but no tests).

**Changing a root-owned script:** the files in `/usr/local/bin` (`harithma-ci-deploy`, `harithma-backup`, `harithma-offsite`, `harithma-offsite-connect`, `harithma-monitor-collect`) are copies, so a deploy doesn't change them. After changing one in the repository, run the deploy script again, or reinstall that file: `sudo install -o root -g root -m 755 <repository file> /usr/local/bin/<name>`.

### Dev site password

```bash
printf 'dev:%s\n' "$(openssl passwd -apr1)" | sudo tee /etc/nginx/harithma-dev.htpasswd > /dev/null && sudo chown root:www-data /etc/nginx/harithma-dev.htpasswd && sudo chmod 640 /etc/nginx/harithma-dev.htpasswd
```

### Developer page (monitoring)

*Menu → Developer → Monitor* (`/app/dev`). Only for emails listed in `HARITHMA_DEVELOPER_EMAILS` in production's `.env` (comma-separated); everyone else, owners included, gets "page not found". Restart the service after changing it.

It shows deploys and GitHub Actions runs, users online and sign-ins (including failed ones), traffic per hour with scanner requests, SSH break-in attempts and logins, app errors with tracebacks, nginx errors and server health (services, disk, memory, backups, the Google Drive copy, the certificate, updates). "Needs attention" at the top picks out what matters.

| Piece | Where |
|---|---|
| Collector | `/usr/local/bin/harithma-monitor-collect`, every 5 minutes (`/etc/cron.d/harithma-monitor`); log `/var/log/harithma-monitor.log` |
| Its output | `/var/lib/harithma-monitor/snapshot.json` (root:harithma, 640) |
| Drive copy status | `/var/lib/harithma-backup/offsite.json` (written by `harithma-offsite`) |
| Sign-ins and activity | In the database: `login_event`, `user_activity_day`, `user.last_seen_dttm` |

## What the deploy script sets up

| Piece | Details | Source in the repository |
|---|---|---|
| System | Updates, automatic security updates, firewall (SSH, 80, 443 only; an address opening 6+ SSH connections in 30 s is blocked), 2 GB swap | `deployment/deploy.sh` |
| SSH | Keys only, 4 tries per connection, 30 s to log in | `deployment/server/sshd-harithma.conf` |
| Tools | rclone (official package, checksum checked), GitHub CLI `gh` | `deployment/deploy.sh` |
| Production app | `harithma` user, `/opt/harithma-pos`, venv, `.env` (new database password and secret key) | `deployment/deploy.sh` |
| Production database | `harithma_pos` owned by `harithma_user`; restore (file or Drive), then `flask db upgrade`. Timestamps in UTC (shown in Asia/Colombo time); money `numeric(10,2)`; the `payment` table refuses UPDATE and DELETE | `deployment/deploy.sh` |
| Production service | `harithma-pos`: gunicorn on 127.0.0.1:8080, 2 processes × 16 threads (each open dashboard keeps a live-updates connection) | `deployment/server/harithma-pos.service`, `gunicorn_config.py` |
| Dev site | `harithmadev` user, `/opt/harithma-pos-dev` (branch `dev`), its own `.env`, database `harithma_dev` (a copy of production without SMS details, or empty; other database logins can't connect), service `harithma-pos-dev` on 8081 capped at 300 MB | `deployment/deploy.sh`, `deployment/server/harithma-pos-dev.service` |
| Web server | nginx: HTTP until a certificate exists, then HTTPS with HSTS, gzip, no framing, no version shown, sign-in posts limited to 10 a minute per address. The dev site: the same behind a browser password, never indexed by search engines | `deployment/server/nginx-http.conf`, `nginx-https.conf`, `nginx-dev-http.conf` (dev site before its certificate), `nginx-dev.conf`, `429.html` |
| HTTPS | Let's Encrypt certificates for both names, renewed automatically; nginx reloads after each renewal | `deployment/deploy.sh` |
| Backups | Nightly at 21:00 UTC (14 days on the server), then the encrypted Google Drive copy | `deployment/server/harithma-backup.sh`, `harithma-backup.cron`, `harithma-offsite.sh`, `harithma-offsite-connect.sh` |
| Deploys | `/usr/local/bin/harithma-ci-deploy` (production and dev) and the restricted GitHub key | `deployment/ci-deploy.sh` |
| Developer page | Collector every 5 minutes | `deployment/monitor-collect.py`, `deployment/server/harithma-monitor.cron` |

**Receipts** are printed from the browser at the counter (see "Receipt printing" in the user guide), so the server needs no printer setup.

## Security

The script sets up HTTPS, the firewall, key-only SSH, the sign-in rate limit, databases reachable only from the server itself, separate Linux users and database logins for the two sites (the dev site can't read production's `.env` or tables), nightly backups and the encrypted off-server copy.

Every public server gets a steady stream of scanner requests (for `.env`, `wp-login.php` and the like) and SSH password guesses. They show on the developer page and can't succeed: the app has none of those files, and SSH accepts no passwords.

Keep safe, away from the server: the **backup password**, the Google **Client ID and secret**, a passphrase on **your own SSH key**. The GitHub deploy key lives only in the `DEPLOY_SSH_KEY` secret.

## Troubleshooting

| Problem | Look at |
|---|---|
| A site doesn't load | `sudo systemctl status harithma-pos` (or `harithma-pos-dev`), `sudo journalctl -u harithma-pos -n 50`, `sudo systemctl status nginx`, `sudo nginx -t` |
| A deploy failed | GitHub → Actions → the run; on the server `/var/log/harithma-deploy.log` (dev: `harithma-deploy-dev.log`) |
| The dev site says "401" | Expected without the dev password. Set it (Day to day → Dev site password). |
| The Google Drive copy fails | `/var/log/harithma-backup.log`; try `sudo harithma-offsite`. "Not connected": section 4. Errors about the token: reconnect with `sudo harithma-offsite-connect` (same password). |
| Restoring from Drive finds nothing | The backup password must be the one the backups were made with: run `sudo harithma-offsite-connect` again with it. |
| HTTPS didn't come on | DNS (section 2); then run the deploy script again. Certificates: `sudo certbot certificates`. |
| Database checks | `sudo -u postgres psql -d harithma_pos -c "select count(*) from invoice_head"` (read only) |

**Quick reference:** logs `sudo journalctl -u harithma-pos -f`; restart `sudo systemctl restart harithma-pos`; nginx sites `/etc/nginx/sites-available/harithma-pos` and `harithma-pos-dev`; services `/etc/systemd/system/harithma-pos.service` and `harithma-pos-dev.service`.
