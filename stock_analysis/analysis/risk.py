"""
Module E: Risk Analysis
Covers debt risk, margin pressure, and accounting red flags.
"""

from __future__ import annotations
import logging
from typing import Optional

import numpy as np

from data.fetcher import StockDataBundle, get_scalar, get_field

logger = logging.getLogger(__name__)


def analyse_risk(bundle: StockDataBundle) -> dict:
    """
    Identify key risks and return a sub-score (0–100, higher = lower risk).
    """
    inc = bundle.income_statement
    bal = bundle.balance_sheet
    cf = bundle.cash_flow
    warnings: list[str] = []
    red_flags: list[str] = []

    # ── 1. Debt Risk ──────────────────────────────────────────────────────────
    debt_risk_label, debt_flags = _assess_debt_risk(inc, bal, cf, warnings)
    red_flags.extend(debt_flags)

    # ── 2. Margin Pressure ────────────────────────────────────────────────────
    margin_pressure_label, margin_flags = _assess_margin_pressure(inc, warnings)
    red_flags.extend(margin_flags)

    # ── 3. Accounting Red Flags ───────────────────────────────────────────────
    accounting_flags = _assess_accounting_flags(inc, bal, cf, warnings)
    red_flags.extend(accounting_flags)

    # ── Score ─────────────────────────────────────────────────────────────────
    score = _score_risk(
        debt_risk_label, margin_pressure_label, len(red_flags)
    )

    interpretation = _interpret(debt_risk_label, margin_pressure_label, red_flags)

    return {
        "مخاطر_الديون": debt_risk_label,
        "ضغط_الهامش": margin_pressure_label,
        "علامات_محاسبية_حمراء": red_flags,
        "تفسير": interpretation,
        "النقاط": score,
        "_warnings": warnings,
    }


def _assess_debt_risk(inc, bal, cf, warnings: list[str]) -> tuple[str, list[str]]:
    flags: list[str] = []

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

    ebitda = get_scalar(inc, "EBITDA", "Ebitda")
    if ebitda is None:
        op_income = get_scalar(inc, "Operating Income", "OperatingIncome", "EBIT")
        da = get_scalar(
            inc,
            "Reconciled Depreciation",
            "Depreciation And Amortization",
            "Depreciation",
        )
        if op_income is not None:
            ebitda = op_income + abs(da) if da else op_income

    cfo = get_scalar(
        cf,
        "Operating Cash Flow",
        "Total Cash From Operating Activities",
        "Cash Flow From Continuing Operating Activities",
    )

    # Debt/Equity
    de_ratio: Optional[float] = None
    if total_debt is not None and equity and equity != 0:
        de_ratio = total_debt / equity

    # Debt/EBITDA
    debt_ebitda: Optional[float] = None
    if total_debt is not None and ebitda and ebitda > 0:
        debt_ebitda = total_debt / ebitda

    # Debt/CFO
    debt_cfo: Optional[float] = None
    if total_debt is not None and cfo and cfo > 0:
        debt_cfo = total_debt / cfo

    # Classify
    risk_level = "منخفض"
    if de_ratio is not None:
        if de_ratio > 3:
            risk_level = "مرتفع جداً"
            flags.append(f"نسبة الدين إلى حقوق الملكية مرتفعة جداً ({de_ratio:.1f}x)")
        elif de_ratio > 1.5:
            if risk_level not in ("مرتفع جداً",):
                risk_level = "مرتفع"
            flags.append(f"نسبة الدين إلى حقوق الملكية مرتفعة ({de_ratio:.1f}x)")
        elif de_ratio > 0.8:
            if risk_level == "منخفض":
                risk_level = "متوسط"

    if debt_ebitda is not None and debt_ebitda > 4:
        if risk_level == "منخفض":
            risk_level = "متوسط"
        if debt_ebitda > 6:
            risk_level = "مرتفع جداً"
        flags.append(f"Debt/EBITDA مرتفع ({debt_ebitda:.1f}x) — عبء دين ثقيل")

    if debt_cfo is not None and debt_cfo > 5:
        flags.append(
            f"يحتاج إلى {debt_cfo:.1f} سنة من التدفق النقدي التشغيلي لسداد الديون"
        )

    if total_debt is None:
        warnings.append("بيانات إجمالي الديون غير متوفرة — تعذّر تقييم مخاطر الديون بدقة")
        risk_level = "غير محدد"

    return risk_level, flags


def _assess_margin_pressure(inc, warnings: list[str]) -> tuple[str, list[str]]:
    flags: list[str] = []

    rev_series = get_field(inc, "Total Revenue", "TotalRevenue", "Revenue")
    gp_series = get_field(inc, "Gross Profit", "GrossProfit")
    op_series = get_field(inc, "Operating Income", "OperatingIncome", "EBIT")

    def _margin_trend(numerator_series, denominator_series) -> Optional[str]:
        """Detect if margin is improving, stable, or declining."""
        if numerator_series is None or denominator_series is None:
            return None
        try:
            num = numerator_series.sort_index().dropna()
            den = denominator_series.sort_index().dropna()
            common_idx = num.index.intersection(den.index)
            if len(common_idx) < 2:
                return None
            margins = [
                float(num[i]) / float(den[i])
                for i in common_idx
                if float(den[i]) != 0
            ]
            if len(margins) < 2:
                return None
            recent = margins[-1]
            older = margins[0]
            change = recent - older
            if change > 0.02:
                return "تحسن"
            elif change < -0.05:
                return "تراجع حاد"
            elif change < -0.02:
                return "تراجع طفيف"
            else:
                return "مستقر"
        except Exception:
            return None

    gross_trend = _margin_trend(gp_series, rev_series)
    op_trend = _margin_trend(op_series, rev_series)

    pressure_level = "منخفض"

    if gross_trend in ("تراجع حاد",):
        pressure_level = "مرتفع"
        flags.append("تراجع حاد في هامش الربح الإجمالي — ضغط تكاليف مستمر")
    elif gross_trend in ("تراجع طفيف",):
        if pressure_level == "منخفض":
            pressure_level = "متوسط"
        flags.append("تراجع تدريجي في هامش الربح الإجمالي")

    if op_trend in ("تراجع حاد",):
        pressure_level = "مرتفع"
        flags.append("تراجع حاد في الهامش التشغيلي — كفاءة تشغيلية متراجعة")
    elif op_trend in ("تراجع طفيف",):
        if pressure_level == "منخفض":
            pressure_level = "متوسط"

    if gross_trend is None and op_trend is None:
        warnings.append("بيانات الهوامش غير كافية لتحديد ضغط الهوامش")
        pressure_level = "غير محدد"

    return pressure_level, flags


def _assess_accounting_flags(inc, bal, cf, warnings: list[str]) -> list[str]:
    flags: list[str] = []

    # Flag 1: Revenue growing but cash flow declining
    rev_curr = get_scalar(inc, "Total Revenue", "TotalRevenue", "Revenue", year_idx=0)
    rev_prev = get_scalar(inc, "Total Revenue", "TotalRevenue", "Revenue", year_idx=1)
    cfo_curr = get_scalar(
        cf,
        "Operating Cash Flow",
        "Total Cash From Operating Activities",
        "Cash Flow From Continuing Operating Activities",
        year_idx=0,
    )
    cfo_prev = get_scalar(
        cf,
        "Operating Cash Flow",
        "Total Cash From Operating Activities",
        "Cash Flow From Continuing Operating Activities",
        year_idx=1,
    )

    if all(v is not None for v in [rev_curr, rev_prev, cfo_curr, cfo_prev]):
        rev_growth = (rev_curr - rev_prev) / abs(rev_prev) if rev_prev != 0 else 0
        cfo_growth = (cfo_curr - cfo_prev) / abs(cfo_prev) if cfo_prev != 0 else 0
        if rev_growth > 0.05 and cfo_growth < -0.1:
            flags.append(
                "الإيرادات ترتفع بينما يتراجع التدفق النقدي التشغيلي — "
                "يُشير إلى مشكلة في التحصيل أو جودة الأرباح"
            )

    # Flag 2: Goodwill impairment risk
    goodwill = get_scalar(bal, "Goodwill", "goodwill")
    total_assets = get_scalar(bal, "Total Assets", "TotalAssets")
    if goodwill is not None and total_assets and total_assets > 0:
        goodwill_pct = goodwill / total_assets
        if goodwill_pct > 0.35:
            flags.append(
                f"الشهرة التجارية (Goodwill) تُشكّل {goodwill_pct:.0%} من إجمالي الأصول — "
                "خطر انخفاض قيمة الأصول"
            )

    # Flag 3: Negative operating cash flow with positive net income
    ni = get_scalar(inc, "Net Income", "NetIncome", "Net Income Common Stockholders")
    cfo_latest = get_scalar(
        cf,
        "Operating Cash Flow",
        "Total Cash From Operating Activities",
        "Cash Flow From Continuing Operating Activities",
    )
    if ni is not None and cfo_latest is not None:
        if ni > 0 and cfo_latest < 0:
            flags.append(
                "الشركة تُظهر أرباحاً محاسبية إيجابية مع تدفق نقدي تشغيلي سالب — "
                "علامة تحذير محاسبية مهمة"
            )

    # Flag 4: Rapid increase in receivables relative to revenue
    rec_curr = get_scalar(
        bal, "Receivables", "Net Receivables", "Accounts Receivable", year_idx=0
    )
    rec_prev = get_scalar(
        bal, "Receivables", "Net Receivables", "Accounts Receivable", year_idx=1
    )
    if all(v is not None for v in [rec_curr, rec_prev, rev_curr, rev_prev]):
        if rev_curr and rev_prev:
            rec_to_rev_curr = rec_curr / rev_curr
            rec_to_rev_prev = rec_prev / rev_prev
            if rec_to_rev_curr - rec_to_rev_prev > 0.05:
                flags.append(
                    "ارتفاع ملحوظ في نسبة الذمم المدينة إلى الإيرادات — "
                    "قد يُشير إلى صعوبة في التحصيل"
                )

    return flags


def _score_risk(
    debt_risk: str,
    margin_pressure: str,
    red_flag_count: int,
) -> float:
    """Score risk from 0 (very risky) to 100 (very low risk)."""
    points = 100.0

    # Debt risk penalty
    debt_penalties = {
        "منخفض": 0,
        "متوسط": 15,
        "مرتفع": 30,
        "مرتفع جداً": 45,
        "غير محدد": 10,
    }
    points -= debt_penalties.get(debt_risk, 10)

    # Margin pressure penalty
    margin_penalties = {
        "منخفض": 0,
        "متوسط": 10,
        "مرتفع": 20,
        "غير محدد": 5,
    }
    points -= margin_penalties.get(margin_pressure, 5)

    # Red flags penalty (10 pts each, capped at 40)
    points -= min(red_flag_count * 10, 40)

    return max(0.0, round(points, 1))


def _interpret(
    debt_risk: str,
    margin_pressure: str,
    red_flags: list[str],
) -> str:
    lines: list[str] = [
        f"مخاطر الديون: {debt_risk}.",
        f"ضغط الهوامش: {margin_pressure}.",
    ]
    if red_flags:
        lines.append(
            f"تم رصد {len(red_flags)} علامة تحذيرية محاسبية تستدعي الانتباه."
        )
    else:
        lines.append("لم يتم رصد علامات تحذيرية محاسبية مهمة.")
    return " ".join(lines)
