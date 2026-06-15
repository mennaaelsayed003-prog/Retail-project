import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
import pandas as pd

_PRIMARY = "#164a8c"
_SECONDARY = "#1f72b8"
_ACCENT = "#f6a000"
_GRAY = "#6d829c"
_LIGHT_BG = "rgba(31,114,184,0.12)"
_DANGER = "#d43f2c"
_SUCCESS = "#2b8a3e"
_WARNING = "#f0a53b"

_COLORS = ["#164a8c", "#1f72b8", "#62a1e7", "#f6a000", "#4c6e9d", "#7da7d4", "#102f55", "#c3d6ee"]

_titles = {
    "font": dict(family="Inter", size=13, color="#1a2234"),
    "y": 0.96,
}

def _style(fig, h=320, margins=(14, 14, 24, 14)):
    fig.update_layout(
        template="none", height=h, hovermode="x unified",
        margin=dict(l=margins[0], r=margins[1], t=margins[2], b=margins[3]),
        font=dict(family="Inter, -apple-system, sans-serif", size=12, color="#1a2234"),
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        title=dict(text="", x=0.01, xanchor="left", y=0.96, font=dict(size=14, family="Inter", color="#1a2234")),
        legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="left", x=0, font=dict(size=11), bgcolor="rgba(255,255,255,0)", bordercolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#ffffff", bordercolor="#e8ecf2", font=dict(size=12, family="Inter", color="#1a2234")),
    )
    fig.update_xaxes(
        showgrid=False, linecolor="#e8ecf2", tickfont=dict(size=11, color="#4a5b7a"),
        title_font=dict(size=11, color="#6b7d9e"), automargin=True,
    )
    fig.update_yaxes(
        showgrid=True, gridcolor="#f0f3f7", linecolor="#e8ecf2", tickfont=dict(size=11, color="#4a5b7a"),
        title_font=dict(size=11, color="#6b7d9e"), automargin=True,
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
    fig.update_traces(marker_line_width=0, marker=dict(line=dict(width=0)), textfont=dict(size=11))
    if orient == "v":
        fig.update_layout(xaxis_tickangle=-35)
    else:
        fig.update_layout(yaxis=dict(autorange="reversed"))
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
        textinfo="label+percent",
        textfont=dict(size=11, color="#1a2234"),
        insidetextorientation="horizontal",
        rotation=45, direction="clockwise",
    )])
    fig.update_traces(showlegend=False)
    return _style(fig.update_layout(title=dict(text=title)), h=320)

def combo_chart(df, x, bar_col, line_col, title):
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df[x], y=df[bar_col], name=bar_col, marker_color=_PRIMARY, yaxis="y", opacity=0.85))
    fig.add_trace(go.Scatter(x=df[x], y=df[line_col], name=line_col, marker_color=_ACCENT, yaxis="y2",
                             mode="lines+markers", line=dict(width=2.5), marker=dict(size=5)))
    fig.update_layout(yaxis=dict(title=None, side="left"), yaxis2=dict(title=None, side="right", overlaying="y"))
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
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value,
        number=dict(suffix="%", font=dict(size=18, color="#1a2234")),
        gauge=dict(
            axis=dict(range=[0, 100], tickwidth=1, tickfont=dict(size=11)),
            bar=dict(color=_PRIMARY, thickness=0.4), bgcolor="#ffffff",
            borderwidth=1, bordercolor="#e8ecf2",
            steps=[
                dict(range=[0, 40], color="#f0f7ff"),
                dict(range=[40, 70], color="#e0edff"),
                dict(range=[70, 100], color="#d0e3fc"),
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
