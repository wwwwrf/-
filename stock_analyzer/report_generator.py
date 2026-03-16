"""
مولد التقرير العربي الشامل
Generates the full Arabic analysis report using Rich for formatting
"""

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.rule import Rule
from rich.columns import Columns
from rich import box
from typing import Optional
import json


console = Console(width=120)


def fmt_num(v, unit="M", dec=2) -> str:
    if v is None: return "[dim]N/A[/dim]"
    try:
        f = float(v)
        if unit == "B": return f"[cyan]{f/1e9:,.{dec}f}B[/cyan]"
        elif unit == "M": return f"[cyan]{f/1e6:,.{dec}f}M[/cyan]"
        elif unit == "pct": return f"[{'green' if f >= 0 else 'red'}]{f*100:.{dec}f}%[/]"
        elif unit == "x": return f"[yellow]{f:.{dec}f}x[/yellow]"
        elif unit == "price": return f"[bold cyan]${f:,.2f}[/bold cyan]"
        else: return f"[white]{f:,.{dec}f}[/white]"
    except Exception:
        return "[dim]N/A[/dim]"


def safe_pct(v) -> str:
    if v is None: return "[dim]N/A[/dim]"
    try:
        f = float(v)
        color = "green" if f >= 0 else "red"
        return f"[{color}]{f*100:.1f}%[/]"
    except Exception:
        return "[dim]N/A[/dim]"


def safe_val(v, fmt=".2f", color="white") -> str:
    if v is None: return "[dim]N/A[/dim]"
    try:
        return f"[{color}]{float(v):{fmt}}[/]"
    except Exception:
        return "[dim]N/A[/dim]"


class ReportGenerator:

    def __init__(self, analyzer):
        self.analyzer = analyzer
        self.ticker = analyzer.ticker
        self.console = console

    def _section_header(self, num: int, title: str):
        self.console.print()
        self.console.rule(f"[bold yellow]{'─'*5} القسم {num}: {title} {'─'*5}[/bold yellow]", style="yellow")

    def _print_kv(self, key: str, value: str, indent: int = 2):
        pad = " " * indent
        self.console.print(f"{pad}[bold white]{key}:[/] {value}")

    # ═══════════════════════════════════════════════════════
    # HEADER
    # ═══════════════════════════════════════════════════════

    def print_header(self, s1: dict):
        self.console.print()
        title = Text(f"  تحليل سهم: {s1['name']} ({self.ticker})  ", style="bold white on blue", justify="center")
        self.console.print(Panel(title, box=box.DOUBLE_EDGE, border_style="blue"))

        info_table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
        info_table.add_column("Key", style="bold cyan", min_width=25)
        info_table.add_column("Value", style="white")
        info_table.add_row("القطاع", s1.get("sector", "N/A"))
        info_table.add_row("الصناعة", s1.get("industry", "N/A"))
        info_table.add_row("القيمة السوقية", fmt_num(s1.get("market_cap"), "B"))
        info_table.add_row("السعر الحالي", fmt_num(s1.get("current_price"), "price"))
        self.console.print(info_table)

    # ═══════════════════════════════════════════════════════
    # SECTION 1
    # ═══════════════════════════════════════════════════════

    def print_section1(self, s1: dict):
        self._section_header(1, "Snapshot سريع للشركة")

        t = Table(box=box.ROUNDED, show_header=True, header_style="bold magenta", padding=(0, 1))
        t.add_column("المؤشر", style="bold cyan", min_width=28)
        t.add_column("القيمة", min_width=20)
        t.add_column("التقييم", min_width=15)

        gm = s1.get("gross_margin")
        om = s1.get("op_margin")
        nm = s1.get("net_margin")
        nd = s1.get("net_debt")
        ocf = s1.get("op_cashflow")
        eq = s1.get("earnings_quality_ratio")
        pe = s1.get("pe")
        ev_e = s1.get("ev_ebitda")

        t.add_row("نموذج العمل", s1.get("business_model", "N/A"), "")
        t.add_row("مصادر الإيرادات", s1.get("revenue_sources", "N/A")[:50] + "...", "")
        t.add_row("الهامش الإجمالي", safe_pct(gm),
                  "[green]جيد[/]" if gm and gm > 0.40 else "[yellow]متوسط[/]" if gm and gm > 0.20 else "[red]ضعيف[/]" if gm else "N/A")
        t.add_row("الهامش التشغيلي", safe_pct(om),
                  "[green]قوي[/]" if om and om > 0.20 else "[yellow]مقبول[/]" if om and om > 0.10 else "[red]ضعيف[/]" if om else "N/A")
        t.add_row("هامش الربح الصافي", safe_pct(nm), "")
        t.add_row("صافي الدين", fmt_num(nd, "B"),
                  "[green]نقد صافي[/]" if nd and nd < 0 else "[yellow]دين معتدل[/]" if nd and nd < 5e9 else "[red]دين مرتفع[/]" if nd else "N/A")
        t.add_row("التدفق التشغيلي", fmt_num(ocf, "M"),
                  "[green]إيجابي[/]" if ocf and ocf > 0 else "[red]سلبي[/]" if ocf else "N/A")
        t.add_row("جودة الأرباح (CF/NI)", fmt_num(eq, "x"),
                  "[green]ممتاز[/]" if eq and eq >= 1.0 else "[yellow]جيد[/]" if eq and eq >= 0.85 else "[red]ضعيف[/]" if eq else "N/A")
        t.add_row("P/E", safe_val(pe, ".1f", "yellow"), "")
        t.add_row("EV/EBITDA", fmt_num(ev_e, "x"), "")

        self.console.print(t)

        # قرار مبدئي
        decision = s1.get("preliminary_decision", "مراقبة")
        color_map = {"شراء": "green", "مراقبة": "yellow", "تجنب": "red"}
        color = color_map.get(decision, "white")
        self.console.print(f"\n  القرار المبدئي: [bold {color}]◉ {decision}[/]")

        if s1.get("missing_data"):
            self.console.print(f"\n  [bold red]DATA NEEDED:[/] {', '.join(s1['missing_data'])}")

    # ═══════════════════════════════════════════════════════
    # SECTION 2
    # ═══════════════════════════════════════════════════════

    def print_section2(self, s2: dict):
        self._section_header(2, "تحليل آخر 12 ربع مالي")

        if "error" in s2:
            self.console.print(f"  [red]{s2['error']}[/]")
            return

        quarters = s2.get("quarters", [])
        revenues = s2.get("revenues", [])
        op_incomes = s2.get("op_incomes", [])
        op_margins = s2.get("op_margins", [])

        if quarters:
            t = Table(box=box.SIMPLE_HEAD, header_style="bold cyan", padding=(0, 1))
            t.add_column("الربع", style="bold white", min_width=12)
            t.add_column("الإيرادات (M)", min_width=14)
            t.add_column("الدخل التشغيلي (M)", min_width=18)
            t.add_column("الهامش التشغيلي", min_width=16)

            for i in range(min(12, len(quarters))):
                rev = fmt_num(revenues[i] if i < len(revenues) else None, "M", 0)
                oi = fmt_num(op_incomes[i] if i < len(op_incomes) else None, "M", 0)
                om = safe_pct(op_margins[i] if i < len(op_margins) else None)
                t.add_row(quarters[i], rev, oi, om)
            self.console.print(t)

        self._print_kv("متوسط نمو الإيرادات YoY", safe_pct(s2.get("avg_rev_growth")))
        self._print_kv("آخر نمو YoY", safe_pct(s2.get("latest_rev_growth")))
        self._print_kv("اتجاه الهامش", s2.get("margin_trend", "N/A"))
        self._print_kv("التوسع الجغرافي", s2.get("geo_expansion", "N/A"))
        self._print_kv("تأثير العملة", s2.get("currency_effect", "N/A"))

        self.console.print("\n  [bold]أسباب تغير الربحية:[/]")
        for reason in s2.get("profitability_reasons", []):
            self.console.print(f"    • {reason}")

    # ═══════════════════════════════════════════════════════
    # SECTION 3
    # ═══════════════════════════════════════════════════════

    def print_section3(self, s3: dict):
        self._section_header(3, "تحليل جودة الأرباح")

        t = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
        t.add_column("K", style="bold cyan", min_width=30)
        t.add_column("V", min_width=20)

        t.add_row("صافي الربح", fmt_num(s3.get("net_income"), "M"))
        t.add_row("التدفق التشغيلي", fmt_num(s3.get("operating_cashflow"), "M"))
        t.add_row("التدفق النقدي الحر", fmt_num(s3.get("free_cashflow"), "M"))
        t.add_row("نسبة CF/NI", fmt_num(s3.get("cf_to_ni_ratio"), "x"))
        t.add_row("رأس المال العامل", fmt_num(s3.get("working_capital"), "M"))
        if s3.get("receivables_change") is not None:
            t.add_row("تغير المدينون YoY", safe_pct(s3.get("receivables_change")))
        if s3.get("inventory_change") is not None:
            t.add_row("تغير المخزون YoY", safe_pct(s3.get("inventory_change")))
        self.console.print(t)

        self.console.print("\n  [bold yellow]Red Flags (مرتبة حسب الخطورة):[/]")
        severity_colors = {"خطر عالي": "red", "خطر متوسط": "yellow", "خطر منخفض-متوسط": "dim yellow", "إيجابي": "green"}
        for level, msg in s3.get("red_flags", []):
            color = severity_colors.get(level, "white")
            self.console.print(f"    [{color}]■[/] [{color}]{level}:[/] {msg}")

        backed = s3.get("earnings_backed_by_cash")
        if backed is not None:
            verdict = "[green]نعم — الأرباح مدعومة نقدياً[/]" if backed else "[red]لا — الأرباح محاسبية في معظمها[/]"
            self.console.print(f"\n  الحكم النهائي: {verdict}")

    # ═══════════════════════════════════════════════════════
    # SECTION 4
    # ═══════════════════════════════════════════════════════

    def print_section4(self, s4: dict):
        self._section_header(4, "تحليل الميزانية والملاءة المالية")

        t = Table(box=box.ROUNDED, header_style="bold magenta", padding=(0, 1))
        t.add_column("المؤشر", style="bold cyan", min_width=30)
        t.add_column("القيمة", min_width=18)
        t.add_column("التقييم", min_width=20)

        nd = s4.get("net_debt", 0)
        nd_e = s4.get("net_debt_to_ebitda")
        cr = s4.get("current_ratio")
        qr = s4.get("quick_ratio")
        ic = s4.get("interest_coverage")
        d2a = s4.get("debt_to_assets")

        t.add_row("إجمالي الدين", fmt_num(s4.get("total_debt"), "B"), "")
        t.add_row("إجمالي النقد", fmt_num(s4.get("total_cash"), "B"), "")
        t.add_row("صافي الدين", fmt_num(nd, "B"),
                  "[green]نقد صافي ✓[/]" if nd < 0 else "[yellow]معتدل[/]" if 0 <= nd < 2e9 else "[red]مرتفع ✗[/]")
        t.add_row("EBITDA", fmt_num(s4.get("ebitda"), "B"), "")
        t.add_row("صافي الدين / EBITDA", fmt_num(nd_e, "x"),
                  "[green]< 1x ممتاز[/]" if nd_e and nd_e < 1 else "[yellow]< 2.5x مقبول[/]" if nd_e and nd_e < 2.5 else "[red]> 2.5x مقلق[/]" if nd_e else "")
        t.add_row("نسبة السيولة الجارية", safe_val(cr, ".2f", "white"),
                  "[green]> 1.5 جيد[/]" if cr and cr > 1.5 else "[yellow]1-1.5 مقبول[/]" if cr and cr >= 1 else "[red]< 1 خطر[/]" if cr else "")
        t.add_row("نسبة السيولة السريعة", safe_val(qr, ".2f", "white"), "")
        t.add_row("تغطية الفوائد", safe_val(ic, ".1f", "white"),
                  "[green]> 4x جيد[/]" if ic and ic > 4 else "[yellow]2-4x مقبول[/]" if ic and ic >= 2 else "[red]< 2x خطر[/]" if ic else "")
        t.add_row("الدين / الأصول", safe_pct(d2a), "")
        self.console.print(t)

        health = s4.get("debt_health", "N/A")
        health_color = "green" if "ممتاز" in health or "صحي" in health else "yellow" if "مقبول" in health else "red"
        self.console.print(f"\n  حكم الدين: [{health_color}]{health}[/]")
        self.console.print(f"  [dim]{s4.get('maturity_structure_note', '')}[/dim]")

    # ═══════════════════════════════════════════════════════
    # SECTION 5
    # ═══════════════════════════════════════════════════════

    def print_section5(self, s5: dict):
        self._section_header(5, "مقارنة بالمنافسين")

        companies = s5.get("companies", {})
        if not companies:
            self.console.print("  [red]DATA NEEDED: بيانات المنافسين غير متوفرة[/]")
            return

        t = Table(box=box.ROUNDED, header_style="bold magenta", padding=(0, 1))
        t.add_column("المؤشر", style="bold cyan", min_width=22)
        for ticker in companies:
            style = "bold green" if ticker == self.ticker else "white"
            t.add_column(ticker, style=style, min_width=12)

        def row(label, key, fmt_fn=None):
            vals = []
            for d in companies.values():
                v = d.get(key)
                if fmt_fn: vals.append(fmt_fn(v))
                else: vals.append(str(v) if v is not None else "[dim]N/A[/dim]")
            t.add_row(label, *vals)

        row("نمو الإيرادات", "revenue_growth", safe_pct)
        row("هامش EBITDA", "ebitda_margin", safe_pct)
        row("ROE", "roe", safe_pct)
        row("ROIC", "roic", safe_pct)
        row("صافي الدين / EBITDA", "net_debt_ebitda", lambda v: fmt_num(v, "x"))
        row("دوران الأصول", "asset_turnover", lambda v: safe_val(v, ".2f"))
        row("P/E", "pe", lambda v: safe_val(v, ".1f"))
        row("P/B", "pb", lambda v: safe_val(v, ".2f"))
        row("EV/EBITDA", "ev_ebitda", lambda v: safe_val(v, ".1f"))
        self.console.print(t)

        self._print_kv("الأفضل تشغيلياً", f"[green]{s5.get('best_operational', 'N/A')}[/]")
        self._print_kv("الأفضل سعرياً", f"[green]{s5.get('best_valuation', 'N/A')}[/]")
        self._print_kv(f"ترتيب {self.ticker}", s5.get("main_ticker_rank", "N/A"))

    # ═══════════════════════════════════════════════════════
    # SECTION 6
    # ═══════════════════════════════════════════════════════

    def print_section6(self, s6: dict):
        self._section_header(6, "تحليل المحركات الاقتصادية")

        self._print_kv("القطاع", s6.get("sector", "N/A"))
        self._print_kv("الهامش الإجمالي الحالي", safe_pct(s6.get("gross_margin")))

        self.console.print("\n  [bold]المحركات الرئيسية:[/]")
        for i, d in enumerate(s6.get("key_drivers", []), 1):
            self.console.print(f"    {i}. {d}")

        self.console.print(f"\n  [bold yellow]المحرك الذي يحدد 80% من الربحية:[/]")
        self.console.print(f"    [bold cyan]◈ {s6.get('primary_driver_80pct', 'N/A')}[/]")
        self.console.print(f"\n  [dim]{s6.get('operating_leverage_note', '')}[/dim]")

    # ═══════════════════════════════════════════════════════
    # SECTION 7
    # ═══════════════════════════════════════════════════════

    def print_section7(self, s7: dict):
        self._section_header(7, "تحليل القاع المالي الحقيقي")

        cp = s7.get("current_price")
        bot = s7.get("financial_bottom")
        fair = s7.get("fair_value_zone")
        over = s7.get("overvalued_zone")

        t = Table(box=box.SIMPLE, show_header=False, padding=(0, 3))
        t.add_column("K", style="bold cyan", min_width=30)
        t.add_column("V", min_width=18)

        t.add_row("السعر الحالي", fmt_num(cp, "price"))
        t.add_row("52 أسبوع - أدنى", fmt_num(s7.get("price_52w_low"), "price"))
        t.add_row("52 أسبوع - أعلى", fmt_num(s7.get("price_52w_high"), "price"))
        t.add_row("EPS (ربحية السهم)", safe_val(s7.get("eps"), ".2f"))
        t.add_row("القيمة الدفترية / سهم", safe_val(s7.get("book_value"), ".2f"))
        t.add_row("", "")
        t.add_row("[bold red]◉ القاع المالي[/]", fmt_num(bot, "price") if bot else "[red]N/A[/]")
        t.add_row("[bold green]◉ منطقة القيمة العادلة[/]", fmt_num(fair, "price") if fair else "[yellow]N/A[/]")
        t.add_row("[bold yellow]◉ منطقة المبالغة في التقييم[/]", fmt_num(over, "price") if over else "[dim]N/A[/dim]")
        self.console.print(t)

        # موقع السعر الحالي
        if cp and bot and fair and over:
            if cp <= bot:
                self.console.print(f"  [bold green]▼ السعر أقل من القاع المالي — فرصة نادرة جداً[/]")
            elif cp <= fair:
                self.console.print(f"  [bold green]● السعر في منطقة القيمة العادلة أو أدناها[/]")
            elif cp <= over:
                self.console.print(f"  [bold yellow]◔ السعر فوق القيمة العادلة — تداول بعلاوة معقولة[/]")
            else:
                self.console.print(f"  [bold red]▲ السعر في منطقة المبالغة[/]")

        self.console.print(f"\n  [dim]ملاحظة: {s7.get('note', '')}[/dim]")

    # ═══════════════════════════════════════════════════════
    # SECTION 8
    # ═══════════════════════════════════════════════════════

    def print_section8(self, s8: dict):
        self._section_header(8, "تحليل التقييم المتقدم")

        avgs = s8.get("sector_averages", {})

        t = Table(box=box.ROUNDED, header_style="bold magenta", padding=(0, 1))
        t.add_column("مقياس التقييم", style="bold cyan", min_width=22)
        t.add_column("القيمة الحالية", min_width=16)
        t.add_column("متوسط القطاع", min_width=16)
        t.add_column("التقييم", min_width=18)

        pe = s8.get("pe")
        ev_e = s8.get("ev_ebitda")
        pb = s8.get("pb")
        peg = s8.get("peg_ratio")
        fcfy = s8.get("fcf_yield")

        def cmp_verdict(val, avg, lower_better=True):
            if val is None or avg is None: return ""
            ratio = val / avg
            if lower_better:
                if ratio < 0.85: return "[green]رخيص[/]"
                elif ratio < 1.15: return "[yellow]عادل[/]"
                else: return "[red]غالٍ[/]"
            else:
                if ratio > 1.15: return "[green]جيد[/]"
                elif ratio > 0.85: return "[yellow]عادل[/]"
                else: return "[red]ضعيف[/]"

        t.add_row("P/E", safe_val(pe, ".1f"), safe_val(avgs.get("pe"), ".0f"), cmp_verdict(pe, avgs.get("pe")))
        t.add_row("EV/EBITDA", fmt_num(ev_e, "x"), safe_val(avgs.get("ev_ebitda"), ".0f"), cmp_verdict(ev_e, avgs.get("ev_ebitda")))
        t.add_row("P/B", safe_val(pb, ".2f"), safe_val(avgs.get("pb"), ".1f"), cmp_verdict(pb, avgs.get("pb")))
        t.add_row("PEG Ratio", safe_val(peg, ".2f"), "[dim]< 1.0 رخيص[/dim]",
                  "[green]رخيص نسبة للنمو[/]" if peg and peg < 1.0 else "[yellow]عادل[/]" if peg and peg < 2 else "[red]غالٍ[/]" if peg else "")
        t.add_row("FCF Yield", safe_pct(fcfy), "[dim]> 5% جيد[/dim]",
                  "[green]جذاب[/]" if fcfy and fcfy > 0.05 else "[yellow]مقبول[/]" if fcfy and fcfy > 0.02 else "[red]منخفض[/]" if fcfy else "")
        self.console.print(t)

        self.console.print(f"\n  حكم التقييم: [bold]{s8.get('valuation_verdict', 'N/A')}[/]")
        self.console.print(f"  [dim]{s8.get('historical_avg_note', '')}[/dim]")

    # ═══════════════════════════════════════════════════════
    # SECTION 9
    # ═══════════════════════════════════════════════════════

    def print_section9(self, s9: dict):
        self._section_header(9, "تحليل التدفقات النقدية")

        t = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
        t.add_column("K", style="bold cyan", min_width=30)
        t.add_column("V", min_width=20)

        t.add_row("التدفق التشغيلي", fmt_num(s9.get("operating_cashflow"), "M"))
        t.add_row("التدفق النقدي الحر (FCF)", fmt_num(s9.get("free_cashflow"), "M"))
        t.add_row("النفقات الرأسمالية (CapEx)", fmt_num(s9.get("capex"), "M"))
        t.add_row("صافي الربح", fmt_num(s9.get("net_income"), "M"))
        t.add_row("نسبة تحويل الأرباح (CF/NI)", fmt_num(s9.get("conversion_ratio"), "x"))
        t.add_row("FCF Yield", safe_pct(s9.get("fcf_yield")))
        self.console.print(t)

        verdict = s9.get("verdict", "N/A")
        color = "green" if "بقوة" in verdict or "مدعومة نقدياً" == verdict.strip() else "yellow" if "جزئياً" in verdict else "red"
        self.console.print(f"\n  الحكم: [{color}]{verdict}[/]")

    # ═══════════════════════════════════════════════════════
    # SECTION 10
    # ═══════════════════════════════════════════════════════

    def print_section10(self, s10: dict):
        self._section_header(10, "سيناريوهات السنة القادمة")

        if "error" in s10:
            self.console.print(f"  [red]{s10['error']}[/]")
            self.console.print(f"  [dim]البيانات الناقصة: {', '.join(s10.get('missing', []))}[/dim]")
            return

        self.console.print(f"  السعر الحالي: {fmt_num(s10.get('current_price'), 'price')}  |  "
                           f"EPS الحالي: {safe_val(s10.get('current_eps'), '.2f')}  |  "
                           f"P/E الحالي: {safe_val(s10.get('current_pe'), '.1f')}")

        scenarios = s10.get("scenarios", {})
        t = Table(box=box.ROUNDED, header_style="bold magenta", padding=(0, 1))
        t.add_column("السيناريو", style="bold", min_width=14)
        t.add_column("الإيرادات", min_width=14)
        t.add_column("هامش تشغيلي", min_width=14)
        t.add_column("صافي ربح", min_width=14)
        t.add_column("EPS", min_width=10)
        t.add_column("P/E", min_width=8)
        t.add_column("السعر العادل", min_width=14)
        t.add_column("المحفز", min_width=35)

        scenario_colors = {"Bull": "bold green", "Base": "bold yellow", "Bear": "bold red"}
        for key, label in [("bull", "Bull ◉"), ("base", "Base ●"), ("bear", "Bear ▼")]:
            sc = scenarios.get(key, {})
            color = list(scenario_colors.values())[list(scenario_colors.keys()).index(key.capitalize())]
            t.add_row(
                f"[{color}]{label}[/]",
                fmt_num(sc.get("revenue"), "B", 1),
                safe_pct(sc.get("op_margin")),
                fmt_num(sc.get("net_income"), "M", 0),
                safe_val(sc.get("eps"), ".2f"),
                safe_val(sc.get("pe"), ".1f"),
                fmt_num(sc.get("fair_price"), "price"),
                sc.get("trigger", ""),
            )
        self.console.print(t)

    # ═══════════════════════════════════════════════════════
    # SECTION 11
    # ═══════════════════════════════════════════════════════

    def print_section11(self, s11: dict):
        self._section_header(11, "تحليل الحساسية")

        rev_sens = s11.get("revenue_sensitivity")
        if rev_sens:
            self.console.print("  [bold]حساسية صافي الربح لتغير الإيرادات:[/]")
            t = Table(box=box.SIMPLE_HEAD, header_style="bold cyan", padding=(0, 1))
            t.add_column("تغير الإيرادات", style="bold white", min_width=18)
            t.add_column("صافي الربح المتوقع (M)", min_width=22)
            for chg, ni in rev_sens.items():
                color = "green" if "+" in chg else "red" if chg != "+0%" else "yellow"
                t.add_row(f"[{color}]{chg}[/]", fmt_num(ni, "M", 0))
            self.console.print(t)

        self.console.print()
        self._print_kv("نقطة التحول إلى خسارة (الإيرادات)", safe_pct(s11.get("breakeven_revenue_growth")))
        self._print_kv("صافي دين خطر الإفلاس", fmt_num(s11.get("debt_danger_net_debt"), "B"))
        self._print_kv("نقطة المبالغة في التقييم", s11.get("overvaluation_trigger", "N/A"))

    # ═══════════════════════════════════════════════════════
    # SECTION 12
    # ═══════════════════════════════════════════════════════

    def print_section12(self, s12: dict):
        self._section_header(12, "تحليل المخاطر")

        risk_sections = [
            ("تشغيلية", "operational_risks", "yellow"),
            ("مالية", "financial_risks", "red"),
            ("قطاعية", "sectoral_risks", "magenta"),
            ("تنظيمية", "regulatory_risks", "blue"),
        ]
        for label, key, color in risk_sections:
            self.console.print(f"\n  [bold {color}]■ مخاطر {label}:[/]")
            for r in s12.get(key, []):
                self.console.print(f"    • {r}")

    # ═══════════════════════════════════════════════════════
    # SECTION 13
    # ═══════════════════════════════════════════════════════

    def print_section13(self, s13: dict):
        self._section_header(13, "تحليل المحفزات")

        self.console.print("  [bold green]◈ محفزات عامة:[/]")
        for c in s13.get("general_catalysts", []):
            self.console.print(f"    • {c}")

        self.console.print("\n  [bold green]◈ محفزات قطاعية:[/]")
        for c in s13.get("sector_catalysts", []):
            self.console.print(f"    • {c}")

        self.console.print("\n  [bold yellow]◈ ما يجب مراقبته خلال 12 شهر:[/]")
        for c in s13.get("next_12m_watch", []):
            self.console.print(f"    → {c}")

    # ═══════════════════════════════════════════════════════
    # SECTION 14
    # ═══════════════════════════════════════════════════════

    def print_section14(self, s14: dict):
        self._section_header(14, "استراتيجية مدير المحفظة")

        self._print_kv("السعر الحالي", fmt_num(s14.get("current_price"), "price"))
        self._print_kv("منطقة الدخول", f"[green]{s14.get('entry_zone', 'N/A')}[/]")
        self._print_kv("منطقة التجميع", f"[cyan]{s14.get('accumulation_zone', 'N/A')}[/]")

        self.console.print("\n  [bold green]محفزات زيادة المركز:[/]")
        for t in s14.get("add_position_triggers", []):
            self.console.print(f"    ✓ {t}")

        self.console.print("\n  [bold red]محفزات الخروج:[/]")
        for t in s14.get("exit_triggers", []):
            self.console.print(f"    ✗ {t}")

        self.console.print("\n  [bold yellow]نقاط إلغاء الفكرة (Kill Switches):[/]")
        for t in s14.get("kill_switches", []):
            self.console.print(f"    ⚠ {t}")

        self.console.print("\n  [bold]ما يجب مراقبته في نتائج الربع القادم:[/]")
        for t in s14.get("next_quarter_watch", []):
            self.console.print(f"    → {t}")

    # ═══════════════════════════════════════════════════════
    # SECTION 15
    # ═══════════════════════════════════════════════════════

    def print_section15(self, s15: dict):
        self._section_header(15, "تقييم الشركة مقابل السهم")

        biz = s15.get("business_quality_score", 0)
        price = s15.get("price_attractiveness_score", 0)

        biz_bar = "█" * int(biz) + "░" * (10 - int(biz))
        price_bar = "█" * int(price) + "░" * (10 - int(price))

        biz_color = "green" if biz >= 7 else "yellow" if biz >= 5 else "red"
        price_color = "green" if price >= 7 else "yellow" if price >= 5 else "red"

        self.console.print(f"\n  جودة النشاط التشغيلي:  [{biz_color}]{biz_bar}[/] {biz:.1f}/10")
        self.console.print(f"  جاذبية السهم سعرياً:   [{price_color}]{price_bar}[/] {price:.1f}/10")

        self.console.print(f"\n  التشخيص: [bold]{s15.get('diagnosis', 'N/A')}[/]")

    # ═══════════════════════════════════════════════════════
    # SECTION 16
    # ═══════════════════════════════════════════════════════

    def print_section16(self, s16: dict):
        self._section_header(16, "النتيجة الكلية من 100")

        total = s16.get("total_score", 0)
        grade = s16.get("grade", "")

        t = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
        t.add_column("K", style="bold cyan", min_width=35)
        t.add_column("V", min_width=12)
        t.add_column("Weight", min_width=10)

        t.add_row("جودة الأرباح والتدفقات", f"{s16.get('earnings_cf_score', 0):.1f}", "30%")
        t.add_row("النمو التشغيلي", f"{s16.get('growth_score', 0):.1f}", "25%")
        t.add_row("الميزانية والدين", f"{s16.get('balance_sheet_score', 0):.1f}", "20%")
        t.add_row("التقييم", f"{s16.get('valuation_score', 0):.1f}", "15%")
        t.add_row("المحفزات والمخاطر", f"{s16.get('catalyst_score', 0):.1f}", "10%")
        t.add_row("─────────────────────────────────────", "───────", "───────")
        t.add_row("[bold]المجموع[/]", f"[bold]{total:.1f}[/]", "[bold]100%[/]")
        self.console.print(t)

        score_color = "green" if total >= 70 else "yellow" if total >= 50 else "red"
        bar = "█" * int(total / 5) + "░" * (20 - int(total / 5))
        self.console.print(f"\n  [{score_color}]{bar}[/] [bold {score_color}]{total:.1f}/100[/]")
        self.console.print(f"  التقدير: [bold]{grade}[/]")

    # ═══════════════════════════════════════════════════════
    # SECTION 17
    # ═══════════════════════════════════════════════════════

    def print_section17(self, s17: dict):
        self._section_header(17, "شروط فشل الفكرة الاستثمارية")

        self.console.print("  [bold red]الشروط الثلاثة التي تُلغي الفكرة فورًا:[/]\n")
        self.console.print(f"  [bold]1.[/] {s17.get('condition_1', 'N/A')}")
        self.console.print(f"  [bold]2.[/] {s17.get('condition_2', 'N/A')}")
        self.console.print(f"  [bold]3.[/] {s17.get('condition_3', 'N/A')}")

        violations = s17.get("current_violations", [])
        if violations:
            self.console.print("\n  [bold yellow]⚠ انتهاكات حالية:[/]")
            for v in violations:
                self.console.print(f"    [red]• {v}[/]")
        else:
            self.console.print("\n  [bold green]✓ لا انتهاكات حالية لشروط الفشل[/]")

        if s17.get("idea_failed"):
            self.console.print("\n  [bold red on white]  ✗ الفكرة فشلت — تم انتهاك شرطين أو أكثر  [/]")

    # ═══════════════════════════════════════════════════════
    # SECTION 18
    # ═══════════════════════════════════════════════════════

    def print_section18(self, s18: dict):
        self._section_header(18, "القرار النهائي")

        decision = s18.get("decision", "مراقبة")
        color_map = {"شراء": "bold green", "مراقبة": "bold yellow", "تجنب": "bold red"}
        icon_map = {"شراء": "✅", "مراقبة": "👁", "تجنب": "❌"}
        color = color_map.get(decision, "bold white")
        icon = icon_map.get(decision, "•")

        self.console.print()
        self.console.print(Panel(
            f"[{color}]{icon}  القرار: {decision}  {icon}[/]\n\n"
            f"[white]{s18.get('reason', '')}[/]",
            box=box.DOUBLE_EDGE,
            border_style=color.split()[-1],
            padding=(1, 4),
        ))

        self.console.print("  [bold]أهم 3 أرقام بُني عليها القرار:[/]")
        for i, num in enumerate(s18.get("top_3_numbers", []), 1):
            self.console.print(f"    [bold cyan]{i}.[/] {num}")

    # ═══════════════════════════════════════════════════════
    # SECTION 19
    # ═══════════════════════════════════════════════════════

    def print_section19(self, s19: dict):
        self._section_header(19, "أدوات مدراء الصناديق")

        t = Table(box=box.ROUNDED, header_style="bold magenta", padding=(0, 1))
        t.add_column("الأداة", style="bold cyan", min_width=28)
        t.add_column("القيمة", min_width=16)
        t.add_column("التقييم", min_width=28)

        t.add_row("PEG Ratio", safe_val(s19.get("peg_ratio"), ".2f"), s19.get("peg_verdict", "N/A"))
        t.add_row("FCF Yield", safe_pct(s19.get("fcf_yield")), s19.get("fcf_yield_pct", "N/A"))
        t.add_row("ROIC", safe_pct(s19.get("roic")), s19.get("roic_verdict", "N/A"))
        t.add_row("ROE", safe_pct(s19.get("roe")), "")
        t.add_row("EV/EBITDA", fmt_num(s19.get("ev_ebitda"), "x"), "")
        t.add_row("ملكية الإدارة (Insider %)", safe_pct(s19.get("insider_ownership")),
                  "[green]جيد > 5%[/]" if s19.get("insider_ownership") and s19.get("insider_ownership") > 0.05 else "[dim]منخفض[/dim]")
        t.add_row("ملكية المؤسسات (Inst. %)", safe_pct(s19.get("institutional_ownership")), "")
        t.add_row("الهامش الإجمالي", safe_pct(s19.get("gross_margin")), "")
        t.add_row("الهامش التشغيلي", safe_pct(s19.get("operating_margin")), "")
        t.add_row("الهامش الصافي", safe_pct(s19.get("net_margin")), "")
        t.add_row("اتجاه الهوامش", s19.get("margin_trend", "N/A"), "")
        self.console.print(t)

    # ═══════════════════════════════════════════════════════
    # FULL REPORT
    # ═══════════════════════════════════════════════════════

    def generate_full_report(self):
        if not self.analyzer._loaded:
            self.analyzer.load_data()

        # تحميل كل الأقسام
        s1 = self.analyzer.section1_snapshot()
        s2 = self.analyzer.section2_quarterly_analysis()
        s3 = self.analyzer.section3_earnings_quality()
        s4 = self.analyzer.section4_balance_sheet()
        s5 = self.analyzer.section5_competitors()
        s6 = self.analyzer.section6_drivers()
        s7 = self.analyzer.section7_financial_bottom()
        s8 = self.analyzer.section8_valuation()
        s9 = self.analyzer.section9_cashflows()
        s10 = self.analyzer.section10_scenarios()
        s11 = self.analyzer.section11_sensitivity()
        s12 = self.analyzer.section12_risks()
        s13 = self.analyzer.section13_catalysts()
        s14 = self.analyzer.section14_pm_strategy()
        s15 = self.analyzer.section15_dual_score()
        s16 = self.analyzer.section16_final_score()
        s17 = self.analyzer.section17_failure_conditions()
        s18 = self.analyzer.section18_final_decision()
        s19 = self.analyzer.section19_fund_tools()

        # طباعة التقرير
        self.print_header(s1)
        self.print_section1(s1)
        self.print_section2(s2)
        self.print_section3(s3)
        self.print_section4(s4)
        self.print_section5(s5)
        self.print_section6(s6)
        self.print_section7(s7)
        self.print_section8(s8)
        self.print_section9(s9)
        self.print_section10(s10)
        self.print_section11(s11)
        self.print_section12(s12)
        self.print_section13(s13)
        self.print_section14(s14)
        self.print_section15(s15)
        self.print_section16(s16)
        self.print_section17(s17)
        self.print_section18(s18)
        self.print_section19(s19)

        self.console.print()
        self.console.rule("[dim]نهاية التقرير[/dim]", style="dim")
        self.console.print()

        return {
            "s1": s1, "s2": s2, "s3": s3, "s4": s4, "s5": s5,
            "s6": s6, "s7": s7, "s8": s8, "s9": s9, "s10": s10,
            "s11": s11, "s12": s12, "s13": s13, "s14": s14, "s15": s15,
            "s16": s16, "s17": s17, "s18": s18, "s19": s19,
        }
