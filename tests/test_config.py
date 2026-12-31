"""`.noproof.toml` loading: config.load and ConfigError."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from noproof import config


class TestConfigLoad(unittest.TestCase):
    def _load(self, text: str) -> config.Config:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / ".noproof.toml").write_text(text, encoding="utf-8")
            return config.load(Path(d))

    def test_integer_timeout_loads(self):
        self.assertEqual(self._load("timeout = 30\n").timeout, 30)

    def test_non_integer_timeout_raises_config_error(self):
        with self.assertRaises(config.ConfigError) as cm:
            self._load('timeout = "soon"\n')
        msg = str(cm.exception)
        self.assertIn(".noproof.toml", msg)
        self.assertIn("timeout", msg)

    def test_invalid_toml_raises_config_error(self):
        with self.assertRaises(config.ConfigError) as cm:
            self._load("timeout = = 3\n")
        self.assertIn(".noproof.toml", str(cm.exception))

    def test_string_instead_of_list_raises_config_error(self):
        cases = {
            'test_globs = "e2e/**"\n': "test_globs",
            '[gate]\nallow = "PROVEN"\n': "[gate] allow",
            '[tamper]\nallow = "tests/legacy/*"\n': "[tamper] allow",
        }
        for text, key in cases.items():
            with self.subTest(key=key):
                with self.assertRaises(config.ConfigError) as cm:
                    self._load(text)
                msg = str(cm.exception)
                self.assertIn(".noproof.toml", msg)
                self.assertIn(key, msg)

    def test_non_string_list_items_raise_config_error(self):
        with self.assertRaises(config.ConfigError):
            self._load("test_globs = [1, 2]\n")

    def test_valid_lists_load_unchanged(self):
        cfg = self._load(
            'test_globs = ["e2e/**", "spec/*"]\n'
            '[gate]\nallow = ["proven", "Exempt"]\n'
            '[tamper]\nallow = ["tests/legacy/*"]\n'
        )
        self.assertEqual(cfg.test_globs, ["e2e/**", "spec/*"])
        self.assertEqual(cfg.gate_allow, ["PROVEN", "EXEMPT"])
        self.assertEqual(cfg.tamper_allow, ["tests/legacy/*"])


if __name__ == "__main__":
    unittest.main()
