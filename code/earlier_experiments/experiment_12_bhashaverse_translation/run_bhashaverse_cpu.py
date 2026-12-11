#!/usr/bin/env python3
"""Translate the provisional 100 patient questions with BhashaVerse on gnode033."""
from pathlib import Path
import csv
import json
import os
import socket
import time

import pandas as pd
import sentencepiece as spm
import torch
import transformers.generation.utils as generation_utils
from transformers import MBartForConditionalGeneration

try:
    import torch.distributed.fsdp  # noqa: F401
except (ImportError, ModuleNotFoundError):
    generation_utils.is_fsdp_managed_module = lambda model: False

ROOT = Path("/scratch/pratyusha_medi_mqm_natural")
MODEL_DIR = ROOT / "models/bhashaverse"
INPUT = ROOT / "experiments/experiment_11_frozen_100_sample_set/results/provisional_sakhi_100.csv"
OUT = ROOT / "experiments/experiment_12_bhashaverse_translation/results"
LANGS = {"bn": "ben_Beng", "ta": "tam_Taml", "te": "tel_Telu"}
EOS_ID, PAD_ID, BOS_ID, UNK_ID = 2, 1, 0, 3


def main():
    if socket.gethostname().split(".")[0] != "gnode033":
        raise SystemExit("This script may run only on gnode033")
    OUT.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(min(18, os.cpu_count() or 1))
    sp = spm.SentencePieceProcessor(model_file=str(MODEL_DIR / "onemtv3b_spm.model"))
    dictionary = json.loads((MODEL_DIR / "fairseq_dict.json").read_text())
    source_to_id = dictionary["src"]
    target_to_symbol = {value: key for key, value in dictionary["tgt"].items()}
    print("Loading BhashaVerse on CPU", flush=True)
    model = MBartForConditionalGeneration.from_pretrained(str(MODEL_DIR)).eval()
    source = pd.read_csv(INPUT).fillna("")
    output_path = OUT / "bhashaverse_sakhi_100_questions.csv"
    completed = set()
    if output_path.exists():
        prior = pd.read_csv(output_path).fillna("")
        completed = set(zip(prior.sample_id, prior.target_language))
    else:
        prior = pd.DataFrame()

    def encode(text, target_code):
        tagged = f"###eng_Latn-to-{target_code}### {text}"
        pieces = sp.encode(tagged, out_type=str)
        return [source_to_id.get(piece, UNK_ID) for piece in pieces] + [EOS_ID]

    def decode(ids):
        clean = [token for token in ids if token not in (BOS_ID, PAD_ID, EOS_ID)]
        return sp.decode([target_to_symbol.get(token, "<unk>") for token in clean]).strip()

    started = time.time()
    rows = prior.to_dict(orient="records") if len(prior) else []
    for language, target_code in LANGS.items():
        pending = source[~source.sample_id.map(lambda item: (item, language) in completed)]
        pending_rows = list(pending.itertuples(index=False))
        batch_size = 1
        for offset in range(0, len(pending_rows), batch_size):
            batch_rows = pending_rows[offset:offset + batch_size]
            encoded = [encode(row.question_en, target_code)[:255] for row in batch_rows]
            max_length = max(map(len, encoded))
            input_ids = torch.full((len(encoded), max_length), PAD_ID, dtype=torch.long)
            attention_mask = torch.zeros_like(input_ids)
            for index, ids in enumerate(encoded):
                input_ids[index, :len(ids)] = torch.tensor(ids, dtype=torch.long)
                attention_mask[index, :len(ids)] = 1
            with torch.no_grad():
                generated = model.generate(
                    input_ids=input_ids,
                    attention_mask=attention_mask,
                    decoder_start_token_id=EOS_ID,
                    num_beams=2,
                    max_new_tokens=256,
                    early_stopping=True,
                    no_repeat_ngram_size=3,
                    repetition_penalty=1.3,
                )
            translations = [decode(tokens.tolist()) for tokens in generated]
            for row, translation in zip(batch_rows, translations):
                rows.append({
                    "sample_id": row.sample_id,
                    "q_id": row.q_id,
                    "arm": row.arm,
                    "theme": row.theme,
                    "source_en": row.question_en,
                    "target_language": language,
                    "target_code": target_code,
                    "mt_model": "ltrciiith/bhashaverse",
                    "translation": translation,
                })
            pd.DataFrame(rows).to_csv(output_path, index=False, quoting=csv.QUOTE_MINIMAL)
            print(f"{language} {min(offset + batch_size, len(pending_rows))}/{len(pending_rows)}", flush=True)
    final = pd.DataFrame(rows)
    report = {
        "status": "complete",
        "host": socket.gethostname(),
        "device": "cpu",
        "model": "ltrciiith/bhashaverse",
        "inference": "official custom SPM/fairseq ID mapping; CPU beam=2",
        "source_items": int(final.sample_id.nunique()),
        "translations": len(final),
        "per_language": final.target_language.value_counts().to_dict(),
        "seconds_this_run": round(time.time() - started, 3),
    }
    (OUT / "bhashaverse_run_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
