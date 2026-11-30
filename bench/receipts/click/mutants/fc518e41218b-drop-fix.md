### noproof: NO-PROOF

Base `08a7bc6d2a` -> head `d029a77b2c` | runner `pytest` | 0.68 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 3 passing, 5 failing |

> tests-only change and the tests do not pass: tests.test_abort_interrupt::test_interrupt_while_exiting_after_success, tests.test_abort_interrupt::test_interrupt_while_reporting_abort[body-1], tests.test_abort_interrupt::test_interrupt_while_reporting_abort[body-2], tests.test_abort_interrupt::test_interrupt_while_reporting_abort[prompt-1], tests.test_abort_interrupt::test_interrupt_while_reporting_error

Replay: `noproof replay bench/receipts/click/mutants/fc518e41218b-drop-fix.json`

<sub>noproof 0.1.0 | tree `ed5b5898fa08` | sha256:7013432bb185</sub>
