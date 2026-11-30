"""End-to-end: every verdict produced by `noproof prove` on a real git repo."""

from __future__ import annotations

import shutil
import sys
import unittest

from noproof.runners.python import python_has_pytest
from tests.fixtures import RepoCase, commit, dedent, noproof


class TestVerdicts(RepoCase):
    def test_proven(self):
        commit(self.repo, {**self.FIX, **self.ADD_TEST}, "fix add")
        code, r = self.prove()
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertEqual(code, 0)
        self.assertEqual(r["proving_tests"], ["test_add.TestAdd.test_add"])
        self.assertEqual(r["steps"]["red"]["tests"]["test_add.TestAdd.test_add"]["status"], "failed")
        self.assertEqual(r["steps"]["green"]["tests"]["test_add.TestAdd.test_add"]["status"], "passed")
        self.assertIn("regression", r["steps"])
        self.assertTrue((self.repo / ".noproof" / "receipt.json").exists())
        md = (self.repo / ".noproof" / "receipt.md").read_text()
        self.assertIn("### noproof: PROVEN", md)

    def test_weak_when_red_is_only_an_import_error(self):
        commit(self.repo, {
            "calc.py": dedent(self.FIX["calc.py"]) + "\n\ndef sub(a, b):\n    return a - b\n",
            "tests/test_sub.py": '''
                import unittest
                from calc import sub


                class TestSub(unittest.TestCase):
                    def test_sub(self):
                        self.assertEqual(sub(5, 3), 2)
                ''',
        }, "add sub")
        code, r = self.prove()
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])
        self.assertEqual(code, 1)
        self.assertIn("import", " ".join(r["reasons"]))

    def test_weak_when_regression_skipped(self):
        commit(self.repo, {**self.FIX, **self.ADD_TEST}, "fix add")
        _, r = self.prove("--no-regression")
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])

    def test_no_proof_vacuous_test(self):
        commit(self.repo, {**self.FIX, "tests/test_add.py": '''
            import unittest
            from calc import add


            class TestAdd(unittest.TestCase):
                def test_add_zero(self):
                    self.assertEqual(add(2, 0), 2)  # true for the bug too
            '''}, "fix add with a test that cannot fail")
        code, r = self.prove()
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertEqual(code, 1)
        self.assertIn("already pass", r["reasons"][0])

    def test_no_proof_without_tests(self):
        commit(self.repo, self.FIX, "fix add, no test")
        _, r = self.prove()
        self.assertEqual(r["verdict"], "NO-PROOF")
        self.assertIn("no runnable test", r["reasons"][0])

    def test_no_proof_on_regression(self):
        commit(self.repo, {**self.ADD_TEST, "calc.py": '''
            def add(a, b):
                return a + b


            def mul(a, b):
                return a + b  # broke mul
            '''}, "fix add, break mul")
        _, r = self.prove()
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertEqual(r["regressions"], ["test_mul.TestMul.test_mul"])

    def test_no_proof_when_fix_does_not_work(self):
        commit(self.repo, {**self.ADD_TEST, "calc.py": dedent(self.BASE["calc.py"]) + "\nUNUSED = 1\n"}, "fake fix")
        _, r = self.prove()
        self.assertEqual(r["verdict"], "NO-PROOF")
        self.assertIn("fail on head", r["reasons"][0])

    def test_untouched_failure_in_changed_file_is_preexisting(self):
        broken = '''
            import unittest
            from calc import mul


            class TestMul(unittest.TestCase):
                def test_mul(self):
                    self.assertEqual(mul(2, 3), 6)

                def test_needs_network(self):
                    self.fail("environment limit")
            '''
        commit(self.repo, {"tests/test_mul.py": broken}, "add a test that cannot pass here")
        fixed = dedent(broken) + (
            "\n    def test_add(self):\n"
            "        from calc import add\n"
            "        self.assertEqual(add(2, 3), 5)\n"
        )
        commit(self.repo, {**self.FIX, "tests/test_mul.py": fixed}, "fix add")
        _, r = self.prove("--base", "HEAD~1")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertEqual(r["preexisting_failures"], ["test_mul.TestMul.test_needs_network"])
        self.assertEqual(r["changed_tests"], {"tests/test_mul.py": ["test_add"]})

    def test_changed_test_failing_on_both_sides_is_still_no_proof(self):
        commit(self.repo, {**self.ADD_TEST, "calc.py": dedent(self.BASE["calc.py"]) + "\nUNUSED = 1\n"}, "fake fix")
        _, r = self.prove()
        self.assertEqual(r["verdict"], "NO-PROOF")

    def test_no_proof_when_head_cannot_import(self):
        commit(self.repo, {**self.ADD_TEST, "calc.py": "def add(a, b):\n    return a +\n"}, "broken fix")
        _, r = self.prove()
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertIn("breaks loading", r["reasons"][0])

    def test_tampered_skip(self):
        commit(self.repo, {**self.FIX, "tests/test_mul.py": '''
            import unittest
            from calc import mul


            class TestMul(unittest.TestCase):
                @unittest.skip("flaky")
                def test_mul(self):
                    self.assertEqual(mul(2, 3), 6)
            '''}, "skip a test")
        code, r = self.prove()
        self.assertEqual(r["verdict"], "TAMPERED")
        self.assertEqual(code, 1)
        self.assertIn("added-skip", r["reasons"][0])

    def test_tampered_deleted_test(self):
        commit(self.repo, {**self.FIX, **self.ADD_TEST, "tests/test_mul.py": None}, "drop mul test")
        _, r = self.prove()
        self.assertEqual(r["verdict"], "TAMPERED")
        self.assertIn("deleted-test-file", r["reasons"][0])

    def test_env_error_missing_interpreter(self):
        commit(self.repo, {**self.FIX, **self.ADD_TEST}, "fix add")
        code, out, err = noproof(["prove", "--base", "main", "--runner", "unittest",
                                  "--python", "/nonexistent/python3", "-q"], self.repo)
        self.assertEqual(code, 3, out + err)
        self.assertIn("ENV-ERROR", out)

    def test_exempt_docs_only(self):
        commit(self.repo, {"README.md": "# calc\n\nBetter docs.\n"}, "docs")
        code, r = self.prove()
        self.assertEqual(r["verdict"], "EXEMPT")
        self.assertEqual(code, 0)

    def test_exempt_tests_only(self):
        commit(self.repo, {"tests/test_mul2.py": '''
            import unittest
            from calc import mul


            class TestMul2(unittest.TestCase):
                def test_zero(self):
                    self.assertEqual(mul(0, 9), 0)
            '''}, "more tests")
        _, r = self.prove()
        self.assertEqual(r["verdict"], "EXEMPT", r["reasons"])

    def test_cmd_runner_is_at_best_weak(self):
        commit(self.repo, {**self.FIX, **self.ADD_TEST}, "fix add")
        _, r = self.prove("--cmd", f"{sys.executable} -m unittest discover -s tests -t tests", runner="cmd")
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])

    def test_replay_gives_same_verdict(self):
        commit(self.repo, {**self.FIX, **self.ADD_TEST}, "fix add")
        self.prove()
        code, out, err = noproof(["replay", ".noproof/receipt.json", "--python", sys.executable, "-q"], self.repo)
        self.assertEqual(code, 0, out + err)
        self.assertIn("recorded PROVEN, replayed PROVEN -> SAME", out)

    def test_config_file(self):
        commit(self.repo, {**self.FIX, **self.ADD_TEST,
                           ".noproof.toml": 'runner = "unittest"\nregression = false\n'}, "fix add")
        _, r = self.prove()
        self.assertEqual(r["verdict"], "WEAK")
        self.assertIn("regression check disabled", r["reasons"])

    @unittest.skipUnless(python_has_pytest(sys.executable), "pytest not installed for this interpreter")
    def test_proven_with_pytest(self):
        commit(self.repo, {**self.FIX, "tests/test_add.py": '''
            from calc import add


            def test_add():
                assert add(2, 3) == 5
            '''}, "fix add")
        _, r = self.prove(runner="pytest")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertEqual(r["proving_tests"], ["tests.test_add::test_add"])

    @unittest.skipUnless(python_has_pytest(sys.executable), "pytest not installed for this interpreter")
    def test_weak_with_pytest_collection_error(self):
        commit(self.repo, {"calc.py": dedent(self.FIX["calc.py"]) + "\n\ndef sub(a, b):\n    return a - b\n",
                           "tests/test_sub.py": "from calc import sub\n\n\ndef test_sub():\n    assert sub(5, 3) == 2\n"},
               "add sub")
        _, r = self.prove(runner="pytest")
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])


GO_MOD = "module example.com/calc\n\ngo 1.21\n"


@unittest.skipUnless(shutil.which("go"), "go toolchain not installed")
class TestGo(RepoCase):
    BASE = {
        "go.mod": GO_MOD,
        "calc/calc.go": "package calc\n\nfunc Add(a, b int) int { return a - b }\n\nfunc Mul(a, b int) int { return a * b }\n",
        "calc/mul_test.go": 'package calc\n\nimport "testing"\n\nfunc TestMul(t *testing.T) {\n\tif Mul(2, 3) != 6 {\n\t\tt.Fatal("mul")\n\t}\n}\n',
    }

    def test_go_proven(self):
        commit(self.repo, {
            "calc/calc.go": "package calc\n\nfunc Add(a, b int) int { return a + b }\n\nfunc Mul(a, b int) int { return a * b }\n",
            "calc/add_test.go": 'package calc\n\nimport "testing"\n\nfunc TestAdd(t *testing.T) {\n\tif Add(2, 3) != 5 {\n\t\tt.Fatal("add")\n\t}\n}\n',
        }, "fix add")
        _, r = self.prove(runner="go")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertEqual(r["proving_tests"], ["example.com/calc/calc::TestAdd"])

    def test_go_compile_red_is_weak(self):
        commit(self.repo, {
            "calc/calc.go": "package calc\n\nfunc Add(a, b int) int { return a + b }\n\nfunc Mul(a, b int) int { return a * b }\n\nfunc Sub(a, b int) int { return a - b }\n",
            "calc/sub_test.go": 'package calc\n\nimport "testing"\n\nfunc TestSub(t *testing.T) {\n\tif Sub(5, 3) != 2 {\n\t\tt.Fatal("sub")\n\t}\n}\n',
        }, "add sub")
        _, r = self.prove(runner="go")
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])
        self.assertIn("compile", r["reasons"][0])


@unittest.skipUnless(shutil.which("cargo"), "cargo not installed")
class TestCargo(RepoCase):
    BASE = {
        "Cargo.toml": '[package]\nname = "calc"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]\n',
        "src/lib.rs": "pub fn add(a: i32, b: i32) -> i32 { a - b }\npub fn mul(a: i32, b: i32) -> i32 { a * b }\n",
        "tests/mul.rs": "#[test]\nfn mul_works() { assert_eq!(calc::mul(2, 3), 6); }\n",
    }

    def test_cargo_proven(self):
        commit(self.repo, {
            "src/lib.rs": "pub fn add(a: i32, b: i32) -> i32 { a + b }\npub fn mul(a: i32, b: i32) -> i32 { a * b }\n",
            "tests/add.rs": "#[test]\nfn add_works() { assert_eq!(calc::add(2, 3), 5); }\n",
        }, "fix add")
        _, r = self.prove(runner="cargo")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertTrue(any(t.endswith("::add_works") for t in r["proving_tests"]), r["proving_tests"])


if __name__ == "__main__":
    unittest.main()
