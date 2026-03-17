"""
Multi-source financial data fetcher with data validation and conflict detection.
Sources: Yahoo Finance (yfinance), Financial Modeling Prep, Alpha Vantage, Polygon
"""

import os
import time
import json
import requests
import pandas as pd
import numpy as np
from typing import Optional
from datetime import datetime, timedelta


class DataFetcher:
    """Fetches and validates financial data from multiple sources."""

    def __init__(self):
        self.demo_mode = os.getenv("DEMO_MODE", "").lower() in ("1", "true", "yes")
        self.fmp_key = os.getenv("FMP_API_KEY", "")
        self.alpha_key = os.getenv("ALPHA_VANTAGE_KEY", "")
        self.polygon_key = os.getenv("POLYGON_KEY", "")
        self.data_sources = {}
        self.conflicts = []
        self.missing_data = []

    # ─────────────────────────────────────────────────
    # Primary: Yahoo Finance via yfinance
    # ─────────────────────────────────────────────────
    def fetch_yahoo_finance(self, symbol: str) -> dict:
        """Fetch comprehensive data from Yahoo Finance."""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            info = ticker.info or {}

            # Financials
            try:
                income_stmt = ticker.financials
                balance_sheet = ticker.balance_sheet
                cash_flow = ticker.cashflow
            except Exception:
                income_stmt = pd.DataFrame()
                balance_sheet = pd.DataFrame()
                cash_flow = pd.DataFrame()

            # Quarterly data
            try:
                q_income = ticker.quarterly_financials
                q_balance = ticker.quarterly_balance_sheet
                q_cashflow = ticker.quarterly_cashflow
            except Exception:
                q_income = pd.DataFrame()
                q_balance = pd.DataFrame()
                q_cashflow = pd.DataFrame()

            # Price history
            try:
                hist = ticker.history(period="2y")
            except Exception:
                hist = pd.DataFrame()

            return {
                "source": "Yahoo Finance",
                "symbol": symbol,
                "info": info,
                "income_statement": income_stmt,
                "balance_sheet": balance_sheet,
                "cash_flow": cash_flow,
                "quarterly_income": q_income,
                "quarterly_balance": q_balance,
                "quarterly_cashflow": q_cashflow,
                "price_history": hist,
                "success": True,
            }
        except Exception as e:
            return {"source": "Yahoo Finance", "symbol": symbol, "success": False, "error": str(e)}

    # ─────────────────────────────────────────────────
    # Financial Modeling Prep
    # ─────────────────────────────────────────────────
    def fetch_fmp(self, symbol: str) -> dict:
        """Fetch data from Financial Modeling Prep API."""
        if not self.fmp_key:
            return {"source": "FMP", "success": False, "error": "No API key"}
        base = "https://financialmodelingprep.com/api/v3"
        headers = {}
        result = {"source": "FMP", "symbol": symbol, "success": True}
        try:
            endpoints = {
                "profile": f"{base}/profile/{symbol}?apikey={self.fmp_key}",
                "income": f"{base}/income-statement/{symbol}?limit=10&apikey={self.fmp_key}",
                "balance": f"{base}/balance-sheet-statement/{symbol}?limit=10&apikey={self.fmp_key}",
                "cashflow": f"{base}/cash-flow-statement/{symbol}?limit=10&apikey={self.fmp_key}",
                "ratios": f"{base}/ratios/{symbol}?limit=10&apikey={self.fmp_key}",
                "peers": f"{base}/stock_peers?symbol={symbol}&apikey={self.fmp_key}",
            }
            for key, url in endpoints.items():
                try:
                    r = requests.get(url, timeout=10)
                    if r.status_code == 200:
                        result[key] = r.json()
                    else:
                        result[key] = None
                except Exception:
                    result[key] = None
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
        return result

    # ─────────────────────────────────────────────────
    # Alpha Vantage
    # ─────────────────────────────────────────────────
    def fetch_alpha_vantage(self, symbol: str) -> dict:
        """Fetch data from Alpha Vantage API."""
        if not self.alpha_key:
            return {"source": "Alpha Vantage", "success": False, "error": "No API key"}
        base = "https://www.alphavantage.co/query"
        result = {"source": "Alpha Vantage", "symbol": symbol, "success": True}
        try:
            functions = {
                "overview": {"function": "OVERVIEW", "symbol": symbol},
                "income": {"function": "INCOME_STATEMENT", "symbol": symbol},
                "balance": {"function": "BALANCE_SHEET", "symbol": symbol},
                "cashflow": {"function": "CASH_FLOW", "symbol": symbol},
            }
            for key, params in functions.items():
                try:
                    params["apikey"] = self.alpha_key
                    r = requests.get(base, params=params, timeout=10)
                    if r.status_code == 200:
                        data = r.json()
                        if "Note" in data or "Information" in data:
                            result[key] = None  # Rate limited
                        else:
                            result[key] = data
                    else:
                        result[key] = None
                    time.sleep(0.5)  # Rate limit
                except Exception:
                    result[key] = None
        except Exception as e:
            result["success"] = False
            result["error"] = str(e)
        return result

    # ─────────────────────────────────────────────────
    # Saudi Exchange (Tadawul) - Public scraping
    # ─────────────────────────────────────────────────
    def fetch_saudi_exchange(self, symbol: str) -> dict:
        """Attempt to fetch data for Saudi-listed stocks."""
        result = {"source": "Saudi Exchange", "symbol": symbol, "success": False}
        # Try Argaam-style data (public endpoints)
        try:
            # Check if it's a Saudi stock (4-digit code)
            if symbol.isdigit() and len(symbol) == 4:
                url = f"https://www.saudiexchange.sa/wps/portal/saudiexchange/ourmarkets/main-market-watch"
                result["note"] = "Saudi Exchange data requires authenticated access. Use FMP or Yahoo for Saudi ADRs."
            else:
                result["note"] = "Not a Saudi Exchange symbol (expected 4-digit code)"
        except Exception as e:
            result["error"] = str(e)
        return result

    # ─────────────────────────────────────────────────
    # Aggregation and Validation
    # ─────────────────────────────────────────────────
    def fetch_all(self, symbol: str) -> dict:
        """Fetch from all available sources and aggregate."""
        symbol = symbol.upper().strip()
        results = {}

        # Demo mode: use mock data
        if self.demo_mode:
            from ..utils.mock_data import get_mock_data
            return get_mock_data(symbol)

        # Always try Yahoo Finance
        results["yahoo"] = self.fetch_yahoo_finance(symbol)

        # If Yahoo fails (network issues), try mock data as fallback
        if not results["yahoo"].get("success"):
            try:
                from ..utils.mock_data import get_mock_data
                mock = get_mock_data(symbol)
                mock["sources_used"] = ["Demo Data (Network Unavailable)"]
                mock["_using_demo_data"] = True
                return mock
            except Exception:
                pass

        # Try FMP if key available
        if self.fmp_key:
            results["fmp"] = self.fetch_fmp(symbol)

        # Try Alpha Vantage if key available
        if self.alpha_key:
            results["alpha"] = self.fetch_alpha_vantage(symbol)

        # Saudi exchange check
        if symbol.isdigit():
            results["saudi"] = self.fetch_saudi_exchange(symbol)

        # Validate and detect conflicts
        validated = self._validate_and_aggregate(symbol, results)
        return validated

    def _validate_and_aggregate(self, symbol: str, raw: dict) -> dict:
        """Aggregate data, detect conflicts, identify missing data."""
        aggregated = {
            "symbol": symbol,
            "timestamp": datetime.now().isoformat(),
            "sources_used": [],
            "data_conflicts": [],
            "missing_critical_data": [],
            "decision_blocked": False,
            "block_reason": None,
        }

        # ── Yahoo Finance (primary) ──────────────────
        yahoo = raw.get("yahoo", {})
        if yahoo.get("success"):
            aggregated["sources_used"].append("Yahoo Finance")
            info = yahoo.get("info", {})

            # Basic company info
            aggregated["company_name"] = info.get("longName", info.get("shortName", symbol))
            aggregated["sector"] = info.get("sector", "Unknown")
            aggregated["industry"] = info.get("industry", "Unknown")
            aggregated["country"] = info.get("country", "Unknown")
            aggregated["exchange"] = info.get("exchange", "Unknown")
            aggregated["currency"] = info.get("currency", "USD")
            aggregated["description"] = info.get("longBusinessSummary", "")
            aggregated["employees"] = info.get("fullTimeEmployees")
            aggregated["website"] = info.get("website", "")

            # Market data
            aggregated["market_cap"] = info.get("marketCap")
            aggregated["enterprise_value"] = info.get("enterpriseValue")
            aggregated["current_price"] = info.get("currentPrice") or info.get("regularMarketPrice")
            aggregated["52w_high"] = info.get("fiftyTwoWeekHigh")
            aggregated["52w_low"] = info.get("fiftyTwoWeekLow")
            aggregated["beta"] = info.get("beta")
            aggregated["avg_volume"] = info.get("averageVolume")
            aggregated["shares_outstanding"] = info.get("sharesOutstanding")
            aggregated["float_shares"] = info.get("floatShares")

            # Valuation ratios
            aggregated["pe_ratio"] = info.get("trailingPE") or info.get("forwardPE")
            aggregated["forward_pe"] = info.get("forwardPE")
            aggregated["pb_ratio"] = info.get("priceToBook")
            aggregated["ps_ratio"] = info.get("priceToSalesTrailing12Months")
            aggregated["ev_ebitda"] = info.get("enterpriseToEbitda")
            aggregated["ev_revenue"] = info.get("enterpriseToRevenue")
            aggregated["peg_ratio"] = info.get("pegRatio")

            # Profitability
            aggregated["revenue"] = info.get("totalRevenue")
            aggregated["gross_margin"] = info.get("grossMargins")
            aggregated["operating_margin"] = info.get("operatingMargins")
            aggregated["profit_margin"] = info.get("profitMargins")
            aggregated["ebitda"] = info.get("ebitda")
            aggregated["ebitda_margin"] = (info.get("ebitda", 0) or 0) / (info.get("totalRevenue", 1) or 1) if info.get("totalRevenue") else None
            aggregated["net_income"] = info.get("netIncomeToCommon")
            aggregated["eps"] = info.get("trailingEps")
            aggregated["forward_eps"] = info.get("forwardEps")

            # Balance sheet
            aggregated["total_cash"] = info.get("totalCash")
            aggregated["total_debt"] = info.get("totalDebt")
            aggregated["net_debt"] = (info.get("totalDebt") or 0) - (info.get("totalCash") or 0)
            aggregated["current_ratio"] = info.get("currentRatio")
            aggregated["quick_ratio"] = info.get("quickRatio")
            aggregated["debt_to_equity"] = info.get("debtToEquity")
            aggregated["book_value"] = info.get("bookValue")
            aggregated["total_assets"] = None  # from financial statements

            # Cash flow
            aggregated["operating_cash_flow"] = info.get("operatingCashflow")
            aggregated["free_cash_flow"] = info.get("freeCashflow")
            aggregated["capex"] = None

            # Growth
            aggregated["revenue_growth"] = info.get("revenueGrowth")
            aggregated["earnings_growth"] = info.get("earningsGrowth")
            aggregated["eps_growth"] = info.get("earningsQuarterlyGrowth")

            # Dividends
            aggregated["dividend_yield"] = info.get("dividendYield")
            aggregated["dividend_rate"] = info.get("dividendRate")
            aggregated["payout_ratio"] = info.get("payoutRatio")

            # Returns
            aggregated["roe"] = info.get("returnOnEquity")
            aggregated["roa"] = info.get("returnOnAssets")

            # Analyst targets
            aggregated["target_price"] = info.get("targetMeanPrice")
            aggregated["target_high"] = info.get("targetHighPrice")
            aggregated["target_low"] = info.get("targetLowPrice")
            aggregated["analyst_recommendation"] = info.get("recommendationKey")
            aggregated["num_analysts"] = info.get("numberOfAnalystOpinions")

            # Historical data
            aggregated["price_history"] = yahoo.get("price_history")
            aggregated["income_statement"] = yahoo.get("income_statement")
            aggregated["balance_sheet"] = yahoo.get("balance_sheet")
            aggregated["cash_flow"] = yahoo.get("cash_flow")
            aggregated["quarterly_income"] = yahoo.get("quarterly_income")
            aggregated["quarterly_balance"] = yahoo.get("quarterly_balance")
            aggregated["quarterly_cashflow"] = yahoo.get("quarterly_cashflow")

        # ── FMP Enhancement ──────────────────────────
        fmp = raw.get("fmp", {})
        if fmp.get("success") and fmp.get("profile"):
            aggregated["sources_used"].append("Financial Modeling Prep")
            profile = fmp.get("profile", [{}])
            if isinstance(profile, list) and profile:
                p = profile[0]
                # Cross-validate revenue
                fmp_rev = p.get("revenue") or p.get("revenueTTM")
                yf_rev = aggregated.get("revenue")
                if fmp_rev and yf_rev:
                    diff_pct = abs(fmp_rev - yf_rev) / max(abs(yf_rev), 1) * 100
                    if diff_pct > 20:
                        aggregated["data_conflicts"].append(
                            f"Revenue conflict: YF={yf_rev:,.0f} vs FMP={fmp_rev:,.0f} ({diff_pct:.1f}% diff)"
                        )

            # Peers from FMP
            peers_data = fmp.get("peers", [])
            if isinstance(peers_data, list) and peers_data:
                first = peers_data[0] if isinstance(peers_data[0], dict) else {}
                aggregated["peers"] = first.get("peersList", [])
            else:
                aggregated["peers"] = []

            # FMP ratios
            ratios = fmp.get("ratios", [{}])
            if isinstance(ratios, list) and ratios:
                r = ratios[0]
                aggregated["roic"] = r.get("returnOnCapitalEmployed") or r.get("returnOnInvestedCapital")
                if not aggregated.get("roe"):
                    aggregated["roe"] = r.get("returnOnEquity")
            aggregated["fmp_raw"] = fmp
        else:
            aggregated["peers"] = []
            aggregated["roic"] = None

        # ── Alpha Vantage Enhancement ────────────────
        alpha = raw.get("alpha", {})
        if alpha.get("success") and alpha.get("overview"):
            aggregated["sources_used"].append("Alpha Vantage")
            ov = alpha.get("overview", {})
            # Cross-validate PE
            av_pe = float(ov.get("PERatio", 0) or 0)
            yf_pe = aggregated.get("pe_ratio") or 0
            if av_pe and yf_pe:
                diff = abs(av_pe - yf_pe)
                if diff > 5:
                    aggregated["data_conflicts"].append(
                        f"P/E conflict: YF={yf_pe:.1f} vs AV={av_pe:.1f}"
                    )
            aggregated["alpha_raw"] = alpha

        # ── Missing Data Detection ────────────────────
        critical_fields = {
            "revenue": "Total Revenue",
            "net_income": "Net Income",
            "operating_cash_flow": "Operating Cash Flow",
            "total_debt": "Total Debt",
            "current_price": "Current Price",
            "market_cap": "Market Cap",
        }
        for field, label in critical_fields.items():
            if not aggregated.get(field):
                aggregated["missing_critical_data"].append(label)

        # ── Decision Blocked? ────────────────────────
        if len(aggregated["missing_critical_data"]) >= 3:
            aggregated["decision_blocked"] = True
            aggregated["block_reason"] = (
                f"Insufficient data for analysis. Missing: {', '.join(aggregated['missing_critical_data'])}"
            )

        return aggregated

    # ─────────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────────
    def get_quarterly_data(self, symbol: str, quarters: int = 12) -> pd.DataFrame:
        """Get last N quarters of financial data."""
        data = self.fetch_yahoo_finance(symbol)
        if not data.get("success"):
            return pd.DataFrame()

        qi = data.get("quarterly_income")
        qb = data.get("quarterly_balance")
        qc = data.get("quarterly_cashflow")

        if qi is None or qi.empty:
            return pd.DataFrame()

        df = pd.DataFrame()
        if not qi.empty:
            qi_t = qi.T
            qi_t.index = pd.to_datetime(qi_t.index)
            df = qi_t.copy()

        return df.head(quarters)

    def get_sector_peers(self, symbol: str, sector: str = None) -> list:
        """Get sector peers for comparison."""
        data = self.fetch_all(symbol)
        peers = data.get("peers", [])

        # Fallback: common sector peers based on sector name
        if not peers and sector:
            sector_defaults = {
                "Technology": ["AAPL", "MSFT", "GOOGL", "META", "AMZN"],
                "Energy": ["XOM", "CVX", "COP", "SLB", "HAL"],
                "Financial Services": ["JPM", "BAC", "WFC", "GS", "MS"],
                "Healthcare": ["JNJ", "UNH", "PFE", "ABBV", "MRK"],
                "Consumer Cyclical": ["AMZN", "TSLA", "HD", "NKE", "MCD"],
                "Consumer Defensive": ["PG", "KO", "PEP", "WMT", "COST"],
                "Industrials": ["HON", "GE", "MMM", "CAT", "BA"],
                "Utilities": ["NEE", "DUK", "SO", "D", "EXC"],
                "Real Estate": ["AMT", "PLD", "CCI", "EQIX", "PSA"],
                "Materials": ["LIN", "APD", "FCX", "NEM", "DD"],
                "Communication Services": ["GOOGL", "META", "NFLX", "DIS", "T"],
            }
            peers = sector_defaults.get(sector, [])

        return [p for p in peers if p != symbol][:5]

    def fetch_news(self, symbol: str) -> list:
        """Fetch recent news for sentiment analysis."""
        try:
            import yfinance as yf
            ticker = yf.Ticker(symbol)
            news = ticker.news or []
            if news:
                return news[:20]
        except Exception:
            pass
        # Fallback to mock news
        try:
            from ..utils.mock_data import get_mock_news
            return get_mock_news(symbol)
        except Exception:
            return []

    def safe_float(self, val, default=None):
        """Safely convert to float."""
        try:
            if val is None:
                return default
            f = float(val)
            return f if not np.isnan(f) and not np.isinf(f) else default
        except (TypeError, ValueError):
            return default

    def format_large_number(self, num) -> str:
        """Format large numbers for display."""
        if num is None:
            return "N/A"
        try:
            num = float(num)
            if abs(num) >= 1e12:
                return f"{num/1e12:.2f}T"
            elif abs(num) >= 1e9:
                return f"{num/1e9:.2f}B"
            elif abs(num) >= 1e6:
                return f"{num/1e6:.2f}M"
            elif abs(num) >= 1e3:
                return f"{num/1e3:.2f}K"
            else:
                return f"{num:.2f}"
        except (TypeError, ValueError):
            return "N/A"
