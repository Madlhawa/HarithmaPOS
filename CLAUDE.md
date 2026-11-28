# Harithma POS: notes for Claude Code

Point-of-sale for Harithma Service Center: service jobs on the floor, invoices and item sales, stock, payments, staff and payroll. Flask 3, SQLAlchemy 2, Alembic, PostgreSQL 14 in production, htmx pages. Live at https://harithma.lk. The app is still in development, but the live site holds the shop's real data.

## Where things are

| | |
|---|---|
| Dev repository | `/root/harithma-pos-dev` (this folder) |
| Production | `/opt/harithma-pos`, systemd service `harithma-pos` (gunicorn behind nginx) |
| Live database | `harithma_pos` on local PostgreSQL. Its address is in `/opt/harithma-pos/.env` |
| Deploy log | `/var/lib/harithma-deploy/history.jsonl` (one JSON line per deploy, `"to":"<sha>"`) |
| Docs | `docs/ROADMAP.md` (shipped and planned work), `docs/USER_GUIDE.md`, `docs/DEPLOYMENT.md` |

## Workflow for every change

1. Make the change in this repository. Add or update tests in `tests/` (they run on in-memory SQLite).
2. Run the whole suite with `.claude/scripts/run-tests.sh` (about 4 minutes; run it in the background). It records which code passed; **a hook refuses `git push` unless the code being pushed passed**, apart from changes to `*.md` files.
3. A change with a migration: test it on a throwaway copy of the live database with `/migtest` (`.claude/scripts/migtest.sh`). **A hook refuses `flask db upgrade/downgrade/stamp` anywhere else.** Give each migration a new revision id; `tests/test_migration_ids.py` fails on a duplicate.
4. Commit and `git push origin main`. Commit messages end with the co-author line. GitHub Actions runs the tests again, takes a database backup and deploys.
5. `/deploy-check <sha>` waits for the deploy and checks the service and its log.
6. Check the change on the live site (Claude in Chrome, or read-only `psql`). If the check creates data, undo it and say so. Don't create data that can't be undone (an invoice number is never deleted, a voided invoice stays forever) without asking.
7. Update `docs/ROADMAP.md` (move the row to *Shipped* with the date) and `docs/USER_GUIDE.md` when screens change.

## Never

- Print secrets: no `cat` of `.env`, no bare `printenv`/`env`/`set`. To use `.env` in a script, `set -a; . /opt/harithma-pos/.env; set +a`, then use the variables without echoing them. (A hook blocks the common ways of printing them.)
- Run `flask db` against the live database. Deploys do that.
- Restart production or edit files in `/opt/harithma-pos` by hand. Ship through git.
- Enter passwords, or sign in as the owner. The owner signs in in Chrome themself.
- Delete live data. Customers, items and suppliers are archived (`archive.py`); employees are marked as left; documents are voided.

## How the code is organised

- `harithmapos/lines.py`: the only code that adds, removes or changes invoice, sale and purchase order lines. It does the matching stock movement and works out the totals again. Lines keep the item's name and prices as sold (`models.SoldAs`).
- `harithmapos/stock.py`: the only code that changes `Item.quantity`. Every change locks the item's row and writes a `StockMovement` in the same transaction.
- `harithmapos/documents.py`: draft → completed → void for invoices, item sales and purchase orders. `ledger.py`: payments, append-only (mistakes are reversed, never edited).
- `harithmapos/job_status.py`: a service job's floor stage. Vacuuming and washing need a bay and an employee, polishing an employee; the queue needs neither.
- `harithmapos/archive.py`: archive and restore. A new invoice, sale, vehicle or order for an archived customer or supplier restores them.
- Routes (`harithmapos/views/*/routes.py`) only read the form, call one of the modules above, commit and show the result. No route sets `.quantity` itself (a test checks this).
- Vehicles: one per plate. `Vehicle.plate_key` holds the plate's letters and digits only (unique); look plates up with `Vehicle.with_plate()`.
- Static files are cache-busted by `ASSET_VERSION` in `harithmapos/template_helpers.py`: raise it when CSS or JS changes.
- Writing for people: plain words, no jargon on screens or in the guide; money as `Rs. 1,234.00`.
