### noproof: NO-PROOF

Base `7d7c4f15b8` -> head `bf13e4f20e` | runner `pytest` | 9.03 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 50 passing, 4 failing |

> tests-only change and the tests do not pass: tests.test_utils::test_get_environment_proxies[environment5-proxies5], tests.test_utils::test_get_environment_proxies[environment6-proxies6], tests.test_utils::test_get_environment_proxies[environment7-proxies7], tests.test_utils::test_get_environment_proxies[environment8-proxies8]

Replay: `noproof replay bench/receipts/httpx/mutants/15d09a3bbc20-drop-fix.json`

<sub>noproof 0.1.0 | tree `fa514df09614` | sha256:48de12508033</sub>
