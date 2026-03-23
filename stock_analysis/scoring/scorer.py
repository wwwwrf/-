"""
Scoring System
Aggregates sub-scores into a final composite score out of 100.

Weights:
  30% Earnings Quality
  25% Growth
  20% Financial Strength
  15% Valuation
  10% Risk
"""

from __future__ import annotations
import logging

from config import settings

logger = logging.getLogger(__name__)


def compute_final_score(
    earnings_quality_score: float,
    growth_score: float,
    financial_strength_score: float,
    valuation_score: float,
    risk_score: float,
) -> tuple[float, dict]:
    """
    Compute weighted composite score (0–100).

    Returns:
        (final_score, score_breakdown_dict)
    """
    w = settings

    weighted_eq = earnings_quality_score * w.weight_earnings_quality
    weighted_gr = growth_score * w.weight_growth
    weighted_fs = financial_strength_score * w.weight_financial_strength
    weighted_va = valuation_score * w.weight_valuation
    weighted_ri = risk_score * w.weight_risk

    final_score = (
        weighted_eq
        + weighted_gr
        + weighted_fs
        + weighted_va
        + weighted_ri
    )
    final_score = round(min(max(final_score, 0.0), 100.0), 1)

    breakdown = {
        "جودة_الأرباح": round(weighted_eq, 2),
        "النمو": round(weighted_gr, 2),
        "القوة_المالية": round(weighted_fs, 2),
        "التقييم": round(weighted_va, 2),
        "المخاطر": round(weighted_ri, 2),
    }

    logger.info(
        "النتيجة النهائية: %.1f | جودة الأرباح=%.1f | النمو=%.1f | "
        "القوة المالية=%.1f | التقييم=%.1f | المخاطر=%.1f",
        final_score,
        earnings_quality_score,
        growth_score,
        financial_strength_score,
        valuation_score,
        risk_score,
    )

    return final_score, breakdown
