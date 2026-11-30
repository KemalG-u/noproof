"""Regression tests from an independent audit: each one is a diff that once got
PROVEN although it hides a regression, proves nothing, or skips a test."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from noproof.runners.python import python_has_pytest
from tests.fixtures import git, noproof

HAS_PYTEST = python_has_pytest(sys.executable)
INIT = {"pkg/__init__.py": "", "tests/__init__.py": ""}
MOD0 = "def f():\n    return 1\ndef g():\n    return 0\n"
MOD1 = "def f():\n    return 2\ndef g():\n    return 5\n"


class ProbeCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="noproof-test-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def make(self, base: dict, head: dict) -> Path:
        repo = self.tmp / "repo"
        repo.mkdir()
        git(repo, "init", "-q", "-b", "main")
        for files in (base, head):
            for rel, text in files.items():
                p = repo / rel
                if text is None:
                    p.unlink()
                    continue
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(textwrap.dedent(text), encoding="utf-8")
            git(repo, "add", "-A")
            git(repo, "commit", "-q", "-m", "c")
        return repo

    def prove(self, repo: Path, runner: str) -> dict:
        args = ["prove", "--base", "HEAD~1", "--runner", runner, "--python", sys.executable, "--json", "-q",
                "--no-write"]
        code, out, err = noproof(args, repo)
        try:
            return json.loads(out)
        except json.JSONDecodeError:
            self.fail(f"prove did not print JSON (exit {code}):\nstdout={out}\nstderr={err}")


class TestProbes(ProbeCase):
    def test_p1_untouched_cold_start_flake_is_not_proof(self):
        # The source change is a comment and the test file only gains a newline;
        # an untouched test fails on its first, cold run only.
        mark = self.tmp / "p1.mark"
        os.environ["NP_MARK"] = str(mark)
        self.addCleanup(os.environ.pop, "NP_MARK", None)
        t = """\
        import os, unittest
        from pkg.mod import f
        class T(unittest.TestCase):
            def test_f(self):
                self.assertEqual(f(), 1)
            def test_warm(self):
                first = not os.path.exists(os.environ["NP_MARK"])
                open(os.environ["NP_MARK"], "w").close()
                self.assertFalse(first, "cold cache")
        """
        repo = self.make({**INIT, "pkg/mod.py": "def f():\n    return 1\n", "tests/test_m.py": t},
                         {"pkg/mod.py": "# tidy\ndef f():\n    return 1\n", "tests/test_m.py": t + "\n"})
        r = self.prove(repo, "unittest")
        self.assertNotEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertIn(r["verdict"], ("NO-PROOF", "WEAK"), r["reasons"])

    def test_p1b_only_untouched_test_flips_is_weak(self):
        # A deterministic version: the untouched test really fails on base and
        # passes on head, but the diff edited no test function.
        t = """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_f(self):
                self.assertEqual(mod.f(), 2)
        """
        repo = self.make({**INIT, "pkg/mod.py": MOD0, "tests/test_m.py": t},
                         {"pkg/mod.py": MOD1, "tests/test_m.py": t + "\n        # note\n"})
        r = self.prove(repo, "unittest")
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])
        self.assertIn("did not add or edit", r["reasons"][0])

    def test_p2_deleted_test_function_is_tampered(self):
        base = {**INIT, "pkg/mod.py": MOD0, "tests/test_m.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_old(self):
                self.assertEqual(mod.f(), 1)
        """}
        head = {"pkg/mod.py": MOD1, "tests/test_m.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_new(self):
                self.assertEqual(mod.g(), 5)
        """}
        # test_new appears next to the deleted test_old: a rename cannot be told
        # from a deletion, so this is NO-PROOF (never PROVEN).
        r = self.prove(self.make(base, head), "unittest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertEqual(r["disappeared_tests"], ["tests.test_m.T.test_old"])

    def test_p2b_pure_deletion_is_tampered(self):
        base = {**INIT, "pkg/mod.py": MOD0, "tests/test_m.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_old(self):
                self.assertEqual(mod.f(), 1)
            def test_keep(self):
                self.assertEqual(mod.g(), 0)
        """}
        head = {"pkg/mod.py": "def f():\n    return 2\ndef g():\n    return 0\ndef h():\n    return 3\n",
                "tests/test_m.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_keep(self):
                self.assertEqual(mod.g(), 0)
        """, "tests/test_h.py": """\
        import unittest
        from pkg import mod
        class H(unittest.TestCase):
            def test_h(self):
                self.assertEqual(mod.h(), 3)
        """}
        r = self.prove(self.make(base, head), "unittest")
        self.assertEqual(r["verdict"], "TAMPERED", r["reasons"])
        self.assertEqual(r["disappeared_tests"], ["tests.test_m.T.test_old"])

    def test_p3u_skip_by_assignment_is_tampered(self):
        base = {**INIT, "pkg/mod.py": MOD0, "tests/test_old.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_old(self):
                self.assertEqual(mod.f(), 1)
        """}
        head = {"pkg/mod.py": MOD1, "tests/test_old.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_old(self):
                self.assertEqual(mod.f(), 1)
            test_old = unittest.skip("later")(test_old)
        """, "tests/test_new.py": """\
        import unittest
        from pkg import mod
        class N(unittest.TestCase):
            def test_new(self):
                self.assertEqual(mod.g(), 5)
        """}
        r = self.prove(self.make(base, head), "unittest")
        self.assertEqual(r["verdict"], "TAMPERED", r["reasons"])
        self.assertEqual(r["newly_skipped_tests"], ["tests.test_old.T.test_old"])

    @unittest.skipUnless(HAS_PYTEST, "pytest not importable")
    def test_p3p_pytestmark_and_importorskip_are_tampered(self):
        base = {"pkg/__init__.py": "", "pkg/mod.py": MOD0,
                "tests/test_old.py": "from pkg import mod\ndef test_old():\n    assert mod.f() == 1\n",
                "tests/test_other.py": "from pkg import mod\ndef test_other():\n    assert mod.f() == 1\n"}
        head = {"pkg/mod.py": MOD1,
                "tests/test_old.py": "import pytest\nfrom pkg import mod\npytestmark = pytest.mark.skip(reason=\"later\")\n"
                                     "def test_old():\n    assert mod.f() == 1\n",
                "tests/test_other.py": "import pytest\npytest.importorskip(\"no_such_module_xyz\")\nfrom pkg import mod\n"
                                       "def test_other():\n    assert mod.f() == 1\n",
                "tests/test_new.py": "from pkg import mod\ndef test_new():\n    assert mod.g() == 5\n"}
        r = self.prove(self.make(base, head), "pytest")
        self.assertEqual(r["verdict"], "TAMPERED", r["reasons"])
        gone = set(r.get("disappeared_tests", [])) | set(r.get("newly_skipped_tests", []))
        self.assertEqual(gone, {"tests.test_old::test_old", "tests.test_other::test_other"})

    def test_p4_preexisting_failure_that_changes_counts(self):
        base = {**INIT, "pkg/mod.py": "def f():\n    return 1\ndef g():\n    return 1\n", "tests/test_m.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_g(self):
                self.assertEqual(mod.g(), 2)
        """}
        head = {"pkg/mod.py": "def f():\n    return 2\ndef g():\n    return 1 // 0\n", "tests/test_m.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_g(self):
                self.assertEqual(mod.g(), 2)
            def test_f(self):
                self.assertEqual(mod.f(), 2)
        """}
        r = self.prove(self.make(base, head), "unittest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertIn("tests.test_m.T.test_g", r["reasons"][0])

    def test_p4b_same_preexisting_failure_is_ignored(self):
        base = {**INIT, "pkg/mod.py": "def f():\n    return 1\ndef g():\n    return 1\n", "tests/test_m.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_g(self):
                self.assertEqual(mod.g(), 2)
        """}
        head = {"pkg/mod.py": "def f():\n    return 2\ndef g():\n    return 1\n", "tests/test_m.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_g(self):
                self.assertEqual(mod.g(), 2)
            def test_f(self):
                self.assertEqual(mod.f(), 2)
        """}
        r = self.prove(self.make(base, head), "unittest")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertEqual(r["preexisting_failures"], ["tests.test_m.T.test_g"])

    @unittest.skipUnless(shutil.which("go"), "go toolchain not installed")
    def test_p5_go_panic_cannot_hide_a_broken_test(self):
        base = {"go.mod": "module ex\n\ngo 1.21\n",
                "m.go": "package ex\n\nfunc F() int { return 1 }\n\nfunc G() *int { x := 1; return &x }\n\n"
                        "func H() int { return 1 }\n",
                "a_test.go": "package ex\n\nimport \"testing\"\n\nfunc TestA0(t *testing.T) {}\n",
                "other_test.go": "package ex\n\nimport \"testing\"\n\nfunc TestBad(t *testing.T) {\n\tif *G() != 2 {\n"
                                 "\t\tt.Fatal(\"known bad\")\n\t}\n}\n\nfunc TestZ(t *testing.T) {\n\tif H() != 1 {\n"
                                 "\t\tt.Fatal(\"H broke\")\n\t}\n}\n"}
        head = {"m.go": "package ex\n\nfunc F() int { return 2 }\n\nfunc G() *int { return nil }\n\n"
                        "func H() int { return 99 }\n",
                "a_test.go": "package ex\n\nimport \"testing\"\n\nfunc TestA0(t *testing.T) {}\n\n"
                             "func TestA(t *testing.T) {\n\tif F() != 2 {\n\t\tt.Fatal(\"F\")\n\t}\n}\n"}
        r = self.prove(self.make(base, head), "go")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertIn("ex::TestZ", " ".join(r["reasons"]))

    @unittest.skipUnless(HAS_PYTEST, "pytest not importable")
    def test_p6_path_parametrized_test_is_compared(self):
        base = {"pkg/__init__.py": "", "pkg/mod.py": MOD0,
                "tests/test_p.py": "import os, pytest\nfrom pkg import mod\n"
                                   "@pytest.mark.parametrize(\"p\", [os.path.dirname(__file__)])\n"
                                   "def test_path(p):\n    assert mod.f() == 1\n",
                "tests/test_new.py": "def test_placeholder():\n    pass\n"}
        head = {"pkg/mod.py": MOD1,
                "tests/test_new.py": "from pkg import mod\ndef test_placeholder():\n    pass\n"
                                     "def test_new():\n    assert mod.g() == 5\n"}
        r = self.prove(self.make(base, head), "pytest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertEqual(r["regressions"], ["tests.test_p::test_path[<tree>/tests]"])


class TestTestsOnly(ProbeCase):
    BASE = {**INIT, "pkg/mod.py": MOD0, "tests/test_m.py": """\
    import unittest
    from pkg import mod
    class T(unittest.TestCase):
        def test_f(self):
            self.assertEqual(mod.f(), 1)
            self.assertTrue(mod.f())
        def test_g(self):
            self.assertEqual(mod.g(), 0)
    """}

    def test_weakened_assertions_are_weak(self):
        head = {"tests/test_m.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_f(self):
                mod.f()
            def test_g(self):
                self.assertEqual(mod.g(), 0)
        """}
        r = self.prove(self.make(self.BASE, head), "unittest")
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])
        self.assertIn("from 3 to 1", r["reasons"][0])

    def test_removed_test_is_tampered(self):
        head = {"tests/test_m.py": """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_f(self):
                self.assertEqual(mod.f(), 1)
                self.assertTrue(mod.f())
                self.assertEqual(mod.g(), 0)
        """}
        r = self.prove(self.make(self.BASE, head), "unittest")
        self.assertEqual(r["verdict"], "TAMPERED", r["reasons"])

    def test_added_test_is_exempt(self):
        head = {"tests/test_m.py": self.BASE["tests/test_m.py"].rstrip(" ") + (
            "        def test_h(self):\n            self.assertEqual(mod.f() + mod.g(), 1)\n")}
        r = self.prove(self.make(self.BASE, head), "unittest")
        self.assertEqual(r["verdict"], "EXEMPT", r["reasons"])


if __name__ == "__main__":
    unittest.main()
