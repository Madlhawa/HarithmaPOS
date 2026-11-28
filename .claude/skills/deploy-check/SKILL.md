---
name: deploy-check
description: After pushing to dev (or after a release is merged to main), wait for this project's GitHub Actions deploy of a commit to reach dev.harithma.lk (argument `dev <sha>`) or harithma.lk (`<sha>`), then check the deploy result, the service, the database migration version, the service log and the login page. Use right after every git push.
argument-hint: "[dev] [commit sha, default HEAD]"
---

# Check a deploy

Run in the background (it waits up to 15 minutes for the deploy):

```bash
.claude/scripts/deploy-check.sh $ARGUMENTS
```

It exits 0 only when the deploy succeeded, the login page answers 200 and the service log has no errors since the deploy. It prints:

- the deploy line: result, tests passed and failed, the backup taken before deploying;
- whether the `harithma-pos` service is active;
- the live database's migration version (it should be the newest file in `migrations/versions` when the change had a migration);
- the count of error lines in the service log since the deploy, with the last ones if any.

If no deploy appears after 15 minutes, the CI run probably failed: find it with `gh run list --limit 5` and read the failure with `gh run view <id> --log-failed`, then fix it on `dev`.

Then check the change itself. On the dev site (https://dev.harithma.lk, `psql -d harithma_dev`) you may create test data: it is a copy. On production (https://harithma.lk) only look: no new records, it holds the shop's real data.
