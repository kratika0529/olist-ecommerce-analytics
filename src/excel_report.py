"""Excel report with live formulas and two what-if sheets whose inputs are clearly assumptions."""
from openpyxl import Workbook
from openpyxl.formatting.rule import DataBarRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from pipeline import ROOT

HEAD = PatternFill("solid", fgColor="1F3A5F")
INPUT = PatternFill("solid", fgColor="FFF2B3")
MONEY, PCT, INT = '"R$" #,##0', "0.0%", "#,##0"


def sheet(wb, title, headers, rows, formats=None, widths=None):
    ws = wb.create_sheet(title)
    ws.append(headers)
    for r in rows:
        ws.append(r)
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), HEAD
        c.alignment = Alignment(wrap_text=True, vertical="center")
    for i, h in enumerate(headers, 1):
        col = get_column_letter(i)
        ws.column_dimensions[col].width = (widths or {}).get(h, 18)
        for c in ws[col][1:]:
            if formats and h in formats:
                c.number_format = formats[h]
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def build(t):
    wb = Workbook()
    summary = wb.active
    summary.title = "Summary"

    m = t["monthly_kpis"]
    sheet(wb, "Monthly", ["Month", "Orders", "Revenue", "AOV", "Revenue MoM", "Late rate", "Avg review"],
          [[r.month.strftime("%Y-%m"), r.orders, r.revenue, f"=C{n}/B{n}", "" if n == 2 else f"=C{n}/C{n-1}-1",
            r.late_rate, r.avg_review] for n, r in enumerate(m.itertuples(), 2)],
          {"Orders": INT, "Revenue": MONEY, "AOV": MONEY, "Revenue MoM": PCT, "Late rate": PCT, "Avg review": "0.00"})
    last_m = len(m) + 1

    c = t["category_performance"]
    last_c = len(c) + 1
    ws = sheet(wb, "Categories", ["Category", "Revenue", "Share", "Items", "Freight / revenue", "Avg review",
                                  "Jan-Aug 2017", "Jan-Aug 2018", "YoY growth"],
               [[r.category, r.revenue, f"=B{n}/SUM($B$2:$B${last_c})", r.items, r.freight_ratio, r.avg_review,
                 r.rev_2017_ytd if r.rev_2017_ytd == r.rev_2017_ytd else 0,
                 r.rev_2018_ytd if r.rev_2018_ytd == r.rev_2018_ytd else 0,
                 f'=IF(G{n}>0,H{n}/G{n}-1,"n/a")'] for n, r in enumerate(c.itertuples(), 2)],
               {"Revenue": MONEY, "Share": PCT, "Items": INT, "Freight / revenue": PCT, "Avg review": "0.00",
                "Jan-Aug 2017": MONEY, "Jan-Aug 2018": MONEY, "YoY growth": PCT}, {"Category": 34})
    ws.conditional_formatting.add(f"B2:B{last_c}", DataBarRule(start_type="min", end_type="max", color="2A78D6"))

    s = t["state_performance"]
    sheet(wb, "States", ["State", "Orders", "Customers", "Revenue", "AOV", "Freight / revenue", "Delivery days",
                         "Late rate", "Avg review"],
          [[r.state, r.orders, r.customers, r.revenue, f"=D{n}/B{n}", r.freight_ratio, r.delivery_days,
            r.late_rate, r.avg_review] for n, r in enumerate(s.itertuples(), 2)],
          {"Orders": INT, "Customers": INT, "Revenue": MONEY, "AOV": MONEY, "Freight / revenue": PCT,
           "Delivery days": "0.0", "Late rate": PCT, "Avg review": "0.00"})

    g = t["segments"]
    end = len(g) + 1
    sheet(wb, "RFM segments", ["Segment", "Customers", "Customer share", "Revenue", "Revenue share",
                               "Spend per customer", "Avg recency (days)", "Suggested action"],
          [[r.segment, r.customers, f"=B{n}/SUM($B$2:$B${end})", r.revenue, f"=D{n}/SUM($D$2:$D${end})",
            f"=D{n}/B{n}", r.avg_recency, r.action] for n, r in enumerate(g.itertuples(), 2)],
          {"Customers": INT, "Customer share": PCT, "Revenue": MONEY, "Revenue share": PCT,
           "Spend per customer": MONEY, "Avg recency (days)": "0"}, {"Segment": 22, "Suggested action": 58})

    coh = t["cohorts"]
    heads = ["Cohort", "Customers"] + [f"Month +{k}" for k in range(1, 7)]
    sheet(wb, "Retention", heads, [[None if v != v else v for v in row] for row in coh.values.tolist()],
          {h: "0.00%" for h in heads[2:]})

    ws = sheet(wb, "Margin scenario", ["Category", "Revenue", "ASSUMED gross margin", "Scenario profit"],
               [[r.category, f"=Categories!B{n}", 0.25, f"=B{n}*C{n}"] for n, r in enumerate(c.itertuples(), 2)],
               {"Revenue": MONEY, "ASSUMED gross margin": PCT, "Scenario profit": MONEY},
               {"Category": 34, "ASSUMED gross margin": 24})
    for n in range(2, last_c + 1):
        ws.cell(n, 3).fill = INPUT
    ws["F2"] = "NOT ACTUAL PROFIT. The dataset has no costs. Yellow margins are placeholders: replace them."
    ws["F2"].font = Font(bold=True, color="B00020")
    ws["F3"], ws["G3"] = "Total scenario profit", f"=SUM(D2:D{last_c})"
    ws["G3"].number_format = MONEY
    ws.column_dimensions["F"].width, ws.column_dimensions["G"].width = 24, 18

    target = int(g.loc[g.segment == "Lapsed high-value", "customers"].iloc[0])
    aov = float(g.loc[g.segment == "Lapsed high-value", "avg_spend"].iloc[0])
    w = wb.create_sheet("Win-back calculator")
    rows = [("Win-back test sizing (yellow = assumption)", None, None),
            ("Lapsed high-value customers (from data)", target, INT), ("Past spend per customer in this segment (from data)", aov, MONEY),
            ("Share contacted", 0.2, PCT), ("Extra reactivation vs holdout", 0.01, PCT),
            ("Gross margin", 0.25, PCT), ("Cost per contact (R$)", 0.5, '"R$" #,##0.00'),
            ("Contacts", "=B2*B4", INT), ("Incremental orders", "=B8*B5", INT),
            ("Incremental revenue", "=B9*B3", MONEY), ("Campaign cost", "=B8*B7", MONEY),
            ("Net contribution", "=B10*B6-B11", MONEY), ("Break-even reactivation rate", "=B7/(B3*B6)", "0.00%")]
    for n, (label, value, fmt) in enumerate(rows, 1):
        w.cell(n, 1, label)
        if value is not None:
            w.cell(n, 2, value).number_format = fmt
        if 4 <= n <= 7:
            w.cell(n, 2).fill = INPUT
    w["A1"].font = Font(bold=True, size=13)
    w.column_dimensions["A"].width, w.column_dimensions["B"].width = 46, 18

    summary.column_dimensions["A"].width, summary.column_dimensions["B"].width = 40, 22
    summary["A1"] = "Olist E-commerce: delivered orders, Jan 2017 to Aug 2018"
    summary["A1"].font = Font(bold=True, size=14)
    items = [("Revenue (item price)", f"=SUM(Monthly!C2:C{last_m})", MONEY),
             ("Orders", f"=SUM(Monthly!B2:B{last_m})", INT), ("Average order value", "=B2/B3", MONEY),
             ("Customers", f"=SUM('RFM segments'!B2:B{end})", INT),
             ("Repeat purchase rate", t["repeat"]["repeat_rate"], "0.00%"),
             ("Late delivery rate", float(t["orders"].is_late.astype(float).mean()), PCT),
             ("Average review score", float(t["orders"].review_score.mean()), "0.00"),
             ("Revenue growth, Jan-Aug 2018 vs 2017", t["yoy"]["growth"], PCT)]
    for n, (label, value, fmt) in enumerate(items, 2):
        summary.cell(n, 1, label)
        summary.cell(n, 2, value).number_format = fmt
    summary["A11"] = "Profit is not reported: the source data contains no costs."
    for x in wb.worksheets:
        x.page_setup.orientation, x.page_setup.fitToWidth, x.page_setup.fitToHeight = "landscape", 1, 0
        x.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(ROOT / "reports" / "olist_business_report.xlsx")
