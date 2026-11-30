### noproof: NO-PROOF

Base `ba8847a466` -> head `33467dd129` | runner `pytest` | 14.55 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 27 passing |
| Green | head | 27 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 892 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/jinja/mutants/7232b8246200-empty-assert.json`

<sub>noproof 0.1.0 | tree `551d83ae22dc` | sha256:c576febd566f</sub>
