### noproof: PROVEN

Base `dbf85f6104` -> head `bd7881dfc6` | runner `go` | 5.85 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 219 passing |
| Green | head | 220 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 218 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/spf13/cobra::TestChildFlagShadowsParentPersistentFlag`

> 1 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/cobra/mutants/22b617914c88-empty-assert.json`

<sub>noproof 0.1.0 | tree `e149450e2d7f` | sha256:6b933914e44b</sub>
