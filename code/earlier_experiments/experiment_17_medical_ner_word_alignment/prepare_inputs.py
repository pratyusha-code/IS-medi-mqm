#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

from openpyxl import load_workbook


LANGS = {"EN-Bengali": "bn", "EN-Tamil": "ta", "EN-Telugu": "te"}
MODELS = {
    6: "BhashaVerse",
    7: "IndicTrans2",
    8: "TranslateGemma",
}


def dump_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workbook", required=True)
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    out = Path(args.out_dir)
    wb = load_workbook(args.workbook, read_only=True, data_only=True)
    sources, source_seen, pairs = [], set(), []
    for sheet_name, lang in LANGS.items():
        ws = wb[sheet_name]
        for values in ws.iter_rows(min_row=3, max_col=8, values_only=True):
            dataset, record_id, component, role, source = values[:5]
            if not source:
                continue
            source_id = f"{dataset}|{record_id}|{component}"
            if source_id not in source_seen:
                source_seen.add(source_id)
                sources.append({
                    "source_id": source_id, "dataset": dataset, "record_id": str(record_id),
                    "component": component, "role": role, "source_text": source,
                })
            for col, model in MODELS.items():
                target = values[col - 1]
                if not target:
                    continue
                pairs.append({
                    "pair_id": f"{source_id}|{lang}|{model}", "source_id": source_id,
                    "dataset": dataset, "record_id": str(record_id), "component": component,
                    "role": role, "source_language": "en", "target_language": lang,
                    "mt_model": model, "source_text": source, "target_text": target,
                })
    dump_jsonl(out / "english_sources.jsonl", sources)
    dump_jsonl(out / "translation_pairs.jsonl", pairs)
    report = {
        "unique_english_sources": len(sources), "translation_pairs": len(pairs),
        "by_language": {lang: sum(x["target_language"] == lang for x in pairs) for lang in LANGS.values()},
        "by_mt_model": {m: sum(x["mt_model"] == m for x in pairs) for m in MODELS.values()},
    }
    (out / "preparation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
