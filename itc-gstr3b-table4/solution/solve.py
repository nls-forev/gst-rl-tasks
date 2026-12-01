import csv, json
from datetime import date, timedelta

D = "/app/data/"
inv = {r["invoice_id"]: r for r in csv.DictReader(open(D + "invoices.csv"))}
in2b = {r["invoice_id"] for r in csv.DictReader(open(D + "gstr2b_2024_10.csv"))}
notes = list(csv.DictReader(open(D + "credit_notes.csv")))
log = {r["invoice_id"] for r in csv.DictReader(open(D + "reversal_log.csv"))}
H = ("igst", "cgst", "sgst")
t = {k: dict.fromkeys(H, 0.0) for k in ("4A5", "4B2", "4D1")}
pd = lambda s: date.fromisoformat(s) if s else None
claimed_now, rev, reav = [], [], []
BLOCK = {"food_beverage", "motor_vehicle", "club_membership"}
FILED = date(2024, 11, 15)
for i, r in inv.items():
    d, grn, paid = pd(r["invoice_date"]), pd(r["goods_received_date"]), pd(r["paid_date"])
    if not r["itc_claimed_in"]:
        barred = date(2023, 4, 1) <= d <= date(2024, 3, 31) and FILED > date(2024, 11, 30)
        if i in in2b and grn and grn <= date(2024, 10, 31) and r["category"] not in BLOCK and not barred:
            claimed_now.append(i)
            for h in H: t["4A5"][h] += float(r[h])
        continue
    day180 = d + timedelta(days=180)
    unpaid = paid is None or paid > day180
    if i not in log and unpaid and day180.year == 2024 and day180.month == 9:
        rev.append(i)
        for h in H: t["4B2"][h] += float(r[h])
    if i in log and paid and paid.year == 2024 and paid.month == 10:
        reav.append(i)
        for h in H:
            t["4A5"][h] += float(r[h]); t["4D1"][h] += float(r[h])
claimed = {i for i, r in inv.items() if r["itc_claimed_in"]} | set(claimed_now)
for c in notes:
    if c["in_gstr2b_2024_10"] == "yes" and c["invoice_id"] in claimed:
        for h in H: t["4B2"][h] += float(c[h])
out = {k: {h: round(v, 2) for h, v in t[k].items()} for k in t}
out["net_itc"] = {h: round(t["4A5"][h] - t["4B2"][h], 2) for h in H}
out.update(claimed_now=claimed_now, reversed_rule37=rev, reavailed=reav)
json.dump(out, open("/app/output/gstr3b_table4.json", "w"), indent=1)
