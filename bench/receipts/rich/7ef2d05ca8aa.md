### noproof: NO-PROOF

Base `19c67b9a34` -> head `7ef2d05ca8` | runner `pytest` | 45.11 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 7 passing |
| Green | head | 7 passing, 1 failing |
| Regression | base vs head, `tests` | 0 newly failing of 948 passing on base |

> changed tests fail on head (the fix does not make them pass): test_markdown::test_inline_code_in_table_cells

Replay: `noproof replay bench/receipts/rich/7ef2d05ca8aa.json`

<sub>noproof 0.1.0 | tree `4981729a4430` | sha256:703c80f3e0cf</sub>
