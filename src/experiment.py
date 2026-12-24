"""Experiment readout (unit = assigned customer, intention-to-treat). Usage: python src/experiment.py"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

OUT = Path(__file__).resolve().parents[1] / "data" / "processed"
o = pd.read_parquet(OUT / "orders.parquet")
a = pd.read_parquet(OUT / "assignment.parquet").set_index("customer_id").experiment_group
o["cm"] = o.net_revenue - o.rider_cost - o.packaging_cost      # before the fixed night store cost
post, pre = o[o.since_launch], o[~o.since_launch]
night = post[post.is_night]

u = pd.DataFrame({"group": a})
def add(name, series):
    u[name] = series.reindex(u.index).fillna(0)
add("night_orders", night.groupby("customer_id").size())
u["converted"] = (u.night_orders > 0).astype(float)
add("day_orders", post[~post.is_night].groupby("customer_id").size())
add("all_orders", post.groupby("customer_id").size())
add("night_gmv", night.groupby("customer_id").gmv.sum())
add("all_gmv", post.groupby("customer_id").gmv.sum())
add("night_margin", night.groupby("customer_id").cm.sum())
add("total_margin", post.groupby("customer_id").cm.sum())
add("pre_orders", pre.groupby("customer_id").size())
add("pre_margin", pre.groupby("customer_id").cm.sum())
T, C = u[u.group == "free_delivery"], u[u.group == "control"]


def diff(t, c):
    """Difference in means (Welch) with 95% CI."""
    d = t.mean() - c.mean()
    se = np.sqrt(t.var() / len(t) + c.var() / len(c))
    return t.mean(), c.mean(), d, d - 1.96 * se, d + 1.96 * se, 2 * stats.norm.sf(abs(d / se))


def ratio(num, den):
    """Per-order metric, clustered by customer (delta method)."""
    def one(g):
        n, d = g[num], g[den]
        r = n.sum() / d.sum()
        return r, (n - r * d).var() / (len(g) * d.mean() ** 2)
    (rt, vt), (rc, vc) = one(T), one(C)
    d, se = rt - rc, np.sqrt(vt + vc)
    return rt, rc, d, d - 1.96 * se, d + 1.96 * se, 2 * stats.norm.sf(abs(d / se))


rows = [("Conversion: share with 1+ night order", *diff(T.converted, C.converted)),
        ("Night orders per assigned user", *diff(T.night_orders, C.night_orders)),
        ("Night orders per night user (post-treatment subset)",
         *diff(T[T.night_orders > 0].night_orders, C[C.night_orders > 0].night_orders)),
        ("Night AOV (Rs)", *ratio("night_gmv", "night_orders")),
        ("AOV, all orders (Rs)", *ratio("all_gmv", "all_orders")),
        ("Night margin per night order, before store cost (Rs)", *ratio("night_margin", "night_orders")),
        ("Night margin per assigned user, before store cost (Rs)", *diff(T.night_margin, C.night_margin)),
        ("Total margin per assigned user, before store cost (Rs)", *diff(T.total_margin, C.total_margin)),
        ("Day orders per assigned user (cannibalisation)", *diff(T.day_orders, C.day_orders)),
        ("PRE-launch orders per user (balance check)", *diff(T.pre_orders, C.pre_orders)),
        ("PRE-launch margin per user (balance check)", *diff(T.pre_margin, C.pre_margin))]
res = pd.DataFrame(rows, columns=["metric", "free_delivery", "control", "difference", "ci_low", "ci_high", "p_value"])
res["lift_pct"] = 100 * res.difference / res.control.abs()
res.to_csv(OUT / "experiment_results.csv", index=False)

weeks = []
size = u.group.value_counts()
for i, (w, g) in enumerate(night.groupby("week"), 1):
    per = g.groupby("customer_id").size().reindex(u.index).fillna(0)
    t, c, d, lo, hi, p = diff(per[u.group == "free_delivery"], per[u.group == "control"])
    weeks.append((i, str(w)[:10], t, c, 100 * d / c, 100 * lo / c, 100 * hi / c, p))
wk = pd.DataFrame(weeks, columns=["launch_week", "week_start", "free_delivery", "control",
                                  "lift_pct", "lift_low", "lift_high", "p_value"])
wk.to_csv(OUT / "experiment_weekly.csv", index=False)

if __name__ == "__main__":
    pd.set_option("display.width", 250)
    print(res.round(4).to_string(index=False))
    print(wk.round(3).to_string(index=False))
    s = stats.chisquare(size.values)
    print("SRM p =", round(s.pvalue, 3), size.to_dict())
    fit = stats.linregress(wk.launch_week, wk.lift_pct)
    print("lift slope per week", fit.slope, "p", fit.pvalue)
    print("\nfee by arm (night)\n", night.groupby(["experiment_group", "delivery_fee"]).size())
    print("promo by arm\n", night.groupby(["experiment_group", "promo_code"]).agg(n=("gmv", "size"), disc=("discount", "mean")))
    print(night.groupby("experiment_group")[["gmv", "discount", "cm", "on_time", "refunded_gmv"]].mean())
    k = 2300 * 16 * 56
    nr, rider, n = night.net_revenue.sum(), night.rider_cost.sum(), len(night)
    print("night net rev/order", nr / n, "variable cm/order", night.cm.mean(), "store/order", k / n, "total night CM", night.cm.sum() - k)
    print("per store-night orders", n / 896, "breakeven at current mix", 2300 / night.cm.mean())
    fee25 = night.cm.sum() + (25 - night.delivery_fee).sum() - k
    print("if every night order paid 25 (no volume change)", fee25 / n)
    ctl = night[night.experiment_group == "control"]
    vol = len(ctl) / size["control"] * size.sum()
    print("everyone behaves like control: orders", vol, "total", vol * ctl.cm.mean() - k, "per order", ctl.cm.mean() - k / vol)
    tr = night[night.experiment_group == "free_delivery"]
    vol = len(tr) / size["free_delivery"] * size.sum()
    print("everyone free: orders", vol, "total", vol * tr.cm.mean() - k, "per order", tr.cm.mean() - k / vol)
    hh = night.groupby("hour_ist").agg(n=("gmv", "size"), cm=("cm", "mean")); print(hh)
    sn = night.groupby(["store_id", night.created_ist.dt.date]).size(); print("store-nights with orders", len(sn), sn.describe())
    print(night.groupby(["city", "week"]).size().unstack())
    ni = night.groupby("customer_id").size().index
    u["night_user"] = u.index.isin(ni)
    u["delta"] = u.day_orders - u.pre_orders
    print("night vs non-night users\n", u.groupby("night_user")[["pre_orders", "day_orders", "delta"]].mean())
    print("weekly orders\n", o.groupby(["week", "is_night"]).size().unstack())
