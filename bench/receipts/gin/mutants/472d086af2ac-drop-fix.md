### noproof: NO-PROOF

Base `fb2583442c` -> head `54a2edc7f7` | runner `go` | 4.14 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 452 passing, 3 failing |

> tests-only change and the tests do not pass: github.com/gin-gonic/gin::TestTreeFindCaseInsensitivePathWildcardParamAndStaticChild, github.com/gin-gonic/gin::TestTreeFindCaseInsensitivePathWithMultipleChildrenAndWildcard, github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/472d086af2ac-drop-fix.json`

<sub>noproof 0.1.0 | tree `c439519ae1e0` | sha256:e75fbf2d18fa</sub>
