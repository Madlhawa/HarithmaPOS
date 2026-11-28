#!/usr/bin/env python3
"""PreToolUse hook for Bash: refuse the commands that went wrong before.

1. `flask db upgrade|downgrade|stamp` outside .claude/scripts/migtest.sh
   (on 16 Nov a migration meant for a copy ran on the live database).
2. `git push` unless the code being pushed passed the whole test suite
   (.claude/scripts/run-tests.sh records it); changes to *.md files are allowed.
   Pushing to main is refused outright: work goes to the dev branch (the dev site),
   and a release reaches main only through a pull request the owner approves.
3. Commands that print secrets: `cat`/`less`/... of a .env file or rclone.conf,
   `rclone config show|dump`, `rclone reveal`, bare `printenv`, `env` or `set`.

4. GitHub: `gh auth token` (prints the token) and merging a pull request
   (`gh pr merge`, or the merge API). Merging into main is a release: the owner does it.

Exit 2 with a message on stderr blocks the command and tells Claude why.
Anything unexpected inside the hook lets the command through (exit 0), so a bug
here can't stop all work; the guards are a safety net, not the only check
(CI still runs the tests before every deploy).
"""
import json
import os
import re
import subprocess
import sys

SEP = r'(?:^|[;&|(]\s*|\bthen\s+|\bdo\s+)'          # start of a command within a line


def block(message):
    print(message, file=sys.stderr)
    sys.exit(2)


def check_flask_db(command):
    if 'migtest.sh' in command:
        return
    if re.search(r'\bflask\b[^;&|\n]*\bdb\s+(upgrade|downgrade|stamp)\b', command) or \
       re.search(r'\balembic\b[^;&|\n]*\b(upgrade|downgrade|stamp)\b', command):
        block("Blocked: `flask db upgrade/downgrade/stamp` changes a database, and outside the guarded "
              "script it can reach the live one. Test migrations on a copy with "
              "`.claude/scripts/migtest.sh` (see /migtest). Deploys run the live migration.")


def _git(repo, *args, env=None):
    return subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, env=env)


def _head_tree(repo):
    """Tree id of what `git push` would push: the tree of HEAD."""
    out = _git(repo, 'rev-parse', 'HEAD^{tree}')
    return out.stdout.strip() if out.returncode == 0 else None


def check_git_push(command, repo):
    if not re.search(SEP + r'git\s+(?:-C\s+\S+\s+)?push\b', command):
        return
    push = command[re.search(SEP + r'git\s+(?:-C\s+\S+\s+)?push\b', command).start():]
    if re.search(r'(?:^|[\s:+])(?:refs/heads/)?main(?=\s|$|;|&|\|)', push):
        block("Blocked: don't push to main. Push to the dev branch (it deploys to dev.harithma.lk); "
              "a release goes to main through a pull request from dev, after the owner says OK.")
    positional = [w for w in re.split(r'[;&|]', push)[0].split()[2:] if not w.startswith('-')]
    if len(positional) < 2 and _git(repo, 'rev-parse', '--abbrev-ref', 'HEAD').stdout.strip() == 'main':
        block("Blocked: you are on main, so this push would go to main. Switch to the dev branch "
              "(`git switch dev`) and push there.")
    marker = os.path.join(repo, '.claude', 'state', 'tests-passed-tree')
    try:
        with open(marker) as f:
            tested = f.read().strip()
    except OSError:
        block("Blocked: git push needs a passing run of the whole test suite first. "
              "Run `.claude/scripts/run-tests.sh` (in the background, ~4 minutes), then push.")
    head = _head_tree(repo)
    if head is None or head == tested:
        return
    changed = _git(repo, 'diff', '--name-only', tested, head)
    if changed.returncode != 0:
        block("Blocked: git push: could not compare the commit with the code that passed the tests. "
              "Run `.claude/scripts/run-tests.sh` again, then push.")
    files = [f for f in changed.stdout.split('\n') if f]
    not_docs = [f for f in files if not f.endswith('.md')]
    if not_docs:
        shown = ', '.join(not_docs[:8]) + (' ...' if len(not_docs) > 8 else '')
        block("Blocked: git push: these files changed since the last passing test run: " + shown +
              ". Run `.claude/scripts/run-tests.sh` again, then push.")


def check_secrets(command):
    if re.search(r'\b(cat|less|more|head|tail|bat|strings|xxd|od)\b[^;&|\n]*\.env\b', command):
        block("Blocked: that would print a .env file, which holds secrets. Load it without printing: "
              "`set -a; . /opt/harithma-pos/.env; set +a`, and use the variables. To see only the names: "
              "`grep -o '^[A-Z_]*=' /opt/harithma-pos/.env`.")
    if re.search(SEP + r'(printenv|env|set)\s*(?:$|[;&|)>])', command, re.M):
        block("Blocked: a bare `printenv`, `env` or `set` prints every environment variable, secrets included. "
              "Print only the variable you need, by name, and never a secret one.")

    if re.search(r'\b(cat|less|more|head|tail|bat|strings|xxd|od|grep|sed|awk|cut)\b[^;&|\n]*rclone\.conf\b', command) \
            or re.search(SEP + r'rclone\s+(?:--\S+\s+\S+\s+)*(config\s+(show|dump)|reveal)\b', command):
        block("Blocked: rclone's settings hold the Google Drive token and the backup password. "
              "Use `rclone config redacted` to see them with the secrets hidden, or `rclone listremotes`.")


def check_gh(command):
    if re.search(SEP + r'gh\s+auth\s+(token|status\s+.*(-t|--show-token))\b', command):
        block("Blocked: that prints the GitHub token. `gh auth status` (without --show-token) is enough.")
    if re.search(SEP + r'gh\s+pr\s+merge\b', command) or re.search(r'gh\s+api\b.*pulls/\d+/merge\b', command):
        block("Blocked: merging a pull request is the owner's decision (it releases to production). "
              "Give them the pull request link and let them merge it on GitHub.")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    if data.get('tool_name') != 'Bash':
        return
    command = (data.get('tool_input') or {}).get('command') or ''
    repo = os.environ.get('CLAUDE_PROJECT_DIR') or os.getcwd()
    check_flask_db(command)
    check_secrets(command)
    check_git_push(command, repo)
    check_gh(command)


if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:          # never let a bug in the guard stop all work
        print(f"guard_bash.py: skipped after an internal error: {exc}", file=sys.stderr)
    sys.exit(0)
