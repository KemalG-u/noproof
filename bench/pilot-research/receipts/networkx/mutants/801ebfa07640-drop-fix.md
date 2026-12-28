### noproof: NO-PROOF

Base `b8ddbea92f` -> head `09c47be8e8` | runner `pytest` | 3.96 s

| Step | Tree | Result |
|---|---|---|
| Green | head | 61 passing, 3 failing |

> tests-only change and the tests do not pass: networkx.algorithms.shortest_paths.tests.test_weighted.TestBellmanFordAndGoldbergRadzik::test_find_negative_cycle_inner_reports_non_cycle_node, networkx.algorithms.shortest_paths.tests.test_weighted.TestBellmanFordAndGoldbergRadzik::test_find_negative_cycle_seen_node_not_revisited, networkx.algorithms.shortest_paths.tests.test_weighted.TestBellmanFordAndGoldbergRadzik::test_find_negative_cycle_with_zero_weight_cycle_present

Replay: `noproof replay bench/receipts/networkx/mutants/801ebfa07640-drop-fix.json`

<sub>noproof 0.1.0 | tree `118a87d276e1` | sha256:41f8fe895705</sub>
