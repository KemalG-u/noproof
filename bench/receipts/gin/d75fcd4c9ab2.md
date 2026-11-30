### noproof: NO-PROOF

Base `8d0468f728` -> head `d75fcd4c9a` | runner `go` | 722.63 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 372 passing |
| Green | head | 459 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 249 passing on base |

> changed tests fail on head (the fix does not make them pass): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/d75fcd4c9ab2.json`

<sub>noproof 0.1.0 | tree `412047d17052` | sha256:285aec4b47c8</sub>
