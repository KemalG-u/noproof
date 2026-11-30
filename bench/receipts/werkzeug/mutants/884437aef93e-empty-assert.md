### noproof: NO-PROOF

Base `1b00618e78` -> head `22b6324a0a` | runner `pytest` | 24.66 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 150 passing |
| Green | head | 150 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 992 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/884437aef93e-empty-assert.json`

<sub>noproof 0.1.0 | tree `a0cbd6cdfb3c` | sha256:76ec95f691f5</sub>
