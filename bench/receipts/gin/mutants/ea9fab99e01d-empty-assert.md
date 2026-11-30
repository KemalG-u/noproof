### noproof: PROVEN

Base `e8f24969d5` -> head `33a5df9cae` | runner `go` | 12.98 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 485 passing |
| Green | head | 486 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 485 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin::TestLateRouteRegistrationSkippedNodes`

> 1 changed test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head in the same way (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/ea9fab99e01d-empty-assert.json`

<sub>noproof 0.1.0 | tree `057a96d7ac67` | sha256:fe775e6111db</sub>
