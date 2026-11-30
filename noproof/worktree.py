"""Throwaway git worktrees for the three trees noproof runs tests in.

- ``red``: the base commit with only the head's test files copied in.
  The fix is absent, so the changed tests should fail here (RED).
- ``head``: the head commit. The changed tests should pass here (GREEN).
- ``base``: the untouched base commit, for the regression comparison.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from noproof.gitutil import git


class Worktrees:
    def __init__(self, repo: Path, keep: bool = False):
        self.repo = Path(repo)
        self.keep = keep
        self.root = Path(tempfile.mkdtemp(prefix="noproof-"))
        self._trees: list[Path] = []
        self.names: dict[Path, str] = {}

    def add(self, name: str, commit: str) -> Path:
        """Check ``commit`` out as tree ``name``.

        Every tree gets the repository's own directory name under a parent of
        the same length (``t1``, ``t2``, ...), so a test that looks at its own
        path sees the same shape in RED, GREEN and the regression trees: the
        trees differ in content only, not in the name of the directory.
        """
        path = self.root / f"t{len(self._trees) + 1}" / (self.repo.resolve().name or "repo")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.names[path] = name
        git(["worktree", "add", "--detach", "--force", str(path), commit], self.repo)
        self._trees.append(path)
        self._link_shared(path)
        return path

    def overlay(self, tree: Path, commit: str, paths: list[str]) -> None:
        """Copy ``paths`` as they are in ``commit`` into ``tree`` and commit them
        there, so the RED tree is a clean checkout like the others: a test that
        looks at ``git status`` sees the same thing on RED and GREEN."""
        if paths:
            git(["checkout", commit, "--", *paths], tree)
        git(["-c", "user.name=noproof", "-c", "user.email=noproof@localhost", "-c", "commit.gpgsign=false",
             "commit", "-q", "--no-verify", "--allow-empty", "-m", "noproof: head's tests on base"], tree)

    def _link_shared(self, path: Path) -> None:
        # Dependency folders are not tracked by git; reuse the main checkout's.
        for name in ("node_modules",):
            src = self.repo / name
            dst = path / name
            if src.is_dir() and not dst.exists():
                try:
                    os.symlink(src, dst, target_is_directory=True)
                except OSError:
                    pass

    def cleanup(self) -> None:
        if self.keep:
            return
        for t in self._trees:
            git(["worktree", "remove", "--force", str(t)], self.repo, check=False)
        git(["worktree", "prune"], self.repo, check=False)
        shutil.rmtree(self.root, ignore_errors=True)

    def __enter__(self) -> "Worktrees":
        return self

    def __exit__(self, *exc) -> None:
        self.cleanup()
