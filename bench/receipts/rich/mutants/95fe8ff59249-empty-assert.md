### noproof: NO-PROOF

Base `4d6d631a3d` -> head `08903c5251` | runner `pytest` | 11.63 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 8 passing |
| Green | head | 8 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 855 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/rich/mutants/95fe8ff59249-empty-assert.json`

<sub>noproof 0.1.0 | tree `9833238ef83a` | sha256:777b59abe8eb</sub>
