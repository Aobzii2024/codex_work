#!/usr/bin/env python3
"""跨平台同步脚本：在 Windows 与 Linux 上提供与 .cmd 脚本一致的行为。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(*args: str) -> int:
    return subprocess.run(["git", *args], cwd=ROOT).returncode


def start() -> int:
    code = run("pull", "--ff-only")
    if code != 0:
        print("[sync] FAILED: cannot fast-forward. Resolve divergence or local changes first.")
        return code
    run("log", "--oneline", "-1")
    run("status", "--short", "--branch")
    print("[sync] ready.")
    return 0


def done(scope: str, message: str) -> int:
    if not scope or not message:
        print('Usage: python scripts/sync.py done <scope> "<commit message>"')
        return 1

    if run("diff", "--cached", "--quiet") != 0:
        print("[sync] FAILED: staging area is not empty. Commit or unstage first.")
        return 1

    if run("add", "--", scope) != 0:
        print(f'[sync] FAILED: could not stage "{scope}".')
        return 1

    if run("diff", "--cached", "--quiet") == 0:
        print(f'[sync] nothing to commit for scope "{scope}".')
        return 1

    run("diff", "--cached", "--stat")
    if run("commit", "-m", message) != 0:
        print("[sync] FAILED: commit failed; nothing pushed.")
        return 1

    if run("push") != 0:
        print("[sync] FAILED: push failed; commit is local only.")
        return 1

    run("log", "--oneline", "-1")
    run("status", "--short", "--branch")
    print("[sync] done.")
    return 0


def main() -> int:
    args = sys.argv[1:]
    if args == ["start"]:
        return start()
    if len(args) == 3 and args[0] == "done":
        return done(args[1], args[2])
    print('Usage: python scripts/sync.py start | done <scope> "<commit message>"')
    return 1


if __name__ == "__main__":
    sys.exit(main())
