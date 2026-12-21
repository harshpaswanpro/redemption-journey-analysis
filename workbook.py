"""Excel dashboard with live formulas, so a manager can change an assumption and see the priorities move."""
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEAD, INPUT = PatternFill("solid", fgColor="1F4E8C"), PatternFill("solid", fgColor="FFF4CC")


def header(ws, row, names):
    for c, name in enumerate(names, 1):
        cell = ws.cell(row, c, name)
        cell.font, cell.fill = Font(bold=True, color="FFFFFF"), HEAD
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def widths(ws, sizes):
    for i, w in enumerate(sizes, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def build_workbook(path, weekly, fixes, names):
    wb = Workbook()
    dash, pri, data = wb.active, wb.create_sheet("Priorities"), wb.create_sheet("Weekly data")
    dash.title = "Dashboard"
    n = len(weekly)

    header(data, 1, ["Week", "Visits", "Chose a reward", "Redeemed", "Not enough points", "Out of stock", "OTP failed", "Completion %", "OTP failure %"])
    for r, row in enumerate(weekly.itertuples(index=False), 2):
        for c, v in enumerate(row, 1):
            data.cell(r, c, int(v))
        data.cell(r, 8, f"=D{r}/C{r}").number_format = "0.0%"
        data.cell(r, 9, f"=G{r}/(C{r}-E{r}-F{r})").number_format = "0.0%"
    widths(data, [8, 10, 12, 11, 13, 11, 11, 13, 13])
    data.freeze_panes = "A2"

    pri["A1"] = "Which fix comes first?"
    pri["A1"].font = Font(bold=True, size=14)
    pri["A2"] = "Change the yellow cells. They are my planning guesses, except the OTP recovery rate, which comes from the data."
    header(pri, 4, ["Fix", "Visits stopped (4 weeks)", "Would redeem after the fix", "Weeks of work", "Extra redemptions", "Per week of work", "Rank"])
    last = 4 + len(fixes)
    for r, x in enumerate(fixes.itertuples(), 5):
        pri.cell(r, 1, x.fix)
        pri.cell(r, 2, x.lost)
        pri.cell(r, 3, round(x.recover, 4)).number_format = "0%"
        pri.cell(r, 4, x.weeks)
        pri.cell(r, 5, f"=B{r}*C{r}").number_format = "#,##0"
        pri.cell(r, 6, f"=E{r}/D{r}").number_format = "#,##0"
        pri.cell(r, 7, f"=RANK(F{r},$F$5:$F${last})")
        pri.cell(r, 3).fill = pri.cell(r, 4).fill = INPUT
    widths(pri, [36, 16, 16, 12, 14, 14, 8])

    dash["A1"] = "Points redemption dashboard"
    dash["A1"].font = Font(bold=True, size=16)
    dash["A2"] = "Simulated data"
    header(dash, 4, ["Measure", "Latest 4 weeks", "4 weeks before", "Change"])
    a, b, c, d = n - 2, n + 1, n - 6, n - 3
    w = "'Weekly data'!"

    def total(col, lo, hi):
        return f"SUM({w}{col}{lo}:{col}{hi})"

    rows = [("Visits", lambda lo, hi: "=" + total("B", lo, hi), "#,##0"), ("Redemptions", lambda lo, hi: "=" + total("D", lo, hi), "#,##0"),
            ("Completed after choosing a reward", lambda lo, hi: f"={total('D', lo, hi)}/{total('C', lo, hi)}", "0.0%"),
            ("OTP attempts that fail", lambda lo, hi: f"={total('G', lo, hi)}/({total('C', lo, hi)}-{total('E', lo, hi)}-{total('F', lo, hi)})", "0.0%"),
            ("Chose a reward they could not afford", lambda lo, hi: f"={total('E', lo, hi)}/{total('C', lo, hi)}", "0.0%")]
    for r, (name, formula, fmt) in enumerate(rows, 5):
        dash.cell(r, 1, name)
        dash.cell(r, 2, formula(a, b)).number_format = fmt
        dash.cell(r, 3, formula(c, d)).number_format = fmt
        dash.cell(r, 4, f"=B{r}-C{r}" if "%" in fmt else f"=B{r}/C{r}-1").number_format = "+0.0%;-0.0%"
    dash["A11"] = "For the first two rows, change is relative. For the rest, it is in percentage points."
    dash["A13"] = "Do first"
    dash["B13"] = f"=INDEX(Priorities!A5:A{last},MATCH(1,Priorities!G5:G{last},0))"
    dash["A13"].font = dash["B13"].font = Font(bold=True, size=12)
    widths(dash, [38, 16, 16, 12])
    for i, (col, title) in enumerate(((8, "Completed after choosing a reward"), (9, "OTP attempts that fail"))):
        ch = LineChart()
        ch.title, ch.height, ch.width, ch.legend = title, 7, 13, None
        ch.add_data(Reference(data, min_col=col, min_row=2, max_row=n + 1))
        ch.set_categories(Reference(data, min_col=1, min_row=2, max_row=n + 1))
        ch.y_axis.number_format, ch.x_axis.title = "0%", "Week"
        ch.x_axis.delete = ch.y_axis.delete = False
        ch.varyColors, ch.title.overlay, ch.x_axis.title.overlay = False, False, False
        ch.series[0].smooth, ch.series[0].graphicalProperties.line.solidFill = False, "257DE0"
        ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=LineProperties(solidFill="E7E7E7"))
        dash.add_chart(ch, "A15" if i == 0 else "D15")
    dash.page_setup.orientation, dash.page_setup.fitToHeight, dash.sheet_properties.pageSetUpPr.fitToPage = "landscape", 1, True
    wb.save(path)
