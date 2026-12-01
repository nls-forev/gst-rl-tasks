"""Generate Harbor task `gst/itc-gstr3b-table4` (synthetic). Rules are stated in the prompt; see templates/t2_instruction.md."""
import csv, random, shutil
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).parent / "itc-gstr3b-table4"
rng = random.Random(7)
SUP_KA = ["29AAACK1111A1Z5", "29AABCP2222B1Z1", "29AADCR3333C1ZX"]
SUP_OUT = ["27AAACM4444D1Z2", "33AAACT5555E1Z8", "07AAACD6666F1Z3"]


def taxes(sup, base):
    t = round(base * rng.choice([0.05, 0.12, 0.18, 0.28]), 2)
    return (0.0, round(t / 2, 2), round(t / 2, 2)) if sup.startswith("29") else (t, 0.0, 0.0)


inv, b2b, cn, rlog = [], [], [], []
n = 0


def add(d, cat="raw_material", grn=None, paid=None, claimed="", in2b=False, sup=None):
    global n
    n += 1
    sup = sup or rng.choice(SUP_KA + SUP_OUT)
    ig, cg, sg = taxes(sup, round(rng.uniform(10000, 300000), 2))
    iid = f"PI-{n:04d}"
    inv.append(dict(invoice_id=iid, supplier_gstin=sup, invoice_date=d.isoformat(), igst=ig, cgst=cg, sgst=sg,
                    category=cat, goods_received_date=(grn or d).isoformat() if grn != "none" else "",
                    paid_date=paid.isoformat() if paid else "", itc_claimed_in=claimed))
    if in2b:
        b2b.append(iid)
    return iid


D = date
# --- crafted edge cases ---
add(D(2024, 2, 20), in2b=True)                                   # FY23-24, unclaimed, in 2B -> claim (NOT time-barred)
add(D(2024, 3, 15), in2b=True, grn=D(2024, 3, 18))               # FY23-24 -> claim
r37a = add(D(2024, 3, 28), claimed="2024-03")                    # day180 = 2024-09-24 -> reverse now
add(D(2024, 4, 10), claimed="2024-04")                           # day180 = 2024-10-07 -> not now
add(D(2024, 4, 4), claimed="2024-04", paid=D(2024, 10, 20))      # day180 2024-10-01 -> Nov, not now
pd180 = D(2024, 3, 25)
add(pd180, claimed="2024-03", paid=pd180 + timedelta(days=180))  # paid exactly day 180 -> treated as paid
add(D(2024, 3, 20), claimed="2024-03", paid=D(2024, 9, 1))       # paid in time -> nothing
re1 = add(D(2024, 1, 15), claimed="2024-01", paid=D(2024, 10, 5)); rlog.append((re1, "2024-08"))  # re-avail, old FY: still allowed
re2 = add(D(2024, 2, 10), claimed="2024-02", paid=D(2024, 11, 3)); rlog.append((re2, "2024-09"))  # paid Nov -> not now
r37logged = add(D(2024, 3, 30), claimed="2024-03"); rlog.append((r37logged, "2024-10"))  # already reversed this period? log says 2024-10 -> skip per rule (has a log row)
add(D(2024, 10, 12), in2b=True, grn=D(2024, 11, 2))              # goods not received -> no
add(D(2024, 10, 3), in2b=True, cat="motor_vehicle")              # blocked
add(D(2024, 9, 14), in2b=True, claimed="2024-09")                # already claimed -> no duplicate
cl = add(D(2024, 9, 2), claimed="2024-09", paid=D(2024, 9, 30))
now1 = add(D(2024, 10, 8), in2b=True, paid=D(2024, 10, 30))
unc = add(D(2024, 10, 9), cat="food_beverage")                   # never claimed, not in 2B

# --- filler ---
for _ in range(28):
    d = D(2024, rng.randint(5, 10), rng.randint(1, 28))
    roll = rng.random()
    if roll < 0.45:
        add(d, in2b=True, paid=d + timedelta(days=rng.randint(5, 60)) if d < D(2024, 10, 1) else None,
            cat=rng.choice(["raw_material", "it_services", "freight", "office_supplies", "repairs", "club_membership"]))
    else:
        add(d, claimed=f"{d.year}-{d.month:02d}", paid=d + timedelta(days=rng.randint(10, 90)))


def note(iid, frac, in2b):
    r = next(x for x in inv if x["invoice_id"] == iid)
    cn.append(dict(note_id=f"CN-{len(cn)+1:03d}", invoice_id=iid, note_date="2024-10-15",
                   igst=round(r["igst"] * frac, 2), cgst=round(r["cgst"] * frac, 2), sgst=round(r["sgst"] * frac, 2),
                   in_gstr2b_2024_10=in2b))


note(cl, 0.25, "yes")       # claimed earlier -> 4B(2)
note(now1, 0.1, "yes")      # claimed now -> 4B(2)
note(cl, 0.05, "no")        # not in 2B -> ignore
note(unc, 0.5, "yes")       # original never claimed -> ignore

rng.shuffle(inv)
if OUT.exists():
    shutil.rmtree(OUT)
data = OUT / "environment/data"; data.mkdir(parents=True); (OUT / "tests").mkdir(); (OUT / "solution").mkdir()
with open(data / "invoices.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(inv[0])); w.writeheader(); w.writerows(inv)
with open(data / "gstr2b_2024_10.csv", "w") as f:
    f.write("invoice_id\n" + "\n".join(b2b) + "\n")
with open(data / "credit_notes.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(cn[0])); w.writeheader(); w.writerows(cn)
with open(data / "reversal_log.csv", "w") as f:
    f.write("invoice_id,reversed_in\n" + "".join(f"{a},{b}\n" for a, b in rlog))
here = Path(__file__).parent / "templates"
shutil.copy(here / "t2_instruction.md", OUT / "instruction.md")
shutil.copy(here / "t2_solve.py", OUT / "solution/solve.py")
shutil.copy(here / "t2_check.py", OUT / "tests/check.py")
(OUT / "task.toml").write_text(open(Path(__file__).parent / "itc-reconciliation/task.toml").read()
                               .replace("gst/itc-reconciliation", "gst/itc-gstr3b-table4")
                               .replace("Reconcile a purchase register with GSTR-2B and compute eligible input tax credit",
                                        "Fill GSTR-3B Table 4 for Oct 2024: new ITC, Rule 37 reversal and re-availment, credit notes"))
shutil.copy(Path(__file__).parent / "itc-reconciliation/environment/Dockerfile", OUT / "environment/Dockerfile")
(OUT / "solution/solve.sh").write_text("#!/bin/bash\nset -e\npython3 /solution/solve.py\n")
shutil.copy(Path(__file__).parent / "itc-reconciliation/tests/test.sh", OUT / "tests/test.sh")
for p in ["solution/solve.sh", "tests/test.sh"]:
    (OUT / p).chmod(0o755)
print("wrote", OUT, len(inv), "invoices", len(b2b), "in 2B", len(cn), "credit notes", len(rlog), "log rows")
