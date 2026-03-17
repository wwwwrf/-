"""AI Market Sentiment Analyzer - analyzes news and market sentiment."""

from .base_agent import BaseAgent


SYSTEM_PROMPT = """You are a market intelligence analyst specializing in sentiment analysis.
You analyze news, analyst reports, and market data to gauge investor sentiment.
You identify shifts in narrative before they impact stock prices.
You provide quantitative sentiment scores and qualitative insights."""


class SentimentAnalyzerAgent(BaseAgent):
    """AI Market Sentiment Analyzer."""

    def __init__(self):
        super().__init__("AI Sentiment Analyzer", SYSTEM_PROMPT)

    def analyze(self, data: dict, news: list) -> dict:
        """Analyze market sentiment from multiple signals."""
        quant_score = self._quantitative_sentiment(data)
        news_summary = self._summarize_news(news)
        ai_analysis = self._ai_sentiment_analysis(data, news_summary, quant_score)

        return {
            "quantitative_score": quant_score,
            "news_summary": news_summary,
            "ai_analysis": ai_analysis,
            "overall_score": quant_score.get("composite", 50),
        }

    def _quantitative_sentiment(self, data: dict) -> dict:
        """Calculate quantitative sentiment indicators."""
        scores = {}

        # 1. Analyst sentiment
        rec = (data.get("analyst_recommendation") or "").lower()
        rec_map = {
            "strong_buy": 85, "strongbuy": 85, "buy": 70,
            "outperform": 65, "overweight": 65,
            "hold": 50, "neutral": 50, "equal-weight": 50,
            "underperform": 30, "underweight": 30,
            "sell": 20, "strong_sell": 10, "strongsell": 10
        }
        scores["analyst"] = rec_map.get(rec, 50)

        # 2. Price vs target
        price = data.get("current_price") or 0
        target = data.get("target_price") or 0
        if price and target:
            upside = (target - price) / price * 100
            if upside > 20:
                scores["price_target"] = 80
            elif upside > 10:
                scores["price_target"] = 65
            elif upside > 0:
                scores["price_target"] = 55
            elif upside > -10:
                scores["price_target"] = 40
            else:
                scores["price_target"] = 25
        else:
            scores["price_target"] = 50

        # 3. Momentum (52-week position)
        high_52 = data.get("52w_high") or 0
        low_52 = data.get("52w_low") or 0
        if price and high_52 and low_52 and (high_52 - low_52) > 0:
            position = (price - low_52) / (high_52 - low_52) * 100
            scores["momentum"] = position
        else:
            scores["momentum"] = 50

        # 4. Growth sentiment
        rev_growth = data.get("revenue_growth") or 0
        earn_growth = data.get("earnings_growth") or 0
        avg_growth = (rev_growth + earn_growth) / 2
        if avg_growth > 0.20:
            scores["growth"] = 80
        elif avg_growth > 0.10:
            scores["growth"] = 65
        elif avg_growth > 0:
            scores["growth"] = 55
        elif avg_growth > -0.10:
            scores["growth"] = 40
        else:
            scores["growth"] = 25

        # 5. Valuation sentiment (contrarian - cheap is bullish)
        pe = data.get("pe_ratio") or 20
        if pe < 10:
            scores["valuation"] = 75
        elif pe < 15:
            scores["valuation"] = 65
        elif pe < 25:
            scores["valuation"] = 55
        elif pe < 40:
            scores["valuation"] = 40
        else:
            scores["valuation"] = 25

        # Composite score
        weights = {
            "analyst": 0.30,
            "price_target": 0.25,
            "momentum": 0.20,
            "growth": 0.15,
            "valuation": 0.10,
        }
        composite = sum(scores.get(k, 50) * w for k, w in weights.items())
        scores["composite"] = round(composite)

        # Sentiment label
        if composite >= 70:
            scores["label"] = "BULLISH"
            scores["color"] = "green"
        elif composite >= 55:
            scores["label"] = "MODERATELY BULLISH"
            scores["color"] = "lightgreen"
        elif composite >= 45:
            scores["label"] = "NEUTRAL"
            scores["color"] = "yellow"
        elif composite >= 30:
            scores["label"] = "MODERATELY BEARISH"
            scores["color"] = "orange"
        else:
            scores["label"] = "BEARISH"
            scores["color"] = "red"

        return scores

    def _summarize_news(self, news: list) -> str:
        """Summarize recent news items."""
        if not news:
            return "No recent news available."

        summaries = []
        for item in news[:10]:
            title = item.get("title", "")
            publisher = item.get("publisher", "")
            if title:
                summaries.append(f"- {title} ({publisher})")

        return "\n".join(summaries) if summaries else "No recent news available."

    def _ai_sentiment_analysis(self, data: dict, news_summary: str, quant: dict) -> str:
        """AI-powered sentiment analysis."""
        prompt = f"""Analyze market sentiment for {data.get('company_name', data.get('symbol'))}.

**Quantitative Sentiment Indicators:**
- Analyst Sentiment Score: {quant.get('analyst', 50)}/100
- Price vs Target Score: {quant.get('price_target', 50)}/100
- Momentum Score: {quant.get('momentum', 50)}/100
- Growth Sentiment: {quant.get('growth', 50)}/100
- Valuation Score: {quant.get('valuation', 50)}/100
- **Composite Sentiment Score: {quant.get('composite', 50)}/100 ({quant.get('label', 'NEUTRAL')})**

**Recent News Headlines:**
{news_summary}

**Key Metrics:**
- Analyst Recommendation: {data.get('analyst_recommendation', 'N/A').upper() if data.get('analyst_recommendation') else 'N/A'}
- Price Target: ${data.get('target_price', 'N/A')} vs Current: ${data.get('current_price', 'N/A')}
- Revenue Growth: {(data.get('revenue_growth') or 0)*100:.1f}%
- 52W Performance: Price at {quant.get('momentum', 50):.0f}% of 52W range

Provide:
1. **Overall Market Sentiment** (Bullish/Bearish/Neutral with rationale)
2. **News Sentiment Analysis** (Key themes, tone shift, concerns)
3. **Institutional Positioning** (Based on available signals)
4. **Retail vs Institutional Sentiment Divergence** (if any)
5. **Sentiment Catalysts** (What could shift sentiment)
6. **Contrarian Indicators** (Is sentiment extreme in either direction?)
7. **Market Sentiment Score**: X/100 with explanation

Be concise and actionable."""

        return self._call(prompt, max_tokens=1500)


class MultiBaggerFinder(BaseAgent):
    """AI Multi-Bagger Finder - identifies stocks with 2x-5x potential."""

    def __init__(self):
        super().__init__(
            "AI Multi-Bagger Finder",
            """You are a growth equity analyst specializing in identifying multi-bagger opportunities.
You look for companies with: exceptional unit economics, large TAM, competitive moats,
accelerating revenue, expanding margins, and management with skin in the game.
You've identified companies like Amazon, Netflix, and Tesla before their major runs.
Focus on companies that can 2x, 3x, or 5x over 3-5 years."""
        )

    def analyze(self, data: dict) -> dict:
        """Assess multi-bagger potential."""
        score = self._score_multibagger_potential(data)
        ai_analysis = self._ai_multibagger_analysis(data, score)

        return {
            "score": score,
            "ai_analysis": ai_analysis,
            "potential_multiple": self._estimate_multiple(score),
        }

    def _score_multibagger_potential(self, data: dict) -> dict:
        """Score multi-bagger potential 0-100."""
        scores = {}

        # Revenue growth (most important)
        rev_growth = data.get("revenue_growth") or 0
        if rev_growth > 0.30:
            scores["revenue_growth"] = 90
        elif rev_growth > 0.20:
            scores["revenue_growth"] = 75
        elif rev_growth > 0.10:
            scores["revenue_growth"] = 55
        elif rev_growth > 0:
            scores["revenue_growth"] = 35
        else:
            scores["revenue_growth"] = 10

        # Margin expansion potential
        gross_margin = data.get("gross_margin") or 0
        op_margin = data.get("operating_margin") or 0
        if gross_margin > 0.60 and op_margin < gross_margin * 0.5:
            scores["margin_expansion"] = 80  # High gross margin, room to expand op margin
        elif gross_margin > 0.40:
            scores["margin_expansion"] = 60
        elif op_margin > 0.20:
            scores["margin_expansion"] = 40
        else:
            scores["margin_expansion"] = 20

        # Valuation (cheap relative to growth)
        peg = data.get("peg_ratio") or 999
        if peg < 0.5:
            scores["valuation"] = 90
        elif peg < 1.0:
            scores["valuation"] = 75
        elif peg < 1.5:
            scores["valuation"] = 55
        elif peg < 2.5:
            scores["valuation"] = 35
        else:
            scores["valuation"] = 15

        # Revenue acceleration check
        earn_growth = data.get("earnings_growth") or 0
        if earn_growth > rev_growth * 1.5:  # Earnings growing faster than revenue
            scores["earnings_leverage"] = 80
        elif earn_growth > rev_growth:
            scores["earnings_leverage"] = 60
        elif earn_growth > 0:
            scores["earnings_leverage"] = 40
        else:
            scores["earnings_leverage"] = 20

        # FCF generation
        fcf = data.get("free_cash_flow") or 0
        market_cap = data.get("market_cap") or 1
        fcf_yield = fcf / market_cap if market_cap else 0
        if fcf_yield > 0.05:
            scores["fcf_quality"] = 80
        elif fcf_yield > 0.02:
            scores["fcf_quality"] = 60
        elif fcf_yield > 0:
            scores["fcf_quality"] = 40
        elif fcf < 0 and rev_growth > 0.25:  # Investing for growth
            scores["fcf_quality"] = 50
        else:
            scores["fcf_quality"] = 20

        # Composite
        weights = {
            "revenue_growth": 0.35,
            "margin_expansion": 0.20,
            "valuation": 0.20,
            "earnings_leverage": 0.15,
            "fcf_quality": 0.10,
        }
        composite = sum(scores.get(k, 50) * w for k, w in weights.items())
        scores["composite"] = round(composite)

        if composite >= 70:
            scores["label"] = "HIGH MULTI-BAGGER POTENTIAL"
        elif composite >= 55:
            scores["label"] = "MODERATE MULTI-BAGGER POTENTIAL"
        elif composite >= 40:
            scores["label"] = "LOW MULTI-BAGGER POTENTIAL"
        else:
            scores["label"] = "NOT A MULTI-BAGGER CANDIDATE"

        return scores

    def _estimate_multiple(self, score: dict) -> str:
        """Estimate potential return multiple."""
        composite = score.get("composite", 0)
        if composite >= 75:
            return "3x - 5x (3-5 year horizon)"
        elif composite >= 60:
            return "2x - 3x (3-5 year horizon)"
        elif composite >= 45:
            return "1.5x - 2x (3-5 year horizon)"
        else:
            return "< 1.5x (limited upside)"

    def _ai_multibagger_analysis(self, data: dict, score: dict) -> str:
        """AI analysis of multi-bagger potential."""
        prompt = f"""Assess the multi-bagger investment potential of {data.get('company_name', data.get('symbol'))}.

**Multi-Bagger Scoring:**
- Revenue Growth Score: {score.get('revenue_growth', 0)}/100
- Margin Expansion Score: {score.get('margin_expansion', 0)}/100
- Valuation Score: {score.get('valuation', 0)}/100
- Earnings Leverage Score: {score.get('earnings_leverage', 0)}/100
- FCF Quality Score: {score.get('fcf_quality', 0)}/100
- **Composite Score: {score.get('composite', 0)}/100**
- **Potential: {self._estimate_multiple(score)}**

**Current Metrics:**
- Revenue Growth: {(data.get('revenue_growth') or 0)*100:.1f}%
- Gross Margin: {(data.get('gross_margin') or 0)*100:.1f}%
- PEG Ratio: {data.get('peg_ratio') or 'N/A'}
- Market Cap: ${(data.get('market_cap') or 0)/1e9:.1f}B
- FCF: ${(data.get('free_cash_flow') or 0)/1e9:.1f}B

Analyze:
1. **Investment Thesis** (Why this could be a multi-bagger)
2. **Key Value Drivers** (What will drive the multiple expansion)
3. **Addressable Market** (TAM analysis)
4. **Competitive Moat** (Sustainable advantages)
5. **Inflection Points** (What needs to happen for 2x-5x)
6. **Timeline** (Realistic timeframe for the thesis)
7. **Invalidation Factors** (What would kill the thesis)
8. **Final Multi-Bagger Verdict**: YES/NO/MAYBE with conviction level

Be honest — not everything is a multi-bagger."""

        return self._call(prompt, max_tokens=1500)
