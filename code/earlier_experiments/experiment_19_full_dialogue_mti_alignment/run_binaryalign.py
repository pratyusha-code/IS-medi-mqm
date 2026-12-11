#!/usr/bin/env python3
"""Run the released BinaryAlign Align6 checkpoint and emit project-compatible JSONL."""
import argparse, json
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
from transformers import AutoConfig, AutoTokenizer

from binaryalign.dataset import SpanTokenDataset
from binaryalign.models import DebertaForBinaryTokenClassification


ap = argparse.ArgumentParser()
ap.add_argument("--input", required=True)
ap.add_argument("--model", required=True)
ap.add_argument("--output", required=True)
ap.add_argument("--threshold", type=float, default=0.5)
ap.add_argument("--batch-size", type=int, default=8)
a = ap.parse_args()

rows = [json.loads(x) for x in open(a.input, encoding="utf-8") if x.strip()]
tokenizer = AutoTokenizer.from_pretrained(a.model)
config = AutoConfig.from_pretrained(a.model)
model = DebertaForBinaryTokenClassification.from_pretrained(a.model, config=config)
device = "cuda" if torch.cuda.is_available() else "cpu"
model.to(device).eval()


@torch.no_grad()
def direction_probs(sample, reverse=False):
    found = defaultdict(list)
    input_ids = sample["input_ids"]
    masks = sample["attention_mask"]
    bpe2word = sample["bpe2word_map"].tolist()
    for start in range(0, len(input_ids), a.batch_size):
        ids = input_ids[start:start+a.batch_size].to(device)
        attn = masks[start:start+a.batch_size].to(device)
        probs = torch.sigmoid(model(ids, attention_mask=attn).logits[:, :, 0]).cpu()
        for local_i, sentence_probs in enumerate(probs):
            source_i = start + local_i
            for token_i, probability in enumerate(sentence_probs):
                target_i = bpe2word[token_i] if token_i < len(bpe2word) else -1
                if target_i != -1:
                    key = (target_i, source_i) if reverse else (source_i, target_i)
                    found[key].append(float(probability))
    return {k: max(v) for k, v in found.items()}


out = Path(a.output)
out.parent.mkdir(parents=True, exist_ok=True)
with out.open("w", encoding="utf-8") as f:
    for n, row in enumerate(rows, 1):
        src, tgt = row["source_tokens"], row["target_tokens"]
        ds = SpanTokenDataset(tokenizer, [" ".join(src)], [" ".join(tgt)], [""],
                              do_inference=True, context_sep=" [WORD_SEP] ")
        forward, backward = ds[0]
        p1, p2 = direction_probs(forward), direction_probs(backward, reverse=True)
        keys = set(p1) | set(p2)
        links = sorted([list(k) for k in keys if (p1.get(k, 0.0)+p2.get(k, 0.0))/2 > a.threshold])
        result = {**row, "alignment_model": "BinaryAlign/Align6", "alignment_links": links,
                  "binaryalign_threshold": a.threshold,
                  "binaryalign_combine": "bidirectional average",
                  "binaryalign_checkpoint": "official released models/align6"}
        f.write(json.dumps(result, ensure_ascii=False)+"\n")
        if n % 10 == 0:
            print(n, len(rows), flush=True)
print(json.dumps({"pairs": len(rows), "device": device}))
