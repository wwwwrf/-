"""
Module B: Growth Analysis
Covers revenue growth and earnings growth (CAGR + consistency).
"""

from __future__ import annotations
import logging
from typing import Optional

import numpy as np

from data.fetcher import StockDataBundle, get_field

logger = logging.getLogger(__name__)


def _cagr(start: float, end: float, years: int) -> Optional[float]:
    """Compound Annual Growth Rate, returns percentage."""
    if start <= 0 or end <= 0 or years <= 0:
        return None
    try:
        rate = (end / start) ** (1 / years) - 1
        return round(rate * 100, 2)
    except (ZeroDivisionError, ValueError):
        return None


def _yoy_series(values: list[float]) -> list[float]:
    """Compute year-over-year growth rates from a list (oldest → newest)."""
    rates = []
    for i in range(1, len(values)):
        prev = values[i - 1]
        curr = values[i]
        if prev and prev != 0:
            rates.append((curr - prev) / abs(prev) * 100)
    return rates


def analyse_growth(bundle: StockDataBundle) -> dict:
    """
    Compute growth metrics and a sub-score (0–100).
    """
    inc = bundle.income_statement
    warnings: list[str] = []

    # ── Revenue ───────────────────────────────────────────────────────────────
    rev_series = get_field(inc, "Total Revenue", "TotalRevenue", "Revenue")
    revenue_cagr: Optional[float] = None
    rev_consistency: Optional[str] = None
    revenue_values: list[float] = []

    if rev_series is not None:
        # Sort ascending (oldest first)
        rev_series = rev_series.sort_index()
        revenue_values = [
            float(v) for v in rev_series.values if v is not None and not np.isnan(v)
        ]
        if len(revenue_values) >= 2:
            revenue_cagr = _cagr(
                revenue_values[0], revenue_values[-1], len(revenue_values) - 1
            )
            yoy = _yoy_series(revenue_values)
            positive_years = sum(1 for r in yoy if r > 0)
            total_years = len(yoy)
            pct_positive = positive_years / total_years if total_years else 0
            if pct_positive >= 0.8:
                rev_consistency = "ثابت ومتسق"
            elif pct_positive >= 0.6:
                rev_consistency = "متوسط الاتساق"
            else:
                rev_consistency = "متذبذب"
        else:
            warnings.append("بيانات الإيرادات غير كافية لحساب نمو CAGR")
    else:
        warnings.append("بيانات الإيرادات غير متوفرة")

    # ── Net Income ────────────────────────────────────────────────────────────
    ni_series = get_field(
        inc, "Net Income", "NetIncome", "Net Income Common Stockholders"
    )
    earnings_cagr: Optional[float] = None
    ni_values: list[float] = []

    if ni_series is not None:
        ni_series = ni_series.sort_index()
        ni_values = [
            float(v) for v in ni_series.values if v is not None and not np.isnan(v)
        ]
        if len(ni_values) >= 2:
            # Use absolute values for CAGR only if sign is consistent
            if ni_values[0] > 0 and ni_values[-1] > 0:
                earnings_cagr = _cagr(ni_values[0], ni_values[-1], len(ni_values) - 1)
            else:
                # Compute simple total growth
                if ni_values[0] != 0:
                    total_growth = (ni_values[-1] - ni_values[0]) / abs(ni_values[0]) * 100
                    earnings_cagr = round(total_growth / max(len(ni_values) - 1, 1), 2)
        else:
            warnings.append("بيانات صافي الدخل غير كافية لحساب نمو الأرباح")
    else:
        warnings.append("بيانات صافي الدخل غير متوفرة لتحليل النمو")

    # ── Consistency descriptor ────────────────────────────────────────────────
    consistency_label: Optional[str] = rev_consistency

    # ── Score ─────────────────────────────────────────────────────────────────
    score = _score_growth(revenue_cagr, earnings_cagr, rev_consistency, warnings)

    interpretation = _interpret(revenue_cagr, earnings_cagr, rev_consistency)

    return {
        "نمو_الإيرادات_السنوي": revenue_cagr,
        "نمو_صافي_الدخل_السنوي": earnings_cagr,
        "اتساق_النمو": consistency_label,
        "تفسير": interpretation,
        "النقاط": score,
        "_warnings": warnings,
    }


def _score_growth(
    revenue_cagr: Optional[float],
    earnings_cagr: Optional[float],
    consistency: Optional[str],
    warnings: list[str],
) -> float:
    points = 0.0
    weight_total = 0.0

    # Revenue CAGR (weight 40)
    if revenue_cagr is not None:
        weight_total += 40
        if revenue_cagr >= 20:
            points += 40
        elif revenue_cagr >= 15:
            points += 33
        elif revenue_cagr >= 10:
            points += 25
        elif revenue_cagr >= 5:
            points += 15
        elif revenue_cagr >= 0:
            points += 5
        else:
            points += 0

    # Earnings CAGR (weight 40)
    if earnings_cagr is not None:
        weight_total += 40
        if earnings_cagr >= 20:
            points += 40
        elif earnings_cagr >= 15:
            points += 32
        elif earnings_cagr >= 10:
            points += 24
        elif earnings_cagr >= 5:
            points += 14
        elif earnings_cagr >= 0:
            points += 5
        else:
            points += 0

    # Consistency (weight 20)
    if consistency is not None:
        weight_total += 20
        if consistency == "ثابت ومتسق":
            points += 20
        elif consistency == "متوسط الاتساق":
            points += 12
        else:
            points += 4

    if weight_total == 0:
        return 50.0

    return round((points / weight_total) * 100, 1)


def _interpret(
    revenue_cagr: Optional[float],
    earnings_cagr: Optional[float],
    consistency: Optional[str],
) -> str:
    lines: list[str] = []

    if revenue_cagr is not None:
        if revenue_cagr >= 15:
            lines.append(
                f"نمو الإيرادات قوي جداً بمعدل سنوي مركب {revenue_cagr:.1f}%، "
                "يعكس توسعاً تجارياً ممتازاً."
            )
        elif revenue_cagr >= 8:
            lines.append(
                f"نمو الإيرادات معتدل ({revenue_cagr:.1f}% سنوياً)، "
                "يتوافق مع متوسطات السوق."
            )
        elif revenue_cagr >= 0:
            lines.append(
                f"نمو الإيرادات بطيء ({revenue_cagr:.1f}% سنوياً) يستدعي المتابعة."
            )
        else:
            lines.append(
                f"تراجع في الإيرادات بمعدل {abs(revenue_cagr):.1f}% سنوياً — "
                "إشارة تحذيرية."
            )

    if earnings_cagr is not None:
        if earnings_cagr >= 15:
            lines.append(
                f"نمو الأرباح ممتاز ({earnings_cagr:.1f}% سنوياً) يُشير "
                "إلى قدرة عالية على توليد الدخل."
            )
        elif earnings_cagr >= 8:
            lines.append(f"نمو الأرباح جيد ({earnings_cagr:.1f}% سنوياً).")
        elif earnings_cagr >= 0:
            lines.append(f"نمو الأرباح محدود ({earnings_cagr:.1f}% سنوياً).")
        else:
            lines.append(
                f"تراجع في الأرباح ({earnings_cagr:.1f}% سنوياً) — "
                "مخاوف جدية على الربحية."
            )

    if consistency:
        lines.append(f"اتساق النمو: {consistency}.")

    return " ".join(lines) if lines else "لا توجد بيانات كافية لتحليل النمو."
