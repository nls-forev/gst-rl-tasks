"""Generate the synthetic Harbor task `gst/itc-reconciliation`.

All data is synthetic. Rules follow public GST law (CGST Act s.16(2)(aa): ITC only for
invoices reflected in GSTR-2B; s.17(5): blocked credits; GSTIN check-digit algorithm).
Run: python3 gen_itc_recon.py  -> writes ./itc-reconciliation/
"""
import csv, json, random, shutil
from pathlib import Path

OUT = Path(__file__).parent / "itc-reconciliation"
SEED = 20261130
CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def gstin_check_char(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14):
        v = CHARS.index(ch) * (2 if i % 2 else 1)
        total += v // 36 + v % 36
    return CHARS[(36 - total % 36) % 36]


def make_gstin(rng: random.Random, state: str) -> str:
    pan = "".join(rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(5)) + \
          "".join(rng.choice("0123456789") for _ in range(4)) + rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    body = f"{state}{pan}1Z"
    return body + gstin_check_char(body)


def norm_inv(s: str) -> str:
    return "".join(c for c in s.upper() if c.isalnum())


def build():
    rng = random.Random(SEED)
    buyer_state = "29"  # Karnataka
    states = ["29", "29", "29", "27", "33", "07", "36"]
    suppliers = [make_gstin(rng, rng.choice(states)) for _ in range(14)]
    categories = ["raw_material", "office_supplies", "it_services", "freight", "repairs",
                  "food_beverage", "motor_vehicle", "club_membership"]
    register, gstr2b = [], []
    for k in range(60):
        sup = rng.choice(suppliers)
        inv = f"{rng.choice(['INV', 'TX', 'B'])}-{rng.randint(2026, 2026)}/{rng.randint(1, 999):03d}"
        taxable = round(rng.uniform(5000, 400000), 2)
        rate = rng.choice([0.05, 0.12, 0.18, 0.28])
        tax = round(taxable * rate, 2)
        if sup[:2] == buyer_state:
            igst, cgst, sgst = 0.0, round(tax / 2, 2), round(tax / 2, 2)
        else:
            igst, cgst, sgst = tax, 0.0, 0.0
        cat = rng.choices(categories, weights=[30, 12, 15, 10, 10, 8, 8, 7])[0]
        row = dict(invoice_no=inv, supplier_gstin=sup, invoice_date=f"2026-10-{rng.randint(1, 31):02d}",
                   taxable_value=taxable, igst=igst, cgst=cgst, sgst=sgst, category=cat)
        register.append(row)
        fate = rng.random()
        if fate < 0.12:
            continue  # missing in 2B
        b = dict(supplier_gstin=sup, invoice_no=inv, taxable_value=taxable, igst=igst, cgst=cgst, sgst=sgst)
        if fate < 0.22:  # formatting noise only: still a match
            b["invoice_no"] = " " + inv.lower().replace("-", " - ")
        elif fate < 0.30:  # value mismatch beyond tolerance
            head = "igst" if igst else "cgst"
            b[head] = round(b[head] + rng.choice([-1, 1]) * rng.uniform(5, 900), 2)
        elif fate < 0.34:  # rounding difference within tolerance
            head = "igst" if igst else "sgst"
            b[head] = round(b[head] + rng.choice([-0.4, 0.6]), 2)
        gstr2b.append(b)
    # corrupt two GSTINs in the register (bad check digit)
    for idx in rng.sample(range(len(register)), 2):
        g = register[idx]["supplier_gstin"]
        bad = g[:-1] + CHARS[(CHARS.index(g[-1]) + 7) % 36]
        register[idx]["supplier_gstin"] = bad
    # supplier invoices not in books
    for _ in range(4):
        sup = rng.choice(suppliers)
        t = round(rng.uniform(5000, 90000), 2); tax = round(t * 0.18, 2)
        intra = sup[:2] == buyer_state
        gstr2b.append(dict(supplier_gstin=sup, invoice_no=f"X-{rng.randint(100, 999)}", taxable_value=t,
                           igst=0.0 if intra else tax, cgst=round(tax / 2, 2) if intra else 0.0,
                           sgst=round(tax / 2, 2) if intra else 0.0))
    # deterministic tolerance boundary cases: exactly 1.00 (within), 1.50 and 3.00 (mismatch)
    good = next(x for x in suppliers if x[:2] == buyer_state)
    for n, diff in enumerate([1.00, 1.50, 3.00], 1):
        taxable = 10000.0 * (n + 1); tax = round(taxable * 0.18, 2)
        row = dict(invoice_no=f"BND-2026/{n:03d}", supplier_gstin=good, invoice_date=f"2026-10-{10 + n:02d}",
                   taxable_value=taxable, igst=0.0, cgst=round(tax / 2, 2), sgst=round(tax / 2, 2), category="raw_material")
        register.append(row)
        gstr2b.append(dict(supplier_gstin=good, invoice_no=row["invoice_no"], taxable_value=taxable,
                           igst=0.0, cgst=round(row["cgst"] + diff, 2), sgst=row["sgst"]))
    rng.shuffle(gstr2b)
    return register, gstr2b


def write_task(register, gstr2b):
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "environment/data").mkdir(parents=True)
    (OUT / "tests").mkdir(); (OUT / "solution").mkdir()
    with open(OUT / "environment/data/purchase_register.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(register[0].keys())); w.writeheader(); w.writerows(register)
    json.dump({"gstin": "29AAACB1234F1Z5 (buyer, synthetic)", "return_period": "102026", "invoices": gstr2b},
              open(OUT / "environment/data/gstr2b.json", "w"), indent=1)
    here = Path(__file__).parent
    for name, dest in [("itc_instruction.md", "instruction.md"), ("itc_check.py", "tests/check.py"),
                       ("itc_solve.py", "solution/solve.py")]:
        shutil.copy(here / "templates" / name, OUT / dest)
    (OUT / "task.toml").write_text('''[task]
name = "gst/itc-reconciliation"
description = "Reconcile a purchase register with GSTR-2B and compute eligible input tax credit (synthetic data)"

[verifier]
timeout_sec = 120.0

[agent]
timeout_sec = 1800.0

[environment]
build_timeout_sec = 600.0
cpus = 1
memory_mb = 1024
storage_mb = 2048
gpus = 0
allow_internet = false
mcp_servers = []
''')
    (OUT / "environment/Dockerfile").write_text('''FROM public.ecr.aws/docker/library/python:3.13-slim-bookworm
COPY data /app/data
RUN mkdir -p /app/output
WORKDIR /app
''')
    (OUT / "solution/solve.sh").write_text("#!/bin/bash\nset -e\npython3 /solution/solve.py\n")
    (OUT / "tests/test.sh").write_text('''#!/bin/bash
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt
python3 /tests/check.py && echo 1 > /logs/verifier/reward.txt
exit 0
''')
    for p in ["solution/solve.sh", "tests/test.sh"]:
        (OUT / p).chmod(0o755)


if __name__ == "__main__":
    reg, b2b = build()
    write_task(reg, b2b)
    print("wrote", OUT, len(reg), "register rows,", len(b2b), "GSTR-2B rows")
