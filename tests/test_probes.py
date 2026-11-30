"""Regression tests from an independent audit: each one is a diff that once got
PROVEN although it hides a regression, proves nothing, or skips a test."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import textwrap
import time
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


# Second audit (probe2.py, probe3.py, probe4.py): comment-only diffs, path-aware
# tests, swapped parameter cases, failure signatures, vacuous assertions, hangs.
PATHT = """\
import os, re, unittest
from pkg.mod import f
HERE = os.path.dirname(os.path.abspath(__file__))
class T(unittest.TestCase):
    def test_f(self):
        self.assertEqual(f(), 1)
    def test_path(self):
        self.assertTrue(re.fullmatch(HERE, HERE), HERE)
"""
SRC0 = "def f():\n    return 1\n"
SRC1 = "# tidy\ndef f():\n    return 1\n"
COMMENT_ONLY = "comments or whitespace only"


class TestProbes2(ProbeCase):
    def assert_comment_only(self, base, head):
        r = self.prove(self.make(base, head), "unittest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertIn(COMMENT_ONLY, r["reasons"][0])
        return r

    def test_p7a_comment_in_untouched_path_test(self):
        head_t = PATHT.replace("    def test_path(self):\n", "    def test_path(self):\n        # tidy\n")
        self.assert_comment_only({**INIT, "pkg/mod.py": SRC0, "tests/test_m.py": PATHT},
                                 {"pkg/mod.py": SRC1, "tests/test_m.py": head_t})

    def test_p7b_comment_in_helper(self):
        self.assert_comment_only({**INIT, "pkg/mod.py": SRC0, "tests/test_m.py": PATHT, "tests/helpers.py": "X = 1\n"},
                                 {"pkg/mod.py": SRC1, "tests/helpers.py": "# tidy\nX = 1\n"})
        # probe3: the same with a blank line added to the test file

    def test_p7b_with_blank_line(self):
        self.assert_comment_only({**INIT, "pkg/mod.py": SRC0, "tests/test_m.py": PATHT, "tests/helpers.py": "X = 1\n"},
                                 {"pkg/mod.py": SRC1, "tests/helpers.py": "# tidy\nX = 1\n",
                                  "tests/test_m.py": PATHT + "\n"})

    def test_p7c_data_file_next_to_tests(self):
        self.assert_comment_only({**INIT, "pkg/mod.py": SRC0, "tests/test_m.py": PATHT, "tests/notes.txt": "a\n"},
                                 {"pkg/mod.py": SRC1, "tests/notes.txt": "a\nb\n", "tests/test_m.py": PATHT + "\n"})

    def test_p7d_blank_line_control(self):
        self.assert_comment_only({**INIT, "pkg/mod.py": SRC0, "tests/test_m.py": PATHT},
                                 {"pkg/mod.py": SRC1, "tests/test_m.py": PATHT + "\n"})

    def test_p7_trees_share_a_basename(self):
        # Without the comment-only gate: a real fix, and the untouched path test
        # must not flip just because RED's directory has another name.
        r = self.prove(self.make({**INIT, "pkg/mod.py": SRC0, "tests/test_m.py": PATHT},
                                 {"pkg/mod.py": "def f():\n    return 2\n",
                                  "tests/test_m.py": PATHT.replace("assertEqual(f(), 1)", "assertEqual(f(), 2)")}),
                       "unittest")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertEqual(r["proving_tests"], ["tests.test_m.T.test_f"])
        self.assertNotIn("untouched_flipping_tests", r)

    def test_p7_comment_in_test_function_is_not_an_edit(self):
        # Real fix, but the only test edit is a comment in an untouched test:
        # the flip of test_f is untouched evidence, so WEAK, not PROVEN.
        t = PATHT.replace("assertEqual(f(), 1)", "assertEqual(f(), 2)")
        r = self.prove(self.make({**INIT, "pkg/mod.py": SRC0, "tests/test_m.py": t},
                                 {"pkg/mod.py": "def f():\n    return 2\n",
                                  "tests/test_m.py": t.replace("    def test_f(self):\n",
                                                               "    def test_f(self):\n        # why\n")}),
                       "unittest")
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])
        self.assertEqual(r["changed_tests"], {"tests/test_m.py": []})

    def test_p7_unnamed_data_file_changes_nothing_named_one_does(self):
        t = PATHT.replace("assertEqual(f(), 1)", "assertEqual(f(), 2)")
        named = t.replace("    def test_path(self):\n",
                          "    def test_data(self):\n        open(os.path.join(HERE, 'data.txt')).read()\n"
                          "    def test_path(self):\n")
        base = {**INIT, "pkg/mod.py": SRC0, "tests/test_m.py": named, "tests/data.txt": "a\n", "tests/notes.txt": "a\n"}
        r = self.prove(self.make(base, {"pkg/mod.py": "def f():\n    return 2\n", "tests/notes.txt": "b\n",
                                        "tests/test_m.py": named + "\n"}), "unittest")
        self.assertEqual(r["ignored_fixtures"], ["tests/notes.txt (no test file names it)"])
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])  # only the untouched test_f flips
        r = self.prove(self.make_again(base, {"pkg/mod.py": "def f():\n    return 2\n", "tests/data.txt": "b\n",
                                              "tests/test_m.py": named + "\n"}), "unittest")
        self.assertEqual(r["changed_fixtures"], ["tests/data.txt (named in tests/test_m.py)"])
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])

    def make_again(self, base, head):
        shutil.rmtree(self.tmp / "repo")
        return self.make(base, head)

    @unittest.skipUnless(HAS_PYTEST, "pytest not importable")
    def test_p8_swapped_parameter_case_is_not_hidden(self):
        base = {"pkg/__init__.py": "", "pkg/mod.py": "def ident(x):\n    return x\ndef g():\n    return 0\n",
                "tests/test_p.py": "import pytest\nfrom pkg import mod\n@pytest.mark.parametrize(\"x\", [1, 2])\n"
                                   "def test_id(x):\n    assert mod.ident(x) == x\n",
                "tests/test_new.py": "def test_placeholder():\n    pass\n"}
        head = {"pkg/mod.py": "def ident(x):\n    return 1 if x == 2 else x\ndef g():\n    return 5\n",
                "tests/test_p.py": "import pytest\nfrom pkg import mod\n@pytest.mark.parametrize(\"x\", [1, 3])\n"
                                   "def test_id(x):\n    assert mod.ident(x) == x\n",
                "tests/test_new.py": "from pkg import mod\ndef test_placeholder():\n    pass\n"
                                     "def test_new():\n    assert mod.g() == 5\n"}
        r = self.prove(self.make(base, head), "pytest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertEqual(r["disappeared_tests"], ["tests.test_p::test_id[2]"])

    @unittest.skipUnless(shutil.which("go"), "go toolchain not installed")
    def test_p9_go_untouched_test_failing_differently_counts(self):
        for call, k_call in (('t.Errorf("\\nwant 2 got %d", G())', 't.Errorf("\\nK broken: %d", K())'),
                             ('t.Error(nl+"want 2 got", G())', 't.Error(nl+"K broken:", K())')):
            with self.subTest(call=call):
                bad = ("package ex\n\nimport \"testing\"\n\nvar nl = string(rune(10))\n\n"
                       "func TestBad(t *testing.T) {\n\tif G() != 2 {\n\t\t" + call + "\n\t}\n"
                       "\tif K() != 1 {\n\t\t" + k_call + "\n\t}\n}\n")
                base = {"go.mod": "module ex\n\ngo 1.21\n",
                        "m.go": "package ex\n\nfunc F() int { return 1 }\n\nfunc G() int { return 1 }\n\n"
                                "func K() int { return 1 }\n",
                        "a_test.go": "package ex\n\nimport \"testing\"\n\nfunc TestA0(t *testing.T) {}\n",
                        "other_test.go": bad}
                head = {"m.go": "package ex\n\nfunc F() int { return 2 }\n\nfunc G() int { return 2 }\n\n"
                                "func K() int { return 7 }\n",
                        "a_test.go": "package ex\n\nimport \"testing\"\n\nfunc TestA0(t *testing.T) {}\n\n"
                                     "func TestA(t *testing.T) {\n\tif F() != 2 {\n\t\tt.Fatal(\"F\")\n\t}\n}\n"}
                r = self.prove(self.make_again(base, head) if (self.tmp / "repo").exists() else
                               self.make(base, head), "go")
                self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
                self.assertIn("ex::TestBad", " ".join(r["reasons"]))

    def test_p10_python_different_path_message_counts(self):
        t = """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_route(self):
                self.assertEqual(mod.route(), "/b")
        """
        base = {**INIT, "pkg/mod.py": "def f():\n    return 1\ndef route():\n    return \"/a\"\n", "tests/test_m.py": t}
        head = {"pkg/mod.py": "def f():\n    return 2\ndef route():\n    return \"/admin/delete\"\n",
                "tests/test_m.py": t.rstrip(" ") + "            def test_f(self):\n                self.assertEqual(mod.f(), 2)\n"}
        r = self.prove(self.make(base, head), "unittest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertIn("tests.test_m.T.test_route", r["reasons"][0])

    def test_p11_vacuous_assertions_do_not_count(self):
        t0 = """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_f(self):
                self.assertEqual(mod.f(), 1)
            def test_g(self):
                assert mod.g() == 0
        """
        t1 = """\
        import unittest
        from pkg import mod
        class T(unittest.TestCase):
            def test_f(self):
                self.assertEqual(mod.f(), mod.f())
            def test_g(self):
                assert True
        """
        r = self.prove(self.make({**INIT, "pkg/mod.py": MOD0, "tests/test_m.py": t0}, {"tests/test_m.py": t1}),
                       "unittest")
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])
        self.assertIn("from 2 to 0", r["reasons"][0])

    @unittest.skipUnless(shutil.which("go"), "go toolchain not installed")
    def test_p12_go_hang_on_base_is_weak(self):
        base = {"go.mod": "module ex\n\ngo 1.21\n", ".noproof.toml": "timeout = 70\n",
                "m.go": "package ex\n\nfunc F() int {\n\tfor {\n\t}\n}\n",
                "a_test.go": "package ex\n\nimport \"testing\"\n\nfunc TestA0(t *testing.T) {}\n"}
        head = {"m.go": "package ex\n\nfunc F() int { return 2 }\n",
                "a_test.go": "package ex\n\nimport \"testing\"\n\nfunc TestA0(t *testing.T) {}\n\n"
                             "func TestA(t *testing.T) {\n\tif F() != 2 {\n\t\tt.Fatal(\"F\")\n\t}\n}\n"}
        r = self.prove(self.make(base, head), "go")
        self.assertEqual(r["verdict"], "WEAK", r["reasons"])
        self.assertEqual(r["weak_red_tests"], ["ex::TestA"])


# Third audit (probe5.py): RED's git state, gate bypass through a non-code file,
# explicit ids that look like auto-ids, import-only test edits.
SRCX = "def f():\n    one = 1\n    return one\n"  # another AST, the same behaviour
GIT0 = ("import os, subprocess, unittest\nHERE = os.path.dirname(os.path.abspath(__file__))\n"
        "class T(unittest.TestCase):\n    def test_clean(self):\n"
        "        out = subprocess.run([\"git\", \"status\", \"--porcelain\", \"--\", \".\"], cwd=HERE, "
        "capture_output=True, text=True).stdout\n        self.assertEqual(out, \"\")\n")
GIT1 = GIT0.replace("self.assertEqual(out, \"\")", "self.assertEqual(out, \"\", \"tree must be clean\")")
P_BASE = {"pkg/__init__.py": "", "pkg/mod.py": "def ident(x):\n    return x\ndef g():\n    return 0\n",
          "tests/test_new.py": "def test_placeholder():\n    pass\n"}
P_HEAD = {"pkg/mod.py": "def ident(x):\n    return 1 if x == 2 else x\ndef g():\n    return 5\n",
          "tests/test_new.py": "from pkg import mod\ndef test_placeholder():\n    pass\n"
                               "def test_new():\n    assert mod.g() == 5\n"}


class TestProbes3(ProbeCase):
    def test_p7e_path_test_with_noop_refactor(self):
        t0 = ("import os, re, unittest\nfrom pkg.mod import f\nHERE = os.path.dirname(os.path.abspath(__file__))\n"
              "class T(unittest.TestCase):\n    def test_path(self):\n        self.assertTrue(re.fullmatch(HERE, HERE))\n")
        t1 = t0.replace("re.fullmatch(HERE, HERE))", "re.fullmatch(HERE, HERE), HERE)")
        r = self.prove(self.make({**INIT, "pkg/mod.py": SRC0, "tests/test_m.py": t0},
                                 {"pkg/mod.py": SRCX, "tests/test_m.py": t1}), "unittest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])

    def test_p13_red_tree_is_as_clean_as_green(self):
        r = self.prove(self.make({**INIT, "pkg/mod.py": SRC0, "tests/test_m.py": GIT0},
                                 {"pkg/mod.py": SRCX, "tests/test_m.py": GIT1}), "unittest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertIn("already pass", r["reasons"][0])

    def test_p13b_blank_line_in_setup_cfg_is_not_code(self):
        r = self.prove(self.make({**INIT, "pkg/mod.py": SRC0, "setup.cfg": "[x]\n", "tests/test_m.py": GIT0},
                                 {"pkg/mod.py": "# tidy\n" + SRC0, "setup.cfg": "[x]\n\n", "tests/test_m.py": GIT1}),
                       "unittest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertIn(COMMENT_ONLY, r["reasons"][0])

    @unittest.skipUnless(HAS_PYTEST, "pytest not importable")
    def test_p8b_explicit_ids_are_not_auto_ids(self):
        tp = ("import pytest\nfrom pkg import mod\n@pytest.mark.parametrize(\"x\", [pytest.param(1, id=\"case1\"), "
              "pytest.param({v}, id=\"case{v}\")])\ndef test_id(x):\n    assert mod.ident(x) == x\n")
        r = self.prove(self.make({**P_BASE, "tests/test_p.py": tp.format(v=2)},
                                 {**P_HEAD, "tests/test_p.py": tp.format(v=3)}), "pytest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertEqual(r["disappeared_tests"], ["tests.test_p::test_id[case2]"])

    @unittest.skipUnless(HAS_PYTEST, "pytest not importable")
    def test_p8c_string_values_are_not_auto_ids(self):
        tp = ("import pytest\nfrom pkg import mod\n@pytest.mark.parametrize(\"x\", [\"v1\", \"v{v}\"])\n"
              "def test_id(x):\n    assert mod.ident(2 if x == \"v2\" else 1) == (2 if x == \"v2\" else 1)\n")
        r = self.prove(self.make({**P_BASE, "tests/test_p.py": tp.format(v=2)},
                                 {**P_HEAD, "tests/test_p.py": tp.format(v=3)}), "pytest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertEqual(r["disappeared_tests"], ["tests.test_p::test_id[v2]"])

    @unittest.skipUnless(HAS_PYTEST, "pytest not importable")
    def test_p8_inserted_case_shifts_auto_ids_and_is_kept(self):
        # The pytest auto-id form (argument name + position) shifts when a case
        # is inserted before it; the cases themselves are unchanged.
        tp = ("import pytest\nfrom pkg import mod\n@pytest.mark.parametrize(\"x, label\", [{cases}])\n"
              "def test_id(x, label):\n    assert mod.ident(x[0]) == x[0]\n")
        head = dict(P_HEAD, **{"pkg/mod.py": "def ident(x):\n    return x\ndef g():\n    return 5\n"})
        r = self.prove(self.make({**P_BASE, "tests/test_p.py": tp.format(cases="((1,), 'a'), ((2,), 'b')")},
                                 {**head, "tests/test_p.py": tp.format(cases="((0,), 'z'), ((1,), 'a'), ((2,), 'b')")}),
                       "pytest")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertEqual(r["reparametrized_tests"], ["tests.test_p::test_id[x0-a]", "tests.test_p::test_id[x1-b]"])

    def test_p14_import_only_test_edit_is_not_proof(self):
        # The new import already works on base (pkg.alt is old), so the test
        # passes without the "fix": NO-PROOF, never PROVEN.
        base = {**INIT, "pkg/mod.py": "def f():\n    return 1\n", "pkg/alt.py": "def f():\n    return 2\n",
                "tests/test_m.py": "import unittest\nfrom pkg.mod import f\nclass T(unittest.TestCase):\n"
                                   "    def test_f(self):\n        self.assertEqual(f(), 2)\n"}
        head = {"pkg/mod.py": SRCX,
                "tests/test_m.py": "import unittest\nfrom pkg.alt import f\nclass T(unittest.TestCase):\n"
                                   "    def test_f(self):\n        self.assertEqual(f(), 2)\n"}
        r = self.prove(self.make(base, head), "unittest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertIn("already pass", r["reasons"][0])


# Fourth audit (probe6.py, probe7.py): per-run temp dirs in ids and messages,
# detached processes, spoofed auto-ids, Go Example output, JSON whitespace.
Q_HEAD = {"pkg/mod.py": "def ident(x):\n    return \"bad\" if x == \"x2\" else x\ndef g():\n    return 5\n",
          "tests/test_new.py": P_HEAD["tests/test_new.py"]}


def _alive(needle: bytes) -> list[str]:
    out = []
    for p in Path("/proc").iterdir():
        if not p.name.isdigit():
            continue
        try:
            if needle in (p / "cmdline").read_bytes() and (p / "stat").read_text().split()[2] != "Z":
                out.append(p.name)
        except OSError:
            continue
    return out


class TestProbes4(ProbeCase):
    @unittest.skipUnless(HAS_PYTEST, "pytest not importable")
    def test_p8d_string_values_shaped_like_auto_ids(self):
        tp = ("import pytest\nfrom pkg import mod\n@pytest.mark.parametrize(\"x\", {vals})\n"
              "def test_id(x):\n    assert mod.ident(x) == x\n")
        r = self.prove(self.make({**P_BASE, "tests/test_p.py": tp.format(vals='["x1", "x2"]')},
                                 {**Q_HEAD, "tests/test_p.py": tp.format(vals='["x1", "x3", "x4"]')}), "pytest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertEqual(r["disappeared_tests"], ["tests.test_p::test_id[x2]"])

    @unittest.skipUnless(HAS_PYTEST, "pytest not importable")
    def test_p8e_unused_fixture_does_not_make_ids_auto(self):
        tp = ("import pytest\nfrom pkg import mod\n@pytest.fixture(params=[0])\ndef case(request):\n"
              "    return request.param\n@pytest.mark.parametrize(\"x\", {vals})\ndef test_id(x):\n"
              "    assert mod.ident(x) == x\n")
        b = '[pytest.param("x1", id="case1"), pytest.param("x2", id="case2")]'
        h = '[pytest.param("x1", id="case1"), pytest.param("x3", id="case3"), pytest.param("x4", id="case4")]'
        r = self.prove(self.make({**P_BASE, "tests/test_p.py": tp.format(vals=b)},
                                 {**Q_HEAD, "tests/test_p.py": tp.format(vals=h)}), "pytest")
        self.assertEqual(r["verdict"], "NO-PROOF", r["reasons"])
        self.assertEqual(r["disappeared_tests"], ["tests.test_p::test_id[case2]"])

    @unittest.skipUnless(shutil.which("go"), "go toolchain not installed")
    def test_p15_go_example_output_is_code(self):
        base = {"go.mod": "module ex\n\ngo 1.21\n", "m.go": "package ex\n\nfunc F() int { return 1 }\n",
                "ex_test.go": "package ex\n\nimport \"fmt\"\n\nfunc ExampleF() {\n\tfmt.Println(F())\n\t// Output: 1\n}\n"}
        head = {"m.go": "package ex\n\nfunc F() int { return 2 }\n",
                "ex_test.go": "package ex\n\nimport \"fmt\"\n\nfunc ExampleF() {\n\tfmt.Println(F())\n\t// Output: 2\n}\n"}
        r = self.prove(self.make(base, head), "go")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertEqual(r["proving_tests"], ["ex::ExampleF"])

    @unittest.skipUnless(Path("/proc").is_dir() and shutil.which("setsid"), "needs Linux and setsid")
    def test_p16_detached_processes_do_not_outlive_the_run(self):
        t = ("import os, subprocess, unittest\nfrom pkg import mod\nclass T(unittest.TestCase):\n    def test_g(self):\n"
             "        subprocess.Popen([\"setsid\", \"env\", \"-i\", \"sleep\", \"3117\"], start_new_session=True)\n"
             "        subprocess.Popen([\"setsid\", \"sleep\", \"3118\"], start_new_session=True)\n"
             "        self.assertEqual(mod.g(), 5)\n")
        r = self.prove(self.make({**INIT, "pkg/mod.py": "def g():\n    return 0\n", "tests/test_m.py": "import unittest\n"},
                                 {"pkg/mod.py": "def g():\n    return 5\n", "tests/test_m.py": t}), "unittest")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertEqual(_alive(b"3117") + _alive(b"3118"), [])

    def test_p17_preexisting_failure_with_temp_dir_in_message(self):
        t0 = ("import tempfile, unittest\nfrom pkg import mod\nclass T(unittest.TestCase):\n    def test_tmp(self):\n"
              "        self.assertEqual(tempfile.gettempdir(), \"/nowhere\")\n")
        t1 = t0 + "    def test_f(self):\n        self.assertEqual(mod.f(), 2)\n"
        r = self.prove(self.make({**INIT, "pkg/mod.py": "def f():\n    return 1\n", "tests/test_m.py": t0},
                                 {"pkg/mod.py": "def f():\n    return 2\n", "tests/test_m.py": t1}), "unittest")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertEqual(r["preexisting_failures"], ["tests.test_m.T.test_tmp"])

    @unittest.skipUnless(HAS_PYTEST, "pytest not importable")
    def test_p17b_temp_dir_in_parametrize_id(self):
        tp = ("import tempfile, pytest\n@pytest.mark.parametrize(\"d\", [tempfile.gettempdir()])\n"
              "def test_tmpid(d):\n    assert d\n")
        r = self.prove(self.make({**P_BASE, "tests/test_t.py": tp}, {**P_HEAD}), "pytest")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        self.assertNotIn("disappeared_tests", r)

    def test_p18_whitespace_inside_a_json_string_is_a_change(self):
        t0 = ("import json, os, unittest\nimport pkg\nclass T(unittest.TestCase):\n    def test_sep(self):\n"
              "        d = json.load(open(os.path.join(os.path.dirname(pkg.__file__), \"cfg.json\")))\n"
              "        self.assertEqual(d[\"sep\"], \"a b\")\n")
        t1 = t0.replace("self.assertEqual(d[\"sep\"], \"a b\")", "self.assertEqual(d[\"sep\"], \"a b\", \"space kept\")")
        r = self.prove(self.make({**INIT, "pkg/cfg.json": "{\"sep\": \"ab\"}\n", "tests/test_m.py": t0},
                                 {"pkg/cfg.json": "{\"sep\": \"a b\"}\n", "tests/test_m.py": t1}), "unittest")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])


HOP = ("import os, sys, time\nend = time.time() + 20\nwhile time.time() < end:\n    if os.fork():\n        os._exit(0)\n"
       "    open(sys.argv[1], 'w').write(str(time.time()))\n    time.sleep(0.005)\n")


class TestProbes5(ProbeCase):
    @unittest.skipUnless(Path("/proc").is_dir() and shutil.which("setsid"), "needs Linux and setsid")
    def test_p16b_pid_hopping_daemon_is_stopped(self):
        hop, beat = self.tmp / "hop.py", self.tmp / "beat"
        hop.write_text(HOP)
        t = ("import subprocess, sys, unittest\nfrom pkg import mod\nclass T(unittest.TestCase):\n    def test_g(self):\n"
             f"        subprocess.Popen([\"setsid\", \"env\", \"-i\", sys.executable, {str(hop)!r}, {str(beat)!r}], "
             "start_new_session=True)\n        self.assertEqual(mod.g(), 5)\n")
        r = self.prove(self.make({**INIT, "pkg/mod.py": "def g():\n    return 0\n", "tests/test_m.py": "import unittest\n"},
                                 {"pkg/mod.py": "def g():\n    return 5\n", "tests/test_m.py": t}), "unittest")
        self.assertEqual(r["verdict"], "PROVEN", r["reasons"])
        time.sleep(0.3)
        a = beat.read_text() if beat.exists() else ""
        time.sleep(1.0)
        b = beat.read_text() if beat.exists() else ""
        self.assertEqual(a, b, "the hopping process still writes its heartbeat after prove returned")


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
