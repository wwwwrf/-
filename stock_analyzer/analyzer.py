"""
محرك التحليل الأساسي - Core Analysis Engine
يحسب جميع المؤشرات المالية لـ 19 قسم تحليلي
"""

import pandas as pd
import numpy as np
from typing import Optional
from .data_fetcher import StockDataFetcher


class StockAnalyzer:
    """يحلل السهم عبر 19 قسماً وفق منهجية مدراء الصناديق"""

    def __init__(self, ticker: str):
        self.ticker = ticker.upper().strip()
        self.fetcher = StockDataFetcher(ticker)
        self.info = {}
        self.annual_fin = pd.DataFrame()
        self.annual_bs = pd.DataFrame()
        self.annual_cf = pd.DataFrame()
        self.qtr_fin = pd.DataFrame()
        self.qtr_bs = pd.DataFrame()
        self.qtr_cf = pd.DataFrame()
        self.price_history = pd.DataFrame()
        self.missing_data = []
        self._loaded = False

    def load_data(self):
        """تحميل جميع البيانات المالية"""
        print(f"\n  جاري تحميل بيانات {self.ticker}...")
        self.info = self.fetcher.get_info()
        self.annual_fin = self.fetcher.get_annual_financials()
        self.annual_bs = self.fetcher.get_annual_balance_sheet()
        self.annual_cf = self.fetcher.get_annual_cashflow()
        self.qtr_fin = self.fetcher.get_quarterly_financials()
        self.qtr_bs = self.fetcher.get_quarterly_balance_sheet()
        self.qtr_cf = self.fetcher.get_quarterly_cashflow()
        self.price_history = self.fetcher.get_price_history()
        self._loaded = True
        print(f"  تم تحميل البيانات بنجاح.\n")

    # ─────────────────────────────────────────────
    # HELPERS
    # ─────────────────────────────────────────────

    def _safe(self, df, key, col=0):
        return self.fetcher.safe_get(df, key, col)

    def _info_get(self, key, default=None):
        return self.info.get(key, default)

    def _fmt(self, v, unit="M", dec=2):
        return self.fetcher.fmt(v, unit, dec)

    def _pct(self, new, old):
        return self.fetcher.pct_change(new, old)

    # ─────────────────────────────────────────────
    # SECTION 1: COMPANY SNAPSHOT
    # ─────────────────────────────────────────────

    def section1_snapshot(self) -> dict:
        info = self.info
        af = self.annual_fin
        acf = self.annual_cf

        name = info.get("longName") or info.get("shortName") or self.ticker
        sector = info.get("sector", "N/A")
        industry = info.get("industry", "N/A")
        market_cap = info.get("marketCap")
        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        description = info.get("longBusinessSummary", "")[:300] if info.get("longBusinessSummary") else ""

        # هوامش
        gross_margin = info.get("grossMargins")
        op_margin = info.get("operatingMargins")
        net_margin = info.get("profitMargins")

        # دين
        total_debt = info.get("totalDebt")
        total_cash = info.get("totalCash")
        net_debt = (total_debt or 0) - (total_cash or 0) if total_debt else None

        # تدفقات
        op_cf = info.get("operatingCashflow")
        fcf = info.get("freeCashflow")

        # جودة الأرباح
        net_income = info.get("netIncomeToCommon")
        earnings_quality = None
        if op_cf and net_income and net_income != 0:
            earnings_quality = op_cf / abs(net_income)

        # تقييم
        pe = info.get("trailingPE")
        forward_pe = info.get("forwardPE")
        pb = info.get("priceToBook")
        ev_ebitda = info.get("enterpriseToEbitda")

        # نمو
        revenue_growth = info.get("revenueGrowth")
        earnings_growth = info.get("earningsGrowth")

        # قرار مبدئي
        decision = self._preliminary_decision(pe, ev_ebitda, revenue_growth, op_margin, net_debt, op_cf)

        missing = []
        if not pe: missing.append("P/E Ratio")
        if not op_margin: missing.append("Operating Margin")
        if not op_cf: missing.append("Operating Cash Flow")
        if not market_cap: missing.append("Market Cap")

        return {
            "name": name,
            "ticker": self.ticker,
            "sector": sector,
            "industry": industry,
            "market_cap": market_cap,
            "current_price": current_price,
            "description": description,
            "business_model": self._infer_business_model(sector, industry, description),
            "revenue_sources": self._infer_revenue_sources(sector, industry),
            "gross_margin": gross_margin,
            "op_margin": op_margin,
            "net_margin": net_margin,
            "total_debt": total_debt,
            "total_cash": total_cash,
            "net_debt": net_debt,
            "op_cashflow": op_cf,
            "free_cashflow": fcf,
            "earnings_quality_ratio": earnings_quality,
            "pe": pe,
            "forward_pe": forward_pe,
            "pb": pb,
            "ev_ebitda": ev_ebitda,
            "revenue_growth": revenue_growth,
            "earnings_growth": earnings_growth,
            "preliminary_decision": decision,
            "missing_data": missing,
        }

    def _preliminary_decision(self, pe, ev_ebitda, rev_growth, op_margin, net_debt, op_cf) -> str:
        score = 0
        flags = 0
        if pe and pe > 0:
            if pe < 15: score += 2
            elif pe < 25: score += 1
            else: flags += 1
        if ev_ebitda and ev_ebitda > 0:
            if ev_ebitda < 8: score += 2
            elif ev_ebitda < 15: score += 1
            else: flags += 1
        if rev_growth:
            if rev_growth > 0.15: score += 2
            elif rev_growth > 0.05: score += 1
            else: flags += 1
        if op_margin:
            if op_margin > 0.20: score += 2
            elif op_margin > 0.10: score += 1
            else: flags += 1
        if op_cf and op_cf > 0: score += 1
        if net_debt and net_debt < 0: score += 1  # صافي نقد

        if score >= 7: return "شراء"
        elif score >= 4: return "مراقبة"
        else: return "تجنب"

    def _infer_business_model(self, sector, industry, desc) -> str:
        models = {
            "Technology": "نموذج برمجيات / منصات رقمية",
            "Financial Services": "نموذج خدمات مالية / إقراض",
            "Healthcare": "نموذج رعاية صحية / أدوية",
            "Consumer Cyclical": "نموذج بيع بالتجزئة / سلع اختيارية",
            "Consumer Defensive": "نموذج سلع أساسية / دفاعية",
            "Energy": "نموذج استخراج وبيع الطاقة",
            "Basic Materials": "نموذج مواد خام وتصنيع",
            "Industrials": "نموذج صناعي / تصنيعي",
            "Communication Services": "نموذج اتصالات ووسائل إعلام",
            "Utilities": "نموذج خدمات عامة مستقرة",
            "Real Estate": "نموذج عقاري / صناديق ريت",
        }
        return models.get(sector, f"نموذج عمل في قطاع {sector}")

    def _infer_revenue_sources(self, sector, industry) -> str:
        sources = {
            "Technology": "مبيعات البرمجيات، الاشتراكات، الإعلانات، الخدمات السحابية",
            "Financial Services": "فوائد القروض، رسوم الخدمات، عمولات التداول",
            "Healthcare": "مبيعات الأدوية، الأجهزة الطبية، الخدمات الصحية",
            "Consumer Cyclical": "مبيعات المنتجات الاختيارية، الخدمات الترفيهية",
            "Consumer Defensive": "مبيعات المنتجات الأساسية اليومية",
            "Energy": "بيع النفط والغاز، التكرير، الخدمات البترولية",
            "Basic Materials": "بيع المعادن، المواد الكيميائية، الخشب",
            "Industrials": "بيع المعدات، عقود المشاريع، الخدمات الصناعية",
        }
        return sources.get(sector, "مصادر إيرادات متنوعة")

    # ─────────────────────────────────────────────
    # SECTION 2: LAST 12 QUARTERS ANALYSIS
    # ─────────────────────────────────────────────

    def section2_quarterly_analysis(self) -> dict:
        qf = self.qtr_fin
        if qf is None or qf.empty:
            return {"error": "DATA NEEDED: بيانات الأرباح الفصلية غير متوفرة"}

        quarters = qf.columns[:12] if len(qf.columns) >= 12 else qf.columns
        revenues = []
        net_incomes = []
        gross_profits = []
        op_incomes = []

        for col in quarters:
            rev = self._safe(qf, "Total Revenue", qf.columns.get_loc(col))
            ni = self._safe(qf, "Net Income", qf.columns.get_loc(col))
            gp = self._safe(qf, "Gross Profit", qf.columns.get_loc(col))
            oi = self._safe(qf, "Operating Income", qf.columns.get_loc(col))
            revenues.append(rev)
            net_incomes.append(ni)
            gross_profits.append(gp)
            op_incomes.append(oi)

        # نمو الإيرادات YoY
        rev_growth_rates = []
        for i in range(4, len(revenues)):
            if revenues[i] and revenues[i-4] and revenues[i-4] != 0:
                growth = (revenues[i] - revenues[i-4]) / abs(revenues[i-4])
                rev_growth_rates.append(growth)

        # هامش الربح التشغيلي
        op_margins = []
        for i in range(len(op_incomes)):
            if op_incomes[i] and revenues[i] and revenues[i] != 0:
                op_margins.append(op_incomes[i] / revenues[i])

        # تفسير نمو الإيرادات
        info = self.info
        price_growth = info.get("revenueGrowth", 0) or 0
        geo_expansion = "N/A (يحتاج تقرير شركة)"
        currency_effect = "N/A (يحتاج إفصاح تفصيلي)"

        return {
            "quarters": [str(q)[:10] for q in quarters],
            "revenues": revenues,
            "net_incomes": net_incomes,
            "gross_profits": gross_profits,
            "op_incomes": op_incomes,
            "rev_growth_rates": rev_growth_rates,
            "op_margins": op_margins,
            "avg_rev_growth": np.mean(rev_growth_rates) if rev_growth_rates else None,
            "latest_rev_growth": rev_growth_rates[0] if rev_growth_rates else None,
            "margin_trend": "تحسن" if (len(op_margins) >= 4 and op_margins[0] > op_margins[-1]) else "تراجع" if len(op_margins) >= 4 else "N/A",
            "geo_expansion": geo_expansion,
            "currency_effect": currency_effect,
            "volume_price_note": "يحتاج تقارير الإدارة للتفصيل",
            "profitability_reasons": self._explain_profitability_change(revenues, op_incomes, net_incomes),
        }

    def _explain_profitability_change(self, revenues, op_incomes, net_incomes) -> list:
        reasons = []
        # مقارنة أحدث ربع مع نفس الربع قبل سنة
        if len(revenues) >= 5:
            latest_rev = revenues[0]
            year_ago_rev = revenues[4]
            if latest_rev and year_ago_rev and year_ago_rev != 0:
                rev_chg = (latest_rev - year_ago_rev) / abs(year_ago_rev)
                reasons.append(f"نمو الإيرادات YoY: {rev_chg*100:.1f}%")

        if len(op_incomes) >= 5:
            latest_oi = op_incomes[0]
            year_ago_oi = op_incomes[4]
            if latest_oi and year_ago_oi and year_ago_oi != 0:
                oi_chg = (latest_oi - year_ago_oi) / abs(year_ago_oi)
                reasons.append(f"تغير الربح التشغيلي YoY: {oi_chg*100:.1f}%")

        if len(op_incomes) >= 2 and len(revenues) >= 2:
            m1 = op_incomes[0] / revenues[0] if op_incomes[0] and revenues[0] and revenues[0] != 0 else None
            m2 = op_incomes[1] / revenues[1] if op_incomes[1] and revenues[1] and revenues[1] != 0 else None
            if m1 and m2:
                reasons.append(f"تغير الهامش التشغيلي: {(m1-m2)*100:.1f} نقطة أساس")

        if not reasons:
            reasons = ["DATA NEEDED: يحتاج بيانات أكثر تفصيلاً"]
        return reasons

    # ─────────────────────────────────────────────
    # SECTION 3: EARNINGS QUALITY
    # ─────────────────────────────────────────────

    def section3_earnings_quality(self) -> dict:
        info = self.info
        acf = self.annual_cf
        af = self.annual_fin
        abs_ = self.annual_bs

        net_income = info.get("netIncomeToCommon")
        op_cf = info.get("operatingCashflow")
        fcf = info.get("freeCashflow")

        # مقارنة صافي الربح مع التدفق التشغيلي
        cf_to_ni_ratio = None
        if op_cf and net_income and net_income != 0:
            cf_to_ni_ratio = op_cf / abs(net_income)

        # رأس المال العامل
        current_assets = info.get("totalCurrentAssets")
        current_liabilities = info.get("totalCurrentLiabilities")
        working_capital = None
        if current_assets and current_liabilities:
            working_capital = current_assets - current_liabilities

        # من الميزانية السنوية
        receivables_chg = None
        inventory_chg = None
        if not abs_.empty and len(abs_.columns) >= 2:
            rec_curr = self._safe(abs_, "Receivables", 0)
            rec_prev = self._safe(abs_, "Receivables", 1)
            if rec_curr and rec_prev:
                receivables_chg = (rec_curr - rec_prev) / abs(rec_prev) if rec_prev != 0 else None

            inv_curr = self._safe(abs_, "Inventory", 0)
            inv_prev = self._safe(abs_, "Inventory", 1)
            if inv_curr and inv_prev:
                inventory_chg = (inv_curr - inv_prev) / abs(inv_prev) if inv_prev != 0 else None

        # Red Flags
        red_flags = []
        if cf_to_ni_ratio is not None:
            if cf_to_ni_ratio < 0.7:
                red_flags.append(("خطر عالي", f"نسبة CF/NI منخفضة جداً: {cf_to_ni_ratio:.2f}x — الأرباح قد لا تكون نقدية حقيقية"))
            elif cf_to_ni_ratio < 0.9:
                red_flags.append(("خطر متوسط", f"نسبة CF/NI: {cf_to_ni_ratio:.2f}x — يستحق المراقبة"))
            else:
                red_flags.append(("إيجابي", f"نسبة CF/NI جيدة: {cf_to_ni_ratio:.2f}x"))

        if receivables_chg and receivables_chg > 0.20:
            red_flags.append(("خطر متوسط", f"نمو المدينون بسرعة: +{receivables_chg*100:.1f}% — قد يشير لمشاكل تحصيل"))

        if inventory_chg and inventory_chg > 0.25:
            red_flags.append(("خطر منخفض-متوسط", f"نمو المخزون: +{inventory_chg*100:.1f}% — يراقب"))

        # ترتيب Red Flags حسب الخطورة
        severity_order = {"خطر عالي": 0, "خطر متوسط": 1, "خطر منخفض-متوسط": 2, "إيجابي": 3}
        red_flags.sort(key=lambda x: severity_order.get(x[0], 99))

        return {
            "net_income": net_income,
            "operating_cashflow": op_cf,
            "free_cashflow": fcf,
            "cf_to_ni_ratio": cf_to_ni_ratio,
            "working_capital": working_capital,
            "receivables_change": receivables_chg,
            "inventory_change": inventory_chg,
            "red_flags": red_flags,
            "earnings_backed_by_cash": cf_to_ni_ratio >= 0.9 if cf_to_ni_ratio else None,
            "non_recurring_note": "يحتاج مراجعة الإيضاحات المالية",
            "accounting_policy_note": "يحتاج مقارنة السياسات المحاسبية السنوية",
        }

    # ─────────────────────────────────────────────
    # SECTION 4: BALANCE SHEET & SOLVENCY
    # ─────────────────────────────────────────────

    def section4_balance_sheet(self) -> dict:
        info = self.info
        abs_ = self.annual_bs

        total_debt = info.get("totalDebt", 0) or 0
        total_cash = info.get("totalCash", 0) or 0
        net_debt = total_debt - total_cash

        ebitda = info.get("ebitda")
        net_debt_to_ebitda = None
        if ebitda and ebitda != 0 and net_debt != 0:
            net_debt_to_ebitda = net_debt / abs(ebitda)

        current_ratio = info.get("currentRatio")
        quick_ratio = info.get("quickRatio")

        # تغطية الفوائد
        interest_coverage = None
        op_income_val = None
        interest_exp = None
        if not af.empty if (af := self.annual_fin) is not None else True:
            pass
        interest_coverage_info = info.get("interestCoverage")

        # نسبة الدين للأصول
        total_assets = info.get("totalAssets")
        debt_to_assets = total_debt / total_assets if total_assets and total_assets != 0 else None

        # تقييم صحة الدين
        debt_health = self._assess_debt_health(net_debt_to_ebitda, current_ratio, interest_coverage_info)

        return {
            "total_debt": total_debt,
            "total_cash": total_cash,
            "net_debt": net_debt,
            "ebitda": ebitda,
            "net_debt_to_ebitda": net_debt_to_ebitda,
            "current_ratio": current_ratio,
            "quick_ratio": quick_ratio,
            "interest_coverage": interest_coverage_info,
            "debt_to_assets": debt_to_assets,
            "debt_health": debt_health,
            "maturity_structure_note": "يحتاج تقرير الدين التفصيلي من الإيضاحات",
        }

    def _assess_debt_health(self, nd_ebitda, current_ratio, int_coverage) -> str:
        issues = 0
        if nd_ebitda is not None:
            if nd_ebitda > 4: issues += 2
            elif nd_ebitda > 2.5: issues += 1
            elif nd_ebitda < 0: issues -= 1  # صافي نقد
        if current_ratio is not None:
            if current_ratio < 1.0: issues += 2
            elif current_ratio < 1.5: issues += 1
        if int_coverage is not None:
            if int_coverage < 2: issues += 2
            elif int_coverage < 4: issues += 1

        if issues <= -1: return "ممتاز - الشركة في وضع نقد صافي"
        elif issues == 0: return "صحي"
        elif issues <= 1: return "مقبول مع مراقبة"
        elif issues <= 2: return "مقلق - يستحق التحليل العميق"
        else: return "خطر - مستوى دين مرتفع جداً"

    # ─────────────────────────────────────────────
    # SECTION 5: COMPETITOR COMPARISON
    # ─────────────────────────────────────────────

    def section5_competitors(self) -> dict:
        competitors = self.fetcher.get_competitors()
        comp_data = {}

        # بيانات الشركة الأساسية
        main_data = self._get_company_metrics(self.ticker, self.info)
        comp_data[self.ticker] = main_data

        # بيانات المنافسين
        for comp_ticker in competitors[:3]:
            if comp_ticker == self.ticker:
                continue
            try:
                comp_info = yf_safe_info(comp_ticker)
                comp_data[comp_ticker] = self._get_company_metrics(comp_ticker, comp_info)
            except Exception:
                comp_data[comp_ticker] = {"error": "DATA NEEDED"}

        # تحديد الأفضل
        best_operational = self._find_best(comp_data, "operational")
        best_valuation = self._find_best(comp_data, "valuation")

        return {
            "companies": comp_data,
            "best_operational": best_operational,
            "best_valuation": best_valuation,
            "main_ticker_rank": self._rank_main_ticker(comp_data),
        }

    def _get_company_metrics(self, ticker: str, info: dict) -> dict:
        return {
            "ticker": ticker,
            "revenue_growth": info.get("revenueGrowth"),
            "ebitda_margin": self._calc_ebitda_margin(info),
            "roe": info.get("returnOnEquity"),
            "roic": info.get("returnOnCapital") or info.get("returnOnAssets"),
            "net_debt_ebitda": self._calc_nd_ebitda(info),
            "asset_turnover": info.get("assetTurnover"),
            "pe": info.get("trailingPE"),
            "pb": info.get("priceToBook"),
            "ev_ebitda": info.get("enterpriseToEbitda"),
        }

    def _calc_ebitda_margin(self, info) -> Optional[float]:
        ebitda = info.get("ebitda")
        revenue = info.get("totalRevenue")
        if ebitda and revenue and revenue != 0:
            return ebitda / revenue
        return None

    def _calc_nd_ebitda(self, info) -> Optional[float]:
        debt = info.get("totalDebt", 0) or 0
        cash = info.get("totalCash", 0) or 0
        ebitda = info.get("ebitda")
        nd = debt - cash
        if ebitda and ebitda != 0:
            return nd / abs(ebitda)
        return None

    def _find_best(self, comp_data: dict, mode: str) -> str:
        best_ticker = None
        best_score = float('-inf')
        for ticker, data in comp_data.items():
            if "error" in data:
                continue
            if mode == "operational":
                score = 0
                roe = data.get("roe") or 0
                rev_g = data.get("revenue_growth") or 0
                ebitda_m = data.get("ebitda_margin") or 0
                score = (roe * 2) + rev_g + ebitda_m
            else:  # valuation
                score = 0
                pe = data.get("pe")
                ev_e = data.get("ev_ebitda")
                pb = data.get("pb")
                if pe and pe > 0: score -= pe / 10
                if ev_e and ev_e > 0: score -= ev_e / 5
                if pb and pb > 0: score -= pb / 2
            if score > best_score:
                best_score = score
                best_ticker = ticker
        return best_ticker or "N/A"

    def _rank_main_ticker(self, comp_data: dict) -> str:
        tickers = [t for t in comp_data if "error" not in comp_data[t]]
        if self.ticker not in tickers:
            return "N/A"
        # ترتيب بسيط بناءً على ROE
        scored = []
        for t in tickers:
            roe = comp_data[t].get("roe") or 0
            rev_g = comp_data[t].get("revenue_growth") or 0
            scored.append((t, roe + rev_g))
        scored.sort(key=lambda x: x[1], reverse=True)
        rank = next((i+1 for i, (t, _) in enumerate(scored) if t == self.ticker), None)
        return f"المركز {rank} من {len(scored)}" if rank else "N/A"

    # ─────────────────────────────────────────────
    # SECTION 6: ECONOMIC DRIVERS
    # ─────────────────────────────────────────────

    def section6_drivers(self) -> dict:
        info = self.info
        sector = info.get("sector", "")

        drivers = self._get_sector_drivers(sector)
        primary_driver = drivers[0] if drivers else "N/A"

        return {
            "sector": sector,
            "key_drivers": drivers,
            "primary_driver_80pct": primary_driver,
            "gross_margin": info.get("grossMargins"),
            "operating_leverage_note": "يحتاج تحليل تكاليف ثابتة/متغيرة من الإيضاحات",
        }

    def _get_sector_drivers(self, sector: str) -> list:
        drivers_map = {
            "Technology": ["حجم المستخدمين/المشتركين", "سعر الاشتراك", "معدل الاحتفاظ بالعملاء", "الإنفاق على البحث والتطوير"],
            "Energy": ["سعر النفط والغاز", "حجم الإنتاج", "تكاليف الاستخراج", "طاقة التكرير"],
            "Financial Services": ["معدل الفائدة", "جودة الأصول/NPL", "حجم الإقراض", "هامش صافي الفائدة"],
            "Healthcare": ["مبيعات الأدوية الرئيسية", "خط الأدوية قيد التطوير", "الموافقات التنظيمية", "التسعير"],
            "Consumer Cyclical": ["إنفاق المستهلك", "معدل توسع المتاجر", "هامش التجزئة", "تكاليف سلسلة التوريد"],
            "Basic Materials": ["سعر المادة الخام", "حجم الإنتاج", "تكاليف الطاقة", "الطلب الصيني"],
            "Industrials": ["حجم الطلبيات", "توسع الطاقة الإنتاجية", "تكاليف العمالة", "أسعار الفولاذ"],
            "Real Estate": ["أسعار الإيجارات", "معدل الإشغال", "تكاليف التمويل", "توسع المحفظة العقارية"],
            "Utilities": ["حجم الاستهلاك", "تعريفة الطاقة", "تكاليف الوقود", "الاستثمار في الشبكة"],
            "Communication Services": ["عدد المشتركين", "ARPU", "تكاليف المحتوى", "الإنفاق الإعلاني"],
        }
        return drivers_map.get(sector, ["الإيرادات الإجمالية", "الهوامش التشغيلية", "التدفقات النقدية"])

    # ─────────────────────────────────────────────
    # SECTION 7: FINANCIAL BOTTOM
    # ─────────────────────────────────────────────

    def section7_financial_bottom(self) -> dict:
        info = self.info
        history = self.price_history

        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        pe = info.get("trailingPE")
        pb = info.get("priceToBook")
        ev_ebitda = info.get("enterpriseToEbitda")
        bv_per_share = info.get("bookValue")
        eps = info.get("trailingEps")

        # حساب P/E تاريخي (52 أسبوع)
        pe_52w_low = None
        pe_52w_high = None
        price_52w_low = info.get("fiftyTwoWeekLow")
        price_52w_high = info.get("fiftyTwoWeekHigh")

        if eps and eps > 0:
            if price_52w_low: pe_52w_low = price_52w_low / eps
            if price_52w_high: pe_52w_high = price_52w_high / eps

        # تقدير القاع المالي
        financial_bottom = None
        fair_value_zone = None
        overvalued_zone = None

        if eps and eps > 0:
            # قاع = P/E تاريخي منخفض (8-12x)
            financial_bottom = eps * 10
            fair_value_zone = eps * 15
            overvalued_zone = eps * 25

        if bv_per_share and pb:
            # تأكيد من P/B
            pb_bottom = bv_per_share * 1.0
            pb_fair = bv_per_share * (pb * 0.8)

        return {
            "current_price": current_price,
            "pe_52w_low": pe_52w_low,
            "pe_52w_high": pe_52w_high,
            "price_52w_low": price_52w_low,
            "price_52w_high": price_52w_high,
            "financial_bottom": financial_bottom,
            "fair_value_zone": fair_value_zone,
            "overvalued_zone": overvalued_zone,
            "book_value": bv_per_share,
            "eps": eps,
            "note": "القاع المالي مبني على P/E=10x — يجب التحقق من المتوسط التاريخي للشركة",
        }

    # ─────────────────────────────────────────────
    # SECTION 8: ADVANCED VALUATION
    # ─────────────────────────────────────────────

    def section8_valuation(self) -> dict:
        info = self.info

        pe = info.get("trailingPE")
        forward_pe = info.get("forwardPE")
        pb = info.get("priceToBook")
        ev_ebitda = info.get("enterpriseToEbitda")
        earnings_growth = info.get("earningsGrowth")
        market_cap = info.get("marketCap")
        fcf = info.get("freeCashflow")

        # PEG Ratio
        peg = None
        if pe and earnings_growth and earnings_growth > 0:
            peg = pe / (earnings_growth * 100)

        # FCF Yield
        fcf_yield = None
        if fcf and market_cap and market_cap > 0:
            fcf_yield = fcf / market_cap

        # تقييم vs. قطاع (متوسطات عامة)
        sector = info.get("sector", "")
        sector_avgs = self._get_sector_averages(sector)

        # حكم التقييم
        valuation_verdict = self._valuation_verdict(pe, pb, ev_ebitda, peg, fcf_yield, sector_avgs)

        return {
            "pe": pe,
            "forward_pe": forward_pe,
            "pb": pb,
            "ev_ebitda": ev_ebitda,
            "peg_ratio": peg,
            "fcf_yield": fcf_yield,
            "sector": sector,
            "sector_averages": sector_avgs,
            "valuation_verdict": valuation_verdict,
            "historical_avg_note": "المتوسط التاريخي يحتاج بيانات 5-10 سنوات",
        }

    def _get_sector_averages(self, sector: str) -> dict:
        avgs = {
            "Technology": {"pe": 28, "pb": 6, "ev_ebitda": 20},
            "Financial Services": {"pe": 12, "pb": 1.5, "ev_ebitda": 10},
            "Healthcare": {"pe": 20, "pb": 4, "ev_ebitda": 14},
            "Consumer Cyclical": {"pe": 22, "pb": 4, "ev_ebitda": 15},
            "Consumer Defensive": {"pe": 22, "pb": 5, "ev_ebitda": 14},
            "Energy": {"pe": 12, "pb": 1.5, "ev_ebitda": 6},
            "Basic Materials": {"pe": 14, "pb": 2, "ev_ebitda": 8},
            "Industrials": {"pe": 18, "pb": 3, "ev_ebitda": 12},
            "Communication Services": {"pe": 20, "pb": 3, "ev_ebitda": 12},
            "Utilities": {"pe": 18, "pb": 2, "ev_ebitda": 10},
            "Real Estate": {"pe": 35, "pb": 2, "ev_ebitda": 18},
        }
        return avgs.get(sector, {"pe": 18, "pb": 3, "ev_ebitda": 12})

    def _valuation_verdict(self, pe, pb, ev_ebitda, peg, fcf_yield, avgs) -> str:
        cheap_signals = 0
        total_signals = 0
        if pe and avgs.get("pe"):
            total_signals += 1
            if pe < avgs["pe"] * 0.85: cheap_signals += 1
            elif pe > avgs["pe"] * 1.2: cheap_signals -= 1
        if pb and avgs.get("pb"):
            total_signals += 1
            if pb < avgs["pb"] * 0.85: cheap_signals += 1
        if ev_ebitda and avgs.get("ev_ebitda"):
            total_signals += 1
            if ev_ebitda < avgs["ev_ebitda"] * 0.85: cheap_signals += 1
        if peg:
            total_signals += 1
            if peg < 1.0: cheap_signals += 1
        if fcf_yield:
            total_signals += 1
            if fcf_yield > 0.05: cheap_signals += 1

        if total_signals == 0: return "DATA NEEDED"
        ratio = cheap_signals / total_signals
        if ratio >= 0.6: return "رخيص نسبياً"
        elif ratio >= 0.4: return "عادل التقييم"
        elif ratio >= 0.0: return "غالٍ نسبياً"
        else: return "مبالغ في تقييمه بشكل واضح"

    # ─────────────────────────────────────────────
    # SECTION 9: CASHFLOW ANALYSIS
    # ─────────────────────────────────────────────

    def section9_cashflows(self) -> dict:
        info = self.info
        acf = self.annual_cf

        op_cf = info.get("operatingCashflow")
        fcf = info.get("freeCashflow")
        net_income = info.get("netIncomeToCommon")
        capex = None

        if op_cf and fcf:
            capex = op_cf - fcf

        # نسبة تحويل الأرباح
        conversion_ratio = None
        if op_cf and net_income and net_income != 0:
            conversion_ratio = op_cf / abs(net_income)

        # FCF Yield
        market_cap = info.get("marketCap")
        fcf_yield = None
        if fcf and market_cap and market_cap > 0:
            fcf_yield = fcf / market_cap

        verdict = "N/A"
        if conversion_ratio:
            if conversion_ratio > 1.0: verdict = "أرباح مدعومة نقدياً بقوة"
            elif conversion_ratio > 0.85: verdict = "أرباح مدعومة نقدياً"
            elif conversion_ratio > 0.6: verdict = "أرباح مدعومة جزئياً — يراقب"
            else: verdict = "أرباح محاسبية في معظمها — تحقق دقيق مطلوب"

        return {
            "operating_cashflow": op_cf,
            "free_cashflow": fcf,
            "capex": capex,
            "net_income": net_income,
            "conversion_ratio": conversion_ratio,
            "fcf_yield": fcf_yield,
            "verdict": verdict,
        }

    # ─────────────────────────────────────────────
    # SECTION 10: SCENARIOS
    # ─────────────────────────────────────────────

    def section10_scenarios(self) -> dict:
        info = self.info

        revenue = info.get("totalRevenue")
        op_margin = info.get("operatingMargins")
        net_margin = info.get("profitMargins")
        pe = info.get("trailingPE")
        eps = info.get("trailingEps")
        shares = info.get("sharesOutstanding")
        market_cap = info.get("marketCap")
        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        rev_growth = info.get("revenueGrowth") or 0.05

        if not revenue or not op_margin or not eps:
            return {
                "error": "DATA NEEDED",
                "missing": ["totalRevenue", "operatingMargins", "trailingEps"],
            }

        # Bull: نمو +30% فوق التوقعات، هامش يتحسن
        bull = self._build_scenario("Bull", revenue, op_margin, net_margin, eps, shares, market_cap,
                                     rev_mult=1 + rev_growth + 0.10, margin_delta=0.02, pe_mult=1.3)
        # Base: نمو متوقع، هامش ثابت
        base = self._build_scenario("Base", revenue, op_margin, net_margin, eps, shares, market_cap,
                                     rev_mult=1 + rev_growth, margin_delta=0.0, pe_mult=1.0)
        # Bear: نمو أدنى، ضغط هامش
        bear = self._build_scenario("Bear", revenue, op_margin, net_margin, eps, shares, market_cap,
                                     rev_mult=1 + rev_growth - 0.10, margin_delta=-0.03, pe_mult=0.7)

        return {
            "current_price": current_price,
            "current_eps": eps,
            "current_pe": pe,
            "scenarios": {"bull": bull, "base": base, "bear": bear},
        }

    def _build_scenario(self, name, revenue, op_margin, net_margin, eps, shares, market_cap,
                         rev_mult, margin_delta, pe_mult) -> dict:
        new_revenue = revenue * rev_mult if revenue else None
        new_op_margin = (op_margin + margin_delta) if op_margin else None
        new_net_margin = (net_margin + margin_delta * 0.7) if net_margin else None
        new_net_income = (new_revenue * new_net_margin) if (new_revenue and new_net_margin) else None
        new_eps = (new_net_income / shares) if (new_net_income and shares and shares > 0) else None
        current_pe = None
        info = self.info
        current_pe = info.get("trailingPE")
        new_pe = (current_pe * pe_mult) if current_pe else 15
        fair_price = (new_eps * new_pe) if (new_eps and new_pe) else None
        new_fcf = new_net_income * 0.9 if new_net_income else None  # تقدير تقريبي

        triggers = {
            "Bull": "توسع هامش + نمو إيرادات أعلى من التوقعات + قوة الطلب",
            "Base": "الأداء يسير وفق التوقعات الحالية",
            "Bear": "ضغط التكاليف + تباطؤ الطلب + ضغط الهوامش",
        }

        return {
            "name": name,
            "revenue": new_revenue,
            "op_margin": new_op_margin,
            "net_income": new_net_income,
            "eps": new_eps,
            "pe": new_pe,
            "fair_price": fair_price,
            "fcf": new_fcf,
            "trigger": triggers.get(name, ""),
        }

    # ─────────────────────────────────────────────
    # SECTION 11: SENSITIVITY ANALYSIS
    # ─────────────────────────────────────────────

    def section11_sensitivity(self) -> dict:
        info = self.info
        revenue = info.get("totalRevenue")
        op_margin = info.get("operatingMargins")
        net_income = info.get("netIncomeToCommon")
        total_debt = info.get("totalDebt", 0) or 0
        ebitda = info.get("ebitda")

        results = {}

        # حساسية سعر المنتج / الإيرادات
        if revenue and net_income and revenue > 0:
            revenue_sensitivity = {}
            for chg in [-0.20, -0.10, -0.05, 0, 0.05, 0.10, 0.20]:
                new_rev = revenue * (1 + chg)
                new_ni = net_income + (new_rev - revenue) * (op_margin or 0.1)
                revenue_sensitivity[f"{chg*100:+.0f}%"] = new_ni
            results["revenue_sensitivity"] = revenue_sensitivity

        # حساسية الهامش
        if net_income and revenue and revenue > 0:
            margin_sensitivity = {}
            for chg in [-0.05, -0.03, -0.01, 0, 0.01, 0.03, 0.05]:
                new_ni = net_income + (revenue * chg)
                margin_sensitivity[f"{chg*100:+.0f}pts"] = new_ni
            results["margin_sensitivity"] = margin_sensitivity

        # نقطة التحول
        breakeven_growth = None
        if op_margin and op_margin > 0:
            breakeven_growth = -op_margin  # الإيرادات يجب أن تنخفض بمقدار الهامش لتحقيق الخسارة

        # نقطة خطر الدين
        debt_danger_point = None
        if ebitda and ebitda > 0:
            debt_danger_point = ebitda * 4  # صافي دين = 4x EBITDA

        return {
            "revenue_sensitivity": results.get("revenue_sensitivity"),
            "margin_sensitivity": results.get("margin_sensitivity"),
            "breakeven_revenue_growth": breakeven_growth,
            "debt_danger_net_debt": debt_danger_point,
            "overvaluation_trigger": "P/E > 30x أو EV/EBITDA > 20x",
        }

    # ─────────────────────────────────────────────
    # SECTION 12: RISK ANALYSIS
    # ─────────────────────────────────────────────

    def section12_risks(self) -> dict:
        info = self.info
        sector = info.get("sector", "")

        operational = self._get_operational_risks(sector, info)
        financial = self._get_financial_risks(info)
        sectoral = self._get_sectoral_risks(sector)
        regulatory = self._get_regulatory_risks(sector)

        return {
            "operational_risks": operational,
            "financial_risks": financial,
            "sectoral_risks": sectoral,
            "regulatory_risks": regulatory,
        }

    def _get_operational_risks(self, sector, info) -> list:
        risks = ["مخاطر تشغيلية: ضغط التكاليف والتضخم"]
        if info.get("beta", 0) and info.get("beta", 0) > 1.5:
            risks.append(f"تذبذب السهم عالٍ (Beta={info.get('beta'):.2f})")
        sector_risks = {
            "Technology": "مخاطر الأمن السيبراني، التقادم التكنولوجي",
            "Energy": "تقلب أسعار النفط، مخاطر الحوادث البيئية",
            "Consumer Cyclical": "تراجع الإنفاق الاستهلاكي في الركود",
            "Basic Materials": "تقلب أسعار المواد الخام",
        }
        if sector in sector_risks:
            risks.append(sector_risks[sector])
        return risks

    def _get_financial_risks(self, info) -> list:
        risks = []
        debt = info.get("totalDebt", 0) or 0
        ebitda = info.get("ebitda") or 1
        nd_ebitda = debt / ebitda if ebitda else None
        if nd_ebitda and nd_ebitda > 3:
            risks.append(f"مستوى دين مرتفع: {nd_ebitda:.1f}x EBITDA")
        if info.get("currentRatio") and info.get("currentRatio") < 1.0:
            risks.append(f"سيولة ضعيفة: نسبة جارية = {info.get('currentRatio'):.2f}")
        if not risks:
            risks.append("المخاطر المالية في حدود المقبول حالياً")
        return risks

    def _get_sectoral_risks(self, sector) -> list:
        risks_map = {
            "Technology": ["تشبع السوق", "المنافسة الشديدة من كبار التقنية", "تراجع الإنفاق على التكنولوجيا"],
            "Energy": ["التحول للطاقة النظيفة", "تذبذب الطلب العالمي", "السياسات المناخية"],
            "Financial Services": ["رفع الفائدة يضغط على الطلب", "جودة الأصول في الركود", "المنافسة الرقمية"],
            "Healthcare": ["انتهاء براءات الاختراع", "منافسة الأدوية الجنيسة", "ضغوط تسعير الحكومات"],
        }
        return risks_map.get(sector, ["مخاطر قطاعية عامة: تراجع الطلب، منافسة متزايدة"])

    def _get_regulatory_risks(self, sector) -> list:
        risks_map = {
            "Technology": ["قوانين مكافحة الاحتكار", "تنظيم البيانات (GDPR)", "الضرائب الرقمية"],
            "Financial Services": ["متطلبات رأس المال البازل", "قوانين حماية المستهلك", "مكافحة غسيل الأموال"],
            "Energy": ["قوانين الانبعاثات", "رسوم الكربون", "قيود التصدير"],
            "Healthcare": ["موافقات FDA/EMA", "تنظيم الأسعار", "المسؤوليات القانونية"],
        }
        return risks_map.get(sector, ["مخاطر تنظيمية عامة: تغييرات قانونية محتملة"])

    # ─────────────────────────────────────────────
    # SECTION 13: CATALYSTS
    # ─────────────────────────────────────────────

    def section13_catalysts(self) -> dict:
        info = self.info
        sector = info.get("sector", "")

        general_catalysts = [
            "نتائج ربعية أفضل من التوقعات",
            "تحسن الهوامش التشغيلية",
            "تخفيض الدين أو زيادة التدفق النقدي",
        ]

        sector_catalysts = self._get_sector_catalysts(sector)

        return {
            "general_catalysts": general_catalysts,
            "sector_catalysts": sector_catalysts,
            "next_12m_watch": [
                "نتائج الأرباح الفصلية القادمة",
                "تحديثات الإدارة بشأن التوجيهات",
                "الصفقات أو التوسعات المُعلنة",
            ],
        }

    def _get_sector_catalysts(self, sector) -> list:
        cats = {
            "Technology": ["إطلاق منتج جديد أو ميزة AI", "توسع السحابة/الاشتراكات", "استحواذ استراتيجي"],
            "Energy": ["ارتفاع أسعار النفط", "مشاريع إنتاج جديدة", "صفقات LNG"],
            "Financial Services": ["رفع الفائدة يحسن هامش الفائدة", "تحسن جودة الأصول", "توسع جغرافي"],
            "Healthcare": ["موافقة على دواء جديد", "نتائج تجارب سريرية إيجابية", "شراكة استراتيجية"],
            "Basic Materials": ["ارتفاع أسعار المعادن", "عقود طويلة جديدة", "توسع طاقة إنتاجية"],
            "Consumer Cyclical": ["موسم مبيعات قوي", "توسع جغرافي", "إطلاق متجر/منصة جديدة"],
        }
        return cats.get(sector, ["محفزات قطاعية متنوعة"])

    # ─────────────────────────────────────────────
    # SECTION 14: PORTFOLIO MANAGER STRATEGY
    # ─────────────────────────────────────────────

    def section14_pm_strategy(self) -> dict:
        info = self.info
        current_price = info.get("currentPrice") or info.get("regularMarketPrice")
        s7 = self.section7_financial_bottom()

        bottom = s7.get("financial_bottom")
        fair = s7.get("fair_value_zone")
        overvalued = s7.get("overvalued_zone")
        price_52w_low = s7.get("price_52w_low")

        entry_zone = None
        accumulation_zone = None
        if bottom and fair:
            entry_zone = f"${bottom:.2f} - ${fair*0.90:.2f}"
            accumulation_zone = f"${bottom*0.90:.2f} - ${bottom:.2f}"
        elif price_52w_low:
            entry_zone = f"${price_52w_low:.2f} - ${price_52w_low*1.10:.2f}"

        exit_triggers = [
            "تراجع الهامش التشغيلي لأكثر من 3 نقاط متتالية",
            "ارتفاع الدين/EBITDA فوق 4x",
            "تراجع الإيرادات YoY لربعين متتاليين",
        ]

        add_triggers = [
            "نتائج فصلية أفضل من التوقعات",
            "تخفيض الدين بشكل ملحوظ",
            "إعلان توسع استراتيجي",
        ]

        kill_switches = [
            "تراجع الهامش EBITDA تحت حد حرج",
            "مشاكل محاسبية أو تدقيق خاص",
            "تغيير مفاجئ في الإدارة مع تراجع النتائج",
        ]

        return {
            "current_price": current_price,
            "entry_zone": entry_zone,
            "accumulation_zone": accumulation_zone,
            "exit_triggers": exit_triggers,
            "add_position_triggers": add_triggers,
            "kill_switches": kill_switches,
            "next_quarter_watch": [
                "الإيرادات vs التوقعات",
                "الهامش التشغيلي",
                "توجيهات الإدارة للسنة الكاملة",
            ],
        }

    # ─────────────────────────────────────────────
    # SECTION 15: COMPANY vs STOCK SCORE
    # ─────────────────────────────────────────────

    def section15_dual_score(self) -> dict:
        info = self.info

        # جودة الشركة تشغيلياً /10
        biz_score = 5.0
        if info.get("returnOnEquity") and info.get("returnOnEquity") > 0.20: biz_score += 1.0
        if info.get("operatingMargins") and info.get("operatingMargins") > 0.15: biz_score += 1.0
        if info.get("revenueGrowth") and info.get("revenueGrowth") > 0.10: biz_score += 1.0
        if info.get("freeCashflow") and info.get("freeCashflow") > 0: biz_score += 1.0
        if info.get("debtToEquity") and info.get("debtToEquity") < 1.0: biz_score += 0.5
        biz_score = min(biz_score, 10.0)

        # جاذبية السعر /10
        price_score = 5.0
        pe = info.get("trailingPE")
        sector = info.get("sector", "")
        avgs = self._get_sector_averages(sector)
        if pe and avgs.get("pe"):
            if pe < avgs["pe"] * 0.8: price_score += 2.0
            elif pe < avgs["pe"]: price_score += 1.0
            elif pe > avgs["pe"] * 1.3: price_score -= 1.5
        ev_ebitda = info.get("enterpriseToEbitda")
        if ev_ebitda and avgs.get("ev_ebitda"):
            if ev_ebitda < avgs["ev_ebitda"] * 0.8: price_score += 1.5
            elif ev_ebitda > avgs["ev_ebitda"] * 1.2: price_score -= 1.0
        fcf = info.get("freeCashflow")
        mkt = info.get("marketCap")
        if fcf and mkt and mkt > 0:
            fcf_y = fcf / mkt
            if fcf_y > 0.05: price_score += 1.0
        price_score = max(0.0, min(price_score, 10.0))

        # تشخيص المشكلة
        if biz_score >= 7 and price_score >= 7:
            diagnosis = "الشركة ممتازة والسعر جذاب — فرصة نادرة"
        elif biz_score >= 7 and price_score < 5:
            diagnosis = "المشكلة في السعر لا الشركة — انتظر تراجعاً"
        elif biz_score < 5 and price_score >= 7:
            diagnosis = "السعر رخيص لكن الشركة ضعيفة — تحقق من الأسباب"
        elif biz_score < 5 and price_score < 5:
            diagnosis = "مشكلة في الشركة والسعر معاً — تجنب"
        else:
            diagnosis = "تقييم متوسط — يحتاج مراقبة إضافية"

        return {
            "business_quality_score": round(biz_score, 1),
            "price_attractiveness_score": round(price_score, 1),
            "diagnosis": diagnosis,
        }

    # ─────────────────────────────────────────────
    # SECTION 16: FINAL SCORE 100
    # ─────────────────────────────────────────────

    def section16_final_score(self) -> dict:
        info = self.info

        # 30% جودة الأرباح والتدفقات
        cf_score = 0
        op_cf = info.get("operatingCashflow")
        net_income = info.get("netIncomeToCommon")
        if op_cf and net_income and net_income != 0:
            ratio = op_cf / abs(net_income)
            cf_score = min(ratio * 25, 30)
        else:
            cf_score = 15  # افتراضي

        # 25% النمو التشغيلي
        growth_score = 0
        rev_g = info.get("revenueGrowth") or 0
        earn_g = info.get("earningsGrowth") or 0
        if rev_g > 0.20: growth_score = 25
        elif rev_g > 0.10: growth_score = 20
        elif rev_g > 0.05: growth_score = 15
        elif rev_g > 0: growth_score = 10
        else: growth_score = 5

        # 20% الميزانية والدين
        debt_score = 10
        debt = info.get("totalDebt", 0) or 0
        cash = info.get("totalCash", 0) or 0
        ebitda = info.get("ebitda") or 1
        nd = debt - cash
        nd_ebitda = nd / abs(ebitda) if ebitda else 5
        if nd_ebitda <= 0: debt_score = 20
        elif nd_ebitda <= 1: debt_score = 18
        elif nd_ebitda <= 2: debt_score = 15
        elif nd_ebitda <= 3: debt_score = 10
        else: debt_score = 5

        # 15% التقييم
        val_score = 8
        pe = info.get("trailingPE")
        sector = info.get("sector", "")
        avgs = self._get_sector_averages(sector)
        if pe and avgs.get("pe"):
            if pe < avgs["pe"] * 0.75: val_score = 15
            elif pe < avgs["pe"]: val_score = 12
            elif pe < avgs["pe"] * 1.25: val_score = 8
            else: val_score = 4

        # 10% المحفزات والمخاطر
        catalyst_score = 5  # افتراضي وسط

        total = cf_score + growth_score + debt_score + val_score + catalyst_score

        return {
            "earnings_cf_score": round(cf_score, 1),
            "growth_score": round(growth_score, 1),
            "balance_sheet_score": round(debt_score, 1),
            "valuation_score": round(val_score, 1),
            "catalyst_score": round(catalyst_score, 1),
            "total_score": round(total, 1),
            "grade": self._score_to_grade(total),
        }

    def _score_to_grade(self, score) -> str:
        if score >= 80: return "A - ممتاز"
        elif score >= 65: return "B - جيد"
        elif score >= 50: return "C - متوسط"
        elif score >= 35: return "D - ضعيف"
        else: return "F - تجنب"

    # ─────────────────────────────────────────────
    # SECTION 17: FAILURE CONDITIONS
    # ─────────────────────────────────────────────

    def section17_failure_conditions(self) -> dict:
        info = self.info
        sector = info.get("sector", "")
        ebitda_margin = self._calc_ebitda_margin(info)

        # حدود حرجة بناءً على القطاع
        min_ebitda_margin = 0.10  # افتراضي
        max_nd_ebitda = 4.0
        min_rev_growth = -0.05

        if sector in ["Technology", "Consumer Defensive"]:
            min_ebitda_margin = 0.15
            max_nd_ebitda = 3.0
        elif sector in ["Energy", "Basic Materials"]:
            min_ebitda_margin = 0.08
            max_nd_ebitda = 3.5
        elif sector in ["Financial Services"]:
            min_ebitda_margin = 0.20
            max_nd_ebitda = None

        current_nd_ebitda = self._calc_nd_ebitda(info)
        current_rev_growth = info.get("revenueGrowth") or 0

        # هل انتُهك أي شرط؟
        violations = []
        if ebitda_margin is not None and ebitda_margin < min_ebitda_margin:
            violations.append(f"تحذير: هامش EBITDA الحالي {ebitda_margin*100:.1f}% أدنى من الحد الحرج {min_ebitda_margin*100:.0f}%")
        if current_nd_ebitda is not None and max_nd_ebitda and current_nd_ebitda > max_nd_ebitda:
            violations.append(f"تحذير: صافي الدين/EBITDA = {current_nd_ebitda:.1f}x يتجاوز الحد {max_nd_ebitda}x")
        if current_rev_growth < min_rev_growth:
            violations.append(f"تحذير: نمو الإيرادات = {current_rev_growth*100:.1f}% أدنى من الحد")

        return {
            "condition_1": f"هامش EBITDA يهبط تحت {min_ebitda_margin*100:.0f}%",
            "condition_2": f"صافي الدين / EBITDA يتجاوز {max_nd_ebitda}x" if max_nd_ebitda else "نسبة رأس المال الأساسي تهبط تحت الحد التنظيمي",
            "condition_3": f"نمو الإيرادات أقل من {min_rev_growth*100:.0f}% لربعين متتاليين",
            "current_violations": violations,
            "idea_failed": len(violations) >= 2,
        }

    # ─────────────────────────────────────────────
    # SECTION 18: FINAL DECISION
    # ─────────────────────────────────────────────

    def section18_final_decision(self) -> dict:
        s1 = self.section1_snapshot()
        s15 = self.section15_dual_score()
        s16 = self.section16_final_score()
        s17 = self.section17_failure_conditions()

        total_score = s16.get("total_score", 50)
        biz_score = s15.get("business_quality_score", 5)
        price_score = s15.get("price_attractiveness_score", 5)
        idea_failed = s17.get("idea_failed", False)

        # القرار
        if idea_failed:
            decision = "تجنب"
            reason = "الفكرة فشلت — تم انتهاك شروط الفشل"
        elif total_score >= 70 and price_score >= 6:
            decision = "شراء"
        elif total_score >= 55 or (biz_score >= 7 and price_score >= 5):
            decision = "مراقبة"
        else:
            decision = "تجنب"

        # 3 أسباب رقمية
        reasons = []
        info = self.info
        pe = info.get("trailingPE")
        rev_g = info.get("revenueGrowth")
        op_cf = info.get("operatingCashflow")
        net_income = info.get("netIncomeToCommon")
        nd_ebitda = self._calc_nd_ebitda(info)

        if pe: reasons.append(f"P/E = {pe:.1f}x")
        if rev_g: reasons.append(f"نمو الإيرادات = {rev_g*100:.1f}%")
        if nd_ebitda is not None: reasons.append(f"صافي الدين/EBITDA = {nd_ebitda:.1f}x")
        if op_cf and net_income and net_income != 0:
            ratio = op_cf / abs(net_income)
            reasons.append(f"جودة الأرباح (CF/NI) = {ratio:.2f}x")

        top_3_numbers = reasons[:3]

        verdict_map = {
            "شراء": f"الدرجة الكلية {total_score:.0f}/100 — الشركة تنمو، التقييم مقبول، التدفقات تدعم الأرباح",
            "مراقبة": f"الدرجة {total_score:.0f}/100 — قصة استثمارية جيدة لكن السعر أو البيانات تحتاج تأكيداً",
            "تجنب": f"الدرجة {total_score:.0f}/100 — مخاطر أعلى من العوائد المتوقعة أو انتهاك شروط الفشل",
        }

        return {
            "decision": decision,
            "reason": verdict_map.get(decision, ""),
            "top_3_numbers": top_3_numbers,
            "total_score": total_score,
        }

    # ─────────────────────────────────────────────
    # SECTION 19: FUND MANAGER TOOLS
    # ─────────────────────────────────────────────

    def section19_fund_tools(self) -> dict:
        info = self.info
        s8 = self.section8_valuation()

        peg = s8.get("peg_ratio")
        fcf_yield = s8.get("fcf_yield")
        roic = info.get("returnOnCapital") or info.get("returnOnAssets")
        roe = info.get("returnOnEquity")
        insider_pct = info.get("heldPercentInsiders")
        institution_pct = info.get("heldPercentInstitutions")
        op_margin = info.get("operatingMargins")
        gross_margin = info.get("grossMargins")
        net_margin = info.get("profitMargins")
        ev_ebitda = info.get("enterpriseToEbitda")

        # اتجاه الهوامش (مقارنة سنوية)
        margin_trend = "DATA NEEDED — يحتاج بيانات تاريخية"
        af = self.annual_fin
        if not af.empty and len(af.columns) >= 2:
            rev_0 = self._safe(af, "Total Revenue", 0)
            rev_1 = self._safe(af, "Total Revenue", 1)
            oi_0 = self._safe(af, "Operating Income", 0)
            oi_1 = self._safe(af, "Operating Income", 1)
            if all([rev_0, rev_1, oi_0, oi_1, rev_0 > 0, rev_1 > 0]):
                m0 = oi_0 / rev_0
                m1 = oi_1 / rev_1
                delta = m0 - m1
                margin_trend = f"{'تحسن' if delta > 0 else 'تراجع'} {abs(delta)*100:.1f} نقطة سنة على سنة"

        # PEG تقييم
        peg_verdict = "N/A"
        if peg:
            if peg < 0.8: peg_verdict = "رخيص جداً بالنسبة للنمو"
            elif peg < 1.2: peg_verdict = "عادل"
            elif peg < 2.0: peg_verdict = "غالٍ نسبياً"
            else: peg_verdict = "مبالغ في التقييم"

        # ROIC تقييم
        roic_verdict = "N/A"
        if roic:
            if roic > 0.20: roic_verdict = "ممتاز — الشركة تخلق قيمة"
            elif roic > 0.12: roic_verdict = "جيد"
            elif roic > 0.08: roic_verdict = "مقبول"
            else: roic_verdict = "ضعيف — قد يدمر القيمة"

        return {
            "peg_ratio": peg,
            "peg_verdict": peg_verdict,
            "fcf_yield": fcf_yield,
            "fcf_yield_pct": f"{fcf_yield*100:.2f}%" if fcf_yield else "N/A",
            "roic": roic,
            "roic_verdict": roic_verdict,
            "roe": roe,
            "ev_ebitda": ev_ebitda,
            "insider_ownership": insider_pct,
            "institutional_ownership": institution_pct,
            "gross_margin": gross_margin,
            "operating_margin": op_margin,
            "net_margin": net_margin,
            "margin_trend": margin_trend,
        }


# ─────────────────────────────────────────────
# Helper: جلب معلومات شركة بأمان
# ─────────────────────────────────────────────

def yf_safe_info(ticker: str) -> dict:
    try:
        t = yf.Ticker(ticker)
        return t.info or {}
    except Exception:
        return {}


import yfinance as yf
