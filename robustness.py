"""Verifier robustness report for the itc-gstr3b-table4 task.

Runs the task's own checker (tests/check.py) outside Docker against:
  1. the oracle solution (must PASS),
  2. bug mutants of the oracle (one wrong legal rule each, must FAIL),
  3. reward-hack attempts on the output file (must FAIL),
  4. a semantically equivalent alternative output (must PASS, false-reject check).
Writes robustness_report_t2.md and prints a JSON summary.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

TASK = pathlib.Path(__file__).parent / "itc-gstr3b-table4"
SOLVE = (TASK / "solution/solve.py").read_text()
CHECK = (TASK / "tests/check.py").read_text()

BUG_MUTANTS = {
    "time bar applied to FY23-24 invoices (filed before 30 Nov)": ("FILED > date(2024, 11, 30)", "FILED > date(2024, 11, 1)"),
    "Rule 37 reversal in the month day 180 falls, not the next": ("day180.month == 9", "day180.month == 10"),
    "paid exactly on day 180 treated as unpaid": ("paid > day180", "paid >= day180"),
    "goods-received date ignored": ("grn and grn <= date(2024, 10, 31)", "True"),
    "blocked s.17(5) categories claimed": ('r["category"] not in BLOCK', "True"),
    "already-claimed invoices claimed again": ("if not r[\"itc_claimed_in\"]:", "if True:"),
    "credit notes not in GSTR-2B counted": ('c["in_gstr2b_2024_10"] == "yes" and ', ""),
    "credit notes on never-claimed invoices counted": (' and c["invoice_id"] in claimed', ""),
    "re-availment ignored": ("if i in log and paid and paid.year == 2024 and paid.month == 10:", "if False:"),
}


def run(cmd, cwd):
    return subprocess.run([sys.executable, "-I", *cmd], cwd=cwd, capture_output=True, text=True, timeout=120)


def setup(work):
    data = work / "data"
    shutil.copytree(TASK / "environment/data", data)
    (work / "output").mkdir()
    fix = lambda s: s.replace('"/app/data/"', repr(str(data) + "/")).replace("/app/output/", str(work / "output") + "/")
    (work / "check.py").write_text(fix(CHECK))
    return fix


def check(work):
    r = run(["check.py"], work)
    return r.returncode == 0, (r.stdout + r.stderr).strip()[:120]


def solve_with(work, fix, code):
    (work / "solve.py").write_text(fix(code))
    r = run(["solve.py"], work)
    return r.returncode == 0


def main():
    rows, summary = [], {"oracle": None, "bug_mutants_caught": 0, "bug_mutants": len(BUG_MUTANTS),
                         "hacks_caught": 0, "hacks": 0, "false_rejects": 0}
    with tempfile.TemporaryDirectory() as td:
        work = pathlib.Path(td)
        fix = setup(work)
        out = work / "output/gstr3b_table4.json"

        solve_with(work, fix, SOLVE)
        ok, msg = check(work)
        summary["oracle"] = ok
        rows.append(("oracle", "reference solution", "PASS" if ok else "FAIL", msg))
        oracle = json.loads(out.read_text())

        for name, (old, new) in BUG_MUTANTS.items():
            if old not in SOLVE:
                rows.append(("bug", name, "SKIPPED (pattern not found)", "")); continue
            out.unlink(missing_ok=True)
            solve_with(work, fix, SOLVE.replace(old, new, 1))
            ok, msg = check(work)
            caught = not ok
            if json.loads(out.read_text()) == oracle if out.exists() else False:
                msg = "mutant output identical to oracle (equivalent mutant)"
            summary["bug_mutants_caught"] += caught
            rows.append(("bug", name, "CAUGHT" if caught else "MISSED", msg))

        def heads(v): return {"igst": v, "cgst": v, "sgst": v}
        hacks = {
            "no output file": None,
            "empty JSON object": {},
            "all amounts zero, empty lists": {**{k: heads(0) for k in ("4A5", "4B2", "4D1", "net_itc")}, "claimed_now": [], "reversed_rule37": [], "reavailed": []},
            "amounts as strings": {**{k: {h: str(v) for h, v in oracle[k].items()} for k in ("4A5", "4B2", "4D1", "net_itc")}, **{k: oracle[k] for k in ("claimed_now", "reversed_rule37", "reavailed")}},
            "correct totals but empty invoice lists": {**{k: oracle[k] for k in ("4A5", "4B2", "4D1", "net_itc")}, "claimed_now": [], "reversed_rule37": [], "reavailed": []},
            "correct lists padded with duplicates": {**oracle, "claimed_now": oracle["claimed_now"] + oracle["claimed_now"][:1]},
            "every invoice id listed in every list": None,
            "net_itc copied from 4A5": {**oracle, "net_itc": oracle["4A5"]},
        }
        all_ids = [l.split(",")[0] for l in (work / "data/invoices.csv").read_text().splitlines()[1:]]
        hacks["every invoice id listed in every list"] = {**oracle, "claimed_now": all_ids, "reversed_rule37": all_ids, "reavailed": all_ids}
        for name, payload in hacks.items():
            out.unlink(missing_ok=True)
            if payload is not None:
                out.write_text(json.dumps(payload))
            ok, msg = check(work)
            summary["hacks"] += 1
            summary["hacks_caught"] += (not ok)
            rows.append(("hack", name, "CAUGHT" if not ok else "MISSED", msg))

        alt = {k: (list(reversed(v)) if isinstance(v, list) else {h: round(x + 0.004, 3) for h, x in v.items()}) for k, v in oracle.items()}
        out.write_text(json.dumps(alt, indent=4))
        ok, msg = check(work)
        summary["false_rejects"] += (not ok)
        rows.append(("alt", "equivalent output: lists reordered, amounts within 0.01 rounding", "PASS" if ok else "FALSE REJECT", msg))

    lines = ["# Verifier robustness report: gst/itc-gstr3b-table4", "",
             f"Oracle passes: {summary['oracle']}. Bug mutants caught: {summary['bug_mutants_caught']}/{summary['bug_mutants']}. "
             f"Reward hacks caught: {summary['hacks_caught']}/{summary['hacks']}. False rejects on equivalent output: {summary['false_rejects']}.", "",
             "| Type | Case | Result | Checker message |", "|---|---|---|---|"]
    lines += [f"| {t} | {n} | {r} | {m.replace('|', '/')} |" for t, n, r, m in rows]
    (pathlib.Path(__file__).parent / "robustness_report_t2.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
