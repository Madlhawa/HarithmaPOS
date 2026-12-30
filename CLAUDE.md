# Harithma POS: notes for Claude Code

Point-of-sale for Harithma Service Center: service jobs on the floor, invoices and item sales, stock, payments, staff and payroll. Flask 3, SQLAlchemy 2, Alembic, PostgreSQL 14 in production, htmx pages. Two sites on one server: **production** https://harithma.lk (branch `main`, the shop's real data since the fresh start on 28 Nov 2026) and the **dev site** https://dev.harithma.lk (branch `dev`, a test copy behind its own password, never texts customers).

## Where things are

| | |
|---|---|
| Dev repository | `/root/harithma-pos-dev` (this folder) |
| Production | `/opt/harithma-pos`, systemd service `harithma-pos` on port 8080, database `harithma_pos` (address in its `.env`) |
| Dev site | `/opt/harithma-pos-dev`, user `harithmadev`, service `harithma-pos-dev` on port 8081, database `harithma_dev`, `HARITHMA_ENVIRONMENT=dev` |
| Deploy logs | `/var/lib/harithma-deploy/history.jsonl` (production), `/var/lib/harithma-deploy-dev/history.jsonl` (dev); one JSON line per deploy, `"to":"<sha>"` |
| Backups | Nightly at 21:00 UTC to `/root/backups/nightly` (14 days), before each deploy to `/root/backups/predeploy` (20). Each night `harithma-offsite` copies them, encrypted, to the shop's Google Drive (folder `HarithmaPOS-backups`; see `docs/DEPLOYMENT.md` section 4, "Google Drive backups") |
| Docs | `docs/ROADMAP.md` (shipped and planned work), `docs/USER_GUIDE.md`, `docs/DEPLOYMENT.md` |

## Workflow for every change

1. Work on the `dev` branch (`git switch dev`). Make the change in this repository. Add or update tests in `tests/` (in-memory SQLite by default; GitHub Actions also runs them on PostgreSQL. To do that here, set `HARITHMA_TEST_DATABASE_URI` to a database whose name ends in `_test`: the tests wipe it).
2. Run the whole suite with `.claude/scripts/run-tests.sh` (about 2 minutes; run it in the background). It records which code passed; **a hook refuses `git push` unless the code being pushed passed**, apart from changes to `*.md` files.
3. A change with a migration: test it on a throwaway copy of the production database with `/migtest` (`.claude/scripts/migtest.sh`; `MIGTEST_FROM=dev` copies the dev data instead). **A hook refuses `flask db upgrade/downgrade/stamp` anywhere else.** Give each migration a new revision id; `tests/test_migration_ids.py` fails on a duplicate.
4. Commit and `git push origin dev`. Commit messages end with the co-author line. GitHub Actions runs the tests again and deploys to the dev site. **A hook refuses any push to `main`.**
5. `/deploy-check dev <sha>` waits for the dev deploy and checks the dev service and its log.
6. Check the change on https://dev.harithma.lk (Claude in Chrome, or read-only `psql -d harithma_dev`). Test data there is fine, it's a copy. Then ask the owner to try it on the dev site.
7. **Release, only when the owner says OK:** `gh pr create --base main --head dev` (title = what changed for the shop; body = the changes since the last release in plain words, what was checked, whether there is a migration, ending with the Claude Code line). Wait for its tests with `gh pr checks <n> --watch` (in the background) and tell the owner when it's green with the link. **The owner merges it on GitHub** (a hook blocks `gh pr merge`); that deploys to production with a backup first. Then `/deploy-check <merge sha>` for production (`gh pr view <n> --json mergeCommit`). Never create data on production while checking: look only.

`gh` is signed in with the owner's fine-grained token for this repository only (pull requests and Actions read/write, contents read-only). Use it for pull requests, `gh run list` / `gh run view --log-failed` when CI fails, and the *Roll back* workflow (`gh workflow run rollback.yaml -f site=production|dev`) only when the owner asks. Never print the token (`gh auth token` is blocked).
8. Update `docs/ROADMAP.md` (move the row to *Shipped* with the date) and `docs/USER_GUIDE.md` when screens change.

## Never

- Print secrets: no `cat` of `.env`, no bare `printenv`/`env`/`set`. To use `.env` in a script, `set -a; . /opt/harithma-pos/.env; set +a`, then use the variables without echoing them. (A hook blocks the common ways of printing them.)
- Print or copy rclone's settings (`/root/.config/rclone/rclone.conf`): they hold the Google Drive token and the backup password. `rclone config redacted` is fine. (Blocked by the hook.)
- Run `flask db` against the production or dev database. Deploys do that.
- Push to `main`, merge into it, or deploy to production without the owner's OK. Releases go through a pull request.
- Restart either site or edit files in `/opt/harithma-pos` or `/opt/harithma-pos-dev` by hand. Ship through git.
- Enter passwords, or sign in as the owner. The owner signs in in Chrome themself.
- Delete production data. Customers, items and suppliers are archived (`archive.py`); employees are marked as left; documents are voided.

## How the code is organised

- `harithmapos/lines.py`: the only code that adds, removes or changes invoice, sale and purchase order lines. It does the matching stock movement and works out the totals again. Lines keep the item's name and prices as sold (`models.SoldAs`).
- `harithmapos/stock.py`: the only code that changes `Item.quantity`. Every change locks the item's row and writes a `StockMovement` in the same transaction.
- `harithmapos/documents.py`: draft → completed → void for invoices, item sales and purchase orders. `ledger.py`: payments, append-only (mistakes are reversed, never edited).
- `harithmapos/numbering.py`: bill numbers (INV-HW1-2701-00001: branch code, month, running number), given only in `documents.complete`. Show a bill with `document.number`, never its id. `pricing.py`: prices by vehicle type. `edits.py`: two people saving the same bill. `importer.py`: spreadsheets, all or nothing.
- `harithmapos/job_status.py`: a service job's floor stage. Vacuuming and washing need a bay and an employee, polishing an employee; the queue needs neither.
- `harithmapos/archive.py`: archive and restore. A new invoice, sale, vehicle or order for an archived customer or supplier restores them.
- Routes (`harithmapos/views/*/routes.py`) only read the form, call one of the modules above, commit and show the result. No route sets `.quantity` itself (a test checks this).
- Vehicles: one per plate. `Vehicle.plate_key` holds the plate's letters and digits only (unique); look plates up with `Vehicle.with_plate()`.
- Static files are cache-busted by `ASSET_VERSION` in `harithmapos/template_helpers.py`: raise it when CSS or JS changes.
- Writing for people: plain words, no jargon on screens or in the guide; money as `Rs. 1,234.00`.
