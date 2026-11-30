### noproof: PROVEN

Base `d8f2d588d7` -> head `8760d0f0c9` | runner `go` | 10.99 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 482 passing |
| Green | head | 483 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 480 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin::TestIssue4818_skippedNodesOverflow_Panic`

> 1 changed test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head in the same way (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/3b08cd7235bd-empty-assert.json`

<sub>noproof 0.1.0 | tree `e34a88b15188` | sha256:dde5ad5e3d2a</sub>
