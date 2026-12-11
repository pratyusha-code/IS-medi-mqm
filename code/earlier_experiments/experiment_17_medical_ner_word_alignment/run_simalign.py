#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path

TOKEN_RE = re.compile(r"\S+", re.UNICODE)


def tokens_with_offsets(text):
    found = list(TOKEN_RE.finditer(text))
    return [m.group(0) for m in found], [(m.start(), m.end()) for m in found]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--device", default="cuda")
    args = ap.parse_args()
    from simalign import SentenceAligner
    aligner = SentenceAligner(model="xlmr", token_type="bpe", matching_methods="mai", device=args.device)
    rows = [json.loads(x) for x in open(args.input, encoding="utf-8") if x.strip()]
    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for i, row in enumerate(rows, 1):
            src, src_off = tokens_with_offsets(row["source_text"])
            tgt, tgt_off = tokens_with_offsets(row["target_text"])
            src_total, tgt_total = len(src), len(tgt)
            # Keep inference within encoder limits and prevent pathological noisy MT
            # outputs from dominating the pilot. Truncation is recorded explicitly.
            src, src_off = src[:200], src_off[:200]
            tgt, tgt_off = tgt[:200], tgt_off[:200]
            aligns = aligner.get_word_aligns(src, tgt)
            links = sorted([list(x) for x in aligns.get("mwmf", aligns.get("inter", []))])
            f.write(json.dumps({**row, "alignment_model": "SimAlign/XLM-R", "source_tokens": src,
                                "source_token_offsets": src_off, "target_tokens": tgt,
                                "target_token_offsets": tgt_off, "alignment_links": links,
                                "source_token_count_original": src_total,
                                "target_token_count_original": tgt_total,
                                "source_truncated": src_total > 200,
                                "target_truncated": tgt_total > 200}, ensure_ascii=False) + "\n")
            if i % 25 == 0: print(f"SimAlign: {i}/{len(rows)}", flush=True)
    print(json.dumps({"model": "SimAlign/XLM-R", "pairs": len(rows)}))


if __name__ == "__main__":
    main()
