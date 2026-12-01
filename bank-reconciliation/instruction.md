You prepare the **October 2026 bank reconciliation** for Harbor Supply Co.'s operating account. All data is synthetic and in USD.

Inputs in `/app/data/`:
- `cash_ledger.csv`: the company's cash book. Columns: `entry_id, date, description, amount, check_no`. Positive amounts are receipts, negative are payments. `check_no` is empty for non-check entries.
- `bank_statement.csv`: the bank's October statement. Columns: `bank_ref, date, description, amount`.
- `balances.json`: `opening_balance` (both sides agreed at 30 Sep), `book_ending_balance`, `bank_ending_balance`.

Apply these rules, and only these rules.

**R1. Matching.** Go through ledger entries in order of `date`, then `entry_id`. A ledger entry matches an unmatched bank line when all of these hold:
- the amounts are equal to the cent,
- the bank date is 0 to 5 days after the ledger date (inclusive),
- if the ledger entry has a `check_no`, the bank description contains `CHECK <check_no>`; if it has none, the bank description does not contain `CHECK`.

If several bank lines qualify, take the earliest bank date, then the lowest `bank_ref`. Each bank line matches at most one ledger entry.

**R2. Transposition errors.** After R1, an unmatched ledger entry with a `check_no` whose number appears as `CHECK <check_no>` in an unmatched bank line dated 0 to 5 days later is the same check recorded at the wrong amount. Pair them and post an adjusting entry with `ref` = the ledger `entry_id`, `account` = `Cash correction`, `amount` = bank amount minus ledger amount.

**R3. Duplicate postings.** After R2, an unmatched ledger entry that has the same `date`, `description`, `amount` and `check_no` as a ledger entry that was matched is a duplicate posting. Post an adjusting entry with `ref` = its `entry_id`, `account` = `Duplicate reversal`, `amount` = minus its amount.

**R4. Reconciling items on the bank side.** Every other unmatched ledger entry is a reconciling item: receipts are `deposits_in_transit`, payments are `outstanding_checks` (list `entry_id`s).

**R5. Adjusting entries from the bank statement.** Every unmatched bank line becomes an adjusting entry with `ref` = its `bank_ref` and `amount` = its bank amount. The `account` is `Bank fees` if the description contains `FEE`, `Interest income` if it contains `INTEREST`, `Accounts receivable` if it contains `RETURNED` or `NSF`, otherwise `Suspense`.

**R6. Balances.**
- adjusted bank balance = bank ending balance + deposits in transit − outstanding checks (that is, plus the amounts of all R4 entries).
- adjusted book balance = book ending balance + the sum of all adjusting entry amounts.
The two must be equal.

Write `/app/output/bank_reconciliation.json`:
```json
{
  "adjusted_bank_balance": 0,
  "adjusted_book_balance": 0,
  "deposits_in_transit": ["GL-..."],
  "outstanding_checks": ["GL-..."],
  "adjusting_entries": [{"ref": "BK-... or GL-...", "account": "Bank fees", "amount": -35.0}]
}
```
Amounts are numbers rounded to 2 decimals. List order does not matter.
