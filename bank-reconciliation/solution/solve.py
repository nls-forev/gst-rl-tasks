import csv, json
from datetime import date

D = "/app/data/"
led = list(csv.DictReader(open(D + "cash_ledger.csv")))
bank = list(csv.DictReader(open(D + "bank_statement.csv")))
bal = json.load(open(D + "balances.json"))
d = lambda s: date.fromisoformat(s)
led.sort(key=lambda r: (r["date"], r["entry_id"]))
used, matched = set(), {}
for r in led:
    cands = []
    for b in bank:
        if b["bank_ref"] in used or b["amount"] != r["amount"]:
            continue
        lag = (d(b["date"]) - d(r["date"])).days
        if not 0 <= lag <= 5:
            continue
        if r["check_no"]:
            if f"CHECK {r['check_no']}" not in b["description"]:
                continue
        elif "CHECK" in b["description"]:
            continue
        cands.append(b)
    if cands:
        b = min(cands, key=lambda x: (x["date"], x["bank_ref"]))
        used.add(b["bank_ref"]); matched[r["entry_id"]] = b
adj, dit, oc = [], [], []
rest = [r for r in led if r["entry_id"] not in matched]
after_r2 = []
for r in rest:
    pair = None
    if r["check_no"]:
        for b in bank:
            lag = (d(b["date"]) - d(r["date"])).days
            if b["bank_ref"] not in used and f"CHECK {r['check_no']}" in b["description"] and 0 <= lag <= 5:
                pair = b; break
    if pair:
        used.add(pair["bank_ref"])
        adj.append({"ref": r["entry_id"], "account": "Cash correction", "amount": round(float(pair["amount"]) - float(r["amount"]), 2)})
    else:
        after_r2.append(r)
key = lambda r: (r["date"], r["description"], r["amount"], r["check_no"])
matched_keys = {key(r) for r in led if r["entry_id"] in matched}
for r in after_r2:
    if key(r) in matched_keys:
        adj.append({"ref": r["entry_id"], "account": "Duplicate reversal", "amount": -float(r["amount"])})
    elif float(r["amount"]) > 0:
        dit.append(r)
    else:
        oc.append(r)
for b in bank:
    if b["bank_ref"] in used:
        continue
    s = b["description"]
    acct = "Bank fees" if "FEE" in s else "Interest income" if "INTEREST" in s else "Accounts receivable" if ("RETURNED" in s or "NSF" in s) else "Suspense"
    adj.append({"ref": b["bank_ref"], "account": acct, "amount": float(b["amount"])})
adj_bank = round(bal["bank_ending_balance"] + sum(float(r["amount"]) for r in dit + oc), 2)
adj_book = round(bal["book_ending_balance"] + sum(a["amount"] for a in adj), 2)
json.dump({"adjusted_bank_balance": adj_bank, "adjusted_book_balance": adj_book,
           "deposits_in_transit": [r["entry_id"] for r in dit], "outstanding_checks": [r["entry_id"] for r in oc],
           "adjusting_entries": adj}, open("/app/output/bank_reconciliation.json", "w"), indent=1)
