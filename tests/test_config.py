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


if __name__ == "__main__":
    unittest.main()
