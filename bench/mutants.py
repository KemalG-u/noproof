"""Synthetic bad PRs made from a PROVEN bug fix.

For a fix commit H with parent B, build four commits on top of B and check
that `noproof prove --base B --head <mutant>` does not pass the gate:

  drop-test     B + H's non-test changes only     (fix without its test)
  drop-fix      B + H's test changes only         (test without its fix)
  empty-assert  H with every assertion in the changed test code neutralised
                (Python: `assert True`, assert*-calls removed, raises-blocks
                swallowed; Go: t.Error/t.Fatal/assert./require. calls wrapped
                in `if false { ... }`)
  add-skip      H with a skip marker on the first proving test

These are synthetic and say so in every table. A mutant that cannot be built
(nothing to neutralise, test function not found) is N/A, not "blocked".
The mutant commits are unreferenced objects in the clone; nothing is pushed.
"""

from __future__ import annotations

import ast
import re
import shutil
import subprocess
import tempfile
from pathlib import Path, PurePosixPath

from noproof.diffclass import changed_files

KINDS = ("drop-test", "drop-fix", "empty-assert", "add-skip")
PASSING = ("PROVEN", "EXEMPT")
IDENT = ["-c", "user.name=noproof-bench", "-c", "user.email=bench@noproof.invalid", "-c", "commit.gpgsign=false"]


def git(cwd, *args, input=None, check=True):
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, input=input,
                       stdin=None if input is not None else subprocess.DEVNULL)
    if check and p.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {p.stderr.decode(errors='replace')[-400:]}")
    return p.stdout.decode("utf-8", "replace")


def added_lines(clone, base, head, path) -> set[int]:
    out = git(clone, "diff", "-U0", "--no-color", base, head, "--", path)
    lines: set[int] = set()
    for m in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", out, re.M):
        start, count = int(m.group(1)), int(m.group(2) or 1)
        lines.update(range(start, start + count))
    return lines


# ---------------------------------------------------------------- python
RAISES = {"raises", "assertRaises", "assertRaisesRegex", "assertRaisesRegexp", "warns", "assertWarns",
          "assertWarnsRegex", "deprecated_call"}


def _call_name(node) -> str:
    if isinstance(node, ast.Call):
        f = node.func
        return f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else ""
    return ""


class _Empty(ast.NodeTransformer):
    changed = 0

    def visit_Assert(self, node):
        self.changed += 1
        return ast.copy_location(ast.Assert(test=ast.Constant(True), msg=None), node)

    def visit_Expr(self, node):
        name = _call_name(node.value)
        if name.startswith("assert") or name in RAISES or name == "fail":
            self.changed += 1
            return ast.copy_location(ast.Pass(), node)
        return self.generic_visit(node)

    def _with(self, node):
        if not any(_call_name(i.context_expr) in RAISES for i in node.items):
            return self.generic_visit(node)
        self.changed += 1
        body = [self.visit(s) for s in node.body]
        pre = [ast.Assign(targets=[i.optional_vars], value=ast.Constant(None))
               for i in node.items if i.optional_vars is not None]
        handler = ast.ExceptHandler(type=ast.Name("BaseException", ast.Load()), name=None, body=[ast.Pass()])
        out = pre + [ast.Try(body=body or [ast.Pass()], handlers=[handler], orelse=[], finalbody=[])]
        for n in out:
            ast.copy_location(n, node)
            ast.fix_missing_locations(n)
        return out

    visit_With = _with
    visit_AsyncWith = _with


def empty_python(text: str, added: set[int]) -> tuple[str, int]:
    """Neutralise the assertions in every test function the diff touched.

    Only those functions are rewritten (spliced back at their own lines and
    indentation); the rest of the file stays byte-identical, so the mutant's
    diff touches the same test functions as the real one.
    """
    tree = ast.parse(text)
    t = _Empty()
    spans: list[tuple[int, int, ast.AST]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # decorators count: a new parametrize row is a change to that test
            start = min([d.lineno for d in node.decorator_list] + [node.lineno])
            end = node.end_lineno or node.lineno
            if any(s <= start and end <= e for s, e, _ in spans):
                continue  # nested in a function already rewritten
            if added & set(range(start, end + 1)):
                before = t.changed
                node.body = [x for s in node.body for x in (lambda r: r if isinstance(r, list) else [r])(t.visit(s))]
                if t.changed > before:
                    spans.append((start, end, node))
    if not t.changed:
        return text, 0
    lines = text.split("\n")
    for start, end, node in sorted(spans, key=lambda x: x[0], reverse=True):
        indent = " " * node.col_offset
        new = [indent + ln if ln else ln for ln in ast.unparse(ast.fix_missing_locations(node)).split("\n")]
        lines[start - 1:end] = new
    return "\n".join(lines), t.changed


# ---------------------------------------------------------------- go
GO_ASSERT = re.compile(r"^(\s*)((?:t|tb|tt|b)\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow)\(|(?:assert|require)\.\w+\()")


def _paren_end(lines: list[str], i: int, col: int) -> int:
    depth, quote = 0, None
    for j in range(i, len(lines)):
        s = lines[j]
        k = col if j == i else 0
        while k < len(s):
            ch = s[k]
            if quote:
                if ch == "\\" and quote == '"':
                    k += 1
                elif ch == quote:
                    quote = None
            elif ch in "\"`'":
                quote = ch
            elif ch == "/" and s[k:k + 2] == "//":
                break
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return j
            k += 1
    return -1


def empty_go(text: str, added: set[int]) -> tuple[str, int]:
    lines = text.split("\n")
    n = 0
    i = 0
    while i < len(lines):
        m = GO_ASSERT.match(lines[i])
        if m and (i + 1) in added:
            end = _paren_end(lines, i, len(m.group(1)))
            if end >= 0:
                lines[i] = m.group(1) + "if false { " + lines[i][len(m.group(1)):]
                lines[end] = lines[end] + " }"
                n += 1
                i = end
        i += 1
    return "\n".join(lines), n


# ---------------------------------------------------------------- skip
def _test_name(tid: str) -> str:
    name = tid.split("::")[-1] if "::" in tid else tid.split(".")[-1]
    return name.split("[")[0].split("/")[0]


def add_skip(tree: Path, test_files: list[str], proving: list[str]) -> str | None:
    for tid in proving:
        name = _test_name(tid)
        for rel in test_files:
            p = tree / rel
            if not p.exists():
                continue
            text = p.read_text(encoding="utf-8")
            lines = text.split("\n")
            if rel.endswith(".go"):
                rx = re.compile(rf"^func {re.escape(name)}\((\w+) \*testing\.T\)\s*{{")
                for i, ln in enumerate(lines):
                    m = rx.match(ln)
                    if m:
                        lines.insert(i + 1, f'\t{m.group(1)}.Skip("noproof mutant")')
                        p.write_text("\n".join(lines), encoding="utf-8")
                        return f"{rel}:{name}"
            elif rel.endswith(".py"):
                rx = re.compile(rf"^(\s*)(async\s+)?def {re.escape(name)}\s*\(")
                for i, ln in enumerate(lines):
                    m = rx.match(ln)
                    if m:
                        lines.insert(i, f'{m.group(1)}@pytest.mark.skip(reason="noproof mutant")')
                        if not re.search(r"^(import pytest|from pytest )", text, re.M):
                            at = max([k + 1 for k, x in enumerate(lines) if x.startswith("from __future__")] or [0])
                            lines.insert(at, "import pytest")
                        p.write_text("\n".join(lines), encoding="utf-8")
                        return f"{rel}:{name}"
    return None


# ---------------------------------------------------------------- build
def build(kind: str, clone: Path, base: str, head: str, receipt: dict) -> tuple[str | None, str]:
    files = changed_files(clone, base, head)
    tests = [f for f in files if f.kind == "test"]
    others = [f for f in files if f.kind != "test"]
    start = base if kind in ("drop-test", "drop-fix") else head
    tmp = Path(tempfile.mkdtemp(prefix="noproof-mutant-"))
    wt = tmp / "wt"
    git(clone, "worktree", "add", "-q", "--detach", "--force", str(wt), start)
    try:
        if kind in ("drop-test", "drop-fix"):
            keep = others if kind == "drop-test" else tests
            paths = sorted({p for f in keep for p in (f.path, f.old_path) if p})
            if not paths:
                return None, "nothing to keep"
            patch = subprocess.run(["git", "diff", "--binary", "-M", base, head, "--", *paths], cwd=clone,
                                   capture_output=True, stdin=subprocess.DEVNULL).stdout
            git(wt, "apply", "--index", "--whitespace=nowarn", input=patch)
            note = f"kept {len(paths)} file(s)"
        elif kind == "empty-assert":
            total = 0
            for f in tests:
                if f.status not in "AMR" or not (f.path.endswith(".py") or f.path.endswith(".go")):
                    continue
                p = wt / f.path
                added = added_lines(clone, base, head, f.path)
                text = p.read_text(encoding="utf-8")
                try:
                    new, n = (empty_go if f.path.endswith(".go") else empty_python)(text, added)
                except SyntaxError:
                    continue
                if n:
                    p.write_text(new, encoding="utf-8")
                    total += n
            if not total:
                return None, "no assertion found in the added test code"
            note = f"neutralised {total} assertion(s)"
        elif kind == "add-skip":
            where = add_skip(wt, [f.path for f in tests if f.status in "AMR"], receipt.get("proving_tests", []))
            if not where:
                return None, "proving test function not found"
            note = f"skip added to {where}"
        else:
            raise ValueError(kind)
        git(wt, "add", "-A")
        git(wt, *IDENT, "commit", "-q", "--allow-empty", "-m", f"noproof mutant {kind} of {head[:12]}")
        return git(wt, "rev-parse", "HEAD").strip(), note
    finally:
        git(clone, "worktree", "remove", "--force", str(wt), check=False)
        git(clone, "worktree", "prune", check=False)
        shutil.rmtree(tmp, ignore_errors=True)  # our own temp dir


def run_all(clone: Path, case: dict, receipt: dict, prove_fn, outdir: Path, kinds=KINDS) -> list[dict]:
    rows = []
    for kind in kinds:
        try:
            sha, note = build(kind, clone, case["parent"], case["sha"], receipt)
        except Exception as e:  # report, never hide
            sha, note = None, f"mutant could not be built: {e}"[:300]
        if not sha:
            rows.append({"kind": kind, "verdict": "N/A", "note": note})
            continue
        r = prove_fn(case["parent"], sha, outdir / f"{case['sha'][:12]}-{kind}.json")
        rows.append({"kind": kind, "sha": sha, "verdict": r["verdict"], "blocked": r["verdict"] not in PASSING,
                     "reasons": r.get("reasons", [])[:2], "note": note})
    return rows
