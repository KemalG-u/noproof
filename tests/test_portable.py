"""Receipts carry no machine paths, and replay finds the receipt's venv again by name."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

from noproof.receipt import portable
from tests.fixtures import RepoCase, commit, noproof

BIN = "Scripts" if os.name == "nt" else "bin"


class TestPortable(unittest.TestCase):
    def test_roots_become_placeholders(self):
        home = "/srv/someone"
        venv = "/srv/someone/venvs/proj-abc"
        scratch = "/srv/someone/tmp/noproof-1a2b3c4d"
        r = {
            "runner": {"python": f"{venv}/bin/python"},
            "steps": {"red": {
                "command": f"{venv}/bin/python -m pytest --junitxml={scratch}/junit-red.xml",
                "tests": {f"{scratch}/t1/x::test": {"message": f"File \"{home}/.local/lib/x.py\", line 3"}},
            }},
            "env": [f"{home}/.local/bin/uv", f"{home}2/other", 3, None],
        }
        out = portable(r, venv, scratch, home)
        self.assertEqual(out["runner"]["python"], "<venv>/bin/python")
        self.assertEqual(out["steps"]["red"]["command"],
                         "<venv>/bin/python -m pytest --junitxml=<tmp>/junit-red.xml")
        self.assertEqual(list(out["steps"]["red"]["tests"]), ["<tmp>/t1/x::test"])
        self.assertEqual(out["steps"]["red"]["tests"]["<tmp>/t1/x::test"]["message"],
                         'File "~/.local/lib/x.py", line 3')
        # another user's dir that only starts with the same text is left alone
        self.assertEqual(out["env"], ["~/.local/bin/uv", "/srv/someone2/other", 3, None])
        self.assertNotIn(home, json.dumps(out).replace("/srv/someone2", ""))


class TestReplayVenv(RepoCase):
    """A receipt names its venv as `<venv>` plus `runner.venv`; replay must find that venv
    or stop with a clear message, never fall back to another interpreter."""

    def make_venv(self, where):
        where.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", "--system-site-packages", str(where)],
                       check=True, capture_output=True)
        return where / BIN / ("python.exe" if os.name == "nt" else "python")

    def proven_receipt(self):
        venv = self.tmp / "venvs" / "calc-env"
        py = self.make_venv(venv)
        commit(self.repo, {**self.FIX, **self.ADD_TEST}, "fix add")
        code, r = self.prove("--python", str(py))
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        return venv, r

    def test_receipt_has_no_machine_paths(self):
        venv, r = self.proven_receipt()
        self.assertEqual(r["runner"]["python"], f"<venv>/{BIN}/python" + (".exe" if os.name == "nt" else ""))
        self.assertEqual(r["runner"]["venv"], "calc-env")
        text = (self.repo / ".noproof" / "receipt.json").read_text(encoding="utf-8")
        self.assertNotIn(str(venv), text)
        self.assertNotIn(os.path.realpath(venv), text)
        self.assertNotIn(os.path.expanduser("~") + "/", text)
        self.assertNotRegex(text, r"/noproof-(?!test-)")  # the scratch root (the test's own dir is noproof-test-)

    def test_replay_finds_the_venv_by_name(self):
        self.proven_receipt()
        # the repo's parent holds venvs/calc-env, like a bench clone next to bench/work/venvs
        code, out, err = noproof(["replay", ".noproof/receipt.json"], self.repo)
        self.assertEqual(code, 0, out + err)
        self.assertIn("recorded PROVEN, replayed PROVEN -> SAME", out)

    def test_missing_venv_stops_with_a_clear_message(self):
        venv, _ = self.proven_receipt()
        venv.rename(venv.with_name("elsewhere"))
        code, out, err = noproof(["replay", ".noproof/receipt.json"], self.repo)
        self.assertEqual(code, 3, out + err)
        self.assertIn("'calc-env'", err)
        self.assertIn("Pass --python", err)
        self.assertNotIn("DIFFERENT", out)
        self.assertNotIn("replayed", out)  # nothing was replayed with another interpreter
        # NOPROOF_VENVS points replay at the moved venv's directory
        moved = self.tmp / "store"
        (self.tmp / "venvs" / "elsewhere").rename(self.tmp / "store-tmp")
        moved.mkdir()
        (self.tmp / "store-tmp").rename(moved / "calc-env")
        os.environ["NOPROOF_VENVS"] = str(moved)
        try:
            code, out, err = noproof(["replay", ".noproof/receipt.json"], self.repo)
        finally:
            del os.environ["NOPROOF_VENVS"]
        self.assertEqual(code, 0, out + err)
        self.assertIn("-> SAME", out)

    def test_missing_plain_interpreter_stops_with_a_clear_message(self):
        self.proven_receipt()
        path = self.repo / ".noproof" / "receipt.json"
        r = json.loads(path.read_text(encoding="utf-8"))
        r["runner"] = {"name": "unittest", "selected": "unittest", "python": "/nonexistent/bin/python3"}
        path.write_text(json.dumps(r), encoding="utf-8")
        code, out, err = noproof(["replay", ".noproof/receipt.json"], self.repo)
        self.assertEqual(code, 3, out + err)
        self.assertIn("/nonexistent/bin/python3", err)
        self.assertIn("Pass --python", err)
        self.assertNotIn("DIFFERENT", out)


if __name__ == "__main__":
    unittest.main()
