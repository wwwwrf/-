"""Pydantic schemas for request/response models."""

from __future__ import annotations
from typing import Any, Optional
from pydantic import BaseModel, Field


# ── Request ──────────────────────────────────────────────────────────────────

class AnalysisRequest(BaseModel):
    ticker: str = Field(..., description="رمز السهم (مثال: AAPL, MSFT)")
    include_raw_data: bool = Field(
        default=False,
        description="تضمين البيانات الخام في الاستجابة"
    )


# ── Sub-sections of the response ─────────────────────────────────────────────

class ExecutiveSummary(BaseModel):
    """الملخص التنفيذي"""
    الشركة: str
    القطاع: Optional[str] = None
    السوق: Optional[str] = None
    تاريخ_التحليل: str
    القرار: str
    النتيجة_الرقمية: float
    ملخص: str


class FinancialStrengthResult(BaseModel):
    """نتائج القوة المالية"""
    ROIC: Optional[float] = None
    هامش_الربح_الصافي: Optional[float] = None
    هامش_الربح_التشغيلي: Optional[float] = None
    هامش_الربح_الإجمالي: Optional[float] = None
    نسبة_الدين_إلى_حقوق_الملكية: Optional[float] = None
    نسبة_التغطية_الفائدة: Optional[float] = None
    تفسير: str
    النقاط: float


class GrowthResult(BaseModel):
    """نتائج النمو"""
    نمو_الإيرادات_السنوي: Optional[float] = None
    نمو_صافي_الدخل_السنوي: Optional[float] = None
    اتساق_النمو: Optional[str] = None
    تفسير: str
    النقاط: float


class EarningsQualityResult(BaseModel):
    """نتائج جودة الأرباح"""
    نسبة_التدفق_النقدي_إلى_صافي_الدخل: Optional[float] = None
    تغيرات_رأس_المال_العامل: Optional[float] = None
    الاستحقاقات: Optional[float] = None
    تفسير: str
    النقاط: float


class ValuationResult(BaseModel):
    """نتائج التقييم"""
    PE: Optional[float] = None
    EV_EBITDA: Optional[float] = None
    تفسير: str
    النقاط: float


class RiskResult(BaseModel):
    """نتائج المخاطر"""
    مخاطر_الديون: str
    ضغط_الهامش: str
    علامات_محاسبية_حمراء: list[str]
    تفسير: str
    النقاط: float


class FinancialAnalysis(BaseModel):
    """التحليل المالي الشامل"""
    القوة_المالية: FinancialStrengthResult
    النمو: GrowthResult
    جودة_الأرباح: EarningsQualityResult


class ValuationSection(BaseModel):
    """قسم التقييم"""
    التقييم: ValuationResult


class RiskSection(BaseModel):
    """قسم المخاطر"""
    المخاطر: RiskResult


class ScoreBreakdown(BaseModel):
    """تفاصيل النقاط"""
    جودة_الأرباح: float
    النمو: float
    القوة_المالية: float
    التقييم: float
    المخاطر: float


# ── Full Response ─────────────────────────────────────────────────────────────

class AnalysisResponse(BaseModel):
    """الاستجابة الكاملة للتحليل"""
    الملخص_التنفيذي: ExecutiveSummary
    التحليل_المالي: FinancialAnalysis
    التقييم: ValuationResult
    المخاطر: RiskResult
    النتيجة_الرقمية: float = Field(..., ge=0, le=100)
    تفاصيل_النقاط: ScoreBreakdown
    القرار: str = Field(..., description="شراء / مراقبة / تجنب")
    تحذيرات: list[str] = Field(default_factory=list)
    بيانات_خام: Optional[dict[str, Any]] = None


class ErrorResponse(BaseModel):
    خطأ: str
    تفاصيل: Optional[str] = None
