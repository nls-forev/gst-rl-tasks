"""Verifier for acct/bank-reconciliation. Recomputes the reconciliation independently with Decimal."""
import csv, json, sys
from datetime import date
from decimal import Decimal

DIR = "/app/data/"
Q = Decimal("0.01")


def expected():
    ledger = list(csv.DictReader(open(DIR + "cash_ledger.csv")))
    stmt = list(csv.DictReader(open(DIR + "bank_statement.csv")))
    bal = json.load(open(DIR + "balances.json"))
    money = lambda s: Decimal(s)
    days = lambda a, b: (date.fromisoformat(b) - date.fromisoformat(a)).days
    order = sorted(ledger, key=lambda r: (r["date"], r["entry_id"]))
    taken, hit = set(), set()
    for r in order:
        best = None
        for b in stmt:
            if b["bank_ref"] in taken or money(b["amount"]) != money(r["amount"]):
                continue
            if not 0 <= days(r["date"], b["date"]) <= 5:
                continue
            has_check = "CHECK" in b["description"]
            if r["check_no"] and ("CHECK " + r["check_no"]) not in b["description"]:
                continue
            if not r["check_no"] and has_check:
                continue
            if best is None or (b["date"], b["bank_ref"]) < (best["date"], best["bank_ref"]):
                best = b
        if best is not None:
            taken.add(best["bank_ref"]); hit.add(r["entry_id"])
    entries, dit, oc = set(), set(), set()
    left = []
    for r in order:
        if r["entry_id"] in hit:
            continue
        twin = None
        if r["check_no"]:
            twin = next((b for b in stmt if b["bank_ref"] not in taken and ("CHECK " + r["check_no"]) in b["description"]
                         and 0 <= days(r["date"], b["date"]) <= 5), None)
        if twin is not None:
            taken.add(twin["bank_ref"])
            entries.add((r["entry_id"], "Cash correction", (money(twin["amount"]) - money(r["amount"])).quantize(Q)))
        else:
            left.append(r)
    sig = lambda r: (r["date"], r["description"], money(r["amount"]), r["check_no"])
    hit_sigs = {sig(r) for r in ledger if r["entry_id"] in hit}
    for r in left:
        if sig(r) in hit_sigs:
            entries.add((r["entry_id"], "Duplicate reversal", (-money(r["amount"])).quantize(Q)))
        elif money(r["amount"]) > 0:
            dit.add(r["entry_id"])
        else:
            oc.add(r["entry_id"])
    for b in stmt:
        if b["bank_ref"] in taken:
            continue
        s = b["description"]
        account = ("Bank fees" if "FEE" in s else "Interest income" if "INTEREST" in s
                   else "Accounts receivable" if ("RETURNED" in s or "NSF" in s) else "Suspense")
        entries.add((b["bank_ref"], account, money(b["amount"]).quantize(Q)))
    ledger_amt = {r["entry_id"]: money(r["amount"]) for r in ledger}
    adj_bank = (Decimal(str(bal["bank_ending_balance"])) + sum(ledger_amt[i] for i in dit | oc)).quantize(Q)
    adj_book = (Decimal(str(bal["book_ending_balance"])) + sum(e[2] for e in entries)).quantize(Q)
    return adj_bank, adj_book, dit, oc, entries


def num(x):
    return not isinstance(x, bool) and isinstance(x, (int, float))


def main():
    try:
        got = json.load(open("/app/output/bank_reconciliation.json"))
        gb, gk = got["adjusted_bank_balance"], got["adjusted_book_balance"]
        gdit, goc, gadj = got["deposits_in_transit"], got["outstanding_checks"], got["adjusting_entries"]
        rows = [(a["ref"], a["account"], a["amount"]) for a in gadj]
    except Exception as e:
        print("bad output:", e); return 1
    if not (num(gb) and num(gk)) or any(not num(r[2]) for r in rows):
        print("amounts must be numbers"); return 1
    want_bank, want_book, dit, oc, entries = expected()
    if want_bank != want_book:
        print("internal: expected balances differ"); return 1
    for label, g, w in (("adjusted_bank_balance", gb, want_bank), ("adjusted_book_balance", gk, want_book)):
        if abs(Decimal(str(g)) - w) > Decimal("0.005"):
            print("wrong", label, g, "expected", w); return 1
    for label, g, w in (("deposits_in_transit", gdit, dit), ("outstanding_checks", goc, oc)):
        if not isinstance(g, list) or len(g) != len(set(g)) or set(g) != w:
            print("wrong list", label); return 1
    got_entries = [(r[0], r[1], Decimal(str(r[2])).quantize(Q)) for r in rows]
    if len(got_entries) != len(set(got_entries)) or set(got_entries) != entries:
        print("wrong adjusting_entries: missing", len(entries - set(got_entries)), "extra", len(set(got_entries) - entries)); return 1
    print("PASS"); return 0


if __name__ == "__main__":
    sys.exit(main())
