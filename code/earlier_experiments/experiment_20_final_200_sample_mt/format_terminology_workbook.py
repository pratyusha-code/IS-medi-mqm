"""Create a compact meeting view while retaining the underlying results."""
from collections import Counter
from copy import copy
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


path = Path(__file__).resolve().parents[1] / "results/MEDI-MQM-TERMINOLOGY-PIPELINE.xlsx"
book = load_workbook(path)
if "Word Alignment Details" in book:
    raise SystemExit("Workbook already formatted")

details = book.create_sheet("Word Alignment Details")
details.append(["Dataset", "Record ID", "Language", "Aligner", "Word links by MT system"])
fonts = {"Bengali": "Kohinoor Bangla", "Tamil": "Tamil Sangam MN", "Telugu": "Kohinoor Telugu"}
tag_sheet = book["Language Aligned Tag Set"]
review_sheet = book["Tag Set Verification"]
tag_first = {}
tag_counts = Counter()
review_first = {}
review_counts = Counter()
for sheet, first, counts in (
    (tag_sheet, tag_first, tag_counts), (review_sheet, review_first, review_counts)
):
    for index, row in enumerate(sheet.iter_rows(min_row=2, values_only=True), 2):
        key = row[:2]
        first.setdefault(key, index)
        counts[key] += 1


def link(cell, label, sheet, address):
    from openpyxl.worksheet.hyperlink import Hyperlink

    cell.value = label
    cell.hyperlink = Hyperlink(ref=cell.coordinate, location=f"'{sheet}'!{address}")
    cell.font = Font(name="Arial", size=10, color="1565A8", underline="single")
    cell.alignment = Alignment(vertical="top", wrap_text=True)


for name in ("Sakhi", "MTS-Dialog"):
    sheet = book[name]
    for col in range(8, 17):
        header = sheet.cell(1, col)
        language, aligner, _ = header.value.split(" · ")
        header.value = f"{language}\n{aligner}"
        sheet.column_dimensions[header.column_letter].width = 20
        for row in range(2, sheet.max_row + 1):
            cell = sheet.cell(row, col)
            value = cell.value or ""
            found = sum(": [pending]" not in line for line in value.splitlines()
                        if line.startswith(("Question: ", "AI response: ", "Doctor: ", "Patient: ")))
            if found:
                details.append([name, sheet.cell(row, 2).value, language, aligner, value])
                detail = details.cell(details.max_row, 5)
                detail.font = Font(name=fonts[language], size=10)
                detail.alignment = Alignment(vertical="top", wrap_text=True)
                details.row_dimensions[details.max_row].height = 85
                link(cell, f"{found}/8 turn outputs\nOpen word links", details.title, f"E{details.max_row}")
            else:
                cell.value = "Awaiting alignment"
                cell.font = Font(name="Arial", size=10, color="687786")
    for row in range(2, sheet.max_row + 1):
        sheet.row_dimensions[row].height = 155
        key = (name, sheet.cell(row, 2).value)
        for col, detail_sheet, first, counts, label in (
            (17, tag_sheet, tag_first, tag_counts, "tag groups"),
            (18, review_sheet, review_first, review_counts, "candidates awaiting review"),
        ):
            cell = sheet.cell(row, col)
            if key in first:
                link(cell, f"{counts[key]:,} {label}\nOpen details", detail_sheet.title, f"A{first[key]}")
            else:
                cell.value = "No candidates available"
                cell.font = Font(name="Arial", size=10, color="687786")
    sheet.column_dimensions["Q"].width = 25
    sheet.column_dimensions["R"].width = 27
    sheet.freeze_panes = "C2"
    sheet.sheet_view.zoomScale = 85

for sheet in (details, tag_sheet, review_sheet):
    sheet.sheet_view.showGridLines = False
    sheet.freeze_panes = "C2"
    sheet.auto_filter.ref = sheet.dimensions
    if sheet == details:
        for col, width in enumerate((17, 17, 15, 20, 115), 1):
            sheet.column_dimensions[get_column_letter(col)].width = width
    sheet.row_dimensions[1].height = 27
    for cell in sheet[1]:
        cell._style = copy(book["Sakhi"]["F1"]._style)
    band = PatternFill("solid", fgColor="EDF4F8")
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if cell.row % 2 == 0:
                cell.fill = band

temp = path.with_suffix(".formatted.xlsx")
book.save(temp)
temp.replace(path)
