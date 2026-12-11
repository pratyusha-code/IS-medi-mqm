#!/usr/bin/env python3
import argparse
import json
import math
import platform
import time
from pathlib import Path

import torch
from IndicTransToolkit.processor import IndicProcessor
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer


LANGUAGES = {
    "bn": ("ben_Beng", (0x0980, 0x09FF)),
    "ta": ("tam_Taml", (0x0B80, 0x0BFF)),
    "te": ("tel_Telu", (0x0C00, 0x0C7F)),
}


def script_ratio(text, bounds):
    letters = [c for c in text if c.isalpha()]
    return 0.0 if not letters else sum(bounds[0] <= ord(c) <= bounds[1] for c in letters) / len(letters)


def load_jsonl(path):
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--batch-size", type=int, default=4)
    args = parser.parse_args()

    torch.set_num_threads(min(18, torch.get_num_threads()))
    rows = load_jsonl(Path(args.input))
    if len(rows) != 100 or len({r["sample_id"] for r in rows}) != 100:
        raise ValueError("Expected exactly 100 unique frozen samples")

    started = time.time()
    tokenizer = AutoTokenizer.from_pretrained(args.model, trust_remote_code=True, local_files_only=True)
    model = AutoModelForSeq2SeqLM.from_pretrained(
        args.model, trust_remote_code=True, local_files_only=True, torch_dtype=torch.float32
    ).eval()
    processor = IndicProcessor(inference=True)
    samples = []

    for language, (target_code, bounds) in LANGUAGES.items():
        for offset in range(0, len(rows), args.batch_size):
            block = rows[offset : offset + args.batch_size]
            sources = [r["question_en"] for r in block]
            prepared = processor.preprocess_batch(sources, src_lang="eng_Latn", tgt_lang=target_code)
            encoded = tokenizer(prepared, truncation=True, padding="longest", return_tensors="pt")
            with torch.inference_mode():
                generated = model.generate(
                    **encoded,
                    use_cache=True,
                    min_length=0,
                    max_length=256,
                    num_beams=1,
                    do_sample=False,
                )
            decoded = tokenizer.batch_decode(generated, skip_special_tokens=True, clean_up_tokenization_spaces=True)
            translations = processor.postprocess_batch(decoded, lang=target_code)
            for source_row, translation in zip(block, translations):
                samples.append({
                    "sample_id": source_row["sample_id"],
                    "arm": source_row.get("arm"),
                    "theme": source_row.get("theme"),
                    "domain": source_row.get("domain"),
                    "source_language": "en",
                    "target_language": language,
                    "source_text": source_row["question_en"],
                    "translation": translation.strip(),
                    "expected_script_ratio": round(script_ratio(translation, bounds), 6),
                })

    counts = {lang: sum(x["target_language"] == lang for x in samples) for lang in LANGUAGES}
    ratios = {
        lang: round(sum(x["expected_script_ratio"] for x in samples if x["target_language"] == lang) / counts[lang], 6)
        for lang in LANGUAGES
    }
    report = {
        "schema_version": "1.0",
        "status": "complete" if len(samples) == 300 and all(count == 100 for count in counts.values()) else "incomplete",
        "experiment": "English patient-question translation",
        "model": "ai4bharat/indictrans2-en-indic-1B",
        "checkpoint_path": str(Path(args.model)),
        "host": platform.node(),
        "device": "cpu",
        "decoding": {"do_sample": False, "num_beams": 1, "max_length": 256},
        "source_records": len(rows),
        "translation_count": len(samples),
        "per_language": counts,
        "empty_outputs": sum(not x["translation"] for x in samples),
        "mean_expected_script_ratio": ratios,
        "seconds": round(time.time() - started, 3),
        "samples": samples,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("status", "translation_count", "per_language", "empty_outputs", "mean_expected_script_ratio", "seconds")}, indent=2))


if __name__ == "__main__":
    main()
