### noproof: PROVEN

Base `4e5bdca7f8` -> head `72e0845729` | runner `pytest` | 9.17 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 59 passing |
| Green | head | 60 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 875 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_test::test_client_response_wrapper`

> 1 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/werkzeug/mutants/7ab3823fb620-empty-assert.json`

<sub>noproof 0.1.0 | tree `cf5bf00a119a` | sha256:afb6b777dd2f</sub>
