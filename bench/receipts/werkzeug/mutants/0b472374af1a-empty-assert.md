### noproof: NO-PROOF

Base `f516c4005c` -> head `b6556d5e0d` | runner `pytest` | 32.21 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 117 passing |
| Green | head | 117 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 900 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/0b472374af1a-empty-assert.json`

<sub>noproof 0.1.0 | tree `b368c7b20f58` | sha256:08a45c2b80a8</sub>
