#!/usr/bin/env python3
"""Build the 200-dialogue grouped MT/MTI workbook using the experiment-19 layout."""

import json
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


ROOT = Path(__file__).resolve().parents[1]
OLD_BOOK = ROOT.parents[0] / "experiment_19_full_dialogue_mti_alignment" / "results" / "MEDI-MQM-50-DIALOGUES-MTI-ALIGNERS-GROUPED.xlsx"
OUTPUT = ROOT / "results" / "MEDI-MQM-200-DIALOGUES-ALL-MT-MTI-ALIGNERS-GROUPED.xlsx"

LANGUAGES = {"bn": "Bengali", "ta": "Tamil", "te": "Telugu"}
FONTS = {"bn": "Kohinoor Bangla", "ta": "Tamil Sangam MN", "te": "Kohinoor Telugu"}
MODEL_ORDER = ["IndicTrans2", "BhashaVerse", "TranslateGemma", "Sarvam Translate"]
MODEL_NAMES = {
    "IndicTrans2": "IndicTrans2",
    "BhashaVerse": "BhashaVerse",
    "google/translategemma-4b-it": "TranslateGemma",
    "sarvamai/sarvam-translate": "Sarvam Translate",
}
MTI_NAMES = [
    ("i2b2", "i2b2"),
    ("Radiology", "radiology"),
    ("AnatEM", "anatem"),
    ("BC5CDR", "bc5cdr"),
    ("BioNLP13CG", "bionlp13cg"),
    ("NCBI-Disease", "ncbi_disease"),
]


def read_jsonl(path):
    with Path(path).open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def load_old_aligners():
    """Retain the already-computed experiment-19 aligner cells by record ID."""
    result = {}
    if not OLD_BOOK.exists():
        return result
    workbook = load_workbook(OLD_BOOK, read_only=True, data_only=True)
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows(min_row=2, values_only=True):
            if row[0] and row[1]:
                result[(str(row[0]), str(row[1]))] = tuple(row[7:10])
    return result


dialogues = read_jsonl(ROOT / "data" / "frozen_dialogues_200.jsonl")
mti_rows = read_jsonl(ROOT / "results" / "mti" / "mti_six_models_400_turns.jsonl")
translation_files = [
    ROOT / "results" / "translations" / "indictrans2_400x3.jsonl",
    ROOT / "results" / "translations" / "bhashaverse_400x3.jsonl",
    ROOT / "results" / "translations" / "translategemma_400x3.jsonl",
    ROOT / "results" / "translations" / "sarvam_translate_400x3.jsonl",
]

translations = defaultdict(dict)
for path in translation_files:
    for item in read_jsonl(path):
        model = MODEL_NAMES.get(item.get("mt_model"), item.get("mt_model", "Unknown"))
        translations[(item["text_id"], item["target_language"])][model] = item.get("translation", "")

entities = {row["text_id"]: row.get("entities", []) for row in mti_rows}
old_aligners = load_old_aligners()


def complete_source(turns):
    return "\n\n".join(f"{turn['speaker_or_role']}: {turn['source_text']}" for turn in turns)


def complete_mt(turns, language):
    blocks = []
    for model in MODEL_ORDER:
        lines = []
        for turn in turns:
            text = translations[(turn["text_id"], language)].get(model, "[missing]")
            lines.append(f"{turn['speaker_or_role']}: {text}")
        blocks.append(f"{model}:\n" + "\n".join(lines))
    return "\n\n".join(blocks)


def grouped_mti(turns):
    blocks = []
    for heading, model in MTI_NAMES:
        lines = []
        for turn in turns:
            role = turn["speaker_or_role"]
            spans = dict.fromkeys(
                (entity["text"], entity["label"])
                for entity in entities[turn["text_id"]]
                if entity["mti_model"] == model
            )
            lines.extend(
                [f"{role}: {span} → {tag}" for span, tag in spans]
                or [f"{role}: [no spans detected]"]
            )
        blocks.append(f"{heading}:\n" + "\n".join(lines))
    return "\n\n".join(blocks)


headers = [
    "dataset",
    "record_id",
    "complete source dialogue",
    "Bengali complete MT — all four models",
    "Tamil complete MT — all four models",
    "Telugu complete MT — all four models",
    "MTI model outputs — six models",
    "Bengali aligner comparison",
    "Tamil aligner comparison",
    "Telugu aligner comparison",
]

records = []
pending = (
    "[not run for this record in the earlier 50-dialogue alignment experiment; "
    "alignment expansion pending]"
)
for dialogue in dialogues:
    turns = sorted(dialogue["turns"], key=lambda row: int(row.get("part", 0)))
    aligners = old_aligners.get((dialogue["dataset"], dialogue["record_id"]), (pending, pending, pending))
    records.append(
        [
            dialogue["dataset"],
            dialogue["record_id"],
            complete_source(turns),
            complete_mt(turns, "bn"),
            complete_mt(turns, "ta"),
            complete_mt(turns, "te"),
            grouped_mti(turns),
            *aligners,
        ]
    )

workbook = Workbook()
workbook.remove(workbook.active)
thin = Side(style="thin", color="B7C9D6")

for sheet_name in ("Sakhi", "MTS-Dialog"):
    sheet = workbook.create_sheet(sheet_name)
    sheet.append(headers)
    subset = [row for row in records if row[0] == sheet_name]
    for row in subset:
        sheet.append(row)

    sheet.freeze_panes = "C2"
    sheet.auto_filter.ref = sheet.dimensions
    sheet.sheet_view.showGridLines = False
    sheet.row_dimensions[1].height = 44

    for cell in sheet[1]:
        cell.fill = PatternFill("solid", fgColor="1F4E78")
        cell.font = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = Border(bottom=thin)

    for row_index, row in enumerate(sheet.iter_rows(min_row=2), 2):
        sheet.row_dimensions[row_index].height = 260
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = Border(bottom=thin)
            cell.font = Font(name="Arial", size=9)
            if row_index % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="EAF2F8")
        row[3].font = Font(name=FONTS["bn"], size=9)
        row[4].font = Font(name=FONTS["ta"], size=9)
        row[5].font = Font(name=FONTS["te"], size=9)
        row[7].font = Font(name=FONTS["bn"], size=9)
        row[8].font = Font(name=FONTS["ta"], size=9)
        row[9].font = Font(name=FONTS["te"], size=9)

    widths = [13, 16, 55, 65, 65, 65, 50, 58, 58, 58]
    for column, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(column)].width = width
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.sheet_properties.pageSetUpPr.fitToPage = True

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
workbook.save(OUTPUT)
print(OUTPUT)
