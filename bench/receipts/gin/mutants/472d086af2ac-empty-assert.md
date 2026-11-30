### noproof: PROVEN

Base `fb2583442c` -> head `ec7f35df7b` | runner `go` | 17.71 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 3 failing, 452 passing |
| Green | head | 454 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 452 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin::TestTreeFindCaseInsensitivePathWildcardParamAndStaticChild`
- `github.com/gin-gonic/gin::TestTreeFindCaseInsensitivePathWithMultipleChildrenAndWildcard`

> 2 changed test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head in the same way (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/472d086af2ac-empty-assert.json`

<sub>noproof 0.1.0 | tree `29c326835a7e` | sha256:4674ad16c393</sub>
