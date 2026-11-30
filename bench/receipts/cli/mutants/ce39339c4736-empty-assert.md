### noproof: NO-PROOF

Base `7b834860b8` -> head `1a2f145dc0` | runner `go` | 19.04 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 1620 passing |
| Green | head | 1620 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 1620 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/cli/mutants/ce39339c4736-empty-assert.json`

<sub>noproof 0.1.0 | tree `61ab9d501102` | sha256:24baf8c2c111</sub>
