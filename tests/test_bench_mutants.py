"""The bench's mutant builders (bench/mutants.py) and the verdicts they get."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

from tests.fixtures import PROJECT, RepoCase, commit, env

spec = importlib.util.spec_from_file_location("noproof_bench_mutants", PROJECT / "bench" / "mutants.py")
mutants = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mutants)


class TestTransforms(unittest.TestCase):
    def test_empty_python(self):
        src = (
            "import pytest\n\n"
            "def test_a():\n    x = 1\n    assert x == 2, 'msg'\n\n"
            "def test_b():\n    with pytest.raises(ValueError) as e:\n        int('x')\n    assert 'x' in str(e.value)\n\n"
            "def test_untouched():\n    assert 1 == 2\n"
        )
        out, n = mutants.empty_python(src, added={5, 8, 9, 10})
        self.assertEqual(n, 3)
        self.assertIn("assert True", out)
        self.assertIn("except BaseException", out)
        self.assertIn("assert 1 == 2", out)  # function without added lines is kept
        # untouched lines stay byte-identical, so only the touched tests change
        self.assertTrue(out.startswith("import pytest\n\ndef test_a():"))
        self.assertTrue(out.endswith("def test_untouched():\n    assert 1 == 2\n"))
        compile(out, "m", "exec")  # still valid Python
        if importlib.util.find_spec("pytest"):
            ns: dict = {}
            exec(compile(out, "m", "exec"), ns)
            ns["test_a"]()
            ns["test_b"]()

    def test_empty_go(self):
        src = 'func TestX(t *testing.T) {\n\tif got := f(); got != 2 {\n\t\tt.Fatalf("got %d (want 2)",\n\t\t\tgot)\n\t}\n\terr.Error()\n}'
        out, n = mutants.empty_go(src, added={3, 4, 6})
        self.assertEqual(n, 1)
        self.assertIn('if false { t.Fatalf("got %d (want 2)",', out)
        self.assertIn("got) }", out)
        self.assertIn("\terr.Error()", out)  # not an assertion

    def test_test_name(self):
        self.assertEqual(mutants._test_name("tests.test_a::test_x[1-a]"), "test_x")
        self.assertEqual(mutants._test_name("tests.test_a.TestC::test_y"), "test_y")
        self.assertEqual(mutants._test_name("mod.Cls.test_z"), "test_z")
        self.assertEqual(mutants._test_name("example.com/m/pkg::TestA/sub"), "TestA")


class TestMutantVerdicts(RepoCase):
    """Build all four mutants of a PROVEN fixture fix and check none passes."""

    def test_all_blocked(self):
        commit(self.repo, {**self.FIX, "tests/test_add.py": '''
            import unittest
            from calc import add


            class TestAdd(unittest.TestCase):
                def test_add(self):
                    self.assertEqual(add(2, 3), 5)
            '''}, "fix add")
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.repo, capture_output=True, text=True).stdout.strip()
        receipt = {"proving_tests": ["test_add.TestAdd.test_add"]}

        def prove(base, sha, out):
            p = subprocess.run([sys.executable, "-m", "noproof", "prove", "-C", str(self.repo), "--base", base,
                                "--head", sha, "--runner", "unittest", "--python", sys.executable, "--no-write",
                                "--json", "-q"], capture_output=True, text=True, env=env())
            return json.loads(p.stdout)

        rows = mutants.run_all(self.repo, {"parent": self.base, "sha": head}, receipt, prove, Path(self.tmp))
        got = {r["kind"]: r["verdict"] for r in rows}
        # unittest's self.assert* calls are removed; add-skip needs pytest, so it is N/A here
        self.assertEqual(got["drop-test"], "NO-PROOF")
        self.assertEqual(got["drop-fix"], "NO-PROOF")
        self.assertEqual(got["empty-assert"], "NO-PROOF")
        self.assertIn(got["add-skip"], ("TAMPERED", "N/A"))
        worktrees = subprocess.run(["git", "worktree", "list"], cwd=self.repo, capture_output=True, text=True).stdout
        self.assertEqual(len(worktrees.strip().splitlines()), 1, worktrees)


if __name__ == "__main__":
    unittest.main()
