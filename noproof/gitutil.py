"""Thin wrappers around the git CLI (no third-party dependencies)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


class GitError(RuntimeError):
    pass


def git(args: list[str], cwd: str | Path, check: bool = True, input: str | None = None) -> str:
    env = dict(os.environ)
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    env["LC_ALL"] = "C"
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        input=input,
        stdin=None if input is not None else subprocess.DEVNULL,
    )
    if check and proc.returncode != 0:
        raise GitError(f"git {' '.join(args)} failed ({proc.returncode}): {proc.stderr.strip()}")
    return proc.stdout


def toplevel(cwd: str | Path) -> Path:
    return Path(git(["rev-parse", "--show-toplevel"], cwd).strip())


def rev(cwd: str | Path, ref: str) -> str:
    return git(["rev-parse", "--verify", f"{ref}^{{commit}}"], cwd).strip()


def tree_of(cwd: str | Path, ref: str) -> str:
    return git(["rev-parse", "--verify", f"{ref}^{{tree}}"], cwd).strip()


def ref_exists(cwd: str | Path, ref: str) -> bool:
    return (
        subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
            cwd=str(cwd),
            capture_output=True,
            stdin=subprocess.DEVNULL,
        ).returncode
        == 0
    )


def merge_base(cwd: str | Path, a: str, b: str) -> str:
    return git(["merge-base", a, b], cwd).strip()


def default_base(cwd: str | Path) -> str | None:
    """Best-effort guess of the branch a PR would target."""
    out = git(["symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"], cwd, check=False).strip()
    candidates = []
    if out:
        candidates.append(out.replace("refs/remotes/", ""))
    candidates += ["origin/main", "origin/master", "main", "master"]
    head = rev(cwd, "HEAD")
    for c in candidates:
        if ref_exists(cwd, c):
            mb = merge_base(cwd, c, "HEAD")
            if mb != head:
                return mb
    return None


def is_dirty(cwd: str | Path) -> bool:
    out = git(["status", "--porcelain", "--untracked-files=no"], cwd)
    return bool(out.strip())


def remote_url(cwd: str | Path) -> str | None:
    out = git(["remote", "get-url", "origin"], cwd, check=False).strip()
    return out or None


def show_file(cwd: str | Path, ref: str, path: str) -> bytes | None:
    proc = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=str(cwd), capture_output=True,
                          stdin=subprocess.DEVNULL)
    if proc.returncode != 0:
        return None
    return proc.stdout
