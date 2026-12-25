import io
import json
import os
import re
import urllib.parse
import urllib.request
import zipfile

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots
from scipy import stats

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")
BG, CARD, GREEN, ORANGE, RED, MUTED = "#0B0F19", "#131A2A", "#00E676", "#FF6D00", "#FF3B30", "#94A3B8"
LAUNCH = pd.Timestamp("2026-09-28")
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
FEE = 25
DATA_URL = "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip"
BANDS = ["00-04 Night", "04-12", "12-18", "18-22", "22-24"]
NIGHT = BANDS[0]


def skyline():
    """Original night-city wallpaper drawn as SVG: moon, stars, buildings, delivery scooter."""
    rng = np.random.default_rng(7)
    p = ["<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1600 500' preserveAspectRatio='xMidYMax slice'>"]
    p += [f"<circle cx='{rng.integers(0, 1600)}' cy='{rng.integers(0, 230)}' r='1.4' fill='#fff' opacity='.45'/>" for _ in range(90)]
    p.append("<circle cx='1400' cy='90' r='42' fill='#FFE8A3' opacity='.55'/><circle cx='1420' cy='78' r='38' fill='#0B0F19'/>")
    x = 0
    while x < 1600:
        w, h = int(rng.integers(55, 120)), int(rng.integers(70, 230))
        p.append(f"<rect x='{x}' y='{440 - h}' width='{w}' height='{h}' fill='#151D30'/>")
        for wy in range(455 - h, 420, 26):
            for wx in range(x + 10, x + w - 12, 22):
                if rng.random() < .22:
                    p.append(f"<rect x='{wx}' y='{wy}' width='7' height='10' fill='#FFB020' opacity='.5'/>")
        x += w + 6
    p.append("<rect y='440' width='1600' height='60' fill='#0E1424'/>")
    p.append("<g stroke='#00E676' stroke-width='5' fill='none' opacity='.75'><circle cx='180' cy='452' r='16'/>"
             "<circle cx='262' cy='452' r='16'/><path d='M180 452 L205 425 L235 452 L262 452 L248 408 L262 408'/></g>"
             "<rect x='160' y='398' width='38' height='30' fill='#FF6D00' opacity='.85'/></svg>")
    return "data:image/svg+xml," + urllib.parse.quote("".join(p))


st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;800&family=Inter&family=JetBrains+Mono:wght@600&display=swap');
.stApp{{background:{BG} url("{skyline()}") center bottom/100% auto no-repeat fixed;color:#F8FAFC;font-family:Inter,sans-serif}}
h1,h2,h3{{font-family:'Plus Jakarta Sans',sans-serif!important}}
[data-testid="stSidebar"]{{background:{CARD}}}
[data-testid="stHeader"]{{background:transparent}}
#MainMenu,footer,[data-testid="stDecoration"]{{display:none}}
[data-testid="stMetric"]{{background:{CARD};border:1px solid #1E293B;border-top:3px solid {ORANGE};border-radius:10px;padding:12px}}
[data-testid="stMetricValue"]{{font-family:'JetBrains Mono',monospace;font-size:1.35rem}}
[data-testid="stPlotlyChart"],[data-testid="stExpander"]{{background:rgba(19,26,42,.92);border-radius:12px}}
.card{{background:{CARD};border:1px solid #1E293B;border-top:3px solid {GREEN};border-radius:12px;padding:18px;margin-bottom:12px}}
.stTabs [data-baseweb="tab-list"]{{gap:6px}}
.stTabs [data-baseweb="tab"]{{background:{CARD};border-radius:8px;padding:6px 14px}}
[data-testid="stWidgetLabel"] *,[data-testid="stMetricLabel"] *,[data-testid="stCaptionContainer"] *{{color:#CBD5E1!important}}
[data-testid="stMetricValue"] *{{color:#F8FAFC!important}}
.stTabs [data-baseweb="tab"] p{{color:#E2E8F0}}
.stTabs [aria-selected="true"] p{{color:{ORANGE}}}
.stMarkdown,.stMarkdown p,.stMarkdown li,h1,h2,h3{{color:#F8FAFC}}
</style>""", unsafe_allow_html=True)

CODE = [
    "a1 = pd.DataFrame({'delivered_orders': [len(clean)]}); a1",
    "s = clean[clean.since_launch]\na2 = s.groupby('city')[['gmv', 'refund_amt']].sum()\na2['net_gmv'] = a2.gmv - a2.refund_amt\na2 = a2.sort_values('net_gmv', ascending=False).round(2).reset_index(); a2",
    "a3 = pd.DataFrame({'night_share_pct': [round(100 * clean[clean.since_launch].is_night.mean(), 2)]}); a3",
    "a4 = clean[clean.since_launch].groupby('is_night').gmv.mean().round(2).sort_index(ascending=False).reset_index(name='aov'); a4",
    "s = clean[clean.since_launch]\non_time = s.delivered_minutes <= s.promised_minutes\na5 = (100 * on_time.groupby(s.is_night).mean()).round(2).sort_index(ascending=False).reset_index(name='on_time_pct'); a5",
    "def margin_table(by):\n    t = econ[econ.since_launch].groupby(by).agg(orders=('order_id', 'size'), gmv=('gmv', 'sum'), discount=('discount', 'sum'),\n        net_rev=('net_rev', 'sum'), rider=('rider', 'sum'), packaging=('packaging', 'sum'), refunds=('refund_amt', 'sum')).reset_index()\n    t = t.merge(store_cost[['city', 'night_store_cost']], on='city')\n    t['store_cost'] = np.where(t.is_night, t.night_store_cost, 0)\n    t['margin'] = t.net_rev - t.rider - t.packaging - t.store_cost\n    return t\n\nt = margin_table(['is_night', 'city']).groupby('is_night')[['margin', 'orders']].sum()\na6 = (t.margin / t.orders).round(2).sort_index(ascending=False).reset_index(name='margin_per_order'); a6",
    "def margin_table(by):\n    t = econ[econ.since_launch].groupby(by).agg(orders=('order_id', 'size'), gmv=('gmv', 'sum'), discount=('discount', 'sum'),\n        net_rev=('net_rev', 'sum'), rider=('rider', 'sum'), packaging=('packaging', 'sum'), refunds=('refund_amt', 'sum')).reset_index()\n    t = t.merge(store_cost[['city', 'night_store_cost']], on='city')\n    t['store_cost'] = np.where(t.is_night, t.night_store_cost, 0)\n    t['margin'] = t.net_rev - t.rider - t.packaging - t.store_cost\n    return t\n\nt = margin_table(['is_night', 'city'])\nt = t[t.is_night]\na7 = t.assign(margin_per_night_order=(t.margin / t.orders).round(2)).sort_values('margin_per_night_order')\na7 = a7[['city', 'margin_per_night_order']].reset_index(drop=True); a7",
    "n = clean[clean.since_launch & clean.is_night].groupby('customer_id').size()\na8 = pd.DataFrame({'night_customers': [len(n)], 'repeaters': [(n >= 2).sum()], 'repeat_rate_pct': [round(100 * (n >= 2).mean(), 2)]}); a8",
    "t = clean[clean.since_launch].groupby('is_night')[['refund_amt', 'gmv']].sum()\na9 = (100 * t.refund_amt / t.gmv).round(3).sort_index(ascending=False).reset_index(name='refund_rate_pct'); a9",
    "a10 = pd.DataFrame({'duplicate_rows_removed': [len(orders) - len(dedup)]}); a10",
    "a11 = pd.DataFrame({'raw_utc_rows': [orders.created_at.str.endswith('Z').sum()]}); a11",
    "night = clean[clean.since_launch & clean.is_night].merge(assignment, on='customer_id')\na12 = pd.DataFrame({'n': assignment.experiment_group.value_counts(), 'k': night.experiment_group.value_counts()})\na12['per_user'] = a12.k / a12.n\na12['lift_pct'] = (100 * (a12.per_user / a12.per_user['control'] - 1)).round(2)\na12 = a12.rename_axis('experiment_group').sort_index().reset_index(); a12",
]


CITY_WORDS = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru", "mumbai": "Mumbai",
              "bombay": "Mumbai", "gurugram": "Gurugram", "gurgaon": "Gurugram", "hyderabad": "Hyderabad", "hyd": "Hyderabad"}
METRIC_WORDS = [("net gmv", "Net GMV"), ("night share", "Night share"), ("share of night", "Night share"),
                ("refund rate", "Refund rate"), ("repeat rate", "Repeat rate"), ("average order value", "AOV"),
                ("order value", "AOV"), ("contribution margin", "Margin per order"), ("on time", "On-time %"),
                ("ontime", "On-time %"), ("margin", "Margin per order"), ("profit", "Margin per order"),
                ("loss", "Margin per order"), ("repeat", "Repeat rate"), ("refunds", "Refunds"), ("refund", "Refunds"),
                ("aov", "AOV"), ("gmv", "GMV"), ("sales", "GMV"), ("orders", "Orders")]
FILLER = set("what is are the of in for and a an per show me give tell how many much was were to on at with "
             "group users user order delivery number total rate percentage since launch city cities please vs versus compare by".split())


def ask(question, data):
    """Keyword-based question answering. Returns (interpretation, table or None)."""
    text = " " + re.sub(r"[^a-z0-9 ]", " ", question.lower().replace("on-time", "on time")) + " "

    def take(pattern):
        nonlocal text
        found = re.search(rf"\b(?:{pattern})\b", text)
        if found:
            text = text[:found.start()] + " " + text[found.end():]
        return found

    a, notes, by = data[data.since], [], None
    if take("before launch|pre launch"):
        a, notes = data[~data.since], ["before launch"]
    else:
        notes = ["since launch"]
    for words, col in [("city|cities", "city"), ("store|stores", "store_id"), ("hour", "hour"),
                       ("week|weeks", "week"), ("group", "group"), ("band", "band")]:
        if take(f"(?:by|per|each) (?:{words})|which (?:{words})"):
            by = col
    week = take(r"week (\d+)")
    if week:
        n = int(re.search(r"\d+", week.group()).group())
        a, notes = a[a.week == n], notes + [f"week {n}"]
    metric = None
    for words, name in METRIC_WORDS:
        if take(words):
            metric = name
            break
    cities = []
    for word, city in CITY_WORDS.items():
        if take(word):
            cities.append(city)
    if cities:
        a, notes = a[a.city.isin(cities)], notes + [" + ".join(sorted(set(cities)))]
        if len(set(cities)) > 1:
            by = by or "city"
    night, day = take("night|nights|nighttime"), take("day|daytime")
    if night and day:
        by = by or "night"
    elif night and metric != "Night share":
        a, notes = a[a.night], notes + ["night (00-04 IST)"]
    elif day:
        a, notes = a[~a.night], notes + ["day"]
    free, control = take("free(?: delivery)?"), take("control")
    if free and control:
        by = by or "group"
    elif free or control:
        name = "Free Delivery" if free else "Control"
        a, notes = a[a.group == name], notes + [name]
    unknown = [w for w in text.split() if w not in FILLER]
    if unknown:
        return f"I don't understand: {', '.join(unknown)}. I only answer the kinds of question listed above.", None
    if not metric:
        return "Name a measure, such as orders, GMV, AOV, margin, on-time, repeat rate or refund rate.", None
    if a.empty:
        return "No orders match that question.", None

    def value(g):
        if metric == "Orders":
            return f"{len(g):,}"
        if metric == "GMV":
            return f"₹{g.gmv.sum():,.0f}"
        if metric == "Net GMV":
            return f"₹{(g.gmv - g.refund).sum():,.0f}"
        if metric == "AOV":
            return f"₹{g.gmv.mean():,.2f}"
        if metric == "Margin per order":
            return f"₹{g.margin.mean():,.2f}" if g.since.all() else "not available before launch"
        if metric == "On-time %":
            return f"{g.ontime.mean():.2%}"
        if metric == "Night share":
            return f"{g.night.mean():.2%}"
        if metric == "Refunds":
            return f"₹{g.refund.sum():,.0f}"
        if metric == "Refund rate":
            return f"{g.refund.sum() / g.gmv.sum():.3%}"
        n = g.customer_id.value_counts()
        return f"{(n >= 2).mean():.2%}"

    label = f"{metric} ({', '.join(notes)})"
    if by is None:
        return f"**{label}: {value(a)}**", None
    rows = [({True: "Night", False: "Day"}[k] if by == "night" else k, value(g)) for k, g in a.groupby(by)]
    return f"**{label}, by {by.replace('_id', '')}**", pd.DataFrame(rows, columns=[by, metric])


def card(title, body, col=st):
    col.markdown(f'<div class="card"><h3>{title}</h3>{body}</div>', unsafe_allow_html=True)


def show(fig, title, h=420, hover="x unified"):
    fig.update_layout(template="plotly_dark", title=title, height=h, hovermode=hover,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#E2E8F0",
                      title_font_color="#F8FAFC",
                      margin=dict(l=10, r=10, t=60, b=10))
    st.plotly_chart(fig, use_container_width=True, theme=None)


def table(d):
    st.dataframe(d, use_container_width=True, hide_index=True)


@st.cache_data(show_spinner="Cleaning orders...")
def load():
    if os.path.exists("data/orders.csv"):
        read = lambda name: open("data/" + name, "rb")
    else:
        with urllib.request.urlopen(DATA_URL, timeout=120) as resp:
            z = zipfile.ZipFile(io.BytesIO(resp.read()))
        read = lambda name: z.open(next(n for n in z.namelist() if n.split("/")[-1] == name))
    o = pd.read_csv(read("orders.csv"), dtype={"created_at": str})
    stores = pd.read_csv(read("stores.csv"))
    cust = pd.read_csv(read("customers.csv"))
    ab = pd.read_csv(read("experiment_assignment.csv"))
    cs = json.load(read("cost_sheet.json"))
    rider = pd.read_csv(read("cost_rider_by_hour.csv")).set_index("hour").rider_cost_per_order
    raw = len(o)
    utc = o.created_at.str.endswith("Z")
    bad_city = int((~o.city.isin(CITIES)).sum())
    ist = pd.to_datetime(o.created_at.str.rstrip("Z").str.replace("T", " "), format="mixed")
    o["ts"] = ist + pd.to_timedelta(np.where(utc, 330, 0), unit="m")
    shifted = int((utc & ((ist.dt.hour < 4) != (o.ts.dt.hour < 4))).sum())
    names = {"bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru", "mumbai": "Mumbai",
             "bombay": "Mumbai", "gurugram": "Gurugram", "gurgaon": "Gurugram",
             "hyderabad": "Hyderabad", "hyd": "Hyderabad"}
    o["city"] = o.city.str.strip().str.lower().map(names)
    o = o.drop_duplicates("order_id")
    dedup = len(o)
    o = o[~o.is_test.astype(bool)]
    real = len(o)
    r = o[o.status == "REFUNDED"]
    refunds = (-r.gmv).groupby(r.order_id.str.replace("-R$", "", regex=True)).sum()
    cancelled = int((o.status == "CANCELLED").sum())
    x = o[o.status == "DELIVERED"].copy()
    x["refund"] = x.order_id.map(refunds).fillna(0)
    x["night"] = x.ts.dt.hour < 4
    x["band"] = pd.cut(x.ts.dt.hour, [-1, 3, 11, 17, 21, 23], labels=BANDS).astype(str)
    x["hour"] = x.ts.dt.hour
    x["date"] = x.ts.dt.normalize()
    x["week"] = (x.date - LAUNCH).dt.days // 7 + 1
    x["since"] = x.ts >= LAUNCH
    x["rev"] = cs["gross_margin_on_goods"] * (x.gmv - x.discount) + x.delivery_fee
    x["rider"] = x.hour.map(rider)
    x["pack"] = cs["packaging_cost_per_order"]
    x["contrib"] = x.rev - x.rider - x["pack"]
    x["ontime"] = x.delivered_minutes <= x.promised_minutes
    cost = cs["night_store_cost_per_store_per_night_inr"]
    mask = x.night & x.since
    x["store"] = 0.0
    x.loc[mask, "store"] = cost / x[mask].groupby(["store_id", "date"]).order_id.transform("size")
    x["margin"] = x.contrib - x.store
    grp = x.customer_id.map(ab.set_index("customer_id").experiment_group)
    x["group"] = grp.map({"free_delivery": "Free Delivery", "control": "Control"}).where(x.since).fillna("Pre-Launch/Unassigned")
    audit = pd.DataFrame([
        ("Duplicate rows", raw - dedup, "Keep one per order_id"),
        ("Test orders", dedup - real, "Remove"),
        ("Refund rows (negative)", len(r), "Link to original order"),
        ("Cancelled orders", cancelled, "Remove"),
        ("City spellings (raw rows)", bad_city, "Map to 4 cities"),
        ("UTC timestamps (raw rows)", int(utc.sum()), "Add 5h30m"),
        ("Night/day flag changed by UTC fix (raw rows)", shifted, "Use IST hour")],
        columns=["Issue", "Rows", "Fix"])
    funnel = [("Raw", raw), ("No duplicates", dedup), ("No tests", real),
              ("No refund rows", real - len(r)), ("Delivered", len(x))]
    return x, stores, cust, ab, cs, audit, funnel


try:
    df, stores, cust, ab, cs, audit, funnel = load()
except OSError as e:
    st.error(f"Could not load the data. Put the CSV files in a data/ folder. ({e})")
    st.stop()
STORE_COST = cs["night_store_cost_per_store_per_night_inr"]

sb = st.sidebar
sb.markdown(f"<h2 style='color:{ORANGE}'>ZIPPTO // NIGHT OWL</h2>", unsafe_allow_html=True)
since = sb.toggle("Since Launch Only (≥ Sept 28, 2026 00:00 IST)", True)
base = df[df.since] if since else df
cities = sb.multiselect("City", CITIES, CITIES)
bands = sb.multiselect("Hour Band (IST)", BANDS, BANDS)
weeks_all = sorted(base.week.unique())
weeks = sb.multiselect("Week (1 = launch week)", weeks_all, weeks_all)
GROUPS = ["Free Delivery", "Control", "Pre-Launch/Unassigned"]
groups = sb.multiselect("Experiment Group", GROUPS, GROUPS)
d = base[base.city.isin(cities) & base.band.isin(bands) & base.week.isin(weeks) & base.group.isin(groups)]
if d.empty:
    st.warning("No orders match these filters.")
    st.stop()

st.title("Are late-night orders making or losing money?")
tabs = st.tabs(["Decision", "Unit Economics", "Experiment", "Data & 12 Questions", "Bonus & AI", "Drill-down"])

with tabs[0]:
    card("Decision: conditional NO-GO on night delivery", f"""
    <b style="color:{RED}">If refunds count as a cost, stop night delivery in all four cities.</b>
    If they do not, keep only Bengaluru and Mumbai for an 8-week trial with the Rs 25 fee.
    <ul><li>Night margin is Rs -21.52 per order; day is Rs 97.17.</li>
    <li>Free delivery lifted night orders 14.85%, but margin per user fell Rs 7.47 before store cost.</li>
    <li>With the fee for all, Bengaluru + Mumbai make +Rs 0.69 lakh per 8 weeks, or -Rs 1.73 lakh after refunds.</li></ul>
    <span style="color:{MUTED}">Risks: daytime loyalty effect is untested; 8 weeks cannot prove a habit;
    forecasts assume demand holds. Fixed results for all cities since launch.</span>""")
    s = d[d.since]

    def repeat_rate(a):
        n = a.customer_id.value_counts()
        return f"{(n >= 2).mean():.2%}" if len(n) else "n/a"

    vals = [("Delivered Orders", f"{len(d):,}"), ("GMV", f"₹{d.gmv.sum() / 1e7:.2f} Cr"),
            ("Net GMV", f"₹{(d.gmv - d.refund).sum() / 1e7:.2f} Cr"), ("AOV", f"₹{d.gmv.mean():.2f}"),
            ("Margin/Order", f"₹{s.margin.mean():.2f}" if len(s) else "n/a"),
            ("Repeat Rate (2+)", repeat_rate(d)), ("Night Repeat (2+)", repeat_rate(d[d.night & d.since])),
            ("On-Time", f"{d.ontime.mean():.2%}")]
    for i, (k, v) in enumerate(vals):
        if i % 4 == 0:
            row = st.columns(4)
        row[i % 4].metric(k, v)
    st.caption("All tiles follow the filters. Margin uses since-launch orders; each store-night's cost is split "
               "across that store-night's orders.")
    if len(s):
        fig = make_subplots(1, 2, subplot_titles=["Night", "Day"], shared_yaxes=True)
        for i, flag in enumerate([True, False], 1):  # night, day
            a = s[s.night == flag]
            if a.empty:
                continue
            m = a[["gmv", "discount", "delivery_fee", "rev", "rider", "pack", "store", "margin"]].mean()
            goods = m.gmv - m.discount + m.delivery_fee - m.rev
            fig.add_trace(go.Waterfall(
                x=["GMV", "Discount", "Goods cost", "Delivery fee", "Net revenue", "Rider", "Packaging", "Night store", "Margin"],
                measure=["absolute", "relative", "relative", "relative", "total", "relative", "relative", "relative", "total"],
                y=[m.gmv, -m.discount, -goods, m.delivery_fee, 0, -m.rider, -m["pack"], -m.store, 0],
                increasing_marker_color=GREEN, decreasing_marker_color=RED,
                totals_marker_color=ORANGE if flag else GREEN, showlegend=False), 1, i)
        show(fig, "Per-order margin build-up (₹)")
        g = s.assign(period=np.where(s.night, "Night", "Day")).groupby(["city", "period"]).margin.mean().unstack()
        fig = go.Figure([go.Bar(name=b, x=g.index, y=g[b], marker_color=ORANGE if b == "Night" else GREEN)
                         for b in g.columns])
        title = "Margin per order by city (₹)"
        if "Night" in g:
            title += f" · worst night: {g['Night'].idxmin()}"
        show(fig, title)
        hb = s.groupby(["band", "city"]).margin.mean().unstack().round(2)
        st.markdown("**Margin per order by hour band and city (₹)**")
        table(hb.reset_index())
    with st.expander("Dark-store night drill-down (since launch, including zero-order nights)"):
        a = df[df.since & df.night]
        t = stores[stores.night_enabled.astype(bool) & stores.city.isin(cities)][["city", "store_id"]].copy()
        n_days = df[df.since].date.nunique()
        agg = a.groupby("store_id").agg(orders=("order_id", "size"), active=("date", "nunique"), contrib=("contrib", "sum"))
        t = t.join(agg, on="store_id").fillna({"orders": 0, "active": 0, "contrib": 0})
        t["zero_order_nights"] = n_days - t.active
        t["margin_after_store"] = t.contrib - n_days * STORE_COST
        table(t.round(0).sort_values("margin_after_store"))

with tabs[1]:
    s = d[d.since]
    if len(s):
        h = s.groupby("hour").agg(orders=("order_id", "size"), margin=("margin", "mean"))
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_bar(x=h.index, y=h.orders, name="Orders", marker_color="#334155")
        fig.add_scatter(x=h.index, y=h.margin, name="Margin/order ₹", line_color=GREEN, secondary_y=True)
        fig.add_vrect(x0=-0.5, x1=3.5, fillcolor=ORANGE, opacity=0.15, line_width=0)
        show(fig, "Orders and margin by hour (IST)")
    t = d
    w = t.groupby("week").agg(orders=("order_id", "size"), margin=("margin", "sum"))
    w.index = LAUNCH + pd.to_timedelta((w.index - 1) * 7, unit="D")
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=w.index, y=w.orders, name="Orders", marker_color="#334155")
    fig.add_scatter(x=w.index, y=w.margin, name="Total margin ₹", line_color=GREEN, secondary_y=True)
    fig.add_shape(type="line", x0=LAUNCH, x1=LAUNCH, y0=0, y1=1, yref="paper", line=dict(color=ORANGE, dash="dash"))
    show(fig, "Weekly orders and margin (follows filters) · dashed line = 28 Sept launch")
    k = t.groupby("week").agg(gmv=("gmv", "sum"), aov=("gmv", "mean"), ontime=("ontime", "mean"))
    k.index = w.index
    fig = make_subplots(1, 3, subplot_titles=["GMV ₹", "AOV ₹", "On-time %"])
    for i, v in enumerate([k.gmv, k.aov, 100 * k.ontime], 1):
        fig.add_scatter(x=k.index, y=v, line_color=GREEN, showlegend=False, row=1, col=i)
    show(fig, "Weekly GMV, AOV and on-time %", 300)
    st.subheader("Break-even simulator (per night order)")
    n = df[df.since & df.night]
    c1, c2, c3 = st.columns(3)
    aov = c1.slider("Target Night AOV (₹)", 300, 900, int(round(n.gmv.mean())))
    waiver = c2.slider("Fee Waiver %", 0, 100, 0)
    per = c3.slider("Orders/Store-Night", 10, 80, 33)
    with_ref = st.checkbox("Deduct average night refunds", True)
    before = (cs["gross_margin_on_goods"] * (aov - n.discount.mean()) + FEE * (1 - waiver / 100)
              - n.rider.mean() - cs["packaging_cost_per_order"] - (n.refund.mean() if with_ref else 0))
    c1.metric("Simulated margin/night order", f"₹{before - STORE_COST / per:.2f}")
    c2.metric("Break-even orders/store-night", f"{STORE_COST / before:.1f}" if before > 0 else "Never")


def mean_test(a, b):
    diff = a.mean() - b.mean()
    se = np.sqrt(a.var() / len(a) + b.var() / len(b))
    return b.mean(), a.mean(), diff, se


def ratio_test(t, c, num, den):
    def f(g):
        r = g[num].sum() / g[den].sum()
        return r, (g[num] - r * g[den]).var() / len(g) / g[den].mean() ** 2
    a, va = f(t)
    b, vb = f(c)
    return b, a, a - b, np.sqrt(va + vb)


with tabs[2]:
    st.caption("Assigned users, weeks 1–8. Only the City filter applies.")
    u = ab.merge(cust[["customer_id", "city", "signup_date"]], on="customer_id")
    u = u[u.city.isin(cities)].set_index("customer_id")
    pre, post = df[~df.since], df[df.since]
    u["pre_orders"] = pre.customer_id.value_counts()
    u["pre_gmv"] = pre.groupby("customer_id").gmv.sum()
    u["tenure"] = (LAUNCH - pd.to_datetime(u.signup_date)).dt.days
    u["orders"] = post.customer_id.value_counts()
    u["margin"] = post.groupby("customer_id").contrib.sum()
    night = post[post.night]
    u["n"] = night.customer_id.value_counts()
    u["n_gmv"] = night.groupby("customer_id").gmv.sum()
    u = u.fillna({k: 0 for k in ["pre_orders", "pre_gmv", "orders", "margin", "n", "n_gmv"]})
    u["conv"] = (u.n > 0).astype(float)
    u["any_conv"] = (u.orders > 0).astype(float)
    u["gmv"] = post.groupby("customer_id").gmv.sum()
    u["n_margin"] = night.groupby("customer_id").contrib.sum()
    u = u.fillna({"gmv": 0, "n_margin": 0})
    t, c = u[u.experiment_group == "free_delivery"], u[u.experiment_group == "control"]
    bal = [(m, t[m].mean(), c[m].mean(), stats.ttest_ind(t[m], c[m], equal_var=False).pvalue)
           for m in ["pre_orders", "pre_gmv", "tenure"]]
    bal.insert(0, ("users (SRM test)", len(t), len(c), stats.chisquare([len(t), len(c)]).pvalue))
    if len(cities) > 1:
        ct = pd.crosstab(u.experiment_group, u.city)
        bal.append(("city mix", np.nan, np.nan, stats.chi2_contingency(ct).pvalue))
    table(pd.DataFrame(bal, columns=["Check", "Free Delivery", "Control", "p-value"]).round(4))
    res = {"Conversion": mean_test(t.conv, c.conv), "Frequency": mean_test(t.n, c.n),
           "Night AOV": ratio_test(t, c, "n_gmv", "n"), "Margin/User": mean_test(t.margin, c.margin)}
    ctrl, treat, diff, se = res["Frequency"]
    k = st.columns(5)
    k[0].metric("Night orders/user (Free)", f"{treat:.4f}")
    k[1].metric("Night orders/user (Control)", f"{ctrl:.4f}")
    k[2].metric("Lift", f"{diff / ctrl:.2%}")
    k[3].metric("p-value", f"{2 * stats.norm.sf(abs(diff / se)):.2g}")
    k[4].metric("95% CI (difference)", f"{diff - 1.96 * se:.3f} to {diff + 1.96 * se:.3f}")
    lift = [100 * v[2] / v[0] for v in res.values()]
    err = [196 * v[3] / v[0] for v in res.values()]
    fig = go.Figure(go.Scatter(x=lift, y=list(res), mode="markers", error_x=dict(type="data", array=err),
                               marker=dict(size=12, color=[GREEN if v > 0 else RED for v in lift])))
    fig.add_vline(x=0, line_color=MUTED)
    show(fig, "Lift % with 95% CI (margin is before store cost)", 340, "y unified")
    full = {"Night conversion": res["Conversion"], "Any-order conversion": mean_test(t.any_conv, c.any_conv),
            "Night orders/user": res["Frequency"], "All orders/user": mean_test(t.orders, c.orders),
            "Night AOV ₹": res["Night AOV"], "Overall AOV ₹": ratio_test(t, c, "gmv", "orders"),
            "Margin/night order ₹": ratio_test(t, c, "n_margin", "n"), "Margin/user ₹": res["Margin/User"]}
    table(pd.DataFrame([(k_, v[0], v[1], v[2], v[2] - 1.96 * v[3], v[2] + 1.96 * v[3], 2 * stats.norm.sf(abs(v[2] / v[3])))
                        for k_, v in full.items()],
                       columns=["Metric", "Control", "Free Delivery", "Difference", "CI low", "CI high", "p-value"]).round(4))
    st.caption("Margin here is before the fixed night store cost.")
    ng = night[night.customer_id.isin(u.index) & night.week.between(1, 8)]
    wk = ng.groupby(["week", ng.customer_id.map(u.experiment_group)]).size().unstack()
    fig = go.Figure()
    for key, name, color, size in [("free_delivery", "Free Delivery", GREEN, len(t)), ("control", "Control", ORANGE, len(c))]:
        fig.add_scatter(x=wk.index, y=wk[key] / size, name=name, line_color=color)
    show(fig, "Novelty effect: night orders per user by week")

with tabs[3]:
    table(audit)
    show(go.Figure(go.Funnel(y=[a for a, _ in funnel], x=[b for _, b in funnel], marker_color=ORANGE)),
         "Cleaning funnel (rows)", hover="y unified")
    qa = [
        ("Delivered orders (16 weeks)", "316,981", "SELECT count(*) FROM clean"),
        ("Net GMV by city (₹)", "Bengaluru 32,123,772; Mumbai 29,164,027; Gurugram 17,017,373; Hyderabad 16,815,853",
         "SELECT city, sum(gmv-refund_amt) FROM clean WHERE since_launch GROUP BY city ORDER BY 2 DESC"),
        ("Night share", "16.89%", "SELECT 100.0*avg(is_night::INT) FROM clean WHERE since_launch"),
        ("AOV", "Night ₹475.08, day ₹575.30", "SELECT is_night, avg(gmv) FROM clean WHERE since_launch GROUP BY 1"),
        ("On-time", "Night 80.31%, day 66.58%",
         "SELECT is_night, 100.0*avg((delivered_minutes<=promised_minutes)::INT) FROM clean WHERE since_launch GROUP BY 1"),
        ("Margin per order", "Night ₹-21.52, day ₹97.17",
         "-- econ view and store_cost table are built in the notebook\nSELECT is_night, (sum(net_rev-rider-packaging) - CASE WHEN is_night THEN (SELECT sum(night_store_cost) FROM store_cost) ELSE 0 END)/count(*) FROM econ WHERE since_launch GROUP BY is_night"),
        ("Worst night city", "Hyderabad (₹-52.14)",
         "SELECT city, (sum(net_rev-rider-packaging)-max(night_store_cost))/count(*) m FROM econ JOIN store_cost USING(city) WHERE since_launch AND is_night GROUP BY city ORDER BY m LIMIT 1"),
        ("Night repeat rate", "85.72%",
         "SELECT 100.0*count(*) FILTER (WHERE n>=2)/count(*) FROM (SELECT customer_id, count(*) n FROM clean WHERE since_launch AND is_night GROUP BY 1)"),
        ("Refund rate", "Night 2.72%, day 1.81%",
         "SELECT is_night, 100.0*sum(refund_amt)/sum(gmv) FROM clean WHERE since_launch GROUP BY 1"),
        ("Duplicates removed", "3,702", "SELECT (SELECT count(*) FROM std)-(SELECT count(*) FROM dedup)"),
        ("Raw UTC rows", "102,224", "SELECT count(*) FROM orders WHERE created_at LIKE '%Z'"),
        ("Night orders per assigned user", "Free 0.7467, control 0.6501, lift 14.85%",
         "SELECT a.experiment_group, count(c.order_id)*1.0/count(DISTINCT a.customer_id) FROM experiment_assignment a LEFT JOIN clean c ON a.customer_id=c.customer_id AND c.is_night AND c.since_launch GROUP BY 1")]
    qa = [(a, b, sql) for (a, b, _), sql in zip(qa, CODE)]
    q = pd.DataFrame([(i, a, b) for i, (a, b, _) in enumerate(qa, 1)], columns=["Q", "Question", "Answer"])
    find = st.text_input("Search the 12 answers")
    table(q[q.Question.str.contains(find, case=False, regex=False) | q.Answer.str.contains(find, case=False, regex=False)])
    with st.expander("Code viewer (pandas)"):
        i = st.selectbox("Question", range(12), format_func=lambda j: f"Q{j + 1}. {qa[j][0]}")
        st.code(qa[i][2], language="python")
        st.caption("clean, econ and store_cost are tables built in the notebook.")

with tabs[4]:
    p = df[df.since & df.city.isin(cities)]
    seg = np.where(p.customer_id.isin(p[p.night].customer_id), "Night users", "Day-only users")
    day = p.assign(seg=seg)[~p.night].groupby("seg").agg(users=("customer_id", "nunique"), orders=("order_id", "size"), gmv=("gmv", "sum"))
    fig = make_subplots(1, 2, subplot_titles=["Day orders/user", "Day GMV/user (₹)"])
    for i, col in enumerate(["orders", "gmv"], 1):
        fig.add_bar(x=day.index, y=day[col] / day.users, marker_color=[GREEN, ORANGE], showlegend=False, row=1, col=i)
    show(fig, "Daytime behaviour of night users (users with a day order)")
    st.caption("This is a correlation: heavy users are more likely to order at night.")
    y = p[p.night].groupby("date").size().asfreq("D", fill_value=0)
    x = np.arange(len(y))
    slope, icpt = np.polyfit(x, y, 1)
    fit = slope * x + icpt
    dow = (y - fit).groupby(y.index.dayofweek).mean()
    sd = (y - fit - dow.reindex(y.index.dayofweek).values).std()
    future = pd.date_range(y.index[-1] + pd.Timedelta(days=1), periods=28)
    pred = slope * np.arange(len(y), len(y) + 28) + icpt + dow.reindex(future.dayofweek).values
    fig = go.Figure()
    fig.add_scatter(x=y.index, y=y, name="Actual", line_color=ORANGE)
    fig.add_scatter(x=future, y=pred + 1.96 * sd, line_width=0, showlegend=False)
    fig.add_scatter(x=future, y=np.maximum(pred - 1.96 * sd, 0), fill="tonexty", line_width=0, name="Approx. 95% band")
    fig.add_scatter(x=future, y=pred, name="Forecast", line_color=GREEN)
    show(fig, "4-week night demand forecast (trend + weekday)")
    st.caption("Simple estimate, not back-tested. Changing the fee will change demand.")
    st.subheader("Ask the Data")
    st.caption("Type a question using a measure (orders, GMV, net GMV, AOV, margin, on-time, repeat rate, refunds, "
               "refund rate, night share), with optional city, night/day, week number, free/control or 'by city/store/week'. "
               "It matches keywords and is not an AI model. It uses its own words, not the sidebar filters.")
    st.caption("Examples: night margin in Hyderabad · on-time by city · night orders week 8 · AOV night vs day")
    question = st.chat_input("Ask about the data")
    if question:
        st.session_state.last_question = question
    if "last_question" in st.session_state:
        with st.chat_message("user"):
            st.write(st.session_state.last_question)
        reply, result = ask(st.session_state.last_question, df)
        with st.chat_message("assistant"):
            st.markdown(reply)
            if result is not None:
                table(result)
    st.markdown("**Or pick from lists**")
    metric = {"Orders": ("order_id", "size"), "GMV": ("gmv", "sum"), "AOV": ("gmv", "mean"),
              "Margin per order": ("margin", "mean"), "On-time rate": ("ontime", "mean"), "Refunds": ("refund", "sum")}
    c1, c2 = st.columns(2)
    m = c1.selectbox("Show me", list(metric))
    by = c2.selectbox("By", ["city", "band", "hour", "week", "group"])
    source = d[d.since] if m == "Margin per order" else d
    table(source.groupby(by).agg(value=metric[m]).reset_index().round(3))
    cols = st.columns(3)
    card("Where AI helped", "Data profiling, cleaning logic, pandas code, margin build-up, experiment tests, memo draft and dashboard code.", cols[0])
    card("How it was checked", "Notebook assertions on duplicates and refunds; the 12 answers were recalculated in pandas (by the same AI) and matched.", cols[1])
    card("Where AI was wrong", "An early AI query seemed to show night orders before launch. They were refund rows stamped 6 hours after evening orders.", cols[2])

with tabs[5]:
    st.caption("City → store → orders. Follows all sidebar filters.")

    def summary(a, key):
        g = a.groupby(key)
        out = g.agg(orders=("order_id", "size"), gmv=("gmv", "sum"), aov=("gmv", "mean"), on_time_pct=("ontime", "mean"))
        out["margin_per_order"] = a[a.since].groupby(key).margin.mean()
        n = a.groupby([key, "customer_id"]).size()
        out["repeat_rate_pct"] = (n >= 2).groupby(level=0).mean()
        out[["on_time_pct", "repeat_rate_pct"]] *= 100
        return out.round(2).reset_index()

    table(summary(d, "city"))
    city = st.selectbox("City to open", sorted(d.city.unique()))
    in_city = d[d.city == city]
    table(summary(in_city, "store_id"))
    store = st.selectbox("Store to open", sorted(in_city.store_id.unique()))
    orders = in_city[in_city.store_id == store].sort_values("ts", ascending=False)
    cols = ["order_id", "customer_id", "ts", "band", "group", "gmv", "discount", "refund", "rev", "rider", "pack",
            "store", "margin", "ontime"]
    st.markdown(f"**{len(orders):,} orders** (latest 500 shown)")
    table(orders[cols].head(500).round(2))
    st.download_button("Download all as CSV", orders[cols].to_csv(index=False), f"{store}_orders.csv", "text/csv")
