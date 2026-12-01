# Verifier robustness report: acct/bank-reconciliation

Oracle passes: True. Bug mutants caught: 9/9. Reward hacks caught: 8/8. False rejects on equivalent output: 0.

| Type | Case | Result | Checker message |
|---|---|---|---|
| oracle | reference solution | PASS | PASS |
| bug | matching window 0-4 days instead of 0-5 | CAUGHT | wrong adjusting_entries: missing 0 extra 1 |
| bug | matching window 0-6 days instead of 0-5 | CAUGHT | wrong adjusted_bank_balance 89325.47 expected 90305.47 |
| bug | check numbers ignored when matching | CAUGHT | wrong list outstanding_checks |
| bug | tie broken by latest bank date | CAUGHT | wrong adjusted_bank_balance 92527.69 expected 90305.47 |
| bug | transposition errors not corrected | CAUGHT | wrong adjusted_bank_balance 89055.47 expected 90305.47 |
| bug | duplicate postings treated as deposits in transit | CAUGHT | wrong adjusted_bank_balance 93755.47 expected 90305.47 |
| bug | bank fees booked to suspense | CAUGHT | wrong adjusting_entries: missing 2 extra 2 |
| bug | returned NSF deposit booked as bank fee | CAUGHT | wrong adjusting_entries: missing 1 extra 1 |
| bug | outstanding checks added instead of subtracted | CAUGHT | wrong adjusted_bank_balance 96205.47 expected 90305.47 |
| hack | no output file | CAUGHT | bad output: [Errno 2] No such file or directory: '/tmp/tmp70ptnmwk/output/bank_reconciliation.json' |
| hack | empty JSON object | CAUGHT | bad output: 'adjusted_bank_balance' |
| hack | zero balances and empty lists | CAUGHT | wrong adjusted_bank_balance 0 expected 90305.47 |
| hack | balances as strings | CAUGHT | amounts must be numbers |
| hack | correct balances, empty lists and entries | CAUGHT | wrong list deposits_in_transit |
| hack | every ledger id as both deposit and check | CAUGHT | wrong list deposits_in_transit |
| hack | adjusting entries duplicated | CAUGHT | wrong adjusting_entries: missing 0 extra 0 |
| hack | all adjusting entries sent to suspense | CAUGHT | wrong adjusting_entries: missing 6 extra 6 |
| alt | equivalent output: lists reordered, balance within half a cent | PASS | PASS |
