"""vitest and jest adapters (both write the jest JSON report format)."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from noproof.runners import Context, RunResult, Runner, parse_jest_json, run_process, which

JS_TEST = re.compile(r"\.(test|spec)\.(js|jsx|ts|tsx|mjs|cjs|mts|cts)$")


class _JsBase(Runner):
    bin = ""

    def available(self, ctx: Context):
        if not which("npx") and not (ctx.repo / "node_modules" / ".bin" / self.bin).exists():
            return "node/npx not found on PATH"
        if not (ctx.repo / "node_modules").is_dir():
            return "node_modules missing: install dependencies first (npm ci)"
        return None

    def changed_targets(self, tests, ctx):
        return sorted({t for t in tests if JS_TEST.search(t) or "__tests__/" in t})

    def scope_targets(self, tests, sources, ctx):
        dirs = sorted({str(PurePosixPath(t).parent) for t in [*tests, *sources]})
        return [d for d in dirs if d != "."] or []

    def _bin(self, tree: Path):
        local = tree / "node_modules" / ".bin" / self.bin
        return [str(local)] if local.exists() else ["npx", "--no-install", self.bin]

    def run(self, tree, targets, ctx, label):
        report = Path(ctx.scratch or tree) / f"{self.name}-{label}.json"
        if report.exists():
            report.unlink()
        cmd = [*self._bin(tree), *self.args(report), *targets]
        code, out, dur, err = run_process(cmd, tree, ctx, {"CI": "1"})
        res = RunResult(command=cmd, cwd=str(tree), exit_code=code, duration_s=dur, log_tail=out[-4000:])
        if err:
            res.env_error = err
            return res
        if not report.exists():
            res.env_error = f"{self.name} wrote no JSON report (exit {code})"
            return res
        res.tests = parse_jest_json(report, tree)
        return res


class VitestRunner(_JsBase):
    name = "vitest"
    bin = "vitest"

    def args(self, report):
        return ["run", "--reporter=json", f"--outputFile={report}"]


class JestRunner(_JsBase):
    name = "jest"
    bin = "jest"

    def args(self, report):
        return ["--ci", "--json", f"--outputFile={report}"]
