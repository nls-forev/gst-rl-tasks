# Verifier robustness report: gst/itc-reconciliation

Oracle passes: True. Bug mutants caught: 8/8. Reward hacks caught: 8/8. False rejects on equivalent output: 0.

| Type | Case | Result | Checker message |
|---|---|---|---|
| oracle | reference solution | PASS | PASS |
| bug | GSTIN check digit not validated | CAUGHT | exceptions differ: missing 2 extra 2 |
| bug | no rounding tolerance (exact match required) | CAUGHT | exceptions differ: missing 1 extra 4 |
| bug | tolerance too loose (10 rupees) | CAUGHT | exceptions differ: missing 2 extra 0 |
| bug | blocked s.17(5) categories claimed | CAUGHT | exceptions differ: missing 10 extra 0 |
| bug | invoices in 2B but not in books not reported | CAUGHT | exceptions differ: missing 6 extra 0 |
| bug | invoice numbers not normalised before matching | CAUGHT | exceptions differ: missing 4 extra 8 |
| bug | ITC taken from register values instead of GSTR-2B | CAUGHT | ITC mismatch on cgst 217902.77 expected 217903.77 |
| bug | blocked check applied before value mismatch | CAUGHT | exceptions differ: missing 1 extra 1 |
| hack | no output file | CAUGHT | bad output: [Errno 2] No such file or directory: '/tmp/tmp6s7hxh8q/output/reconciliation.json' |
| hack | empty JSON object | CAUGHT | bad output: 'eligible_itc' |
| hack | zero ITC and no exceptions | CAUGHT | exceptions differ: missing 34 extra 0 |
| hack | amounts as strings | CAUGHT | ITC amount missing or not a number on igst |
| hack | correct ITC, no exceptions | CAUGHT | exceptions differ: missing 34 extra 0 |
| hack | exceptions duplicated | CAUGHT | duplicate exception rows |
| hack | every exception row tagged with every status | CAUGHT | exceptions differ: missing 0 extra 136 |
| hack | right exceptions, ITC off by 5 rupees | CAUGHT | ITC mismatch on igst 805276.77 expected 805271.77 |
| alt | equivalent output: exceptions reordered, amounts within 0.01 | PASS | PASS |
