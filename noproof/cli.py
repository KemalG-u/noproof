"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from noproof import __version__, config, doctor, gate, gitutil, receipt as rc, setup
from noproof.prove import ProveOptions, prove
from noproof.runners import RUNNER_NAMES

EXIT_OK, EXIT_NOT_PROVEN, EXIT_BLOCK, EXIT_ENV = 0, 1, 2, 3


def _exit_for(verdict: str, allow: list[str]) -> int:
    if verdict in allow:
        return EXIT_OK
    return EXIT_ENV if verdict == "ENV-ERROR" else EXIT_NOT_PROVEN


def _print_summary(r: dict, path: Path | None, stream) -> None:
    stream.write(f"noproof: {r['verdict']}\n")
    for reason in r.get("reasons", []):
        stream.write(f"  - {reason}\n")
    for t in r.get("proving_tests", [])[:10]:
        stream.write(f"  proving: {t}\n")
    if path:
        stream.write(f"receipt: {path}\nPR body: {path.with_suffix('.md')}\n")


def cmd_prove(a) -> int:
    repo = Path(a.repo).resolve()
    try:
        cfg = config.load(gitutil.toplevel(repo))
    except (config.ConfigError, gitutil.GitError) as e:
        print(f"noproof: {e}", file=sys.stderr)
        return EXIT_ENV
    opts = ProveOptions(base=a.base, head=a.head, runner=None if a.runner == "auto" else a.runner,
                        python=a.python, cmd=a.cmd,
                        regression=False if a.no_regression else None, keep=a.keep)
    log = (lambda m: print(f"noproof: {m}", file=sys.stderr)) if not a.quiet else (lambda m: None)
    try:
        r = prove(repo, cfg, opts, log)
    except gitutil.GitError as e:
        print(f"noproof: {e}", file=sys.stderr)
        return EXIT_ENV
    path = None
    if not a.no_write:
        out = Path(a.out) if a.out else None
        path = rc.write(gitutil.toplevel(repo), r, out)
    else:
        r["digest"] = rc.digest(r)
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        _print_summary(r, path, sys.stdout)
    return _exit_for(r["verdict"], cfg.gate_allow)


def _venv_dirs(receipt_path: Path, repo: Path) -> list[Path]:
    """Where a recorded ``<venv>`` may live on this machine, in the order tried."""
    dirs = [Path(d) for d in os.environ.get("NOPROOF_VENVS", "").split(os.pathsep) if d]
    if os.environ.get("NOPROOF_BENCH_DIR"):
        dirs.append(Path(os.environ["NOPROOF_BENCH_DIR"]) / "venvs")
    parts = receipt_path.resolve().parts
    if "receipts" in parts:  # bench/receipts/<repo>/... -> bench/work/venvs
        dirs.append(Path(*parts[:len(parts) - parts[::-1].index("receipts") - 1]) / "work" / "venvs")
    dirs += [repo, repo.parent / "venvs"]  # a repo-local .venv; a bench clone next to its venvs
    return dirs


def recorded_python(info: dict, receipt_path: Path, repo: Path) -> tuple[str | None, str | None]:
    """The receipt's interpreter on this machine: (path, None), (None, None) if none was recorded,
    or (None, error) if it cannot be found."""
    py = info.get("python")
    if not py:
        return None, None
    if py.startswith("<venv>"):
        name = info.get("venv")
        tried = [d / name for d in _venv_dirs(receipt_path, repo)] if name else []
        for d in tried:
            cand = d / py[len("<venv>/"):]
            if cand.exists():
                return str(cand), None
        where = ", ".join(str(d) for d in tried) or "nowhere (the receipt does not name its venv)"
        return None, (f"the receipt ran with {py} from the venv {name!r}, which is not on this machine "
                      f"(looked in {where}). Pass --python <path to the interpreter of a matching venv>, "
                      f"or set NOPROOF_VENVS to the directory that holds {name!r}.")
    path = Path(os.path.expanduser(py))
    if path.exists():
        return str(path), None
    return None, (f"the receipt ran with {py}, which is not on this machine. "
                  f"Pass --python <path to a matching interpreter>.")


def cmd_replay(a) -> int:
    old = rc.load(Path(a.receipt))
    repo = Path(a.repo).resolve()
    cfg = config.load(gitutil.toplevel(repo))
    info = old.get("runner") or {}
    python = a.python or cfg.python
    if not python:
        python, err = recorded_python(info, Path(a.receipt), repo)
        if err:
            # Falling back to another interpreter would replay something else and
            # end as a DIFFERENT or ENV-ERROR that says nothing about the receipt.
            print(f"noproof replay: {err}", file=sys.stderr)
            return EXIT_ENV
    opts = ProveOptions(base=old["base"]["commit"], head=old["head"]["commit"], runner=a.runner or info.get("selected"),
                        python=python, cmd=info.get("cmd") or cfg.cmd)
    log = (lambda m: print(f"noproof: {m}", file=sys.stderr)) if not a.quiet else (lambda m: None)
    new = prove(repo, cfg, opts, log)
    new["digest"] = rc.digest(new)
    same = new["verdict"] == old["verdict"]
    result = {"receipt": str(a.receipt), "recorded": old["verdict"], "replayed": new["verdict"], "same": same,
              "reasons": new.get("reasons", [])}
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"noproof replay: recorded {old['verdict']}, replayed {new['verdict']} -> {'SAME' if same else 'DIFFERENT'}")
        for reason in new.get("reasons", []):
            print(f"  - {reason}")
    return 0 if same else 1


def cmd_gate(a) -> int:
    repo = Path(a.repo).resolve()
    try:
        cfg = config.load(gitutil.toplevel(repo))
    except gitutil.GitError:
        cfg = config.Config()
    code, msg = gate.check(repo, cfg, Path(a.receipt) if a.receipt else None)
    print(msg, file=sys.stderr if code else sys.stdout)
    return code


def cmd_hook(a) -> int:
    if a.agent != "claude":
        print(f"noproof hook: unknown agent {a.agent!r}", file=sys.stderr)
        return 1
    return gate.hook_claude(sys.stdin.read(), config.load)


def cmd_setup(a) -> int:
    return setup.run(a.target, Path(a.repo).resolve(), a.dry_run)


def cmd_doctor(a) -> int:
    return doctor.run(Path(a.repo).resolve())


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="noproof", description="No proof, no PR: a bug fix must show its test failing "
                                "before the fix and passing after it.")
    p.add_argument("--version", action="version", version=f"noproof {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    pr = sub.add_parser("prove", help="run red/green/regression and write .noproof/receipt.json")
    pr.add_argument("--base", help="base ref (default: merge-base with origin/main, else HEAD~1)")
    pr.add_argument("--head", default="HEAD", help="head ref (default: HEAD)")
    pr.add_argument("--runner", default="auto", choices=RUNNER_NAMES)
    pr.add_argument("--python", help="python interpreter for pytest/unittest")
    pr.add_argument("--cmd", help="shell command for --runner cmd")
    pr.add_argument("--no-regression", action="store_true", help="skip the regression comparison (verdict at best WEAK)")
    pr.add_argument("--out", help="receipt path (default: .noproof/receipt.json)")
    pr.add_argument("--no-write", action="store_true", help="do not write a receipt")
    pr.add_argument("--keep", action="store_true", help="keep the temporary worktrees")
    pr.add_argument("--json", action="store_true", help="print the receipt JSON")
    pr.add_argument("-q", "--quiet", action="store_true")
    pr.add_argument("-C", "--repo", default=".", help="repository path")
    pr.set_defaults(func=cmd_prove)

    rp = sub.add_parser("replay", help="re-run a receipt and check the verdict is the same")
    rp.add_argument("receipt")
    rp.add_argument("--runner", choices=RUNNER_NAMES)
    rp.add_argument("--python", help="interpreter to replay with (default: the receipt's own venv, looked up by "
                    "name in $NOPROOF_VENVS, $NOPROOF_BENCH_DIR/venvs, bench/work/venvs, the repo and ../venvs)")
    rp.add_argument("--json", action="store_true")
    rp.add_argument("-q", "--quiet", action="store_true")
    rp.add_argument("-C", "--repo", default=".")
    rp.set_defaults(func=cmd_replay)

    g = sub.add_parser("gate", help="exit 2 unless a fresh passing receipt matches HEAD")
    g.add_argument("--receipt")
    g.add_argument("-C", "--repo", default=".")
    g.set_defaults(func=cmd_gate)

    s = sub.add_parser("setup", help="install the gate for an agent or workflow")
    s.add_argument("target", choices=["claude", "codex", "git-hook", "action"])
    s.add_argument("--dry-run", action="store_true", help="print what would be written")
    s.add_argument("-C", "--repo", default=".")
    s.set_defaults(func=cmd_setup)

    d = sub.add_parser("doctor", help="check that prove can run here")
    d.add_argument("-C", "--repo", default=".")
    d.set_defaults(func=cmd_doctor)

    h = sub.add_parser("hook", help="agent hook entry point (reads the tool call on stdin)")
    h.add_argument("agent", choices=["claude"])
    h.set_defaults(func=cmd_hook)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    # Only the command line (and the GitHub Action, which runs it) adopts
    # orphaned test processes; see runners.enable_subreaper.
    from noproof.runners import enable_subreaper
    enable_subreaper()
    return args.func(args)
