### noproof: PROVEN

Base `da1e108614` -> head `d9307dbcbb` | runner `go` | 13.37 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 467 passing |
| Green | head | 469 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 467 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/gin-gonic/gin::TestSaveUploadedFileToExistingDir`

> 1 changed test(s) fail before the fix and pass after it; no regressions
> 1 untouched test(s) also flip from fail to pass (not counted as proof): github.com/gin-gonic/gin::TestUnixSocket

Replay: `noproof replay bench/receipts/gin/d9307dbcbbe7.json`

<sub>noproof 0.1.0 | tree `164fff679aed` | sha256:ec976e2c2a44</sub>
