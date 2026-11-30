### noproof: NO-PROOF

Base `f516c4005c` -> head `f54ca81ce7` | runner `pytest` | 11.85 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 117 passing |
| Green | head | 117 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 876 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/0b472374af1a-empty-assert.json`

<sub>noproof 0.1.0 | tree `1277b85353e8` | sha256:8110a155b526</sub>
