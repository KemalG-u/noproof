### noproof: NO-PROOF

Base `ab7f8b2f4c` -> head `c922b78c93` | runner `pytest` | 27.98 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 163 passing |
| Green | head | 163 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1373 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/attrs/mutants/af9c510912ce-empty-assert.json`

<sub>noproof 0.1.0 | tree `5297a0f12885` | sha256:d9af35b43b87</sub>
