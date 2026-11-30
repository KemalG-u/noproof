### noproof: PROVEN

Base `2e4d4f3896` -> head `293ad7edeb` | runner `go` | 12.65 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 3 failing, 460 passing |
| Green | head | 462 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 459 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin::TestContextCopyCopiesAccepted`
- `github.com/gin-gonic/gin::TestContextCopyCopiesErrors`

> 2 changed test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head in the same way (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/293ad7edebb3.json`

<sub>noproof 0.1.0 | tree `3eb2c6509c6e` | sha256:7f83f5f99761</sub>
