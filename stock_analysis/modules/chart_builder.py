"""Chart Builder - creates interactive Plotly charts for the UI."""

import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from typing import Optional


COLORS = {
    "primary": "#1f77b4",
    "green": "#2ca02c",
    "red": "#d62728",
    "yellow": "#ff7f0e",
    "purple": "#9467bd",
    "gray": "#7f7f7f",
    "light_bg": "#f8f9fa",
    "dark_bg": "#1a1a2e",
}


def build_price_chart(price_history: pd.DataFrame, company_name: str) -> go.Figure:
    """Build interactive price chart with volume."""
    if price_history is None or price_history.empty:
        return go.Figure().add_annotation(text="No price data available", showarrow=False)

    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.75, 0.25],
        subplot_titles=("Price History", "Volume")
    )

    # Price line
    if "Close" in price_history.columns:
        close = price_history["Close"].dropna()
        dates = close.index

        # Color based on performance
        start_price = close.iloc[0] if len(close) > 0 else 1
        end_price = close.iloc[-1] if len(close) > 0 else 1
        line_color = COLORS["green"] if end_price >= start_price else COLORS["red"]

        fig.add_trace(
            go.Scatter(
                x=dates,
                y=close,
                mode="lines",
                name="Close Price",
                line=dict(color=line_color, width=2),
                hovertemplate="<b>%{x}</b><br>Price: $%{y:.2f}<extra></extra>"
            ),
            row=1, col=1
        )

        # 50-day MA
        if len(close) >= 50:
            ma50 = close.rolling(50).mean()
            fig.add_trace(
                go.Scatter(x=dates, y=ma50, mode="lines", name="MA50",
                           line=dict(color=COLORS["yellow"], width=1, dash="dash"),
                           hovertemplate="MA50: $%{y:.2f}<extra></extra>"),
                row=1, col=1
            )

        # 200-day MA
        if len(close) >= 200:
            ma200 = close.rolling(200).mean()
            fig.add_trace(
                go.Scatter(x=dates, y=ma200, mode="lines", name="MA200",
                           line=dict(color=COLORS["purple"], width=1, dash="dot"),
                           hovertemplate="MA200: $%{y:.2f}<extra></extra>"),
                row=1, col=1
            )

    # Volume bars
    if "Volume" in price_history.columns:
        vol = price_history["Volume"].dropna()
        colors = []
        if "Close" in price_history.columns and "Open" in price_history.columns:
            for i in range(len(price_history)):
                try:
                    c = price_history["Close"].iloc[i]
                    o = price_history["Open"].iloc[i]
                    colors.append(COLORS["green"] if c >= o else COLORS["red"])
                except Exception:
                    colors.append(COLORS["gray"])
        else:
            colors = [COLORS["primary"]] * len(vol)

        fig.add_trace(
            go.Bar(x=vol.index, y=vol, name="Volume",
                   marker_color=colors, opacity=0.6,
                   hovertemplate="Volume: %{y:,.0f}<extra></extra>"),
            row=2, col=1
        )

    fig.update_layout(
        title=f"{company_name} — Price & Volume History",
        template="plotly_dark",
        height=500,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=50, r=50, t=80, b=30),
        xaxis_rangeslider_visible=False,
    )

    return fig


def build_financials_chart(data: dict) -> go.Figure:
    """Build revenue, earnings, and margin trend charts."""
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            "Revenue & Net Income ($B)",
            "Operating & Net Margin (%)",
            "Free Cash Flow ($B)",
            "Key Ratios"
        ),
        vertical_spacing=0.15,
        horizontal_spacing=0.12
    )

    # Revenue and Net Income
    rev = data.get("revenue") or 0
    net_inc = data.get("net_income") or 0
    ebitda = data.get("ebitda") or 0

    financial_data = [
        ("Revenue", rev / 1e9, COLORS["primary"]),
        ("EBITDA", ebitda / 1e9, COLORS["green"]),
        ("Net Income", net_inc / 1e9, COLORS["yellow"]),
    ]

    fig.add_trace(
        go.Bar(
            x=[d[0] for d in financial_data],
            y=[d[1] for d in financial_data],
            marker_color=[d[2] for d in financial_data],
            text=[f"${d[1]:.2f}B" for d in financial_data],
            textposition="auto",
            name="Financials",
            hovertemplate="%{x}: $%{y:.2f}B<extra></extra>"
        ),
        row=1, col=1
    )

    # Margins
    margins = {
        "Gross": (data.get("gross_margin") or 0) * 100,
        "Operating": (data.get("operating_margin") or 0) * 100,
        "Net": (data.get("profit_margin") or 0) * 100,
        "EBITDA": (data.get("ebitda_margin") or 0) * 100,
    }
    margin_colors = [COLORS["green"] if v >= 0 else COLORS["red"] for v in margins.values()]

    fig.add_trace(
        go.Bar(
            x=list(margins.keys()),
            y=list(margins.values()),
            marker_color=margin_colors,
            text=[f"{v:.1f}%" for v in margins.values()],
            textposition="auto",
            name="Margins",
            hovertemplate="%{x} Margin: %{y:.1f}%<extra></extra>"
        ),
        row=1, col=2
    )

    # FCF chart
    fcf = data.get("free_cash_flow") or 0
    ocf = data.get("operating_cash_flow") or 0
    cf_color = COLORS["green"] if fcf >= 0 else COLORS["red"]

    fig.add_trace(
        go.Bar(
            x=["Operating CF", "Free CF"],
            y=[ocf / 1e9, fcf / 1e9],
            marker_color=[COLORS["primary"], cf_color],
            text=[f"${v/1e9:.2f}B" for v in [ocf, fcf]],
            textposition="auto",
            name="Cash Flow",
            hovertemplate="%{x}: $%{y:.2f}B<extra></extra>"
        ),
        row=2, col=1
    )

    # Key Ratios
    ratios = {
        "P/E": data.get("pe_ratio"),
        "P/B": data.get("pb_ratio"),
        "EV/EBITDA": data.get("ev_ebitda"),
        "PEG": data.get("peg_ratio"),
    }
    valid_ratios = {k: v for k, v in ratios.items() if v and v > 0}

    if valid_ratios:
        fig.add_trace(
            go.Bar(
                x=list(valid_ratios.keys()),
                y=list(valid_ratios.values()),
                marker_color=COLORS["purple"],
                text=[f"{v:.1f}x" for v in valid_ratios.values()],
                textposition="auto",
                name="Ratios",
                hovertemplate="%{x}: %{y:.1f}x<extra></extra>"
            ),
            row=2, col=2
        )

    fig.update_layout(
        template="plotly_dark",
        height=500,
        showlegend=False,
        margin=dict(l=50, r=50, t=80, b=30),
        title="Financial Overview"
    )

    return fig


def build_valuation_chart(valuation_results: dict, current_price: float) -> go.Figure:
    """Build valuation comparison chart."""
    models = []
    values = []
    colors_list = []

    for key, val in valuation_results.items():
        if isinstance(val, dict) and val.get("fair_value") and val["fair_value"] > 0:
            models.append(val.get("model", key))
            fv = val["fair_value"]
            values.append(fv)
            colors_list.append(COLORS["green"] if fv > current_price else COLORS["red"])

    if not models:
        return go.Figure().add_annotation(text="No valuation data", showarrow=False)

    fig = go.Figure()

    # Fair value bars
    fig.add_trace(go.Bar(
        x=models,
        y=values,
        name="Fair Value",
        marker_color=colors_list,
        text=[f"${v:.0f}" for v in values],
        textposition="auto",
        hovertemplate="%{x}: $%{y:.2f}<extra></extra>"
    ))

    # Current price line
    if current_price:
        fig.add_hline(
            y=current_price,
            line_dash="dash",
            line_color="white",
            line_width=2,
            annotation_text=f"Current: ${current_price:.2f}",
            annotation_position="top right"
        )

    # Consensus fair value
    consensus = valuation_results.get("consensus_fair_value")
    if consensus:
        fig.add_hline(
            y=consensus,
            line_dash="dot",
            line_color=COLORS["yellow"],
            line_width=2,
            annotation_text=f"Consensus: ${consensus:.2f}",
            annotation_position="bottom right"
        )

    fig.update_layout(
        title="Valuation Analysis — Fair Value by Model",
        template="plotly_dark",
        height=400,
        xaxis_title="Valuation Model",
        yaxis_title="Fair Value ($)",
        margin=dict(l=50, r=50, t=60, b=50),
    )

    return fig


def build_risk_gauge(risk_score: int) -> go.Figure:
    """Build a risk gauge chart."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=risk_score,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": "Risk Score", "font": {"size": 20}},
        delta={"reference": 50, "increasing": {"color": COLORS["red"]}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1},
            "bar": {"color": "darkblue"},
            "bgcolor": "white",
            "borderwidth": 2,
            "bordercolor": "gray",
            "steps": [
                {"range": [0, 30], "color": COLORS["green"]},
                {"range": [30, 50], "color": COLORS["yellow"]},
                {"range": [50, 70], "color": COLORS["yellow"]},
                {"range": [70, 85], "color": "orange"},
                {"range": [85, 100], "color": COLORS["red"]},
            ],
            "threshold": {
                "line": {"color": "red", "width": 4},
                "thickness": 0.75,
                "value": 70
            }
        }
    ))
    fig.update_layout(
        template="plotly_dark",
        height=300,
        margin=dict(l=20, r=20, t=50, b=20)
    )
    return fig


def build_sentiment_gauge(sentiment_score: int) -> go.Figure:
    """Build a sentiment gauge chart."""
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=sentiment_score,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": "Sentiment Score", "font": {"size": 20}},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1},
            "bar": {"color": "navy"},
            "steps": [
                {"range": [0, 30], "color": COLORS["red"]},
                {"range": [30, 45], "color": "orange"},
                {"range": [45, 55], "color": COLORS["yellow"]},
                {"range": [55, 70], "color": "lightgreen"},
                {"range": [70, 100], "color": COLORS["green"]},
            ],
        }
    ))
    fig.update_layout(
        template="plotly_dark",
        height=300,
        margin=dict(l=20, r=20, t=50, b=20)
    )
    return fig


def build_score_radar(score_breakdown: dict) -> go.Figure:
    """Build radar chart for investment score breakdown."""
    categories = []
    values = []
    max_values = []

    for key, val in score_breakdown.items():
        if isinstance(val, dict) and "score" in val:
            categories.append(val.get("label", key))
            values.append(val["score"])
            max_values.append(val["max"])

    if not categories:
        return go.Figure()

    # Normalize to 0-100
    normalized = [v / m * 100 for v, m in zip(values, max_values)]

    fig = go.Figure(data=go.Scatterpolar(
        r=normalized + [normalized[0]],
        theta=categories + [categories[0]],
        fill="toself",
        name="Investment Score",
        line_color=COLORS["primary"],
        fillcolor="rgba(31, 119, 180, 0.3)"
    ))

    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100])
        ),
        showlegend=False,
        template="plotly_dark",
        height=400,
        title="Investment Score Breakdown",
        margin=dict(l=50, r=50, t=60, b=50)
    )

    return fig


def build_scenario_chart(scenarios: dict, current_price: float) -> go.Figure:
    """Build scenario analysis chart."""
    scenario_labels = []
    target_prices = []
    upside_pcts = []
    colors_list = []

    for key in ["bull", "base", "bear"]:
        s = scenarios.get(key, {})
        if s.get("target_price"):
            scenario_labels.append(s.get("label", key.upper()))
            tp = s["target_price"]
            target_prices.append(tp)
            upside = (tp - current_price) / current_price * 100 if current_price else 0
            upside_pcts.append(upside)
            if upside >= 0:
                colors_list.append(COLORS["green"])
            else:
                colors_list.append(COLORS["red"])

    if not scenario_labels:
        return go.Figure()

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=scenario_labels,
        y=target_prices,
        name="Target Price",
        marker_color=colors_list,
        text=[f"${p:.0f}<br>({u:+.0f}%)" for p, u in zip(target_prices, upside_pcts)],
        textposition="auto",
        hovertemplate="%{x}: $%{y:.2f}<extra></extra>"
    ))

    if current_price:
        fig.add_hline(
            y=current_price,
            line_dash="dash",
            line_color="white",
            annotation_text=f"Current: ${current_price:.2f}",
        )

    # Weighted fair value
    wfv = scenarios.get("weighted_fair_value")
    if wfv:
        fig.add_hline(
            y=wfv,
            line_dash="dot",
            line_color=COLORS["yellow"],
            annotation_text=f"Weighted FV: ${wfv:.2f}",
        )

    fig.update_layout(
        title="Bull / Base / Bear Scenario Analysis",
        template="plotly_dark",
        height=400,
        yaxis_title="Target Price ($)",
        margin=dict(l=50, r=50, t=60, b=50),
    )

    return fig


def build_peer_comparison_chart(comparison_table: pd.DataFrame, metric: str = "Revenue Growth %") -> go.Figure:
    """Build peer comparison bar chart."""
    if comparison_table is None or comparison_table.empty:
        return go.Figure()

    if metric not in comparison_table.columns:
        available = [c for c in comparison_table.columns if c not in ["_is_target", "Company"]]
        metric = available[0] if available else "Revenue Growth %"

    df = comparison_table[["Company", metric, "_is_target"]].dropna(subset=[metric])
    if df.empty:
        return go.Figure()

    df = df.sort_values(metric, ascending=False)

    colors_list = []
    for _, row in df.iterrows():
        if row.get("_is_target"):
            colors_list.append(COLORS["yellow"])
        else:
            colors_list.append(COLORS["primary"])

    fig = go.Figure(go.Bar(
        x=df["Company"],
        y=df[metric],
        marker_color=colors_list,
        text=df[metric].apply(lambda v: f"{v:.1f}" if v is not None else "N/A"),
        textposition="auto",
        hovertemplate="%{x}: %{y:.1f}<extra></extra>"
    ))

    fig.update_layout(
        title=f"Peer Comparison: {metric}",
        template="plotly_dark",
        height=400,
        xaxis_title="Company",
        yaxis_title=metric,
        margin=dict(l=50, r=50, t=60, b=80),
    )

    return fig
