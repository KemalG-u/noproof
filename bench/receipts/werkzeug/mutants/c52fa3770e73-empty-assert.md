### noproof: NO-PROOF

Base `d5b454ac13` -> head `77d2ba9537` | runner `pytest` | 8.56 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 103 passing |
| Green | head | 103 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 861 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/c52fa3770e73-empty-assert.json`

<sub>noproof 0.1.0 | tree `73374b55ba64` | sha256:c8c5b77e33b8</sub>
