### noproof: NO-PROOF

Base `94caa57142` -> head `d43833997f` | runner `pytest` | 29.85 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 264 passing |
| Green | head | 264 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1340 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/attrs/mutants/937b1e232803-empty-assert.json`

<sub>noproof 0.1.0 | tree `1e311074d5a1` | sha256:678f83242983</sub>
