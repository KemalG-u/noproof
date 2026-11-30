### noproof: NO-PROOF

Base `d8f2d588d7` -> head `4b220333e9` | runner `go` | 2.0 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 442 passing, 2 failing |

> tests-only change and the tests do not pass: github.com/gin-gonic/gin::TestIssue4818_skippedNodesOverflow_Panic, github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/3b08cd7235bd-drop-fix.json`

<sub>noproof 0.1.0 | tree `c9aa8ce394e5` | sha256:5df4df909fc0</sub>
