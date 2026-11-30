"""Mapping a diff to the test functions it changed (by code, not by lines)."""

from __future__ import annotations

import unittest

from noproof.changedtests import FixtureEffect, _go_changed, _python_changed, count_assertions, make_predicate

PY = """\
import pytest
from x import helper


def _make():
    return 1


@pytest.mark.parametrize("a", [1, 2])
def test_a(a):
    assert a


class TestB:
    attr = 1

    def test_b1(self):
        assert True

    def test_b2(self):
        assert True


def test_c():
    assert True
"""

GO = """\
package calc

import (
\t"testing"
)

func helper() int { return 1 }

func TestA(t *testing.T) {
\tif helper() != 1 {
\t\tt.Fatal("a")
\t}
}

func TestB(t *testing.T) {
\tt.Log("b")
}
"""

ALL_PY = {"test_a", "test_b1", "test_b2", "test_c"}


class TestPythonMap(unittest.TestCase):
    def test_function_body(self):
        self.assertEqual(_python_changed(PY.replace("assert a\n", "assert a > 0\n"), PY), {"test_a"})

    def test_decorator_belongs_to_function(self):
        self.assertEqual(_python_changed(PY.replace("[1, 2]", "[1, 3]"), PY), {"test_a"})

    def test_import_change_is_ignored(self):
        head = PY.replace("from x import helper", "from x import helper, other")
        self.assertEqual(_python_changed(head, PY), set())

    def test_class_attribute_marks_all_methods(self):
        self.assertEqual(_python_changed(PY.replace("attr = 1", "attr = 2"), PY), {"test_b1", "test_b2"})

    def test_helper_change_marks_whole_file(self):
        self.assertEqual(_python_changed(PY.replace("return 1", "return 2"), PY), ALL_PY)

    def test_new_file_marks_everything(self):
        self.assertEqual(_python_changed(PY, None), ALL_PY)

    def test_comments_blank_lines_and_docstrings_are_not_edits(self):
        head = (PY.replace("def test_c():\n", "def test_c():\n    \"\"\"Doc.\"\"\"\n    # why\n\n")
                  .replace("def _make():\n", "def _make():  # helper\n") + "\n\n# end\n")
        self.assertEqual(_python_changed(head, PY), set())

    def test_new_function_is_changed(self):
        self.assertEqual(_python_changed(PY + "\n\ndef test_d():\n    assert 1\n", PY), {"test_d"})

    def test_predicate(self):
        pred = make_predicate({"tests/test_x.py": {"test_a"}}, "pytest")
        self.assertTrue(pred("tests.test_x::test_a[1]"))
        self.assertFalse(pred("tests.test_x::test_c"))
        self.assertFalse(pred("tests.test_x.TestB::test_b1"))
        self.assertTrue(pred("tests.test_other::test_c"))  # unknown file: strict
        self.assertTrue(pred("tests.test_x::(collect)"))
        upred = make_predicate({"tests/test_x.py": {"test_a"}}, "unittest")
        self.assertTrue(upred("test_x.T.test_a"))
        self.assertFalse(upred("test_x.T.test_c"))

    def test_predicate_fixture_effects(self):
        cmap = {"tests/test_x.py": {"test_a"}}
        self.assertFalse(make_predicate(cmap, "pytest", FixtureEffect())("tests.test_x::test_c"))
        self.assertTrue(make_predicate(cmap, "pytest", FixtureEffect(all_tests=True))("tests.test_x::test_c"))
        self.assertTrue(make_predicate(cmap, "pytest", FixtureEffect(py_all=True))("tests.test_x::test_c"))


class TestGoMap(unittest.TestCase):
    def test_test_function(self):
        self.assertEqual(_go_changed(GO.replace('t.Fatal("a")', 't.Fatal("A")'), GO), {"TestA"})

    def test_import_ignored(self):
        self.assertEqual(_go_changed(GO.replace('\t"testing"\n', '\t"testing"\n\t"fmt"\n'), GO), set())

    def test_helper_marks_all_tests(self):
        self.assertEqual(_go_changed(GO.replace("return 1", "return 2"), GO), {"TestA", "TestB"})

    def test_comments_and_whitespace_are_not_edits(self):
        head = GO.replace("func TestB(t *testing.T) {\n", "// TestB logs.\nfunc TestB(t *testing.T) {\n\t// note\n\n")
        self.assertEqual(_go_changed(head + "\n/* end */\n", GO), set())

    def test_string_with_slashes_is_code(self):
        self.assertEqual(_go_changed(GO.replace('t.Log("b")', 't.Log("b // c")'), GO), {"TestB"})

    def test_predicate(self):
        pred = make_predicate({"calc/a_test.go": {"TestA"}}, "go")
        self.assertTrue(pred("m/calc::TestA/sub"))
        self.assertFalse(pred("m/calc::TestUnixSocket"))
        self.assertTrue(pred("m/calc::(build)"))
        pkg = make_predicate({"calc/a_test.go": {"TestA"}}, "go", FixtureEffect(go_dirs={"calc"}), "m")
        self.assertTrue(pkg("m/calc::TestUnixSocket"))
        self.assertFalse(pkg("m/other::TestUnixSocket"))


class TestAssertionCount(unittest.TestCase):
    def test_vacuous_assertions_do_not_count(self):
        text = ("import unittest\nclass T(unittest.TestCase):\n    def test_x(self):\n"
                "        assert True\n        assert x == x\n        self.assertEqual(f(), f())\n"
                "        self.assertTrue(1)\n        assert f() == 1\n        self.assertEqual(f(), 1)\n")
        self.assertEqual(count_assertions(text, "tests/test_x.py"), 2)

    def test_go_assertions_ignore_comments(self):
        text = 'package p\n\nfunc TestX(t *testing.T) {\n\t// t.Fatal("no")\n\tt.Errorf("x")\n\trequire.Equal(t, 1, 2)\n}\n'
        self.assertEqual(count_assertions(text, "p/x_test.go"), 2)


class TestGoDirectives(unittest.TestCase):
    def test_build_and_embed_directives_are_code(self):
        from noproof.changedtests import go_tokens
        a = "//go:build linux\n\npackage p\n\n//go:embed a.txt\nvar s string\n"
        self.assertNotEqual(go_tokens(a), go_tokens(a.replace("linux", "darwin")))
        self.assertNotEqual(go_tokens(a), go_tokens(a.replace("a.txt", "b.txt")))
        self.assertEqual(go_tokens(a), go_tokens(a.replace("var s", "// note\nvar s")))

    def test_cgo_preamble_is_code(self):
        from noproof.changedtests import go_tokens
        a = 'package p\n\n// #include <stdio.h>\n// int one() { return 1; }\nimport "C"\n'
        self.assertNotEqual(go_tokens(a), go_tokens(a.replace("return 1", "return 2")))


class TestNamesPath(unittest.TestCase):
    def test_reference_rules(self):
        from noproof.changedtests import _names_path
        self.assertTrue(_names_path("open(os.path.join(HERE, 'data.txt'))", "tests/test_a.py", "tests/data.txt"))
        self.assertTrue(_names_path('p = HERE / "fixtures/x.json"', "tests/test_a.py", "tests/fixtures/x.json"))
        self.assertTrue(_names_path('os.path.join(HERE, "fixtures", "x.json")', "tests/test_a.py",
                                    "tests/fixtures/x.json"))
        self.assertFalse(_names_path('"x.json"', "tests/test_a.py", "tests/fixtures/x.json"))
        self.assertFalse(_names_path('"x.json"', "tests/test_a.py", "other/x.json"))


class TestArgnames(unittest.TestCase):
    def test_argnames_of_decorators(self):
        import ast
        from noproof.changedtests import _argnames_of
        dec = ast.parse('@pytest.mark.parametrize(("styles", "ref"), [])\ndef f(): pass').body[0].decorator_list[0]
        self.assertEqual(_argnames_of(dec), {"styles", "ref"})
        dec = ast.parse('@pytest.mark.parametrize("a, b", [])\ndef f(): pass').body[0].decorator_list[0]
        self.assertEqual(_argnames_of(dec), {"a", "b"})


class TestRound4(unittest.TestCase):
    def test_example_output_block_is_code(self):
        from noproof.changedtests import go_tokens
        a = "func ExampleF() {\n\tfmt.Println(1)\n\t// Output:\n\t// 1\n\t// 2\n}\n"
        self.assertNotEqual(go_tokens(a), go_tokens(a.replace("// 2", "// 3")))
        self.assertEqual(go_tokens(a), go_tokens(a.replace("fmt.Println(1)", "// say it\n\tfmt.Println(1)")))

    def test_path_in_a_comment_is_not_a_reference(self):
        from noproof.changedtests import _names_path
        self.assertFalse(_names_path("# see data.txt\nX = 1\n", "tests/test_a.py", "tests/data.txt"))
        self.assertTrue(_names_path("X = 'data.txt'\n", "tests/test_a.py", "tests/data.txt"))
        self.assertFalse(_names_path('package p\n// data.txt\nvar x = 1\n', "p/a_test.go", "p/data.txt"))
        self.assertTrue(_names_path('package p\nvar x = "data.txt"\n', "p/a_test.go", "p/data.txt"))

    def test_auto_id_names(self):
        import ast
        from noproof.changedtests import _argnames_of

        def names(src):
            return _argnames_of(ast.parse(src + "\ndef f(): pass").body[0].decorator_list[0])
        self.assertEqual(names('@pytest.mark.parametrize(("styles", "ref"), [({"a": 1}, "x"), ({}, "y")])'),
                         {"styles"})
        self.assertEqual(names('@pytest.mark.parametrize("x", ["x1", "x2"])'), set())
        self.assertEqual(names('@pytest.mark.parametrize("x", [(1,), (2,)], ids=["a", "b"])'), set())
        self.assertEqual(names('@pytest.mark.parametrize("x", [pytest.param((1,), id="c1")])'), set())
        self.assertEqual(names('@pytest.mark.parametrize("x", CASES)'), set())
        self.assertEqual(names('@pytest.mark.parametrize("x", [(1,), [2]])'), {"x"})


if __name__ == "__main__":
    unittest.main()
