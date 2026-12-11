#!/usr/bin/env python3
import argparse
import json
import platform
import time
from pathlib import Path

import torch
from transformers import AutoModelForImageTextToText, AutoProcessor


LANGUAGES = {
    "bn": ("Bangla", (0x0980, 0x09FF)),
    "ta": ("Tamil", (0x0B80, 0x0BFF)),
    "te": ("Telugu", (0x0C00, 0x0C7F)),
}


def script_ratio(text, bounds):
    letters = [c for c in text if c.isalpha()]
    return 0.0 if not letters else sum(bounds[0] <= ord(c) <= bounds[1] for c in letters) / len(letters)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--model", default="google/translategemma-4b-it")
    parser.add_argument("--output", required=True)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--languages", nargs="+", choices=sorted(LANGUAGES), default=sorted(LANGUAGES))
    parser.add_argument("--threads", type=int, default=6)
    args = parser.parse_args()

    rows = [json.loads(line) for line in Path(args.input).read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(rows) != 100 or len({r["sample_id"] for r in rows}) != 100:
        raise ValueError("Expected exactly 100 unique frozen samples")
    torch.set_num_threads(args.threads)
    started = time.time()
    processor = AutoProcessor.from_pretrained(args.model, local_files_only=Path(args.model).exists())
    model = AutoModelForImageTextToText.from_pretrained(
        args.model, local_files_only=Path(args.model).exists(), dtype=torch.bfloat16, low_cpu_mem_usage=True
    ).eval()
    samples = []

    selected_languages = {code: LANGUAGES[code] for code in args.languages}
    for language, (language_name, bounds) in selected_languages.items():
        for offset in range(0, len(rows), args.batch_size):
            block = rows[offset : offset + args.batch_size]
            messages = [[{"role": "user", "content": [{
                "type": "text", "source_lang_code": "en", "target_lang_code": language,
                "text": row["question_en"],
            }]}] for row in block]
            inputs = processor.apply_chat_template(
                messages, tokenize=True, add_generation_prompt=True, padding=True,
                return_dict=True, return_tensors="pt"
            )
            input_length = inputs["input_ids"].shape[-1]
            with torch.inference_mode():
                output = model.generate(**inputs, do_sample=False, max_new_tokens=256)
            translations = processor.batch_decode(output[:, input_length:], skip_special_tokens=True)
            for row, translation in zip(block, translations):
                translation = translation.strip()
                samples.append({
                    "sample_id": row["sample_id"], "arm": row.get("arm"),
                    "theme": row.get("theme"), "domain": row.get("domain"),
                    "source_language": "en", "target_language": language,
                    "target_language_name": language_name, "source_text": row["question_en"],
                    "translation": translation,
                    "expected_script_ratio": round(script_ratio(translation, bounds), 6),
                })
            print(f"{language}: {min(offset + len(block), 100)}/100", flush=True)

    counts = {lang: sum(x["target_language"] == lang for x in samples) for lang in selected_languages}
    ratios = {lang: round(sum(x["expected_script_ratio"] for x in samples if x["target_language"] == lang) / counts[lang], 6) for lang in selected_languages}
    report = {
        "schema_version": "1.0",
        "status": "complete" if len(samples) == 100 * len(selected_languages) and all(count == 100 for count in counts.values()) else "incomplete",
        "experiment": "English patient-question translation",
        "model": "google/translategemma-4b-it",
        "model_label": "TranslateGemma 4B IT (not the Google Cloud Translation service)",
        "host": platform.node(),
        "device": "cpu",
        "decoding": {"do_sample": False, "max_new_tokens": 256, "official_chat_template": True, "batch_size": args.batch_size, "threads": args.threads},
        "source_records": len(rows),
        "translation_count": len(samples),
        "per_language": counts,
        "empty_outputs": sum(not x["translation"] for x in samples),
        "mean_expected_script_ratio": ratios,
        "seconds": round(time.time() - started, 3),
        "samples": samples,
    }
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("status", "translation_count", "per_language", "empty_outputs", "mean_expected_script_ratio", "seconds")}, indent=2))


if __name__ == "__main__":
    main()
