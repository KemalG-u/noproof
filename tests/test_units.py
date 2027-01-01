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

CARGO_PANIC_OUT = """\
     Running tests/calc.rs (target/debug/deps/calc-1a)

running 5 tests
test divides ... ok
test rejects_negative - should panic ... FAILED
test by_zero - should panic ... ok
test slow ... ignored
test slow_net ... ignored, needs network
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

    def test_go_hang_records_the_unfinished_test(self):
        out = "\n".join(json.dumps(e) for e in [
            {"Action": "run", "Package": "m/a", "Test": "TestOk"},
            {"Action": "pass", "Package": "m/a", "Test": "TestOk"},
            {"Action": "run", "Package": "m/a", "Test": "TestHang"},
            {"Action": "output", "Package": "m/a", "Output": "panic: test timed out after 30s\n"},
            {"Action": "fail", "Package": "m/a"},
        ])
        t = parse_go_json(out)
        self.assertEqual((t["m/a::TestHang"].status, t["m/a::TestHang"].kind), ("failed", "timeout"))
        self.assertNotIn("m/a::(build)", t)

    def test_go_message_line_joins_the_position(self):
        out = "\n".join(json.dumps(e) for e in [
            {"Action": "run", "Package": "m/a", "Test": "TestBad"},
            {"Action": "output", "Package": "m/a", "Test": "TestBad", "Output": "    x_test.go:9: \n"},
            {"Action": "output", "Package": "m/a", "Test": "TestBad", "Output": "        want 2 got 1\n"},
            {"Action": "output", "Package": "m/a", "Test": "TestBad", "Output": "--- FAIL: TestBad (0.00s)\n"},
            {"Action": "fail", "Package": "m/a", "Test": "TestBad"},
        ])
        self.assertEqual(parse_go_json(out)["m/a::TestBad"].message.splitlines()[0], "x_test.go:9: want 2 got 1")

    def test_cargo(self):
        t = parse_cargo(CARGO_OUT)
        self.assertEqual(t["tests/add.rs::add_works"].status, "passed")
        self.assertEqual(t["tests/add.rs::add_neg"].status, "failed")
        self.assertEqual(t["tests/add.rs::slow"].status, "skipped")

    def test_cargo_should_panic(self):
        t = parse_cargo(CARGO_PANIC_OUT)
        self.assertEqual(t["tests/calc.rs::divides"].status, "passed")
        self.assertEqual(t["tests/calc.rs::rejects_negative - should panic"].status, "failed")
        self.assertEqual(t["tests/calc.rs::by_zero - should panic"].status, "passed")
        self.assertEqual(t["tests/calc.rs::slow"].status, "skipped")
        self.assertEqual(t["tests/calc.rs::slow_net"].status, "skipped")
        self.assertEqual(len(t), 5)

    def test_cargo_should_panic_is_another_test(self):
        # Adding #[should_panic] to a test must not let it pass for the same test.
        head = "     Running tests/calc.rs (target/debug/deps/calc-1a)\n\n"
        before = parse_cargo(head + "test by_zero ... ok\n")
        after = parse_cargo(head + "test by_zero - should panic ... ok\n")
        self.assertEqual(set(before) & set(after), set())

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

    def test_skipped_changed_tests_are_not_reported_as_passing(self):
        changed = lambda t: t != "other"
        skipped = run({"t": ("skipped",), "other": ("passed",)})
        d = decide_runs(skipped, skipped, None, None, True, None, changed)
        self.assertEqual(d.verdict, "NO-PROOF")
        self.assertIn("skipped here", d.reasons[0])
        self.assertNotIn("pass without the fix", d.reasons[0])
        mixed = run({"t": ("skipped",), "t2": ("passed",)})
        d = decide_runs(mixed, mixed, None, None, True, None, changed)
        self.assertIn("pass without the fix", d.reasons[0])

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
        # shifted auto-ids (a case inserted before them): the same cases, but only
        # where the prefix is a parametrize argument name and cases were added
        names = lambda k: {"args"}  # noqa: E731
        d = decide_runs(red, green, run({"m::f[args0-a]": ("passed",), "m::f[args1-b]": ("passed",)}),
                        run({"m::f[args1-a]": ("passed",), "m::f[args2-b]": ("passed",), "m::f[args0-z]": ("passed",)}),
                        True, None, argnames=names)
        self.assertEqual((d.verdict, d.reparametrized), ("PROVEN", ["m::f[args0-a]", "m::f[args1-b]"]))
        # the same ids without argument names, or without an insertion: replaced
        d = decide_runs(red, green, run({"m::f[args0-a]": ("passed",), "m::f[args1-b]": ("passed",)}),
                        run({"m::f[args1-a]": ("passed",), "m::f[args2-b]": ("passed",), "m::f[args0-z]": ("passed",)}),
                        True, None)
        self.assertEqual(d.verdict, "NO-PROOF")
        d = decide_runs(red, green, run({"m::f[args0-a]": ("passed",), "m::f[args1-b]": ("passed",)}),
                        run({"m::f[args1-a]": ("passed",), "m::f[args0-b]": ("passed",)}), True, None, argnames=names)
        self.assertEqual(d.verdict, "NO-PROOF")
        # explicit ids or string values that look like auto-ids (P8b, P8c)
        d = decide_runs(red, green, run({"m::f[case1]": ("passed",), "m::f[case2]": ("passed",)}),
                        run({"m::f[case1]": ("passed",), "m::f[case3]": ("passed",)}), True, None,
                        argnames=lambda k: {"x"})
        self.assertEqual((d.verdict, d.disappeared), ("NO-PROOF", ["m::f[case2]"]))
        # a test that gained parameters, all passing
        d = decide_runs(red, green, run({"m::f": ("passed",)}), run({"m::f[asyncio]": ("passed",),
                                                                      "m::f[trio]": ("passed",)}), True, None)
        self.assertEqual((d.verdict, d.reparametrized), ("PROVEN", ["m::f"]))
        d = decide_runs(red, green, run({"m::f[a]": ("passed",)}),
                        run({"m::f[asyncio-a]": ("passed",), "m::f[trio-a]": ("passed",)}), True, None)
        self.assertEqual((d.verdict, d.reparametrized), ("PROVEN", ["m::f[a]"]))
        d = decide_runs(red, green, run({"m::f[a]": ("passed",)}),
                        run({"m::f[asyncio-a]": ("passed",), "m::f[trio-a]": ("failed", "assert")}), True, None)
        self.assertNotEqual(d.verdict, "PROVEN")
        # renamed or edited cases, same count: a swap could hide a broken case
        d = decide_runs(red, green, run({"m::f[1]": ("passed",), "m::f[2]": ("passed",)}),
                        run({"m::f[1]": ("passed",), "m::f[3]": ("passed",)}), True, None)
        self.assertEqual((d.verdict, d.disappeared), ("NO-PROOF", ["m::f[2]"]))
        # fewer cases than before: a dropped case, not a rename
        d = decide_runs(red, green, run({"m::f[a]": ("passed",), "m::f[b]": ("passed",)}),
                        run({"m::f[a]": ("passed",)}), True, None)
        self.assertEqual((d.verdict, d.disappeared), ("TAMPERED", ["m::f[b]"]))
        # Go subtest renamed: replaced, not kept
        d = decide_runs(red, green, run({"p::TestX": ("passed",), "p::TestX/old": ("passed",)}),
                        run({"p::TestX": ("passed",), "p::TestX/new": ("passed",)}), True, None)
        self.assertEqual((d.verdict, d.disappeared), ("NO-PROOF", ["p::TestX/old"]))
        # Go duplicate-name suffix shifted by an inserted case
        d = decide_runs(red, green, run({"p::TestX/a#01": ("passed",)}),
                        run({"p::TestX/a#02": ("passed",), "p::TestX/b": ("passed",)}), True, None)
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


    def test_signature_keeps_paths_and_lines(self):
        from noproof.verdict import same_failure
        a = TestResult("failed", "assert", "AssertionError: '/a' != '/b'")
        b = TestResult("failed", "assert", "AssertionError: '/admin/delete' != '/b'")
        self.assertFalse(same_failure(a, b))
        a = TestResult("failed", "assert", "other_test.go:9: want 2 got 1")
        b = TestResult("failed", "assert", "other_test.go:12: K broken: 7")
        self.assertFalse(same_failure(a, b))
        a = TestResult("failed", "assert", "E at /tmp/pytest-of-u/pytest-3/x0 took 1.2s")
        b = TestResult("failed", "assert", "E at /tmp/pytest-of-u/pytest-9/x0 took 0.4s")
        self.assertTrue(same_failure(a, b))

    def test_normalize_blanks_tree_venv_and_moved_lines_only(self):
        from noproof.prove import _normalize
        tree = Path("/r/noproof-x/t2/repo")
        r = RunResult([], "")
        r.tests = {"m::t[/r/noproof-x/t2/repo/tests]": TestResult(
            "failed", "assert", "/r/noproof-x/t2/re...sts /v/lib/x.py:3 a_test.go:7 b_test.go:9 tests/m.py\", line 4")}
        _normalize(r, tree, "/v", {"a_test.go", "m.py"})
        (tid, res), = r.tests.items()
        self.assertEqual(tid, "m::t[<tree>/tests]")
        self.assertEqual(res.message, "<tree> <venv>/lib/x.py:3 a_test.go:? b_test.go:9 tests/m.py\", line ?")


class TestRunProcess(unittest.TestCase):
    @unittest.skipUnless(Path("/proc").is_dir(), "needs /proc")
    def test_servers_started_by_a_run_do_not_survive_it(self):
        import os
        import sys
        import time
        from noproof.runners import Context, run_process
        with tempfile.TemporaryDirectory() as d:
            ctx = Context(repo=Path(d), timeout=60, scratch=Path(d))
            code = ("import subprocess, sys; subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(300)'], "
                    "start_new_session=True); print('started')")
            rc, out, _, err = run_process([sys.executable, "-c", code], Path(d), ctx)
            self.assertEqual((rc, err), (0, None), out)
            time.sleep(0.5)
            left = []
            for p in Path("/proc").iterdir():
                if p.name.isdigit():
                    try:
                        cmd = (p / "cmdline").read_bytes()
                    except OSError:
                        continue
                    if b"time.sleep(300)" in cmd and int(p.name) != os.getpid():
                        try:
                            state = (p / "stat").read_text().split()[2]
                        except OSError:
                            continue
                        if state != "Z":
                            left.append(p.name)
            self.assertEqual(left, [])

    def test_each_run_gets_its_own_temp_dir(self):
        import sys
        from noproof.runners import Context, run_process
        with tempfile.TemporaryDirectory() as d:
            ctx = Context(repo=Path(d), timeout=60, scratch=Path(d))
            code = "import tempfile; print(tempfile.gettempdir())"
            outs = [run_process([sys.executable, "-c", code], Path(d), ctx)[1].strip() for _ in range(2)]
            self.assertNotEqual(outs[0], outs[1])
            for o in outs:
                self.assertTrue(Path(o).resolve().is_relative_to(Path(d).resolve()), o)


if __name__ == "__main__":
    unittest.main()
