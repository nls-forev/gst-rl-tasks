You are the GST accountant for a company registered in Karnataka (state code 29). Reconcile the company's purchase register for October 2026 with the GSTR-2B statement and work out the input tax credit (ITC) it may claim.

Inputs (all data is synthetic):
- `/app/data/purchase_register.csv`: the company's own record of purchase invoices. Columns: `invoice_no, supplier_gstin, invoice_date, taxable_value, igst, cgst, sgst, category`.
- `/app/data/gstr2b.json`: the auto-generated GSTR-2B statement. `invoices` is a list of `{supplier_gstin, invoice_no, taxable_value, igst, cgst, sgst}`.

Apply these rules exactly:
1. **Matching.** A register invoice matches a GSTR-2B invoice when the `supplier_gstin` values are identical and the invoice numbers are equal after normalisation. To normalise, convert to uppercase and drop every character that is not a letter or a digit. For example, `" inv - 2026/014"` and `"INV-2026/014"` both become `INV2026014`.
2. **GSTIN validity.** A GSTIN is valid only if its 15th character equals the check character computed from its first 14 characters, using the standard GSTIN algorithm:
   - Take the alphabet `0-9A-Z` (values 0-35).
   - For each of the first 14 characters (index i from 0), multiply its value by 1 if i is even and by 2 if i is odd. Add the quotient and the remainder of that product divided by 36 to a running total.
   - The check character is the alphabet character at position `(36 - total mod 36) mod 36`.
3. Give every register invoice **exactly one** status, checking in this order (the first rule that applies wins):
   - `INVALID_GSTIN`: the supplier GSTIN in the register fails the check.
   - `MISSING_IN_2B`: no matching GSTR-2B invoice.
   - `VALUE_MISMATCH`: matched, but at least one of `igst`, `cgst`, `sgst` differs from GSTR-2B by more than ₹1.00 (a difference of exactly ₹1.00 or less is fine).
   - `BLOCKED_17_5`: `category` is one of `food_beverage`, `motor_vehicle`, `club_membership` (blocked credit under section 17(5)).
   - `ELIGIBLE`: none of the above.
4. Eligible ITC is the sum of `igst`, `cgst` and `sgst` **as shown in GSTR-2B** for all `ELIGIBLE` invoices.
5. Every GSTR-2B invoice that matches no register invoice gets status `NOT_IN_BOOKS`.

Write `/app/output/reconciliation.json` with exactly this shape:
```json
{
  "eligible_itc": {"igst": 0.0, "cgst": 0.0, "sgst": 0.0},
  "exceptions": [
    {"invoice_no": "<as written in the source row>", "supplier_gstin": "<as in the source row>", "status": "MISSING_IN_2B"}
  ]
}
```
- `eligible_itc` values are rounded to 2 decimals.
- `exceptions` lists every invoice whose status is not `ELIGIBLE`, including `NOT_IN_BOOKS` rows, and nothing else. For `NOT_IN_BOOKS` rows, use the GSTR-2B row's values. Order doesn't matter.
