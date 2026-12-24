"""Zippto Night Owl dashboard. Run: streamlit run app.py"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

from src.metrics import select, summarise

DATA = Path(__file__).parent / "data" / "processed"
st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data
def load():
    o = pd.read_parquet(DATA / "orders.parquet")
    s = pd.read_parquet(DATA / "store_nights.parquet")
    for df in (o, s):
        df["week"] = pd.to_datetime(df.week).dt.strftime("%Y-%m-%d")
    for c in ("city", "store_id", "hour_band", "experiment_group"):
        o[c] = o[c].astype(str)
    return o, s


orders, store_nights = load()
st.title("Zippto Night Owl: should nights continue?")
tab_dash, tab_exp, tab_more = st.tabs(["Dashboard", "Experiment", "Scenarios and forecast"])

with st.sidebar:
    st.header("Filters")

    def pick(label, column):
        options = sorted(orders[column].unique())
        chosen = st.multiselect(label, options, placeholder="All")
        return chosen or options

    cities = pick("City", "city")
    bands = pick("Hour band (IST)", "hour_band")
    period = st.radio("Period", ["Since launch (28 Sep)", "All 16 weeks", "Choose weeks"])
    all_weeks = sorted(orders.week.unique())
    if period == "Choose weeks":
        weeks = st.multiselect("Week starting", all_weeks, placeholder="All") or all_weeks
    else:
        weeks = [w for w in all_weeks if period == "All 16 weeks" or w >= "2026-09-28"]
    groups = pick("Experiment group", "experiment_group")

args = (orders, store_nights, cities, bands, weeks, groups)
with tab_dash:
    total = summarise(*args)
    if total.empty:
        st.info("No orders match these filters.")
    else:
        t = total.iloc[0]
        cols = st.columns(6)
        for col, (label, value) in zip(cols, [
                ("Orders", f"{t.orders:,.0f}"), ("GMV", f"₹{t.gmv / 1e7:,.2f} Cr"),
                ("AOV", f"₹{t.aov:,.0f}"), ("Margin / order", f"₹{t.margin_per_order:,.2f}"),
                ("Repeat rate", f"{t.repeat_rate_pct:.1f}%"), ("On-time", f"{t.on_time_pct:.1f}%")]):
            col.metric(label, value)
        st.caption("Margin includes the ₹2,300 night store cost when the night band is selected. "
                   "Repeat rate = share of customers in this selection with 2+ orders. "
                   "Night promise is 15 min, day is 10 min, so on-time is not like for like.")

        metric = st.selectbox("Trend metric", ["margin_per_order", "orders", "gmv", "aov", "on_time_pct", "repeat_rate_pct"])
        trend = summarise(*args, by="week")
        st.plotly_chart(px.line(trend, x="week", y=metric, markers=True), width="stretch")

        st.subheader("Drill down")
        level = st.radio("Break down by", ["city", "store_id", "hour_band", "hour_ist", "experiment_group"], horizontal=True)
        table = summarise(*args, by=level)
        st.plotly_chart(px.bar(table, x=level, y="margin_per_order"), width="stretch")
        st.dataframe(table.round(2), hide_index=True, width="stretch")
        with st.expander("Order-level rows (first 500 in this selection)"):
            st.dataframe(select(orders, cities, bands, weeks, groups).head(500), hide_index=True)

with tab_exp:
    st.write("All 42,000 assigned customers, since launch. Sidebar filters do not apply to this tab.")
    st.dataframe(pd.read_csv(DATA / "experiment_results.csv").round(4), hide_index=True, width="stretch")
    w = pd.read_csv(DATA / "experiment_weekly.csv")
    w["up"], w["down"] = w.lift_high - w.lift_pct, w.lift_pct - w.lift_low
    st.plotly_chart(px.line(w, x="launch_week", y="lift_pct", error_y="up", error_y_minus="down", markers=True,
                            title="Free-delivery lift in night orders per user, by week (95% CI)"),
                    width="stretch")

with tab_more:
    st.subheader("Night profit under different policies")
    st.caption("'all_users_pay_fee' scales the control group to the whole user base.")
    st.dataframe(pd.read_csv(DATA / "scenarios.csv"), hide_index=True, width="stretch")
    st.subheader("4-week night order forecast")
    f = pd.read_csv(DATA / "night_forecast.csv").melt("date", var_name="city", value_name="orders")
    mape = pd.read_csv(DATA / "forecast_backtest.csv").daily_mape_pct[0]
    st.caption(f"Assumes the current free-delivery split continues. Backtest error on the last 14 days: {mape:.1f}%.")
    st.plotly_chart(px.line(f, x="date", y="orders", color="city"), width="stretch")
