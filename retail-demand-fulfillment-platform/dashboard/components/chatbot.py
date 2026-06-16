import streamlit as st
from utils.db import run_query
from utils.queries import (
    EXEC_KPIS,
    SALES_BY_CATEGORY,
    SALES_BY_REGION,
    SALES_BY_SEGMENT,
    SALES_SUMMARY,
    TOP_PRODUCTS,
    FULFILLMENT_KPIS,
    DELIVERY_BY_SHIP_MODE,
    LATE_BY_REGION,
    INVENTORY_OVERVIEW,
    LOW_STOCK_ALERTS,
    WAREHOUSE_UTILIZATION,
    STOCK_VS_REORDER,
    TOP_CUSTOMERS,
    CUSTOMER_SEGMENT_SUMMARY,
    CUSTOMER_MONTHLY_TREND,
    PRODUCT_CATEGORY_SUMMARY,
    DISCOUNT_IMPACT,
    SALES_BY_SUBCATEGORY,
    TOP_PRODUCTS_DETAILED,
)

def _q(query, **kw):
    kw.setdefault("filters", "")
    kw.setdefault("date_to", "2099-12-31")
    return run_query(query.format(**kw) if kw else query)

PAGE_QUESTIONS = {
    0: [
        "What are total sales and profit?",
        "How many orders were placed?",
        "What is the average delivery time?",
        "Which category has the highest sales?",
        "Which region has the most sales?",
        "What is the sales trend over time?",
    ],
    1: [
        "What are total sales for this period?",
        "What is the profit margin?",
        "What is the average order value?",
        "Which product has the highest sales?",
        "How many orders were placed?",
        "Which segment has the highest sales?",
    ],
    2: [
        "What is the total stock level?",
        "How many low stock items are there?",
        "Which warehouse has highest utilization?",
        "What products need reordering?",
        "What is the stock to reorder ratio?",
        "Are there any stock alerts?",
    ],
    3: [
        "What is the on-time delivery rate?",
        "Which ship mode is fastest?",
        "How many late deliveries are there?",
        "Which region has the most shipments?",
        "What is the average delivery time?",
        "How is fulfillment trending?",
    ],
    4: [
        "Who are the top customers?",
        "What is the total revenue from customers?",
        "Which segment has the highest sales?",
        "How many active customers are there?",
        "Which customer has the most orders?",
        "What is the average sales per customer?",
    ],
    5: [
        "How many products are there?",
        "What is the total sales by category?",
        "Which category has the highest profit?",
        "What is the overall margin?",
        "How do discounts impact sales?",
        "Which sub-category sells best?",
    ],
}


def get_answer(question):
    q = question.lower()
    try:
        if "total sales and profit" in q or ("total sales" in q and "profit" in q):
            r = _q(EXEC_KPIS).iloc[0]
            return f"**${r.total_sales:,.0f}** total sales, **${r.total_profit:,.0f}** total profit."

        if "how many orders" in q:
            r = _q(EXEC_KPIS).iloc[0]
            return f"**{r.total_orders:,}** orders placed."

        if "average delivery" in q or "avg delivery" in q:
            r = _q(FULFILLMENT_KPIS).iloc[0]
            return f"Average delivery time: **{r.avg_delivery_days:.1f} days**."

        if "profit margin" in q or "margin" in q:
            s = _q(SALES_SUMMARY).iloc[0]
            mg = (s.total_profit / s.total_sales * 100) if s.total_sales else 0
            return f"Profit margin: **{mg:.1f}%**."

        if "average order value" in q or "avg order" in q:
            s = _q(SALES_SUMMARY).iloc[0]
            aov = s.total_sales / s.total_orders if s.total_orders else 0
            return f"Average order value: **${aov:.2f}**."

        if "segment has the highest sales" in q or "which segment" in q:
            df = _q(SALES_BY_SEGMENT)
            if df.empty:
                return "No segment data available."
            best = df.loc[df["sales"].idxmax()]
            return f"Top segment: **{best['segment']}** with **${best['sales']:,.0f}** in sales."

        if "product has the highest sales" in q or "top product" in q:
            df = _q(TOP_PRODUCTS)
            if df.empty:
                return "No product data available."
            best = df.iloc[0]
            return f"Top product: **{best['product_name']}** with **${best['sales']:,.0f}** in sales."

        if "category has the highest sales" in q or "which category" in q:
            df = _q(SALES_BY_CATEGORY)
            if df.empty:
                return "No category data available."
            best = df.loc[df["sales"].idxmax()]
            return f"Top category: **{best['category']}** with **${best['sales']:,.0f}** in sales."

        if "region has the most sales" in q or ("region" in q and "sales" in q):
            df = _q(SALES_BY_REGION)
            if df.empty:
                return "No regional data available."
            best = df.loc[df["sales"].idxmax()]
            return f"Top region by sales: **{best['region']}** with **${best['sales']:,.0f}**."

        if "total sales" in q and "period" in q:
            s = _q(SALES_SUMMARY).iloc[0]
            return f"Total sales for this period: **${s.total_sales:,.0f}**."

        if "on-time" in q or "on time" in q or "delivery rate" in q:
            r = _q(FULFILLMENT_KPIS).iloc[0]
            pct = r.on_time_count / r.total_shipments * 100 if r.total_shipments else 0
            return f"**{pct:.1f}%** on-time delivery rate ({r.on_time_count:,} of {r.total_shipments:,} shipments)."

        if "late" in q and "deliver" in q:
            r = _q(FULFILLMENT_KPIS).iloc[0]
            return f"**{r.late_count:,}** late deliveries identified."

        if "ship mode" in q or "fastest" in q:
            df = _q(DELIVERY_BY_SHIP_MODE)
            if df.empty:
                return "No ship mode data available."
            best = df.loc[df["avg_delivery_days"].idxmin()]
            return f"Fastest ship mode: **{best['ship_mode_name']}** at **{best['avg_delivery_days']:.1f}d** avg delivery."

        if "region has the most shipments" in q:
            df = _q(LATE_BY_REGION)
            if df.empty:
                return "No regional shipment data available."
            best = df.loc[df["total_shipments"].idxmax()]
            return f"**{best['region']}** has the most shipments (**{best['total_shipments']:,}**)."

        if "fulfillment trend" in q or "trending" in q:
            r = _q(FULFILLMENT_KPIS).iloc[0]
            ot = r.on_time_count / r.total_shipments * 100 if r.total_shipments else 0
            return f"Fulfillment snapshot: **{r.total_shipments:,}** shipments, **{ot:.1f}%** on-time, **{r.avg_delivery_days:.1f}d** avg."

        if "total stock" in q:
            r = _q(INVENTORY_OVERVIEW)
            if r.empty:
                return "No inventory data available."
            r = r.iloc[0]
            return f"Total stock level: **{r.total_stock:,.0f}** units."

        if "low stock" in q:
            r = _q(INVENTORY_OVERVIEW)
            if r.empty:
                return "No inventory data available."
            r = r.iloc[0]
            return f"**{r.low_stock_count}** low stock items identified."

        if "warehouse" in q and "utilization" in q:
            df = _q(WAREHOUSE_UTILIZATION)
            if df.empty:
                return "No warehouse data available."
            best = df.loc[df["utilization_pct"].idxmax()]
            return f"Highest utilization: **{best['warehouse_name']}** at **{best['utilization_pct']:.1f}%**."

        if "reorder" in q:
            r = _q(INVENTORY_OVERVIEW)
            if r.empty:
                return "No inventory data available."
            r = r.iloc[0]
            return f"Stock to reorder ratio: **{r.avg_stock_ratio:.2f}x**."

        if "stock alert" in q or "need reorder" in q:
            da = _q(LOW_STOCK_ALERTS)
            if da.empty:
                return "No stock alerts. All products adequately stocked."
            return f"**{len(da)}** products below reorder point. Most critical: **{da.iloc[0]['product_name']}** (deficit **{da.iloc[0]['deficit']:,}** units)."

        if "top customers" in q or "top customer" in q:
            dc = _q(TOP_CUSTOMERS)
            if dc.empty:
                return "No customer data available."
            best = dc.iloc[0]
            return f"Top customer: **{best['customer_name']}** with **${best['total_sales']:,.0f}** in sales."

        if "total revenue from customers" in q:
            dc = _q(TOP_CUSTOMERS)
            if dc.empty:
                return "No customer data available."
            ts = dc["total_sales"].sum()
            return f"Total revenue from top customers: **${ts:,.0f}**."

        if "active customers" in q:
            dt = _q(CUSTOMER_MONTHLY_TREND)
            if dt.empty:
                return "No customer activity data available."
            latest = dt.iloc[-1]
            return f"**{latest['active_customers']:,}** active customers in the latest period."

        if "most orders" in q and "customer" in q:
            dc = _q(TOP_CUSTOMERS)
            if dc.empty:
                return "No customer data available."
            best = dc.loc[dc["order_count"].idxmax()]
            return f"**{best['customer_name']}** has the most orders (**{best['order_count']:,}**)."

        if "sales per customer" in q or "average sales per customer" in q:
            ds = _q(CUSTOMER_SEGMENT_SUMMARY)
            if ds.empty:
                return "No segment data available."
            avg = ds["sales_per_customer"].mean()
            return f"Average sales per customer: **${avg:,.2f}**."

        if "how many products" in q:
            dp = _q(PRODUCT_CATEGORY_SUMMARY)
            if dp.empty:
                return "No product data available."
            tp = dp["product_count"].sum()
            return f"**{tp}** products in total."

        if "sales by category" in q:
            dp = _q(PRODUCT_CATEGORY_SUMMARY)
            if dp.empty:
                return "No category data available."
            dc = dp.groupby("category")[["total_sales", "total_profit"]].sum().reset_index()
            best = dc.loc[dc["total_sales"].idxmax()]
            return f"**{best['category']}** leads with **${best['total_sales']:,.0f}** in sales."

        if "category has the highest profit" in q:
            dp = _q(PRODUCT_CATEGORY_SUMMARY)
            if dp.empty:
                return "No category data available."
            dc = dp.groupby("category")[["total_sales", "total_profit"]].sum().reset_index()
            best = dc.loc[dc["total_profit"].idxmax()]
            return f"**{best['category']}** has the highest profit at **${best['total_profit']:,.0f}**."

        if "overall margin" in q:
            dp = _q(PRODUCT_CATEGORY_SUMMARY)
            if dp.empty:
                return "No product data available."
            ts = dp["total_sales"].sum()
            tpf = dp["total_profit"].sum()
            mg = (tpf / ts * 100) if ts else 0
            return f"Overall margin: **{mg:.1f}%**."

        if "discount" in q:
            dd = _q(DISCOUNT_IMPACT)
            if dd.empty:
                return "No discount data available."
            no_disc = dd[dd["discount_range"] == "0%"]
            high_disc = dd[dd["discount_range"] == "40%+"]
            nd_sales = no_disc["total_sales"].values[0] if not no_disc.empty else 0
            hd_sales = high_disc["total_sales"].values[0] if not high_disc.empty else 0
            return f"Sales with no discount: **${nd_sales:,.0f}**. With 40%+ discount: **${hd_sales:,.0f}**."

        if "sub-category" in q or "sub category" in q:
            ds = _q(SALES_BY_SUBCATEGORY)
            if ds.empty:
                return "No sub-category data available."
            best = ds.loc[ds["sales"].idxmax()]
            return f"Top sub-category: **{best['sub_category']}** ({best['category']}) with **${best['sales']:,.0f}**."

        if "trend" in q or "over time" in q:
            r = _q(EXEC_KPIS).iloc[0]
            return f"Executive snapshot: **${r.total_sales:,.0f}** sales, **${r.total_profit:,.0f}** profit, **{r.total_orders:,}** orders."

        if "shipments" in q:
            r = _q(FULFILLMENT_KPIS).iloc[0]
            return f"**{r.total_shipments:,}** total shipments."

        r = _q(EXEC_KPIS).iloc[0]
        return f"Executive snapshot: **${r.total_sales:,.0f}** sales, **${r.total_profit:,.0f}** profit, **{r.total_orders:,}** orders."

    except Exception as e:
        return f"Error retrieving data: {str(e)}"


def render_chatbot_widget():
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []

    page = st.session_state.get("current_page", 0)
    questions = PAGE_QUESTIONS.get(page, PAGE_QUESTIONS[0])

    # Hidden st.chat_input — submitted via JS (NativeInputValueSetter + keydown Enter)
    user_msg = st.chat_input("Ask a question...", key="_chat_hidden")
    if user_msg:
        st.session_state.chat_messages.append({"role": "user", "text": user_msg})
        st.session_state.chat_messages.append({"role": "bot", "text": get_answer(user_msg)})
        st.rerun()

    # Build cards HTML
    cards_html = ""
    for i, q_text in enumerate(questions):
        safe_q = q_text.replace("'", "\\'").replace('"', '\\"').replace("\n", " ")
        cards_html += f"""<div class="chat-card" onclick="sendQuick({i},'{safe_q}')"><span class="chat-card-icon">💬</span><span class="chat-card-text">{q_text}</span></div>"""

    # Build messages HTML
    messages_html = ""
    if not st.session_state.chat_messages:
        messages_html = '<div class="chat-welcome">Ask a question below to get started</div>'
    else:
        for msg in st.session_state.chat_messages:
            role_class = "user" if msg["role"] == "user" else "bot"
            align_class = "chat-msg-user" if msg["role"] == "user" else "chat-msg-bot"
            escaped_text = msg["text"].replace("<", "&lt;").replace(">", "&gt;")
            messages_html += f'<div class="chat-msg {align_class}"><div class="chat-bubble {role_class}">{escaped_text}</div></div>'

    # st.html() renders content directly (not iframed) and executes scripts when unsafe_allow_javascript=True
    st.html(f"""
<div id="chat-root">
<button id="chat-fab" class="chat-fab" onclick="if(window.toggleChat)window.toggleChat()">💬</button>
<div id="chat-panel" class="chat-panel">
  <div class="chat-header">
    <div class="chat-header-left"><span class="chat-header-icon">🤖</span><span class="chat-header-title">Retail Assistant</span></div>
    <button class="chat-header-close" onclick="if(window.toggleChat)window.toggleChat()">✕</button>
  </div>
  <div class="chat-desc">I can help you with common questions about your data.</div>
  <div class="chat-cards-section">
    <div class="chat-section-label">Popular Questions</div>
    <div class="chat-cards-grid">{cards_html}</div>
  </div>
  <div class="chat-body" id="chat-body">{messages_html}</div>
  <div class="chat-footer">
    <div class="chat-input-row">
      <input type="text" id="chat-input" class="chat-input" placeholder="Ask a question..." autocomplete="off" />
      <button class="chat-send-btn" id="chat-send-btn">➤</button>
    </div>
  </div>
</div>
</div>

<script>
(function() {{
    function init() {{
        // Restore panel state
        var saved = sessionStorage.getItem('chatPanelOpen');
        if (saved === 'true') {{
            var p = document.getElementById('chat-panel');
            var f = document.getElementById('chat-fab');
            if (p) p.classList.add('open');
            if (f) f.textContent = '✕';
        }}

        // Toggle panel
        window.toggleChat = function() {{
            var p = document.getElementById('chat-panel');
            var f = document.getElementById('chat-fab');
            if (!p || !f) return;
            var isOpen = p.classList.toggle('open');
            f.textContent = isOpen ? '✕' : '💬';
            sessionStorage.setItem('chatPanelOpen', isOpen ? 'true' : 'false');
            if (isOpen) {{
                setTimeout(function() {{
                    var b = document.getElementById('chat-body');
                    if (b) b.scrollTop = b.scrollHeight;
                    var inp = document.getElementById('chat-input');
                    if (inp) inp.focus();
                }}, 350);
            }}
        }};

        // Send message to hidden st.chat_input
        function sendMessage(text) {{
            var ta = document.querySelector('div[data-testid="stChatInput"] textarea');
            if (!ta) return;
            var setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
            setter.call(ta, text);
            ta.dispatchEvent(new Event('input', {{bubbles: true}}));
            setTimeout(function() {{
                ta.dispatchEvent(new KeyboardEvent('keydown', {{key: 'Enter', code: 'Enter', bubbles: true, cancelable: true}}));
            }}, 50);
        }}

        // Quick question click
        window.sendQuick = function(idx, text) {{
            sendMessage(text);
        }};

        // Custom text send
        function sendMsg() {{
            var inp = document.getElementById('chat-input');
            if (!inp) return;
            var msg = inp.value.trim();
            if (!msg) return;
            inp.value = '';
            sendMessage(msg);
        }}

        // Attach events (run after brief delay to ensure elements exist)
        var sendBtn = document.getElementById('chat-send-btn');
        if (sendBtn) sendBtn.onclick = sendMsg;
        var chatInput = document.getElementById('chat-input');
        if (chatInput) {{
            chatInput.onkeypress = function(e) {{
                if (e.key === 'Enter') {{
                    sendMsg();
                    e.preventDefault();
                }}
            }};
        }}

        // Also attach via addEventListener for robustness
        var fab = document.getElementById('chat-fab');
        if (fab) fab.addEventListener('click', window.toggleChat);
        var closeBtn = document.querySelector('.chat-header-close');
        if (closeBtn) closeBtn.addEventListener('click', window.toggleChat);
    }}

    // Retry until DOM is ready (st.html might render async)
    if (document.readyState === 'complete') {{
        setTimeout(init, 200);
    }} else {{
        document.addEventListener('DOMContentLoaded', function() {{ setTimeout(init, 200); }});
    }}
}})();
</script>
""", unsafe_allow_javascript=True)
