### noproof: NO-PROOF

Base `21cdbfd4a4` -> head `bb7017f8c6` | runner `go` | 22.71 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 1615 passing |
| Green | head | 1615 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 1611 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/cli/mutants/adb11e5fb018-empty-assert.json`

<sub>noproof 0.1.0 | tree `81e3065329a1` | sha256:85dec39fbebc</sub>
