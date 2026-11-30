### noproof: NO-PROOF

Base `b7d12b6b15` -> head `8cc3a64fa6` | runner `pytest` | 9.2 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 22 passing |
| Green | head | 22 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 825 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/jinja/8cc3a64fa6cb.json`

<sub>noproof 0.1.0 | tree `c5ac617a4098` | sha256:1be7947d7605</sub>
