#!/usr/bin/env python3
"""Apply script-appropriate macOS fonts to every Experiment 19 worksheet."""
import argparse
from copy import copy
from openpyxl import load_workbook

LANG_FONTS = {
    "bn": "Kohinoor Bangla",
    "ta": "Tamil Sangam MN",
    "te": "Kohinoor Telugu",
}

def set_font(cell, name):
    font = copy(cell.font)
    font.name = name
    cell.font = font

ap = argparse.ArgumentParser()
ap.add_argument("--input", required=True)
ap.add_argument("--output", required=True)
args = ap.parse_args()
wb = load_workbook(args.input)

for ws in wb.worksheets:
    # Headers remain in a Latin font.
    for cell in ws[1]:
        set_font(cell, "Arial")

    if ws.title == "Complete Dialogues":
        # A-C and G contain metadata/English; D-F are Bengali/Tamil/Telugu.
        for row in ws.iter_rows(min_row=2):
            for idx, cell in enumerate(row, 1):
                if idx == 4:
                    set_font(cell, LANG_FONTS["bn"])
                elif idx == 5:
                    set_font(cell, LANG_FONTS["ta"])
                elif idx == 6:
                    set_font(cell, LANG_FONTS["te"])
                else:
                    set_font(cell, "Arial")

    elif ws.title == "Aligned Target MTI Spans":
        headers = {c.value: c.column for c in ws[1]}
        lang_col = headers.get("target_language")
        target_cols = {
            headers.get("target_turn"),
            headers.get("target_MTI_span"),
        }
        for row in ws.iter_rows(min_row=2):
            lang = row[lang_col - 1].value if lang_col else None
            font_name = LANG_FONTS.get(lang, "Arial")
            for cell in row:
                set_font(cell, font_name if cell.column in target_cols else "Arial")

    else:
        # Term-Level MTI is English source annotation.
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                set_font(cell, "Arial")

wb.save(args.output)
print(args.output)
