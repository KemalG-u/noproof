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


_SUBREAPER = False


def enable_subreaper() -> bool:
    """Make this process a child subreaper (Linux PR_SET_CHILD_SUBREAPER), so
    a process a test detaches with setsid or a double fork is re-parented to
    noproof instead of init and the descendant walk still finds it.

    Called by the CLI (and so by the GitHub Action) only: it changes how the
    whole process treats orphans, which a library caller may not want."""
    global _SUBREAPER
    if not _SUBREAPER and Path("/proc/self/stat").exists():
        try:
            import ctypes
            libc = ctypes.CDLL(None, use_errno=True)
            _SUBREAPER = libc.prctl(36, 1, 0, 0, 0) == 0  # PR_SET_CHILD_SUBREAPER
        except (OSError, AttributeError):
            _SUBREAPER = False
    return _SUBREAPER


def _proc_table() -> dict[int, tuple[int, str]]:
    """pid -> (ppid, start time) for every process in /proc."""
    table: dict[int, tuple[int, str]] = {}
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            rest = (d / "stat").read_text().rsplit(")", 1)[1].split()
        except (OSError, IndexError):
            continue
        table[int(d.name)] = (int(rest[1]), rest[19])  # ppid, starttime (fields 4 and 22)
    return table


def _descendants(root: int, table: dict[int, tuple[int, str]] | None = None) -> dict[int, str]:
    """pid -> start time of every descendant of ``root``."""
    table = _proc_table() if table is None else table
    kids: dict[int, list[int]] = {}
    for pid, (ppid, _) in table.items():
        kids.setdefault(ppid, []).append(pid)
    out, todo = {}, [root]
    while todo:
        for c in kids.get(todo.pop(), []):
            out[c] = table[c][1]
            todo.append(c)
    return out


def _start_time(pid: int) -> str | None:
    try:
        return (Path("/proc") / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        return None


def _kill_exact(pid: int, start: str) -> None:
    """SIGKILL ``pid`` only if it is still the process that started at
    ``start``: through a pidfd where the kernel has one (the pid cannot be
    reused while the fd is open), else a plain kill after the same check."""
    fd = None
    try:
        fd = os.pidfd_open(pid)
    except (AttributeError, OSError):
        fd = None
    try:
        if _start_time(pid) != start:
            return  # gone, or the pid now belongs to another process
        if fd is not None and hasattr(signal, "pidfd_send_signal"):
            signal.pidfd_send_signal(fd, signal.SIGKILL)
        else:
            os.kill(pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    finally:
        if fd is not None:
            os.close(fd)


def _stat(pid: int) -> tuple[int, str] | None:
    try:
        rest = (Path("/proc") / str(pid) / "stat").read_text().rsplit(")", 1)[1].split()
        return int(rest[1]), rest[19]
    except (OSError, IndexError, ValueError):
        return None


def _kill_new_descendants(before: dict[int, str], budget: float = 2.0) -> None:
    """Kill every descendant of this process that was not there before the run,
    pass after pass, until a pass finds none or ``budget`` seconds are spent,
    collecting zombies. After one full scan, a pass reads /proc/<pid>/stat only
    for new pids and for pids whose parent died (they were re-parented), so
    it is fast enough to catch a process that keeps forking and exiting; one
    that still outruns it survives."""
    me = os.getpid()
    deadline = time.monotonic() + budget
    table = _proc_table()
    while True:
        live = {int(n) for n in os.listdir("/proc") if n.isdigit()}
        for pid in [p for p in table if p not in live]:
            del table[pid]
        for pid in live:
            if pid not in table or table[pid][0] not in table:
                st = _stat(pid)
                if st is not None:
                    table[pid] = st
        new = {p: st for p, st in _descendants(me, table).items() if before.get(p) != st}
        if not new:
            return
        for p, st in new.items():
            _kill_exact(p, st)
        for p in new:
            try:
                os.waitpid(p, os.WNOHANG)
            except (ChildProcessError, OSError):
                pass
        if time.monotonic() > deadline:
            return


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
    killed and, on Linux, every process that descends from noproof and did not
    exist before the run (pass after pass, up to about 2 s, by pidfd where
    available). When the CLI made noproof a child subreaper this includes
    processes that called setsid or cleared their environment. Processes
    carrying the run's NOPROOF_RUN marker are killed as a second net. Best
    effort: a process that outruns the passes by re-forking, or one started
    through an outside daemon (docker, systemd, at), can survive.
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
    linux = Path("/proc/self/stat").exists()
    before = _descendants(os.getpid()) if linux else {}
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
                _kill_new_descendants(before)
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
