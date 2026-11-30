### noproof: PROVEN

Base `514fc6b3e8` -> head `de8429ffda` | runner `pytest` | 9.25 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 25 passing |
| Green | head | 26 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 491 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_testing::test_session_transaction_ipv6`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/flask/de8429ffda8c.json`

<sub>noproof 0.1.0 | tree `e6badf485959` | sha256:8ad0270a52d3</sub>
