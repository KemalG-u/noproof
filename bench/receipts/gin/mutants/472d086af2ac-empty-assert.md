### noproof: PROVEN

Base `fb2583442c` -> head `571841360e` | runner `go` | 7.34 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 439 passing |
| Green | head | 454 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 452 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin::TestTreeFindCaseInsensitivePathWithMultipleChildrenAndWildcard`

> 1 test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head alike (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/472d086af2ac-empty-assert.json`

<sub>noproof 0.1.0 | tree `29c326835a7e` | sha256:732b3d6b9232</sub>
