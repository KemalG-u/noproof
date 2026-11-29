"""`noproof doctor`: say what would stop `prove` from working here."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from noproof import config, gitutil, receipt as rc
from noproof.runners import Context, detect, get_runner


def run(repo: Path, out=sys.stdout) -> int:
    problems = 0

    def line(ok: bool | None, what: str, detail: str = ""):
        nonlocal problems
        mark = {True: "ok  ", False: "FAIL", None: "info"}[ok]
        if ok is False:
            problems += 1
        out.write(f"[{mark}] {what}{': ' + detail if detail else ''}\n")

    line(sys.version_info >= (3, 11), "python", sys.version.split()[0])
    git = shutil.which("git")
    line(bool(git), "git", git or "not found")
    if not git:
        return 1
    try:
        root = gitutil.toplevel(repo)
    except gitutil.GitError:
        line(False, "repository", "not inside a git repository")
        return 1
    line(True, "repository", str(root))
    try:
        cfg = config.load(root)
        line(True, "config", cfg.source or "defaults (no .noproof.toml)")
    except config.ConfigError as e:
        line(False, "config", str(e))
        return 1
    base = cfg.base and gitutil.ref_exists(root, cfg.base) and cfg.base
    guess = base or gitutil.default_base(root)
    line(None, "base", guess[:12] if guess else "HEAD~1 (no origin/main or main found)")
    ctx = Context(repo=root, python=cfg.python, cmd=cfg.cmd)
    name = cfg.runner if cfg.runner != "auto" else detect(root, [], ctx)
    r = get_runner(name)
    err = r.available(ctx)
    line(err is None, f"runner {name}", err or str(r.describe(ctx)))
    line(None, "dirty tree", "yes: prove uses committed HEAD only" if gitutil.is_dirty(root) else "no")
    path = rc.default_path(root)
    if path.exists():
        rec = rc.load(path)
        fresh = rec.get("head", {}).get("tree") == gitutil.tree_of(root, "HEAD")
        line(None, "receipt", f"{rec.get('verdict')} ({'fresh' if fresh else 'stale'})")
    else:
        line(None, "receipt", "none yet")
    settings = root / ".claude" / "settings.json"
    line(None, "claude hook", "installed" if settings.exists() and "noproof" in settings.read_text(encoding="utf-8") else "not installed (noproof setup claude)")
    return 1 if problems else 0
