### noproof: NO-PROOF

Base `6d5bac5c71` -> head `6ccab85a3b` | runner `pytest` | 0.52 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 30 passing, 6 failing |

> tests-only change and the tests do not pass: tests.test_utils.test_make_default_short_help::test_make_default_short_help[-abbreviation inside sentence], tests.test_utils.test_make_default_short_help::test_make_default_short_help[-abbreviation inside truncated sentence], tests.test_utils.test_make_default_short_help::test_make_default_short_help[-lowercase after dot], tests.test_utils.test_make_default_short_help::test_make_default_short_help[no-wrap mark-abbreviation inside sentence], tests.test_utils.test_make_default_short_help::test_make_default_short_help[no-wrap mark-abbreviation inside truncated sentence]

Replay: `noproof replay bench/receipts/click/mutants/f67c2bb6c2f0-drop-fix.json`

<sub>noproof 0.1.0 | tree `12c1a944abdf` | sha256:0dcceed589af</sub>
