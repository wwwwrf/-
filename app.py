"""
AI Institutional Stock Analysis Platform
منصة تحليل الأسهم المؤسسية بالذكاء الاصطناعي
"""

import os
import sys
import streamlit as st
import pandas as pd

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

from stock_analysis.modules.orchestrator import AnalysisOrchestrator
from stock_analysis.modules.chart_builder import (
    build_price_chart, build_financials_chart, build_valuation_chart,
    build_risk_gauge, build_sentiment_gauge, build_score_radar,
    build_scenario_chart, build_peer_comparison_chart
)

# ─────────────────────────────────────────────────────────────────────────────
# Page Config
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Stock Analysis Platform | منصة تحليل الأسهم",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─────────────────────────────────────────────────────────────────────────────
# Custom CSS
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 1rem;
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        border-radius: 12px;
        margin-bottom: 1.5rem;
    }
    .main-header h1 { color: #e0e0e0; font-size: 2rem; margin-bottom: 0.2rem; }
    .main-header p { color: #a0aec0; font-size: 0.95rem; }

    .decision-box-buy {
        background: linear-gradient(135deg, #1a4a1a, #2d7a2d);
        border: 2px solid #2ca02c;
        border-radius: 12px;
        padding: 1.5rem;
        text-align: center;
        margin: 1rem 0;
    }
    .decision-box-watch {
        background: linear-gradient(135deg, #4a3a0a, #8a6a1a);
        border: 2px solid #ff7f0e;
        border-radius: 12px;
        padding: 1.5rem;
        text-align: center;
        margin: 1rem 0;
    }
    .decision-box-avoid {
        background: linear-gradient(135deg, #4a1a1a, #8a2d2d);
        border: 2px solid #d62728;
        border-radius: 12px;
        padding: 1.5rem;
        text-align: center;
        margin: 1rem 0;
    }
    .decision-box-blocked {
        background: linear-gradient(135deg, #1a1a4a, #2d2d8a);
        border: 2px solid #9467bd;
        border-radius: 12px;
        padding: 1.5rem;
        text-align: center;
        margin: 1rem 0;
    }
    .metric-card {
        background: #1e2a3a;
        border-radius: 8px;
        padding: 0.8rem;
        margin: 0.3rem 0;
        border-left: 4px solid #1f77b4;
    }
    .red-flag {
        background: rgba(214, 39, 40, 0.1);
        border-left: 4px solid #d62728;
        border-radius: 4px;
        padding: 0.6rem;
        margin: 0.3rem 0;
        font-size: 0.9rem;
    }
    .green-flag {
        background: rgba(44, 160, 44, 0.1);
        border-left: 4px solid #2ca02c;
        border-radius: 4px;
        padding: 0.6rem;
        margin: 0.3rem 0;
        font-size: 0.9rem;
    }
    .section-header {
        font-size: 1.1rem;
        font-weight: 700;
        color: #63b3ed;
        border-bottom: 2px solid #2d4a6e;
        padding-bottom: 0.3rem;
        margin: 1rem 0 0.7rem 0;
    }
    .stExpander { border-radius: 8px !important; }
    div[data-testid="stMetricValue"] { font-size: 1.4rem !important; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="main-header">
    <h1>📊 AI Institutional Stock Analysis Platform</h1>
    <p>منصة تحليل الأسهم المؤسسية بالذكاء الاصطناعي | Powered by Claude Opus 4.6</p>
    <p style="font-size:0.8rem;color:#718096;">
        Multi-source Data • AI Financial Analyst • Risk Detection • Valuation Engine • Investment Decision
    </p>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Configuration")

    # API Keys
    with st.expander("🔑 API Keys", expanded=True):
        anthropic_key = st.text_input(
            "Anthropic API Key",
            value=os.getenv("ANTHROPIC_API_KEY", ""),
            type="password",
            help="Required for AI analysis"
        )
        fmp_key = st.text_input(
            "Financial Modeling Prep Key (optional)",
            value=os.getenv("FMP_API_KEY", ""),
            type="password"
        )
        alpha_key = st.text_input(
            "Alpha Vantage Key (optional)",
            value=os.getenv("ALPHA_VANTAGE_KEY", ""),
            type="password"
        )

    # Demo mode toggle
    st.markdown("---")
    demo_mode = st.checkbox(
        "Demo Mode (use sample data)",
        value=os.getenv("DEMO_MODE", "").lower() in ("1", "true", "yes"),
        help="Use demo data when Yahoo Finance is unavailable"
    )
    if demo_mode:
        os.environ["DEMO_MODE"] = "1"
        st.caption("Demo mode: AAPL, MSFT, NVDA have rich mock data")
    else:
        os.environ["DEMO_MODE"] = ""

    # Set environment variables
    if anthropic_key:
        os.environ["ANTHROPIC_API_KEY"] = anthropic_key
    if fmp_key:
        os.environ["FMP_API_KEY"] = fmp_key
    if alpha_key:
        os.environ["ALPHA_VANTAGE_KEY"] = alpha_key

    st.markdown("---")

    # Popular symbols
    st.markdown("### 📈 Popular Symbols")
    popular = {
        "US Tech": ["AAPL", "MSFT", "GOOGL", "NVDA", "META"],
        "Saudi (Tadawul)": ["2222.SR", "1120.SR", "2010.SR"],
        "Energy": ["XOM", "CVX", "COP"],
        "Finance": ["JPM", "BAC", "GS"],
    }

    for category, symbols in popular.items():
        st.markdown(f"**{category}**")
        cols = st.columns(len(symbols))
        for i, sym in enumerate(symbols):
            if cols[i].button(sym, key=f"btn_{sym}", use_container_width=True):
                st.session_state["symbol_input"] = sym

    st.markdown("---")
    st.markdown("### 📚 About")
    st.markdown("""
    **AI Agents:**
    - 🔍 Financial Analyst
    - ⚠️ Risk Detector
    - 📈 Forecast Engine
    - 💭 Sentiment Analyzer
    - 🚀 Multi-Bagger Finder
    - 🎯 Decision Engine

    **Data Sources:**
    - Yahoo Finance (primary)
    - Financial Modeling Prep
    - Alpha Vantage
    - Saudi Exchange (limited)
    """)


# ─────────────────────────────────────────────────────────────────────────────
# Main Input
# ─────────────────────────────────────────────────────────────────────────────
col_input, col_btn = st.columns([4, 1])

with col_input:
    default_symbol = st.session_state.get("symbol_input", "")
    symbol = st.text_input(
        "Enter Stock Symbol / رمز السهم",
        value=default_symbol,
        placeholder="e.g., AAPL, MSFT, NVDA, 2222.SR",
        label_visibility="collapsed"
    ).strip().upper()

with col_btn:
    analyze_clicked = st.button("🔍 Analyze", type="primary", use_container_width=True)

# Quick info row
if symbol:
    st.caption(f"Analyzing: **{symbol}** | Yahoo Finance + AI Analysis by Claude Opus 4.6")


# ─────────────────────────────────────────────────────────────────────────────
# Analysis
# ─────────────────────────────────────────────────────────────────────────────
if analyze_clicked and symbol:
    if not os.getenv("ANTHROPIC_API_KEY"):
        st.warning("⚠️ No Anthropic API Key — AI agents will show placeholder text. Enter your key for full AI analysis.")

    if os.getenv("DEMO_MODE") == "1":
        st.info("ℹ️ Running in Demo Mode — using sample financial data. Real analysis uses live Yahoo Finance data.")

    # Progress tracking
    progress_bar = st.progress(0)
    status_text = st.empty()

    def progress_callback(step: str, pct: int):
        progress_bar.progress(pct / 100)
        status_text.text(f"⏳ {step}")

    # Run analysis
    orchestrator = AnalysisOrchestrator()

    with st.spinner(""):
        results = orchestrator.analyze(symbol, progress_callback)

    progress_bar.progress(1.0)
    status_text.empty()

    # ── DECISION BLOCKED ─────────────────────────────
    if results.get("status") == "blocked":
        st.markdown(f"""
        <div class="decision-box-blocked">
            <h2>⛔ DECISION BLOCKED</h2>
            <h3>قرار موقوف - بيانات غير كافية</h3>
            <p style="color:#c0c0d0">{results.get('block_reason', 'Insufficient data for analysis')}</p>
        </div>
        """, unsafe_allow_html=True)
        st.stop()

    data = results.get("data", {})

    # ─────────────────────────────────────────────────
    # Company Header
    # ─────────────────────────────────────────────────
    company_name = data.get("company_name", symbol)
    current_price = data.get("current_price")
    target_price = data.get("target_price")
    sector = data.get("sector", "N/A")
    country = data.get("country", "N/A")
    exchange = data.get("exchange", "N/A")
    currency = data.get("currency", "USD")

    st.markdown(f"## {company_name} ({symbol})")

    top_cols = st.columns(6)
    price_str = f"${current_price:.2f}" if current_price else "N/A"
    target_str = f"${target_price:.2f}" if target_price else "N/A"
    upside = ((target_price - current_price) / current_price * 100) if (target_price and current_price) else None
    upside_str = f"{upside:+.1f}%" if upside is not None else "N/A"
    upside_delta = f"{upside:.1f}%" if upside else None

    top_cols[0].metric("Current Price", price_str)
    top_cols[1].metric("Analyst Target", target_str, delta=upside_delta)
    top_cols[2].metric("Market Cap", _fmt_large(data.get("market_cap")))
    top_cols[3].metric("P/E Ratio", f"{data.get('pe_ratio') or 0:.1f}x" if data.get('pe_ratio') else "N/A")
    top_cols[4].metric("Revenue Growth", f"{(data.get('revenue_growth') or 0)*100:.1f}%")
    top_cols[5].metric("Net Margin", f"{(data.get('profit_margin') or 0)*100:.1f}%")

    st.caption(f"📍 {sector} | {data.get('industry', 'N/A')} | {country} | {exchange} | {currency} | Sources: {', '.join(data.get('sources_used', []))}")

    # Data conflicts warning
    if data.get("data_conflicts"):
        with st.expander("⚠️ Data Discrepancies Detected", expanded=False):
            for conflict in data["data_conflicts"]:
                st.warning(conflict)

    st.markdown("---")

    # ─────────────────────────────────────────────────
    # DECISION BOX (prominent)
    # ─────────────────────────────────────────────────
    decision_result = results.get("decision", {})
    decision = decision_result.get("decision", {})
    score_breakdown = decision_result.get("score_breakdown", {})
    total_score = score_breakdown.get("total", 0)
    action = decision.get("action", "WATCH")

    box_class = {
        "BUY": "decision-box-buy",
        "WATCH": "decision-box-watch",
        "AVOID": "decision-box-avoid",
    }.get(action, "decision-box-watch")

    emoji = decision.get("emoji", "👀")
    label = decision.get("label", action)
    conviction = decision.get("conviction", "MEDIUM")

    st.markdown(f"""
    <div class="{box_class}">
        <h2 style="font-size:2.5rem;margin:0">{emoji} {label}</h2>
        <p style="font-size:1.1rem;color:#c0c0d0;margin:0.3rem 0">
            Investment Score: <strong style="font-size:1.5rem">{total_score}/100</strong> | Conviction: {conviction}
        </p>
    </div>
    """, unsafe_allow_html=True)

    # ─────────────────────────────────────────────────
    # Tabs
    # ─────────────────────────────────────────────────
    tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8 = st.tabs([
        "📊 Overview", "🤖 AI Analysis", "⚖️ Valuation",
        "⚠️ Risk", "📈 Forecast", "🏢 Peers",
        "💭 Sentiment", "🎯 Decision"
    ])

    # ────────────────────────────────────
    # TAB 1: OVERVIEW
    # ────────────────────────────────────
    with tab1:
        col_left, col_right = st.columns([3, 2])

        with col_left:
            # Price Chart
            price_history = data.get("price_history")
            fig_price = build_price_chart(price_history, company_name)
            st.plotly_chart(fig_price, use_container_width=True)

        with col_right:
            # Key metrics
            st.markdown('<div class="section-header">Key Financial Metrics</div>', unsafe_allow_html=True)

            metrics_grid = [
                ("Revenue", _fmt_large(data.get("revenue"))),
                ("EBITDA", _fmt_large(data.get("ebitda"))),
                ("Net Income", _fmt_large(data.get("net_income"))),
                ("Free Cash Flow", _fmt_large(data.get("free_cash_flow"))),
                ("Gross Margin", _fmt_pct(data.get("gross_margin"))),
                ("Operating Margin", _fmt_pct(data.get("operating_margin"))),
                ("Net Margin", _fmt_pct(data.get("profit_margin"))),
                ("ROE", _fmt_pct(data.get("roe"))),
                ("ROA", _fmt_pct(data.get("roa"))),
                ("Debt/Equity", f"{data.get('debt_to_equity') or 0:.1f}x" if data.get('debt_to_equity') else "N/A"),
                ("Current Ratio", f"{data.get('current_ratio') or 0:.2f}x" if data.get('current_ratio') else "N/A"),
                ("Beta", f"{data.get('beta') or 0:.2f}" if data.get('beta') else "N/A"),
                ("Dividend Yield", _fmt_pct(data.get("dividend_yield"))),
                ("EPS (TTM)", f"${data.get('eps') or 0:.2f}" if data.get('eps') else "N/A"),
                ("52W High", f"${data.get('52w_high') or 0:.2f}" if data.get('52w_high') else "N/A"),
                ("52W Low", f"${data.get('52w_low') or 0:.2f}" if data.get('52w_low') else "N/A"),
            ]

            m_col1, m_col2 = st.columns(2)
            for i, (label_m, value_m) in enumerate(metrics_grid):
                if i % 2 == 0:
                    m_col1.metric(label_m, value_m)
                else:
                    m_col2.metric(label_m, value_m)

        # Financial overview chart
        fig_fin = build_financials_chart(data)
        st.plotly_chart(fig_fin, use_container_width=True)

        # Company description
        desc = data.get("description", "")
        if desc:
            with st.expander("📋 Business Description"):
                st.write(desc)

    # ────────────────────────────────────
    # TAB 2: AI ANALYSIS
    # ────────────────────────────────────
    with tab2:
        # Financial Report
        with st.expander("🤖 AI Financial Analyst Report", expanded=True):
            financial_report = results.get("financial_report", "")
            if financial_report and not financial_report.startswith("[Error"):
                st.markdown(financial_report)
            else:
                st.warning("Financial analysis not available. Check your API key.")

        # Earnings Quality
        with st.expander("💰 Earnings Quality Analysis"):
            eq = results.get("earnings_quality", "")
            if eq and not eq.startswith("[Error"):
                st.markdown(eq)

    # ────────────────────────────────────
    # TAB 3: VALUATION
    # ────────────────────────────────────
    with tab3:
        valuation = results.get("valuation", {})

        if valuation and not valuation.get("error"):
            # Verdict header
            verdict = valuation.get("verdict", "N/A")
            consensus_fv = valuation.get("consensus_fair_value")
            upside_v = valuation.get("upside_pct")

            v_col1, v_col2, v_col3 = st.columns(3)
            v_col1.metric("Consensus Fair Value",
                          f"${consensus_fv:.2f}" if consensus_fv else "N/A",
                          delta=f"{upside_v:.1f}% upside" if upside_v else None)
            v_col2.metric("Fair Value Range",
                          f"${valuation.get('fair_value_low', 0):.0f} - ${valuation.get('fair_value_high', 0):.0f}" if valuation.get('fair_value_low') else "N/A")
            v_col3.metric("Valuation Verdict", verdict)

            # Valuation chart
            fig_val = build_valuation_chart(valuation, current_price or 0)
            st.plotly_chart(fig_val, use_container_width=True)

            # Model details
            st.markdown("### Valuation Model Details")
            model_cols = st.columns(5)
            models_list = ["pe_model", "ev_ebitda_model", "dcf_model", "peg_model", "fcf_yield_model"]

            for i, model_key in enumerate(models_list):
                model_data = valuation.get(model_key, {})
                if isinstance(model_data, dict):
                    fv = model_data.get("fair_value")
                    with model_cols[i]:
                        st.markdown(f"**{model_data.get('model', model_key)}**")
                        if fv:
                            color = "🟢" if fv > (current_price or 0) else "🔴"
                            st.markdown(f"{color} **${fv:.2f}**")
                        else:
                            st.markdown("⚪ N/A")
                        st.caption(model_data.get("description", ""))

    # ────────────────────────────────────
    # TAB 4: RISK
    # ────────────────────────────────────
    with tab4:
        risk_results = results.get("risk", {})

        if risk_results and not risk_results.get("error"):
            risk_score = risk_results.get("risk_score", 50)
            red_flags = risk_results.get("red_flags", [])

            r_col1, r_col2 = st.columns([1, 2])

            with r_col1:
                fig_risk = build_risk_gauge(risk_score)
                st.plotly_chart(fig_risk, use_container_width=True)

                # Risk level
                if risk_score >= 70:
                    st.error(f"🔴 HIGH RISK (Score: {risk_score}/100)")
                elif risk_score >= 50:
                    st.warning(f"🟡 MODERATE RISK (Score: {risk_score}/100)")
                else:
                    st.success(f"🟢 LOW RISK (Score: {risk_score}/100)")

            with r_col2:
                st.markdown("### Red Flags Detected")
                if red_flags:
                    for flag in red_flags:
                        severity = flag.get("severity", "MEDIUM")
                        icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢"}.get(severity, "⚪")
                        st.markdown(f"""
                        <div class="red-flag">
                            {icon} <strong>[{severity}]</strong> {flag.get('flag', '')}<br>
                            <small style="color:#a0aec0">{flag.get('detail', '')}</small>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.markdown('<div class="green-flag">✅ No significant red flags detected</div>',
                                unsafe_allow_html=True)

            # AI Risk Analysis
            with st.expander("🤖 AI Risk Analysis Report", expanded=True):
                ai_risk = risk_results.get("ai_analysis", "")
                if ai_risk:
                    st.markdown(ai_risk)

    # ────────────────────────────────────
    # TAB 5: FORECAST
    # ────────────────────────────────────
    with tab5:
        forecast_results = results.get("forecast", {})

        if forecast_results and not forecast_results.get("error"):
            scenarios = forecast_results.get("scenarios", {})

            # Scenario cards
            if scenarios:
                f_col1, f_col2, f_col3 = st.columns(3)
                scenario_cols = {"bull": f_col1, "base": f_col2, "bear": f_col3}
                scenario_colors = {"bull": "green", "base": "blue", "bear": "red"}
                scenario_icons = {"bull": "🐂", "base": "⚖️", "bear": "🐻"}

                for key, col in scenario_cols.items():
                    s = scenarios.get(key, {})
                    if s:
                        col.markdown(f"""
                        **{scenario_icons[key]} {s.get('label', key.upper())}**
                        """)
                        col.metric("Target Price", f"${s.get('target_price', 0):.0f}" if s.get('target_price') else "N/A",
                                   delta=f"{s.get('upside_pct', 0):+.0f}%")
                        col.caption(s.get("description", ""))
                        col.caption(f"Probability: {s.get('probability', 0)}%")

            # Weighted FV
            wfv = scenarios.get("weighted_fair_value")
            upside_wfv = scenarios.get("upside_to_fv")
            if wfv:
                st.metric("Probability-Weighted Fair Value",
                          f"${wfv:.2f}",
                          delta=f"{upside_wfv:.1f}% vs current" if upside_wfv else None)

            # Scenario chart
            if current_price:
                fig_scenario = build_scenario_chart(scenarios, current_price)
                st.plotly_chart(fig_scenario, use_container_width=True)

            # AI Forecast
            with st.expander("🤖 AI Forecast Analysis", expanded=True):
                ai_forecast = forecast_results.get("ai_analysis", "")
                if ai_forecast:
                    st.markdown(ai_forecast)

    # ────────────────────────────────────
    # TAB 6: PEERS
    # ────────────────────────────────────
    with tab6:
        comp_results = results.get("competitor", {})

        if comp_results and not comp_results.get("error"):
            peers_analyzed = comp_results.get("peers_analyzed", [])
            comparison_table = comp_results.get("comparison_table")
            rankings = comp_results.get("rankings", {})

            if peers_analyzed:
                st.caption(f"Comparing {symbol} vs: {', '.join(peers_analyzed)}")

                # Overall competitive position
                comp_position = rankings.get("competitive_position", "")
                comp_score = rankings.get("overall_competitive_score", 0)
                if comp_position:
                    if "STRONG" in comp_position:
                        st.success(f"🏆 Competitive Position: **{comp_position}** (Score: {comp_score}/100)")
                    elif "AVERAGE" in comp_position:
                        st.warning(f"⚖️ Competitive Position: **{comp_position}** (Score: {comp_score}/100)")
                    else:
                        st.error(f"⚠️ Competitive Position: **{comp_position}** (Score: {comp_score}/100)")

                # Rankings table
                st.markdown("### Rankings vs Peers")
                rank_data = []
                for metric, rank_info in rankings.items():
                    if isinstance(rank_info, dict) and "rank" in rank_info:
                        is_top = rank_info.get("is_top", False)
                        rank_data.append({
                            "Metric": metric,
                            "Rank": f"#{rank_info['rank']} of {rank_info['of']}",
                            "Percentile": f"{rank_info.get('percentile', 0):.0f}th" if rank_info.get('percentile') else "N/A",
                            "Status": "🏆 Best" if is_top else ("✅ Above avg" if (rank_info.get('percentile') or 0) > 50 else "⚠️ Below avg"),
                        })

                if rank_data:
                    st.dataframe(pd.DataFrame(rank_data), hide_index=True, use_container_width=True)

                # Peer comparison chart
                if comparison_table is not None and not comparison_table.empty:
                    metric_choices = [c for c in comparison_table.columns
                                      if c not in ["_is_target", "Symbol", "Company"]]
                    selected_metric = st.selectbox("Select metric to compare:", metric_choices)
                    if selected_metric:
                        fig_peers = build_peer_comparison_chart(comparison_table, selected_metric)
                        st.plotly_chart(fig_peers, use_container_width=True)

                # Full comparison table
                with st.expander("📊 Full Comparison Table"):
                    if comparison_table is not None and not comparison_table.empty:
                        display_df = comparison_table.drop(columns=["_is_target"], errors="ignore")
                        st.dataframe(display_df, hide_index=True, use_container_width=True)
            else:
                st.info("No peer data available. Add FMP API key for better peer analysis.")
        else:
            st.warning("Competitor analysis not available.")

    # ────────────────────────────────────
    # TAB 7: SENTIMENT
    # ────────────────────────────────────
    with tab7:
        sentiment_results = results.get("sentiment", {})
        multibagger_results = results.get("multibagger", {})

        s_col1, s_col2 = st.columns(2)

        with s_col1:
            if sentiment_results and not sentiment_results.get("error"):
                quant = sentiment_results.get("quantitative_score", {})
                overall_score = quant.get("composite", 50)
                label_s = quant.get("label", "NEUTRAL")

                fig_sent = build_sentiment_gauge(overall_score)
                st.plotly_chart(fig_sent, use_container_width=True)
                st.markdown(f"**Market Sentiment: {label_s}**")

                # Sub-scores
                st.markdown("**Sentiment Component Scores:**")
                sub_scores = [
                    ("Analyst Sentiment", quant.get("analyst", 50)),
                    ("Price vs Target", quant.get("price_target", 50)),
                    ("Momentum", quant.get("momentum", 50)),
                    ("Growth Sentiment", quant.get("growth", 50)),
                    ("Valuation", quant.get("valuation", 50)),
                ]
                for name, score in sub_scores:
                    color = "🟢" if score >= 60 else ("🟡" if score >= 40 else "🔴")
                    st.markdown(f"{color} {name}: **{score}/100**")

        with s_col2:
            if multibagger_results and not multibagger_results.get("error"):
                mb_score = multibagger_results.get("score", {})
                mb_composite = mb_score.get("composite", 0)
                mb_label = mb_score.get("label", "N/A")
                mb_potential = multibagger_results.get("potential_multiple", "N/A")

                st.markdown("### 🚀 Multi-Bagger Potential")
                st.metric("Multi-Bagger Score", f"{mb_composite}/100")
                st.metric("Potential Return", mb_potential)
                st.markdown(f"**{mb_label}**")

                mb_sub = [
                    ("Revenue Growth", mb_score.get("revenue_growth", 0)),
                    ("Margin Expansion", mb_score.get("margin_expansion", 0)),
                    ("Valuation", mb_score.get("valuation", 0)),
                    ("Earnings Leverage", mb_score.get("earnings_leverage", 0)),
                    ("FCF Quality", mb_score.get("fcf_quality", 0)),
                ]
                for name, score in mb_sub:
                    color = "🟢" if score >= 60 else ("🟡" if score >= 40 else "🔴")
                    st.markdown(f"{color} {name}: **{score}/100**")

        # AI Sentiment Analysis
        with st.expander("🤖 AI Sentiment Analysis", expanded=True):
            ai_sent = sentiment_results.get("ai_analysis", "") if sentiment_results else ""
            if ai_sent:
                st.markdown(ai_sent)

        # Multi-Bagger AI Analysis
        with st.expander("🚀 AI Multi-Bagger Analysis"):
            mb_ai = multibagger_results.get("ai_analysis", "") if multibagger_results else ""
            if mb_ai:
                st.markdown(mb_ai)

        # Recent News
        news_list = results.get("news", [])
        if news_list:
            with st.expander("📰 Recent News Headlines"):
                for item in news_list[:10]:
                    title = item.get("title", "")
                    publisher = item.get("publisher", "")
                    link = item.get("link", "#")
                    if title:
                        st.markdown(f"• [{title}]({link}) — *{publisher}*")

    # ────────────────────────────────────
    # TAB 8: FINAL DECISION
    # ────────────────────────────────────
    with tab8:
        if decision_result and not decision_result.get("error"):
            # Score radar
            if score_breakdown:
                d_col1, d_col2 = st.columns([2, 3])

                with d_col1:
                    # Score breakdown table
                    st.markdown("### Investment Score Breakdown")
                    score_rows = []
                    for key, val in score_breakdown.items():
                        if isinstance(val, dict) and "score" in val:
                            score_rows.append({
                                "Category": val.get("label", key),
                                "Weight": val.get("weight", "N/A"),
                                "Score": f"{val['score']}/{val['max']}",
                                "Pct": f"{val['score']/val['max']*100:.0f}%",
                            })
                    if score_rows:
                        st.dataframe(pd.DataFrame(score_rows), hide_index=True, use_container_width=True)

                    # Total score
                    st.markdown(f"### Total Score: **{total_score}/100**")

                    # Decision summary
                    st.markdown(f"""
                    <div class="{box_class}" style="margin-top:1rem">
                        <h3>{emoji} {label}</h3>
                        <p>Conviction: {conviction}</p>
                    </div>
                    """, unsafe_allow_html=True)

                with d_col2:
                    fig_radar = build_score_radar(score_breakdown)
                    st.plotly_chart(fig_radar, use_container_width=True)

            # Portfolio parameters
            portfolio_params = decision_result.get("portfolio_parameters", {})
            if portfolio_params:
                st.markdown("### 📋 Portfolio Management Parameters")
                p_cols = st.columns(2)

                with p_cols[0]:
                    if portfolio_params.get("entry_zone"):
                        ez = portfolio_params["entry_zone"]
                        st.success(f"✅ **Entry Zone:** ${ez.get('lower')} - ${ez.get('upper')}")

                    if portfolio_params.get("accumulation_zone"):
                        az = portfolio_params["accumulation_zone"]
                        st.info(f"📈 **Accumulation Zone:** ${az.get('lower')} - ${az.get('upper')}")

                    if portfolio_params.get("target_1"):
                        st.success(f"🎯 **Target 1:** ${portfolio_params['target_1'].get('price')}")
                    if portfolio_params.get("target_2"):
                        st.success(f"🎯 **Target 2:** ${portfolio_params['target_2'].get('price')}")

                with p_cols[1]:
                    if portfolio_params.get("stop_loss"):
                        st.error(f"🛑 **Stop Loss:** ${portfolio_params['stop_loss'].get('price')}")
                    if portfolio_params.get("invalidation"):
                        st.error(f"❌ **Thesis Invalidation:** ${portfolio_params['invalidation'].get('price')}")
                    if portfolio_params.get("position_size"):
                        st.info(f"📊 **Position Size:** {portfolio_params['position_size']}")

                    if portfolio_params.get("watch_triggers"):
                        st.markdown("**👀 Watch Triggers:**")
                        for t in portfolio_params["watch_triggers"]:
                            st.markdown(f"• {t}")

                    if portfolio_params.get("reconsider_if"):
                        st.markdown("**🔄 Reconsider If:**")
                        for t in portfolio_params["reconsider_if"]:
                            st.markdown(f"• {t}")

            # AI Decision Memo
            with st.expander("🤖 AI Investment Committee Memo", expanded=True):
                ai_decision = decision_result.get("ai_reasoning", "")
                if ai_decision:
                    st.markdown(ai_decision)

    # ─────────────────────────────────────────────────
    # Footer
    # ─────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("""
    <div style="text-align:center;color:#718096;font-size:0.8rem;padding:1rem">
        ⚠️ <strong>Disclaimer:</strong> This platform is for educational and informational purposes only.
        Not financial advice. Always do your own research and consult a qualified financial advisor.
        <br>Past performance does not guarantee future results. Investing involves risk of loss.
        <br><br>
        Powered by <strong>Claude Opus 4.6</strong> (Anthropic) | AI Stock Analysis Platform v1.0
    </div>
    """, unsafe_allow_html=True)

elif analyze_clicked and not symbol:
    st.warning("Please enter a stock symbol to analyze.")

elif not analyze_clicked:
    # Landing page
    st.markdown("""
    <div style="text-align:center;padding:3rem;color:#a0aec0">
        <h2>🚀 Enter a Stock Symbol to Begin Analysis</h2>
        <p>أدخل رمز السهم للبدء في التحليل</p>
        <p style="font-size:0.9rem">
            Supports US stocks (AAPL, MSFT, NVDA), Saudi stocks (2222.SR), and more
        </p>
    </div>
    """, unsafe_allow_html=True)

    # Feature showcase
    feat_cols = st.columns(3)
    features = [
        ("🤖 AI Financial Analyst", "Institutional-grade analysis powered by Claude Opus 4.6 with adaptive thinking"),
        ("⚠️ Risk Detection Engine", "Identifies red flags: earnings manipulation, debt stress, liquidity issues"),
        ("⚖️ Multi-Model Valuation", "P/E, EV/EBITDA, DCF, PEG, FCF Yield — consensus fair value calculation"),
        ("📈 AI Forecast Engine", "Bull/Base/Bear scenarios with probability-weighted fair value"),
        ("🏢 Peer Comparison", "Compare vs 5 sector peers on 20+ metrics"),
        ("🎯 Investment Decision", "100-point scoring system → BUY / WATCH / AVOID with parameters"),
    ]
    for i, (title, desc) in enumerate(features):
        with feat_cols[i % 3]:
            st.markdown(f"""
            <div class="metric-card">
                <strong>{title}</strong><br>
                <small style="color:#a0aec0">{desc}</small>
            </div>
            """, unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# Helper functions
# ─────────────────────────────────────────────────────────────────────────────
def _fmt_large(val) -> str:
    if val is None:
        return "N/A"
    try:
        v = float(val)
        if abs(v) >= 1e12:
            return f"${v/1e12:.2f}T"
        elif abs(v) >= 1e9:
            return f"${v/1e9:.2f}B"
        elif abs(v) >= 1e6:
            return f"${v/1e6:.2f}M"
        else:
            return f"${v:.2f}"
    except (TypeError, ValueError):
        return "N/A"


def _fmt_pct(val) -> str:
    if val is None:
        return "N/A"
    try:
        return f"{float(val)*100:.1f}%"
    except (TypeError, ValueError):
        return "N/A"
