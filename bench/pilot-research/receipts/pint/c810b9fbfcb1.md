### noproof: PROVEN

Base `0a5617f0d7` -> head `c810b9fbfc` | runner `pytest` | 187.47 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 4 failing, 251 passing |
| Green | head | 255 passing, 0 failing |
| Regression | base vs head, `pint` | 0 newly failing of 2760 passing on base |

Tests that fail before the fix and pass after it:
- `pint.testsuite.test_numpy.TestNumpyUnclassified::test_setitem_nan[0-value1-True-expected1]`
- `pint.testsuite.test_numpy.TestNumpyUnclassified::test_setitem_nan[key0-value0-True-expected0]`
- `pint.testsuite.test_numpy.TestNumpyUnclassified::test_setitem_nan[key2-value2-True-expected2]`
- `pint.testsuite.test_numpy.TestNumpyUnclassified::test_setitem_nan_shape_mismatch`

> 4 changed test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/pint/c810b9fbfcb1.json`

<sub>noproof 0.1.0 | tree `0532eb5cd632` | sha256:6925d6271b84</sub>
