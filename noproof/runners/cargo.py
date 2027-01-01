"""`cargo test` adapter (integration tests under tests/ only in v0.1)."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from noproof.runners import Context, RunResult, Runner, TestResult, run_process, which

RUNNING = re.compile(r"^\s*Running (?:unittests )?(\S+)")
# libtest puts " - should panic" after the name. It stays in the id: a test that gains or loses
# #[should_panic] now expects the opposite, so it must not pass for the same test.
TEST_LINE = re.compile(r"^test (\S+(?: - should panic)?) \.\.\. (ok|FAILED|ignored)")


class CargoRunner(Runner):
    name = "cargo"

    def available(self, ctx: Context):
        if not which("cargo"):
            return "cargo not found on PATH"
        if not (ctx.repo / "Cargo.toml").exists():
            return "Cargo.toml not found at repository root"
        return None

    def changed_targets(self, tests, ctx):
        args = []
        for t in tests:
            p = PurePosixPath(t)
            if p.suffix == ".rs" and len(p.parts) == 2 and p.parts[0] == "tests":
                args += ["--test", p.stem]
        return args

    def scope_targets(self, tests, sources, ctx):
        return []  # whole workspace

    def run(self, tree, targets, ctx, label):
        cmd = ["cargo", "test", "--no-fail-fast", *targets, "--", "--test-threads=4"]
        env = {}
        if ctx.scratch:
            # One target dir per tree: cargo decides freshness by mtime, so a
            # shared dir lets an older tree silently reuse a newer tree's binary.
            env["CARGO_TARGET_DIR"] = str(ctx.scratch / f"cargo-target-{Path(tree).parent.name}")
        code, out, dur, err = run_process(cmd, tree, ctx, env)
        res = RunResult(command=cmd, cwd=str(tree), exit_code=code, duration_s=dur, log_tail=out[-4000:])
        if err:
            res.env_error = err
            return res
        res.tests = parse_cargo(out)
        if code not in (0, None) and "could not compile" in out:
            res.tests["(build)"] = TestResult("error", "compile", out[-500:])
        elif not res.tests and code not in (0, None):
            res.env_error = f"cargo test exited {code} without running tests"
        return res


def parse_cargo(out: str) -> dict[str, TestResult]:
    tests: dict[str, TestResult] = {}
    target = "?"
    for line in out.splitlines():
        m = RUNNING.match(line)
        if m:
            target = PurePosixPath(m.group(1)).as_posix()
            continue
        m = TEST_LINE.match(line)
        if m:
            st = {"ok": "passed", "FAILED": "failed", "ignored": "skipped"}[m.group(2)]
            tests[f"{target}::{m.group(1)}"] = TestResult(st, "assert" if st == "failed" else "")
    return tests
