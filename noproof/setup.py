"""`noproof setup claude|codex|git-hook|action`: wire the gate into a workflow."""

from __future__ import annotations

import json
import os
import shutil
import stat
import sys
from pathlib import Path

from noproof import gitutil

INSTALL = "uvx --from git+https://github.com/KemalG-u/noproof noproof"
ACTION_REF = "KemalG-u/noproof@v0.1"
MARK_BEGIN = "<!-- noproof:begin -->"
MARK_END = "<!-- noproof:end -->"


def base_command() -> str:
    """How a later agent session should call noproof.

    Under `uvx`, `noproof` is on PATH only for this one run (an ephemeral env
    in uv's cache), so writing plain `noproof` into a hook would make the hook
    fail later, and a failing hook does not block. Use the uvx form then.
    """
    found = shutil.which("noproof")
    if not found:
        return INSTALL
    prefix = str(Path(sys.prefix).resolve()).replace(os.sep, "/")
    inside = str(Path(found).resolve()).replace(os.sep, "/").startswith(prefix)
    ephemeral = ("/uv/" in prefix or "archive-v" in prefix) and "/tools/" not in prefix
    return INSTALL if inside and ephemeral else "noproof"


AGENT_RULES = """\
## Proof before pull requests (noproof)

This repository uses noproof. Before you open a pull request for a bug fix:

1. Add or change a test that fails without your fix and passes with it.
2. Commit, then run `{cmd} prove`. It checks out the base with only your
   tests (they must fail), then your branch (they must pass), then compares
   the surrounding tests for regressions.
3. Open the PR only when the verdict is PROVEN. Paste `.noproof/receipt.md`
   into the PR body. Commit nothing after `prove`, or the receipt goes stale.

Never delete tests, add skip/xfail markers, or add `|| true` to make it pass;
noproof reports that as TAMPERED. If the verdict is NO-PROOF, your test does
not show the bug: fix the test, not the gate.
"""

SKILL = """\
---
name: noproof
description: Prove a bug fix before opening a pull request. Use before `gh pr create`, when asked to open a PR, or when a noproof gate blocked a PR.
---

{rules}
If the gate blocked `gh pr create`, read its message: it names the missing
receipt, the stale tree or the failing verdict. Run `{cmd} prove`, read the
reasons, fix the cause, and try again.
"""

WORKFLOW = """\
name: noproof
on:
  pull_request:
permissions:
  contents: read
jobs:
  proof:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      # Install what your tests need here (for example: pip install -e . pytest).
      - uses: {action}
        with:
          base: ${{{{ github.event.pull_request.base.sha }}}}
"""

PRE_PUSH = """\
#!/bin/sh
# noproof: refuse to push a commit that has no passing receipt.
exec {cmd} gate
"""


def claude_settings(repo: Path) -> tuple[Path, dict]:
    path = repo / ".claude" / "settings.json"
    data = {}
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            raise SystemExit(f"noproof setup: {path} is not valid JSON; fix it first")
    hook_cmd = f"{base_command()} hook claude"
    pre = data.setdefault("hooks", {}).setdefault("PreToolUse", [])
    exists = any(
        h.get("command", "").endswith("hook claude") and "noproof" in h.get("command", "")
        for entry in pre for h in entry.get("hooks", [])
    )
    if not exists:
        pre.append({"matcher": "Bash", "hooks": [{"type": "command", "command": hook_cmd, "timeout": 60}]})
    return path, data


def _splice(text: str, block: str) -> str:
    block = f"{MARK_BEGIN}\n{block.rstrip()}\n{MARK_END}\n"
    if MARK_BEGIN in text and MARK_END in text:
        pre, rest = text.split(MARK_BEGIN, 1)
        _, post = rest.split(MARK_END, 1)
        return pre + block.rstrip("\n") + post
    return (text.rstrip() + "\n\n" if text.strip() else "") + block


def run(target: str, repo: Path, dry_run: bool, out=sys.stdout, err=sys.stderr) -> int:
    repo = gitutil.toplevel(repo)
    cmd = base_command()
    writes: list[tuple[Path, str, bool]] = []  # path, content, executable
    if target == "claude":
        path, data = claude_settings(repo)
        text = json.dumps(data, indent=2) + "\n"
        writes.append((path, text, False))
        rules = AGENT_RULES.format(cmd=cmd)
        writes.append((repo / ".claude" / "skills" / "noproof" / "SKILL.md", SKILL.format(rules=rules, cmd=cmd), False))
        if dry_run:
            out.write(text)
            print(f"# would write {path} (above) and {writes[1][0]}", file=err)
            return 0
    elif target == "codex":
        path = repo / "AGENTS.md"
        old = path.read_text(encoding="utf-8") if path.exists() else ""
        writes.append((path, _splice(old, AGENT_RULES.format(cmd=cmd)), False))
    elif target == "git-hook":
        hooks = gitutil.git(["rev-parse", "--git-path", "hooks"], repo).strip()
        hooks_path = Path(hooks) if Path(hooks).is_absolute() else repo / hooks
        writes.append((hooks_path / "pre-push", PRE_PUSH.format(cmd=cmd), True))
    elif target == "action":
        writes.append((repo / ".github" / "workflows" / "noproof.yml", WORKFLOW.format(action=ACTION_REF), False))
    else:
        print(f"noproof setup: unknown target {target!r}", file=err)
        return 1
    for path, content, exe in writes:
        if dry_run:
            out.write(f"--- {path}\n{content}")
            continue
        if target == "git-hook" and path.exists() and "noproof" not in path.read_text(encoding="utf-8", errors="replace"):
            print(f"noproof setup: {path} exists and is not ours; add `{cmd} gate` to it yourself", file=err)
            return 1
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        if exe:
            path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        print(f"wrote {path}", file=out)
    return 0
