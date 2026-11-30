### noproof: NO-PROOF

Base `d8f2d588d7` -> head `c5d0344c8c` | runner `go` | 3.26 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 482 passing, 2 failing |

> tests-only change and the tests do not pass: github.com/gin-gonic/gin::TestIssue4818_skippedNodesOverflow_Panic, github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/3b08cd7235bd-drop-fix.json`

<sub>noproof 0.1.0 | tree `c9aa8ce394e5` | sha256:e9b36b0ebf12</sub>
