### noproof: NO-PROOF

Base `514fc6b3e8` -> head `dbb1424dec` | runner `pytest` | 7.82 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 26 passing |
| Green | head | 26 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 491 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/flask/mutants/de8429ffda8c-empty-assert.json`

<sub>noproof 0.1.0 | tree `d6b277729188` | sha256:4113f3b0c965</sub>
