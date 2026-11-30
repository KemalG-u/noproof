### noproof: PROVEN

Base `d8f2d588d7` -> head `6c4ac62db7` | runner `go` | 7.85 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 442 passing |
| Green | head | 483 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 480 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin::TestIssue4818_skippedNodesOverflow_Panic`

> 1 test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head alike (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/3b08cd7235bd-empty-assert.json`

<sub>noproof 0.1.0 | tree `e34a88b15188` | sha256:1f900d27487f</sub>
