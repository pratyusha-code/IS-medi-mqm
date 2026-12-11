#!/usr/bin/env python3
"""Resumable IIIT-H OneMT/SSMT API translation for frozen Medi-MQM turns."""
import argparse
import concurrent.futures
import json
import random
import time
from pathlib import Path

import requests

URL = "https://ssmt.iiit.ac.in/onemt"
LANGS = {"bn": "ben", "ta": "tam", "te": "tel"}


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def translate(row, target, timeout, retries):
    payload = {"text": row["source_text"], "source_language": "eng",
               "target_language": LANGS[target], "mode": "general"}
    error = None
    for attempt in range(retries + 1):
        try:
            response = requests.post(URL, headers={"Content-Type": "application/json",
                                     "Accept": "application/json"}, json=payload, timeout=timeout)
            if response.status_code == 200:
                body = response.json()
                translation = body.get("data", "")
                if isinstance(translation, str) and translation.strip():
                    return {**row, "target_language": target, "target_language_api": LANGS[target],
                            "mt_model": "IIIT-H OneMT/SSMT API", "translation": translation.strip(),
                            "http_status": response.status_code, "status": "success"}
                error = f"empty_or_invalid_data:{repr(translation)[:200]}"
            else:
                error = f"http_{response.status_code}:{response.text[:200]}"
        except Exception as exc:
            error = f"{type(exc).__name__}:{exc}"
        if attempt < retries:
            time.sleep((2 ** attempt) + random.random())
    return {**row, "target_language": target, "target_language_api": LANGS[target],
            "mt_model": "IIIT-H OneMT/SSMT API", "translation": "",
            "status": "failed", "error": error}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Frozen turn-level JSONL")
    parser.add_argument("--output", required=True)
    parser.add_argument("--languages", nargs="+", choices=sorted(LANGS), default=sorted(LANGS))
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--retries", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()

    rows = read_jsonl(args.input)
    if args.limit:
        rows = rows[:args.limit]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    completed = set()
    if output.exists():
        for item in read_jsonl(output):
            if item.get("status") == "success":
                completed.add((item["text_id"], item["target_language"]))
    tasks = [(row, lang) for row in rows for lang in args.languages
             if (row["text_id"], lang) not in completed]
    with output.open("a", encoding="utf-8") as handle:
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            future_map = {pool.submit(translate, row, lang, args.timeout, args.retries):
                          (row["text_id"], lang) for row, lang in tasks}
            for number, future in enumerate(concurrent.futures.as_completed(future_map), 1):
                result = future.result()
                handle.write(json.dumps(result, ensure_ascii=False) + "\n")
                handle.flush()
                print(number, len(tasks), result["text_id"], result["target_language"], result["status"], flush=True)


if __name__ == "__main__":
    main()
