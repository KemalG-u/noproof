"""`go test -json` adapter."""

from __future__ import annotations

import json
import re
from pathlib import PurePosixPath

from noproof.runners import Context, RunResult, Runner, TestResult, run_process, which


def _pkg_dirs(paths):
    dirs = set()
    for p in paths:
        if p.endswith(".go"):
            d = str(PurePosixPath(p).parent)
            dirs.add("." if d == "." else f"./{d}")
    return sorted(dirs)


class GoRunner(Runner):
    name = "go"

    def available(self, ctx: Context):
        if not which("go"):
            return "go toolchain not found on PATH"
        if not (ctx.repo / "go.mod").exists():
            return "go.mod not found at repository root (nested modules are not supported in v0.1)"
        return None

    def changed_targets(self, tests, ctx):
        return _pkg_dirs([t for t in tests if t.endswith("_test.go")])

    def scope_targets(self, tests, sources, ctx):
        return _pkg_dirs([*tests, *sources])

    def run(self, tree, targets, ctx, label):
        # Go's own per-binary timeout stays below noproof's budget, so a hang
        # shows up as a "test timed out" panic on one test instead of a killed run.
        timeout = f"-timeout={max(30, ctx.timeout - 60)}s"
        cmd = ["go", "test", "-json", "-count=1", timeout, *targets]
        code, out, dur, err = run_process(cmd, tree, ctx)
        res = RunResult(command=cmd, cwd=str(tree), exit_code=code, duration_s=dur, log_tail=out[-4000:])
        if err:
            res.env_error = err
            return res
        res.tests = parse_go_json(out)
        if not res.tests and code not in (0, None):
            res.env_error = "go test failed before running any package"
            return res
        # A panic aborts the rest of its package: the tests after it never run.
        # Re-run the same targets without the panicking tests and add what was
        # missing, so a test broken by the change cannot hide behind a panic.
        skipped: set[str] = set()
        for _ in range(3):
            panicked = {t.split("::", 1)[1].split("/")[0] for t, r in res.tests.items() if r.kind == "panic"}
            new = panicked - skipped
            if not new:
                break
            skipped |= new
            pattern = "^(" + "|".join(sorted(skipped)) + ")$"
            code2, out2, dur2, err2 = run_process([*cmd[:5], f"-skip={pattern}", *targets], tree, ctx)
            res.duration_s += dur2
            if err2:
                break
            more = parse_go_json(out2)
            added = {t: r for t, r in more.items() if t not in res.tests and "(build)" not in t}
            if not added:
                break
            res.tests.update(added)
            res.command = [*cmd, f"(+ re-run with -skip={pattern} after a panic)"]
        return res


_GO_FAIL_LINE = re.compile(r"^\s+\w+_test\.go:\d+:")


def _fail_head(lines: list[str]) -> str:
    """The first panic line, else the first ``x_test.go:N:`` line joined with
    the message line under it (t.Errorf("\\nwant ...") puts the message there)."""
    head = next((ln.strip() for ln in lines if ln.startswith("panic:")), None)
    if head is not None:
        return head
    for i, ln in enumerate(lines):
        if _GO_FAIL_LINE.match(ln):
            indent = len(ln) - len(ln.lstrip())
            for nxt in lines[i + 1:]:
                if not nxt.strip():
                    continue
                if len(nxt) - len(nxt.lstrip()) > indent and not nxt.lstrip().startswith(("--- ", "=== ")):
                    return ln.strip() + " " + nxt.strip()
                break
            return ln.strip()
    return ""


def parse_go_json(out: str) -> dict[str, TestResult]:
    tests: dict[str, TestResult] = {}
    pkg_status: dict[str, str] = {}
    pkg_output: dict[str, list[str]] = {}
    build_failed: set[str] = set()
    test_output: dict[str, list[str]] = {}
    started: dict[str, str] = {}  # test id -> package, for tests that never finished
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        action = ev.get("Action")
        pkg = ev.get("Package") or ev.get("ImportPath") or "?"
        test = ev.get("Test")
        if action == "build-fail":
            build_failed.add(pkg.split(" ")[0])
            continue
        if action == "run" and test:
            started[f"{pkg}::{test}"] = pkg
        if action == "output" and not test:
            pkg_output.setdefault(pkg, []).append(ev.get("Output", ""))
        elif action == "output":
            test_output.setdefault(f"{pkg}::{test}", []).append(ev.get("Output", ""))
        if action in ("pass", "fail", "skip"):
            if test:
                tid = f"{pkg}::{test}"
                st = {"pass": "passed", "fail": "failed", "skip": "skipped"}[action]
                kind, msg = "", ""
                if st == "failed":
                    lines = test_output.get(tid, [])
                    text = "".join(lines)
                    head = _fail_head(lines)
                    kind = "assert"
                    if head.startswith("panic: test timed out"):
                        kind = "timeout"
                    elif head.startswith("panic:"):
                        kind = "panic"
                    msg = (head + "\n" + text[-500:].strip()).strip() if head else text[-500:].strip()
                tests[tid] = TestResult(st, kind, msg)
            else:
                pkg_status[pkg] = action
    # A test that started but never reported pass/fail/skip was cut off: on
    # -timeout, test2json only reports the package as failed. It counts as a
    # failure of that test, a hang (kind "timeout") when the binary said so.
    for tid, pkg in started.items():
        if tid in tests or pkg_status.get(pkg) == "pass":
            continue
        text = "".join(pkg_output.get(pkg, [])) + "".join(test_output.get(tid, []))
        if "panic: test timed out" in text:
            kind, head = "timeout", "panic: test timed out"
        elif "panic:" in text:
            kind = "panic"
            head = next((ln.strip() for ln in text.splitlines() if ln.startswith("panic:")), "panic:")
        else:
            kind, head = "error", "test did not finish"
        tests[tid] = TestResult("failed", kind, (head + "\n" + text[-500:].strip()).strip())
    for pkg, st in pkg_status.items():
        text = "".join(pkg_output.get(pkg, []))
        has_tests = any(t.startswith(pkg + "::") for t in tests)
        if st == "fail" and not has_tests:
            kind = "compile" if ("[build failed]" in text or "[setup failed]" in text or pkg in build_failed) else "error"
            tests[f"{pkg}::(build)"] = TestResult("error", kind, text.strip()[:500])
    for pkg in build_failed:
        if f"{pkg}::(build)" not in tests and not any(t.startswith(pkg + "::") for t in tests):
            tests[f"{pkg}::(build)"] = TestResult("error", "compile", "build failed")
    return tests
