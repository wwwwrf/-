"""Data validation layer — checks for missing or incomplete data."""

from __future__ import annotations
import logging
from dataclasses import dataclass, field
from typing import Optional

from .fetcher import StockDataBundle, get_field

logger = logging.getLogger(__name__)


# Critical fields grouped by statement
_INCOME_CRITICAL = [
    ("Total Revenue", "TotalRevenue", "Revenue"),
    ("Net Income", "NetIncome", "Net Income Common Stockholders"),
    ("Operating Income", "OperatingIncome", "EBIT"),
    ("Gross Profit", "GrossProfit"),
    ("Interest Expense", "InterestExpense"),
    ("EBITDA",),
]

_BALANCE_CRITICAL = [
    ("Total Assets", "TotalAssets"),
    ("Total Liabilities Net Minority Interest", "Total Liabilities", "TotalLiab"),
    ("Stockholders Equity", "Total Stockholder Equity", "TotalStockholderEquity",
     "Common Stock Equity"),
    ("Long Term Debt", "LongTermDebt"),
    ("Current Assets", "Total Current Assets", "TotalCurrentAssets"),
    ("Current Liabilities", "Total Current Liabilities", "TotalCurrentLiabilities"),
    ("Total Debt",),
    ("Invested Capital",),
]

_CASHFLOW_CRITICAL = [
    ("Operating Cash Flow", "Total Cash From Operating Activities",
     "Cash Flow From Continuing Operating Activities"),
    ("Capital Expenditure", "Capital Expenditures",
     "Purchase Of Property Plant And Equipment"),
    ("Net Income", "NetIncome"),
    ("Changes In Working Capital", "Change In Working Capital"),
]

_MARKET_FIELDS = [
    "market_cap",
    "current_price",
    "trailing_pe",
    "enterprise_value",
]

# Human-readable Arabic labels for missing-field warnings
_FIELD_LABELS: dict[str, str] = {
    "Total Revenue": "إجمالي الإيرادات",
    "Net Income": "صافي الدخل",
    "Operating Income": "الدخل التشغيلي",
    "Gross Profit": "الربح الإجمالي",
    "Interest Expense": "مصاريف الفائدة",
    "EBITDA": "EBITDA",
    "Total Assets": "إجمالي الأصول",
    "Total Liabilities Net Minority Interest": "إجمالي الخصوم",
    "Stockholders Equity": "حقوق المساهمين",
    "Long Term Debt": "الديون طويلة الأجل",
    "Current Assets": "الأصول المتداولة",
    "Current Liabilities": "الخصوم المتداولة",
    "Total Debt": "إجمالي الديون",
    "Invested Capital": "رأس المال المستثمر",
    "Operating Cash Flow": "التدفق النقدي التشغيلي",
    "Capital Expenditure": "النفقات الرأسمالية",
    "Changes In Working Capital": "تغيرات رأس المال العامل",
    "market_cap": "القيمة السوقية",
    "current_price": "السعر الحالي",
    "trailing_pe": "P/E",
    "enterprise_value": "قيمة المنشأة (EV)",
}


@dataclass
class ValidationResult:
    is_valid: bool
    warnings: list[str] = field(default_factory=list)
    missing_fields: list[str] = field(default_factory=list)
    has_income_data: bool = False
    has_balance_data: bool = False
    has_cashflow_data: bool = False
    has_market_data: bool = False
    data_quality_score: float = 0.0  # 0–1


def validate_stock_data(bundle: StockDataBundle) -> ValidationResult:
    """
    Validate the completeness of a StockDataBundle.

    Returns a ValidationResult describing what is missing and whether
    analysis can still proceed.
    """
    warnings: list[str] = []
    missing_fields: list[str] = []

    # ── Statement-level checks ────────────────────────────────────────────────
    has_income = not bundle.income_statement.empty
    has_balance = not bundle.balance_sheet.empty
    has_cashflow = not bundle.cash_flow.empty

    if not has_income:
        warnings.append("البيانات ناقصة: قائمة الدخل غير متوفرة")
        missing_fields.append("قائمة الدخل")
    if not has_balance:
        warnings.append("البيانات ناقصة: الميزانية العمومية غير متوفرة")
        missing_fields.append("الميزانية العمومية")
    if not has_cashflow:
        warnings.append("البيانات ناقصة: قائمة التدفقات النقدية غير متوفرة")
        missing_fields.append("قائمة التدفقات النقدية")

    # ── Field-level checks ────────────────────────────────────────────────────
    total_critical = 0
    found_critical = 0

    def _check_fields(df, groups, label_prefix):
        nonlocal total_critical, found_critical
        for group in groups:
            total_critical += 1
            primary = group[0]
            series = get_field(df, *group)
            if series is None or series.dropna().empty:
                ar_label = _FIELD_LABELS.get(primary, primary)
                missing_fields.append(ar_label)
                warnings.append(
                    f"البيانات ناقصة: {ar_label} غير متوفر في {label_prefix}"
                )
            else:
                found_critical += 1

    if has_income:
        _check_fields(bundle.income_statement, _INCOME_CRITICAL, "قائمة الدخل")
    if has_balance:
        _check_fields(bundle.balance_sheet, _BALANCE_CRITICAL, "الميزانية العمومية")
    if has_cashflow:
        _check_fields(bundle.cash_flow, _CASHFLOW_CRITICAL, "التدفقات النقدية")

    # ── Market data checks ────────────────────────────────────────────────────
    has_market_data = False
    for mf in _MARKET_FIELDS:
        val = getattr(bundle, mf, None)
        if val is not None:
            has_market_data = True
        else:
            ar_label = _FIELD_LABELS.get(mf, mf)
            missing_fields.append(ar_label)
            warnings.append(f"البيانات ناقصة: {ar_label} غير متوفر")

    # ── Data quality score ────────────────────────────────────────────────────
    statement_score = (has_income + has_balance + has_cashflow) / 3
    field_score = (found_critical / total_critical) if total_critical > 0 else 0.0
    data_quality_score = round((statement_score * 0.4 + field_score * 0.6), 3)

    if data_quality_score < 0.3:
        warnings.insert(
            0,
            "تحذير خطير: جودة البيانات منخفضة جداً — نتائج التحليل قد تكون غير دقيقة"
        )

    is_valid = has_income or has_balance or has_cashflow

    if not is_valid:
        warnings.insert(0, "خطأ فادح: لا توجد بيانات مالية متاحة لهذا السهم")

    logger.info(
        "التحقق من صحة بيانات %s — جودة البيانات: %.1f%%",
        bundle.ticker,
        data_quality_score * 100,
    )

    return ValidationResult(
        is_valid=is_valid,
        warnings=warnings,
        missing_fields=missing_fields,
        has_income_data=has_income,
        has_balance_data=has_balance,
        has_cashflow_data=has_cashflow,
        has_market_data=has_market_data,
        data_quality_score=data_quality_score,
    )
