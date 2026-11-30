### noproof: PROVEN

Base `079e8312c3` -> head `9dd5741808` | runner `pytest` | 6.88 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 9 failing, 115 passing |
| Green | head | 124 passing, 0 failing |
| Regression | base vs head, `tests` | 0 newly failing of 851 passing on base |

Tests that fail before the fix and pass after it:
- `tests.test_async.TestAsyncForLoop::test_loop_errors[trio]`
- `tests.test_async::test_async_extend[trio]`
- `tests.test_async::test_basic_generate_async[trio]`
- `tests.test_async::test_blocks_generate_async[trio]`
- `tests.test_async::test_include_generate_async[trio]`
- `tests.test_async_filters::test_custom_async_iteratable_filter[trio-<lambda>0]`
- `tests.test_async_filters::test_custom_async_iteratable_filter[trio-<lambda>1]`
- `tests.test_async_filters::test_first[trio-<lambda>0]`
- `tests.test_async_filters::test_first[trio-<lambda>1]`

> 9 changed test(s) fail before the fix and pass after it; no regressions
> 15 test id(s) from base run under a new id on head (cases were inserted and pytest's positional auto-id shifted, or the test gained a parameter whose cases all pass): tests.test_async.TestAsyncForLoop::test_loop_errors, tests.test_async.TestAsyncImports::test_exports, tests.test_async::test_async_blocks

Replay: `noproof replay bench/receipts/jinja/mutants/1655128cfc0e-empty-assert.json`

<sub>noproof 0.1.0 | tree `eeb20aa06395` | sha256:a40e22173736</sub>
