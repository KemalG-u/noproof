"""Test runner adapters.

Each adapter turns "run these tests in this tree" into a ``RunResult`` keyed
by a stable test id, so the same test can be compared across trees.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

# Failure kinds. REAL kinds count as a genuine red; WEAK kinds mean the test
# never reached an assertion (it could not import, collect or compile).
REAL_KINDS = {"assert", "error", "panic"}
WEAK_KINDS = {"import", "collect", "compile"}
IMPORT_EXC = ("ImportError", "ModuleNotFoundError", "SyntaxError", "NameError", "IndentationError")


@dataclass
class TestResult:
    status: str  # passed, failed, error, skipped
    kind: str = ""  # for failed/error: assert, error, panic, import, collect, compile, timeout
    message: str = ""


@dataclass
class RunResult:
    command: list[str]
    cwd: str
    exit_code: int | None = None
    duration_s: float = 0.0
    tests: dict[str, TestResult] = field(default_factory=dict)
    env_error: str | None = None
    log_tail: str = ""

    def ids(self, *statuses: str) -> list[str]:
        return sorted(t for t, r in self.tests.items() if r.status in statuses)

    def counts(self) -> dict[str, int]:
        c: dict[str, int] = {}
        for r in self.tests.values():
            c[r.status] = c.get(r.status, 0) + 1
        return c

    def summary(self, detail_ids: list[str] | None = None) -> dict:
        out = {
            "command": " ".join(self.command),
            "tree": "/".join(Path(self.cwd).parts[-2:]),
            "exit_code": self.exit_code,
            "duration_s": round(self.duration_s, 2),
            "counts": self.counts(),
        }
        if self.env_error:
            out["env_error"] = self.env_error
            out["log_tail"] = self.log_tail[-2000:]
        if detail_ids is not None:
            out["tests"] = {
                t: {k: v for k, v in vars(self.tests[t]).items() if v}
                for t in detail_ids
                if t in self.tests
            }
        return out


def kind_from_message(msg: str, default: str = "assert") -> str:
    head = (msg or "").strip()
    for exc in IMPORT_EXC:
        if head.startswith(exc) or f"\nE   {exc}" in head or f"E   {exc}:" in head[:400]:
            return "import"
    return default


@dataclass
class Context:
    repo: Path
    python: str | None = None
    cmd: str | None = None
    timeout: int = 900
    scratch: Path | None = None
    env: dict = field(default_factory=dict)


class Runner:
    name = "base"
    supports_regression = True
    # True when a failure kind can be told apart (assertion vs. build error).
    knows_failure_kind = True

    def available(self, ctx: Context) -> str | None:
        return None

    def changed_targets(self, tests: list[str], ctx: Context) -> list[str]:
        raise NotImplementedError

    def scope_targets(self, tests: list[str], sources: list[str], ctx: Context) -> list[str]:
        raise NotImplementedError

    def run(self, tree: Path, targets: list[str], ctx: Context, label: str) -> RunResult:
        raise NotImplementedError

    def describe(self, ctx: Context) -> dict:
        return {"name": self.name}


_SUBREAPER: bool | None = None


def _become_subreaper() -> bool:
    """On Linux, adopt orphaned descendants (PR_SET_CHILD_SUBREAPER), so a
    process that a test detaches with setsid/double fork stays our descendant
    and can be found by parent id."""
    global _SUBREAPER
    if _SUBREAPER is None:
        _SUBREAPER = False
        if os.uname().sysname == "Linux" if hasattr(os, "uname") else False:
            try:
                import ctypes
                libc = ctypes.CDLL(None, use_errno=True)
                _SUBREAPER = libc.prctl(36, 1, 0, 0, 0) == 0  # PR_SET_CHILD_SUBREAPER
            except (OSError, AttributeError):
                _SUBREAPER = False
    return _SUBREAPER


def _children() -> dict[int, list[int]]:
    kids: dict[int, list[int]] = {}
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            stat = (d / "stat").read_text()
        except OSError:
            continue
        ppid = int(stat.rsplit(")", 1)[1].split()[1])
        kids.setdefault(ppid, []).append(int(d.name))
    return kids


def _descendants(root: int) -> list[int]:
    kids, out, todo = _children(), [], [root]
    while todo:
        for c in kids.get(todo.pop(), []):
            out.append(c)
            todo.append(c)
    return out


def _kill_new_descendants(before: set[int]) -> None:
    """Kill every descendant of this process that did not exist before the run
    (repeat: a dying process can still fork), then collect the zombies."""
    me = os.getpid()
    for _ in range(5):
        new = [p for p in _descendants(me) if p not in before]
        if not new:
            return
        for p in new:
            try:
                os.kill(p, signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                pass
        for p in new:
            try:
                os.waitpid(p, os.WNOHANG)
            except (ChildProcessError, OSError):
                pass
        time.sleep(0.05)


def _reap(marker: str, pgid: int | None) -> None:
    """Kill what a test run left behind: its process group, then (Linux) every
    process that still carries this run's marker in its environment. The
    descendant walk in run_process is the main net; this is the second one."""
    if pgid is not None and hasattr(os, "killpg"):
        try:
            os.killpg(pgid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError, OSError):
            pass
    proc = Path("/proc")
    if not proc.is_dir():
        return
    needle = f"NOPROOF_RUN={marker}".encode()
    me = os.getpid()
    for d in proc.iterdir():
        if not d.name.isdigit() or int(d.name) == me:
            continue
        try:
            env = (d / "environ").read_bytes()
        except OSError:
            continue
        if needle in env.split(b"\0"):
            try:
                os.kill(int(d.name), signal.SIGKILL)
            except (ProcessLookupError, PermissionError, OSError):
                pass


def run_process(cmd: list[str], cwd: Path, ctx: Context, env_extra: dict | None = None, shell: bool = False):
    """Run one test command and clean up after it.

    The command gets a temp dir of its own (TMPDIR/TEMP/TMP) under the
    worktree root, so one run cannot see files an earlier run left in a temp
    dir found through TMPDIR (a hard-coded ``/tmp`` path is not isolated). It
    runs in a new session. When it ends or times out, its process group is
    killed and, on Linux, where noproof is a child subreaper, every process
    that descends from noproof and did not exist before the run, also one that
    called setsid or cleared its environment; processes carrying the run's
    NOPROOF_RUN marker are killed as a second net.
    """
    env = dict(os.environ)
    env.update(ctx.env)
    env.update(env_extra or {})
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    env["NOPROOF_RUNNING"] = "1"
    if ctx.scratch is not None:
        tmp = tempfile.mkdtemp(prefix="x", dir=str(ctx.scratch))
        env["TMPDIR"] = env["TEMP"] = env["TMP"] = tmp
    marker = f"{os.getpid()}-{time.monotonic_ns()}"
    env["NOPROOF_RUN"] = marker
    posix = os.name == "posix"
    linux = Path("/proc/self/stat").exists() and _become_subreaper()
    before = set(_descendants(os.getpid())) if linux else set()
    t0 = time.monotonic()
    # Output goes to files, not pipes: a server the tests leave running would
    # hold a pipe open and make the read wait for the whole timeout.
    with tempfile.TemporaryFile() as fout, tempfile.TemporaryFile() as ferr:
        def read() -> str:
            parts = []
            for f in (fout, ferr):
                f.seek(0)
                parts.append(f.read().decode("utf-8", "replace"))
            return "".join(parts)
        try:
            proc = subprocess.Popen(
                cmd if not shell else cmd[0],
                cwd=str(cwd),
                stdout=fout,
                stderr=ferr,
                stdin=subprocess.DEVNULL,
                env=env,
                shell=shell,
                start_new_session=posix,
            )
        except FileNotFoundError as e:
            return None, str(e), time.monotonic() - t0, f"cannot start runner: {e}"
        try:
            code = proc.wait(timeout=ctx.timeout)
            err = None
        except subprocess.TimeoutExpired:
            code, err = None, f"timeout after {ctx.timeout}s"
        finally:
            _reap(marker, proc.pid if posix else None)
            if proc.poll() is None:
                proc.kill()
            if linux:
                _kill_new_descendants(before | {proc.pid})
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
        return code, read(), time.monotonic() - t0, err


def which(name: str) -> str | None:
    return shutil.which(name)


def parse_jest_json(path: Path, root: Path) -> dict[str, TestResult]:
    """Parse the jest-compatible JSON report written by jest and vitest."""
    data = json.loads(path.read_text(encoding="utf-8"))
    tests: dict[str, TestResult] = {}
    for f in data.get("testResults", []):
        name = f.get("name") or f.get("testFilePath") or "?"
        try:
            rel = str(Path(name).resolve().relative_to(root.resolve()))
        except ValueError:
            rel = name
        rel = rel.replace(os.sep, "/")
        assertions = f.get("assertionResults") or f.get("testResults") or []
        if not assertions and f.get("status") == "failed":
            tests[f"{rel}::(suite)"] = TestResult("error", "collect", (f.get("message") or "")[:500])
            continue
        for a in assertions:
            title = a.get("fullName") or " ".join([*a.get("ancestorTitles", []), a.get("title", "")]).strip()
            st = a.get("status")
            msgs = "\n".join(a.get("failureMessages") or [])
            if st == "passed":
                tests[f"{rel}::{title}"] = TestResult("passed")
            elif st == "failed":
                tests[f"{rel}::{title}"] = TestResult("failed", kind_from_message(msgs.split("\n")[0]), msgs[:500])
            else:
                tests[f"{rel}::{title}"] = TestResult("skipped")
    return tests


def get_runner(name: str):
    from noproof.runners.python import PytestRunner, UnittestRunner
    from noproof.runners.go import GoRunner
    from noproof.runners.cargo import CargoRunner
    from noproof.runners.js import VitestRunner, JestRunner
    from noproof.runners.cmd import CmdRunner

    table = {
        "pytest": PytestRunner,
        "unittest": UnittestRunner,
        "go": GoRunner,
        "cargo": CargoRunner,
        "vitest": VitestRunner,
        "jest": JestRunner,
        "cmd": CmdRunner,
    }
    if name not in table:
        raise KeyError(name)
    return table[name]()


RUNNER_NAMES = ("auto", "pytest", "unittest", "go", "cargo", "vitest", "jest", "cmd")


def detect(repo: Path, tests: list[str], ctx: Context) -> str:
    exts = {Path(t).suffix for t in tests}
    names = [Path(t).name for t in tests]
    if ctx.cmd:
        return "cmd"
    if any(n.endswith("_test.go") for n in names) or (not tests and (repo / "go.mod").exists()):
        return "go"
    if ".rs" in exts or (not tests and (repo / "Cargo.toml").exists()):
        return "cargo"
    js = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts"}
    if exts & js or (not tests and (repo / "package.json").exists()):
        pkg = repo / "package.json"
        text = pkg.read_text(encoding="utf-8", errors="replace") if pkg.exists() else ""
        return "vitest" if "vitest" in text else "jest"
    from noproof.runners.python import python_has_pytest, resolve_python

    py = resolve_python(repo, ctx.python)
    return "pytest" if py and python_has_pytest(py) else "unittest"
