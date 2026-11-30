### noproof: PROVEN

Base `293ad7edeb` -> head `16ca486c87` | runner `go` | 11.19 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 4 failing, 462 passing |
| Green | head | 465 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 462 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin::TestPanicInHandlerRecordsError`
- `github.com/gin-gonic/gin::TestPanicInHandlerRecordsError/error_panic`
- `github.com/gin-gonic/gin::TestPanicInHandlerRecordsError/string_panic`

> 3 changed test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head in the same way (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/4a3eb31fb15b-empty-assert.json`

<sub>noproof 0.1.0 | tree `a20751691939` | sha256:e43039e357c9</sub>
