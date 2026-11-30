### noproof: NO-PROOF

Base `d8f2d588d7` -> head `c165762100` | runner `go` | 4.64 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 482 passing, 2 failing |

> tests-only change and the tests do not pass: github.com/gin-gonic/gin::TestIssue4818_skippedNodesOverflow_Panic, github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/3b08cd7235bd-drop-fix.json`

<sub>noproof 0.1.0 | tree `c9aa8ce394e5` | sha256:ec03d01e1f32</sub>
