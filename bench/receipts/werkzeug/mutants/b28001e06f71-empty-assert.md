### noproof: NO-PROOF

Base `8556654833` -> head `a518a8f168` | runner `pytest` | 14.02 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 101 passing |
| Green | head | 101 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 880 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/b28001e06f71-empty-assert.json`

<sub>noproof 0.1.0 | tree `ad54155ae8d5` | sha256:5d27e3e172f7</sub>
