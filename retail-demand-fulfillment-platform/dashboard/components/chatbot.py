import streamlit as st
from utils.db import run_query
from utils.queries import (
    FULFILLMENT_KPIS,
    SALES_BY_REGION,
    DELIVERY_BY_SHIP_MODE,
)

QUICK_QUESTIONS = [
    "What is the on-time delivery rate?",
    "Which ship mode has the fastest delivery?",
    "How many late deliveries do we have?",
    "Which region has the most shipments?",
    "What is the average delivery time?",
    "How is performance trending over time?",
]


def get_answer(question):
    q = question.lower()
    try:
        if "shipments" in q or "total shipment" in q:
            r = run_query(FULFILLMENT_KPIS).iloc[0]
            return f"**{r.total_shipments:,}** total shipments shipped."

        if "on-time" in q or "on time" in q or "delivery rate" in q:
            r = run_query(FULFILLMENT_KPIS).iloc[0]
            pct = r.on_time_count / r.total_shipments * 100 if r.total_shipments else 0
            return f"**{pct:.1f}%** on-time delivery rate ({r.on_time_count:,} of {r.total_shipments:,} shipments)."

        if "late" in q:
            r = run_query(FULFILLMENT_KPIS).iloc[0]
            return f"**{r.late_count:,}** late deliveries identified."

        if "fastest" in q or "ship mode" in q:
            df = run_query(DELIVERY_BY_SHIP_MODE)
            best = df.loc[df["avg_delivery_days"].idxmin()]
            return f"Fastest ship mode: **{best['ship_mode_name']}** at **{best['avg_delivery_days']:.1f}d** avg delivery."

        if "avg delivery" in q or "average delivery" in q:
            r = run_query(FULFILLMENT_KPIS).iloc[0]
            return f"Average delivery time: **{r.avg_delivery_days:.1f} days**."

        if "region" in q:
            df = run_query(SALES_BY_REGION)
            best = df.loc[df["sales"].idxmax()]
            return f"Top region by sales: **{best['region']}** with **${best['sales']:,.0f}**."

        if "performance" in q or "trending" in q:
            r = run_query(FULFILLMENT_KPIS).iloc[0]
            ot = r.on_time_count / r.total_shipments * 100 if r.total_shipments else 0
            return f"Fulfillment snapshot: **{r.total_shipments:,}** shipments, **{ot:.1f}%** on-time, **{r.avg_delivery_days:.1f}d** avg."

        r = run_query(FULFILLMENT_KPIS).iloc[0]
        ot = r.on_time_count / r.total_shipments * 100 if r.total_shipments else 0
        return f"Fulfillment snapshot: **{r.total_shipments:,}** shipments, **{ot:.1f}%** on-time, **{r.avg_delivery_days:.1f}d** avg."

    except Exception as e:
        return f"Error retrieving data: {str(e)}"


def _init_state():
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []


def render_chatbot_widget():
    _init_state()

    # ── Process chat input (hidden Streamlit widget, triggered by JS) ──
    user_msg = st.chat_input("Ask a question...", key="_chat_input_hidden")
    if user_msg:
        st.session_state.chat_messages.append({"role": "user", "text": user_msg})
        st.session_state.chat_messages.append({"role": "bot", "text": get_answer(user_msg)})
        st.rerun()

    # ── Build messages HTML ──
    messages_html = ""
    if not st.session_state.chat_messages:
        messages_html = '<div class="chat-welcome">Ask a question below to get started</div>'
    else:
        for msg in st.session_state.chat_messages:
            role_class = "user" if msg["role"] == "user" else "bot"
            align_class = "chat-msg-user" if msg["role"] == "user" else "chat-msg-bot"
            escaped_text = msg["text"].replace("<", "&lt;").replace(">", "&gt;")
            messages_html += f'<div class="chat-msg {align_class}"><div class="chat-bubble {role_class}">{escaped_text}</div></div>'

    # ── Build suggestion cards HTML ──
    cards_html = ""
    for i, q in enumerate(QUICK_QUESTIONS):
        safe_q = q.replace("'", "\\'").replace('"', '\\"')
        cards_html += f"""
            <div class="chat-card" onclick="sendQuick({i},'{safe_q}')">
                <span class="chat-card-icon">💬</span>
                <span class="chat-card-text">{q}</span>
            </div>"""

    # ── Render widget HTML structure via st.markdown ──
    # NOTE: onclick handlers call global functions injected by the iframe below.
    st.markdown(f"""
<div id="chatbot-root">
    <button id="chat-fab" class="chat-fab" onclick="if(typeof toggleChat==='function')toggleChat()">💬</button>
    <div id="chat-panel" class="chat-panel">
        <div class="chat-header">
            <div class="chat-header-left">
                <span class="chat-header-icon">🤖</span>
                <span class="chat-header-title">Retail Assistant</span>
            </div>
            <button class="chat-header-close" onclick="if(typeof toggleChat==='function')toggleChat()">✕</button>
        </div>
        <div class="chat-desc">I can help you with common questions about your fulfillment data.</div>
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
""", unsafe_allow_html=True)

    # ── Inject JavaScript via components.html ──
    # Script tags in st.markdown are NOT executed (React dangerouslySetInnerHTML).
    # st.components.v1.html() renders an iframe with srcdoc, where scripts DO execute.
    # The iframe is same-origin, so we can access window.parent.document to interact
    # with the parent page's DOM.
    st.components.v1.html("""
<script>
(function() {
    var w = window.parent;
    var d = w.document;

    // Restore panel state from sessionStorage (persists across reruns within the tab)
    (function() {
        var saved = w.sessionStorage.getItem('chatPanelOpen');
        if (saved === 'true') {
            var p = d.getElementById('chat-panel');
            var f = d.getElementById('chat-fab');
            if (p) p.classList.add('open');
            if (f) f.textContent = '✕';
        }
    })();

    // Toggle chatbot panel open/closed
    w.toggleChat = function() {
        var p = d.getElementById('chat-panel');
        var f = d.getElementById('chat-fab');
        if (!p || !f) return;
        var isOpen = p.classList.toggle('open');
        f.textContent = isOpen ? '✕' : '💬';
        w.sessionStorage.setItem('chatPanelOpen', isOpen ? 'true' : 'false');
        if (isOpen) {
            setTimeout(function() {
                var b = d.getElementById('chat-body');
                if (b) b.scrollTop = b.scrollHeight;
                var inp = d.getElementById('chat-input');
                if (inp) inp.focus();
            }, 350);
        }
    };

    // Forward a text message to the hidden st.chat_input
    function sendMessage(text) {
        var ta = d.querySelector('div[data-testid="stChatInput"] textarea');
        if (!ta) return;
        var setter = Object.getOwnPropertyDescriptor(w.HTMLTextAreaElement.prototype, 'value').set;
        setter.call(ta, text);
        ta.dispatchEvent(new Event('input', {bubbles: true}));
        setTimeout(function() {
            ta.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', bubbles: true, cancelable: true}));
        }, 50);
    }

    // Quick question card click handler
    w.sendQuick = function(idx, text) {
        sendMessage(text);
    };

    // Custom text input handler
    function sendMsg() {
        var inp = d.getElementById('chat-input');
        if (!inp) return;
        var msg = inp.value.trim();
        if (!msg) return;
        inp.value = '';
        sendMessage(msg);
    }

    // Attach send button click
    var sendBtn = d.getElementById('chat-send-btn');
    if (sendBtn) sendBtn.onclick = sendMsg;

    // Attach Enter key on custom input
    var chatInput = d.getElementById('chat-input');
    if (chatInput) {
        chatInput.onkeypress = function(e) {
            if (e.key === 'Enter') {
                sendMsg();
                e.preventDefault();
            }
        };
    }
})();
</script>
""", height=0)
