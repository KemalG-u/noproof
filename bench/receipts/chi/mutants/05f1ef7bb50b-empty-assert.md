### noproof: NO-PROOF

Base `6eb35881c0` -> head `3c06099f3b` | runner `go` | 108.76 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 92 passing |
| Green | head | 92 passing, 0 failing |
| Regression | base vs head, `./middleware` | 0 newly failing of 75 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/chi/mutants/05f1ef7bb50b-empty-assert.json`

<sub>noproof 0.1.0 | tree `0b80d0367fb1` | sha256:2f070814988c</sub>
