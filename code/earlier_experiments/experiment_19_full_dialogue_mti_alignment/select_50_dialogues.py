#!/usr/bin/env python3
"""Select 25 entity-rich complete dialogues from Sakhi and MTS-Dialog."""
import argparse, csv, json
from collections import Counter, defaultdict
from pathlib import Path

def read_jsonl(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f if x.strip()]

ap=argparse.ArgumentParser()
ap.add_argument("--sources",required=True)
ap.add_argument("--ner",nargs="+",required=True)
ap.add_argument("--outdir",required=True)
a=ap.parse_args()
sources=read_jsonl(a.sources)
entity_counts=Counter()
labels=defaultdict(Counter)
for p in a.ner:
    for r in read_jsonl(p):
        n=len(r.get("entities",[])); entity_counts[r["record_id"]]+=n
        for e in r.get("entities",[]): labels[r["record_id"]][e["label"]]+=1
by_record=defaultdict(list)
for r in sources: by_record[(r["dataset"],r["record_id"])].append(r)
selected=[]
for dataset in ["Sakhi","MTS-Dialog"]:
    candidates=[]
    for (ds,rid),parts in by_record.items():
        if ds!=dataset or len(parts)<2: continue
        parts=sorted(parts,key=lambda x:x.get("part",0))
        score=entity_counts[rid]
        # Entity-rich first, then deterministic record ID.
        candidates.append((-score,rid,parts))
    for neg,rid,parts in sorted(candidates)[:25]:
        selected.extend(parts)
out=Path(a.outdir); out.mkdir(parents=True,exist_ok=True)
with (out/"selected_turns_100.jsonl").open("w",encoding="utf-8") as f:
    for r in selected: f.write(json.dumps(r,ensure_ascii=False)+"\n")
fields=["text_id","record_id","dataset","part","speaker_or_role","source_language","source_text"]
with (out/"selected_turns_100.csv").open("w",encoding="utf-8",newline="") as f:
    w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
    for r in selected: w.writerow({k:r.get(k,"") for k in fields})
records=defaultdict(list)
for r in selected: records[(r["dataset"],r["record_id"])].append(r)
with (out/"selected_dialogues_50.jsonl").open("w",encoding="utf-8") as f:
    for (ds,rid),parts in sorted(records.items()):
        obj={"dataset":ds,"record_id":rid,"entity_count_existing":entity_counts[rid],
             "existing_labels":dict(labels[rid]),"turns":sorted(parts,key=lambda x:x.get("part",0))}
        f.write(json.dumps(obj,ensure_ascii=False)+"\n")
summary={"dialogues":len(records),"turns":len(selected),
         "by_dataset_dialogues":dict(Counter(k[0] for k in records)),
         "by_dataset_turns":dict(Counter(r["dataset"] for r in selected))}
(out/"selection_summary.json").write_text(json.dumps(summary,indent=2),encoding="utf-8")
print(json.dumps(summary))
