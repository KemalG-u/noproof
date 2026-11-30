### noproof: NO-PROOF

Base `bc141b4dbf` -> head `1abe2af223` | runner `go` | 4.18 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 519 passing, 7 failing |

> tests-only change and the tests do not pass: github.com/gin-gonic/gin/render::TestRenderHTMLWithoutTemplate, github.com/gin-gonic/gin::TestContextRenderHTMLWithoutRenderer, github.com/gin-gonic/gin::TestContextRenderHTMLWithoutRenderer/body_allowed, github.com/gin-gonic/gin::TestContextRenderHTMLWithoutRenderer/head, github.com/gin-gonic/gin::TestContextRenderHTMLWithoutRenderer/no_content

Replay: `noproof replay bench/receipts/gin/mutants/5c6a15f8f956-drop-fix.json`

<sub>noproof 0.1.0 | tree `dd459aa1657f` | sha256:1e92c7ed7557</sub>
