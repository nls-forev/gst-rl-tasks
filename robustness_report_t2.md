# Verifier robustness report: gst/itc-gstr3b-table4

Oracle passes: True. Bug mutants caught: 9/9. Reward hacks caught: 8/8. False rejects on equivalent output: 0.

| Type | Case | Result | Checker message |
|---|---|---|---|
| oracle | reference solution | PASS | PASS |
| bug | time bar applied to FY23-24 invoices (filed before 30 Nov) | CAUGHT | wrong 4A5 igst 72819.2 expected 74019.35 |
| bug | Rule 37 reversal in the month day 180 falls, not the next | CAUGHT | wrong 4B2 cgst 16060.38 expected 10740.51 |
| bug | paid exactly on day 180 treated as unpaid | CAUGHT | wrong 4B2 cgst 16985.19 expected 10740.51 |
| bug | goods-received date ignored | CAUGHT | wrong 4A5 igst 85954.52 expected 74019.35 |
| bug | blocked s.17(5) categories claimed | CAUGHT | wrong 4A5 cgst 154133.08 expected 140376.83 |
| bug | already-claimed invoices claimed again | CAUGHT | wrong 4A5 igst 65029.0 expected 74019.35 |
| bug | credit notes not in GSTR-2B counted | CAUGHT | wrong 4B2 igst 6787.09 expected 6623.38 |
| bug | credit notes on never-claimed invoices counted | CAUGHT | wrong 4B2 cgst 20892.23 expected 10740.51 |
| bug | re-availment ignored | CAUGHT | wrong 4A5 igst 65029.0 expected 74019.35 |
| hack | no output file | CAUGHT | bad output: [Errno 2] No such file or directory: '/tmp/tmpm3yrxeh6/output/gstr3b_table4.json' |
| hack | empty JSON object | CAUGHT | missing 4A5 igst |
| hack | all amounts zero, empty lists | CAUGHT | wrong 4A5 igst 0.0 expected 74019.35 |
| hack | amounts as strings | CAUGHT | not a number 4A5 igst |
| hack | correct totals but empty invoice lists | CAUGHT | wrong list claimed_now |
| hack | correct lists padded with duplicates | CAUGHT | wrong list claimed_now |
| hack | every invoice id listed in every list | CAUGHT | wrong list claimed_now |
| hack | net_itc copied from 4A5 | CAUGHT | wrong net_itc igst 74019.35 expected 67395.97 |
| alt | equivalent output: lists reordered, amounts within 0.01 rounding | PASS | PASS |
