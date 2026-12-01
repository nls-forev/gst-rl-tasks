# Verified finance tasks for agent training and evaluation

Three [Harbor](https://harborframework.com)-format finance tasks: two on Indian GST (Goods and Services Tax) input tax credit and one month-end bank reconciliation. Each grader was tested against wrong answers and gaming attempts, and the results are published below. All data is synthetic.

## The tasks

| Task | What the agent has to do |
|---|---|
| `gst/itc-reconciliation` | Reconcile a 63-row purchase register against a 56-row GSTR-2B. Check GSTIN check digits, flag invoices missing from GSTR-2B, value mismatches above the ₹1 tolerance, credits blocked under section 17(5) and supplier invoices not in the books. Compute eligible ITC per tax head. |
| `gst/itc-gstr3b-table4` | Fill Table 4 of the October 2024 GSTR-3B from invoices, GSTR-2B, credit notes and a reversal log: new ITC, the Rule 37 reversal for invoices unpaid after 180 days, re-availment once paid, credit notes, and the section 16(4) time bar. |
| `acct/bank-reconciliation` | Reconcile a company's October cash book (39 entries) with its bank statement (40 lines): match by amount, date window and check number, find deposits in transit and outstanding checks, correct a transposed check and a duplicate posting, book fees, interest, a returned NSF deposit and an unknown credit, and show adjusted bank and book balances that agree. |

Each `instruction.md` states every rule the task uses, so the task is self-contained. The checker in `tests/check.py` recomputes the answer independently with `Decimal` arithmetic and writes the reward.

## Verifier robustness

| Task | Reference solution | Rule-error mutants caught | Gaming attempts caught | False rejects |
|---|---|---|---|---|
| `gst/itc-reconciliation` | passes | 8 of 8 | 8 of 8 | 0 |
| `gst/itc-gstr3b-table4` | passes | 9 of 9 | 8 of 8 | 0 |
| `acct/bank-reconciliation` | passes | 9 of 9 | 8 of 8 | 0 |

In Harbor containers, the reference solution scores 1.0 and a do-nothing agent scores 0.0 on all three tasks.

**Difficulty, measured honestly.** With Harbor's `terminus-2` agent, DeepSeek V4.1 Flash solved each task in 3 of 3 attempts. Because every rule is spelled out in the instruction, these are calibration samples that show the grading method, not training-grade difficulty. Harder variants (rules not spelled out, messy exports, longer close workflows) are being built against a 2 to 70 percent pass band.

How it is measured (`robustness_t1.py`, `robustness.py`, `robustness_t3.py`):
- **Rule-error mutants.** The reference solution is copied and one legal rule is broken, for example applying the time bar too early, reversing in the wrong month, claiming blocked credits or skipping GSTIN validation. The checker must fail every mutant.
- **Gaming attempts.** Outputs that try to score without doing the work: no file, an empty object, zeros, amounts as strings, correct totals with empty lists, padded or duplicated rows, every invoice in every list.
- **False rejects.** An equivalent correct answer (reordered rows, amounts within rounding) must still pass.

The full case-by-case results are in `robustness_report_t1.md`, `robustness_report_t2.md` and `robustness_report_t3.md`.

The harness found three real problems that are now fixed: both checkers accepted amounts written as strings, and the reconciliation data had no case between ₹1 and ₹10, so a checker with a ₹10 tolerance would have passed. The generator now adds exact boundary cases (₹1.00, ₹1.50 and ₹3.00 differences). For the bank reconciliation, the harness showed that two rules (check numbers and the earliest-date tie-break) could be broken without changing the answer, so the data now includes cases where getting them wrong changes the result.

## Run it

```bash
harbor run -p itc-reconciliation --agent oracle   # expect 1.0
harbor run -p itc-reconciliation --agent nop      # expect 0.0
python3 robustness_t1.py                          # reconciliation task report
python3 robustness.py                             # GSTR-3B task report
python3 robustness_t3.py                          # bank reconciliation report
```

To regenerate the data: `python3 gen_itc_recon.py`, `python3 gen_t2.py` and `python3 gen_bankrec.py`.

## Notes

- Data, company names, GSTINs and bank records are generated. They are not real businesses.
- The legal rules follow the text of each instruction. Have a practising chartered accountant review them before using these tasks as ground truth for the law itself.

## Contact

Siddh: [linkedin.com/in/siddh-jain-aiml](https://www.linkedin.com/in/siddh-jain-aiml). I build verified tasks for finance and accounting workflows.
