### noproof: NO-PROOF

Base `e8f24969d5` -> head `ea9fab99e0` | runner `go` | 15.65 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 444 passing |
| Green | head | 486 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 485 passing on base |

> changed tests fail on head (the fix does not make them pass): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/ea9fab99e01d.json`

<sub>noproof 0.1.0 | tree `2bc67140e33a` | sha256:abba369a6a48</sub>
