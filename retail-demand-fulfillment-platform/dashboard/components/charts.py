import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
_PRIMARY = "#1a5a9c"
_SECONDARY = "#2a7abf"
_ACCENT = "#f0a030"
_GRAY = "#6a8aa8"
_LIGHT_BG = "rgba(26,90,156,0.10)"
_DANGER = "#d94a3a"
_SUCCESS = "#1a8a4c"
_WARNING = "#e8a030"

_COLORS = ["#1a5a9c", "#4a8fc4", "#8ab8df", "#f0a030", "#5a7a9a", "#9ab8ce", "#102f4a", "#c8d8e8"]

_titles = {
    "font": dict(family="Inter", size=13, color="#0f2a4a"),
    "y": 0.96,
}

def _style(fig, h=320, margins=(30, 16, 44, 36)):
    fig.update_layout(
        template="none", height=h, hovermode="x unified",
        margin=dict(l=margins[0], r=margins[1], t=margins[2], b=margins[3]),
        font=dict(family="Inter, -apple-system, sans-serif", size=12, color="#0f2a4a"),
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        title=dict(text="", x=0, xanchor="left", y=0.97, font=dict(size=14, family="Inter", color="#0f2a4a")),
        legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="left", x=0, font=dict(size=11), bgcolor="rgba(255,255,255,0)", bordercolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#ffffff", bordercolor="#e8edf4", font=dict(size=12, family="Inter", color="#0f2a4a")),
    )
    fig.update_xaxes(
        showgrid=False, zeroline=False, linecolor="#eef2f8", tickfont=dict(size=11, color="#4a6a88"),
        title_font=dict(size=11, color="#6a8aa8"), automargin=True, showline=True,
    )
    fig.update_yaxes(
        showgrid=True, gridcolor="#f0f4fa", zeroline=False, linecolor="#eef2f8", tickfont=dict(size=11, color="#4a6a88"),
        title_font=dict(size=11, color="#6a8aa8"), automargin=True, showline=True,
    )
    return fig

def line_chart(df, x, y, title, markers=True, color=None):
    fig = px.line(df, x=x, y=y, color=color, markers=markers, color_discrete_sequence=_COLORS)
    fig.update_traces(line=dict(width=2), marker=dict(size=5))
    return _style(fig.update_layout(title=dict(text=title)))

def bar_chart(df, x, y, title, color=None, orient="v"):
    fig = px.bar(df, x=x if orient == "v" else y, y=y if orient == "v" else x,
                 color=color, orientation="v" if orient == "v" else "h",
                 color_discrete_sequence=_COLORS, text_auto=False)
    fig.update_traces(marker_line_width=0, marker=dict(line=dict(width=0)), opacity=0.92, textfont=dict(size=11))
    if orient == "v":
        fig.update_layout(xaxis_tickangle=-35)
    else:
        fig.update_layout(yaxis=dict(autorange="reversed"), hovermode="closest", bargap=0.34)
        fig.update_xaxes(showgrid=True, gridcolor="#edf2f7")
        fig.update_yaxes(showgrid=False)
    fig.update_layout(uniformtext_minsize=10, uniformtext_mode="hide")
    return _style(fig.update_layout(title=dict(text=title)))

def area_chart(df, x, y, title):
    fig = px.area(df, x=x, y=y, color_discrete_sequence=[_PRIMARY])
    fig.update_traces(line=dict(width=2, color=_PRIMARY), fillcolor=_LIGHT_BG)
    return _style(fig.update_layout(title=dict(text=title)))

def donut_chart(df, labels, values, title):
    fig = go.Figure(data=[go.Pie(
        labels=df[labels], values=df[values], hole=0.55,
        marker=dict(colors=_COLORS),
        textinfo="percent",
        textfont=dict(size=11, color="#1a2234"),
        insidetextorientation="horizontal",
        rotation=45, direction="clockwise",
    )])
    fig.update_traces(showlegend=True, hovertemplate="<b>%{label}</b><br>%{value:,.0f}<br>%{percent}<extra></extra>")
    return _style(fig.update_layout(title=dict(text=title)), h=320)

def combo_chart(df, x, bar_col, line_col, title):
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df[x], y=df[bar_col], name=bar_col, marker_color=_PRIMARY, yaxis="y", opacity=0.9))
    fig.add_trace(go.Scatter(x=df[x], y=df[line_col], name=line_col, marker_color=_ACCENT, yaxis="y2",
                             mode="lines+markers", line=dict(width=2.5), marker=dict(size=5)))
    fig.update_layout(
        yaxis=dict(title=None, side="left", tickprefix="$", tickformat="~s"),
        yaxis2=dict(title=None, side="right", overlaying="y", tickprefix="$", tickformat="~s", showgrid=False),
        bargap=0.18,
    )
    return _style(fig.update_layout(title=dict(text=title)))

def grouped_bar(df, x, columns, title):
    fig = go.Figure()
    for i, c in enumerate(columns):
        fig.add_trace(go.Bar(name=c, x=df[x], y=df[c], marker_color=_COLORS[i % len(_COLORS)], opacity=0.85, texttemplate="%{y:.0f}", textposition="auto"))
    fig.update_layout(barmode="group", xaxis_tickangle=-20)
    return _style(fig.update_layout(title=dict(text=title)))

def stacked_bar(df, x, y, color, title):
    fig = px.bar(df, x=x, y=y, color=color, color_discrete_sequence=_COLORS)
    fig.update_layout(barmode="stack")
    fig.update_traces(marker_line_width=0)
    return _style(fig.update_layout(title=dict(text=title)))

def scatter_chart(df, x, y, title, color=None, size=None):
    fig = px.scatter(df, x=x, y=y, color=color, size=size, color_discrete_sequence=_COLORS)
    fig.update_traces(marker=dict(line=dict(width=1, color="#ffffff")), opacity=0.7)
    return _style(fig.update_layout(title=dict(text=title)))

def gauge_chart(value, label=""):
    value = float(value or 0)
    upper = max(100, int((value + 49) // 50 * 50))
    bar_color = _DANGER if value > 100 else _PRIMARY
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value,
        number=dict(suffix="%", font=dict(size=18, color="#1a2234")),
        gauge=dict(
            axis=dict(range=[0, upper], tickwidth=1, tickfont=dict(size=11)),
            bar=dict(color=bar_color, thickness=0.4), bgcolor="#ffffff",
            borderwidth=1, bordercolor="#e8ecf2",
            steps=[
                dict(range=[0, min(70, upper)], color="#f0f7ff"),
                dict(range=[70, min(100, upper)], color="#e0edff"),
                dict(range=[100, upper], color="#fdeceb"),
            ],
            threshold=dict(line=dict(color=_ACCENT, width=3), thickness=0.75, value=value),
        ),
    ))
    fig.update_layout(height=160, margin=dict(l=20, r=20, t=10, b=10), paper_bgcolor="#ffffff", font=dict(family="Inter"))
    return fig

def render_chart(fig, h=320):
    fig.update_layout(height=h)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False, "staticPlot": False, "responsive": True})

def download_csv(df, name="data.csv"):
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button(label="\U0001f4e5 Download CSV", data=csv, file_name=name, mime="text/csv", use_container_width=False)
