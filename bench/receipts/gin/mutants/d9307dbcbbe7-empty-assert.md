### noproof: NO-PROOF

Base `da1e108614` -> head `a3ab13c010` | runner `go` | 11.55 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 468 passing |
| Green | head | 468 passing, 1 failing |
| Regression | base vs head, `.` | 1 newly failing of 468 passing on base |

> regression: tests that pass on base (or fail differently there) fail on head: github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/d9307dbcbbe7-empty-assert.json`

<sub>noproof 0.1.0 | tree `fe9aa72d4c42` | sha256:bdc8fa5eb8c8</sub>
