"""AI Forecast Engine - ML-based revenue and earnings forecasting."""

import numpy as np
import pandas as pd
from .base_agent import BaseAgent


SYSTEM_PROMPT = """You are a quantitative analyst specializing in financial forecasting.
You use both statistical models and fundamental analysis to project company financials.
Your forecasts are used by institutional investors and portfolio managers.
Always provide bull, base, and bear case scenarios with explicit assumptions.
Be rigorous about uncertainty and confidence intervals."""


class ForecastEngine(BaseAgent):
    """AI Forecast Engine using ML + AI for financial projections."""

    def __init__(self):
        super().__init__("AI Forecast Engine", SYSTEM_PROMPT)

    def forecast(self, data: dict) -> dict:
        """Generate comprehensive financial forecasts."""
        stats_forecast = self._statistical_forecast(data)
        ai_forecast = self._ai_forecast(data, stats_forecast)

        return {
            "statistical": stats_forecast,
            "ai_analysis": ai_forecast,
            "scenarios": self._build_scenarios(data, stats_forecast),
        }

    def _statistical_forecast(self, data: dict) -> dict:
        """Simple statistical trend-based forecast."""
        result = {}

        # Revenue trend
        rev = data.get("revenue") or 0
        rev_growth = data.get("revenue_growth") or 0
        eps_growth = data.get("earnings_growth") or rev_growth

        # Project 3 years
        result["revenue_forecast"] = {
            "year_1": rev * (1 + rev_growth) if rev else None,
            "year_2": rev * (1 + rev_growth) ** 2 if rev else None,
            "year_3": rev * (1 + rev_growth) ** 3 if rev else None,
        }

        # EPS forecast
        eps = data.get("eps") or 0
        result["eps_forecast"] = {
            "year_1": eps * (1 + eps_growth) if eps else None,
            "year_2": eps * (1 + eps_growth) ** 2 if eps else None,
            "year_3": eps * (1 + eps_growth) ** 3 if eps else None,
        }

        # Operating margin trend
        op_margin = data.get("operating_margin") or 0
        result["margin_forecast"] = {
            "current": op_margin,
            "year_1": op_margin,
            "year_2": op_margin * 1.01,  # slight expansion assumption
            "year_3": op_margin * 1.02,
        }

        # FCF forecast
        fcf = data.get("free_cash_flow") or 0
        fcf_growth = rev_growth * 1.1  # FCF often grows faster than revenue at scale
        result["fcf_forecast"] = {
            "year_1": fcf * (1 + fcf_growth) if fcf else None,
            "year_2": fcf * (1 + fcf_growth) ** 2 if fcf else None,
            "year_3": fcf * (1 + fcf_growth) ** 3 if fcf else None,
        }

        result["assumed_growth_rate"] = rev_growth
        return result

    def _ai_forecast(self, data: dict, stats: dict) -> str:
        """AI-powered qualitative forecast analysis."""
        rev_1 = stats["revenue_forecast"].get("year_1")
        eps_1 = stats["eps_forecast"].get("year_1")

        prompt = f"""Generate a 3-year financial forecast for {data.get('company_name', data.get('symbol'))}.

**Current Financials:**
- Revenue: ${(data.get('revenue') or 0)/1e9:.2f}B (YoY growth: {(data.get('revenue_growth') or 0)*100:.1f}%)
- EBITDA: ${(data.get('ebitda') or 0)/1e9:.2f}B
- Net Income: ${(data.get('net_income') or 0)/1e9:.2f}B
- EPS: ${data.get('eps') or 'N/A'}
- Free Cash Flow: ${(data.get('free_cash_flow') or 0)/1e9:.2f}B
- Operating Margin: {(data.get('operating_margin') or 0)*100:.1f}%
- Gross Margin: {(data.get('gross_margin') or 0)*100:.1f}%

**Industry:** {data.get('sector', 'N/A')} / {data.get('industry', 'N/A')}

**Statistical Base Projections (Year 1):**
- Revenue: ${(rev_1 or 0)/1e9:.2f}B
- EPS: ${eps_1:.2f if eps_1 else 'N/A'}

Provide:
1. **Revenue Forecast** (Year 1, 2, 3) with growth rate assumptions for:
   - Bull Case (favorable conditions)
   - Base Case (current trajectory)
   - Bear Case (headwinds materialize)

2. **Earnings Forecast** (EPS Year 1, 2, 3) for each scenario

3. **Margin Trajectory** (gross, operating, net) for each scenario

4. **Key Forecast Assumptions** (5 critical drivers)

5. **Forecast Confidence Level**: High/Medium/Low with rationale

6. **Biggest Forecast Risk Factors** that could invalidate projections

Format as structured data for institutional use."""

        return self._call(prompt, max_tokens=2000)

    def _build_scenarios(self, data: dict, stats: dict) -> dict:
        """Build bull/base/bear scenarios."""
        rev = data.get("revenue") or 0
        rev_growth = data.get("revenue_growth") or 0.05
        op_margin = data.get("operating_margin") or 0.10
        pe = data.get("pe_ratio") or data.get("forward_pe") or 20
        eps = data.get("eps") or data.get("forward_eps") or 0
        price = data.get("current_price") or 0

        scenarios = {
            "bull": {
                "label": "Bull Case",
                "description": "Favorable macro, strong execution, margin expansion",
                "revenue_growth_y1": rev_growth * 1.5,
                "revenue_growth_y2": rev_growth * 1.4,
                "revenue_growth_y3": rev_growth * 1.3,
                "operating_margin": min(op_margin * 1.2, 0.45),
                "pe_multiple": pe * 1.3,
                "target_eps_y1": eps * 1.3 if eps else None,
                "target_price": price * 1.5 if price else None,
                "upside_pct": 50,
                "probability": 25,
            },
            "base": {
                "label": "Base Case",
                "description": "Current trajectory continues, stable execution",
                "revenue_growth_y1": rev_growth,
                "revenue_growth_y2": rev_growth * 0.9,
                "revenue_growth_y3": rev_growth * 0.85,
                "operating_margin": op_margin,
                "pe_multiple": pe,
                "target_eps_y1": eps * 1.1 if eps else None,
                "target_price": price * 1.15 if price else None,
                "upside_pct": 15,
                "probability": 55,
            },
            "bear": {
                "label": "Bear Case",
                "description": "Macro headwinds, competition, execution challenges",
                "revenue_growth_y1": max(rev_growth * 0.3, -0.05),
                "revenue_growth_y2": max(rev_growth * 0.2, -0.03),
                "revenue_growth_y3": rev_growth * 0.5,
                "operating_margin": op_margin * 0.7,
                "pe_multiple": pe * 0.7,
                "target_eps_y1": eps * 0.8 if eps else None,
                "target_price": price * 0.75 if price else None,
                "upside_pct": -25,
                "probability": 20,
            },
        }

        # Calculate weighted fair value
        if price:
            weighted_fv = sum(
                scenarios[s]["target_price"] * scenarios[s]["probability"] / 100
                for s in ["bull", "base", "bear"]
                if scenarios[s]["target_price"]
            )
            scenarios["weighted_fair_value"] = weighted_fv
            scenarios["current_price"] = price
            scenarios["upside_to_fv"] = (weighted_fv - price) / price * 100 if price else None

        return scenarios
