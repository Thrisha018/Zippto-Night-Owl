import duckdb
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
BANDS = ["00-04", "04-10", "10-17", "17-22", "22-24"]

@st.cache_data
def load():
    c = duckdb.connect()
    for q in c.extract_statements(open("01_clean.sql").read()):
        c.execute(q)
    o = c.execute("""SELECT o.*, a.experiment_group AS grp FROM orders_clean o
                     LEFT JOIN assignment a USING (customer_id)""").df()
    o["week"] = (o.ts.dt.normalize() - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
    o["band"] = pd.cut(o.ts.dt.hour, [-1, 3, 9, 16, 21, 23], labels=BANDS).astype(str)
    # Night store cost: stores x 7 nights x 2300 per city-week, spread over that city-week's night orders
    stores = c.execute("SELECT city, count(*) n FROM stores WHERE night_enabled GROUP BY 1").df().set_index("city").n
    size = o[o.night & o.since_launch].groupby(["city", "week"]).order_id.transform("size")
    o["store_cost"] = 0.0
    o.loc[size.index, "store_cost"] = o.loc[size.index, "city"].map(stores) * 7 * 2300 / size
    o["margin"] = o.net_revenue - o.rider_cost - o.packaging - o.store_cost
    o["on_time"] = o.delivered_minutes <= o.promised_minutes
    return o

def kpis(d):
    per_cust = d.groupby("customer_id").size()
    return {"Orders": len(d), "GMV (₹)": d.gmv.sum(), "AOV (₹)": d.gmv.mean(),
            "Margin / order (₹)": d.margin.mean(), "Repeat rate %": 100 * (per_cust >= 2).mean(),
            "On-time %": 100 * d.on_time.mean()}

def table(d, by):
    return pd.DataFrame([{by: k, **kpis(x)} for k, x in d.groupby(by)]).round(2)

o = load()
o["week_start"] = (pd.Timestamp("2026-08-03") + pd.to_timedelta((o.week - 1) * 7, unit="D")).dt.date
st.title("🌙 Zippto Night Owl: do late nights pay?")
s = st.sidebar
weeks = sorted(w for w in o.week_start.unique() if w <= pd.Timestamp("2026-11-16").date())
w1, w2 = s.select_slider("Weeks (week starting)", weeks, (pd.Timestamp("2026-09-28").date(), weeks[-1]))
city = s.multiselect("City", sorted(o.city.unique()), help="Empty means all")
band = s.multiselect("Hour band", BANDS, help="Empty means all")
grp = s.multiselect("Experiment group", ["control", "free_delivery"], help="Empty means all")

d = o[o.week_start.between(w1, w2)]
if city: d = d[d.city.isin(city)]
if band: d = d[d.band.isin(band)]
if grp: d = d[d.grp.isin(grp)]
if d.empty:
    st.info("No orders match these filters.")
    st.stop()

for col, (name, v) in zip(st.columns(6), kpis(d).items()):
    if name == "Orders": text = f"{v:,.0f}"
    elif name == "GMV (₹)": text = f"{v / 1e7:,.2f} Cr"
    else: text = f"{v:,.1f}"
    col.metric(name, text)
st.caption("Margin = 22% × (GMV − discount) + delivery fee − rider − packaging − night store cost "
           "(shared over night orders by city and week). Refunds are not deducted. "
           "Repeat rate = share of customers in the selection with 2+ orders.")

trend, grid, drill = st.tabs(["Weekly trend", "City × hour band", "Drill-down"])
with trend:
    metric = st.selectbox("Metric", list(kpis(d)))
    split = st.radio("Split by", ["Experiment group", "City", "Hour band"], horizontal=True)
    key = {"Experiment group": "grp", "City": "city", "Hour band": "band"}[split]
    rows = [{"week": w, split: g, metric: kpis(x)[metric]} for (w, g), x in d.groupby(["week_start", key])]
    st.line_chart(pd.DataFrame(rows), x="week", y=metric, color=split)
with grid:
    st.write("Margin per order (₹)")
    st.dataframe(d.pivot_table(index="band", columns="city", values="margin", aggfunc="mean").round(2))
    st.write("Night vs day")
    st.dataframe(table(d.assign(period=d.night.map({True: "night", False: "day"})), "period"), hide_index=True)
with drill:
    st.dataframe(table(d, "city"), hide_index=True)
    c = st.selectbox("City to open", sorted(d.city.unique()))
    dc = d[d.city == c]
    st.dataframe(table(dc, "store_id"), hide_index=True)
    store = st.selectbox("Store to open", sorted(dc.store_id.unique()))
    cols = ["order_id", "ts", "band", "grp", "gmv", "discount", "delivery_fee", "refund", "store_cost", "margin", "on_time"]
    st.dataframe(dc[dc.store_id == store].sort_values("ts", ascending=False)[cols].head(500), hide_index=True)
    st.caption("Latest 500 orders shown.")
