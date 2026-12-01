You prepare the input tax credit (ITC) section, Table 4, of a company's GSTR-3B return for **October 2024**. The company is registered in Karnataka and files this return on **15 November 2024**. All data is synthetic.

Inputs in `/app/data/`:
- `invoices.csv`: every purchase invoice the company has recorded since 1 Feb 2024. Columns: `invoice_id, supplier_gstin, invoice_date, igst, cgst, sgst, category, goods_received_date, paid_date, itc_claimed_in`. `paid_date` and `goods_received_date` may be empty, meaning not yet paid or not yet received. `itc_claimed_in` is the return period (`YYYY-MM`) in which ITC was already claimed, or empty if never claimed.
- `gstr2b_2024_10.csv`: the invoice IDs that appear in the October 2024 GSTR-2B. Column: `invoice_id`.
- `credit_notes.csv`: credit notes received from suppliers. Columns: `note_id, invoice_id, note_date, igst, cgst, sgst, in_gstr2b_2024_10`.
- `reversal_log.csv`: Rule 37 reversals made in earlier returns. Columns: `invoice_id, reversed_in`.

Apply these rules, and only these rules, to fill Table 4 for October 2024. Amounts are per tax head (igst, cgst, sgst).

**R1. New ITC, Table 4A(5).** An invoice is claimed now if all of these are true:
- `itc_claimed_in` is empty.
- It appears in the October 2024 GSTR-2B.
- `goods_received_date` is on or before 31 Oct 2024.
- `category` is not `food_beverage`, `motor_vehicle` or `club_membership`.
- It is not time-barred.

Report its full tax amounts in 4A(5).

**R2. Time bar.** An invoice dated in financial year 2023-24 (1 Apr 2023 to 31 Mar 2024) is time-barred only if this return is filed after 30 Nov 2024. Invoices of FY 2024-25 are never time-barred here.

**R3. Rule 37 reversal, Table 4B(2).** For an invoice whose ITC was already claimed:
- If it is still unpaid (`paid_date` empty, or later than invoice date + 180 days), it must be reversed in the return for the month **immediately after** the month in which day 180 falls. Day 180 is `invoice_date + 180 days`.
- Reverse it in October 2024 only if day 180 falls in September 2024, and only if it has no row in `reversal_log.csv`.
- Report the invoice's full tax amounts in 4B(2).

**R4. Re-availment, Table 4D(1) and 4A(5).** If an invoice was reversed under Rule 37 in an earlier return (it is in `reversal_log.csv`) and its `paid_date` falls in October 2024:
- Re-claim its full tax amounts in 4A(5).
- Also report the same amounts in 4D(1) (ITC reclaimed).

The time bar in R2 does **not** apply to re-availment.

**R5. Credit notes, Table 4B(2).** For each credit note with `in_gstr2b_2024_10` = `yes` whose original invoice's ITC has been claimed (now or in an earlier period):
- Add the note's tax amounts to 4B(2).
- Do **not** subtract them from 4A(5).

Write `/app/output/gstr3b_table4.json`:
```json
{
  "4A5": {"igst": 0, "cgst": 0, "sgst": 0},
  "4B2": {"igst": 0, "cgst": 0, "sgst": 0},
  "4D1": {"igst": 0, "cgst": 0, "sgst": 0},
  "net_itc": {"igst": 0, "cgst": 0, "sgst": 0},
  "claimed_now": ["invoice_id", "..."],
  "reversed_rule37": ["invoice_id", "..."],
  "reavailed": ["invoice_id", "..."]
}
```
- `net_itc` = 4A(5) − 4B(2), per head.
- Round amounts to 2 decimals.
- The lists hold invoice IDs. Their order doesn't matter.
