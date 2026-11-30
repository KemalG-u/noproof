### noproof: NO-PROOF

Base `07861c800d` -> head `6505367b1e` | runner `go` | 1.73 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 164 passing |
| Green | head | 164 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 163 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/cobra/mutants/de187e874d1c-empty-assert.json`

<sub>noproof 0.1.0 | tree `d84ae883910c` | sha256:3cf64682bf68</sub>
