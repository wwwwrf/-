"""AI Risk Detection Engine - Identifies financial red flags and risks."""

from .base_agent import BaseAgent


SYSTEM_PROMPT = """You are a forensic financial analyst specializing in risk detection and fraud identification.
Your expertise includes:
- Identifying earnings manipulation and accounting irregularities
- Detecting unsustainable debt levels and liquidity crises
- Spotting deteriorating business fundamentals before they show in stock price
- Analyzing Altman Z-Score, Beneish M-Score patterns
- Credit risk and covenant violation risks

Be direct, objective, and thorough. Prioritize investor protection."""


class RiskDetectorAgent(BaseAgent):
    """AI Risk Detection Engine - identifies financial red flags."""

    def __init__(self):
        super().__init__("AI Risk Detector", SYSTEM_PROMPT)

    def detect_risks(self, data: dict) -> dict:
        """Comprehensive risk analysis returning structured results."""
        red_flags = self._calculate_quantitative_flags(data)
        ai_analysis = self._get_ai_risk_analysis(data, red_flags)

        return {
            "red_flags": red_flags,
            "ai_analysis": ai_analysis,
            "risk_score": self._calculate_risk_score(red_flags),
        }

    def _calculate_quantitative_flags(self, data: dict) -> list:
        """Calculate quantitative red flags from financial data."""
        flags = []

        # 1. Cash flow vs earnings divergence
        op_cf = data.get("operating_cash_flow") or 0
        net_inc = data.get("net_income") or 0
        if net_inc > 0 and op_cf < net_inc * 0.5:
            ratio = op_cf / net_inc if net_inc != 0 else 0
            flags.append({
                "type": "EARNINGS_QUALITY",
                "severity": "HIGH",
                "flag": f"Low cash conversion: OCF is only {ratio:.0%} of net income",
                "detail": "Earnings not backed by cash flow — potential manipulation or working capital issues"
            })
        elif net_inc > 0 and op_cf < 0:
            flags.append({
                "type": "EARNINGS_QUALITY",
                "severity": "CRITICAL",
                "flag": "Negative operating cash flow despite positive net income",
                "detail": "Company is burning cash while reporting profits — major red flag"
            })

        # 2. Debt levels
        total_debt = data.get("total_debt") or 0
        ebitda = data.get("ebitda") or 0
        if ebitda > 0 and total_debt > 0:
            net_debt_ebitda = (total_debt - (data.get("total_cash") or 0)) / ebitda
            if net_debt_ebitda > 5:
                flags.append({
                    "type": "FINANCIAL_RISK",
                    "severity": "CRITICAL",
                    "flag": f"Extremely high leverage: Net Debt/EBITDA = {net_debt_ebitda:.1f}x",
                    "detail": "Dangerously high debt level — risk of default or covenant breach"
                })
            elif net_debt_ebitda > 3:
                flags.append({
                    "type": "FINANCIAL_RISK",
                    "severity": "HIGH",
                    "flag": f"High leverage: Net Debt/EBITDA = {net_debt_ebitda:.1f}x",
                    "detail": "Above-average leverage increases financial risk"
                })

        # 3. Current ratio
        current_ratio = data.get("current_ratio")
        if current_ratio is not None:
            if current_ratio < 0.8:
                flags.append({
                    "type": "LIQUIDITY_RISK",
                    "severity": "CRITICAL",
                    "flag": f"Critical liquidity: Current Ratio = {current_ratio:.2f}x",
                    "detail": "Cannot cover short-term obligations — potential liquidity crisis"
                })
            elif current_ratio < 1.2:
                flags.append({
                    "type": "LIQUIDITY_RISK",
                    "severity": "MEDIUM",
                    "flag": f"Weak liquidity: Current Ratio = {current_ratio:.2f}x",
                    "detail": "Thin margin of safety for short-term obligations"
                })

        # 4. Margin deterioration
        gross_margin = data.get("gross_margin") or 0
        op_margin = data.get("operating_margin") or 0
        if op_margin < 0:
            flags.append({
                "type": "OPERATIONAL_RISK",
                "severity": "HIGH",
                "flag": f"Negative operating margin: {op_margin*100:.1f}%",
                "detail": "Business is not operationally profitable"
            })
        if gross_margin > 0 and op_margin < 0 and abs(op_margin) > gross_margin * 0.5:
            flags.append({
                "type": "COST_RISK",
                "severity": "HIGH",
                "flag": "High operating cost structure relative to gross profit",
                "detail": "Excessive SG&A and other costs eroding gross margins"
            })

        # 5. Negative book value
        book_value = data.get("book_value") or 0
        shares = data.get("shares_outstanding") or 0
        total_equity = book_value * shares if book_value and shares else 0
        if book_value < 0:
            flags.append({
                "type": "BALANCE_SHEET_RISK",
                "severity": "HIGH",
                "flag": f"Negative book value per share: ${book_value:.2f}",
                "detail": "Company has more liabilities than assets — negative shareholder equity"
            })

        # 6. Free cash flow negative
        fcf = data.get("free_cash_flow") or 0
        revenue = data.get("revenue") or 0
        if fcf < 0 and revenue > 0:
            fcf_margin = fcf / revenue
            if fcf_margin < -0.1:
                flags.append({
                    "type": "CASH_BURN",
                    "severity": "HIGH",
                    "flag": f"Significant negative FCF: {fcf_margin*100:.1f}% of revenue",
                    "detail": "Company is consuming cash faster than it generates revenue"
                })

        # 7. Data conflicts
        for conflict in data.get("data_conflicts", []):
            flags.append({
                "type": "DATA_QUALITY",
                "severity": "MEDIUM",
                "flag": f"Data discrepancy detected: {conflict}",
                "detail": "Conflicting data between sources requires verification"
            })

        # 8. Very high P/E without growth
        pe = data.get("pe_ratio") or 0
        growth = data.get("earnings_growth") or 0
        if pe > 50 and growth < 0.15:
            flags.append({
                "type": "VALUATION_RISK",
                "severity": "MEDIUM",
                "flag": f"High P/E ({pe:.0f}x) without strong earnings growth ({growth*100:.0f}%)",
                "detail": "Elevated valuation not supported by growth trajectory"
            })

        # 9. Declining revenue
        rev_growth = data.get("revenue_growth") or 0
        if rev_growth < -0.1:
            flags.append({
                "type": "GROWTH_RISK",
                "severity": "HIGH",
                "flag": f"Revenue declining: {rev_growth*100:.1f}% YoY",
                "detail": "Top-line contraction indicates business deterioration"
            })

        # 10. Very high payout ratio
        payout = data.get("payout_ratio") or 0
        if payout > 1.0:
            flags.append({
                "type": "DIVIDEND_RISK",
                "severity": "HIGH",
                "flag": f"Unsustainable dividend payout ratio: {payout*100:.0f}%",
                "detail": "Paying more in dividends than earned — dividend cut risk is high"
            })

        return flags

    def _get_ai_risk_analysis(self, data: dict, flags: list) -> str:
        """Get AI-powered qualitative risk analysis."""
        flag_summary = "\n".join([f"- [{f['severity']}] {f['flag']}" for f in flags]) if flags else "No quantitative flags detected"

        prompt = f"""Conduct a comprehensive risk analysis for {data.get('company_name', data.get('symbol'))}.

**Company Profile:**
- Sector: {data.get('sector', 'N/A')}
- Market Cap: ${(data.get('market_cap') or 0)/1e9:.1f}B
- Revenue: ${(data.get('revenue') or 0)/1e9:.1f}B
- Net Income: ${(data.get('net_income') or 0)/1e9:.1f}B
- Total Debt: ${(data.get('total_debt') or 0)/1e9:.1f}B
- Free Cash Flow: ${(data.get('free_cash_flow') or 0)/1e9:.1f}B

**Quantitative Red Flags Detected:**
{flag_summary}

**Key Ratios:**
- Debt/Equity: {(data.get('debt_to_equity') or 0):.1f}x
- Current Ratio: {data.get('current_ratio') or 'N/A'}
- OCF/Net Income: {((data.get('operating_cash_flow') or 0)/(data.get('net_income') or 1)):.1f}x

Analyze and provide:
1. **Critical Risk Factors** (Top 3 risks that could destroy value)
2. **Financial Stress Indicators** (Signs of financial distress)
3. **Earnings Manipulation Risk** (Beneish M-Score factors present)
4. **Sector-Specific Risks** (Industry cyclicality, disruption, regulation)
5. **Macro/External Risks** (Rate sensitivity, FX exposure, geopolitical)
6. **Management Quality Risks** (Capital allocation, governance concerns)
7. **Overall Risk Rating**: CONSERVATIVE / MODERATE / AGGRESSIVE / SPECULATIVE
8. **Risk Summary**: One paragraph for institutional investors

Be direct. Do not sugarcoat risks."""

        return self._call(prompt, max_tokens=2000)

    def _calculate_risk_score(self, flags: list) -> int:
        """Calculate risk score 0-100 (higher = more risky)."""
        if not flags:
            return 20  # Base risk

        severity_weights = {"CRITICAL": 25, "HIGH": 15, "MEDIUM": 8, "LOW": 3}
        score = 20
        for flag in flags:
            score += severity_weights.get(flag.get("severity", "LOW"), 3)

        return min(score, 100)
