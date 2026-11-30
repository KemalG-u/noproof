### noproof: PROVEN

Base `8d0468f728` -> head `69023813c9` | runner `go` | 13.35 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 458 passing |
| Green | head | 459 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 459 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin::TestResponseWriterHijack`

> 1 changed test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head in the same way (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/d75fcd4c9ab2-empty-assert.json`

<sub>noproof 0.1.0 | tree `d65b613ed04a` | sha256:606d51059780</sub>
