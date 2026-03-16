"""Main orchestrator - coordinates all agents and modules for full analysis."""

import threading
from typing import Optional, Callable

from .data_fetcher import DataFetcher
from .valuation_engine import ValuationEngine
from .competitor_analysis import CompetitorAnalysis
from ..agents.financial_analyst import FinancialAnalystAgent
from ..agents.risk_detector import RiskDetectorAgent
from ..agents.forecast_engine import ForecastEngine
from ..agents.sentiment_analyzer import SentimentAnalyzerAgent, MultiBaggerFinder
from ..agents.investment_decision import InvestmentDecisionEngine


class AnalysisOrchestrator:
    """Coordinates all AI agents and analysis modules for comprehensive stock analysis."""

    def __init__(self):
        self.fetcher = DataFetcher()
        self.valuation = ValuationEngine()
        self.competitor = CompetitorAnalysis()

        # AI Agents
        self.financial_analyst = FinancialAnalystAgent()
        self.risk_detector = RiskDetectorAgent()
        self.forecast_engine = ForecastEngine()
        self.sentiment_analyzer = SentimentAnalyzerAgent()
        self.multibagger_finder = MultiBaggerFinder()
        self.decision_engine = InvestmentDecisionEngine()

    def analyze(self, symbol: str, progress_callback: Optional[Callable] = None) -> dict:
        """Run complete analysis pipeline."""
        results = {"symbol": symbol.upper(), "status": "in_progress"}

        def update(step: str, pct: int):
            if progress_callback:
                progress_callback(step, pct)

        # ── Step 1: Fetch Data ──────────────────────
        update("Fetching financial data from multiple sources...", 5)
        data = self.fetcher.fetch_all(symbol)
        results["data"] = data

        # Check if blocked
        if data.get("decision_blocked"):
            results["status"] = "blocked"
            results["block_reason"] = data.get("block_reason")
            return results

        # ── Step 2: Fetch News ──────────────────────
        update("Fetching news and market data...", 15)
        news = self.fetcher.fetch_news(symbol)
        results["news"] = news

        # ── Step 3: Valuation ───────────────────────
        update("Running valuation models (P/E, DCF, EV/EBITDA, PEG, FCF)...", 25)
        try:
            valuation_results = self.valuation.calculate(data)
            results["valuation"] = valuation_results
        except Exception as e:
            results["valuation"] = {"error": str(e)}

        # ── Step 4: Risk Analysis ───────────────────
        update("AI Risk Detection Engine scanning for red flags...", 35)
        try:
            risk_results = self.risk_detector.detect_risks(data)
            results["risk"] = risk_results
        except Exception as e:
            results["risk"] = {"error": str(e)}

        # ── Step 5: Forecast ────────────────────────
        update("AI Forecast Engine projecting financial performance...", 45)
        try:
            forecast_results = self.forecast_engine.forecast(data)
            results["forecast"] = forecast_results
        except Exception as e:
            results["forecast"] = {"error": str(e)}

        # ── Step 6: Sentiment Analysis ──────────────
        update("AI Sentiment Analyzer processing news and market signals...", 55)
        try:
            sentiment_results = self.sentiment_analyzer.analyze(data, news)
            results["sentiment"] = sentiment_results
        except Exception as e:
            results["sentiment"] = {"error": str(e)}

        # ── Step 7: Multi-Bagger Check ──────────────
        update("AI Multi-Bagger Finder evaluating growth potential...", 60)
        try:
            multibagger_results = self.multibagger_finder.analyze(data)
            results["multibagger"] = multibagger_results
        except Exception as e:
            results["multibagger"] = {"error": str(e)}

        # ── Step 8: Competitor Comparison ──────────
        update("Comparing with sector peers...", 68)
        try:
            peers = self.fetcher.get_sector_peers(symbol, data.get("sector"))
            if peers:
                comp_results = self.competitor.analyze(data, peers)
            else:
                comp_results = {"peers_analyzed": [], "comparison_table": None}
            results["competitor"] = comp_results
        except Exception as e:
            results["competitor"] = {"error": str(e)}

        # ── Step 9: Financial Analysis ──────────────
        update("AI Financial Analyst generating institutional report...", 78)
        try:
            financial_report = self.financial_analyst.analyze(data)
            earnings_quality = self.financial_analyst.analyze_earnings_quality(data)
            results["financial_report"] = financial_report
            results["earnings_quality"] = earnings_quality
        except Exception as e:
            results["financial_report"] = f"[Error: {str(e)}]"
            results["earnings_quality"] = f"[Error: {str(e)}]"

        # ── Step 10: Final Decision ─────────────────
        update("AI Investment Decision Engine making final recommendation...", 92)
        try:
            decision_results = self.decision_engine.decide(data, results)
            results["decision"] = decision_results
        except Exception as e:
            results["decision"] = {"error": str(e)}

        results["status"] = "complete"
        update("Analysis complete!", 100)

        return results
