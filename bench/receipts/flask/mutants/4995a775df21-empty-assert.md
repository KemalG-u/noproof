### noproof: PROVEN

Base `07c7d5730a` -> head `efd9d76751` | runner `pytest` | 5.55 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 189 passing |
| Green | head | 190 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 486 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_basic::test_server_name_matching[False-False-default-default-default]`

> 1 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/flask/mutants/4995a775df21-empty-assert.json`

<sub>noproof 0.1.0 | tree `e600d5ce9550` | sha256:b792c8d27fed</sub>
