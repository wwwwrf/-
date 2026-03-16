"""AI Investment Decision Engine - Final investment decision with scoring."""

from .base_agent import BaseAgent


SYSTEM_PROMPT = """You are the Chief Investment Officer (CIO) of a top-tier hedge fund.
You synthesize all available analysis to make final investment decisions.
Your decisions directly impact billions in AUM.
You use a rigorous, quantitative framework but also apply qualitative judgment.
Be decisive, but acknowledge uncertainty.
Your decisions: BUY / WATCH / AVOID with specific entry/exit parameters."""


class InvestmentDecisionEngine(BaseAgent):
    """AI Investment Decision Engine - final buy/hold/sell decision."""

    def __init__(self):
        super().__init__("AI Investment Decision Engine", SYSTEM_PROMPT)

    def decide(self, data: dict, analysis_results: dict) -> dict:
        """Generate final investment decision with scoring."""
        score_breakdown = self._calculate_score(data, analysis_results)
        decision = self._make_decision(score_breakdown)
        ai_decision = self._ai_decision(data, analysis_results, score_breakdown, decision)
        portfolio_params = self._portfolio_parameters(data, decision)

        return {
            "score_breakdown": score_breakdown,
            "decision": decision,
            "ai_reasoning": ai_decision,
            "portfolio_parameters": portfolio_params,
        }

    def _calculate_score(self, data: dict, results: dict) -> dict:
        """Calculate 100-point investment score."""
        scores = {}

        # ── 30% Earnings Quality & Cash Flow ──────────
        eq_score = 0
        op_cf = data.get("operating_cash_flow") or 0
        net_inc = data.get("net_income") or 1
        if net_inc != 0:
            cash_conv = op_cf / abs(net_inc)
            if cash_conv >= 1.2:
                eq_score += 30
            elif cash_conv >= 0.9:
                eq_score += 22
            elif cash_conv >= 0.6:
                eq_score += 14
            elif cash_conv >= 0.3:
                eq_score += 7
        else:
            eq_score += 10  # Can't assess

        # FCF yield bonus
        fcf = data.get("free_cash_flow") or 0
        mc = data.get("market_cap") or 1
        if mc > 0:
            fcf_yield = fcf / mc
            if fcf_yield > 0.05:
                eq_score = min(eq_score + 5, 30)
            elif fcf_yield < 0:
                eq_score = max(eq_score - 5, 0)

        scores["earnings_quality"] = {
            "score": min(eq_score, 30),
            "max": 30,
            "weight": "30%",
            "label": "Earnings Quality & Cash Flow"
        }

        # ── 25% Growth & Operations ─────────────────
        growth_score = 0
        rev_growth = data.get("revenue_growth") or 0
        earn_growth = data.get("earnings_growth") or 0

        if rev_growth > 0.25:
            growth_score += 12
        elif rev_growth > 0.10:
            growth_score += 9
        elif rev_growth > 0.02:
            growth_score += 5
        elif rev_growth < -0.05:
            growth_score -= 3

        if earn_growth > 0.25:
            growth_score += 8
        elif earn_growth > 0.10:
            growth_score += 6
        elif earn_growth > 0:
            growth_score += 3
        elif earn_growth < -0.10:
            growth_score -= 3

        # Margin quality
        op_margin = data.get("operating_margin") or 0
        if op_margin > 0.20:
            growth_score += 5
        elif op_margin > 0.10:
            growth_score += 3
        elif op_margin < 0:
            growth_score -= 2

        scores["growth_operations"] = {
            "score": max(min(growth_score, 25), 0),
            "max": 25,
            "weight": "25%",
            "label": "Growth & Operations"
        }

        # ── 20% Balance Sheet & Debt ────────────────
        bs_score = 0
        ebitda = data.get("ebitda") or 1
        net_debt = data.get("net_debt") or 0
        current_ratio = data.get("current_ratio") or 1

        net_debt_ebitda = net_debt / abs(ebitda) if ebitda != 0 else 10
        if net_debt_ebitda < 0:  # Net cash
            bs_score += 20
        elif net_debt_ebitda < 1:
            bs_score += 17
        elif net_debt_ebitda < 2:
            bs_score += 13
        elif net_debt_ebitda < 3:
            bs_score += 9
        elif net_debt_ebitda < 5:
            bs_score += 4
        else:
            bs_score += 0

        if current_ratio >= 2:
            bs_score = min(bs_score + 2, 20)
        elif current_ratio < 1:
            bs_score = max(bs_score - 3, 0)

        scores["balance_sheet"] = {
            "score": min(bs_score, 20),
            "max": 20,
            "weight": "20%",
            "label": "Balance Sheet & Debt"
        }

        # ── 15% Valuation ──────────────────────────
        val_score = 0
        pe = data.get("pe_ratio") or 99
        peg = data.get("peg_ratio") or 99
        ev_ebitda = data.get("ev_ebitda") or 99

        if peg < 0.8:
            val_score += 15
        elif peg < 1.2:
            val_score += 12
        elif peg < 1.8:
            val_score += 9
        elif peg < 2.5:
            val_score += 6
        else:
            val_score += 3

        # EV/EBITDA check
        if ev_ebitda < 10:
            val_score = min(val_score + 2, 15)
        elif ev_ebitda > 30:
            val_score = max(val_score - 2, 0)

        # Price vs analyst target
        price = data.get("current_price") or 0
        target = data.get("target_price") or 0
        if price and target:
            upside = (target - price) / price
            if upside > 0.30:
                val_score = min(val_score + 2, 15)
            elif upside < -0.10:
                val_score = max(val_score - 2, 0)

        scores["valuation"] = {
            "score": min(val_score, 15),
            "max": 15,
            "weight": "15%",
            "label": "Valuation"
        }

        # ── 10% Catalysts & Risks ──────────────────
        cat_score = 5  # Base neutral score

        # Risk penalties
        risk_data = results.get("risk", {})
        red_flags = risk_data.get("red_flags", []) if isinstance(risk_data, dict) else []
        critical_flags = [f for f in red_flags if f.get("severity") == "CRITICAL"]
        high_flags = [f for f in red_flags if f.get("severity") == "HIGH"]

        cat_score -= len(critical_flags) * 3
        cat_score -= len(high_flags) * 1

        # Dividend bonus
        div_yield = data.get("dividend_yield") or 0
        if div_yield > 0.03:
            cat_score += 2

        # Analyst coverage bonus
        num_analysts = data.get("num_analysts") or 0
        if num_analysts >= 5:
            cat_score += 1

        scores["catalysts_risks"] = {
            "score": max(min(cat_score, 10), 0),
            "max": 10,
            "weight": "10%",
            "label": "Catalysts & Risk Profile"
        }

        # Total score
        total = sum(s["score"] for s in scores.values())
        scores["total"] = total
        scores["max_possible"] = 100

        return scores

    def _make_decision(self, score_breakdown: dict) -> dict:
        """Convert score to decision."""
        total = score_breakdown.get("total", 0)

        if total >= 70:
            return {
                "action": "BUY",
                "conviction": "HIGH" if total >= 80 else "MEDIUM",
                "color": "green",
                "emoji": "✅",
                "label": "شراء / BUY"
            }
        elif total >= 50:
            return {
                "action": "WATCH",
                "conviction": "MEDIUM",
                "color": "yellow",
                "emoji": "👀",
                "label": "مراقبة / WATCH"
            }
        else:
            return {
                "action": "AVOID",
                "conviction": "HIGH" if total < 35 else "MEDIUM",
                "color": "red",
                "emoji": "❌",
                "label": "تجنب / AVOID"
            }

    def _portfolio_parameters(self, data: dict, decision: dict) -> dict:
        """Generate portfolio management parameters."""
        price = data.get("current_price") or 0
        target = data.get("target_price") or 0
        action = decision.get("action", "WATCH")

        params = {}

        if price and action == "BUY":
            params["entry_zone"] = {
                "lower": round(price * 0.97, 2),
                "upper": round(price * 1.02, 2),
                "description": "Ideal entry range (current price ±2%)"
            }
            params["accumulation_zone"] = {
                "lower": round(price * 0.88, 2),
                "upper": round(price * 0.97, 2),
                "description": "Add on weakness (8-12% below current)"
            }
            params["target_1"] = {
                "price": round(price * 1.20, 2),
                "description": "First target (+20%)"
            }
            params["target_2"] = {
                "price": round(price * 1.40, 2),
                "description": "Second target (+40%)"
            }
            params["stop_loss"] = {
                "price": round(price * 0.85, 2),
                "description": "Stop loss (-15%)"
            }
            params["invalidation"] = {
                "price": round(price * 0.80, 2),
                "description": "Thesis invalidation (-20%)"
            }
            params["position_size"] = "2-5% of portfolio"
            params["catalyst"] = "Next earnings release"

        elif action == "WATCH":
            params["watch_triggers"] = [
                f"Price pulls back to ${round(price * 0.90, 2) if price else 'N/A'}",
                "Earnings beat with guidance raise",
                "Valuation becomes more attractive (P/E < current)"
            ]
            params["avoid_triggers"] = [
                "Earnings miss with guidance cut",
                "Management credibility issues",
                "Deteriorating margins for 2+ quarters"
            ]

        elif action == "AVOID":
            params["reconsider_if"] = [
                "Price drops 30%+ and fundamentals stabilize",
                "Debt significantly reduced",
                "New management with clear turnaround plan"
            ]

        return params

    def _ai_decision(self, data: dict, results: dict, scores: dict, decision: dict) -> str:
        """AI-generated investment decision rationale."""
        score_text = "\n".join([
            f"  - {v['label']}: {v['score']}/{v['max']} ({v['weight']})"
            for k, v in scores.items()
            if isinstance(v, dict) and 'score' in v
        ])

        prompt = f"""Make the final investment decision for {data.get('company_name', data.get('symbol'))}.

**Investment Score Breakdown:**
{score_text}
**TOTAL SCORE: {scores.get('total', 0)}/100**
**DECISION: {decision.get('action')} ({decision.get('conviction')} conviction)**

**Company Snapshot:**
- Current Price: ${data.get('current_price', 'N/A')}
- Market Cap: ${(data.get('market_cap') or 0)/1e9:.1f}B
- Revenue: ${(data.get('revenue') or 0)/1e9:.1f}B
- Net Margin: {(data.get('profit_margin') or 0)*100:.1f}%
- P/E: {data.get('pe_ratio') or 'N/A'}x
- Revenue Growth: {(data.get('revenue_growth') or 0)*100:.1f}%

Provide the final institutional investment memo:

1. **DECISION**: {decision.get('label')} — State clearly with conviction level

2. **Investment Thesis** (3-4 sentences — why this decision)

3. **Key Supporting Factors** (Top 3 reasons for this decision)

4. **Primary Risks** (Top 2 risks to monitor)

5. **Entry/Position Parameters**:
   - Recommended entry price range
   - Position sizing recommendation
   - Time horizon
   - Key catalysts to watch

6. **Exit Strategy**:
   - Target price(s) and timeline
   - Stop-loss level
   - Conditions that would change the thesis

7. **Final Statement** (2-3 sentences for investment committee)

Write as if presenting to an investment committee with $1B+ at stake. Be decisive."""

        return self._call(prompt, max_tokens=2000)
