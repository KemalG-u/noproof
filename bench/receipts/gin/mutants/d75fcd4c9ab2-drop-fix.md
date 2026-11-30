### noproof: NO-PROOF

Base `8d0468f728` -> head `ff1d6ac15c` | runner `go` | 2.4 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 372 passing, 2 failing |

> tests-only change and the tests do not pass: github.com/gin-gonic/gin::TestResponseWriterHijack, github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/d75fcd4c9ab2-drop-fix.json`

<sub>noproof 0.1.0 | tree `6e5685d1d3e6` | sha256:ccf7944c7a58</sub>
