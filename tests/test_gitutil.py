"""Direct tests for noproof.gitutil: is_dirty, default_base, ref_exists."""

from __future__ import annotations

import unittest

from noproof import gitutil
from tests.fixtures import RepoCase, commit, git


class TestIsDirty(RepoCase):
    def test_clean_repo_is_not_dirty(self):
        self.assertFalse(gitutil.is_dirty(self.repo))

    def test_untracked_file_does_not_make_repo_dirty(self):
        (self.repo / "scratch.txt").write_text("untracked\n", encoding="utf-8")
        self.assertFalse(gitutil.is_dirty(self.repo))

    def test_modified_tracked_file_makes_repo_dirty(self):
        (self.repo / "README.md").write_text("# changed\n", encoding="utf-8")
        self.assertTrue(gitutil.is_dirty(self.repo))


class TestDefaultBase(RepoCase):
    def test_none_when_head_is_the_only_line_of_history(self):
        git(self.repo, "checkout", "-q", "main")
        self.assertIsNone(gitutil.default_base(self.repo))

    def test_none_on_feature_branch_without_extra_commit(self):
        self.assertIsNone(gitutil.default_base(self.repo))

    def test_merge_base_from_feature_branch_with_extra_commit(self):
        commit(self.repo, {"extra.txt": "more\n"}, "feature work")
        base = gitutil.default_base(self.repo)
        self.assertEqual(base, self.base)
        self.assertEqual(base, git(self.repo, "rev-parse", "main").strip())


class TestRefExists(RepoCase):
    def test_head_exists(self):
        self.assertTrue(gitutil.ref_exists(self.repo, "HEAD"))

    def test_missing_ref_does_not_exist(self):
        self.assertFalse(gitutil.ref_exists(self.repo, "no-such-ref"))


if __name__ == "__main__":
    unittest.main()
