### noproof: PROVEN

Base `3ba5fe0d7a` -> head `b8f9f19b31` | runner `pytest` | 16.43 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 35 passing |
| Green | head | 36 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 831 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_urlparse::test_urlparse_ipv4_like_host`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/httpx/mutants/e63b6594f286-empty-assert.json`

<sub>noproof 0.1.0 | tree `21a30b7bab77` | sha256:aa2a3c8bb2a8</sub>
