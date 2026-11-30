### noproof: NO-PROOF

Base `514fc6b3e8` -> head `276e5eeaee` | runner `pytest` | 14.01 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 26 passing |
| Green | head | 26 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 491 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/flask/mutants/de8429ffda8c-empty-assert.json`

<sub>noproof 0.1.0 | tree `05cca40c0066` | sha256:cb114a2e7a47</sub>
