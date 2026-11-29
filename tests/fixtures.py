"""Throwaway git repositories for the tests."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]

GIT_ENV = {
    "GIT_AUTHOR_NAME": "fixture",
    "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_NAME": "fixture",
    "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_CONFIG_GLOBAL": os.devnull,
}


def env() -> dict:
    e = dict(os.environ)
    e.update(GIT_ENV)
    e["PYTHONPATH"] = str(PROJECT) + (os.pathsep + e["PYTHONPATH"] if e.get("PYTHONPATH") else "")
    return e


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, env=env(), check=True, capture_output=True, text=True).stdout


def dedent(text: str) -> str:
    return textwrap.dedent(text).lstrip("\n")


def write(repo: Path, files: dict[str, str | None]) -> None:
    for rel, text in files.items():
        p = repo / rel
        if text is None:
            p.unlink()
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


def commit(repo: Path, files: dict[str, str | None], msg: str = "change") -> str:
    write(repo, files)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg)
    return git(repo, "rev-parse", "HEAD").strip()


def noproof(args: list[str], cwd: Path, stdin: str | None = None, timeout: int = 600):
    proc = subprocess.run(
        [sys.executable, "-m", "noproof", *args],
        cwd=cwd, env=env(), input=stdin, capture_output=True, text=True, timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


class RepoCase(unittest.TestCase):
    """Each test gets a fresh repo with a buggy `add` and a passing `mul` test."""

    BASE = {
        "calc.py": '''
            def add(a, b):
                return a - b  # bug: should be a + b


            def mul(a, b):
                return a * b
            ''',
        "tests/test_mul.py": '''
            import unittest
            from calc import mul


            class TestMul(unittest.TestCase):
                def test_mul(self):
                    self.assertEqual(mul(2, 3), 6)
            ''',
        "README.md": "# calc\n",
    }

    FIX = {"calc.py": '''
            def add(a, b):
                return a + b


            def mul(a, b):
                return a * b
            '''}

    ADD_TEST = {"tests/test_add.py": '''
            import unittest
            from calc import add


            class TestAdd(unittest.TestCase):
                def test_add(self):
                    self.assertEqual(add(2, 3), 5)
            '''}

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="noproof-test-"))
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        self.base = commit(self.repo, self.BASE, "base")
        git(self.repo, "checkout", "-q", "-b", "feature")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def prove(self, *extra: str, runner: str = "unittest"):
        args = ["prove", "--base", "main", "--runner", runner, "--python", sys.executable, "--json", "-q", *extra]
        code, out, err = noproof(args, self.repo)
        try:
            receipt = json.loads(out)
        except json.JSONDecodeError:
            self.fail(f"prove did not print JSON (exit {code}):\nstdout={out}\nstderr={err}")
        return code, receipt
