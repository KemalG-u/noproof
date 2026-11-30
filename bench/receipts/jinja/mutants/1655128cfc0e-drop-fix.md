### noproof: NO-PROOF

Base `079e8312c3` -> head `953830babe` | runner `pytest` | 0.94 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 115 passing, 9 failing |

> tests-only change and the tests do not pass: tests.test_async.TestAsyncForLoop::test_loop_errors[trio], tests.test_async::test_async_extend[trio], tests.test_async::test_basic_generate_async[trio], tests.test_async::test_blocks_generate_async[trio], tests.test_async::test_include_generate_async[trio]

Replay: `noproof replay bench/receipts/jinja/mutants/1655128cfc0e-drop-fix.json`

<sub>noproof 0.1.0 | tree `47e20eea56ae` | sha256:fa73a67f64ac</sub>
