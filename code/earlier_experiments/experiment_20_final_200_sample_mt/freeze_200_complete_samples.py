#!/usr/bin/env python3
"""Freeze 100 Sakhi and 100 MTS-Dialog two-turn samples for the final report."""
import argparse,csv,json
from collections import Counter,defaultdict
from pathlib import Path

ap=argparse.ArgumentParser();ap.add_argument('--input',required=True);ap.add_argument('--outdir',required=True)
a=ap.parse_args(); rows=[json.loads(x) for x in open(a.input,encoding='utf-8') if x.strip()]
by_record=defaultdict(list)
for row in rows:by_record[(row['dataset'],row['record_id'])].append(row)
selected=[]; dialogues=[]
for dataset in ['Sakhi','MTS-Dialog']:
    record_ids=sorted(rid for ds,rid in by_record if ds==dataset)[:100]
    if len(record_ids)!=100:raise ValueError(f'{dataset}: expected 100 records, found {len(record_ids)}')
    for rid in record_ids:
        source=sorted(by_record[(dataset,rid)],key=lambda x:x['component'])
        if len(source)!=2:raise ValueError(f'{dataset}/{rid}: expected two turns, found {len(source)}')
        turns=[]
        for part,row in enumerate(source,1):
            item={'text_id':f'{rid}_p{part}','record_id':rid,'dataset':dataset,'part':part,
                  'speaker_or_role':row['role'],'source_language':'en','source_text':row['source_text']}
            selected.append(item);turns.append(item)
        dialogues.append({'dataset':dataset,'record_id':rid,'turns':turns})
out=Path(a.outdir);out.mkdir(parents=True,exist_ok=True)
with (out/'frozen_turns_400.jsonl').open('w',encoding='utf-8') as f:
    for row in selected:f.write(json.dumps(row,ensure_ascii=False)+'\n')
with (out/'frozen_dialogues_200.jsonl').open('w',encoding='utf-8') as f:
    for row in dialogues:f.write(json.dumps(row,ensure_ascii=False)+'\n')
fields=['text_id','record_id','dataset','part','speaker_or_role','source_language','source_text']
with (out/'frozen_turns_400.csv').open('w',encoding='utf-8',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(selected)
summary={'dialogues':len(dialogues),'turns':len(selected),
         'dialogues_by_dataset':dict(Counter(x['dataset'] for x in dialogues)),
         'turns_by_dataset':dict(Counter(x['dataset'] for x in selected))}
(out/'frozen_manifest_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary))
