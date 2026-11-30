### noproof: NO-PROOF

Base `ca51b4532a` -> head `8666b672be` | runner `pytest` | 21.97 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 8 passing |
| Green | head | 8 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 849 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/httpx/mutants/99cba6ac642b-empty-assert.json`

<sub>noproof 0.1.0 | tree `2ec94c59b615` | sha256:d22499547298</sub>
