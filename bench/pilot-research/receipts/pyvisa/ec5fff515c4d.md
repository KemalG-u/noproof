### noproof: ENV-ERROR

Base `01f8d3e789` -> head `ec5fff515c` | runner `pytest` | 1.23 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 2 failing, 0 passing |
| Green | head | 0 passing, 2 failing |
| Regression | base vs head, `pyvisa` | 0 newly failing of 0 passing on base |

> changed tests cannot load on base or head (import); missing dependency? pyvisa.testsuite.test_env_var_handling::(collect), pyvisa.testsuite.test_util::(collect)

Replay: `noproof replay bench/receipts/pyvisa/ec5fff515c4d.json`

<sub>noproof 0.1.0 | tree `528c490c072c` | sha256:8736d34edc02</sub>
