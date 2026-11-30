### noproof: PROVEN

Base `07c7d5730a` -> head `c712d4c626` | runner `pytest` | 7.45 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 189 passing |
| Green | head | 190 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 486 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_basic::test_server_name_matching[False-False-default-default-default]`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/flask/mutants/4995a775df21-empty-assert.json`

<sub>noproof 0.1.0 | tree `c8b894bfb695` | sha256:5bab7e37d3c0</sub>
