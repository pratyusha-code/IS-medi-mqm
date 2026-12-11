"""Replace the example columns with traceable experimental outputs."""
import json
from collections import defaultdict
from copy import copy
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font

root = Path(__file__).resolve().parents[1]
results = root / "results"
path = results / "MEDI-MQM-TERMINOLOGY-PIPELINE.xlsx"
template = load_workbook(results / "MEDI-MQM-200-DIALOGUES-ALL-MT-MTI-ALIGNERS-GROUPED.xlsx")
book = load_workbook(path)
languages = {"bn": "Bengali", "ta": "Tamil", "te": "Telugu"}
fonts = {"bn": "Kohinoor Bangla", "ta": "Tamil Sangam MN", "te": "Kohinoor Telugu"}
aligners = {"simalign": "SimAlign", "binaryalign": "BinaryAlign", "awesome": "AWESOME-align"}
models = ("IndicTrans2", "BhashaVerse", "TranslateGemma", "Sarvam Translate")


def rows(path):
    with path.open() as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


translations = {}
for label, filename in zip(models, ("indictrans2", "bhashaverse", "translategemma", "sarvam_translate")):
    for item in rows(results / "translations" / f"{filename}_400x3.jsonl"):
        translations[item["text_id"], item["target_language"], item["mt_model"]] = (label, item)
annotations = {item["text_id"]: item["entities"] for item in rows(results / "mti/mti_six_models_400_turns.jsonl")}
outputs = defaultdict(dict)
prior = next(root.parent.glob("experiment_19_*")) / "results"
for key in aligners:
    for folder, pattern in ((prior, f"alignments_{key}_indictrans2_300.jsonl"),
                            (results, f"alignments_{key}_4800.jsonl")):
        for file in folder.glob(pattern):
            for item in rows(file):
                pair = (item["text_id"], item["target_language"], item["mt_model"])
                match = translations.get(pair)
                if match and all(item[field] == match[1][field] for field in ("source_text", "record_id")) and item["target_text"] == match[1]["translation"]:
                    outputs[key, pair[0], pair[1]][match[0]] = item


def render(key, lang, turns, candidates):
    blocks = []
    for model in models:
        body = []
        for turn in turns:
            text_id = turn["text_id"]
            item = outputs.get((key, text_id, lang), {}).get(model)
            if item is None:
                body.append(f'{turn["speaker_or_role"]}: [pending]')
                continue
            links = defaultdict(set)
            for i, j in item["alignment_links"]:
                if 0 <= j < len(item["target_tokens"]):
                    links[i].add(j)
            words = item["target_tokens"]
            pairs = [(token, " ".join(words[j] for j in sorted(links[i])))
                     for i, token in enumerate(item["source_tokens"])]
            body.append(f'{turn["speaker_or_role"]}: {pairs}')
            for entity in annotations[text_id]:
                target_ids = {j for i, (start, end) in enumerate(item["source_token_offsets"])
                              if start < entity["end_char"] and end > entity["start_char"]
                              for j in links[i]}
                span = " ".join(words[j] for j in sorted(target_ids)) or "[no aligned span]"
                candidates.append((lang, model, aligners[key], turn["speaker_or_role"],
                                   entity["mti_model"], entity["label"], entity["text"], span))
        blocks.append(model + "\n" + "\n".join(body))
    return "\n\n".join(blocks)


dialogues = {item["record_id"]: item["turns"] for item in rows(root / "data/frozen_dialogues_200.jsonl")}
for title in ("Language Aligned Tag Set", "Tag Set Verification"):
    if title in book:
        del book[title]
tag_sheet = book.create_sheet("Language Aligned Tag Set")
tag_sheet.append(["Dataset", "Record ID", "Tag", "English–target aligned tuples", "Context"])
review_sheet = book.create_sheet("Tag Set Verification")
review_sheet.append(["Dataset", "Record ID", "Tag", "English term", "Target term", "Approve / Reject", "Context"])
for name in ("Sakhi", "MTS-Dialog"):
    sheet = book[name]
    sheet.delete_cols(7, sheet.max_column - 6)
    sheet.cell(1, 7, "04 English MTI · six models")
    sheet.column_dimensions["G"].width = 60
    for row in range(2, sheet.max_row + 1):
        cell = sheet.cell(row, 7, template[name].cell(row, 7).value)
        cell.alignment = Alignment(vertical="top", wrap_text=True)
    candidates_by_row = defaultdict(list)
    for col, (lang, key) in enumerate(((lang, key) for lang in languages for key in aligners), 8):
        header = sheet.cell(1, col, f"{languages[lang]} · {aligners[key]} · word alignment")
        sheet.column_dimensions[header.column_letter].width = 70
        for row in range(2, sheet.max_row + 1):
            turns = dialogues[sheet.cell(row, 2).value]
            value = render(key, lang, turns, candidates_by_row[row])
            if len(value) > 32767:
                raise ValueError("Alignment cell exceeds Excel text limit")
            cell = sheet.cell(row, col, value)
            cell.font = Font(name=fonts[lang], size=10)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    sheet.cell(1, 17, "Language Aligned Tag Set")
    sheet.cell(1, 18, "Tag Set Verification")
    for column in ("Q", "R"):
        sheet.column_dimensions[column].width = 80
    for row, candidates in candidates_by_row.items():
        record = sheet.cell(row, 2).value
        grouped = defaultdict(list)
        review = []
        for lang, mt, aligner, role, mti, tag, english, target in candidates:
            context = f"{languages[lang]} | {mt} | {aligner} | {role} | {mti}"
            grouped[tag, context].append((english, target))
            review.append(f"{tag} | {english} | {target} | Pending | {context}")
            review_sheet.append([name, record, tag, english, target, "Pending", context])
            review_sheet.cell(review_sheet.max_row, 5).font = Font(name=fonts[lang], size=10)
        for (tag, context), pairs in grouped.items():
            tag_sheet.append([name, record, tag, repr(pairs), context])
            lang = next(code for code, label in languages.items() if context.startswith(label + " |"))
            tag_sheet.cell(tag_sheet.max_row, 4).font = Font(name=fonts[lang], size=10)
        values = (
            "Tag | English–target aligned tuples\n" +
            "\n".join(f"{tag} | {pairs} | {context}" for (tag, context), pairs in grouped.items()),
            "Tag | English term | Target term | Approve / Reject | Context\n" + "\n".join(review),
        )
        for col, value in enumerate(values, 17):
            detail = tag_sheet if col == 17 else review_sheet
            if len(value) > 2200:
                preview = value[:2200].rsplit("\n", 1)[0]
                value = f"{preview}\n[Full entries on {detail.title}. Filter Record ID to {record}.]"
            cell = sheet.cell(row, col, value if candidates else "[no extracted pairs available]")
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    for cell in sheet[1]:
        cell._style = copy(sheet["F1"]._style)
    sheet.auto_filter.ref = sheet.dimensions
for sheet, widths in ((tag_sheet, (16, 17, 27, 85, 85)), (review_sheet, (16, 17, 27, 38, 45, 20, 85))):
    sheet.freeze_panes = "C2"
    sheet.auto_filter.ref = sheet.dimensions
    for cell, width in zip(sheet[1], widths):
        cell._style = copy(book["Sakhi"]["F1"]._style)
        sheet.column_dimensions[cell.column_letter].width = width
for name in ("Terminology Validation", "Approved Terminology"):
    if name in book:
        book[name].title = "Sample " + name
book["Terminology Summary"]["B2"] = ("The validation sheets contain supplied example decisions. "
                                      "Experimental alignment and term outputs on the dataset sheets await review.")
temp = path.with_suffix(".tmp.xlsx")
book.save(temp)
temp.replace(path)
print({aligners[key]: sum(len(v) for (model, _, _), v in outputs.items() if key == model) for key in aligners})
