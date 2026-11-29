"""`noproof setup` and `noproof doctor`."""

from __future__ import annotations

import json
import os
import unittest

from tests.fixtures import RepoCase, noproof


class TestSetup(RepoCase):
    def test_claude_dry_run_prints_valid_settings_json(self):
        code, out, err = noproof(["setup", "claude", "--dry-run"], self.repo)
        self.assertEqual(code, 0, err)
        data = json.loads(out)  # stdout is exactly the settings.json content
        entry = data["hooks"]["PreToolUse"][0]
        self.assertEqual(entry["matcher"], "Bash")
        hook = entry["hooks"][0]
        self.assertEqual(hook["type"], "command")
        self.assertTrue(hook["command"].endswith("noproof hook claude"), hook["command"])
        self.assertFalse((self.repo / ".claude").exists(), "dry run must not write")

    def test_claude_writes_and_merges(self):
        settings = self.repo / ".claude" / "settings.json"
        settings.parent.mkdir()
        settings.write_text(json.dumps({"permissions": {"allow": ["Bash(ls)"]}}))
        for _ in range(2):  # idempotent
            code, _, err = noproof(["setup", "claude"], self.repo)
            self.assertEqual(code, 0, err)
        data = json.loads(settings.read_text())
        self.assertEqual(data["permissions"], {"allow": ["Bash(ls)"]})
        self.assertEqual(len(data["hooks"]["PreToolUse"]), 1)
        self.assertTrue((self.repo / ".claude" / "skills" / "noproof" / "SKILL.md").exists())

    def test_codex_agents_md_block_is_idempotent(self):
        (self.repo / "AGENTS.md").write_text("# Rules\n\nBe nice.\n")
        noproof(["setup", "codex"], self.repo)
        noproof(["setup", "codex"], self.repo)
        text = (self.repo / "AGENTS.md").read_text()
        self.assertIn("Be nice.", text)
        self.assertEqual(text.count("<!-- noproof:begin -->"), 1)
        self.assertIn("noproof", text)

    def test_git_hook(self):
        code, _, err = noproof(["setup", "git-hook"], self.repo)
        self.assertEqual(code, 0, err)
        hook = self.repo / ".git" / "hooks" / "pre-push"
        self.assertIn("gate", hook.read_text())
        self.assertTrue(os.access(hook, os.X_OK))

    def test_action_dry_run(self):
        code, out, _ = noproof(["setup", "action", "--dry-run"], self.repo)
        self.assertEqual(code, 0)
        self.assertIn("pull_request", out)
        self.assertIn("github.event.pull_request.base.sha", out)

    def test_doctor_runs(self):
        code, out, err = noproof(["doctor"], self.repo)
        self.assertIn("[ok  ] repository", out)
        self.assertIn("receipt: none yet", out)


if __name__ == "__main__":
    unittest.main()
