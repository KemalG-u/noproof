"""Receipt files: `.noproof/receipt.json` plus a PR-body markdown twin."""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path

from noproof.gitutil import git

RECEIPT_DIR = ".noproof"
RECEIPT_NAME = "receipt.json"


def digest(receipt: dict) -> str:
    body = {k: v for k, v in receipt.items() if k != "digest"}
    raw = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _roots(path: str | os.PathLike | None) -> list[str]:
    if not path:
        return []
    out = {str(path).rstrip("/"), os.path.realpath(path).rstrip("/")}
    return sorted((p for p in out if len(p) > 1), key=len, reverse=True)


def portable(obj, venv: str | None = None, scratch: str | None = None, home: str | None = None):
    """Return ``obj`` with this machine's paths replaced, so a receipt reads the same anywhere.

    The interpreter's environment root becomes ``<venv>``, noproof's scratch
    root (the worktrees and per-run temp dirs) becomes ``<tmp>`` and the home
    directory becomes ``~``, in every string and every dict key. The longest
    root is replaced first, so a venv inside the home dir is ``<venv>``.
    """
    home = home if home is not None else os.path.expanduser("~")
    reps = []
    for root, rep in ((venv, "<venv>"), (scratch, "<tmp>"), (home, "~")):
        for r in _roots(root):
            reps.append((len(r), re.compile(re.escape(r) + r"(?![\w.-])"), rep))
    reps.sort(key=lambda x: -x[0])

    def fix(s: str) -> str:
        for _, rx, rep in reps:
            s = rx.sub(rep, s)
        return s

    def walk(o):
        if isinstance(o, str):
            return fix(o)
        if isinstance(o, dict):
            return {fix(k) if isinstance(k, str) else k: walk(v) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        return o

    return walk(obj) if reps else obj


def default_path(repo: Path) -> Path:
    return Path(repo) / RECEIPT_DIR / RECEIPT_NAME


def _exclude(repo: Path) -> None:
    try:
        rel = git(["rev-parse", "--git-path", "info/exclude"], repo).strip()
    except Exception:
        return
    path = Path(rel) if Path(rel).is_absolute() else Path(repo) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if f"/{RECEIPT_DIR}/" not in text.splitlines():
        with path.open("a", encoding="utf-8") as fh:
            fh.write(("" if text.endswith("\n") or not text else "\n") + f"/{RECEIPT_DIR}/\n")


def write(repo: Path, receipt: dict, path: Path | None = None) -> Path:
    path = Path(path) if path else default_path(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path == default_path(repo):
        _exclude(repo)
        receipt["replay"] = "noproof replay .noproof/receipt.json"
    else:
        try:
            shown = path.resolve().relative_to(Path.cwd().resolve())
        except ValueError:
            shown = path
        receipt["replay"] = f"noproof replay {shown}"
    receipt["digest"] = digest(receipt)
    path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    path.with_suffix(".md").write_text(markdown(receipt), encoding="utf-8")
    return path


def load(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _count(step: dict | None, *statuses) -> int:
    if not step:
        return 0
    return sum(step.get("counts", {}).get(s, 0) for s in statuses)


def markdown(r: dict) -> str:
    steps = r.get("steps") or {}
    runner = (r.get("runner") or {}).get("selected") or (r.get("runner") or {}).get("name") or "-"
    lines = [
        f"### noproof: {r['verdict']}",
        "",
        f"Base `{r['base']['commit'][:10]}` -> head `{r['head']['commit'][:10]}` | runner `{runner}` | {r.get('duration_s', 0)} s",
        "",
    ]
    if steps:
        lines += ["| Step | Tree | Result |", "|---|---|---|"]
        if "red" in steps:
            lines.append(f"| Red | base + head's tests | {_count(steps['red'], 'failed', 'error')} failing, "
                         f"{_count(steps['red'], 'passed')} passing |")
        if "green" in steps:
            lines.append(f"| Green | head | {_count(steps['green'], 'passed')} passing, "
                         f"{_count(steps['green'], 'failed', 'error')} failing |")
        if "regression" in steps:
            reg = steps["regression"]
            lines.append(f"| Regression | base vs head, `{' '.join(reg.get('scope', []))}` | "
                         f"{len(r.get('regressions', []))} newly failing of {_count(reg.get('base'), 'passed')} passing on base |")
        lines.append("")
    if r.get("proving_tests"):
        lines.append("Tests that fail before the fix and pass after it:")
        lines += [f"- `{t}`" for t in r["proving_tests"][:20]]
        lines.append("")
    if r.get("reasons"):
        lines += [f"> {x}" for x in r["reasons"]]
        lines.append("")
    lines.append(f"Replay: `{r.get('replay', 'noproof replay .noproof/receipt.json')}`")
    lines.append("")
    lines.append(f"<sub>noproof {r['tool']['version']} | tree `{r['head']['tree'][:12]}` | {r.get('digest', '')[:19]}</sub>")
    return "\n".join(lines) + "\n"
