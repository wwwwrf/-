"""
جلب البيانات المالية من مصادر متعددة
Data fetching from multiple sources (yfinance, etc.)
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional
import warnings
warnings.filterwarnings("ignore")


class StockDataFetcher:
    """يجلب كل البيانات المالية المطلوبة للتحليل"""

    def __init__(self, ticker: str):
        self.ticker = ticker.upper().strip()
        self.yf_ticker = yf.Ticker(self.ticker)
        self._info = None
        self._financials = None
        self._balance_sheet = None
        self._cashflow = None
        self._quarterly_financials = None
        self._quarterly_balance = None
        self._quarterly_cashflow = None
        self._history = None

    def get_info(self) -> dict:
        if self._info is None:
            try:
                self._info = self.yf_ticker.info or {}
            except Exception:
                self._info = {}
        return self._info

    def get_annual_financials(self) -> pd.DataFrame:
        if self._financials is None:
            try:
                self._financials = self.yf_ticker.financials
                if self._financials is None:
                    self._financials = pd.DataFrame()
            except Exception:
                self._financials = pd.DataFrame()
        return self._financials

    def get_annual_balance_sheet(self) -> pd.DataFrame:
        if self._balance_sheet is None:
            try:
                self._balance_sheet = self.yf_ticker.balance_sheet
                if self._balance_sheet is None:
                    self._balance_sheet = pd.DataFrame()
            except Exception:
                self._balance_sheet = pd.DataFrame()
        return self._balance_sheet

    def get_annual_cashflow(self) -> pd.DataFrame:
        if self._cashflow is None:
            try:
                self._cashflow = self.yf_ticker.cashflow
                if self._cashflow is None:
                    self._cashflow = pd.DataFrame()
            except Exception:
                self._cashflow = pd.DataFrame()
        return self._cashflow

    def get_quarterly_financials(self) -> pd.DataFrame:
        if self._quarterly_financials is None:
            try:
                self._quarterly_financials = self.yf_ticker.quarterly_financials
                if self._quarterly_financials is None:
                    self._quarterly_financials = pd.DataFrame()
            except Exception:
                self._quarterly_financials = pd.DataFrame()
        return self._quarterly_financials

    def get_quarterly_balance_sheet(self) -> pd.DataFrame:
        if self._quarterly_balance is None:
            try:
                self._quarterly_balance = self.yf_ticker.quarterly_balance_sheet
                if self._quarterly_balance is None:
                    self._quarterly_balance = pd.DataFrame()
            except Exception:
                self._quarterly_balance = pd.DataFrame()
        return self._quarterly_balance

    def get_quarterly_cashflow(self) -> pd.DataFrame:
        if self._quarterly_cashflow is None:
            try:
                self._quarterly_cashflow = self.yf_ticker.quarterly_cashflow
                if self._quarterly_cashflow is None:
                    self._quarterly_cashflow = pd.DataFrame()
            except Exception:
                self._quarterly_cashflow = pd.DataFrame()
        return self._quarterly_cashflow

    def get_price_history(self, period: str = "2y") -> pd.DataFrame:
        if self._history is None:
            try:
                self._history = self.yf_ticker.history(period=period)
                if self._history is None:
                    self._history = pd.DataFrame()
            except Exception:
                self._history = pd.DataFrame()
        return self._history

    def get_competitors(self) -> list[str]:
        """محاولة جلب قائمة المنافسين من نفس القطاع"""
        info = self.get_info()
        sector = info.get("sector", "")
        industry = info.get("industry", "")
        # قائمة منافسين شائعة حسب القطاع (fallback)
        competitors_map = {
            "Technology": ["MSFT", "GOOGL", "META"],
            "Consumer Cyclical": ["AMZN", "BABA", "JD"],
            "Financial Services": ["JPM", "BAC", "GS"],
            "Healthcare": ["JNJ", "PFE", "MRK"],
            "Energy": ["XOM", "CVX", "BP"],
            "Basic Materials": ["BHP", "RIO", "VALE"],
            "Industrials": ["CAT", "GE", "HON"],
            "Communication Services": ["GOOGL", "META", "DIS"],
            "Utilities": ["NEE", "DUK", "SO"],
            "Real Estate": ["AMT", "PLD", "CCI"],
            "Consumer Defensive": ["PG", "KO", "WMT"],
        }
        return competitors_map.get(sector, ["SPY", "QQQ", "DIA"])

    def safe_get(self, df: pd.DataFrame, row_key: str, col_index: int = 0):
        """جلب قيمة بأمان مع التعامل مع الأخطاء"""
        try:
            if df is None or df.empty:
                return None
            matching = [r for r in df.index if row_key.lower() in str(r).lower()]
            if not matching:
                return None
            if col_index >= len(df.columns):
                return None
            val = df.loc[matching[0], df.columns[col_index]]
            if pd.isna(val):
                return None
            return float(val)
        except Exception:
            return None

    def safe_get_exact(self, df: pd.DataFrame, row_key: str, col_index: int = 0):
        """جلب قيمة بمطابقة دقيقة"""
        try:
            if df is None or df.empty:
                return None
            if row_key not in df.index:
                return None
            if col_index >= len(df.columns):
                return None
            val = df.loc[row_key, df.columns[col_index]]
            if pd.isna(val):
                return None
            return float(val)
        except Exception:
            return None

    def fmt(self, value, unit: str = "M", decimals: int = 2) -> str:
        """تنسيق الأرقام الكبيرة"""
        if value is None:
            return "N/A"
        try:
            v = float(value)
            if unit == "B":
                return f"{v/1e9:,.{decimals}f}B"
            elif unit == "M":
                return f"{v/1e6:,.{decimals}f}M"
            elif unit == "pct":
                return f"{v*100:.{decimals}f}%"
            elif unit == "x":
                return f"{v:.{decimals}f}x"
            else:
                return f"{v:,.{decimals}f}"
        except Exception:
            return "N/A"

    def pct_change(self, new_val, old_val) -> Optional[float]:
        """حساب نسبة التغير"""
        try:
            if old_val is None or new_val is None or old_val == 0:
                return None
            return (float(new_val) - float(old_val)) / abs(float(old_val))
        except Exception:
            return None
