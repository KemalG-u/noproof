### noproof: NO-PROOF

Base `5eba2c87f3` -> head `fdfcede2ad` | runner `pytest` | 288.55 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 580 passing |
| Green | head | 580 passing, 0 failing |
| Regression | base vs head, `pint` | 0 newly failing of 2809 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/pint/mutants/12b327b1f55f-empty-assert.json`

<sub>noproof 0.1.0 | tree `97ff7e4e9c2d` | sha256:5311a3238f17</sub>
