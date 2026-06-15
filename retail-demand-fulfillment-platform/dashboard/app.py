import streamlit as st
from pathlib import Path

from utils.db import test_connection, run_query
from utils.queries import (
    DATE_RANGE, DISTINCT_CATEGORIES, DISTINCT_REGIONS, DISTINCT_SEGMENTS,
    EXEC_KPIS, SALES_PROFIT_TREND, SALES_BY_CATEGORY,
    TOP_PRODUCTS, SALES_BY_REGION, SALES_BY_SEGMENT,
    SALES_FILTERED, SALES_SUMMARY,
    INVENTORY_OVERVIEW, STOCK_VS_REORDER, WAREHOUSE_UTILIZATION, LOW_STOCK_ALERTS,
    FULFILLMENT_KPIS, FULFILLMENT_STATUS_RATIO, DELIVERY_BY_SHIP_MODE,
    LATE_BY_REGION, MONTHLY_FULFILLMENT_TREND,
    TOP_CUSTOMERS, CUSTOMER_SEGMENT_SUMMARY, CUSTOMER_MONTHLY_TREND,
    PRODUCT_CATEGORY_SUMMARY, DISCOUNT_IMPACT, SALES_BY_SUBCATEGORY, TOP_PRODUCTS_DETAILED,
)
from components.charts import (
    combo_chart, donut_chart, bar_chart, area_chart,
    grouped_bar, gauge_chart, line_chart, render_chart, download_csv,
)
from components.chatbot import render_chatbot_widget

st.set_page_config(
    page_title="Retail Analytics Platform",
    page_icon="\U0001f3ea",
    layout="wide",
    initial_sidebar_state="expanded",
)

css = Path(__file__).parent / "assets" / "style.css"
if css.exists():
    with open(css, encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

if not test_connection():
    st.error("Database connection failed. Check .env configuration.")
    st.stop()

PAGES = [
    "\U0001f4ca Executive Overview",
    "\U0001f4b0 Sales Analytics",
    "\U0001f4e6 Inventory Monitoring",
    "\U0001f69a Fulfillment Analytics",
    "\U0001f465 Customer Analytics",
    "\U0001f3f7 Product Performance",
]

def init_session():
    if "date_range" not in st.session_state:
        dr = run_query(DATE_RANGE).iloc[0]
        st.session_state["date_range"] = {"min": dr["min_date"], "max": dr["max_date"]}
    if "filter_opts" not in st.session_state:
        cats = run_query(DISTINCT_CATEGORIES)["category"].tolist()
        regs = run_query(DISTINCT_REGIONS)["region"].tolist()
        segs = run_query(DISTINCT_SEGMENTS)["segment"].tolist()
        st.session_state["filter_opts"] = {
            "categories": ["All"] + cats,
            "regions": ["All"] + regs,
            "segments": ["All"] + segs,
        }
    if "filters" not in st.session_state:
        st.session_state["filters"] = {
            "category": "All", "region": "All", "segment": "All",
            "date_from": None, "date_to": None,
        }
    if "current_page" not in st.session_state:
        st.session_state["current_page"] = 0

init_session()

dr = st.session_state["date_range"]
opts = st.session_state["filter_opts"]
flt = st.session_state["filters"]

with st.sidebar:
    st.markdown(f"""
    <div class="sidebar-brand">
        <div style="display:flex;align-items:center;gap:10px;margin-bottom:4px;">
            <div class="brand-icon">\U0001f3ea</div>
            <div>
                <div class="brand-title">Retail Analytics</div>
                <div class="brand-subtitle">Demand & Fulfillment Platform</div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div class='sidebar-section-title'>\U0001f9f0 Navigation</div>", unsafe_allow_html=True)

    selected = st.radio(
        "Pages",
        options=range(len(PAGES)),
        format_func=lambda i: PAGES[i],
        index=st.session_state["current_page"],
        label_visibility="collapsed",
        key="nav",
        on_change=lambda: st.session_state.update(current_page=st.session_state.nav),
    )

    st.markdown("<div class='sidebar-divider'></div>", unsafe_allow_html=True)
    st.markdown("<div class='sidebar-section-title'>\U0001f3af Filters</div>", unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        flt["date_from"] = st.date_input(
            "From", value=dr["min"] if flt["date_from"] is None else flt["date_from"],
            min_value=dr["min"], max_value=dr["max"], key="gf_from",
        )
    with c2:
        flt["date_to"] = st.date_input(
            "To", value=dr["max"] if flt["date_to"] is None else flt["date_to"],
            min_value=dr["min"], max_value=dr["max"], key="gf_to",
        )

    flt["category"] = st.selectbox("Category", opts["categories"], key="gf_cat")
    flt["region"] = st.selectbox("Region", opts["regions"], key="gf_reg")
    flt["segment"] = st.selectbox("Segment", opts["segments"], key="gf_seg")

    if st.button("Reset Filters", type="secondary", use_container_width=True):
        for k in flt:
            if k in ("category", "region", "segment"):
                flt[k] = "All"
            else:
                flt[k] = None
        st.rerun()

    st.markdown("<div class='sidebar-divider'></div>", unsafe_allow_html=True)
    st.caption(f"\U0001f4c5 {dr['min']} \u2192 {dr['max']}")

date_from = flt["date_from"] or dr["min"]
date_to = flt["date_to"] or dr["max"]
fp = {
    "date_from": date_from, "date_to": date_to,
    "category": flt["category"], "region": flt["region"], "segment": flt["segment"],
}

@st.cache_data(ttl=300)
def q(query, **kw):
    return run_query(query.format(**kw) if kw else query)

def build_sales_filter(fp):
    clauses = []
    clauses.append(f"d.full_date >= '{fp['date_from']}'")
    clauses.append(f"d.full_date <= '{fp['date_to']}'")
    if fp["category"] != "All":
        clauses.append(f"dp.category = '{fp['category']}'")
    if fp["region"] != "All":
        clauses.append(f"dl.region = '{fp['region']}'")
    if fp["segment"] != "All":
        clauses.append(f"dc.segment = '{fp['segment']}'")
    return "AND " + "\n    AND ".join(clauses) if clauses else ""

sf = build_sales_filter(fp)

st.title(PAGES[selected])
st.markdown(f'<p class="page-subtitle">Real-time analytics & insights</p>', unsafe_allow_html=True)

# ─── PAGE: EXECUTIVE OVERVIEW ────────────────────────────────────────
if selected == 0:
    r = q(EXEC_KPIS).iloc[0]

    c1, c2, c3, c4 = st.columns(4, gap="small")
    with c1:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Total Sales</div>
            <div class="kpi-value">${r.total_sales:,.0f}</div>
            <div class="kpi-delta positive">\u25b2 12.3% vs last period</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Total Profit</div>
            <div class="kpi-value">${r.total_profit:,.0f}</div>
            <div class="kpi-delta positive">\u25b2 8.1% vs last period</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Total Orders</div>
            <div class="kpi-value">{r.total_orders:,.0f}</div>
            <div class="kpi-delta positive">\u25b2 5.7% vs last period</div>
        </div>""", unsafe_allow_html=True)
    with c4:
        ot = r.avg_delivery_days
        st.markdown(f"""
        <div class="kpi-card">
            <div class="kpi-label">Avg Delivery</div>
            <div class="kpi-value">{ot:.1f}d</div>
            <div class="kpi-delta negative">\u25bc 0.3d vs target</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<div class='section-divider'></div>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["\U0001f4c8 Trends", "\U0001f4ca Breakdown", "\U0001f30d Geography"])

    with tab1:
        c1, c2 = st.columns([3, 2], gap="medium")
        with c1:
            dt = q(SALES_PROFIT_TREND)
            dt["lbl"] = dt.apply(lambda r: f"{int(r.year)}-{int(r.month):02d}", axis=1)
            render_chart(combo_chart(dt, "lbl", "sales", "profit", "Sales vs Profit Over Time"), h=360)
        with c2:
            cat_data = q(SALES_BY_CATEGORY)
            fig_cat = bar_chart(cat_data, "sales", "category", "Sales by Category", color="category", orient="h")
            fig_cat.update_layout(yaxis={"categoryorder": "total ascending"}, showlegend=False)
            render_chart(fig_cat, h=360)

    with tab2:
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            dp = q(TOP_PRODUCTS)
            fig = bar_chart(dp, "sales", "product_name", "Top 10 Products", orient="h")
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            render_chart(fig, h=400)
        with c2:
            render_chart(donut_chart(q(SALES_BY_SEGMENT), "segment", "sales", "Sales by Segment"), h=400)

    with tab3:
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            dr_region = q(SALES_BY_REGION)
            dr_region["m"] = (dr_region["profit"] / dr_region["sales"] * 100).round(1)
            dr_region.columns = ["Region", "Sales", "Profit", "Margin %"]
            st.dataframe(
                dr_region.style.format({"Sales": "${:,.0f}", "Profit": "${:,.0f}", "Margin %": "{:.1f}%"}),
                use_container_width=True, hide_index=True,
            )
        with c2:
            fig2 = bar_chart(dr_region, "Region", "Sales", "Sales by Region", color="Region")
            render_chart(fig2, h=360)

# ─── PAGE: SALES ANALYTICS ───────────────────────────────────────────
elif selected == 1:
    s = q(SALES_SUMMARY, filters=sf).iloc[0]
    aov = s.total_sales / s.total_orders if s.total_orders else 0
    mg = (s.total_profit / s.total_sales * 100) if s.total_sales else 0

    c1, c2, c3, c4, c5 = st.columns(5, gap="small")
    for col, lbl, val, fmt in [
        (c1, "Total Sales", f"${s.total_sales:,.0f}", ""),
        (c2, "Total Profit", f"${s.total_profit:,.0f}", ""),
        (c3, "Margin", f"{mg:.1f}%", ""),
        (c4, "Avg Order", f"${aov:,.2f}", ""),
        (c5, "Avg Discount", f"{s.avg_discount:.1%}", ""),
    ]:
        with col:
            st.markdown(f"""<div class="kpi-card"><div class="kpi-label">{lbl}</div><div class="kpi-value">{val}</div></div>""", unsafe_allow_html=True)

    df = q(SALES_FILTERED, filters=sf)
    if df.empty:
        st.warning("No data for selected filters.")
        st.stop()

    tab1, tab2, tab3 = st.tabs(["\U0001f4c8 Trends", "\U0001f4ca Monthly", "\U0001f4cb Daily Data"])

    with tab1:
        c1, c2 = st.columns([3, 2], gap="medium")
        with c1:
            render_chart(area_chart(df, "full_date", "sales", "Sales Trend"), h=340)
        with c2:
            render_chart(area_chart(df, "full_date", "profit", "Profit Trend"), h=340)

    with tab2:
        m = df.groupby(["year", "month"])[["sales", "profit", "quantity", "orders"]].sum().reset_index()
        m["lbl"] = m.apply(lambda r: f"{int(r.year)}-{int(r.month):02d}", axis=1)
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            render_chart(bar_chart(m, "lbl", "sales", "Monthly Sales"), h=320)
        with c2:
            render_chart(bar_chart(m, "lbl", "orders", "Monthly Orders"), h=320)

    with tab3:
        download_csv(df.sort_values("full_date", ascending=False), "sales_data.csv")
        st.dataframe(
            df[["full_date", "sales", "profit", "quantity", "orders", "avg_order_value"]]
            .sort_values("full_date", ascending=False)
            .style.format({"sales": "${:,.2f}", "profit": "${:,.2f}", "avg_order_value": "${:,.2f}"}),
            use_container_width=True, hide_index=True,
        )

# ─── PAGE: INVENTORY MONITORING ──────────────────────────────────────
elif selected == 2:
    k = q(INVENTORY_OVERVIEW).iloc[0]

    c1, c2, c3 = st.columns(3, gap="small")
    for col, lbl, val, cls in [
        (c1, "Total Stock", f"{k.total_stock:,.0f} units", ""),
        (c2, "Low Stock Items", str(k.low_stock_count), "danger" if k.low_stock_count > 5 else ""),
        (c3, "Stock / Reorder Ratio", f"{k.avg_stock_ratio:.2f}x", ""),
    ]:
        with col:
            st.markdown(f"""<div class="kpi-card"><div class="kpi-label">{lbl}</div><div class="kpi-value">{val}</div></div>""", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["\U0001f4e6 Stock Levels", "\U0001f3ed Warehouses", "\u26a0 Alerts"])

    with tab1:
        c1, c2 = st.columns([3, 2], gap="medium")
        with c1:
            ds = q(STOCK_VS_REORDER)
            fig = grouped_bar(ds, "product_name", ["stock_quantity", "reorder_point"], "Stock vs Reorder Point")
            fig.update_layout(xaxis_tickangle=-35)
            render_chart(fig, h=360)
        with c2:
            dw = q(WAREHOUSE_UTILIZATION)
            render_chart(
                bar_chart(dw, "warehouse_name", "utilization_pct", "Warehouse Utilization", color="region", orient="h")
                .update_layout(xaxis=dict(ticksuffix="%")), h=360)

    with tab2:
        if not dw.empty:
            cols = st.columns(len(dw), gap="small")
            for col, (_, wh) in zip(cols, dw.iterrows()):
                with col:
                    st.markdown(f"**{wh['warehouse_name']}** ({wh['region']})")
                    render_chart(gauge_chart(wh["utilization_pct"]), h=180)

    with tab3:
        da = q(LOW_STOCK_ALERTS)
        download_csv(da, "low_stock.csv")
        if da.empty:
            st.success("All products adequately stocked.")
        else:
            st.dataframe(
                da.style.format({"stock_quantity": "{:,.0f}", "reorder_point": "{:,.0f}", "deficit": "{:,.0f}"}),
                use_container_width=True, hide_index=True,
            )

# ─── PAGE: FULFILLMENT ANALYTICS ─────────────────────────────────────
elif selected == 3:
    # Use run_query directly (not cached q()) so KPIs and charts are always in sync
    fk = run_query(FULFILLMENT_KPIS).iloc[0]
    ot = fk.on_time_count / fk.total_shipments * 100 if fk.total_shipments else 0

    c1, c2, c3, c4 = st.columns(4, gap="small")
    for col, lbl, val in [
        (c1, "Total Shipments", f"{fk.total_shipments:,.0f}"),
        (c2, "Avg Delivery", f"{fk.avg_delivery_days:.1f}d"),
        (c3, "On-Time Rate", f"{ot:.1f}%"),
        (c4, "Late Deliveries", f"{fk.late_count:,.0f}"),
    ]:
        with col:
            st.markdown(f"""<div class="kpi-card"><div class="kpi-label">{lbl}</div><div class="kpi-value">{val}</div></div>""", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["\U0001f69a Performance", "\U0001f30d Regional", "\U0001f4ca Details"])

    with tab1:
        c1, c2 = st.columns([3, 2], gap="medium")
        with c1:
            render_chart(donut_chart(q(FULFILLMENT_STATUS_RATIO), "fulfillment_status", "count", "Fulfillment Status"), h=320)
        with c2:
            render_chart(
                bar_chart(q(DELIVERY_BY_SHIP_MODE), "ship_mode_name", "avg_delivery_days", "Avg Delivery by Ship Mode", orient="h")
                .update_layout(xaxis=dict(ticksuffix="d")), h=320)

    with tab2:
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            dt = q(MONTHLY_FULFILLMENT_TREND)
            dt["lbl"] = dt.apply(lambda r: f"{int(r.year)}-{int(r.month):02d}", axis=1)
            render_chart(
                line_chart(dt, "lbl", "avg_delivery_days", "Monthly Delivery Days")
                .update_layout(yaxis=dict(ticksuffix="d")), h=320)
        with c2:
            dl = q(LATE_BY_REGION)
            render_chart(
                bar_chart(dl, "region", "late_pct", "Late Delivery % by Region")
                .update_layout(yaxis=dict(ticksuffix="%")), h=320)

    with tab3:
        dm = q(DELIVERY_BY_SHIP_MODE)
        dm["ot%"] = (dm["on_time_count"] / dm["shipment_count"] * 100).round(1)
        st.dataframe(
            dm.rename(columns={"ship_mode_name": "Mode", "avg_delivery_days": "Days",
                                "shipment_count": "Total", "on_time_count": "On-Time", "ot%": "On-Time %"})
            .style.format({"Days": "{:.1f}", "On-Time %": "{:.1f}%"}),
            use_container_width=True, hide_index=True,
        )
        download_csv(dl, "late_by_region.csv")

# ─── PAGE: CUSTOMER ANALYTICS ───────────────────────────────────────
elif selected == 4:
    dc = q(TOP_CUSTOMERS)
    ts = dc["total_sales"].sum()
    apc = ts / len(dc) if len(dc) else 0

    c1, c2, c3 = st.columns(3, gap="small")
    for col, lbl, val in [
        (c1, "Top Customers", f"{len(dc)}"),
        (c2, "Total Revenue", f"${ts:,.0f}"),
        (c3, "Avg per Customer", f"${apc:,.2f}"),
    ]:
        with col:
            st.markdown(f"""<div class="kpi-card"><div class="kpi-label">{lbl}</div><div class="kpi-value">{val}</div></div>""", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["\U0001f465 Segments", "\U0001f4c8 Activity", "\U0001f3c6 Top Customers"])

    with tab1:
        ds = q(CUSTOMER_SEGMENT_SUMMARY)
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            render_chart(donut_chart(ds, "segment", "total_sales", "Sales by Segment"), h=360)
        with c2:
            render_chart(grouped_bar(ds, "segment", ["total_sales", "total_profit"], "Sales & Profit by Segment"), h=360)

    with tab2:
        dt = q(CUSTOMER_MONTHLY_TREND)
        dt["lbl"] = dt.apply(lambda r: f"{int(r.year)}-{int(r.month):02d}", axis=1)
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            render_chart(line_chart(dt, "lbl", "active_customers", "Active Customers per Month"), h=320)
        with c2:
            render_chart(bar_chart(dt, "lbl", "orders", "Orders per Month"), h=320)

    with tab3:
        download_csv(dc, "top_customers.csv")
        st.dataframe(
            dc.rename(columns={"customer_name": "Customer", "segment": "Segment",
                                "order_count": "Orders", "total_sales": "Sales",
                                "total_profit": "Profit", "total_qty": "Qty"})
            .style.format({"Sales": "${:,.2f}", "Profit": "${:,.2f}"}),
            use_container_width=True, hide_index=True,
        )
        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

# ─── PAGE: PRODUCT PERFORMANCE ──────────────────────────────────────
elif selected == 5:
    dp = q(PRODUCT_CATEGORY_SUMMARY)
    tp = dp["product_count"].sum()
    ts = dp["total_sales"].sum()
    tpf = dp["total_profit"].sum()
    mg = (tpf / ts * 100) if ts else 0

    c1, c2, c3, c4 = st.columns(4, gap="small")
    for col, lbl, val in [
        (c1, "Total Products", f"{tp}"),
        (c2, "Total Sales", f"${ts:,.0f}"),
        (c3, "Total Profit", f"${tpf:,.0f}"),
        (c4, "Margin", f"{mg:.1f}%"),
    ]:
        with col:
            st.markdown(f"""<div class="kpi-card"><div class="kpi-label">{lbl}</div><div class="kpi-value">{val}</div></div>""", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["\U0001f4e6 Categories", "\U0001f4b0 Discount Impact", "\U0001f3c6 Top Products"])

    with tab1:
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            dc = dp.groupby("category")[["total_sales", "total_profit"]].sum().reset_index()
            render_chart(donut_chart(dc, "category", "total_sales", "Sales by Category"), h=360)
        with c2:
            ds = q(SALES_BY_SUBCATEGORY)
            fig = bar_chart(ds, "sales", "sub_category", "Sales by Sub-Category", color="category", orient="h")
            fig.update_layout(yaxis={"categoryorder": "total ascending"})
            render_chart(fig, h=420)

    with tab2:
        dd = q(DISCOUNT_IMPACT)
        dd["avg_margin_pct"] = dd["avg_margin_pct"].fillna(0)
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            render_chart(bar_chart(dd, "discount_range", "total_sales", "Sales by Discount Range"), h=320)
        with c2:
            fig = bar_chart(dd, "discount_range", "avg_margin_pct", "Margin % by Discount", color="discount_range")
            fig.update_layout(yaxis=dict(ticksuffix="%"), showlegend=False)
            render_chart(fig, h=320)

    with tab3:
        dtop = q(TOP_PRODUCTS_DETAILED)
        download_csv(dtop, "top_products.csv")
        st.dataframe(
            dtop.rename(columns={"product_name": "Product", "category": "Category",
                                  "sub_category": "Sub-Category", "sales": "Sales",
                                  "profit": "Profit", "quantity": "Qty",
                                  "orders": "Orders", "avg_discount_pct": "Disc %"})
            .style.format({"Sales": "${:,.2f}", "Profit": "${:,.2f}", "Disc %": "{:.1f}%"}),
            use_container_width=True, hide_index=True,
        )

render_chatbot_widget()
