"""`noproof gate`: exit 2 unless a fresh, passing receipt matches HEAD.

Fresh means the receipt was made for exactly the tree HEAD points at, so any
commit after `noproof prove` invalidates it.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from noproof import gitutil, receipt as rc
from noproof.config import Config

BLOCK = 2


def check(repo: Path, cfg: Config, path: Path | None = None) -> tuple[int, str]:
    try:
        root = gitutil.toplevel(repo)
    except gitutil.GitError:
        return BLOCK, "noproof gate: not inside a git repository"
    path = Path(path) if path else rc.default_path(root)
    hint = "run `noproof prove` and commit nothing after it"
    if not path.exists():
        return BLOCK, f"noproof gate: no receipt at {path}. No proof, no PR: {hint}."
    try:
        r = rc.load(path)
    except (OSError, json.JSONDecodeError) as e:
        return BLOCK, f"noproof gate: unreadable receipt {path}: {e}"
    if r.get("schema") != "noproof.receipt/v1":
        return BLOCK, "noproof gate: unknown receipt schema"
    if r.get("digest") != rc.digest(r):
        return BLOCK, "noproof gate: receipt was edited after it was written (digest mismatch)"
    tree = gitutil.tree_of(root, "HEAD")
    if r.get("head", {}).get("tree") != tree:
        return BLOCK, (f"noproof gate: receipt is stale (made for tree {r.get('head', {}).get('tree', '?')[:12]}, "
                       f"HEAD is {tree[:12]}): {hint}.")
    verdict = r.get("verdict")
    if verdict not in cfg.gate_allow:
        reasons = "; ".join(r.get("reasons", []))
        return BLOCK, f"noproof gate: verdict {verdict} is not allowed ({', '.join(cfg.gate_allow)}). {reasons}"
    return 0, f"noproof gate: OK ({verdict}, tree {tree[:12]})"


GH_PR_CREATE = re.compile(r"(^|[\s;&|(`])gh\s+(?:-\S+\s+(?:\S+\s+)?)*pr\s+create(?=$|[\s;&|)`])")


def hook_claude(stdin_text: str, cfg_loader) -> int:
    """Claude Code PreToolUse hook. Exit 2 blocks the tool call."""
    try:
        data = json.loads(stdin_text or "{}")
    except json.JSONDecodeError:
        return 0
    if data.get("tool_name") != "Bash":
        return 0
    command = (data.get("tool_input") or {}).get("command") or ""
    if not GH_PR_CREATE.search(command):
        return 0
    cwd = Path(data.get("cwd") or ".")
    try:
        root = gitutil.toplevel(cwd)
    except gitutil.GitError:
        return 0
    code, msg = check(root, cfg_loader(root))
    print(msg, file=sys.stderr)
    return code
