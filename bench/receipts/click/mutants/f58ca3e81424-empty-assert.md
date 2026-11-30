### noproof: PROVEN

Base `420c8fb44e` -> head `b4bfb6ac1f` | runner `pytest` | 36.81 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 9 passing |
| Green | head | 10 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1991 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_utils.test_sentinel::test_parameter_duplication[pickle]`

> 1 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/click/mutants/f58ca3e81424-empty-assert.json`

<sub>noproof 0.1.0 | tree `ac6fa3a970a9` | sha256:ecc1b29a4ef0</sub>
