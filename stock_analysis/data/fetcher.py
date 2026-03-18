"""Fetch and structure stock data from Yahoo Finance."""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


@dataclass
class StockDataBundle:
    """Holds all raw financial tables for a single ticker."""
    ticker: str
    company_name: str
    sector: Optional[str]
    market: Optional[str]
    currency: Optional[str]

    # Financial statements (annual, most-recent year first)
    income_statement: pd.DataFrame = field(default_factory=pd.DataFrame)
    balance_sheet: pd.DataFrame = field(default_factory=pd.DataFrame)
    cash_flow: pd.DataFrame = field(default_factory=pd.DataFrame)

    # Derived / market data
    market_cap: Optional[float] = None
    enterprise_value: Optional[float] = None
    trailing_pe: Optional[float] = None
    forward_pe: Optional[float] = None
    shares_outstanding: Optional[float] = None
    current_price: Optional[float] = None

    # Info dict (raw yfinance)
    info: dict = field(default_factory=dict)


def _safe_float(value) -> Optional[float]:
    """Convert a value to float safely, returning None on failure."""
    try:
        f = float(value)
        return None if (np.isnan(f) or np.isinf(f)) else f
    except (TypeError, ValueError):
        return None


def fetch_stock_data(ticker: str) -> StockDataBundle:
    """
    Fetch all available financial data for *ticker* from Yahoo Finance.

    Returns a StockDataBundle with DataFrames indexed by field name
    and columns ordered most-recent-year first.
    """
    logger.info("جاري جلب بيانات: %s", ticker)

    yf_ticker = yf.Ticker(ticker.upper())
    info: dict = yf_ticker.info or {}

    # ── Company metadata ──────────────────────────────────────────────────────
    company_name = (
        info.get("longName")
        or info.get("shortName")
        or ticker.upper()
    )
    sector = info.get("sector")
    market = info.get("exchange") or info.get("market")
    currency = info.get("currency")

    # ── Financial statements ──────────────────────────────────────────────────
    income_stmt = _normalise_df(yf_ticker.financials)
    balance_sheet = _normalise_df(yf_ticker.balance_sheet)
    cash_flow_stmt = _normalise_df(yf_ticker.cashflow)

    # ── Market / valuation data ───────────────────────────────────────────────
    market_cap = _safe_float(info.get("marketCap"))
    enterprise_value = _safe_float(info.get("enterpriseValue"))
    trailing_pe = _safe_float(info.get("trailingPE"))
    forward_pe = _safe_float(info.get("forwardPE"))
    shares_outstanding = _safe_float(info.get("sharesOutstanding"))
    current_price = _safe_float(
        info.get("currentPrice")
        or info.get("regularMarketPrice")
        or info.get("previousClose")
    )

    bundle = StockDataBundle(
        ticker=ticker.upper(),
        company_name=company_name,
        sector=sector,
        market=market,
        currency=currency,
        income_statement=income_stmt,
        balance_sheet=balance_sheet,
        cash_flow=cash_flow_stmt,
        market_cap=market_cap,
        enterprise_value=enterprise_value,
        trailing_pe=trailing_pe,
        forward_pe=forward_pe,
        shares_outstanding=shares_outstanding,
        current_price=current_price,
        info=info,
    )

    logger.info(
        "تم جلب البيانات بنجاح لـ %s (%s)", company_name, ticker.upper()
    )
    return bundle


def _normalise_df(df: Optional[pd.DataFrame]) -> pd.DataFrame:
    """
    Normalise a yfinance financial statement DataFrame.

    - Transpose so rows = fields, columns = fiscal years (most recent first)
    - Replace infinity values with NaN
    - Sort columns descending (most recent year first)
    """
    if df is None or df.empty:
        return pd.DataFrame()

    # yfinance returns columns = dates, rows = fields; keep as-is
    # sort columns (dates) descending
    try:
        df = df.sort_index(axis=1, ascending=False)
    except Exception:
        pass

    # Replace inf with NaN
    df = df.replace([np.inf, -np.inf], np.nan)
    return df


def get_field(df: pd.DataFrame, *field_names: str) -> Optional[pd.Series]:
    """
    Try multiple alternative field names and return the first matching Series.
    Returns None if none found.
    """
    if df.empty:
        return None
    for name in field_names:
        if name in df.index:
            return df.loc[name]
    return None


def get_scalar(df: pd.DataFrame, *field_names: str, year_idx: int = 0) -> Optional[float]:
    """
    Return a single scalar value from a financial statement.

    *year_idx* 0 = most recent year, 1 = prior year, etc.
    """
    series = get_field(df, *field_names)
    if series is None or series.empty:
        return None
    try:
        values = [_safe_float(v) for v in series.iloc[:]]
        valid = [(i, v) for i, v in enumerate(values) if v is not None]
        if not valid:
            return None
        # Return the value at the requested year index (if available)
        for idx, val in valid:
            if idx == year_idx:
                return val
        return valid[0][1]  # fallback to most recent
    except Exception:
        return None
