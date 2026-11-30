### noproof: NO-PROOF

Base `882c15e646` -> head `18f2c1fe5c` | runner `go` | 13.91 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 60 passing |
| Green | head | 60 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 60 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/chi/mutants/6ceb498b221e-empty-assert.json`

<sub>noproof 0.1.0 | tree `d4719c8b6ff2` | sha256:16cab85860c9</sub>
