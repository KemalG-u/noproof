### noproof: NO-PROOF

Base `51dbd8977e` -> head `a3dce7bb64` | runner `pytest` | 12.76 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 479 passing |
| Green | head | 479 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 911 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/jinja/a3dce7bb64c9.json`

<sub>noproof 0.1.0 | tree `cca2db88624b` | sha256:d0cf9f48ed11</sub>
