### noproof: NO-PROOF

Base `d854bb40d9` -> head `be9b8789b1` | runner `go` | 18.41 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 1637 passing |
| Green | head | 1637 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 1636 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/cli/mutants/ca8f45a916f9-empty-assert.json`

<sub>noproof 0.1.0 | tree `fbb48caf0eed` | sha256:5f9f230fc4f8</sub>
