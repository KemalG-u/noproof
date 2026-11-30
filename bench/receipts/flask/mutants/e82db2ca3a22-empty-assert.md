### noproof: NO-PROOF

Base `d3b78fd18a` -> head `80fea87329` | runner `pytest` | 6.25 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 265 passing |
| Green | head | 265 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 490 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/flask/mutants/e82db2ca3a22-empty-assert.json`

<sub>noproof 0.1.0 | tree `1a3faa0a56de` | sha256:be5faae4a51e</sub>
