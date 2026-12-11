#!/usr/bin/env python3
import argparse
import json
from pathlib import Path


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--model", choices=["stanza_i2b2", "scispacy_bc5cdr"], required=True)
    args = ap.parse_args()
    rows = read_jsonl(args.input)

    if args.model == "stanza_i2b2":
        import stanza
        try:
            nlp = stanza.Pipeline("en", package={"tokenize": "mimic", "ner": "i2b2"}, processors="tokenize,ner",
                                  use_gpu=False, verbose=False)
        except Exception:
            stanza.download("en", package="mimic", processors={"tokenize": "mimic", "ner": "i2b2"}, verbose=False)
            nlp = stanza.Pipeline("en", package={"tokenize": "mimic", "ner": "i2b2"}, processors="tokenize,ner",
                                  use_gpu=False, verbose=False)
        def extract(text):
            doc = nlp(text)
            return [{"text": e.text, "label": e.type, "start_char": e.start_char, "end_char": e.end_char}
                    for e in doc.ents]
    else:
        import spacy
        nlp = spacy.load("en_ner_bc5cdr_md")
        def extract(text):
            doc = nlp(text)
            return [{"text": e.text, "label": e.label_, "start_char": e.start_char, "end_char": e.end_char}
                    for e in doc.ents]

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    entity_count = 0
    with out.open("w", encoding="utf-8") as f:
        for i, row in enumerate(rows, 1):
            entities = extract(row["source_text"])
            entity_count += len(entities)
            f.write(json.dumps({**row, "ner_model": args.model, "entities": entities}, ensure_ascii=False) + "\n")
            if i % 25 == 0:
                print(f"{args.model}: {i}/{len(rows)}", flush=True)
    print(json.dumps({"model": args.model, "records": len(rows), "entities": entity_count}))


if __name__ == "__main__":
    main()
