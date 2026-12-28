### noproof: NO-PROOF

Base `0a5617f0d7` -> head `91128db43b` | runner `pytest` | 2.75 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 251 passing, 4 failing |

> tests-only change and the tests do not pass: pint.testsuite.test_numpy.TestNumpyUnclassified::test_setitem_nan[0-value1-True-expected1], pint.testsuite.test_numpy.TestNumpyUnclassified::test_setitem_nan[key0-value0-True-expected0], pint.testsuite.test_numpy.TestNumpyUnclassified::test_setitem_nan[key2-value2-True-expected2], pint.testsuite.test_numpy.TestNumpyUnclassified::test_setitem_nan_shape_mismatch

Replay: `noproof replay bench/receipts/pint/mutants/c810b9fbfcb1-drop-fix.json`

<sub>noproof 0.1.0 | tree `cd6e9ba388d4` | sha256:bf2d976a0efe</sub>
