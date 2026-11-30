"""Print the README evidence tables from bench/results.json (no hand-typed numbers).

    python3 bench/report.py                     # markdown to stdout
    python3 bench/report.py --readme README.md  # replace the block between the bench markers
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


def render() -> str:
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
    envs = [c.get("env") for name in repos for c in data["repos"][name]["cases"] if c.get("env")]
    if envs:
        kinds = {}
        for e in envs:
            k = e.get("deps_from") or ("latest" if e.get("deps_as_of") == "latest" else "as-of-date")
            kinds[k] = kinds.get(k, 0) + 1
        out.append("Python test environments: " + ", ".join(f"{v} from {k}" for k, v in sorted(kinds.items()))
                   + " (see bench/REPRODUCE.md).")
        out.append("")

    rows = [(name, m) for name in repos for c in data["repos"][name]["cases"] for m in c.get("mutants", [])]
    if rows:
        out.append("Synthetic bad PRs, built from every PROVEN case above (not real PRs):")
        out.append("")
        out.append("| Mutant | What it does | Applied | Blocked | Got through | Not measured (ENV-ERROR) | Verdicts "
                   "| Not applicable |")
        out.append("|---|---|---|---|---|---|---|---|")
        what = {"drop-test": "the fix without its test", "drop-fix": "the test without its fix",
                "empty-assert": "assertions in the changed test code neutralised",
                "add-skip": "skip marker on a proving test"}
        ta = tb = tp = te = 0
        for k in KINDS:
            ms = [m for _, m in rows if m["kind"] == k]
            app = [m for m in ms if m["verdict"] != "N/A"]
            env = [m for m in app if m["verdict"] == "ENV-ERROR"]
            got = [m for m in app if m["verdict"] in PASSING]
            blk = [m for m in app if m["verdict"] not in PASSING and m["verdict"] != "ENV-ERROR"]
            measured = len(app) - len(env)
            ta += len(app)
            tb += len(blk)
            tp += len(got)
            te += len(env)
            vs = ", ".join(f"{v} {sum(1 for m in app if m['verdict'] == v)}" for v in VERDICTS
                           if any(m["verdict"] == v for m in app))
            out.append(f"| `{k}` | {what[k]} | {len(app)} | {len(blk)}/{measured} | {len(got)} | {len(env)} | {vs} "
                       f"| {len(ms) - len(app)} |")
        out.append(f"| **all** | | **{ta}** | **{tb}/{ta - te}** | **{tp}** | **{te}** | | |")
        out.append("")
        out.append("Blocked counts WEAK, NO-PROOF and TAMPERED out of the mutants that ran; an ENV-ERROR is not "
                   "counted as blocked.")
        out.append("")
        esc_rows = [(name, m) for name, m in rows if m["verdict"] in PASSING]
        if esc_rows:
            out.append("Mutants that got through, with how the proving test still failed on the base tree:")
            out.append("")
            for name, m in esc_rows:
                case = next(c for c in data["repos"][name]["cases"] for x in c.get("mutants", []) if x is m)
                path = HERE / "receipts" / name / "mutants" / f"{case['sha'][:12]}-{m['kind']}.json"
                why = ""
                if path.exists():
                    r = json.loads(path.read_text())
                    t = (r.get("proving_tests") or [""])[0]
                    info = r.get("steps", {}).get("red", {}).get("tests", {}).get(t, {})
                    lines = [ln.strip() for ln in (info.get("message") or "").splitlines() if ln.strip()]
                    pick = next((ln for ln in lines if "panic:" in ln or "Error" in ln or "error" in ln), lines[0] if lines else "")
                    why = f"`{t}`: {esc(pick)[:140]}"
                out.append(f"- {name} `{case['sha'][:10]}` ({esc(case['subject'])[:60]}), {m['kind']} -> {m['verdict']}. {why}")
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
    return "\n".join(out)


def main() -> None:
    import sys

    text = render()
    if len(sys.argv) == 3 and sys.argv[1] == "--readme":
        path = Path(sys.argv[2])
        doc = path.read_text(encoding="utf-8")
        a, b = "<!-- bench:begin -->", "<!-- bench:end -->"
        head, rest = doc.split(a, 1)
        _, tail = rest.split(b, 1)
        path.write_text(f"{head}{a}\n{text}\n{b}{tail}", encoding="utf-8")
        print(f"updated {path}")
    else:
        print(text)


if __name__ == "__main__":
    main()
