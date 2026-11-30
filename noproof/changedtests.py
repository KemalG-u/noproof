"""Which test functions did the diff actually change?

The runners execute whole changed test files (Python) or whole packages (Go),
so they also run tests the change never touched. Only a test the diff really
changed can prove a fix, and an untouched test that fails the same way on base
and head is a pre-existing failure, not evidence against the fix.

"Changed" is decided on code, not on lines: a Python file is compared as an
AST per function (comments, blank lines and docstrings do not count), a Go file
as a token stream per function with comments dropped. Per changed test file:

- a test function that is new or whose code differs is changed;
- a change to a non-test function (a helper or fixture) or to module-level code
  (imports aside) makes every test in that file changed;
- a change to class-level code (bases, decorators, attributes) makes every
  method of that class changed.

Test-side files that are not test files ("fixtures") widen this:

- a Python helper or conftest.py whose AST changed makes every test of the run
  changed; a Go non-test file in a test directory, every test of its package;
- a data file (JSON, text, golden file, ...) counts only when it sits in a
  ``testdata`` directory (every test of that package in Go, of the run in
  Python) or when a test file names it (every test in that file; every test of
  the run or package when a helper or conftest names it). A data file nothing
  names changes nothing.

A comment- or whitespace-only edit to a fixture changes nothing either.
"""

from __future__ import annotations

import ast
import posixpath
import re
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from noproof.gitutil import git, show_file

_RUNNABLE_PY = re.compile(r"^(test_.*|.*_test)\.py$")


# ---------------------------------------------------------------- python

def _strip_docstring(body: list) -> list:
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and isinstance(body[0].value.value, str):
        return body[1:]
    return body


def _dump(node) -> str:
    return ast.dump(node, include_attributes=False)


def _func_dump(node) -> str:
    """A function's code: decorators, signature and body, its docstring aside."""
    parts = [node.name, _dump(node.args), _dump(node.returns) if node.returns else ""]
    parts += [_dump(d) for d in node.decorator_list]
    parts += [_dump(s) for s in _strip_docstring(list(node.body))]
    return "\x00".join(parts)


def _class_header(node) -> str:
    parts = [node.name] + [_dump(b) for b in node.bases] + [_dump(k) for k in node.keywords]
    parts += [_dump(d) for d in node.decorator_list]
    parts += [_dump(s) for s in _strip_docstring(list(node.body))
              if not isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    return "\x00".join(parts)


@dataclass
class _PyUnits:
    tests: dict[str, tuple[str, str]] = field(default_factory=dict)  # qualname -> (name, dump)
    helpers: dict[str, str] = field(default_factory=dict)  # qualname -> dump
    classes: dict[str, str] = field(default_factory=dict)  # class qualname -> header dump
    methods: dict[str, set[str]] = field(default_factory=dict)  # class qualname -> test names
    module: list[str] = field(default_factory=list)


def _py_units(text: str) -> _PyUnits:
    u = _PyUnits()
    tree = ast.parse(text)

    def walk(body, prefix: str, cls: str | None):
        for node in _strip_docstring(list(body)):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = prefix + node.name
                if node.name.startswith("test"):
                    u.tests[q] = (node.name, _func_dump(node))
                    if cls:
                        u.methods.setdefault(cls, set()).add(node.name)
                else:
                    u.helpers[q] = _func_dump(node)
            elif isinstance(node, ast.ClassDef):
                q = prefix + node.name
                u.classes[q] = _class_header(node)
                walk(node.body, q + ".", q)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            elif cls is None:
                u.module.append(_dump(node))
    walk(tree.body, "", None)
    return u


def _python_changed(head_text: str, base_text: str | None) -> set[str]:
    head = _py_units(head_text)
    every = {name for name, _ in head.tests.values()}
    if base_text is None:
        return every
    base = _py_units(base_text)
    if head.module != base.module or head.helpers != base.helpers:
        return every
    changed: set[str] = set()
    for q, (name, dump) in head.tests.items():
        old = base.tests.get(q)
        if old is None or old[1] != dump:
            changed.add(name)
    for q, header in head.classes.items():
        if base.classes.get(q) != header:
            changed |= head.methods.get(q, set())
    return changed


def _py_semantic(text: str) -> str:
    """The whole module's code. Docstrings stay: click turns them into help
    text, so a docstring can be the fix."""
    return _dump(ast.parse(text))


# ---------------------------------------------------------------- go

_GO_TOKEN = re.compile(r"`[^`]*`|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|//[^\n]*|/\*.*?\*/|\w+|[^\s\w]", re.S)
_GO_FUNC = re.compile(r"^func\s+(?:\([^)]*\)\s*)?(\w+)\s*[\[(]")


_GO_DIRECTIVE = re.compile(r"^//(?:go:|line |export |extern |\s*\+build)")


_GO_OUTPUT = re.compile(r"^//\s*(?:Unordered output|Output):", re.I)


def go_tokens(text: str) -> list[str]:
    """Go tokens without comments. Comments that are code stay: compiler
    directives (``//go:build``, ``//go:embed``, ``// +build``, ``//export``),
    an Example's ``// Output:`` / ``// Unordered output:`` block (every line
    comment from that line to the next code token: go test compares it), and,
    in a cgo file (``import "C"``), every comment, since the C preamble is a
    comment."""
    toks = _GO_TOKEN.findall(text)
    if 'import "C"' in text:
        return toks
    out, in_output = [], False
    for t in toks:
        if not t.startswith(("//", "/*")):
            in_output = False
            out.append(t)
        elif _GO_OUTPUT.match(t):
            in_output = True
            out.append(t)
        elif (in_output and t.startswith("//")) or _GO_DIRECTIVE.match(t):
            out.append(t)
    return out


def _go_units(text: str) -> tuple[dict[str, str], str]:
    """({func name: tokens}, tokens of everything outside functions and imports)."""
    lines = text.split("\n")
    funcs: dict[str, str] = {}
    rest: list[str] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = _GO_FUNC.match(ln)
        if m:
            j = i
            if not ln.rstrip().endswith("}"):
                j = i + 1
                while j < len(lines) and not lines[j].startswith("}"):
                    j += 1
            name = m.group(1)
            if ln.startswith("func ("):  # method: key by receiver too
                name = ln.split(")")[0] + ")." + name
            funcs[name] = " ".join(go_tokens("\n".join(lines[i:j + 1])))
            i = j + 1
            continue
        if ln.startswith("import ("):
            while i < len(lines) and not lines[i].startswith(")"):
                i += 1
            i += 1
            continue
        if not ln.startswith(("import ", "package ")):
            rest.append(ln)
        i += 1
    return funcs, " ".join(go_tokens("\n".join(rest)))


def _is_go_test(name: str) -> bool:
    return name.startswith(("Test", "Example", "Fuzz", "Benchmark"))


def _go_changed(head_text: str, base_text: str | None) -> set[str]:
    head, head_rest = _go_units(head_text)
    every = {n for n in head if _is_go_test(n)}
    if base_text is None:
        return every
    base, base_rest = _go_units(base_text)
    helpers_h = {n: t for n, t in head.items() if not _is_go_test(n)}
    helpers_b = {n: t for n, t in base.items() if not _is_go_test(n)}
    if head_rest != base_rest or helpers_h != helpers_b:
        return every
    return {n for n in every if base.get(n) != head[n]}


# ---------------------------------------------------------------- shared

def _old_path(repo, base: str, head: str, path: str) -> str:
    out = git(["diff", "--name-status", "-M", "--no-color", base, head, "--", path], repo, check=False) or ""
    for line in out.splitlines():
        cols = line.split("\t")
        if cols and cols[0].startswith("R") and len(cols) == 3 and cols[2] == path:
            return cols[1]
    return path


def _text(repo, commit: str, path: str) -> str | None:
    raw = show_file(repo, commit, path)
    return None if raw is None else raw.decode("utf-8", "replace")


_WS_SYNTAX = (".yml", ".yaml", ".mk", ".mak")


def semantically_equal(repo, base: str, head: str, path: str) -> bool:
    """True when a file does the same on base and head.

    Python: same AST (docstrings included, comments and layout aside). Go: same
    tokens with comments dropped (directives and Example output kept). Any
    other file: ``git diff`` shows nothing once blank lines and trailing spaces
    are ignored (spaces inside a line count: ``"ab"`` -> ``"a b"`` is a
    change). YAML and Makefiles are never equal here: their whitespace can be
    syntax."""
    old = _old_path(repo, base, head, path)
    if not path.endswith((".py", ".go")):
        if old != path:
            return False
        name = PurePosixPath(path).name
        if name.endswith(_WS_SYNTAX) or name in ("Makefile", "GNUmakefile", "makefile"):
            return False
        out = git(["diff", "--no-color", "--no-ext-diff", "--ignore-blank-lines", "--ignore-space-at-eol",
                   base, head, "--", path], repo, check=False)
        exists = show_file(repo, base, path) is not None and show_file(repo, head, path) is not None
        return exists and not (out or "").strip()
    a, b = _text(repo, base, old), _text(repo, head, path)
    if a is None or b is None:
        return False
    try:
        if path.endswith(".py"):
            return _py_semantic(a) == _py_semantic(b)
        return go_tokens(a) == go_tokens(b)
    except (SyntaxError, ValueError, RecursionError):
        return False


def changed_map(repo, base: str, head: str, test_files: list[str]) -> dict[str, set[str]] | None:
    """Per runnable test file: the names of the test functions the diff changed."""
    out: dict[str, set[str]] = {}
    for path in test_files:
        name = PurePosixPath(path).name
        if not ((path.endswith(".py") and _RUNNABLE_PY.match(name)) or path.endswith("_test.go")):
            continue
        head_text = _text(repo, head, path)
        if head_text is None:
            continue
        base_text = _text(repo, base, _old_path(repo, base, head, path))
        try:
            out[path] = (_go_changed if path.endswith(".go") else _python_changed)(head_text, base_text)
        except (SyntaxError, ValueError, RecursionError):
            return None  # cannot tell: everything counts
    return out


def fixture_files(test_files: list[str]) -> list[str]:
    """Changed test-side files that are not themselves test files."""
    out = []
    for p in test_files:
        name = PurePosixPath(p).name
        if p.endswith(".py") and _RUNNABLE_PY.match(name):
            continue
        if p.endswith("_test.go"):
            continue
        out.append(p)
    return out


def _go_pkg_dir(path: str) -> str:
    parts = PurePosixPath(path).parts[:-1]
    if "testdata" in parts:
        parts = parts[: parts.index("testdata")]
    return "/".join(parts) or "."


@dataclass
class FixtureEffect:
    """What the changed fixtures reach."""
    effective: list[str] = field(default_factory=list)  # fixtures that count, with why
    ignored: list[str] = field(default_factory=list)
    all_tests: bool = False  # every test of the run
    py_all: bool = False  # Python runs: every test (a testdata file; Go uses go_dirs)
    go_dirs: set[str] = field(default_factory=set)  # Go: package dirs whose tests all count
    files: set[str] = field(default_factory=set)  # test files whose tests all count


def _referencing(repo, head: str, needle: str) -> list[str]:
    out = git(["grep", "-l", "-F", "-e", needle, head, "--"], repo, check=False) or ""
    return [ln.split(":", 1)[1] for ln in out.splitlines() if ":" in ln]


def _string_literals(text: str, path: str) -> list[str] | None:
    """The string literals of a Python or Go file (comments excluded); None for
    other files, whose whole text is searched."""
    if path.endswith(".py"):
        try:
            return [n.value for n in ast.walk(ast.parse(text))
                    if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        except (SyntaxError, ValueError, RecursionError):
            import io
            import tokenize
            try:
                return [ast.literal_eval(t.string) for t in tokenize.generate_tokens(io.StringIO(text).readline)
                        if t.type == tokenize.STRING and not t.string[:1].lower() == "f"]
            except (tokenize.TokenError, SyntaxError, ValueError, IndentationError):
                return [text]
    if path.endswith(".go"):
        return [t[1:-1] for t in _GO_TOKEN.findall(text) if t[:1] in ('"', "`")]
    return None


def _names_path(text: str, referrer: str, target: str) -> bool:
    """Does ``referrer`` point at ``target``? A string literal in it (not a
    comment) must hold the target's path relative to the referrer's directory
    or to the repository root (``data/x.json``), or every part of that relative
    path must be a string literal (``os.path.join(HERE, "data", "x.json")``).
    A bare file name is enough only for a file in the referrer's own
    directory. Non-code referrers are searched as plain text."""
    rel = posixpath.relpath(target, posixpath.dirname(referrer) or ".")
    lits = _string_literals(text, referrer)
    if lits is None:
        return rel in text or target in text
    if any(rel in s or target in s for s in lits):
        return True
    parts = [p for p in rel.split("/") if p not in (".", "")]
    if ".." in parts:
        return False
    found = set(lits)
    return all(p in found for p in parts)


def fixture_effects(repo, base: str, head: str, test_files: list[str], is_test_path) -> FixtureEffect:
    eff = FixtureEffect()
    for f in fixture_files(test_files):
        if f.endswith((".py", ".go")) and "testdata" not in PurePosixPath(f).parts:
            if semantically_equal(repo, base, head, f):
                eff.ignored.append(f"{f} (comments or whitespace only)")
                continue
            if f.endswith(".py"):
                eff.all_tests = True
            else:
                eff.go_dirs.add(_go_pkg_dir(f))
            eff.effective.append(f"{f} (code changed)")
            continue
        if "testdata" in PurePosixPath(f).parts:
            eff.py_all = True
            eff.go_dirs.add(_go_pkg_dir(f))
            eff.effective.append(f"{f} (in testdata)")
            continue
        name = PurePosixPath(f).name
        refs = [r for r in _referencing(repo, head, name)
                if r != f and is_test_path(r) and _names_path(_text(repo, head, r) or "", r, f)]
        if not refs:
            eff.ignored.append(f"{f} (no test file names it)")
            continue
        for r in refs:
            rn = PurePosixPath(r).name
            if (r.endswith(".py") and _RUNNABLE_PY.match(rn)) or r.endswith("_test.go"):
                eff.files.add(r)
            elif r.endswith(".go"):
                eff.go_dirs.add(_go_pkg_dir(r))
            else:
                eff.all_tests = True
        eff.effective.append(f"{f} (named in {', '.join(sorted(refs)[:3])})")
    return eff


def _py_module(path: str) -> str:
    return ".".join(PurePosixPath(path).with_suffix("").parts)


def make_predicate(cmap: dict[str, set[str]] | None, runner: str, effect: FixtureEffect | None = None,
                   go_module: str | None = None, repo=None, head: str | None = None):
    """Return is_changed(test_id) -> bool."""
    effect = effect or FixtureEffect()
    if cmap is None or runner not in ("pytest", "unittest", "go"):
        return lambda tid: True
    cmap = dict(cmap)
    for f in effect.files:  # test files a changed data file is named in
        text = _text(repo, head, f) if repo is not None and head else None
        if text is None:
            continue
        try:
            names = set(_go_units(text)[0]) if f.endswith(".go") else {n for n, _ in _py_units(text).tests.values()}
        except (SyntaxError, ValueError, RecursionError):
            return lambda tid: True
        cmap[f] = set(cmap.get(f, set())) | {n for n in names if f.endswith(".py") or _is_go_test(n)}
    if runner == "go":
        names = set().union(*cmap.values()) if cmap else set()
        go_files = [p for p in cmap if p.endswith(".go")]
        pkgs = set()
        for d in effect.go_dirs:
            pkgs.add("*" if not go_module else (go_module if d == "." else f"{go_module}/{d}"))

        def go_pred(tid: str) -> bool:
            if effect.all_tests or "(build)" in tid or (not go_files and not pkgs):
                return True
            pkg = tid.split("::")[0]
            if "*" in pkgs or pkg in pkgs:
                return True
            return tid.split("::")[-1].split("/")[0] in names
        return go_pred
    if effect.all_tests or effect.py_all:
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


# ---------------------------------------------------------------- assertions

_CMP_CALLS = {"assertEqual", "assertEquals", "assertIs", "assertAlmostEqual", "assertCountEqual",
              "assertListEqual", "assertDictEqual", "assertSetEqual", "assertTupleEqual",
              "assertSequenceEqual", "assertMultiLineEqual", "assertGreaterEqual", "assertLessEqual"}
_TRUTH_CALLS = {"assertTrue", "assertFalse", "assertIsNone", "assertIsNotNone", "assert_", "failUnless"}


def _vacuous(node) -> bool:
    """An assertion that cannot fail: a constant, or both sides the same."""
    if isinstance(node, ast.Assert):
        t = node.test
        if isinstance(t, ast.Constant):
            return True
        if isinstance(t, ast.Compare) and len(t.comparators) == 1 and _dump(t.left) == _dump(t.comparators[0]):
            return True
        return False
    if isinstance(node, ast.Call):
        f = node.func
        name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
        args = node.args
        if name in _CMP_CALLS and len(args) >= 2 and _dump(args[0]) == _dump(args[1]):
            return True
        if name in _TRUTH_CALLS and args and isinstance(args[0], ast.Constant):
            return True
    return False


def count_assertions(text: str, path: str) -> int | None:
    """Assertions in a test file that can fail: assert statements and
    assert*/raises/warns/fail calls (Python), t.Error*/t.Fatal*/t.Fail* and
    assert./require. calls (Go). ``assert True`` and ``x == x`` do not count."""
    if path.endswith(".py"):
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return None
        n = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                n += 0 if _vacuous(node) else 1
            elif isinstance(node, ast.Call):
                f = node.func
                name = f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
                if name.startswith("assert") or name in ("raises", "warns", "fail", "deprecated_call"):
                    n += 0 if _vacuous(node) else 1
        return n
    if path.endswith(".go"):
        return len(re.findall(r"\b\w+\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow)\(|\b(?:assert|require)\.\w+\(",
                              " ".join(go_tokens(text)).replace(" . ", ".").replace(" (", "(")))
    return None


def assertion_totals(repo, base: str, head: str, test_files: list[str]) -> tuple[int, int] | None:
    """(assertions on base, assertions on head) over the changed test files."""
    b = h = 0
    for path in test_files:
        for commit, acc in ((base, "b"), (head, "h")):
            text = _text(repo, commit, path)
            if text is None:
                continue
            n = count_assertions(text, path)
            if n is None:
                if path.endswith((".py", ".go")):
                    return None
                continue
            if acc == "b":
                b += n
            else:
                h += n
    return b, h


# ---------------------------------------------------------------- parametrize

def _call_name(node) -> str:
    f = node.func if isinstance(node, ast.Call) else None
    return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""


def _container(v) -> bool:
    """A value pytest certainly ids as ``<argname><index>``: a dict, list,
    tuple or set written out in the source. A str, number, bool or None gets
    its own value as id, a name or call could be either, so they do not count."""
    return isinstance(v, (ast.Dict, ast.List, ast.Tuple, ast.Set, ast.ListComp, ast.DictComp, ast.SetComp))


def _auto_id_names(names: list[str], rows) -> set[str]:
    """Of ``names``, those whose ids pytest builds as ``<name><index>`` for
    every row: no row sets ``id=``, the rows are written out in the source,
    and every value of the name is a container literal (see _container)."""
    if not isinstance(rows, (ast.List, ast.Tuple)):
        return set()  # values computed elsewhere: their ids are unknown
    ok = set(names)
    for row in rows.elts:
        if _call_name(row) == "param":
            if any(k.arg == "id" for k in row.keywords):
                return set()
            vals = list(row.args)
        elif len(names) == 1:
            vals = [row]
        elif isinstance(row, (ast.List, ast.Tuple)):
            vals = list(row.elts)
        else:
            return set()
        if len(names) == 1 and len(vals) != 1:
            return set()
        for n, v in zip(names, vals):
            if not _container(v):
                ok.discard(n)
    return ok


def _argnames_of(dec) -> set[str]:
    """The argument names of a ``parametrize`` decorator whose ids pytest
    generates as ``<name><index>`` (see _auto_id_names); none with ``ids=``."""
    if not isinstance(dec, ast.Call) or _call_name(dec) != "parametrize":
        return set()
    if any(k.arg == "ids" for k in dec.keywords):
        return set()
    arg = dec.args[0] if dec.args else next((k.value for k in dec.keywords if k.arg == "argnames"), None)
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        names = [n.strip() for n in arg.value.split(",") if n.strip()]
    elif isinstance(arg, (ast.List, ast.Tuple)):
        names = [e.value for e in arg.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    else:
        return set()
    rows = dec.args[1] if len(dec.args) > 1 else next((k.value for k in dec.keywords if k.arg == "argvalues"), None)
    return _auto_id_names(names, rows)


def _fixture_auto_id(node) -> bool:
    """A ``@pytest.fixture(params=[...])`` whose ids are ``<name><index>``."""
    for d in node.decorator_list:
        if isinstance(d, ast.Call) and _call_name(d) == "fixture":
            kw = {k.arg: k.value for k in d.keywords}
            if "params" in kw and "ids" not in kw:
                return bool(_auto_id_names([node.name], kw["params"]))
    return False


def argnames_lookup(repo, head: str):
    """Return argnames(func_key) -> the parametrize argument names (and names
    of parametrized fixtures in the same file) of a pytest test function,
    read from its file at ``head``. Empty when unknown."""
    cache: dict[str, ast.Module | None] = {}

    def module(path: str):
        if path not in cache:
            text = _text(repo, head, path)
            try:
                cache[path] = ast.parse(text) if text is not None else None
            except (SyntaxError, ValueError, RecursionError):
                cache[path] = None
        return cache[path]

    def lookup(func_key: str) -> set[str]:
        if "::" not in func_key:
            return set()
        prefix, name = func_key.rsplit("::", 1)
        parts = prefix.split(".")
        for i in range(len(parts), 0, -1):
            tree = module("/".join(parts[:i]) + ".py")
            if tree is None:
                continue
            names: set[str] = set()
            fixtures: set[str] = set()
            requested: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if _fixture_auto_id(node):
                        fixtures.add(node.name)
                    if node.name == name:
                        requested |= {a.arg for a in node.args.args + node.args.kwonlyargs}
                        for d in node.decorator_list:
                            names |= _argnames_of(d)
                elif isinstance(node, ast.ClassDef):
                    if any(isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name == name
                           for m in node.body):
                        for d in node.decorator_list:
                            names |= _argnames_of(d)
                elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "pytestmark"
                                                          for t in node.targets):
                    for v in (node.value.elts if isinstance(node.value, (ast.List, ast.Tuple)) else [node.value]):
                        names |= _argnames_of(v)
            # a parametrized fixture only when this test asks for it by name
            return names | (fixtures & requested)
        return set()
    return lookup
