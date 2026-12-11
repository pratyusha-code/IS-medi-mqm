#!/usr/bin/env python3
"""Build the six-column 20-case MTI meeting workbook and PDF."""

from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import LongTable, PageBreak, Paragraph, SimpleDocTemplate, Spacer, TableStyle


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parents[0] / "experiment_17_medical_ner_word_alignment/results/analysis/term_projections_simalign.jsonl"
TRANSLATIONS = ROOT.parents[0] / "experiment_17_medical_ner_word_alignment/data/prepared/translation_pairs.jsonl"
OUT = ROOT / "results"
OUT.mkdir(parents=True, exist_ok=True)

# 1-based rows in the saved SimAlign projection output. The selection provides
# 10 MTS-Dialog and 10 Sakhi term occurrences and preserves multiple MT models.
SELECT = [1, 2, 4, 5, 6, 8, 9, 11, 12, 13, 14, 15, 16, 17, 19, 20, 21, 27, 29, 32]

ERRORS = {
    1: "Alignment error — the translation conveys ‘surgical procedures’ as ‘অস্ত্রোপচারের’, but the projected span incorrectly includes ‘আছে? . -’. MT term is acceptable; target span needs correction.",
    2: "No medical-term translation error — ‘any allergies’ is conveyed as ‘কোন এলার্জি’. The projected span also includes the predicate ‘আছে?’, so minor span-boundary noise is present.",
    4: "Major MT/alignment error — ‘Sulfa drugs’ is partly retained in English and the projected phrase is discontinuous (‘Sulfa … மருந்துக்கு’). The target output also contains unsupported extra content.",
    5: "Major MT output corruption — the correct Tamil concept ‘ஒவ்வாமை’ appears earlier, but the aligner selects the later untranslated English word ‘allergic’ inside hallucinated content.",
    6: "Major MT output corruption — ‘Cipro’ is retained, but the projected phrase is malformed (‘Cipro-copra-propagation’) and occurs in unsupported added text.",
    8: "Major alignment error with corrupted MT output — ‘allergic’ is translated as ‘అలెర్జీ’ in the first clause, but projection selects the incomplete phrase ‘నాకు ఉంది’ and misses the medical term.",
    9: "Major MT output corruption — Cipro is retained/transliterated inconsistently and the target contains extensive unsupported text; projected span is malformed.",
    11: "Major MT output corruption — the opening clause conveys Sulfa drugs (‘Sulfa మందులను’), but the target adds a long unrelated continuation; projection also includes ‘జరుగుతుంది?’. ",
    12: "MTI false positive — ‘Hi’ is a greeting, not a CHEMICAL. Translation is acceptable, but this row should be excluded from medical-term evaluation.",
    13: "MTI false positive — ‘Hi’ is a greeting, not a CHEMICAL. Translation is acceptable, but this row should be excluded from medical-term evaluation.",
    14: "Alignment/span error — ‘vitamin D supplements’ is translated in the first clause as ‘ভিটামিন ডি পরিপূরক’, but projection includes unrelated words (‘করা খাদ্যের’). The MT output also adds an unsupported sentence.",
    15: "No medical-term translation error — ‘vitamin D’ is correctly preserved as ‘ভিটামিন ডি’. The broader sentence has unsupported added content, but this term is correct.",
    16: "Minor alignment-boundary error — ‘vitamins’ is correctly translated as ‘ভিটামিন’; the projected span unnecessarily includes ‘ধরনের’. Medical meaning is preserved.",
    17: "Minor alignment-boundary error — ‘vitamins’ is correctly translated as ‘ভিটামিন’; the projected span unnecessarily includes ‘ধরনের’. Medical meaning is preserved.",
    19: "No material medical-term error — ‘antenatal care’ is conveyed by ‘பிரசவத்திற்கு முந்தைய … பாதுகாப்பு’. The projection includes an extra word (‘சுகாதார’), but meaning remains appropriate.",
    20: "Major medical specificity error — ‘micronutrient supplements’ is mistranslated as ‘நுரையீரல் சத்துக்கள்’ (lung nutrients), changing the medical concept; the projected span also has excess context.",
    21: "Minor terminology/form error — ‘iron’ is correct, while ‘folic acid’ appears as the malformed form ‘ஃபாலிக்கு அமிலம்’; projection includes ‘உள்ளிட்ட’ beyond the term.",
    27: "No medical-term translation error — ‘pelvic pain’ is correctly translated as ‘இடுப்பு வலி’; the accusative form ‘வலியை’ is contextually appropriate.",
    29: "No medical-term translation error — ‘safe delivery’ is correctly translated as ‘பாதுகாப்பான பிரசவம்’ with the medical meaning preserved.",
    32: "No medical-term translation error — ‘very tired’ is correctly conveyed as ‘மிகவும் சோர்வாக’. No term-level error identified.",
}

LANG = {"bn": "Bengali", "ta": "Tamil", "te": "Telugu"}
HEADERS = [
    "src_dialog-original dataset",
    "tgt_dialog-MT output",
    "span of Medical Terms Identification (MTI) from src",
    "MTI tag names",
    "tgt side MTI span",
    "error analysis",
]


def read_rows():
    all_rows = [json.loads(line) for line in SOURCE.open(encoding="utf-8")]
    translation_rows = [json.loads(line) for line in TRANSLATIONS.open(encoding="utf-8")]
    source_parts = {}
    translation_lookup = {}
    for tr in translation_rows:
        record_key = (tr["dataset"], tr["record_id"])
        source_parts[(record_key, tr["component"])] = (tr["role"], tr["source_text"])
        translation_lookup[(record_key, tr["component"], tr["target_language"], tr["mt_model"])] = tr["target_text"]
    model_order = ["BhashaVerse", "IndicTrans2", "TranslateGemma"]
    rows = []
    for number in SELECT:
        r = all_rows[number - 1]
        record_key = (r["dataset"], r["record_id"])
        components = sorted(
            [(component, role, text) for (key, component), (role, text) in source_parts.items() if key == record_key],
            key=lambda x: x[0],
        )
        full_source = "\n\n".join(f"{role}: {text}" for component, role, text in components)
        target_blocks = []
        for model in model_order:
            translated_parts = []
            for component, role, _ in components:
                translated = translation_lookup.get((record_key, component, r["target_language"], model))
                if translated is not None:
                    translated_parts.append(f"{role}: {translated}")
            if translated_parts:
                marker = " [evaluated span]" if model == r["mt_model"] else ""
                target_blocks.append(f"{model}{marker}:\n" + "\n".join(translated_parts))
        combined_targets = f"[{LANG[r['target_language']]}]\n" + "\n\n".join(target_blocks)
        rows.append([
            f"[{r['dataset']} | {r['record_id']}]\n{full_source}",
            combined_targets,
            r["entity_text"],
            r["entity_label"],
            f"{r['mt_model']}: {r['target_phrase'] or 'No aligned target span'}",
            f"Evaluated model: {r['mt_model']}. {ERRORS[number]}",
        ])
    return rows


def build_xlsx(rows):
    path = OUT / "MEDI-MQM-20-SAMPLE-MTI-ERROR-ANALYSIS.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "20 Sample Results"
    ws.append(HEADERS)
    for row in rows:
        ws.append(row)

    header_fill = PatternFill("solid", fgColor="1F4E78")
    alt_fill = PatternFill("solid", fgColor="EAF2F8")
    thin = Side(style="thin", color="AAB7B8")
    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = Font(name="Arial", bold=True, color="FFFFFF", size=11)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)
    ws.row_dimensions[1].height = 48

    for ridx in range(2, ws.max_row + 1):
        ws.row_dimensions[ridx].height = 155
        for cell in ws[ridx]:
            cell.font = Font(name="Arial Unicode MS", size=10)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = Border(left=thin, right=thin, top=thin, bottom=thin)
            if ridx % 2 == 0:
                cell.fill = alt_fill

    widths = [55, 65, 27, 18, 32, 58]
    for i, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:F{ws.max_row}"
    ws.sheet_view.showGridLines = False
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A3
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.oddFooter.center.text = "Medi-MQM | 20-sample MTI and error-analysis pilot"
    wb.save(path)
    return path


def build_pdf(rows):
    path = OUT / "MEDI-MQM-20-SAMPLE-MTI-ERROR-ANALYSIS.pdf"
    font_path = "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"
    pdfmetrics.registerFont(TTFont("ArialUnicode", font_path, shapable=True))
    styles = getSampleStyleSheet()
    title = ParagraphStyle("TitleX", parent=styles["Title"], fontName="ArialUnicode", fontSize=18, leading=22, textColor=colors.HexColor("#17365D"))
    note = ParagraphStyle("NoteX", parent=styles["BodyText"], fontName="ArialUnicode", fontSize=8.5, leading=11)
    cell = ParagraphStyle("CellX", parent=styles["BodyText"], fontName="ArialUnicode", fontSize=7.2, leading=9.2, alignment=TA_LEFT, splitLongWords=True)
    head = ParagraphStyle("HeadX", parent=cell, textColor=colors.white, fontSize=7.5, leading=9)
    doc = SimpleDocTemplate(str(path), pagesize=landscape(A3), leftMargin=9*mm, rightMargin=9*mm, topMargin=9*mm, bottomMargin=9*mm, title="Medi-MQM 20-Sample MTI Error Analysis")
    story = [
        Paragraph("Medi-MQM: 20-Sample Medical-Term Identification and Error Analysis", title),
        Paragraph("Design: 10 MTS-Dialog and 10 Sakhi medical-term occurrences selected from previously generated English→Bengali/Tamil/Telugu MT outputs. English medical spans/tags come from Stanza i2b2 or scispaCy BC5CDR; target spans are projected with SimAlign/XLM-R and then reviewed. Each row is one MTI occurrence. The analysis is a focused meeting pilot, not a gold-standard accuracy claim.", note),
        Spacer(1, 5*mm),
    ]
    for chunk_start in range(0, len(rows), 5):
        if chunk_start:
            story.append(PageBreak())
            story.append(Paragraph(f"Medi-MQM 20-Sample Results — rows {chunk_start + 1}–{min(chunk_start + 5, len(rows))}", title))
            story.append(Spacer(1, 3*mm))
        data = [[Paragraph(h, head) for h in HEADERS]]
        for row in rows[chunk_start:chunk_start + 5]:
            data.append([Paragraph(str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>"), cell) for x in row])
        table = LongTable(data, colWidths=[82*mm, 101*mm, 45*mm, 28*mm, 50*mm, 92*mm], repeatRows=1, splitByRow=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1F4E78")),
            ("VALIGN", (0,0), (-1,-1), "TOP"),
            ("GRID", (0,0), (-1,-1), 0.35, colors.HexColor("#95A5A6")),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#EAF2F8")]),
            ("LEFTPADDING", (0,0), (-1,-1), 3),
            ("RIGHTPADDING", (0,0), (-1,-1), 3),
            ("TOPPADDING", (0,0), (-1,-1), 3),
            ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ]))
        story.append(table)
    doc.build(story)
    return path


if __name__ == "__main__":
    rows = read_rows()
    assert len(rows) == 20
    xlsx = build_xlsx(rows)
    pdf = build_pdf(rows)
    print(xlsx)
    print(pdf)
