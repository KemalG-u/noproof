### noproof: NO-PROOF

Base `2e4d4f3896` -> head `67e8b00389` | runner `go` | 2.54 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 460 passing, 3 failing |

> tests-only change and the tests do not pass: github.com/gin-gonic/gin::TestContextCopyCopiesAccepted, github.com/gin-gonic/gin::TestContextCopyCopiesErrors, github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/293ad7edebb3-drop-fix.json`

<sub>noproof 0.1.0 | tree `d412ae32b454` | sha256:a551f33c2e17</sub>
