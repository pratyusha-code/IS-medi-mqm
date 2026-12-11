"""Add the three supplied terminology examples to the grouped workbook."""
import ast
import sys
from collections import defaultdict, deque
from copy import copy
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter


source, attachment, output = map(Path, sys.argv[1:])
lines = attachment.read_text().splitlines()
parallel = [
    line.split("\t", 1) for line in
    lines[lines.index("Machine Translation:"):lines.index("Aligned English to Bengali Outputs:")]
    if line.startswith(("Question: ", "AI response: "))
]
tuples = [ast.literal_eval(line) for line in lines if line.startswith("[(")]
links, tagged = tuples[:3], tuples[3:6]
assert len(parallel) == 6 and len(tuples) == 6

matches = defaultdict(deque)
for sample, annotations in enumerate(tagged):
    for term, tag in annotations:
        matches[tag, term].append(sample)

decisions = [[] for _ in range(3)]
for line in lines[lines.index("Tag Set Verification :"):lines.index("Error Analysis:")]:
    fields = line.split("\t")
    if len(fields) != 4 or fields[-1] not in {"✅", "❌"}:
        continue
    tag, english, bengali, mark = fields
    decisions[matches[tag, english].popleft()].append(
        (tag, english, bengali, "Approve" if mark == "✅" else "Reject")
    )

book = load_workbook(source)
headers = (
    "Example Bengali translation used for WA", "03 Word alignment (EN → BN)",
    "04 English MTI (term, semantic tag)", "05 Extracted EN–BN terms by tag",
    "06 Supplied terminology validation",
)
lookup = {}
for sheet in book.worksheets:
    widths = [sheet.column_dimensions[get_column_letter(i)].width for i in range(1, 11)]
    sheet.insert_cols(7, len(headers))
    for position, width in enumerate(widths[6:], 12):
        sheet.column_dimensions[get_column_letter(position)].width = width
    for column, title in enumerate(headers, 7):
        cell = sheet.cell(1, column, title)
        cell._style = copy(sheet["F1"]._style)
        sheet.column_dimensions[cell.column_letter].width = 60
    for row in range(2, sheet.max_row + 1):
        if sheet.title == "Sakhi":
            lookup[sheet.cell(row, 3).value] = row
    sheet.auto_filter.ref = sheet.dimensions

validation = book.create_sheet("Terminology Validation")
approved = book.create_sheet("Approved Terminology")
summary = book.create_sheet("Terminology Summary")
review_headers = ["Sample", "Sakhi ID", "Semantic tag", "English term", "Bengali term", "Decision"]
validation.append(review_headers)
approved.append(review_headers)
for sample, candidates in enumerate(decisions):
    pair = parallel[2 * sample:2 * sample + 2]
    sheet = book["Sakhi"]
    row = lookup["\n\n".join(english for english, _ in pair)]
    record_id = sheet.cell(row, 2).value
    grouped = defaultdict(list)
    for tag, english, bengali, decision in candidates:
        grouped[tag].append(f"{english} → {bengali}")
        entry = [sample + 1, record_id, tag, english, bengali, decision]
        validation.append(entry)
        if decision == "Approve":
            approved.append(entry)
    values = (
        "Supplied example translation\n" + "\n\n".join(bengali for _, bengali in pair),
        "\n".join(f"({english}, {bengali or '[unaligned]'})" for english, bengali in links[sample]),
        "\n".join(f"({term}, {tag})" for term, tag in tagged[sample]),
        "\n\n".join(f"{tag}\n" + "\n".join(terms) for tag, terms in grouped.items()),
        "\n".join(f"{decision} | {english} → {bengali}" for _, english, bengali, decision in candidates),
    )
    for col, value in enumerate(values, 7):
        cell = sheet.cell(row, col, value)
        cell.font = Font(name="Arial" if col == 9 else "Kohinoor Bangla", size=10)
        cell.alignment = Alignment(vertical="top", wrap_text=True)
    sheet.row_dimensions[row].height = 400

count = validation.max_row - 1
passed = approved.max_row - 1
tags = len({tag for tag, _ in matches})
assert (tags, count, passed) == (16, 36, 31) and not any(matches.values())
for row in [
    ("Metric", "Supplied three-sample example"),
    ("Scope", "Three Sakhi examples. Word links and decisions refer to the supplied Bengali translations."),
    ("Semantic tags", tags), ("Extracted pairs", count), ("Approved", passed),
    ("Rejected", count - passed), ("Approval rate", passed / count),
    ("Model breakdown", "The supplied example does not identify the MT or aligner model."),
]:
    summary.append(row)
summary["B7"].number_format = "0.00%"
for sheet in (validation, approved, summary):
    sheet.freeze_panes = "A2"
    for cell in sheet[1]:
        cell._style = copy(book["Sakhi"]["F1"]._style)
    for column in sheet.columns:
        sheet.column_dimensions[column[0].column_letter].width = 31
    if sheet != summary:
        sheet.auto_filter.ref = sheet.dimensions
        for row in range(2, sheet.max_row + 1):
            sheet.cell(row, 5).font = Font(name="Kohinoor Bangla", size=10)
    else:
        sheet.column_dimensions["B"].width = 105
book.save(output)
