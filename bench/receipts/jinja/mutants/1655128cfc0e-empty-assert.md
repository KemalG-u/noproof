### noproof: PROVEN

Base `079e8312c3` -> head `93ed1b1476` | runner `pytest` | 15.31 s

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

> 9 test(s) fail before the fix and pass after it; no regressions

Replay: `noproof replay bench/receipts/jinja/mutants/1655128cfc0e-empty-assert.json`

<sub>noproof 0.1.0 | tree `3ee2befbd117` | sha256:70fb677d5f2e</sub>
