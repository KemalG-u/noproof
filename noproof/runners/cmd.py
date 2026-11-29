"""Generic shell command adapter: exit code 0 means pass.

The command sees NOPROOF_TESTS (space separated changed test files). An exit
code cannot tell an assertion failure from a build error, so a red seen
through this runner is never stronger than WEAK.
"""

from __future__ import annotations

from noproof.runners import Context, RunResult, Runner, TestResult, run_process


class CmdRunner(Runner):
    name = "cmd"
    supports_regression = False
    knows_failure_kind = False

    def available(self, ctx: Context):
        if not ctx.cmd:
            return "runner 'cmd' needs --cmd or `cmd = ...` in .noproof.toml"
        return None

    def changed_targets(self, tests, ctx):
        return list(tests)

    def scope_targets(self, tests, sources, ctx):
        return []

    def run(self, tree, targets, ctx, label):
        code, out, dur, err = run_process([ctx.cmd], tree, ctx, {"NOPROOF_TESTS": " ".join(targets)}, shell=True)
        res = RunResult(command=[ctx.cmd], cwd=str(tree), exit_code=code, duration_s=dur, log_tail=out[-4000:])
        if err:
            res.env_error = err
            return res
        if code == 127:
            res.env_error = "command not found (exit 127)"
            return res
        res.tests = {"cmd": TestResult("passed") if code == 0 else TestResult("failed", "assert", out[-500:])}
        return res

    def describe(self, ctx):
        return {"name": self.name, "cmd": ctx.cmd}
