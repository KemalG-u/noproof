### noproof: NO-PROOF

Base `adf2bb21e5` -> head `6a5f0665a1` | runner `go` | 29.57 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 1610 passing |
| Green | head | 1610 passing, 1 failing |
| Regression | base vs head, `.` | 0 newly failing of 1610 passing on base |

> changed tests fail on head (the fix does not make them pass): github.com/urfave/cli/v3::TestExtFlagResetOnRerun

Replay: `noproof replay bench/receipts/cli/mutants/21cdbfd4a43c-empty-assert.json`

<sub>noproof 0.1.0 | tree `4fe4da06f5dd` | sha256:ce4551622af6</sub>
