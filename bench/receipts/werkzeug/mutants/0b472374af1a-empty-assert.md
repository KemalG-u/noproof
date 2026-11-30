### noproof: NO-PROOF

Base `f516c4005c` -> head `2f3b314f25` | runner `pytest` | 30.09 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 117 passing |
| Green | head | 117 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 899 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/0b472374af1a-empty-assert.json`

<sub>noproof 0.1.0 | tree `b368c7b20f58` | sha256:d1e96f263101</sub>
