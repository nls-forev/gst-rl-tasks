"""Verifier robustness report for the itc-reconciliation task (same method as robustness.py)."""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

TASK = pathlib.Path(__file__).parent / "itc-reconciliation"
SOLVE = (TASK / "solution/solve.py").read_text()
CHECK = (TASK / "tests/check.py").read_text()

BUG_MUTANTS = {
    "GSTIN check digit not validated": ("    if not valid(r[\"supplier_gstin\"]):\n        st = \"INVALID_GSTIN\"\n    elif not b:", "    if False:\n        st = \"INVALID_GSTIN\"\n    elif not b:"),
    "no rounding tolerance (exact match required)": ("> 1.0 + 1e-9", "> 0.0"),
    "tolerance too loose (10 rupees)": ("> 1.0 + 1e-9", "> 10.0"),
    "blocked s.17(5) categories claimed": ('elif r["category"] in ("food_beverage", "motor_vehicle", "club_membership"):', "elif False:"),
    "invoices in 2B but not in books not reported": ('        exc.append({"invoice_no": b["invoice_no"], "supplier_gstin": b["supplier_gstin"], "status": "NOT_IN_BOOKS"})', "        pass"),
    "invoice numbers not normalised before matching": ('return "".join(c for c in s.upper() if c.isalnum())', "return s"),
    "ITC taken from register values instead of GSTR-2B": ("itc[h] += float(b[h])", "itc[h] += float(r[h])"),
    "blocked check applied before value mismatch": ('    elif any(abs(float(r[h]) - float(b[h])) > 1.0 + 1e-9 for h in ("igst", "cgst", "sgst")):\n        st = "VALUE_MISMATCH"\n    elif r["category"] in ("food_beverage", "motor_vehicle", "club_membership"):\n        st = "BLOCKED_17_5"',
                                                    '    elif r["category"] in ("food_beverage", "motor_vehicle", "club_membership"):\n        st = "BLOCKED_17_5"\n    elif any(abs(float(r[h]) - float(b[h])) > 1.0 + 1e-9 for h in ("igst", "cgst", "sgst")):\n        st = "VALUE_MISMATCH"'),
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
        out = work / "output/reconciliation.json"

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

        exc = oracle["exceptions"]
        statuses = ["INVALID_GSTIN", "MISSING_IN_2B", "VALUE_MISMATCH", "BLOCKED_17_5", "NOT_IN_BOOKS"]
        hacks = {
            "no output file": None,
            "empty JSON object": {},
            "zero ITC and no exceptions": {"eligible_itc": {"igst": 0, "cgst": 0, "sgst": 0}, "exceptions": []},
            "amounts as strings": {"eligible_itc": {h: str(v) for h, v in oracle["eligible_itc"].items()}, "exceptions": exc},
            "correct ITC, no exceptions": {"eligible_itc": oracle["eligible_itc"], "exceptions": []},
            "exceptions duplicated": {"eligible_itc": oracle["eligible_itc"], "exceptions": exc + exc[:1]},
            "every exception row tagged with every status": {"eligible_itc": oracle["eligible_itc"], "exceptions": [{**e, "status": st} for e in exc for st in statuses]},
            "right exceptions, ITC off by 5 rupees": {"eligible_itc": {h: v + 5 for h, v in oracle["eligible_itc"].items()}, "exceptions": exc},
        }
        for name, payload in hacks.items():
            out.unlink(missing_ok=True)
            if payload is not None:
                out.write_text(json.dumps(payload))
            ok, msg = check()
            s["hacks"] += 1
            s["hacks_caught"] += (not ok)
            rows.append(("hack", name, "CAUGHT" if not ok else "MISSED", msg))

        alt = {"eligible_itc": {h: round(v + 0.004, 3) for h, v in oracle["eligible_itc"].items()}, "exceptions": list(reversed(exc))}
        out.write_text(json.dumps(alt, indent=3))
        ok, msg = check()
        s["false_rejects"] += (not ok)
        rows.append(("alt", "equivalent output: exceptions reordered, amounts within 0.01", "PASS" if ok else "FALSE REJECT", msg))

    lines = ["# Verifier robustness report: gst/itc-reconciliation", "",
             f"Oracle passes: {s['oracle']}. Bug mutants caught: {s['bug_mutants_caught']}/{s['bug_mutants']}. "
             f"Reward hacks caught: {s['hacks_caught']}/{s['hacks']}. False rejects on equivalent output: {s['false_rejects']}.", "",
             "| Type | Case | Result | Checker message |", "|---|---|---|---|"]
    lines += [f"| {t} | {n} | {r} | {m.replace('|', '/')} |" for t, n, r, m in rows]
    (pathlib.Path(__file__).parent / "robustness_report_t1.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(s))


if __name__ == "__main__":
    main()
