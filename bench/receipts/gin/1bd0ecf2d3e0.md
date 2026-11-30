### noproof: NO-PROOF

Base `3b08cd7235` -> head `1bd0ecf2d3` | runner `go` | 10.32 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 484 passing |
| Green | head | 484 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 483 passing on base |

> changed tests fail on head (the fix does not make them pass): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/1bd0ecf2d3e0.json`

<sub>noproof 0.1.0 | tree `f3b5221766f5` | sha256:6534b5b39de4</sub>
