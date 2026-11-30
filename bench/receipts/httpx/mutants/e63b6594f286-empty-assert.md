### noproof: PROVEN

Base `3ba5fe0d7a` -> head `162f7d8317` | runner `pytest` | 13.01 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 35 passing |
| Green | head | 36 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 831 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_urlparse::test_urlparse_ipv4_like_host`

> 1 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/httpx/mutants/e63b6594f286-empty-assert.json`

<sub>noproof 0.1.0 | tree `9adf8e0df682` | sha256:0ca7fb7389cb</sub>
