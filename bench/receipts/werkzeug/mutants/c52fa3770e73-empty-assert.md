### noproof: NO-PROOF

Base `d5b454ac13` -> head `bf3bea3610` | runner `pytest` | 27.48 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 103 passing |
| Green | head | 103 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 884 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/c52fa3770e73-empty-assert.json`

<sub>noproof 0.1.0 | tree `0c34e19ec498` | sha256:1f704693d2a0</sub>
