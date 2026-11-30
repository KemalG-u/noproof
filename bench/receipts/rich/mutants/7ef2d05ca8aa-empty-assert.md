### noproof: NO-PROOF

Base `19c67b9a34` -> head `141f423f61` | runner `pytest` | 12.19 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 8 passing |
| Green | head | 8 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 955 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/rich/mutants/7ef2d05ca8aa-empty-assert.json`

<sub>noproof 0.1.0 | tree `40fb75636530` | sha256:22001277a883</sub>
