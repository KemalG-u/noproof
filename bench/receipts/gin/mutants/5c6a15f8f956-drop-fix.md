### noproof: NO-PROOF

Base `bc141b4dbf` -> head `42cd256bbb` | runner `go` | 2.4 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 509 passing, 7 failing |

> tests-only change and the tests do not pass: github.com/gin-gonic/gin/render::TestRenderHTMLWithoutTemplate, github.com/gin-gonic/gin::TestContextRenderHTMLWithoutRenderer, github.com/gin-gonic/gin::TestContextRenderHTMLWithoutRenderer/body_allowed, github.com/gin-gonic/gin::TestContextRenderHTMLWithoutRenderer/head, github.com/gin-gonic/gin::TestContextRenderHTMLWithoutRenderer/no_content

Replay: `noproof replay bench/receipts/gin/mutants/5c6a15f8f956-drop-fix.json`

<sub>noproof 0.1.0 | tree `dd459aa1657f` | sha256:72c6277ae352</sub>
