"""Bonus: (1) do night users order more by day? (2) 4-week night demand forecast. Usage: python src/bonus.py"""
from pathlib import Path
import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "processed"
o = pd.read_parquet(OUT / "orders.parquet")
a = pd.read_parquet(OUT / "assignment.parquet").set_index("customer_id")

# 1. Difference-in-differences on day orders (8 weeks before vs 8 weeks after launch)
u = pd.DataFrame(index=a.index)
u["night_user"] = u.index.isin(o[o.is_night].customer_id)
for name, flag in [("pre", False), ("post", True)]:
    u[name] = o[(o.since_launch == flag) & ~o.is_night].groupby("customer_id").size().reindex(u.index).fillna(0)
u["change"] = u.post - u.pre
g = u.groupby("night_user")[["pre", "post", "change"]].mean()
x, y = u[u.night_user].change, u[~u.night_user].change
did = x.mean() - y.mean()
se = np.sqrt(x.var() / len(x) + y.var() / len(y))
pd.DataFrame([{"did_day_orders_per_user": did, "ci_low": did - 1.96 * se, "ci_high": did + 1.96 * se}]) \
    .to_csv(OUT / "day_halo.csv", index=False)

# 2. Forecast: daily night orders by city = level (last 4 weeks) x weekday factor
night = o[o.is_night]
d = night.groupby(["city", night.created_ist.dt.normalize()]).size().unstack(0).asfreq("D").fillna(0)


def forecast(hist, days):
    weekday = (hist / hist.mean()).groupby(hist.index.dayofweek).mean()
    level = hist.iloc[-28:].mean()
    idx = pd.date_range(hist.index[-1] + pd.Timedelta(days=1), periods=days)
    return pd.DataFrame(weekday.loc[idx.dayofweek].values * level.values, index=idx, columns=hist.columns)


# Backtest: hold out the last 14 days
actual, pred = d.iloc[-14:], forecast(d.iloc[:-14], 14)
mape = float(((actual.sum(axis=1) - pred.sum(axis=1)).abs() / actual.sum(axis=1)).mean() * 100)
forecast(d, 28).round(1).rename_axis("date").reset_index().to_csv(OUT / "night_forecast.csv", index=False)
pd.DataFrame([{"holdout_days": 14, "daily_mape_pct": mape}]).to_csv(OUT / "forecast_backtest.csv", index=False)

if __name__ == "__main__":
    print(g.round(3))
    print("DiD", round(did, 3), "+/-", round(1.96 * se, 3))
    f = forecast(d, 28)
    print("forecast 4w totals\n", f.sum().round(0), "\nweekly total", round(f.sum().sum() / 4), "backtest MAPE", round(mape, 1))
    p = o[o.since_launch]
    print(p.groupby("is_night").on_time.mean())
