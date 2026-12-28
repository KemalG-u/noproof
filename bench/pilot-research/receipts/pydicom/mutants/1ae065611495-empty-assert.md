### noproof: NO-PROOF

Base `6c8881341b` -> head `82e7fd95e6` | runner `pytest` | 155.49 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 115 passing |
| Green | head | 115 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 3914 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/pydicom/mutants/1ae065611495-empty-assert.json`

<sub>noproof 0.1.0 | tree `ce5a09f9d0f7` | sha256:0acc92e33005</sub>
