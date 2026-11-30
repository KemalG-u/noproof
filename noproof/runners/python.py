"""pytest and unittest adapters."""

from __future__ import annotations

import json
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath

from noproof.runners import Context, RunResult, Runner, TestResult, kind_from_message, run_process, IMPORT_EXC

RUNNABLE_PY = re.compile(r"^(test_.*|.*_test)\.py$")


def resolve_python(repo: Path, explicit: str | None) -> str | None:
    if explicit:
        p = Path(explicit)
        if not p.is_absolute() and (repo / p).exists():
            return str(repo / p)
        if p.is_absolute():
            return str(p)
        from shutil import which

        return which(explicit) or str(p)
    for cand in (".venv/bin/python", "venv/bin/python", ".venv/Scripts/python.exe", "venv/Scripts/python.exe"):
        if (repo / cand).exists():
            return str(repo / cand)
    venv = os.environ.get("VIRTUAL_ENV")
    if venv and Path(venv, "bin", "python").exists():
        return str(Path(venv, "bin", "python"))
    from shutil import which

    return which("python3") or which("python")


def python_has_pytest(python: str) -> bool:
    try:
        return subprocess.run([python, "-c", "import pytest"], capture_output=True, stdin=subprocess.DEVNULL,
                              timeout=60).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _pythonpath(tree: Path) -> dict:
    parts = []
    if (tree / "src").is_dir():
        parts.append(str(tree / "src"))
    parts.append(str(tree))
    old = os.environ.get("PYTHONPATH")
    if old:
        parts.append(old)
    return {"PYTHONPATH": os.pathsep.join(parts)}


class _PythonBase(Runner):
    def __init__(self):
        self.python: str | None = None

    def available(self, ctx: Context) -> str | None:
        self.python = resolve_python(ctx.repo, ctx.python)
        if not self.python or not Path(self.python).exists():
            return f"python interpreter not found: {ctx.python or self.python or 'python3'}"
        return None

    def changed_targets(self, tests, ctx):
        return sorted({t for t in tests if t.endswith(".py") and RUNNABLE_PY.match(PurePosixPath(t).name)})

    def scope_targets(self, tests, sources, ctx):
        # Every test directory the change touched, run in full.
        roots = set()
        for t in tests:
            parts = PurePosixPath(t).parts
            roots.add(parts[0] if len(parts) > 1 else t)
        return sorted(roots)

    def describe(self, ctx):
        return {"name": self.name, "python": self.python}


class PytestRunner(_PythonBase):
    name = "pytest"

    def available(self, ctx):
        err = super().available(ctx)
        if err:
            return err
        if not python_has_pytest(self.python):
            return f"pytest is not importable by {self.python}"
        return None

    def run(self, tree, targets, ctx, label):
        report = Path(ctx.scratch or tree) / f"junit-{label}.xml"
        if report.exists():
            report.unlink()
        # Keep pytest's cache (plugins such as pytest-xprocess need config.cache)
        # but out of the worktree, one per run.
        cache = Path(ctx.scratch or tree) / f"pytest-cache-{label}"
        cmd = [
            self.python, "-m", "pytest", "-q", "-o", f"cache_dir={cache}",
            "--continue-on-collection-errors", f"--junitxml={report}", "-o", "junit_family=xunit1",
            *targets,
        ]
        code, out, dur, err = run_process(cmd, tree, ctx, _pythonpath(tree))
        res = RunResult(command=cmd, cwd=str(tree), exit_code=code, duration_s=dur, log_tail=out[-4000:])
        if err:
            res.env_error = err
            return res
        if code in (3, 4):
            res.env_error = f"pytest exited {code} (internal or usage error)"
            return res
        if not report.exists():
            res.env_error = "pytest wrote no junit report"
            return res
        try:
            res.tests = parse_junit(report)
        except ET.ParseError as e:
            res.env_error = f"unreadable junit report: {e}"
        return res


def parse_junit(path: Path) -> dict[str, TestResult]:
    tests: dict[str, TestResult] = {}
    root = ET.parse(path).getroot()
    for case in root.iter("testcase"):
        cls = case.get("classname") or ""
        name = case.get("name") or "?"
        tid = f"{cls}::{name}" if cls else f"{name}::(collect)"
        status, kind, msg = "passed", "", ""
        for child in case:
            tag = child.tag
            text = (child.get("message") or "") + "\n" + (child.text or "")
            if tag == "failure":
                status, kind, msg = "failed", kind_from_message(text), text.strip()[:500]
            elif tag == "error":
                if not cls or "collection failure" in (child.get("message") or ""):
                    k = "collect" if kind_from_message(text, "collect") == "collect" else "import"
                    status, kind, msg = "error", k, text.strip()[:500]
                elif status != "failed":
                    status, kind, msg = "error", kind_from_message(text, "error"), text.strip()[:500]
            elif tag == "skipped" and status == "passed":
                status = "skipped"
        prev = tests.get(tid)
        if prev and prev.status in ("failed", "error"):
            continue  # keep the first failure (setup/teardown can repeat ids)
        tests[tid] = TestResult(status, kind, msg)
    return tests


UNITTEST_HELPER = r'''
import json, os, sys, traceback, unittest
out, root, *targets = sys.argv[1:]
IMPORT_EXC = %r
results = {}
def tid(test):
    cls = type(test).__name__
    if cls == "_FailedTest":
        return test._testMethodName + "::(collect)"
    return test.id()
def kind(err, default):
    name = err[0].__name__ if err and err[0] else ""
    if name in IMPORT_EXC:
        return "import"
    return default
def msg(err):
    return "".join(traceback.format_exception_only(err[0], err[1])).strip()[:500]
class R(unittest.TestResult):
    def addSuccess(self, t):
        results.setdefault(tid(t), {"status": "passed"})
    def addFailure(self, t, err):
        results[tid(t)] = {"status": "failed", "kind": kind(err, "assert"), "message": msg(err)}
    def addError(self, t, err):
        k = "collect" if type(t).__name__ == "_FailedTest" else "error"
        results[tid(t)] = {"status": "error", "kind": kind(err, k), "message": msg(err)}
    def addSkip(self, t, reason):
        results[tid(t)] = {"status": "skipped"}
    def addExpectedFailure(self, t, err):
        results[tid(t)] = {"status": "passed"}
    def addUnexpectedSuccess(self, t):
        results[tid(t)] = {"status": "failed", "kind": "assert", "message": "unexpected success"}
    def addSubTest(self, t, sub, err):
        if err is not None:
            ex = err[0].__name__ if err[0] else ""
            st = "failed" if issubclass(err[0], AssertionError) else "error"
            results[tid(t)] = {"status": st, "kind": kind(err, "assert" if st == "failed" else "error"), "message": msg(err)}
loader = unittest.TestLoader()
suite = unittest.TestSuite()
for t in targets:
    full = os.path.join(root, t)
    if os.path.isdir(full):
        start, pattern = full, "test*.py"
    else:
        start, pattern = os.path.dirname(full) or root, os.path.basename(full)
    top = root if os.path.exists(os.path.join(start, "__init__.py")) else start
    if top not in sys.path:
        sys.path.insert(0, top)
    try:
        suite.addTests(loader.discover(start, pattern=pattern, top_level_dir=top))
    except Exception as e:
        results[t + "::(collect)"] = {"status": "error", "kind": "collect", "message": repr(e)[:500]}
for e in getattr(loader, "errors", []):
    pass  # also surfaced as _FailedTest entries
suite.run(R())
with open(out, "w", encoding="utf-8") as fh:
    json.dump(results, fh)
'''


class UnittestRunner(_PythonBase):
    name = "unittest"

    def run(self, tree, targets, ctx, label):
        scratch = Path(ctx.scratch or tree)
        helper = scratch / "noproof_unittest_helper.py"
        if not helper.exists():
            helper.write_text(UNITTEST_HELPER % (IMPORT_EXC,), encoding="utf-8")
        report = scratch / f"unittest-{label}.json"
        if report.exists():
            report.unlink()
        cmd = [self.python, str(helper), str(report), str(tree), *targets]
        code, out, dur, err = run_process(cmd, tree, ctx, _pythonpath(tree))
        res = RunResult(command=[self.python, "-m", "unittest", *targets], cwd=str(tree), exit_code=code,
                        duration_s=dur, log_tail=out[-4000:])
        if err:
            res.env_error = err
            return res
        if not report.exists():
            res.env_error = f"unittest helper crashed (exit {code})"
            return res
        data = json.loads(report.read_text(encoding="utf-8"))
        res.tests = {k: TestResult(v["status"], v.get("kind", ""), v.get("message", "")) for k, v in data.items()}
        return res
