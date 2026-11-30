### noproof: ENV-ERROR

Base `3712c7b245` -> head `352189bee7` | runner `pytest` | 8.54 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 1 failing, 0 passing |
| Green | head | 0 passing, 1 failing |
| Regression | base vs head, `tests` | 0 newly failing of 902 passing on base |

> changed tests cannot load on base or head (import); missing dependency? tests.test_test::(collect)

Replay: `noproof replay bench/receipts/werkzeug/mutants/a3a313a3a65d-empty-assert.json`

<sub>noproof 0.1.0 | tree `1ed8e229aae4` | sha256:1425f85b8183</sub>
