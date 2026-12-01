"""Verifier for gst/itc-gstr3b-table4: recomputes the expected Table 4 independently with Decimal arithmetic."""
import csv, json, sys
from datetime import date, timedelta
from decimal import Decimal

DIR = "/app/data/"
HEADS = ("igst", "cgst", "sgst")
BLOCKED = ("food_beverage", "motor_vehicle", "club_membership")


def rows(name):
    with open(DIR + name) as f:
        return list(csv.DictReader(f))


def as_date(s):
    return date.fromisoformat(s) if s else None


def expected():
    invoices = rows("invoices.csv")
    gstr2b = {r["invoice_id"] for r in rows("gstr2b_2024_10.csv")}
    logged = {r["invoice_id"] for r in rows("reversal_log.csv")}
    zero = lambda: {h: Decimal(0) for h in HEADS}
    a5, b2, d1 = zero(), zero(), zero()
    sets = {"claimed_now": set(), "reversed_rule37": set(), "reavailed": set()}
    claimed_any = set()
    for r in invoices:
        iid, inv_date = r["invoice_id"], as_date(r["invoice_date"])
        amounts = {h: Decimal(r[h]) for h in HEADS}
        if r["itc_claimed_in"] == "":
            received = as_date(r["goods_received_date"])
            fy2324 = date(2023, 4, 1) <= inv_date <= date(2024, 3, 31)
            time_barred = fy2324 and date(2024, 11, 15) > date(2024, 11, 30)
            if iid in gstr2b and received and received <= date(2024, 10, 31) and r["category"] not in BLOCKED and not time_barred:
                sets["claimed_now"].add(iid); claimed_any.add(iid)
                for h in HEADS: a5[h] += amounts[h]
            continue
        claimed_any.add(iid)
        paid = as_date(r["paid_date"])
        day_180 = inv_date + timedelta(days=180)
        still_unpaid = paid is None or paid > day_180
        if iid not in logged and still_unpaid and (day_180.year, day_180.month) == (2024, 9):
            sets["reversed_rule37"].add(iid)
            for h in HEADS: b2[h] += amounts[h]
        if iid in logged and paid is not None and (paid.year, paid.month) == (2024, 10):
            sets["reavailed"].add(iid)
            for h in HEADS:
                a5[h] += amounts[h]; d1[h] += amounts[h]
    for n in rows("credit_notes.csv"):
        if n["in_gstr2b_2024_10"] == "yes" and n["invoice_id"] in claimed_any:
            for h in HEADS: b2[h] += Decimal(n[h])
    q = lambda d: {h: float(v.quantize(Decimal("0.01"))) for h, v in d.items()}
    net = {h: a5[h] - b2[h] for h in HEADS}
    return {"4A5": q(a5), "4B2": q(b2), "4D1": q(d1), "net_itc": q(net)}, sets


def main():
    try:
        got = json.load(open("/app/output/gstr3b_table4.json"))
    except Exception as e:
        print("bad output:", e); return 1
    tables, sets = expected()
    for k, want in tables.items():
        for h, v in want.items():
            try:
                raw = got[k][h]
            except Exception:
                print("missing", k, h); return 1
            if isinstance(raw, bool) or not isinstance(raw, (int, float)):
                print("not a number", k, h); return 1
            g = float(raw)
            if abs(g - v) > 0.011:
                print("wrong", k, h, g, "expected", v); return 1
    for k, want in sets.items():
        g = got.get(k)
        if not isinstance(g, list) or len(g) != len(set(g)) or set(g) != want:
            print("wrong list", k); return 1
    print("PASS"); return 0


if __name__ == "__main__":
    sys.exit(main())
