"""
Mock data for demonstration / offline testing.
In production, real data from Yahoo Finance and other APIs is used.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def get_mock_data(symbol: str) -> dict:
    """Return realistic mock financial data for demonstration."""

    # Symbol-specific overrides
    profiles = {
        "AAPL": {
            "company_name": "Apple Inc.",
            "sector": "Technology",
            "industry": "Consumer Electronics",
            "country": "United States",
            "market_cap": 3_200_000_000_000,
            "current_price": 213.49,
            "pe_ratio": 33.5,
            "revenue": 385_706_000_000,
            "net_income": 101_956_000_000,
            "gross_margin": 0.458,
            "operating_margin": 0.297,
            "profit_margin": 0.264,
            "revenue_growth": 0.051,
            "earnings_growth": 0.110,
            "total_debt": 97_141_000_000,
            "total_cash": 67_150_000_000,
            "operating_cash_flow": 113_751_000_000,
            "free_cash_flow": 109_174_000_000,
            "ebitda": 129_867_000_000,
            "roe": 1.474,
            "roa": 0.225,
            "beta": 1.24,
            "dividend_yield": 0.0047,
            "peg_ratio": 3.05,
            "ev_ebitda": 24.8,
            "pb_ratio": 48.5,
            "ps_ratio": 8.3,
            "current_ratio": 1.04,
            "debt_to_equity": 1.47,
            "eps": 6.42,
            "forward_eps": 7.15,
            "forward_pe": 29.8,
            "book_value": 4.38,
            "target_price": 237.0,
            "target_high": 275.0,
            "target_low": 185.0,
            "analyst_recommendation": "buy",
            "num_analysts": 42,
            "52w_high": 237.23,
            "52w_low": 164.08,
            "shares_outstanding": 15_115_823_000,
            "enterprise_value": 3_226_000_000_000,
            "peers": ["MSFT", "GOOGL", "META", "AMZN", "NVDA"],
            "description": "Apple Inc. designs, manufactures, and markets smartphones, personal computers, tablets, wearables, and accessories worldwide. The company offers iPhone, Mac, iPad, and Wearables, Home and Accessories."
        },
        "NVDA": {
            "company_name": "NVIDIA Corporation",
            "sector": "Technology",
            "industry": "Semiconductors",
            "country": "United States",
            "market_cap": 3_300_000_000_000,
            "current_price": 135.50,
            "pe_ratio": 52.3,
            "revenue": 130_497_000_000,
            "net_income": 72_880_000_000,
            "gross_margin": 0.748,
            "operating_margin": 0.612,
            "profit_margin": 0.559,
            "revenue_growth": 1.148,
            "earnings_growth": 2.290,
            "total_debt": 8_462_000_000,
            "total_cash": 26_800_000_000,
            "operating_cash_flow": 77_000_000_000,
            "free_cash_flow": 74_700_000_000,
            "ebitda": 83_400_000_000,
            "roe": 1.234,
            "roa": 0.578,
            "beta": 1.68,
            "dividend_yield": 0.0004,
            "peg_ratio": 0.82,
            "ev_ebitda": 38.5,
            "pb_ratio": 38.2,
            "ps_ratio": 24.5,
            "current_ratio": 4.17,
            "debt_to_equity": 0.157,
            "eps": 2.94,
            "forward_eps": 4.12,
            "forward_pe": 32.9,
            "book_value": 3.54,
            "target_price": 160.0,
            "target_high": 200.0,
            "target_low": 105.0,
            "analyst_recommendation": "strong_buy",
            "num_analysts": 55,
            "52w_high": 153.13,
            "52w_low": 75.61,
            "shares_outstanding": 24_280_000_000,
            "enterprise_value": 3_282_000_000_000,
            "peers": ["AMD", "INTC", "QCOM", "AVGO", "TSM"],
            "description": "NVIDIA Corporation provides graphics and compute and networking solutions. The company operates through two segments: Compute & Networking and Graphics."
        },
        "MSFT": {
            "company_name": "Microsoft Corporation",
            "sector": "Technology",
            "industry": "Software—Infrastructure",
            "country": "United States",
            "market_cap": 3_100_000_000_000,
            "current_price": 418.30,
            "pe_ratio": 35.2,
            "revenue": 245_122_000_000,
            "net_income": 88_136_000_000,
            "gross_margin": 0.695,
            "operating_margin": 0.447,
            "profit_margin": 0.360,
            "revenue_growth": 0.158,
            "earnings_growth": 0.218,
            "total_debt": 43_174_000_000,
            "total_cash": 78_355_000_000,
            "operating_cash_flow": 118_548_000_000,
            "free_cash_flow": 102_561_000_000,
            "ebitda": 124_300_000_000,
            "roe": 0.388,
            "roa": 0.176,
            "beta": 0.90,
            "dividend_yield": 0.0077,
            "peg_ratio": 1.61,
            "ev_ebitda": 24.5,
            "pb_ratio": 13.6,
            "ps_ratio": 12.5,
            "current_ratio": 1.27,
            "debt_to_equity": 0.198,
            "eps": 11.80,
            "forward_eps": 13.10,
            "forward_pe": 31.9,
            "book_value": 30.73,
            "target_price": 468.0,
            "target_high": 550.0,
            "target_low": 380.0,
            "analyst_recommendation": "strong_buy",
            "num_analysts": 60,
            "52w_high": 468.35,
            "52w_low": 385.58,
            "shares_outstanding": 7_432_000_000,
            "enterprise_value": 3_065_000_000_000,
            "peers": ["AAPL", "GOOGL", "AMZN", "CRM", "ORCL"],
            "description": "Microsoft Corporation develops and supports software, services, devices, and solutions worldwide. The company operates through Productivity and Business Processes, Intelligent Cloud, and More Personal Computing segments."
        },
    }

    # Default profile
    default = {
        "company_name": f"{symbol} Corporation",
        "sector": "Technology",
        "industry": "Software",
        "country": "United States",
        "market_cap": 50_000_000_000,
        "current_price": 100.0,
        "pe_ratio": 25.0,
        "revenue": 10_000_000_000,
        "net_income": 1_500_000_000,
        "gross_margin": 0.55,
        "operating_margin": 0.18,
        "profit_margin": 0.15,
        "revenue_growth": 0.12,
        "earnings_growth": 0.15,
        "total_debt": 5_000_000_000,
        "total_cash": 8_000_000_000,
        "operating_cash_flow": 2_000_000_000,
        "free_cash_flow": 1_500_000_000,
        "ebitda": 2_500_000_000,
        "roe": 0.18,
        "roa": 0.08,
        "beta": 1.15,
        "dividend_yield": 0.01,
        "peg_ratio": 1.67,
        "ev_ebitda": 18.0,
        "pb_ratio": 4.5,
        "ps_ratio": 5.0,
        "current_ratio": 1.8,
        "debt_to_equity": 0.6,
        "eps": 4.0,
        "forward_eps": 4.5,
        "forward_pe": 22.0,
        "book_value": 22.0,
        "target_price": 115.0,
        "target_high": 135.0,
        "target_low": 85.0,
        "analyst_recommendation": "hold",
        "num_analysts": 20,
        "52w_high": 125.0,
        "52w_low": 78.0,
        "shares_outstanding": 500_000_000,
        "enterprise_value": 47_000_000_000,
        "peers": [],
        "description": f"{symbol} is a leading company in its sector focused on delivering innovative products and services."
    }

    profile = profiles.get(symbol.upper(), default)

    # Calculate derived fields
    profile.setdefault("net_debt", (profile.get("total_debt", 0) or 0) - (profile.get("total_cash", 0) or 0))
    profile.setdefault("ebitda_margin", (profile.get("ebitda", 0) or 0) / (profile.get("revenue", 1) or 1))
    profile.setdefault("roic", profile.get("roe", 0) * 0.7)
    profile.setdefault("payout_ratio", 0.15)
    profile.setdefault("dividend_rate", profile.get("current_price", 0) * profile.get("dividend_yield", 0))
    profile.setdefault("float_shares", profile.get("shares_outstanding", 0) * 0.85)
    profile.setdefault("avg_volume", 50_000_000)
    profile.setdefault("exchange", "NASDAQ")
    profile.setdefault("currency", "USD")
    profile["symbol"] = symbol.upper()

    # Generate mock price history
    profile["price_history"] = _generate_price_history(profile["current_price"])

    # Mock quarterly data
    profile["quarterly_income"] = _generate_quarterly_income(profile)
    profile["quarterly_balance"] = pd.DataFrame()
    profile["quarterly_cashflow"] = pd.DataFrame()
    profile["income_statement"] = pd.DataFrame()
    profile["balance_sheet"] = pd.DataFrame()
    profile["cash_flow"] = pd.DataFrame()

    # Data quality
    profile["sources_used"] = ["Yahoo Finance (Demo Mode)"]
    profile["data_conflicts"] = []
    profile["missing_critical_data"] = []
    profile["decision_blocked"] = False
    profile["timestamp"] = datetime.now().isoformat()

    return profile


def _generate_price_history(current_price: float, days: int = 500) -> pd.DataFrame:
    """Generate realistic price history with trend."""
    np.random.seed(42)
    dates = pd.date_range(end=datetime.now(), periods=days, freq='B')

    # Random walk with upward drift
    returns = np.random.normal(0.0003, 0.015, days)
    prices = [current_price * 0.65]  # Start lower
    for r in returns:
        prices.append(prices[-1] * (1 + r))

    prices = prices[:days]

    df = pd.DataFrame({
        'Open': [p * (1 - np.random.uniform(0, 0.01)) for p in prices],
        'High': [p * (1 + np.random.uniform(0, 0.015)) for p in prices],
        'Low': [p * (1 - np.random.uniform(0, 0.015)) for p in prices],
        'Close': prices,
        'Volume': np.random.randint(30_000_000, 120_000_000, days),
    }, index=dates)

    return df


def _generate_quarterly_income(profile: dict) -> pd.DataFrame:
    """Generate mock quarterly income data."""
    quarters = pd.date_range(end=datetime.now(), periods=12, freq='QE')
    annual_rev = profile.get("revenue", 10e9)
    growth = profile.get("revenue_growth", 0.1)

    data = {}
    for i, q in enumerate(reversed(quarters)):
        q_factor = (1 - growth) ** (i / 4)
        quarterly_rev = annual_rev / 4 * q_factor
        data[q] = {
            "Total Revenue": quarterly_rev,
            "Net Income": quarterly_rev * profile.get("profit_margin", 0.15),
            "Gross Profit": quarterly_rev * profile.get("gross_margin", 0.55),
        }

    return pd.DataFrame(data)


def get_mock_news(symbol: str) -> list:
    """Return mock news headlines."""
    name = symbol.upper()
    return [
        {"title": f"{name} Reports Record Revenue, Beats Analyst Expectations", "publisher": "Reuters", "link": "#"},
        {"title": f"{name} Announces $50B Share Buyback Program", "publisher": "Bloomberg", "link": "#"},
        {"title": f"Analysts Raise Price Target for {name} on Strong AI Demand", "publisher": "CNBC", "link": "#"},
        {"title": f"{name} Expands to New Markets, Sees Strong Demand", "publisher": "WSJ", "link": "#"},
        {"title": f"Institutional Investors Increase Stake in {name}", "publisher": "Financial Times", "link": "#"},
    ]
