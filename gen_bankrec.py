"""Generate Harbor task `acct/bank-reconciliation` (synthetic, USD, October 2026)."""
import csv
import json
import random
import shutil
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
OUT = HERE / "bank-reconciliation"
rng = random.Random(11)
D = date
OPENING = 48210.55

ledger, bank = [], []
eid, bref, chk = 100, 5000, 1040


def L(d, desc, amt, check=""):
    global eid
    eid += 1
    ledger.append(dict(entry_id=f"GL-{eid}", date=d.isoformat(), description=desc, amount=f"{amt:.2f}", check_no=check))
    return ledger[-1]


def B(d, desc, amt):
    global bref
    bref += 1
    bank.append(dict(bank_ref=f"BK-{bref}", date=d.isoformat(), description=desc, amount=f"{amt:.2f}"))
    return bank[-1]


def check_pair(d, payee, amt, lag):
    global chk
    chk += 1
    L(d, f"Check {chk} {payee}", -amt, str(chk))
    if lag is not None:
        B(d + timedelta(days=lag), f"CHECK {chk} PAID", -amt)


# --- routine matched items ---
for _ in range(14):
    d = D(2026, 10, rng.randint(1, 24))
    amt = round(rng.uniform(800, 9000), 2)
    L(d, f"Customer receipt {rng.randint(300, 999)}", amt)
    B(d + timedelta(days=rng.randint(0, 2)), "DEPOSIT", amt)
for _ in range(12):
    check_pair(D(2026, 10, rng.randint(1, 22)), rng.choice(["Acme Parts", "Lumen Freight", "Office Hub", "Delta Rent"]),
               round(rng.uniform(150, 6000), 2), rng.randint(1, 4))

# --- crafted edge cases ---
check_pair(D(2026, 10, 10), "Boundary Supplies", 777.70, 5)            # clears on day 5: matched
check_pair(D(2026, 10, 27), "Late Vendor", 2310.00, None)               # never clears: outstanding
check_pair(D(2026, 10, 3), "Pine Tools", 640.00, None)                  # same amount as next check, never clears
check_pair(D(2026, 10, 4), "Quill Media", 640.00, 2)                   # clears: check number decides which is outstanding
check_pair(D(2026, 10, 12), "Twin Co A", 1200.00, 1)                    # same amount, different checks
check_pair(D(2026, 10, 12), "Twin Co B", 1200.00, 3)
chk += 1                                                                # transposition: book 1,250.00, bank 1,520.00
L(D(2026, 10, 14), f"Check {chk} Metro Repairs", -1250.00, str(chk))
B(D(2026, 10, 16), f"CHECK {chk} PAID", -1520.00)
dup = L(D(2026, 10, 18), "Customer receipt 812", 3450.00)               # posted twice, deposited once
L(D(2026, 10, 18), "Customer receipt 812", 3450.00)
B(D(2026, 10, 19), "DEPOSIT", 3450.00)
L(D(2026, 10, 31), "Customer receipt 940", 6125.40)                     # deposit in transit
L(D(2026, 10, 20), "Customer receipt 615", 980.00)                      # bank date 6 days later: not a match
B(D(2026, 10, 26), "DEPOSIT", 980.00)
L(D(2026, 10, 7), "Customer receipt 501", 2222.22)                     # tie-break trap: two qualifying bank lines
L(D(2026, 10, 11), "Customer receipt 502", 2222.22)
B(D(2026, 10, 8), "DEPOSIT", 2222.22)
B(D(2026, 10, 11), "DEPOSIT", 2222.22)
B(D(2026, 10, 31), "MONTHLY SERVICE FEE", -35.00)
B(D(2026, 10, 31), "WIRE FEE", -18.50)
B(D(2026, 10, 31), "INTEREST EARNED", 12.37)
B(D(2026, 10, 22), "RETURNED DEPOSIT NSF", -1640.00)
B(D(2026, 10, 25), "ACH CREDIT REF 77412", 410.00)                       # unknown credit: suspense

rng.shuffle(ledger)
rng.shuffle(bank)
book_end = round(OPENING + sum(float(x["amount"]) for x in ledger), 2)
bank_end = round(OPENING + sum(float(x["amount"]) for x in bank), 2)

if OUT.exists():
    shutil.rmtree(OUT)
data = OUT / "environment/data"
data.mkdir(parents=True)
(OUT / "tests").mkdir()
(OUT / "solution").mkdir()
for name, rows in (("cash_ledger.csv", ledger), ("bank_statement.csv", bank)):
    with open(data / name, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump({"period": "2026-10", "currency": "USD", "opening_balance": OPENING,
           "book_ending_balance": book_end, "bank_ending_balance": bank_end}, open(data / "balances.json", "w"), indent=1)
t = HERE / "templates"
shutil.copy(t / "br_instruction.md", OUT / "instruction.md")
shutil.copy(t / "br_solve.py", OUT / "solution/solve.py")
shutil.copy(t / "br_check.py", OUT / "tests/check.py")
shutil.copy(HERE / "itc-reconciliation/environment/Dockerfile", OUT / "environment/Dockerfile")
shutil.copy(HERE / "itc-reconciliation/tests/test.sh", OUT / "tests/test.sh")
(OUT / "solution/solve.sh").write_text("#!/bin/bash\nset -e\npython3 /solution/solve.py\n")
(OUT / "task.toml").write_text((HERE / "itc-reconciliation/task.toml").read_text()
                               .replace("gst/itc-reconciliation", "acct/bank-reconciliation")
                               .replace("Reconcile a purchase register with GSTR-2B and compute eligible input tax credit",
                                        "Month-end bank reconciliation with adjusting entries"))
for p in ("solution/solve.sh", "tests/test.sh"):
    (OUT / p).chmod(0o755)
print("wrote", OUT, len(ledger), "ledger rows", len(bank), "bank rows", "book", book_end, "bank", bank_end)
