### noproof: NO-PROOF

Base `bb695aaecd` -> head `b8c890aa72` | runner `pytest` | 1.63 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 667 passing, 9 failing |

> tests-only change and the tests do not pass: tests.test_options::test_missing_envvar_sequence[-'--units'], tests.test_options::test_missing_envvar_sequence[envvar1-'--units' (env var: 'UNITS')], tests.test_options::test_missing_envvar_sequence[envvar2-'--units' (env var: 'WEATHER_UNITS', 'UNITS')], tests.test_options::test_missing_envvar_sequence[envvar3-'--units' (env var: 'WEATHER_UNITS', 'UNITS')], tests.test_options::test_missing_envvar_sequence[envvar4-'--units']

Replay: `noproof replay bench/receipts/click/mutants/c53d3732b98c-drop-fix.json`

<sub>noproof 0.1.0 | tree `34ef8a074af6` | sha256:7d7e4c538576</sub>
