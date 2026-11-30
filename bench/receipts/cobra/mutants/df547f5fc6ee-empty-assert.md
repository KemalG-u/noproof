### noproof: PROVEN

Base `e63925d321` -> head `6afd77323b` | runner `go` | 2.49 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 354 passing |
| Green | head | 355 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 355 passing on base |

Tests that fail before the fix and pass after it:
- `github.com/spf13/cobra::TestPlugin`

> 1 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/cobra/mutants/df547f5fc6ee-empty-assert.json`

<sub>noproof 0.1.0 | tree `b1b45f47fc83` | sha256:98c455fbcfb8</sub>
