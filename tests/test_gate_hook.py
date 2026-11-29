"""Gate freshness rules and the Claude Code PreToolUse hook."""

from __future__ import annotations

import json
import unittest

from tests.fixtures import RepoCase, commit, dedent, noproof


def hook_input(command: str, cwd, tool: str = "Bash") -> str:
    return json.dumps({
        "session_id": "test",
        "hook_event_name": "PreToolUse",
        "tool_name": tool,
        "tool_input": {"command": command, "description": "open PR"},
        "cwd": str(cwd),
    })


class TestGate(RepoCase):
    def setUp(self):
        super().setUp()
        commit(self.repo, {**self.FIX, **self.ADD_TEST}, "fix add")

    def test_no_receipt_blocks(self):
        code, out, err = noproof(["gate"], self.repo)
        self.assertEqual(code, 2)
        self.assertIn("no receipt", err)

    def test_fresh_proven_receipt_passes(self):
        self.prove()
        code, out, err = noproof(["gate"], self.repo)
        self.assertEqual(code, 0, err)
        self.assertIn("OK (PROVEN", out)

    def test_new_commit_makes_receipt_stale(self):
        self.prove()
        commit(self.repo, {"calc.py": dedent(self.FIX["calc.py"]) + "\n# later edit\n"}, "later")
        code, _, err = noproof(["gate"], self.repo)
        self.assertEqual(code, 2)
        self.assertIn("stale", err)

    def test_edited_receipt_blocks(self):
        self.prove("--no-regression")  # WEAK
        path = self.repo / ".noproof" / "receipt.json"
        data = json.loads(path.read_text())
        data["verdict"] = "PROVEN"
        path.write_text(json.dumps(data))
        code, _, err = noproof(["gate"], self.repo)
        self.assertEqual(code, 2)
        self.assertIn("digest mismatch", err)

    def test_weak_blocks_by_default(self):
        self.prove("--no-regression")
        code, _, err = noproof(["gate"], self.repo)
        self.assertEqual(code, 2)
        self.assertIn("WEAK is not allowed", err)

    def test_weak_allowed_by_config(self):
        (self.repo / ".noproof.toml").write_text('[gate]\nallow = ["PROVEN", "WEAK"]\n')
        self.prove("--no-regression")
        code, _, err = noproof(["gate"], self.repo)
        self.assertEqual(code, 0, err)


class TestClaudeHook(RepoCase):
    def setUp(self):
        super().setUp()
        commit(self.repo, {**self.FIX, **self.ADD_TEST}, "fix add")

    def hook(self, command, tool="Bash"):
        return noproof(["hook", "claude"], self.repo, stdin=hook_input(command, self.repo, tool))

    def test_gh_pr_create_without_receipt_is_blocked(self):
        code, _, err = self.hook('gh pr create --title "fix add" --body "done"')
        self.assertEqual(code, 2)
        self.assertIn("No proof, no PR", err)

    def test_gh_pr_create_with_receipt_is_allowed(self):
        self.prove()
        code, _, err = self.hook("git push -u origin feature && gh pr create --fill")
        self.assertEqual(code, 0, err)

    def test_other_commands_pass_through(self):
        for cmd in ("git status", "gh pr list", "echo gh pr create-ish", "gh pr view 12"):
            code, _, err = self.hook(cmd)
            self.assertEqual(code, 0, (cmd, err))

    def test_global_flags_before_pr(self):
        code, _, _ = self.hook("gh -R owner/repo pr create --fill")
        self.assertEqual(code, 2)

    def test_non_bash_tools_pass_through(self):
        code, _, _ = self.hook("gh pr create", tool="Write")
        self.assertEqual(code, 0)

    def test_garbage_stdin_passes(self):
        code, _, _ = noproof(["hook", "claude"], self.repo, stdin="not json")
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
