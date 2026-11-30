### noproof: NO-PROOF

Base `916883afad` -> head `b82c0d6d18` | runner `pytest` | 11.15 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 93 passing |
| Green | head | 93 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1658 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/click/mutants/bec59289d8cf-empty-assert.json`

<sub>noproof 0.1.0 | tree `11260a097782` | sha256:8819e574b522</sub>
