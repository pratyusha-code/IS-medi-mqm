#!/usr/bin/env python3
"""Merge the 4 MT outputs (exp20) into one pair file: 400 turns x 3 langs x 4 MT = 4800 pairs.
Usage: prepare_pairs.py TRANSLATIONS_DIR OUT_JSONL"""
import sys, json, re, glob
from pathlib import Path
TOK = re.compile(r"\S+", re.UNICODE)
FILES = {"IndicTrans2": "indictrans2_400x3.jsonl", "BhashaVerse": "bhashaverse_400x3.jsonl",
         "TranslateGemma": "translategemma_400x3.jsonl", "Sarvam": "sarvam_translate_400x3.jsonl"}
d, out = Path(sys.argv[1]), Path(sys.argv[2])
rows, skipped = [], 0
for mt, fn in FILES.items():
    for line in open(d / fn, encoding="utf-8"):
        if not line.strip(): continue
        r = json.loads(line); tgt = (r.get("translation") or "").strip(); src = r["source_text"].strip()
        if not tgt or r.get("status", "success") != "success": skipped += 1; continue
        st, tt = list(TOK.finditer(src)), list(TOK.finditer(tgt))
        rows.append({"pair_id": f"{r['text_id']}|{r['target_language']}|{mt}", "text_id": r["text_id"],
                     "record_id": r["record_id"], "dataset": r["dataset"], "part": str(r["part"]),
                     "role": r["speaker_or_role"], "target_language": r["target_language"], "mt_model": mt,
                     "source_text": src, "target_text": tgt,
                     "source_tokens": [m.group() for m in st], "source_token_offsets": [[m.start(), m.end()] for m in st],
                     "target_tokens": [m.group() for m in tt], "target_token_offsets": [[m.start(), m.end()] for m in tt]})
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", encoding="utf-8") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
from collections import Counter
print(json.dumps({"pairs": len(rows), "skipped_failed_or_empty": skipped,
                  "by_lang_mt": dict(Counter(f"{r['target_language']}/{r['mt_model']}" for r in rows))}, indent=1))
