"""
Module C: Earnings Quality Analysis
Covers Net Income vs. Cash Flow, working capital changes, and accruals.
"""

from __future__ import annotations
import logging
from typing import Optional

import numpy as np

from data.fetcher import StockDataBundle, get_scalar, get_field

logger = logging.getLogger(__name__)


def analyse_earnings_quality(bundle: StockDataBundle) -> dict:
    """
    Analyse earnings quality and return a sub-score (0–100).

    Key signals:
    1. Cash Flow to Net Income ratio (CFO / NI) — higher is better
    2. Change in Working Capital as % of Revenue — large positive = red flag
    3. Accrual ratio — lower is better (more cash-backed earnings)
    """
    inc = bundle.income_statement
    cf = bundle.cash_flow
    bal = bundle.balance_sheet
    warnings: list[str] = []

    # ── Operating Cash Flow ───────────────────────────────────────────────────
    cfo = get_scalar(
        cf,
        "Operating Cash Flow",
        "Total Cash From Operating Activities",
        "Cash Flow From Continuing Operating Activities",
    )

    # ── Net Income ────────────────────────────────────────────────────────────
    net_income = get_scalar(
        inc, "Net Income", "NetIncome", "Net Income Common Stockholders"
    )
    if net_income is None:
        net_income = get_scalar(cf, "Net Income", "NetIncome")

    # ── CFO / NI Ratio ────────────────────────────────────────────────────────
    cfo_to_ni: Optional[float] = None
    if cfo is not None and net_income is not None and net_income != 0:
        cfo_to_ni = round(cfo / net_income, 2)
        if cfo_to_ni < 0 and cfo > 0:
            # NI is negative but CFO is positive — unusual, note it
            warnings.append(
                "صافي الدخل سالب لكن التدفق النقدي التشغيلي إيجابي — "
                "قد تكون المصروفات غير نقدية مرتفعة."
            )
    else:
        warnings.append("لا يمكن احتساب نسبة التدفق النقدي إلى صافي الدخل — بيانات ناقصة")

    # ── Working Capital Changes ───────────────────────────────────────────────
    wc_change = get_scalar(
        cf,
        "Changes In Working Capital",
        "Change In Working Capital",
        "Changes in Working Capital",
    )

    revenue = get_scalar(inc, "Total Revenue", "TotalRevenue", "Revenue")
    wc_change_pct: Optional[float] = None
    if wc_change is not None and revenue and revenue != 0:
        wc_change_pct = round(wc_change / revenue * 100, 2)
    elif wc_change is None:
        warnings.append("تغيرات رأس المال العامل غير متوفرة في بيانات التدفقات النقدية")

    # ── Accrual Ratio ─────────────────────────────────────────────────────────
    # Accrual Ratio = (NI - CFO) / Avg Total Assets
    accrual_ratio: Optional[float] = None
    total_assets_curr = get_scalar(bal, "Total Assets", "TotalAssets", year_idx=0)
    total_assets_prev = get_scalar(bal, "Total Assets", "TotalAssets", year_idx=1)

    if (
        net_income is not None
        and cfo is not None
        and total_assets_curr is not None
    ):
        avg_assets = (
            (total_assets_curr + total_assets_prev) / 2
            if total_assets_prev is not None
            else total_assets_curr
        )
        if avg_assets and avg_assets != 0:
            accrual_ratio = round((net_income - cfo) / avg_assets * 100, 2)

    # ── Score ─────────────────────────────────────────────────────────────────
    score = _score_earnings_quality(
        cfo_to_ni=cfo_to_ni,
        accrual_ratio=accrual_ratio,
        wc_change_pct=wc_change_pct,
        warnings=warnings,
    )

    interpretation = _interpret(cfo_to_ni, accrual_ratio, wc_change_pct)

    return {
        "نسبة_التدفق_النقدي_إلى_صافي_الدخل": cfo_to_ni,
        "تغيرات_رأس_المال_العامل": wc_change_pct,
        "الاستحقاقات": accrual_ratio,
        "تفسير": interpretation,
        "النقاط": score,
        "_warnings": warnings,
    }


def _score_earnings_quality(
    cfo_to_ni: Optional[float],
    accrual_ratio: Optional[float],
    wc_change_pct: Optional[float],
    warnings: list[str],
) -> float:
    points = 0.0
    weight_total = 0.0

    # CFO/NI (weight 50) — 1.0 means earnings fully backed by cash
    if cfo_to_ni is not None:
        weight_total += 50
        if cfo_to_ni >= 1.2:
            points += 50
        elif cfo_to_ni >= 1.0:
            points += 42
        elif cfo_to_ni >= 0.8:
            points += 30
        elif cfo_to_ni >= 0.5:
            points += 15
        elif cfo_to_ni >= 0:
            points += 5
        else:
            points += 0  # negative CFO despite positive NI — red flag

    # Accrual ratio (weight 30) — lower is better
    if accrual_ratio is not None:
        weight_total += 30
        if accrual_ratio <= -2:
            points += 30   # strong cash-backed earnings
        elif accrual_ratio <= 0:
            points += 25
        elif accrual_ratio <= 2:
            points += 18
        elif accrual_ratio <= 5:
            points += 10
        elif accrual_ratio <= 10:
            points += 4
        else:
            points += 0   # high accruals = earnings manipulation risk

    # Working Capital change (weight 20) — negative WC change = cash inflow
    if wc_change_pct is not None:
        weight_total += 20
        if wc_change_pct >= 0:
            # Positive WC change = cash tied up in working capital (bad)
            if wc_change_pct <= 2:
                points += 18
            elif wc_change_pct <= 5:
                points += 12
            elif wc_change_pct <= 10:
                points += 6
            else:
                points += 0
        else:
            # Negative WC change = WC shrinking (can be good or bad)
            points += 15

    if weight_total == 0:
        return 50.0

    return round((points / weight_total) * 100, 1)


def _interpret(
    cfo_to_ni: Optional[float],
    accrual_ratio: Optional[float],
    wc_change_pct: Optional[float],
) -> str:
    lines: list[str] = []

    if cfo_to_ni is not None:
        if cfo_to_ni >= 1.2:
            lines.append(
                f"جودة الأرباح عالية جداً: نسبة التدفق النقدي إلى صافي الدخل "
                f"({cfo_to_ni:.2f}x) تُشير إلى أن الأرباح مدعومة بالكامل بالنقد."
            )
        elif cfo_to_ni >= 0.8:
            lines.append(
                f"جودة الأرباح مقبولة (CFO/NI: {cfo_to_ni:.2f}x) — "
                "الأرباح مدعومة بصورة معقولة بالتدفق النقدي."
            )
        elif cfo_to_ni >= 0:
            lines.append(
                f"جودة الأرباح ضعيفة (CFO/NI: {cfo_to_ni:.2f}x) — "
                "جزء كبير من الأرباح محاسبية وليست نقدية."
            )
        else:
            lines.append(
                f"تحذير: التدفق النقدي سالب رغم الأرباح الإيجابية "
                f"(CFO/NI: {cfo_to_ni:.2f}x) — علامة تحذيرية محاسبية."
            )

    if accrual_ratio is not None:
        if accrual_ratio <= 0:
            lines.append(
                f"نسبة الاستحقاقات منخفضة ({accrual_ratio:.1f}%) تُشير إلى "
                "أرباح نقدية حقيقية."
            )
        elif accrual_ratio <= 5:
            lines.append(
                f"نسبة الاستحقاقات معتدلة ({accrual_ratio:.1f}%)."
            )
        else:
            lines.append(
                f"نسبة الاستحقاقات مرتفعة ({accrual_ratio:.1f}%) — "
                "خطر محتمل في جودة التقارير المالية."
            )

    if wc_change_pct is not None:
        if abs(wc_change_pct) <= 3:
            lines.append("تغيرات رأس المال العامل طبيعية ومستقرة.")
        elif wc_change_pct > 3:
            lines.append(
                f"زيادة كبيرة في رأس المال العامل ({wc_change_pct:.1f}% من الإيرادات) "
                "— قد تعني تأخراً في التحصيل أو تراكم المخزون."
            )
        else:
            lines.append(
                f"انخفاض في رأس المال العامل ({wc_change_pct:.1f}% من الإيرادات)."
            )

    return " ".join(lines) if lines else "لا توجد بيانات كافية لتحليل جودة الأرباح."
