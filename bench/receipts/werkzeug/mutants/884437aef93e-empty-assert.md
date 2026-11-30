### noproof: NO-PROOF

Base `1b00618e78` -> head `c02c169f74` | runner `pytest` | 26.01 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 150 passing |
| Green | head | 150 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 992 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/884437aef93e-empty-assert.json`

<sub>noproof 0.1.0 | tree `08f57bd6acb8` | sha256:47ddf6b4f680</sub>
