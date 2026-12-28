### noproof: NO-PROOF

Base `801ebfa076` -> head `d9aa76c829` | runner `pytest` | 298.19 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 16 passing |
| Green | head | 16 passing, 0 failing |
| Regression | base vs head, `networkx` | 0 newly failing of 9521 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/networkx/mutants/a1d92c16e7bd-empty-assert.json`

<sub>noproof 0.1.0 | tree `f44255df5c7e` | sha256:a0b11178d3f3</sub>
