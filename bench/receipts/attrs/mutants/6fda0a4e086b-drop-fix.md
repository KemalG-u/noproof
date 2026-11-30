### noproof: NO-PROOF

Base `53e632c521` -> head `ecae110d8a` | runner `pytest` | 1.88 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 60 passing, 7 failing |

> tests-only change and the tests do not pass: tests.test_converters.TestConverter::test_pickle[False-False], tests.test_converters.TestConverter::test_pickle[False-True], tests.test_converters.TestConverter::test_pickle[True-False], tests.test_converters.TestConverter::test_pickle[True-True], tests.test_converters.TestConverter::test_works_as_adapter

Replay: `noproof replay bench/receipts/attrs/mutants/6fda0a4e086b-drop-fix.json`

<sub>noproof 0.1.0 | tree `5781e6d5eaa5` | sha256:177815563051</sub>
