"""
Output Formatter
Assembles all analysis results into the final structured Arabic JSON response.
"""

from __future__ import annotations
from datetime import datetime, timezone

from models.schemas import (
    AnalysisResponse,
    ExecutiveSummary,
    FinancialStrengthResult,
    GrowthResult,
    EarningsQualityResult,
    ValuationResult,
    RiskResult,
    FinancialAnalysis,
    ScoreBreakdown,
)
from data.fetcher import StockDataBundle
from decision.engine import build_executive_summary


def format_response(
    bundle: StockDataBundle,
    financial_strength: dict,
    growth: dict,
    earnings_quality: dict,
    valuation: dict,
    risk: dict,
    final_score: float,
    score_breakdown: dict,
    decision: str,
    all_warnings: list[str],
    include_raw_data: bool = False,
) -> AnalysisResponse:
    """
    Assemble and return the full AnalysisResponse.
    """
    analysis_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # ── Executive summary text ────────────────────────────────────────────────
    summary_text = build_executive_summary(
        company_name=bundle.company_name,
        sector=bundle.sector,
        market=bundle.market,
        score=final_score,
        decision=decision,
        earnings_quality=earnings_quality,
        growth=growth,
        financial_strength=financial_strength,
        valuation=valuation,
        risk=risk,
    )

    # ── Sub-models ────────────────────────────────────────────────────────────
    fs_model = FinancialStrengthResult(
        ROIC=financial_strength.get("ROIC"),
        هامش_الربح_الصافي=financial_strength.get("هامش_الربح_الصافي"),
        هامش_الربح_التشغيلي=financial_strength.get("هامش_الربح_التشغيلي"),
        هامش_الربح_الإجمالي=financial_strength.get("هامش_الربح_الإجمالي"),
        نسبة_الدين_إلى_حقوق_الملكية=financial_strength.get("نسبة_الدين_إلى_حقوق_الملكية"),
        نسبة_التغطية_الفائدة=financial_strength.get("نسبة_التغطية_الفائدة"),
        تفسير=financial_strength.get("تفسير", ""),
        النقاط=financial_strength.get("النقاط", 0.0),
    )

    gr_model = GrowthResult(
        نمو_الإيرادات_السنوي=growth.get("نمو_الإيرادات_السنوي"),
        نمو_صافي_الدخل_السنوي=growth.get("نمو_صافي_الدخل_السنوي"),
        اتساق_النمو=growth.get("اتساق_النمو"),
        تفسير=growth.get("تفسير", ""),
        النقاط=growth.get("النقاط", 0.0),
    )

    eq_model = EarningsQualityResult(
        نسبة_التدفق_النقدي_إلى_صافي_الدخل=earnings_quality.get(
            "نسبة_التدفق_النقدي_إلى_صافي_الدخل"
        ),
        تغيرات_رأس_المال_العامل=earnings_quality.get("تغيرات_رأس_المال_العامل"),
        الاستحقاقات=earnings_quality.get("الاستحقاقات"),
        تفسير=earnings_quality.get("تفسير", ""),
        النقاط=earnings_quality.get("النقاط", 0.0),
    )

    va_model = ValuationResult(
        PE=valuation.get("PE"),
        EV_EBITDA=valuation.get("EV_EBITDA"),
        تفسير=valuation.get("تفسير", ""),
        النقاط=valuation.get("النقاط", 0.0),
    )

    ri_model = RiskResult(
        مخاطر_الديون=risk.get("مخاطر_الديون", "غير محدد"),
        ضغط_الهامش=risk.get("ضغط_الهامش", "غير محدد"),
        علامات_محاسبية_حمراء=risk.get("علامات_محاسبية_حمراء", []),
        تفسير=risk.get("تفسير", ""),
        النقاط=risk.get("النقاط", 0.0),
    )

    financial_analysis = FinancialAnalysis(
        القوة_المالية=fs_model,
        النمو=gr_model,
        جودة_الأرباح=eq_model,
    )

    executive_summary = ExecutiveSummary(
        الشركة=bundle.company_name,
        القطاع=bundle.sector,
        السوق=bundle.market,
        تاريخ_التحليل=analysis_date,
        القرار=decision,
        النتيجة_الرقمية=final_score,
        ملخص=summary_text,
    )

    breakdown = ScoreBreakdown(
        جودة_الأرباح=score_breakdown.get("جودة_الأرباح", 0.0),
        النمو=score_breakdown.get("النمو", 0.0),
        القوة_المالية=score_breakdown.get("القوة_المالية", 0.0),
        التقييم=score_breakdown.get("التقييم", 0.0),
        المخاطر=score_breakdown.get("المخاطر", 0.0),
    )

    # ── Raw data (optional) ───────────────────────────────────────────────────
    raw_data = None
    if include_raw_data:
        raw_data = {
            "القيمة_السوقية": bundle.market_cap,
            "قيمة_المنشأة": bundle.enterprise_value,
            "السعر_الحالي": bundle.current_price,
            "العملة": bundle.currency,
        }

    return AnalysisResponse(
        الملخص_التنفيذي=executive_summary,
        التحليل_المالي=financial_analysis,
        التقييم=va_model,
        المخاطر=ri_model,
        النتيجة_الرقمية=final_score,
        تفاصيل_النقاط=breakdown,
        القرار=decision,
        تحذيرات=all_warnings,
        بيانات_خام=raw_data,
    )
