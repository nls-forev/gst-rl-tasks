import csv, json

CH = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def valid(g):
    if len(g) != 15 or any(c not in CH for c in g):
        return False
    t = 0
    for i, c in enumerate(g[:14]):
        v = CH.index(c) * (2 if i % 2 else 1)
        t += v // 36 + v % 36
    return CH[(36 - t % 36) % 36] == g[14]


def norm(s):
    return "".join(c for c in s.upper() if c.isalnum())


reg = list(csv.DictReader(open("/app/data/purchase_register.csv")))
b2b = json.load(open("/app/data/gstr2b.json"))["invoices"]
idx = {(b["supplier_gstin"], norm(b["invoice_no"])): b for b in b2b}
used, itc, exc = set(), {"igst": 0.0, "cgst": 0.0, "sgst": 0.0}, []
for r in reg:
    key = (r["supplier_gstin"], norm(r["invoice_no"]))
    b = idx.get(key)
    if b:
        used.add(key)
    if not valid(r["supplier_gstin"]):
        st = "INVALID_GSTIN"
    elif not b:
        st = "MISSING_IN_2B"
    elif any(abs(float(r[h]) - float(b[h])) > 1.0 + 1e-9 for h in ("igst", "cgst", "sgst")):
        st = "VALUE_MISMATCH"
    elif r["category"] in ("food_beverage", "motor_vehicle", "club_membership"):
        st = "BLOCKED_17_5"
    else:
        st = "ELIGIBLE"
        for h in itc:
            itc[h] += float(b[h])
    if st != "ELIGIBLE":
        exc.append({"invoice_no": r["invoice_no"], "supplier_gstin": r["supplier_gstin"], "status": st})
for b in b2b:
    if (b["supplier_gstin"], norm(b["invoice_no"])) not in used:
        exc.append({"invoice_no": b["invoice_no"], "supplier_gstin": b["supplier_gstin"], "status": "NOT_IN_BOOKS"})
json.dump({"eligible_itc": {h: round(v, 2) for h, v in itc.items()}, "exceptions": exc},
          open("/app/output/reconciliation.json", "w"), indent=1)
