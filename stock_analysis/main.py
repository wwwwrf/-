"""
منصة تحليل الأسهم المؤسسي
AI Institutional Stock Analysis Platform — Backend API
"""

from __future__ import annotations
import logging
import sys
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Ensure the project root is on the path
sys.path.insert(0, __file__.rsplit("/", 1)[0])

from config import settings
from data.fetcher import fetch_stock_data
from data.validator import validate_stock_data
from analysis.financial_strength import analyse_financial_strength
from analysis.growth import analyse_growth
from analysis.earnings_quality import analyse_earnings_quality
from analysis.valuation import analyse_valuation
from analysis.risk import analyse_risk
from scoring.scorer import compute_final_score
from decision.engine import make_decision
from output.formatter import format_response
from models.schemas import AnalysisRequest, AnalysisResponse, ErrorResponse

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── App lifecycle ─────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 منصة تحليل الأسهم المؤسسي تعمل الآن")
    yield
    logger.info("⛔ إيقاف المنصة")


# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI(
    title=settings.app_name,
    description=(
        "منصة تحليل مؤسسي للأسهم تعتمد على الذكاء الاصطناعي. "
        "تحليل شامل يشمل القوة المالية، النمو، جودة الأرباح، التقييم، والمخاطر."
    ),
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ── Helper ────────────────────────────────────────────────────────────────────
def _collect_warnings(*module_dicts: dict) -> list[str]:
    """Collect all _warnings from analysis module outputs."""
    seen: set[str] = set()
    warnings: list[str] = []
    for d in module_dicts:
        for w in d.get("_warnings", []):
            if w not in seen:
                seen.add(w)
                warnings.append(w)
    return warnings


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", tags=["عام"])
async def root():
    return {
        "المنصة": settings.app_name,
        "الإصدار": settings.app_version,
        "الحالة": "يعمل",
        "نقاط_النهاية": {
            "تحليل_سهم_POST": "/analyze",
            "تحليل_سهم_GET": "/analyze/{ticker}",
            "فحص_الصحة": "/health",
            "التوثيق": "/docs",
        },
    }


@app.get("/health", tags=["عام"])
async def health_check():
    return {"الحالة": "سليم", "الإصدار": settings.app_version}


@app.post(
    "/analyze",
    response_model=AnalysisResponse,
    summary="تحليل سهم (POST)",
    tags=["التحليل"],
    responses={
        400: {"model": ErrorResponse, "description": "رمز سهم غير صالح"},
        404: {"model": ErrorResponse, "description": "السهم غير موجود"},
        422: {"model": ErrorResponse, "description": "بيانات غير كافية للتحليل"},
        500: {"model": ErrorResponse, "description": "خطأ داخلي"},
    },
)
async def analyze_stock_post(request: AnalysisRequest) -> AnalysisResponse:
    """
    تحليل مؤسسي شامل لسهم مُحدَّد.

    - **ticker**: رمز السهم (مثال: AAPL، MSFT، ARAMCO.SR)
    - **include_raw_data**: تضمين البيانات السوقية الخام في الاستجابة
    """
    return await _run_analysis(request.ticker, request.include_raw_data)


@app.get(
    "/analyze/{ticker}",
    response_model=AnalysisResponse,
    summary="تحليل سهم (GET)",
    tags=["التحليل"],
)
async def analyze_stock_get(
    ticker: str,
    include_raw_data: bool = Query(default=False, description="تضمين البيانات الخام"),
) -> AnalysisResponse:
    """
    تحليل مؤسسي شامل لسهم عبر URL.

    مثال: `/analyze/AAPL`
    """
    return await _run_analysis(ticker, include_raw_data)


async def _run_analysis(ticker: str, include_raw_data: bool) -> AnalysisResponse:
    """Core analysis pipeline."""
    ticker = ticker.strip().upper()
    if not ticker:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"خطأ": "رمز السهم فارغ", "تفاصيل": "يرجى إدخال رمز سهم صالح"},
        )

    logger.info("═══ بدء تحليل: %s ═══", ticker)
    t0 = time.perf_counter()

    # ── Step 1: Fetch data ────────────────────────────────────────────────────
    try:
        bundle = fetch_stock_data(ticker)
    except Exception as exc:
        logger.exception("فشل جلب بيانات %s", ticker)
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "خطأ": f"تعذّر جلب بيانات السهم: {ticker}",
                "تفاصيل": str(exc),
            },
        ) from exc

    # ── Step 2: Validate data ─────────────────────────────────────────────────
    validation = validate_stock_data(bundle)
    if not validation.is_valid:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "خطأ": "لا توجد بيانات مالية كافية",
                "تفاصيل": "البيانات ناقصة",
                "الحقول_المفقودة": validation.missing_fields,
            },
        )

    # Validation warnings are propagated to final output
    validation_warnings = validation.warnings

    # ── Step 3: Run analysis modules ──────────────────────────────────────────
    try:
        fs_result = analyse_financial_strength(bundle)
        gr_result = analyse_growth(bundle)
        eq_result = analyse_earnings_quality(bundle)
        va_result = analyse_valuation(bundle)
        ri_result = analyse_risk(bundle)
    except Exception as exc:
        logger.exception("خطأ أثناء تشغيل محركات التحليل لـ %s", ticker)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"خطأ": "خطأ في محرك التحليل", "تفاصيل": str(exc)},
        ) from exc

    # ── Step 4: Compute score ─────────────────────────────────────────────────
    final_score, score_breakdown = compute_final_score(
        earnings_quality_score=eq_result["النقاط"],
        growth_score=gr_result["النقاط"],
        financial_strength_score=fs_result["النقاط"],
        valuation_score=va_result["النقاط"],
        risk_score=ri_result["النقاط"],
    )

    # ── Step 5: Make decision ─────────────────────────────────────────────────
    decision = make_decision(final_score)

    # ── Step 6: Collect all warnings ─────────────────────────────────────────
    module_warnings = _collect_warnings(fs_result, gr_result, eq_result, va_result, ri_result)
    all_warnings = validation_warnings + module_warnings

    # ── Step 7: Format response ───────────────────────────────────────────────
    response = format_response(
        bundle=bundle,
        financial_strength=fs_result,
        growth=gr_result,
        earnings_quality=eq_result,
        valuation=va_result,
        risk=ri_result,
        final_score=final_score,
        score_breakdown=score_breakdown,
        decision=decision,
        all_warnings=all_warnings,
        include_raw_data=include_raw_data,
    )

    elapsed = time.perf_counter() - t0
    logger.info(
        "═══ اكتمل تحليل %s في %.2f ثانية | النتيجة: %.1f | القرار: %s ═══",
        ticker, elapsed, final_score, decision,
    )

    return response
