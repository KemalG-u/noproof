### noproof: NO-PROOF

Base `da1e108614` -> head `d9307dbcbb` | runner `go` | 12.02 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 467 passing |
| Green | head | 468 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 467 passing on base |

> changed tests fail on head (the fix does not make them pass): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/d9307dbcbbe7.json`

<sub>noproof 0.1.0 | tree `164fff679aed` | sha256:270392c1f1f0</sub>
