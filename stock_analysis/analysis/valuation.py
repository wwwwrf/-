"""
Module D: Valuation Analysis
Covers P/E ratio and EV/EBITDA.
"""

from __future__ import annotations
import logging
from typing import Optional

from data.fetcher import StockDataBundle, get_scalar

logger = logging.getLogger(__name__)

# Sector-level benchmark medians for context
_PE_BENCHMARK = 20.0
_EV_EBITDA_BENCHMARK = 12.0


def analyse_valuation(bundle: StockDataBundle) -> dict:
    """
    Compute valuation metrics and a sub-score (0–100).
    """
    inc = bundle.income_statement
    warnings: list[str] = []

    # ── P/E Ratio ─────────────────────────────────────────────────────────────
    pe: Optional[float] = bundle.trailing_pe
    if pe is None:
        # Try to compute from current price and EPS
        eps = bundle.info.get("trailingEps") or bundle.info.get("epsTrailingTwelveMonths")
        price = bundle.current_price
        if eps and price and float(eps) > 0:
            pe = round(float(price) / float(eps), 2)

    if pe is None:
        warnings.append("P/E غير متوفر من السوق — سيتم الاعتماد على البيانات المحاسبية")
        # Compute from market cap and net income
        if bundle.market_cap and bundle.market_cap > 0:
            net_income = get_scalar(
                inc, "Net Income", "NetIncome", "Net Income Common Stockholders"
            )
            if net_income and net_income > 0:
                pe = round(bundle.market_cap / net_income, 2)

    if pe is not None and (pe <= 0 or pe > 500):
        warnings.append(
            f"P/E غير طبيعي ({pe:.1f}) — قد يكون الدخل سالباً أو ضعيفاً جداً"
        )
        if pe <= 0 or pe > 500:
            pe = None  # treat as unavailable for scoring

    # ── EV/EBITDA ─────────────────────────────────────────────────────────────
    ev_ebitda: Optional[float] = None
    ev = bundle.enterprise_value

    # Try EBITDA from info dict first
    ebitda_raw = bundle.info.get("ebitda")
    ebitda: Optional[float] = None
    if ebitda_raw is not None:
        try:
            ebitda = float(ebitda_raw)
            if ebitda <= 0:
                ebitda = None
        except (TypeError, ValueError):
            ebitda = None

    # Fallback: compute EBITDA from statements
    if ebitda is None:
        ebitda = get_scalar(inc, "EBITDA", "Ebitda")

    if ebitda is None:
        # EBITDA ≈ Operating Income + D&A
        op_income = get_scalar(inc, "Operating Income", "OperatingIncome", "EBIT")
        da = get_scalar(
            inc,
            "Reconciled Depreciation",
            "Depreciation And Amortization",
            "Depreciation",
            "DepreciationAndAmortization",
        )
        if op_income is not None and da is not None:
            ebitda = op_income + abs(da)  # D&A may be reported as negative
        elif op_income is not None:
            warnings.append("D&A غير متوفر — EBITDA مقدّر من الدخل التشغيلي فقط")
            ebitda = op_income  # conservative proxy

    if ev and ebitda and ebitda > 0:
        ev_ebitda = round(ev / ebitda, 2)
        if ev_ebitda > 100:
            warnings.append(f"EV/EBITDA مرتفع جداً ({ev_ebitda:.1f}x) — يحتاج تدقيقاً")
    else:
        if ev is None:
            warnings.append("قيمة المنشأة (EV) غير متوفرة — تعذّر احتساب EV/EBITDA")
        elif ebitda is None or ebitda <= 0:
            warnings.append("EBITDA غير متوفر أو سالب — تعذّر احتساب EV/EBITDA")

    # ── Score ─────────────────────────────────────────────────────────────────
    score = _score_valuation(pe, ev_ebitda, warnings)
    interpretation = _interpret(pe, ev_ebitda)

    return {
        "PE": pe,
        "EV_EBITDA": ev_ebitda,
        "تفسير": interpretation,
        "النقاط": score,
        "_warnings": warnings,
    }


def _score_valuation(
    pe: Optional[float],
    ev_ebitda: Optional[float],
    warnings: list[str],
) -> float:
    """
    Score valuation (0–100).
    Lower multiples = higher score (cheaper = better for investors).
    """
    points = 0.0
    weight_total = 0.0

    # P/E (weight 55)
    if pe is not None and pe > 0:
        weight_total += 55
        if pe <= 10:
            points += 55   # very cheap
        elif pe <= 15:
            points += 46
        elif pe <= 20:
            points += 36
        elif pe <= 30:
            points += 24
        elif pe <= 50:
            points += 12
        else:
            points += 3   # very expensive

    # EV/EBITDA (weight 45)
    if ev_ebitda is not None and ev_ebitda > 0:
        weight_total += 45
        if ev_ebitda <= 6:
            points += 45
        elif ev_ebitda <= 10:
            points += 37
        elif ev_ebitda <= 15:
            points += 27
        elif ev_ebitda <= 20:
            points += 16
        elif ev_ebitda <= 30:
            points += 8
        else:
            points += 2

    if weight_total == 0:
        warnings.append("لا توجد مضاعفات تقييم متاحة — تم تعيين نقاط التقييم كمحايدة")
        return 50.0

    return round((points / weight_total) * 100, 1)


def _interpret(pe: Optional[float], ev_ebitda: Optional[float]) -> str:
    lines: list[str] = []

    if pe is not None:
        if pe <= 12:
            lines.append(
                f"P/E منخفض جداً ({pe:.1f}x) — يُشير إلى تقييم جذاب محتمل أو "
                "انخفاض توقعات النمو."
            )
        elif pe <= 20:
            lines.append(
                f"P/E معقول ({pe:.1f}x) يتوافق مع متوسطات السوق التاريخية."
            )
        elif pe <= 35:
            lines.append(
                f"P/E مرتفع ({pe:.1f}x) — يعكس توقعات نمو مرتفعة أو تسعير "
                "متطرف."
            )
        else:
            lines.append(
                f"P/E مفرط الارتفاع ({pe:.1f}x) — السهم يبدو مبالغاً في تقييمه."
            )

    if ev_ebitda is not None:
        if ev_ebitda <= 8:
            lines.append(
                f"EV/EBITDA منخفض ({ev_ebitda:.1f}x) — تقييم جذاب نسبياً."
            )
        elif ev_ebitda <= 15:
            lines.append(
                f"EV/EBITDA ضمن النطاق المعقول ({ev_ebitda:.1f}x)."
            )
        else:
            lines.append(
                f"EV/EBITDA مرتفع ({ev_ebitda:.1f}x) — السهم يحمل علاوة سعرية."
            )

    return " ".join(lines) if lines else "لا توجد بيانات كافية لتحليل التقييم."
