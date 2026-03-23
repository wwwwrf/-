"""
Decision Engine
Translates a numeric score into an Arabic investment decision.

Score > 80  → شراء
Score 60–80 → مراقبة
Score < 60  → تجنب
"""

from __future__ import annotations
import logging

from config import settings

logger = logging.getLogger(__name__)

DECISION_BUY = "شراء"
DECISION_WATCH = "مراقبة"
DECISION_AVOID = "تجنب"


def make_decision(score: float) -> str:
    """Return the Arabic investment decision for a given score."""
    if score > settings.threshold_buy:
        decision = DECISION_BUY
    elif score >= settings.threshold_watch:
        decision = DECISION_WATCH
    else:
        decision = DECISION_AVOID

    logger.info("القرار الاستثماري: %s (النتيجة: %.1f)", decision, score)
    return decision


def build_executive_summary(
    company_name: str,
    sector: str | None,
    market: str | None,
    score: float,
    decision: str,
    earnings_quality: dict,
    growth: dict,
    financial_strength: dict,
    valuation: dict,
    risk: dict,
) -> str:
    """Generate a concise Arabic executive summary paragraph."""
    lines: list[str] = []

    # Opening sentence
    lines.append(
        f"بناءً على التحليل المالي الشامل لشركة {company_name}، "
        f"حصلت على نتيجة {score:.1f} من 100، والقرار الاستثماري الموصى به هو: {decision}."
    )

    # Financial strength highlight
    fs_score = financial_strength.get("النقاط", 50)
    roic = financial_strength.get("ROIC")
    if roic is not None:
        lines.append(
            f"تُظهر الشركة {'قوة مالية ممتازة' if fs_score >= 70 else 'أداءً مالياً متوسطاً' if fs_score >= 45 else 'ضعفاً مالياً'}"
            f" بعائد على رأس المال المستثمر (ROIC) يبلغ {roic:.1f}%."
        )

    # Growth highlight
    rev_cagr = growth.get("نمو_الإيرادات_السنوي")
    if rev_cagr is not None:
        lines.append(
            f"نمت الإيرادات بمعدل {rev_cagr:.1f}% سنوياً، "
            f"مع اتساق {growth.get('اتساق_النمو', 'غير محدد')}."
        )

    # Earnings quality highlight
    cfo_ni = earnings_quality.get("نسبة_التدفق_النقدي_إلى_صافي_الدخل")
    eq_score = earnings_quality.get("النقاط", 50)
    if cfo_ni is not None:
        quality_desc = (
            "عالية" if eq_score >= 70
            else "متوسطة" if eq_score >= 45
            else "ضعيفة"
        )
        lines.append(
            f"جودة الأرباح {quality_desc} (CFO/NI: {cfo_ni:.2f}x)."
        )

    # Valuation highlight
    pe = valuation.get("PE")
    ev_ebitda = valuation.get("EV_EBITDA")
    if pe is not None:
        lines.append(f"التقييم الحالي: P/E = {pe:.1f}x" +
                     (f"، EV/EBITDA = {ev_ebitda:.1f}x." if ev_ebitda else "."))

    # Risk highlight
    debt_risk = risk.get("مخاطر_الديون", "غير محدد")
    margin_pressure = risk.get("ضغط_الهامش", "غير محدد")
    red_flag_count = len(risk.get("علامات_محاسبية_حمراء", []))
    lines.append(
        f"مخاطر الديون {debt_risk}، وضغط الهوامش {margin_pressure}"
        + (f"، مع {red_flag_count} علامة تحذيرية." if red_flag_count else ".")
    )

    return " ".join(lines)
