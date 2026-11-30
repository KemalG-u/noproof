"""`go test -json` adapter."""

from __future__ import annotations

import json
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
        cmd = ["go", "test", "-json", "-count=1", *targets]
        code, out, dur, err = run_process(cmd, tree, ctx)
        res = RunResult(command=cmd, cwd=str(tree), exit_code=code, duration_s=dur, log_tail=out[-4000:])
        if err:
            res.env_error = err
            return res
        res.tests = parse_go_json(out)
        if not res.tests and code not in (0, None):
            res.env_error = "go test failed before running any package"
        return res


def parse_go_json(out: str) -> dict[str, TestResult]:
    tests: dict[str, TestResult] = {}
    pkg_status: dict[str, str] = {}
    pkg_output: dict[str, list[str]] = {}
    build_failed: set[str] = set()
    test_output: dict[str, list[str]] = {}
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
        if action == "output" and not test:
            pkg_output.setdefault(pkg, []).append(ev.get("Output", ""))
        elif action == "output":
            test_output.setdefault(f"{pkg}::{test}", []).append(ev.get("Output", ""))
        if action in ("pass", "fail", "skip"):
            if test:
                tid = f"{pkg}::{test}"
                st = {"pass": "passed", "fail": "failed", "skip": "skipped"}[action]
                msg = "".join(test_output.get(tid, []))[-500:].strip() if st == "failed" else ""
                tests[tid] = TestResult(st, "assert" if st == "failed" else "", msg)
            else:
                pkg_status[pkg] = action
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
