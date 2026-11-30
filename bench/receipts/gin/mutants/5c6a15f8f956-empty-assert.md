### noproof: PROVEN

Base `bc141b4dbf` -> head `dc518ba166` | runner `go` | 7.61 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 514 passing |
| Green | head | 525 passing, 1 failing |
| Regression | base vs head, `. ./render` | 0 newly failing of 519 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin/render::TestRenderHTMLWithoutTemplate`

> 1 test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head alike (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/5c6a15f8f956-empty-assert.json`

<sub>noproof 0.1.0 | tree `da4ad0890aa1` | sha256:c8ad7e51940a</sub>
