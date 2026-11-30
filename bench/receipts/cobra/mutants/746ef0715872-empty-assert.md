### noproof: NO-PROOF

Base `f2878bab8c` -> head `fa75de35b1` | runner `go` | 11.29 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 406 passing |
| Green | head | 406 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 405 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/cobra/mutants/746ef0715872-empty-assert.json`

<sub>noproof 0.1.0 | tree `16f929540536` | sha256:4f6bb8fd82fb</sub>
