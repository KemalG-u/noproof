### noproof: NO-PROOF

Base `6eb35881c0` -> head `3364ddc158` | runner `go` | 107.33 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 92 passing |
| Green | head | 92 passing, 0 failing |
| Regression | base vs head, `./middleware` | 0 newly failing of 75 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/chi/mutants/05f1ef7bb50b-empty-assert.json`

<sub>noproof 0.1.0 | tree `0b80d0367fb1` | sha256:86f8971c7b5c</sub>
