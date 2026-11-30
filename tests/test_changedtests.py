"""Mapping a diff to the test functions it changed."""

from __future__ import annotations

import unittest

from noproof.changedtests import _go_changed, _python_changed, make_predicate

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


class TestPythonMap(unittest.TestCase):
    def test_function_body(self):
        self.assertEqual(_python_changed(PY, {11}), {"test_a"})

    def test_decorator_line_belongs_to_function(self):
        self.assertEqual(_python_changed(PY, {9}), {"test_a"})

    def test_import_line_is_ignored(self):
        self.assertEqual(_python_changed(PY, {2, 25}), {"test_c"})

    def test_class_attribute_marks_all_methods(self):
        self.assertEqual(_python_changed(PY, {15}), {"test_b1", "test_b2"})

    def test_helper_change_marks_whole_file(self):
        self.assertEqual(_python_changed(PY, {6}), {"_make", "test_a", "test_b1", "test_b2", "test_c"})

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


class TestGoMap(unittest.TestCase):
    def test_test_function(self):
        self.assertEqual(_go_changed(GO, {11}), {"TestA"})

    def test_import_ignored(self):
        self.assertEqual(_go_changed(GO, {4, 16}), {"TestB"})

    def test_helper_marks_all_tests(self):
        self.assertEqual(_go_changed(GO, {7}), {"TestA", "TestB"})

    def test_predicate(self):
        pred = make_predicate({"calc/a_test.go": {"TestA"}}, "go")
        self.assertTrue(pred("m/calc::TestA/sub"))
        self.assertFalse(pred("m/calc::TestUnixSocket"))
        self.assertTrue(pred("m/calc::(build)"))


if __name__ == "__main__":
    unittest.main()
