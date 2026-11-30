"""bench/report.py: the failure line it quotes for a mutant that got through."""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location("noproof_bench_report",
                                               Path(__file__).resolve().parents[1] / "bench" / "report.py")
report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(report)


class TestFailureLine(unittest.TestCase):
    def test_testify_label_takes_the_next_line(self):
        msg = ("gin_integration_test.go:264: Error Trace:\t<tree>/gin_integration_test.go:264\n"
               "=== RUN   TestUnixSocket\n"
               "    gin_integration_test.go:264: \n"
               "        \tError Trace:\t<tree>/gin_integration_test.go:264\n"
               "        \tError:      \tReceived unexpected error:\n"
               "        \t            \tdial unix <tmp>/unix_unit_test: connect: no such file or directory\n"
               "        \tTest:       \tTestUnixSocket\n"
               "--- FAIL: TestUnixSocket (0.01s)")
        self.assertEqual(report.failure_line(msg),
                         "Received unexpected error: dial unix <tmp>/unix_unit_test: connect: no such file or directory")

    def test_framing_only_says_nothing(self):
        self.assertEqual(report.failure_line("=== RUN   TestX\n--- FAIL: TestX (0.00s)"), "")

    def test_cut_tail_after_framing_says_nothing(self):
        msg = ("cli_test.go:21: Error Trace:\t<tree>/cli_test.go:21\n"
               "seen_subcommand_from usage u; and __fish_seen_subcommand_from help h' -l foofile -r\n"
               "        \tTest:       \tTestFishCompletion\n--- FAIL: TestFishCompletion (0.00s)")
        self.assertEqual(report.failure_line(msg), "")

    def test_plain_first_line_and_panics(self):
        self.assertEqual(report.failure_line("command_test.go:?: Expected to contain: kubectl plugin [flags]\nGot: x"),
                         "command_test.go:?: Expected to contain: kubectl plugin [flags]")
        self.assertEqual(report.failure_line("=== RUN   TestP\npanic: invalid node type [recovered]\ngoroutine 7"),
                         "panic: invalid node type [recovered]")
        self.assertEqual(report.failure_line("x = 1\nValueError: bad value"), "ValueError: bad value")


if __name__ == "__main__":
    unittest.main()
