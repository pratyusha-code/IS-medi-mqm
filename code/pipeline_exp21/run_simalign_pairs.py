#!/usr/bin/env python3
"""SimAlign (XLM-R base, bpe) on the pair file. Resumable. Usage: run_simalign_pairs.py IN OUT [model]"""
import sys, json, os, torch
from simalign import SentenceAligner
inp, out = sys.argv[1:3]; model = sys.argv[3] if len(sys.argv) > 3 else "xlm-roberta-base"
dev = "cuda" if torch.cuda.is_available() else "cpu"
al = SentenceAligner(model=model, token_type="bpe", matching_methods="mai", device=dev)
rows = [json.loads(x) for x in open(inp, encoding="utf-8") if x.strip()]
done = set()
if os.path.exists(out): done = {json.loads(x)["pair_id"] for x in open(out, encoding="utf-8") if x.strip()}
MAXW = 200; n = 0
with open(out, "a", encoding="utf-8") as f:
    for r in rows:
        if r["pair_id"] in done: continue
        s, t = r["source_tokens"][:MAXW], r["target_tokens"][:MAXW]
        a = al.get_word_aligns(s, t)
        res = {**r, "alignment_model": "SimAlign/XLM-R(itermax)",
               "alignment_links": sorted([list(p) for p in a["itermax"]]),
               "alignment_links_argmax": sorted([list(p) for p in a["inter"]]),
               "truncated": len(r["source_tokens"]) > MAXW or len(r["target_tokens"]) > MAXW, "device": dev}
        f.write(json.dumps(res, ensure_ascii=False) + "\n"); n += 1
        if n % 100 == 0: f.flush(); print(n, flush=True)
print("done", n, "new rows, device", dev)
