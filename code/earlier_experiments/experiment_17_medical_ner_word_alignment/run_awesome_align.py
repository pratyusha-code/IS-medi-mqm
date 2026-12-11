#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path

TOKEN_RE = re.compile(r"\S+", re.UNICODE)


def toks(text):
    found = list(TOKEN_RE.finditer(text))
    return [m.group(0) for m in found], [(m.start(), m.end()) for m in found]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--alignments", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    rows = [json.loads(x) for x in open(args.input, encoding="utf-8") if x.strip()]
    lines = Path(args.alignments).read_text(encoding="utf-8").splitlines()
    if len(lines) != len(rows):
        raise ValueError(f"alignment count {len(lines)} != input count {len(rows)}")
    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for row, line in zip(rows, lines):
            src, src_off = toks(row["source_text"]); tgt, tgt_off = toks(row["target_text"])
            links = sorted([[int(a), int(b)] for a, b in (x.split("-") for x in line.split())])
            f.write(json.dumps({**row, "alignment_model": "AWESOME-align/mBERT",
                                "source_tokens": src, "source_token_offsets": src_off,
                                "target_tokens": tgt, "target_token_offsets": tgt_off,
                                "alignment_links": links}, ensure_ascii=False) + "\n")
    print(json.dumps({"model": "AWESOME-align/mBERT", "pairs": len(rows)}))


if __name__ == "__main__":
    main()
