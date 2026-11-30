### noproof: NO-PROOF

Base `fb2583442c` -> head `f7cb0bf0be` | runner `go` | 2.12 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 439 passing, 2 failing |

> tests-only change and the tests do not pass: github.com/gin-gonic/gin::TestTreeFindCaseInsensitivePathWithMultipleChildrenAndWildcard, github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/mutants/472d086af2ac-drop-fix.json`

<sub>noproof 0.1.0 | tree `c439519ae1e0` | sha256:2ff972bc611e</sub>
