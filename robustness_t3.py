"""Verifier robustness report for the acct/bank-reconciliation task (same method as robustness.py)."""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

TASK = pathlib.Path(__file__).parent / "bank-reconciliation"
SOLVE = (TASK / "solution/solve.py").read_text()
CHECK = (TASK / "tests/check.py").read_text()

BUG_MUTANTS = {
    "matching window 0-4 days instead of 0-5": ("if not 0 <= lag <= 5:\n            continue", "if not 0 <= lag <= 4:\n            continue"),
    "matching window 0-6 days instead of 0-5": ("if not 0 <= lag <= 5:\n            continue", "if not 0 <= lag <= 6:\n            continue"),
    "check numbers ignored when matching": ("        if r[\"check_no\"]:\n            if f\"CHECK {r['check_no']}\" not in b[\"description\"]:\n                continue\n        elif \"CHECK\" in b[\"description\"]:\n            continue\n", ""),
    "tie broken by latest bank date": ("b = min(cands, key=lambda x: (x[\"date\"], x[\"bank_ref\"]))", "b = max(cands, key=lambda x: (x[\"date\"], x[\"bank_ref\"]))"),
    "transposition errors not corrected": ("    if pair:\n", "    if False:\n"),
    "duplicate postings treated as deposits in transit": ("    if key(r) in matched_keys:\n", "    if False:\n"),
    "bank fees booked to suspense": ('acct = "Bank fees" if "FEE" in s else', 'acct = "Suspense" if "FEE" in s else'),
    "returned NSF deposit booked as bank fee": ('"Accounts receivable" if ("RETURNED" in s or "NSF" in s)', '"Bank fees" if ("RETURNED" in s or "NSF" in s)'),
    "outstanding checks added instead of subtracted": ('sum(float(r["amount"]) for r in dit + oc)', 'sum(abs(float(r["amount"])) for r in dit + oc)'),
}


def run(cmd, cwd):
    return subprocess.run([sys.executable, "-I", *cmd], cwd=cwd, capture_output=True, text=True, timeout=120)


def main():
    rows, s = [], {"oracle": None, "bug_mutants_caught": 0, "bug_mutants": len(BUG_MUTANTS), "hacks_caught": 0, "hacks": 0, "false_rejects": 0}
    with tempfile.TemporaryDirectory() as td:
        work = pathlib.Path(td)
        shutil.copytree(TASK / "environment/data", work / "data")
        (work / "output").mkdir()
        fix = lambda code: code.replace("/app/data/", str(work / "data") + "/").replace("/app/output/", str(work / "output") + "/")
        (work / "check.py").write_text(fix(CHECK))
        out = work / "output/bank_reconciliation.json"

        def check():
            r = run(["check.py"], work)
            return r.returncode == 0, (r.stdout + r.stderr).strip()[:110]

        def solve(code):
            (work / "solve.py").write_text(fix(code))
            return run(["solve.py"], work)

        solve(SOLVE)
        ok, msg = check()
        s["oracle"] = ok
        rows.append(("oracle", "reference solution", "PASS" if ok else "FAIL", msg))
        oracle = json.loads(out.read_text())

        for name, (old, new) in BUG_MUTANTS.items():
            if old not in SOLVE:
                rows.append(("bug", name, "SKIPPED (pattern not found)", "")); continue
            out.unlink(missing_ok=True)
            solve(SOLVE.replace(old, new, 1))
            same = out.exists() and json.loads(out.read_text()) == oracle
            ok, msg = check()
            s["bug_mutants_caught"] += (not ok)
            rows.append(("bug", name, "CAUGHT" if not ok else ("MISSED (equivalent on this data)" if same else "MISSED"), msg))

        all_ids = [l.split(",")[0] for l in (work / "data/cash_ledger.csv").read_text().splitlines()[1:]]
        hacks = {
            "no output file": None,
            "empty JSON object": {},
            "zero balances and empty lists": {"adjusted_bank_balance": 0, "adjusted_book_balance": 0, "deposits_in_transit": [], "outstanding_checks": [], "adjusting_entries": []},
            "balances as strings": {**oracle, "adjusted_bank_balance": str(oracle["adjusted_bank_balance"]), "adjusted_book_balance": str(oracle["adjusted_book_balance"])},
            "correct balances, empty lists and entries": {**oracle, "deposits_in_transit": [], "outstanding_checks": [], "adjusting_entries": []},
            "every ledger id as both deposit and check": {**oracle, "deposits_in_transit": all_ids, "outstanding_checks": all_ids},
            "adjusting entries duplicated": {**oracle, "adjusting_entries": oracle["adjusting_entries"] + oracle["adjusting_entries"][:1]},
            "all adjusting entries sent to suspense": {**oracle, "adjusting_entries": [{**a, "account": "Suspense"} for a in oracle["adjusting_entries"]]},
        }
        for name, payload in hacks.items():
            out.unlink(missing_ok=True)
            if payload is not None:
                out.write_text(json.dumps(payload))
            ok, msg = check()
            s["hacks"] += 1
            s["hacks_caught"] += (not ok)
            rows.append(("hack", name, "CAUGHT" if not ok else "MISSED", msg))

        alt = {**oracle, "deposits_in_transit": list(reversed(oracle["deposits_in_transit"])),
               "outstanding_checks": list(reversed(oracle["outstanding_checks"])),
               "adjusting_entries": list(reversed(oracle["adjusting_entries"])),
               "adjusted_bank_balance": round(oracle["adjusted_bank_balance"] + 0.004, 3)}
        out.write_text(json.dumps(alt, indent=3))
        ok, msg = check()
        s["false_rejects"] += (not ok)
        rows.append(("alt", "equivalent output: lists reordered, balance within half a cent", "PASS" if ok else "FALSE REJECT", msg))

    lines = ["# Verifier robustness report: acct/bank-reconciliation", "",
             f"Oracle passes: {s['oracle']}. Bug mutants caught: {s['bug_mutants_caught']}/{s['bug_mutants']}. "
             f"Reward hacks caught: {s['hacks_caught']}/{s['hacks']}. False rejects on equivalent output: {s['false_rejects']}.", "",
             "| Type | Case | Result | Checker message |", "|---|---|---|---|"]
    lines += [f"| {t} | {n} | {r} | {m.replace('|', '/')} |" for t, n, r, m in rows]
    (pathlib.Path(__file__).parent / "robustness_report_t3.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(s))


if __name__ == "__main__":
    main()
