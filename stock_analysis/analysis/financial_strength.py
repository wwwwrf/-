"""
Module A: Financial Strength Analysis
Covers ROIC, profit margins, and debt levels.
"""

from __future__ import annotations
import logging
from typing import Optional

from data.fetcher import StockDataBundle, get_scalar, get_field

logger = logging.getLogger(__name__)


def _pct(value: Optional[float]) -> Optional[float]:
    """Convert a ratio to percentage, clamped to sane bounds."""
    if value is None:
        return None
    return round(value * 100, 2)


def analyse_financial_strength(bundle: StockDataBundle) -> dict:
    """
    Compute financial strength metrics and a sub-score (0–100).

    Returns a dict compatible with FinancialStrengthResult schema.
    """
    inc = bundle.income_statement
    bal = bundle.balance_sheet
    warnings: list[str] = []

    # ── Revenue (needed for margin denominators) ──────────────────────────────
    revenue = get_scalar(inc, "Total Revenue", "TotalRevenue", "Revenue")

    # ── Gross Profit Margin ───────────────────────────────────────────────────
    gross_profit = get_scalar(inc, "Gross Profit", "GrossProfit")
    gross_margin: Optional[float] = None
    if gross_profit is not None and revenue:
        gross_margin = _pct(gross_profit / revenue)

    # ── Operating Income Margin ───────────────────────────────────────────────
    operating_income = get_scalar(
        inc, "Operating Income", "OperatingIncome", "EBIT"
    )
    operating_margin: Optional[float] = None
    if operating_income is not None and revenue:
        operating_margin = _pct(operating_income / revenue)

    # ── Net Profit Margin ─────────────────────────────────────────────────────
    net_income = get_scalar(
        inc, "Net Income", "NetIncome", "Net Income Common Stockholders"
    )
    net_margin: Optional[float] = None
    if net_income is not None and revenue:
        net_margin = _pct(net_income / revenue)

    # ── ROIC ──────────────────────────────────────────────────────────────────
    # ROIC = Net Operating Profit After Tax / Invested Capital
    # NOPAT ≈ Operating Income × (1 – effective tax rate)
    roic: Optional[float] = None
    invested_capital = get_scalar(bal, "Invested Capital", "InvestedCapital")

    if invested_capital is None:
        # Fallback: IC = Total Equity + Long-Term Debt
        equity = get_scalar(
            bal,
            "Stockholders Equity",
            "Total Stockholder Equity",
            "TotalStockholderEquity",
            "Common Stock Equity",
        )
        ltd = get_scalar(bal, "Long Term Debt", "LongTermDebt") or 0.0
        if equity is not None:
            invested_capital = equity + ltd

    tax_provision = get_scalar(inc, "Tax Provision", "Income Tax Expense", "IncomeTaxExpense")
    pretax_income = get_scalar(inc, "Pretax Income", "PreTaxIncome", "Income Before Tax")

    effective_tax_rate: float = 0.21  # default US corporate rate
    if tax_provision is not None and pretax_income and pretax_income != 0:
        effective_tax_rate = max(0.0, min(tax_provision / pretax_income, 0.5))

    if operating_income is not None and invested_capital and invested_capital != 0:
        nopat = operating_income * (1 - effective_tax_rate)
        roic = round(nopat / invested_capital * 100, 2)

    # ── Debt Levels ───────────────────────────────────────────────────────────
    total_debt = get_scalar(bal, "Total Debt", "TotalDebt")
    if total_debt is None:
        ltd = get_scalar(bal, "Long Term Debt", "LongTermDebt") or 0.0
        std = get_scalar(bal, "Current Debt", "Short Term Debt", "CurrentDebt") or 0.0
        total_debt = ltd + std if (ltd or std) else None

    equity = get_scalar(
        bal,
        "Stockholders Equity",
        "Total Stockholder Equity",
        "TotalStockholderEquity",
        "Common Stock Equity",
    )

    debt_to_equity: Optional[float] = None
    if total_debt is not None and equity and equity != 0:
        debt_to_equity = round(total_debt / equity, 2)

    # ── Interest Coverage Ratio ───────────────────────────────────────────────
    interest_expense = get_scalar(inc, "Interest Expense", "InterestExpense")
    interest_coverage: Optional[float] = None
    if operating_income is not None and interest_expense and interest_expense != 0:
        # Interest expense is usually reported as negative; use absolute value
        interest_coverage = round(operating_income / abs(interest_expense), 2)

    # ── Scoring (0–100) ───────────────────────────────────────────────────────
    score = _score_financial_strength(
        roic=roic,
        net_margin=net_margin,
        operating_margin=operating_margin,
        gross_margin=gross_margin,
        debt_to_equity=debt_to_equity,
        interest_coverage=interest_coverage,
        warnings=warnings,
    )

    # ── Interpretation (Arabic) ───────────────────────────────────────────────
    interpretation = _interpret(
        roic, net_margin, operating_margin, debt_to_equity, interest_coverage
    )

    return {
        "ROIC": roic,
        "هامش_الربح_الصافي": net_margin,
        "هامش_الربح_التشغيلي": operating_margin,
        "هامش_الربح_الإجمالي": gross_margin,
        "نسبة_الدين_إلى_حقوق_الملكية": debt_to_equity,
        "نسبة_التغطية_الفائدة": interest_coverage,
        "تفسير": interpretation,
        "النقاط": score,
        "_warnings": warnings,
    }


def _score_financial_strength(
    roic: Optional[float],
    net_margin: Optional[float],
    operating_margin: Optional[float],
    gross_margin: Optional[float],
    debt_to_equity: Optional[float],
    interest_coverage: Optional[float],
    warnings: list[str],
) -> float:
    """Score financial strength on a 0–100 scale."""
    points = 0.0
    weight_total = 0.0

    # ROIC (weight 30)
    if roic is not None:
        weight_total += 30
        if roic >= 20:
            points += 30
        elif roic >= 15:
            points += 24
        elif roic >= 10:
            points += 18
        elif roic >= 5:
            points += 10
        else:
            points += 0
    else:
        warnings.append("ROIC غير متاح — تم تخفيض الوزن")

    # Net Margin (weight 25)
    if net_margin is not None:
        weight_total += 25
        if net_margin >= 20:
            points += 25
        elif net_margin >= 10:
            points += 18
        elif net_margin >= 5:
            points += 12
        elif net_margin >= 0:
            points += 5
        else:
            points += 0
    else:
        warnings.append("هامش الربح الصافي غير متاح")

    # Operating Margin (weight 15)
    if operating_margin is not None:
        weight_total += 15
        if operating_margin >= 20:
            points += 15
        elif operating_margin >= 10:
            points += 10
        elif operating_margin >= 0:
            points += 5
        else:
            points += 0

    # Debt/Equity (weight 20)
    if debt_to_equity is not None:
        weight_total += 20
        if debt_to_equity <= 0.3:
            points += 20
        elif debt_to_equity <= 0.75:
            points += 15
        elif debt_to_equity <= 1.5:
            points += 8
        elif debt_to_equity <= 3.0:
            points += 3
        else:
            points += 0
    else:
        warnings.append("نسبة الدين إلى حقوق الملكية غير متاحة")

    # Interest Coverage (weight 10)
    if interest_coverage is not None:
        weight_total += 10
        if interest_coverage >= 10:
            points += 10
        elif interest_coverage >= 5:
            points += 7
        elif interest_coverage >= 2:
            points += 4
        elif interest_coverage >= 1:
            points += 1
        else:
            points += 0

    if weight_total == 0:
        return 50.0  # neutral when no data

    return round((points / weight_total) * 100, 1)


def _interpret(
    roic: Optional[float],
    net_margin: Optional[float],
    operating_margin: Optional[float],
    debt_to_equity: Optional[float],
    interest_coverage: Optional[float],
) -> str:
    lines: list[str] = []

    if roic is not None:
        if roic >= 15:
            lines.append(f"ROIC ممتاز ({roic:.1f}%) يُشير إلى كفاءة عالية في توليد العوائد على رأس المال المستثمر.")
        elif roic >= 8:
            lines.append(f"ROIC مقبول ({roic:.1f}%) ضمن المتوسط الصناعي.")
        else:
            lines.append(f"ROIC ضعيف ({roic:.1f}%) يُشير إلى ضعف في كفاءة استخدام رأس المال.")

    if net_margin is not None:
        if net_margin >= 15:
            lines.append(f"هامش الربح الصافي قوي ({net_margin:.1f}%) يعكس ربحية ممتازة.")
        elif net_margin >= 5:
            lines.append(f"هامش الربح الصافي معتدل ({net_margin:.1f}%).")
        elif net_margin >= 0:
            lines.append(f"هامش الربح الصافي منخفض ({net_margin:.1f}%) يستدعي المراقبة.")
        else:
            lines.append(f"الشركة تعمل بخسائر (هامش صافٍ: {net_margin:.1f}%).")

    if debt_to_equity is not None:
        if debt_to_equity <= 0.5:
            lines.append(f"الهيكل المالي محافظ ومنخفض المخاطر (D/E: {debt_to_equity:.2f}).")
        elif debt_to_equity <= 1.5:
            lines.append(f"مستوى الدين معتدل (D/E: {debt_to_equity:.2f}).")
        else:
            lines.append(f"مستوى دين مرتفع (D/E: {debt_to_equity:.2f}) يُشكّل مخاطرة على الشركة.")

    if interest_coverage is not None:
        if interest_coverage >= 5:
            lines.append(f"تغطية الفوائد جيدة ({interest_coverage:.1f}x).")
        elif interest_coverage >= 2:
            lines.append(f"تغطية الفوائد مقبولة ({interest_coverage:.1f}x).")
        else:
            lines.append(f"تغطية الفوائد ضعيفة ({interest_coverage:.1f}x) — خطر عجز عن السداد.")

    return " ".join(lines) if lines else "لا توجد بيانات كافية لتفسير القوة المالية."
