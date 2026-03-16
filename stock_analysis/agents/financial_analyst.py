"""AI Financial Analyst Agent - Generates institutional-grade analysis reports."""

import json
from .base_agent import BaseAgent


SYSTEM_PROMPT = """You are an elite institutional financial analyst at a top-tier hedge fund.
Your role is to analyze financial data and produce institutional-quality investment research reports.

Standards:
- Analyze like a Goldman Sachs or Bridgewater analyst
- Be quantitative, precise, and objective
- Identify patterns that retail investors miss
- Focus on earnings quality, cash flow sustainability, and competitive moats
- Always cite specific numbers and ratios
- Flag risks clearly and honestly
- Structure output in a professional report format

Output language: English (unless asked otherwise)
Always include: Executive Summary, Financial Analysis, Key Metrics, Risks, Catalysts, and Conclusion."""


class FinancialAnalystAgent(BaseAgent):
    """AI Financial Analyst - analyzes financial statements and generates reports."""

    def __init__(self):
        super().__init__("AI Financial Analyst", SYSTEM_PROMPT)

    def analyze(self, data: dict) -> str:
        """Generate comprehensive financial analysis report."""
        symbol = data.get("symbol", "Unknown")
        name = data.get("company_name", symbol)

        # Build financial summary
        metrics = self._build_metrics_summary(data)

        prompt = f"""Analyze {name} ({symbol}) and produce an institutional investment research report.

## Company Overview
- Sector: {data.get('sector', 'N/A')}
- Industry: {data.get('industry', 'N/A')}
- Country: {data.get('country', 'N/A')}
- Employees: {data.get('employees', 'N/A'):,}
- Description: {(data.get('description', '') or '')[:500]}

## Key Financial Metrics
{metrics}

## Analyst Consensus
- Target Price: ${data.get('target_price', 'N/A')}
- Current Price: ${data.get('current_price', 'N/A')}
- Recommendation: {data.get('analyst_recommendation', 'N/A').upper() if data.get('analyst_recommendation') else 'N/A'}
- Number of Analysts: {data.get('num_analysts', 'N/A')}

Produce a comprehensive institutional research report with:
1. **Executive Summary** (3-4 sentences, investment thesis)
2. **Business Model Analysis** (revenue drivers, competitive position)
3. **Financial Performance Review** (revenue trend, margin analysis, cash generation)
4. **Balance Sheet Health** (debt levels, liquidity, capital structure)
5. **Earnings Quality Assessment** (cash conversion, recurring vs one-time items)
6. **Growth Outlook** (organic growth drivers, addressable market)
7. **Risk Assessment** (operational, financial, regulatory, competitive risks)
8. **Investment Catalysts** (near-term and long-term triggers)
9. **Valuation Analysis** (current vs fair value estimate)
10. **Investment Conclusion** (Buy/Hold/Sell with target price range)

Be specific with numbers. Rate confidence level (High/Medium/Low) for each section."""

        return self._call(prompt, max_tokens=3000)

    def _build_metrics_summary(self, data: dict) -> str:
        """Build a formatted metrics summary string."""
        def fmt(val, is_pct=False, is_mult=False, prefix=""):
            if val is None:
                return "N/A"
            try:
                v = float(val)
                if is_pct:
                    return f"{v*100:.1f}%"
                elif is_mult:
                    return f"{v:.1f}x"
                else:
                    if abs(v) >= 1e9:
                        return f"{prefix}{v/1e9:.2f}B"
                    elif abs(v) >= 1e6:
                        return f"{prefix}{v/1e6:.2f}M"
                    else:
                        return f"{prefix}{v:.2f}"
            except (TypeError, ValueError):
                return "N/A"

        lines = [
            f"**Valuation:**",
            f"  - Market Cap: {fmt(data.get('market_cap'), prefix='$')}",
            f"  - Enterprise Value: {fmt(data.get('enterprise_value'), prefix='$')}",
            f"  - P/E Ratio: {fmt(data.get('pe_ratio'), is_mult=True)}",
            f"  - Forward P/E: {fmt(data.get('forward_pe'), is_mult=True)}",
            f"  - EV/EBITDA: {fmt(data.get('ev_ebitda'), is_mult=True)}",
            f"  - P/B Ratio: {fmt(data.get('pb_ratio'), is_mult=True)}",
            f"  - P/S Ratio: {fmt(data.get('ps_ratio'), is_mult=True)}",
            f"  - PEG Ratio: {fmt(data.get('peg_ratio'), is_mult=True)}",
            f"",
            f"**Profitability:**",
            f"  - Revenue: {fmt(data.get('revenue'), prefix='$')}",
            f"  - EBITDA: {fmt(data.get('ebitda'), prefix='$')}",
            f"  - Net Income: {fmt(data.get('net_income'), prefix='$')}",
            f"  - Gross Margin: {fmt(data.get('gross_margin'), is_pct=True)}",
            f"  - Operating Margin: {fmt(data.get('operating_margin'), is_pct=True)}",
            f"  - Net Margin: {fmt(data.get('profit_margin'), is_pct=True)}",
            f"  - EBITDA Margin: {fmt(data.get('ebitda_margin'), is_pct=True)}",
            f"",
            f"**Returns & Efficiency:**",
            f"  - ROE: {fmt(data.get('roe'), is_pct=True)}",
            f"  - ROA: {fmt(data.get('roa'), is_pct=True)}",
            f"  - ROIC: {fmt(data.get('roic'), is_pct=True)}",
            f"",
            f"**Balance Sheet:**",
            f"  - Total Cash: {fmt(data.get('total_cash'), prefix='$')}",
            f"  - Total Debt: {fmt(data.get('total_debt'), prefix='$')}",
            f"  - Net Debt: {fmt(data.get('net_debt'), prefix='$')}",
            f"  - Debt/Equity: {fmt(data.get('debt_to_equity'), is_mult=True)}",
            f"  - Current Ratio: {fmt(data.get('current_ratio'), is_mult=True)}",
            f"",
            f"**Cash Flow:**",
            f"  - Operating CF: {fmt(data.get('operating_cash_flow'), prefix='$')}",
            f"  - Free Cash Flow: {fmt(data.get('free_cash_flow'), prefix='$')}",
            f"",
            f"**Growth:**",
            f"  - Revenue Growth YoY: {fmt(data.get('revenue_growth'), is_pct=True)}",
            f"  - Earnings Growth: {fmt(data.get('earnings_growth'), is_pct=True)}",
            f"",
            f"**Dividends:**",
            f"  - Dividend Yield: {fmt(data.get('dividend_yield'), is_pct=True)}",
            f"  - Payout Ratio: {fmt(data.get('payout_ratio'), is_pct=True)}",
        ]
        return "\n".join(lines)

    def analyze_earnings_quality(self, data: dict) -> str:
        """Deep dive into earnings quality."""
        op_cf = data.get("operating_cash_flow") or 0
        net_inc = data.get("net_income") or 1
        fcf = data.get("free_cash_flow") or 0

        cash_conversion = op_cf / net_inc if net_inc != 0 else None
        fcf_yield = fcf / data.get("market_cap", 1) if data.get("market_cap") else None

        prompt = f"""Conduct a deep earnings quality analysis for {data.get('company_name', data.get('symbol'))}.

Key metrics:
- Net Income: ${(data.get('net_income') or 0)/1e9:.2f}B
- Operating Cash Flow: ${(data.get('operating_cash_flow') or 0)/1e9:.2f}B
- Free Cash Flow: ${(data.get('free_cash_flow') or 0)/1e9:.2f}B
- Cash Conversion Ratio (OCF/Net Income): {f'{cash_conversion:.2f}x' if cash_conversion else 'N/A'}
- FCF Yield: {f'{fcf_yield*100:.1f}%' if fcf_yield else 'N/A'}
- Gross Margin: {f"{(data.get('gross_margin') or 0)*100:.1f}%" if data.get('gross_margin') else 'N/A'}
- Operating Margin: {f"{(data.get('operating_margin') or 0)*100:.1f}%" if data.get('operating_margin') else 'N/A'}

Analyze:
1. **Accruals Analysis**: Is earnings backed by cash flow? High accruals = red flag
2. **Cash Conversion Quality**: OCF vs Net Income ratio analysis
3. **Working Capital Dynamics**: Changes in receivables, inventory, payables
4. **Non-Recurring Items**: One-time gains/charges distorting earnings
5. **Revenue Recognition**: Any accounting policy concerns
6. **FCF Quality Score**: Rate 1-10 with explanation
7. **Overall Earnings Quality Rating**: High/Medium/Low with justification"""

        return self._call(prompt, max_tokens=1500)
