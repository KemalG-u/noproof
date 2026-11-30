### noproof: NO-PROOF

Base `d1f60d68ac` -> head `891b69abe9` | runner `pytest` | 21.76 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 0 failing, 120 passing |
| Green | head | 120 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 939 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/werkzeug/mutants/afc4ea7b5e96-empty-assert.json`

<sub>noproof 0.1.0 | tree `056e09b29759` | sha256:89480afbec0a</sub>
