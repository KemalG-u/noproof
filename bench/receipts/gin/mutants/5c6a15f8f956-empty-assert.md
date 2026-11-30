### noproof: PROVEN

Base `bc141b4dbf` -> head `ada81a55e4` | runner `go` | 13.16 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 524 passing |
| Green | head | 525 passing, 1 failing |
| Regression | base vs head, `. ./render` | 0 newly failing of 519 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin/render::TestRenderHTMLWithoutTemplate`

> 1 changed test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) in the changed files fail on base and head in the same way (pre-existing, ignored): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/5c6a15f8f956-empty-assert.json`

<sub>noproof 0.1.0 | tree `da4ad0890aa1` | sha256:33b94d5adda9</sub>
