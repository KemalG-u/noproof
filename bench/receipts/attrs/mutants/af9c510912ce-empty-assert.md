### noproof: NO-PROOF

Base `ab7f8b2f4c` -> head `e51f548d79` | runner `pytest` | 23.51 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 163 passing |
| Green | head | 163 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 1373 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/attrs/mutants/af9c510912ce-empty-assert.json`

<sub>noproof 0.1.0 | tree `5888579e07e9` | sha256:1f69cd12cf4f</sub>
