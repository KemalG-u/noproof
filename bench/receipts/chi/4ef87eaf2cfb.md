### noproof: PROVEN

Base `a54874f0e2` -> head `4ef87eaf2c` | runner `go` | 134.23 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 92 passing |
| Green | head | 93 passing, 0 failing |
| Regression | base vs head, `./middleware` | 0 newly failing of 92 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/go-chi/chi/v5/middleware::TestHttpFancyWriterReadFromByteCountWithTee`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/chi/4ef87eaf2cfb.json`

<sub>noproof 0.1.0 | tree `46c78a70c33c` | sha256:68aac940fcad</sub>
