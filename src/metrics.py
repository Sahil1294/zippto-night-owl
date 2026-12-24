"""Metric logic shared by the dashboard and its checks."""
import pandas as pd


def select(orders, cities, bands, weeks, groups):
    return orders[orders.city.isin(cities) & orders.hour_band.isin(bands)
                  & orders.week.isin(weeks) & orders.experiment_group.isin(groups)]


def summarise(orders, store_nights, cities, bands, weeks, groups, by=None):
    """One row per value of `by` (or a single 'Total' row).

    Night store cost is charged by store and week. When only some experiment groups are
    selected, they carry the share of cost equal to their share of that store-week's night orders.
    """
    s = select(orders, cities, bands, weeks, groups).copy()
    s["cm_var"] = s.net_revenue - s.rider_cost - s.packaging_cost
    s["night_cost"] = 0.0
    night_band = "00-04 Night"
    fixed = store_nights[store_nights.city.isin(cities) & store_nights.week.isin(weeks)]
    unallocated = pd.DataFrame(columns=fixed.columns)
    if night_band in bands and len(fixed):
        cost = fixed.groupby(["store_id", "week"]).store_cost.sum()
        all_night = orders[orders.is_night].groupby(["store_id", "week"]).size()
        per_order = (cost / all_night.reindex(cost.index)).rename("per_order")
        s = s.join(per_order, on=["store_id", "week"])
        s["night_cost"] = s.per_order.where(s.is_night, 0).fillna(0)
    s["margin"] = s.cm_var - s.night_cost
    s["all"] = "Total"
    key = by or "all"

    def row(g):
        per_customer = g.customer_id.value_counts()
        return pd.Series({
            "orders": len(g),
            "gmv": g.gmv.sum(),
            "net_gmv": (g.gmv - g.refunded_gmv).sum(),
            "aov": g.gmv.mean(),
            "margin_per_order": g.margin.mean(),
            "total_margin": g.margin.sum(),
            "on_time_pct": 100 * g.on_time.mean(),
            "repeat_rate_pct": 100 * (per_customer >= 2).mean(),
        })

    if s.empty:
        return pd.DataFrame()
    return pd.DataFrame({k: row(g) for k, g in s.groupby(key)}).T.rename_axis(key).reset_index()
