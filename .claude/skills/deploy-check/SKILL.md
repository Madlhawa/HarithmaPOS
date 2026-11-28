---
name: deploy-check
description: After pushing to main, wait for this project's GitHub Actions deploy of a commit to reach harithma.lk, then check the deploy result, the service, the database migration version, the service log and the login page. Use right after every git push.
argument-hint: "[commit sha, default HEAD]"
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

If no deploy appears after 15 minutes, the CI tests probably failed: say so and ask the user to look at the GitHub Actions run (the `gh` command is not installed here).

Then check the change itself on the live site: Claude in Chrome on https://harithma.lk (the user is signed in there), or read-only `psql`. Undo any test data you create and say what you created and undid. Don't create anything that can't be undone, such as a new invoice number, without asking.
