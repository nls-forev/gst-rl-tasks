"""Verifier for gst/itc-reconciliation. Independently recomputes the expected answer from /app/data."""
import csv, json, sys
from decimal import Decimal

ALPHA = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
BLOCKED = {"food_beverage", "motor_vehicle", "club_membership"}


def check_char(body14):
    total = 0
    for pos, ch in enumerate(body14):
        prod = ALPHA.index(ch) * (1, 2)[pos % 2]
        total += prod // 36 + prod % 36
    return ALPHA[(36 - total % 36) % 36]


def ok_gstin(g):
    return len(g) == 15 and all(c in ALPHA for c in g) and check_char(g[:14]) == g[14]


def key(gstin, inv):
    return gstin, "".join(ch for ch in inv.upper() if ch.isalnum())


def expected():
    reg = list(csv.DictReader(open("/app/data/purchase_register.csv")))
    two_b = json.load(open("/app/data/gstr2b.json"))["invoices"]
    by_key = {key(b["supplier_gstin"], b["invoice_no"]): b for b in two_b}
    seen, total, exc = set(), {h: Decimal("0") for h in ("igst", "cgst", "sgst")}, set()
    for r in reg:
        k = key(r["supplier_gstin"], r["invoice_no"])
        b = by_key.get(k)
        if b is not None:
            seen.add(k)
        if not ok_gstin(r["supplier_gstin"]):
            status = "INVALID_GSTIN"
        elif b is None:
            status = "MISSING_IN_2B"
        elif max(abs(Decimal(str(r[h])) - Decimal(str(b[h]))) for h in total) > Decimal("1.00"):
            status = "VALUE_MISMATCH"
        elif r["category"] in BLOCKED:
            status = "BLOCKED_17_5"
        else:
            for h in total:
                total[h] += Decimal(str(b[h]))
            continue
        exc.add((r["invoice_no"], r["supplier_gstin"], status))
    for b in two_b:
        if key(b["supplier_gstin"], b["invoice_no"]) not in seen:
            exc.add((b["invoice_no"], b["supplier_gstin"], "NOT_IN_BOOKS"))
    return {h: float(v.quantize(Decimal("0.01"))) for h, v in total.items()}, exc


def main():
    try:
        got = json.load(open("/app/output/reconciliation.json"))
        got_itc = got["eligible_itc"]
        got_exc = [(e["invoice_no"], e["supplier_gstin"], e["status"]) for e in got["exceptions"]]
    except Exception as e:  # missing or malformed output
        print("bad output:", e); return 1
    want_itc, want_exc = expected()
    if len(got_exc) != len(set(got_exc)):
        print("duplicate exception rows"); return 1
    if set(got_exc) != want_exc:
        print("exceptions differ: missing", len(want_exc - set(got_exc)), "extra", len(set(got_exc) - want_exc)); return 1
    for h, v in want_itc.items():
        raw = got_itc.get(h)
        if isinstance(raw, bool) or not isinstance(raw, (int, float)):
            print("ITC amount missing or not a number on", h); return 1
        if abs(float(raw) - v) > 0.01:
            print("ITC mismatch on", h, got_itc.get(h), "expected", v); return 1
    print("PASS"); return 0


if __name__ == "__main__":
    sys.exit(main())
