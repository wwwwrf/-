#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║         محلل الأسهم المتقدم - Advanced Stock Analyzer           ║
║         نظام تحليل شامل وفق منهجية مدراء الصناديق               ║
╚══════════════════════════════════════════════════════════════════╝

الاستخدام:
    python main.py AAPL
    python main.py 2222.SR
    python main.py TSLA --sections 1,8,18
    python main.py MSFT --export report.json
"""

import sys
import argparse
import json
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich import box

console = Console(width=120)


def parse_args():
    parser = argparse.ArgumentParser(
        description="محلل الأسهم المتقدم — 19 قسماً تحليلياً وفق منهجية مدراء الصناديق",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
أمثلة:
  python main.py AAPL                    # تحليل كامل لسهم Apple
  python main.py 2222.SR                  # تحليل سهم أرامكو السعودية
  python main.py TSLA --sections 1,8,18  # أقسام محددة فقط
  python main.py MSFT --export msft.json # تصدير النتائج لملف JSON
  python main.py NVDA --no-competitors   # بدون تحليل المنافسين (أسرع)
        """,
    )
    parser.add_argument("ticker", type=str, help="رمز السهم (مثل: AAPL, TSLA, 2222.SR)")
    parser.add_argument(
        "--sections",
        type=str,
        default="all",
        help="أقسام محددة مفصولة بفاصلة (مثل: 1,8,18) أو 'all' للكل",
    )
    parser.add_argument(
        "--export",
        type=str,
        default=None,
        help="تصدير النتائج الخام إلى ملف JSON",
    )
    parser.add_argument(
        "--no-competitors",
        action="store_true",
        help="تخطي تحليل المنافسين (أسرع)",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="إخفاء رسائل التحميل",
    )
    return parser.parse_args()


def print_welcome():
    console.print()
    console.print(Panel(
        "[bold cyan]محلل الأسهم المتقدم[/bold cyan]\n"
        "[white]19 قسماً تحليلياً شاملاً وفق منهجية مدراء الصناديق[/white]\n\n"
        "[dim]يشمل: Snapshot | ربحية | جودة الأرباح | ميزانية | مقارنة | سيناريوهات | قرار نهائي[/dim]",
        box=box.DOUBLE_EDGE,
        border_style="cyan",
        padding=(1, 4),
    ))


def run_analysis(args):
    from stock_analyzer.analyzer import StockAnalyzer
    from stock_analyzer.report_generator import ReportGenerator

    ticker = args.ticker.strip().upper()

    # تحديد الأقسام المطلوبة
    if args.sections == "all":
        sections_to_run = list(range(1, 20))
    else:
        try:
            sections_to_run = [int(x.strip()) for x in args.sections.split(",")]
        except ValueError:
            console.print("[red]خطأ: الأقسام يجب أن تكون أرقاماً مفصولة بفاصلة (مثل: 1,8,18)[/]")
            sys.exit(1)

    # إنشاء المحلل
    analyzer = StockAnalyzer(ticker)

    if not args.quiet:
        console.print(f"\n  [bold]الرمز:[/] [cyan]{ticker}[/]")
        console.print(f"  [bold]الأقسام:[/] {'كل الأقسام (1-19)' if args.sections == 'all' else args.sections}")

    # تحميل البيانات
    analyzer.load_data()

    # التحقق من وجود بيانات أساسية
    if not analyzer.info or not analyzer.info.get("longName") and not analyzer.info.get("shortName"):
        console.print(f"\n  [bold red]⚠ تحذير:[/] لم يتم العثور على بيانات للرمز [bold]{ticker}[/]")
        console.print("  تأكد من صحة الرمز. أمثلة: AAPL, TSLA, 2222.SR, 1120.SR")
        console.print("  [dim]إذا كان السهم سعودياً أضف '.SR' للرمز (مثل: 2222.SR لأرامكو)[/dim]\n")
        if not analyzer.info:
            sys.exit(1)

    # توليد التقرير
    rpt = ReportGenerator(analyzer)

    if args.sections == "all":
        results = rpt.generate_full_report()
    else:
        # أقسام محددة فقط
        results = _run_specific_sections(analyzer, rpt, sections_to_run)

    # تصدير JSON إذا طُلب
    if args.export:
        _export_results(results, args.export)

    return results


def _run_specific_sections(analyzer, rpt, sections: list) -> dict:
    """تشغيل أقسام محددة فقط"""
    results = {}

    section_map = {
        1: (analyzer.section1_snapshot, rpt.print_section1),
        2: (analyzer.section2_quarterly_analysis, rpt.print_section2),
        3: (analyzer.section3_earnings_quality, rpt.print_section3),
        4: (analyzer.section4_balance_sheet, rpt.print_section4),
        5: (analyzer.section5_competitors, rpt.print_section5),
        6: (analyzer.section6_drivers, rpt.print_section6),
        7: (analyzer.section7_financial_bottom, rpt.print_section7),
        8: (analyzer.section8_valuation, rpt.print_section8),
        9: (analyzer.section9_cashflows, rpt.print_section9),
        10: (analyzer.section10_scenarios, rpt.print_section10),
        11: (analyzer.section11_sensitivity, rpt.print_section11),
        12: (analyzer.section12_risks, rpt.print_section12),
        13: (analyzer.section13_catalysts, rpt.print_section13),
        14: (analyzer.section14_pm_strategy, rpt.print_section14),
        15: (analyzer.section15_dual_score, rpt.print_section15),
        16: (analyzer.section16_final_score, rpt.print_section16),
        17: (analyzer.section17_failure_conditions, rpt.print_section17),
        18: (analyzer.section18_final_decision, rpt.print_section18),
        19: (analyzer.section19_fund_tools, rpt.print_section19),
    }

    # طباعة Header مرة واحدة
    s1_data = analyzer.section1_snapshot()
    rpt.print_header(s1_data)

    for sec_num in sorted(set(sections)):
        if sec_num not in section_map:
            console.print(f"  [yellow]القسم {sec_num} غير موجود (1-19 فقط)[/]")
            continue
        fetch_fn, print_fn = section_map[sec_num]
        data = fetch_fn()
        print_fn(data)
        results[f"s{sec_num}"] = data

    console.print()
    console.rule("[dim]نهاية التقرير[/dim]", style="dim")
    console.print()
    return results


def _export_results(results: dict, filepath: str):
    """تصدير النتائج لملف JSON"""

    def clean_for_json(obj):
        if isinstance(obj, dict):
            return {k: clean_for_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [clean_for_json(v) for v in obj]
        elif isinstance(obj, float):
            import math
            if math.isnan(obj) or math.isinf(obj):
                return None
            return obj
        else:
            return obj

    cleaned = clean_for_json(results)

    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, ensure_ascii=False, indent=2, default=str)

    console.print(f"\n  [bold green]✓ تم تصدير النتائج إلى:[/] [cyan]{filepath}[/]")


def main():
    args = parse_args()

    if not args.quiet:
        print_welcome()

    try:
        run_analysis(args)
    except KeyboardInterrupt:
        console.print("\n\n  [yellow]تم إيقاف التحليل بواسطة المستخدم.[/]")
        sys.exit(0)
    except ImportError as e:
        console.print(f"\n  [red]خطأ في الاستيراد:[/] {e}")
        console.print("  جرب تشغيل: [bold]pip install -r requirements.txt[/]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n  [red]خطأ غير متوقع:[/] {e}")
        import traceback
        if "--debug" in sys.argv:
            traceback.print_exc()
        else:
            console.print("  [dim]للمزيد من التفاصيل أضف --debug[/dim]")
        sys.exit(1)


if __name__ == "__main__":
    main()
