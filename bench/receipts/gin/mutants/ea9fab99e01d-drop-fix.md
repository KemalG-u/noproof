### noproof: NO-PROOF

Base `e8f24969d5` -> head `99d041517a` | runner `go` | 3.85 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 485 passing, 2 failing |

> tests-only change and the tests do not pass: github.com/gin-gonic/gin::TestLateRouteRegistrationSkippedNodes, github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/ea9fab99e01d-drop-fix.json`

<sub>noproof 0.1.0 | tree `cf6216c85fa7` | sha256:fcbca0cd6b12</sub>
