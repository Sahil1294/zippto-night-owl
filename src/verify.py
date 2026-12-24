"""Recompute the 12 answers in pandas, straight from the raw files, without the SQL. Usage: python src/verify.py"""
import glob
from pathlib import Path
import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(str(RAW / "orders*.csv*")))], ignore_index=True)
utc = d.created_at.str.endswith("Z")
ts = pd.to_datetime(d.created_at.str.rstrip("Z"), format="mixed")
d["ts"] = ts + pd.to_timedelta(utc * 330, unit="min")
u = d.drop_duplicates("order_id")
u = u[~u.is_test]
ref = u[u.status == "REFUNDED"]
ref = (-ref.gmv).groupby(ref.order_id.str[:-2]).sum()
o = u[u.status == "DELIVERED"].copy()
s = pd.read_csv(RAW / "stores.csv")
o["city"] = o.store_id.map(s.set_index("store_id").city)
o["ref"] = o.order_id.map(ref).fillna(0)
o["night"] = o.ts.dt.hour < 4
p = o[o.ts >= "2026-09-28"].copy()
rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
p["cm"] = 0.22 * (p.gmv - p.discount) + p.delivery_fee - p.ts.dt.hour.map(rider) - 7
n = p[p.night]
store = 2300 * 56 * s.night_enabled.sum()
print("1", len(o))
print("2", (p.gmv - p.ref).groupby(p.city).sum().sort_values(ascending=False).round(2).to_dict())
print("3", round(100 * p.night.mean(), 2))
print("4", p.groupby("night").gmv.mean().round(2).to_dict())
print("5", (100 * (p.delivered_minutes <= p.promised_minutes).groupby(p.night).mean()).round(2).to_dict())
print("6 night", round((n.cm.sum() - store) / len(n), 2), "day", round(p[~p.night].cm.mean(), 2))
print("7", ((n.groupby("city").cm.sum() - 2300 * 56 * 4) / n.groupby("city").size()).sort_values().round(2).to_dict())
c = n.customer_id.value_counts()
print("8", round(100 * (c >= 2).mean(), 2))
g = p.groupby("night")
print("9", (100 * g.ref.sum() / g.gmv.sum()).round(3).to_dict())
print("10", len(d) - d.order_id.nunique())
print("11", int(utc.sum()))
a = pd.read_csv(RAW / "experiment_assignment.csv")
per = n.customer_id.map(a.set_index("customer_id").experiment_group).value_counts() / a.experiment_group.value_counts()
print("12", per.round(4).to_dict(), "lift", round(100 * (per.free_delivery / per.control - 1), 2))
# extras for the report
p["cm_ref"] = p.cm - 0.22 * p.ref
print("sensitivity (refunds also reduce revenue): night", round((p[p.night].cm_ref.sum() - store) / len(n), 2), "day", round(p[~p.night].cm_ref.mean(), 2))
print("minutes", p.groupby("night").delivered_minutes.mean().round(2).to_dict())
