---
name: migtest
description: Test this project's Alembic migrations on a throwaway copy of the live PostgreSQL database (copy, upgrade, downgrade one step, upgrade again, drop the copy), never touching the live database. Use before pushing any change that adds or edits a file in migrations/versions.
---

# Test a migration on a copy of the live database

Run, in the background if it may take over a minute:

```bash
.claude/scripts/migtest.sh
```

It copies `harithma_pos` to `harithma_migtest`, runs `flask db heads`, `upgrade`, `downgrade` (one step), `upgrade` again against the copy only, checks the live database's version did not change, and drops the copy. It refuses to run if the database address doesn't name the copy, and it prints no secrets.

Read the output:

- `heads` must show exactly one head, the new revision. Two heads means a revision id is reused or two migrations share a parent.
- Each step prints `Running upgrade/downgrade ...`. Anything else (an `Error`, a `RuntimeError` from the migration's own checks) means the migration must be fixed.
- The last lines must say the live database is unchanged and the copy was dropped.

To query the migrated copy (for example to count rows a data migration filled), keep it:

```bash
.claude/scripts/migtest.sh keep
```

Then query it read-only with `cd /tmp && sudo -u postgres psql -d harithma_migtest -Atc "..."`, and drop it when done with `.claude/scripts/migtest.sh drop`. Run another `flask db` command on the copy with `.claude/scripts/migtest.sh db <args>`.

Report to the user what the migration did on the copy (rows changed, checks passed) and that the live database was not touched.
