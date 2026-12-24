"""Night P&L under different policies, by city. Usage: python src/scenarios.py"""
from pathlib import Path
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "processed"
o = pd.read_parquet(OUT / "orders.parquet")
sn = pd.read_parquet(OUT / "store_nights.parquet")
a = pd.read_parquet(OUT / "assignment.parquet")
night = o[o.since_launch & o.is_night].copy()
night["cm"] = night.net_revenue - night.rider_cost - night.packaging_cost


def pnl(orders, scale, stores):
    fixed = stores.groupby("city").store_cost.sum()
    g = orders.groupby("city").cm.agg(["size", "sum"])
    t = pd.DataFrame({"orders": g["size"] * scale, "cm_total": g["sum"] * scale - fixed})
    t.loc["All"] = t.sum()
    t["cm_per_order"] = t.cm_total / t.orders
    t["cm_per_week_inr"] = t.cm_total / (stores.night.nunique() / 7)
    return t.round(2)


scale = len(a) / (a.experiment_group == "control").sum()
ctl = night[night.experiment_group == "control"]
last4 = sn.week >= sorted(sn.week.unique())[-4]
tables = {
    "actual_8_weeks": pnl(night, 1, sn),
    "all_users_pay_fee_8_weeks": pnl(ctl, scale, sn),
    "all_users_pay_fee_last_4_weeks": pnl(ctl[ctl.week >= sorted(sn.week.unique())[-4]], scale, sn[last4]),
}
pd.concat(tables, names=["scenario", "city"]).reset_index().to_csv(OUT / "scenarios.csv", index=False)

if __name__ == "__main__":
    for k, v in tables.items():
        print("\n##", k)
        print(v.to_string())
    s = ctl.groupby("store_id").cm.sum() * scale - sn.groupby("store_id").store_cost.sum()
    print("\nstore CM with fee\n", s.round(0).to_string())
    first = night[night.week == night.week.min()].customer_id.unique()
    for w, g in night.groupby("week"):
        active = pd.Series(first).isin(g.customer_id).mean()
        print(w.date() if hasattr(w, "date") else w, "week-1 cohort active", round(active, 3), "active night users", g.customer_id.nunique())
