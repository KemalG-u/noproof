### noproof: PROVEN

Base `2e4d4f3896` -> head `293ad7edeb` | runner `go` | 11.51 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 73 passing |
| Green | head | 462 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 459 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin::TestContextCopyCopiesErrors`

> 1 test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head alike (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/293ad7edebb3.json`

<sub>noproof 0.1.0 | tree `3eb2c6509c6e` | sha256:1ac6edc83f2b</sub>
