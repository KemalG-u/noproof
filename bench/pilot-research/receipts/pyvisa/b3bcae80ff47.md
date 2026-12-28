### noproof: NO-PROOF

Base `908d867447` -> head `b3bcae80ff` | runner `pytest` | 6.86 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 28 passing |
| Green | head | 28 passing, 1 failing |
| Regression | base vs head, `pyvisa` | 0 newly failing of 122 passing on base |

> changed tests already pass without the fix: the test never shows the bug

Replay: `noproof replay bench/receipts/pyvisa/b3bcae80ff47.json`

<sub>noproof 0.1.0 | tree `b847d51baffb` | sha256:bed11340cae9</sub>
