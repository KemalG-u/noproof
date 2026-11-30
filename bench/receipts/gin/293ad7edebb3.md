### noproof: NO-PROOF

Base `2e4d4f3896` -> head `293ad7edeb` | runner `go` | 649.29 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 73 passing |
| Green | head | 462 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 249 passing on base |

> changed tests fail on head (the fix does not make them pass): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/293ad7edebb3.json`

<sub>noproof 0.1.0 | tree `3eb2c6509c6e` | sha256:77d49efa9b4b</sub>
