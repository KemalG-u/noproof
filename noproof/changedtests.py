"""Which test functions did the diff actually change?

The runners execute whole changed test files (Python) or whole packages (Go),
so they also run tests the change never touched. Those must not decide the
GREEN step: a test that fails on both base and head and was not edited is a
pre-existing failure (often an environment limit, e.g. a unix-socket test in a
sandbox), not evidence that the fix is wrong.

``changed_map`` returns, per changed test file, the names of the test
functions whose lines (including decorators) were added or modified. When a
change cannot be pinned to test functions (a helper, a fixture, module-level
data, a class attribute), every function in the file counts as changed. That
is the conservative side: it can only make GREEN stricter.

Only Python (pytest/unittest ids) and Go ids are mapped; other runners treat
every test in the run as changed.
"""

from __future__ import annotations

import ast
import re
from pathlib import PurePosixPath

from noproof.gitutil import git, show_file

_IGNORABLE_PY = re.compile(r"^\s*($|#|import\s|from\s\S+\s+import\s|@pytest\.mark\.(?!skip|xfail))")
_IGNORABLE_GO = re.compile(r"^\s*($|//|package\s|import\s|\)|\"[^\"]*\"$|\w+\s+\"[^\"]*\"$)")


def _added_lines(repo, base: str, head: str, path: str) -> set[int]:
    out = git(["diff", "-U0", "--no-color", base, head, "--", path], repo)
    lines: set[int] = set()
    for m in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", out, re.M):
        start, count = int(m.group(1)), int(m.group(2) or 1)
        lines.update(range(start, start + count))
    return lines


def _python_changed(text: str, added: set[int]) -> set[str]:
    lines = text.split("\n")
    tree = ast.parse(text)
    funcs: list[tuple[str, int, int]] = []
    classes: list[tuple[ast.ClassDef, int, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = min([d.lineno for d in node.decorator_list] + [node.lineno])
            funcs.append((node.name, start, node.end_lineno or node.lineno))
        elif isinstance(node, ast.ClassDef):
            start = min([d.lineno for d in node.decorator_list] + [node.lineno])
            classes.append((node, start, node.end_lineno or node.lineno))
    every = {name for name, _, _ in funcs}
    changed: set[str] = set()
    for ln in sorted(added):
        hit = [name for name, s, e in funcs if s <= ln <= e]
        if hit:
            # innermost def wins; a changed helper or fixture affects everything
            name = min(((n, e - s) for n, s, e in funcs if s <= ln <= e and n in hit), key=lambda x: x[1])[0]
            if not name.startswith("test"):
                return every
            changed.add(name)
            continue
        text_ln = lines[ln - 1] if 0 < ln <= len(lines) else ""
        if _IGNORABLE_PY.match(text_ln):
            continue
        owner = [c for c, s, e in classes if s <= ln <= e]
        if owner:  # class attribute or class header: all its methods
            changed |= {n.name for n in ast.walk(owner[-1]) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
            continue
        return every
    return changed


_GO_FUNC = re.compile(r"^func\s+(?:\([^)]*\)\s*)?(\w+)\s*\(")


def _go_changed(text: str, added: set[int]) -> set[str]:
    lines = text.split("\n")
    funcs: list[tuple[str, int, int]] = []
    cur = None
    for i, ln in enumerate(lines, 1):
        m = _GO_FUNC.match(ln)
        if m:
            cur = (m.group(1), i)
            if ln.rstrip().endswith("}"):
                funcs.append((cur[0], i, i))
                cur = None
        elif cur and ln.startswith("}"):
            funcs.append((cur[0], cur[1], i))
            cur = None
    tests = {n for n, _, _ in funcs if n.startswith(("Test", "Example", "Fuzz", "Benchmark"))}
    changed: set[str] = set()
    in_import = False
    for i, ln in enumerate(lines, 1):
        if ln.startswith("import ("):
            in_import = True
        if i in added:
            hit = [n for n, s, e in funcs if s <= i <= e]
            if hit:
                if hit[0] not in tests:
                    return tests  # changed helper
                changed.add(hit[0])
            elif not (in_import or _IGNORABLE_GO.match(ln)):
                return tests  # var/const/type block at file level
        if in_import and ln.startswith(")"):
            in_import = False
    return changed


def changed_map(repo, base: str, head: str, test_files: list[str]) -> dict[str, set[str]] | None:
    out: dict[str, set[str]] = {}
    for path in test_files:
        if not (path.endswith(".py") or path.endswith(".go")):
            continue
        raw = show_file(repo, head, path)
        if raw is None:
            continue
        text = raw.decode("utf-8", "replace")
        added = _added_lines(repo, base, head, path)
        try:
            out[path] = _go_changed(text, added) if path.endswith(".go") else _python_changed(text, added)
        except SyntaxError:
            return None  # cannot tell: everything counts
    return out


def _py_module(path: str) -> str:
    return ".".join(PurePosixPath(path).with_suffix("").parts)


def make_predicate(cmap: dict[str, set[str]] | None, runner: str, fixtures: list[str] | None = None,
                   go_module: str | None = None):
    """Return is_changed(test_id) -> bool.

    A changed fixture (conftest.py, a helper module, testdata, a golden file)
    counts every test it can reach as changed: in Go every test of the package
    that owns the fixture, in Python every test of the run.
    """
    fixtures = fixtures or []
    if cmap is None or runner not in ("pytest", "unittest", "go"):
        return lambda tid: True
    if runner == "go":
        names = set().union(*cmap.values()) if cmap else set()
        go_files = [p for p in cmap if p.endswith(".go")]
        fixture_pkgs = set()
        for f in fixtures:
            d = _go_fixture_pkg(f)
            if go_module:
                fixture_pkgs.add(go_module if d == "." else f"{go_module}/{d}")
            else:
                fixture_pkgs.add("*")

        def go_pred(tid: str) -> bool:
            if "(build)" in tid or not go_files:
                return True
            pkg = tid.split("::")[0]
            if "*" in fixture_pkgs or pkg in fixture_pkgs:
                return True
            return tid.split("::")[-1].split("/")[0] in names
        return go_pred
    if fixtures:
        return lambda tid: True

    mods = {_py_module(p): names for p, names in cmap.items() if p.endswith(".py")}

    def py_pred(tid: str) -> bool:
        if "(collect)" in tid:
            return True
        if "::" in tid:
            prefix, name = tid.split("::", 1)
        else:
            prefix, _, name = tid.rpartition(".")
        name = name.split("[")[0].split("::")[-1]
        parts = prefix.split(".")
        for i in range(len(parts), 0, -1):
            cand = ".".join(parts[:i])
            for mod, names in mods.items():
                if mod == cand or mod.endswith("." + cand):
                    return name in names
        return True  # unknown file: stay strict
    return py_pred


_RUNNABLE_PY = re.compile(r"^(test_.*|.*_test)\.py$")


def fixture_files(test_files: list[str]) -> list[str]:
    """Changed test-side files that are not themselves test files: conftest.py,
    helpers, testdata, golden files. They can change any test near them."""
    out = []
    for p in test_files:
        name = PurePosixPath(p).name
        if p.endswith(".py") and _RUNNABLE_PY.match(name):
            continue
        if p.endswith("_test.go"):
            continue
        out.append(p)
    return out


def _go_fixture_pkg(path: str) -> str:
    parts = PurePosixPath(path).parts[:-1]
    if "testdata" in parts:
        parts = parts[: parts.index("testdata")]
    return "/".join(parts) or "."


def count_assertions(text: str, path: str) -> int | None:
    """Assertions in a test file: assert statements and assert*/raises/warns/fail
    calls (Python), t.Error*/t.Fatal*/t.Fail* and assert./require. calls (Go)."""
    if path.endswith(".py"):
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return None
        n = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                n += 1
            elif isinstance(node, ast.Call):
                f = node.func
                name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
                if name.startswith("assert") or name in ("raises", "warns", "fail", "deprecated_call"):
                    n += 1
        return n
    if path.endswith(".go"):
        return len(re.findall(r"\b\w+\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow)\(|\b(?:assert|require)\.\w+\(", text))
    return None


def assertion_totals(repo, base: str, head: str, test_files: list[str]) -> tuple[int, int] | None:
    """(assertions on base, assertions on head) over the changed test files."""
    b = h = 0
    for path in test_files:
        for commit, acc in ((base, "b"), (head, "h")):
            raw = show_file(repo, commit, path)
            if raw is None:
                continue
            n = count_assertions(raw.decode("utf-8", "replace"), path)
            if n is None:
                if path.endswith((".py", ".go")):
                    return None
                continue
            if acc == "b":
                b += n
            else:
                h += n
    return b, h
