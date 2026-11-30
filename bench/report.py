"""Print the README evidence tables from bench/results.json (no hand-typed numbers).

    python3 bench/report.py            # markdown to stdout
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = ["click", "flask", "jinja", "werkzeug", "attrs", "httpx", "rich", "cobra", "chi", "cli", "gin"]
VERDICTS = ["PROVEN", "WEAK", "NO-PROOF", "TAMPERED", "ENV-ERROR", "EXEMPT"]
KINDS = ["drop-test", "drop-fix", "empty-assert", "add-skip"]
PASSING = ("PROVEN", "EXEMPT")


def esc(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ")


def main() -> None:
    data = json.loads((HERE / "results.json").read_text())
    repos = [r for r in ORDER if r in data["repos"]] + sorted(set(data["repos"]) - set(ORDER))
    out = []
    out.append("| Repo | Runner | Pinned SHA | Cases | PROVEN | WEAK | NO-PROOF | TAMPERED | ENV-ERROR | EXEMPT | Median |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|")
    tot = {v: 0 for v in VERDICTS}
    n = 0
    for name in repos:
        r = data["repos"][name]
        cases = r["cases"]
        c = {v: sum(1 for x in cases if x["verdict"] == v) for v in VERDICTS}
        for v in VERDICTS:
            tot[v] += c[v]
        n += len(cases)
        med = statistics.median([x["prove_s"] for x in cases]) if cases else 0
        slug = r["url"].removeprefix("https://github.com/")
        out.append(f"| [{slug}]({r['url']}) | {r['runner']} | `{r['pinned_sha'][:12]}` | {len(cases)} | "
                   + " | ".join(str(c[v]) for v in VERDICTS) + f" | {med:.0f} s |")
    out.append(f"| **Total** | | | **{n}** | " + " | ".join(f"**{tot[v]}**" for v in VERDICTS) + " | |")
    out.append("")

    rows = [(name, m) for name in repos for c in data["repos"][name]["cases"] for m in c.get("mutants", [])]
    if rows:
        out.append("Synthetic bad PRs, built from every PROVEN case above (not real PRs):")
        out.append("")
        out.append("| Mutant | What it does | Applied | Blocked | Verdicts | Not applicable |")
        out.append("|---|---|---|---|---|---|")
        what = {"drop-test": "the fix without its test", "drop-fix": "the test without its fix",
                "empty-assert": "assertions in the changed test code neutralised",
                "add-skip": "skip marker on a proving test"}
        ta = tb = 0
        for k in KINDS:
            ms = [m for _, m in rows if m["kind"] == k]
            app = [m for m in ms if m["verdict"] != "N/A"]
            blk = [m for m in app if m["verdict"] not in PASSING]
            ta += len(app)
            tb += len(blk)
            vs = ", ".join(f"{v} {sum(1 for m in app if m['verdict'] == v)}" for v in VERDICTS
                           if any(m["verdict"] == v for m in app))
            out.append(f"| `{k}` | {what[k]} | {len(app)} | {len(blk)}/{len(app)} | {vs} | {len(ms) - len(app)} |")
        out.append(f"| **all** | | **{ta}** | **{tb}/{ta}** | | |")
        out.append("")
        esc_rows = [(name, m) for name, m in rows if m["verdict"] in PASSING]
        if esc_rows:
            out.append("Mutants that got through:")
            out.append("")
            for name, m in esc_rows:
                out.append(f"- {name} `{m['sha'][:10]}` {m['kind']}: {m['verdict']} ({esc('; '.join(m.get('reasons', [])))[:200]})")
            out.append("")

    out.append("Every case that is not PROVEN, with the reason noproof gave:")
    out.append("")
    out.append("| Repo | Commit | Subject | Verdict | Reason |")
    out.append("|---|---|---|---|---|")
    for name in repos:
        for c in data["repos"][name]["cases"]:
            if c["verdict"] != "PROVEN":
                reason = esc("; ".join(c.get("reasons", [])))
                if len(reason) > 180:
                    reason = reason[:177] + "..."
                out.append(f"| {name} | `{c['sha'][:10]}` | {esc(c['subject'])[:70]} | {c['verdict']} | {reason} |")
    print("\n".join(out))


if __name__ == "__main__":
    main()
