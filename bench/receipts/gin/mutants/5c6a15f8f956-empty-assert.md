### noproof: NO-PROOF

Base `bc141b4dbf` -> head `ec112d2e64` | runner `go` | 17.9 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 525 passing |
| Green | head | 525 passing, 1 failing |
| Regression | base vs head, `. ./render` | 0 newly failing of 519 passing on base |

> tests that run with the changed test files fail on head, or fail differently than on base: github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/5c6a15f8f956-empty-assert.json`

<sub>noproof 0.1.0 | tree `da4ad0890aa1` | sha256:838e1f2e6af3</sub>
