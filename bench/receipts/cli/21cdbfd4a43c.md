### noproof: NO-PROOF

Base `adf2bb21e5` -> head `21cdbfd4a4` | runner `go` | 14.16 s

| Step | Tree | Result |
|---|---|---|
| Red | base + head's tests | 4 failing, 1607 passing |
| Green | head | 1611 passing, 0 failing |
| Regression | base vs head, `.` | 0 newly failing of 1610 passing on base |

> 1 test(s) that pass on base are gone on head while new tests appeared next to them (renamed or replaced; noproof cannot tell a rename from a deletion): github.com/urfave/cli/v3::TestUintFlagExt/valid_hex_default

Replay: `noproof replay bench/receipts/cli/21cdbfd4a43c.json`

<sub>noproof 0.1.0 | tree `208f7e93debf` | sha256:e1630bed1c52</sub>
