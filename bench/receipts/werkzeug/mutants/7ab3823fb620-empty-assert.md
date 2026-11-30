### noproof: PROVEN

Base `4e5bdca7f8` -> head `69d2944775` | runner `pytest` | 28.12 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 59 passing |
| Green | head | 60 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 898 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_test::test_client_response_wrapper`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/werkzeug/mutants/7ab3823fb620-empty-assert.json`

<sub>noproof 0.1.0 | tree `58af92538b2f` | sha256:f21d47384fca</sub>
