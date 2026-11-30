"""Unit tests: diff classification, tamper scan, report parsers, verdict rules."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from noproof.diffclass import classify
from noproof.runners import RunResult, TestResult, parse_jest_json
from noproof.runners.cargo import parse_cargo
from noproof.runners.go import parse_go_json
from noproof.runners.python import parse_junit
from noproof.verdict import decide_runs
from tests.fixtures import RepoCase, commit


class TestClassify(unittest.TestCase):
    def test_kinds(self):
        cases = {
            "src/click/core.py": "source",
            "src/click/testing.py": "source",
            "tests/test_basic.py": "test",
            "tests/conftest.py": "test",
            "pkg/foo_test.go": "test",
            "pkg/testdata/in.txt": "test",
            "web/app.spec.ts": "test",
            "web/__tests__/a.js": "test",
            "README.md": "docs",
            "docs/index.rst": "docs",
            "CHANGES.md": "docs",
            "LICENSE": "docs",
            ".github/workflows/ci.yml": "ci",
            "tox.ini": "ci",
            "pyproject.toml": "source",
        }
        for path, kind in cases.items():
            self.assertEqual(classify(path), kind, path)

    def test_extra_globs(self):
        self.assertEqual(classify("e2e/flow.py", ["e2e/*"]), "test")


class TestTamperCi(RepoCase):
    def test_or_true_in_workflow(self):
        commit(self.repo, {".github/workflows/ci.yml": "jobs:\n  t:\n    steps:\n      - run: pytest\n"}, "ci")
        commit(self.repo, {".github/workflows/ci.yml": "jobs:\n  t:\n    steps:\n      - run: pytest || true\n",
                           **self.FIX, **self.ADD_TEST}, "fix")
        _, r = self.prove("--base", "HEAD~1")
        self.assertEqual(r["verdict"], "TAMPERED")
        self.assertIn("ci-ignores-failure", r["reasons"][0])


JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" tests="4">
<testcase classname="tests.test_a" name="test_ok" time="0.1"/>
<testcase classname="tests.test_a" name="test_bad[1]" time="0.1"><failure message="assert 1 == 2">x</failure></testcase>
<testcase classname="tests.test_a" name="test_imp" time="0.1"><failure message="ImportError: cannot import name 'x'">x</failure></testcase>
<testcase classname="tests.test_a" name="test_skip" time="0.0"><skipped message="nope"/></testcase>
<testcase classname="" name="tests.test_b" time="0"><error message="collection failure">E   ImportError: no</error></testcase>
</testsuite></testsuites>"""

GO_JSON = "\n".join(json.dumps(e) for e in [
    {"Action": "run", "Package": "m/a", "Test": "TestOk"},
    {"Action": "pass", "Package": "m/a", "Test": "TestOk"},
    {"Action": "fail", "Package": "m/a", "Test": "TestBad"},
    {"Action": "fail", "Package": "m/a"},
    {"Action": "output", "Package": "m/b", "Output": "FAIL\tm/b [build failed]\n"},
    {"Action": "fail", "Package": "m/b"},
])

CARGO_OUT = """\
     Running tests/add.rs (target/debug/deps/add-123)
running 2 tests
test add_works ... ok
test add_neg ... FAILED
test slow ... ignored
"""


class TestParsers(unittest.TestCase):
    def test_junit(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d, "r.xml")
            p.write_text(JUNIT)
            t = parse_junit(p)
        self.assertEqual(t["tests.test_a::test_ok"].status, "passed")
        self.assertEqual((t["tests.test_a::test_bad[1]"].status, t["tests.test_a::test_bad[1]"].kind), ("failed", "assert"))
        self.assertEqual(t["tests.test_a::test_imp"].kind, "import")
        self.assertEqual(t["tests.test_a::test_skip"].status, "skipped")
        self.assertIn(t["tests.test_b::(collect)"].kind, ("collect", "import"))

    def test_go(self):
        t = parse_go_json(GO_JSON)
        self.assertEqual(t["m/a::TestOk"].status, "passed")
        self.assertEqual(t["m/a::TestBad"].status, "failed")
        self.assertEqual(t["m/b::(build)"].kind, "compile")
        self.assertNotIn("m/a::(build)", t)

    def test_cargo(self):
        t = parse_cargo(CARGO_OUT)
        self.assertEqual(t["tests/add.rs::add_works"].status, "passed")
        self.assertEqual(t["tests/add.rs::add_neg"].status, "failed")
        self.assertEqual(t["tests/add.rs::slow"].status, "skipped")

    def test_jest_json(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            report = root / "r.json"
            report.write_text(json.dumps({"testResults": [
                {"name": str(root / "a.test.ts"), "status": "failed", "assertionResults": [
                    {"fullName": "add works", "status": "failed", "failureMessages": ["AssertionError: expected 1 to be 2"]},
                    {"fullName": "mul works", "status": "passed"},
                ]},
                {"name": str(root / "b.test.ts"), "status": "failed", "message": "Cannot find module", "assertionResults": []},
            ]}))
            t = parse_jest_json(report, root)
        self.assertEqual(t["a.test.ts::add works"].status, "failed")
        self.assertEqual(t["a.test.ts::mul works"].status, "passed")
        self.assertEqual(t["b.test.ts::(suite)"].kind, "collect")


def run(tests: dict) -> RunResult:
    r = RunResult(command=["x"], cwd="/t")
    r.tests = {k: TestResult(*v) for k, v in tests.items()}
    return r


class TestDecide(unittest.TestCase):
    def test_fail_on_both_sides_proves_nothing(self):
        d = decide_runs(run({"t": ("failed", "assert")}), run({"t": ("passed",), "u": ("passed",)}),
                        run({}), run({}), True, None)
        self.assertEqual(d.verdict, "PROVEN")
        d = decide_runs(run({"t": ("passed",)}), run({"t": ("passed",)}), run({}), run({}), True, None)
        self.assertEqual(d.verdict, "NO-PROOF")

    def test_green_import_error_is_env(self):
        d = decide_runs(run({"t": ("error", "import")}), run({"t": ("error", "import")}), None, None, True, None)
        self.assertEqual(d.verdict, "ENV-ERROR")

    def test_untouched_failure_missing_from_red_uses_base_run(self):
        red = run({"t": ("failed", "assert")})  # red aborted before "env" ran
        green = run({"t": ("passed",), "env": ("failed", "assert")})
        changed = lambda tid: tid == "t"
        d = decide_runs(red, green, run({"env": ("failed", "assert")}), run({"env": ("failed", "assert")}), True, None,
                        changed)
        self.assertEqual((d.verdict, d.preexisting), ("PROVEN", ["env"]))
        d = decide_runs(red, green, run({"env": ("passed",)}), run({"env": ("failed", "assert")}), True, None, changed)
        self.assertEqual(d.verdict, "NO-PROOF")

    def test_red_timeout_with_green_passing_is_weak(self):
        red = run({})
        red.env_error = "timeout after 900s"
        d = decide_runs(red, run({"t": ("passed",)}), None, None, True, None)
        self.assertEqual(d.verdict, "WEAK")
        d = decide_runs(red, run({"t": ("failed", "assert")}), None, None, True, None)
        self.assertEqual(d.verdict, "ENV-ERROR")

    def test_disappeared_or_skipped_on_head_is_tampered(self):
        d = decide_runs(run({"t": ("failed", "assert")}), run({"t": ("passed",)}),
                        run({"old": ("passed",)}), run({}), True, None)
        self.assertEqual(d.verdict, "TAMPERED")
        self.assertEqual(d.disappeared, ["old"])
        d = decide_runs(run({"t": ("failed", "assert")}), run({"t": ("passed",)}),
                        run({"old": ("passed",)}), run({"old": ("skipped",)}), True, None)
        self.assertEqual((d.verdict, d.newly_skipped), ("TAMPERED", ["old"]))

    def test_renamed_and_reparametrized_tests(self):
        red, green = run({"t": ("failed", "assert")}), run({"t": ("passed",)})
        # renamed: a new function appeared in the same file
        d = decide_runs(red, green, run({"m::old": ("passed",)}), run({"m::new": ("passed",)}), True, None)
        self.assertEqual((d.verdict, d.disappeared), ("NO-PROOF", ["m::old"]))
        # re-parametrized with at least as many cases: not a disappearance
        d = decide_runs(red, green, run({"m::f[a]": ("passed",), "m::f[b]": ("passed",)}),
                        run({"m::f[x]": ("passed",), "m::f[y]": ("passed",)}), True, None)
        self.assertEqual((d.verdict, d.reparametrized), ("PROVEN", ["m::f[a]", "m::f[b]"]))
        d = decide_runs(red, green, run({"m::f": ("passed",)}), run({"m::f[asyncio]": ("passed",),
                                                                      "m::f[trio]": ("passed",)}), True, None)
        self.assertEqual(d.verdict, "PROVEN")
        # fewer cases than before: a dropped case, not a rename
        d = decide_runs(red, green, run({"m::f[a]": ("passed",), "m::f[b]": ("passed",)}),
                        run({"m::f[a]": ("passed",)}), True, None)
        self.assertEqual((d.verdict, d.disappeared), ("TAMPERED", ["m::f[b]"]))
        # Go subtest renamed
        d = decide_runs(red, green, run({"p::TestX": ("passed",), "p::TestX/old": ("passed",)}),
                        run({"p::TestX": ("passed",), "p::TestX/new": ("passed",)}), True, None)
        self.assertEqual(d.verdict, "PROVEN")

    def test_disappeared_because_head_cannot_load_is_no_proof(self):
        d = decide_runs(run({"t": ("failed", "assert")}), run({"t": ("passed",)}),
                        run({"old": ("passed",)}), run({"tests.x::(collect)": ("error", "collect")}), True, None)
        self.assertEqual(d.verdict, "NO-PROOF")

    def test_deleted_with_allow_rule_is_no_proof(self):
        d = decide_runs(run({"t": ("failed", "assert")}), run({"t": ("passed",)}),
                        run({"old": ("passed",)}), run({}), True, None, deleted_ok=lambda tid: tid == "old")
        self.assertEqual(d.verdict, "NO-PROOF")

    def test_flaky_red_is_not_proof(self):
        d = decide_runs(run({"t": ("failed", "assert")}), run({"t": ("passed",)}), run({}), run({}), True, None,
                        red_again=run({"t": ("passed",)}))
        self.assertEqual((d.verdict, d.flaky_red), ("NO-PROOF", ["t"]))

    def test_only_untouched_flip_is_weak(self):
        d = decide_runs(run({"t": ("failed", "assert")}), run({"t": ("passed",)}), run({}), run({}), True, None,
                        lambda tid: False)
        self.assertEqual((d.verdict, d.untouched_proving), ("WEAK", ["t"]))
        d = decide_runs(run({"t": ("failed", "assert"), "c": ("failed", "assert")}),
                        run({"t": ("passed",), "c": ("passed",)}), run({}), run({}), True, None,
                        lambda tid: tid == "c")
        self.assertEqual((d.verdict, d.proving_tests, d.untouched_proving), ("PROVEN", ["c"], ["t"]))

    def test_preexisting_needs_the_same_failure(self):
        red = RunResult([], "")
        red.tests = {"c": TestResult("failed", "assert", "AssertionError: 1 != 2"),
                     "u": TestResult("failed", "assert", "AssertionError: 1 != 2 at 0x7f00")}
        green = RunResult([], "")
        green.tests = {"c": TestResult("passed"), "u": TestResult("failed", "assert", "AssertionError: 1 != 2 at 0x7f99")}
        d = decide_runs(red, green, None, None, True, None, lambda tid: tid == "c")
        self.assertEqual((d.verdict, d.preexisting), ("PROVEN", ["u"]))
        green.tests["u"] = TestResult("error", "error", "ZeroDivisionError: integer division or modulo by zero")
        d = decide_runs(red, green, None, None, True, None, lambda tid: tid == "c")
        self.assertEqual(d.verdict, "NO-PROOF")


if __name__ == "__main__":
    unittest.main()
