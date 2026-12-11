#!/usr/bin/env python3
"""Expand the frozen set to 50 Sakhi + 50 MTS-Dialog complete two-turn dialogues."""
import argparse,csv,json
from collections import defaultdict,Counter
from pathlib import Path

ap=argparse.ArgumentParser(); ap.add_argument('--sources',required=True); ap.add_argument('--existing',required=True); ap.add_argument('--outdir',required=True)
a=ap.parse_args()
sources=[json.loads(x) for x in open(a.sources,encoding='utf-8') if x.strip()]
existing=[json.loads(x) for x in open(a.existing,encoding='utf-8') if x.strip()]
existing_ids=defaultdict(list)
for d in existing: existing_ids[d['dataset']].append(d['record_id'])
by_record=defaultdict(list)
for r in sources: by_record[(r['dataset'],r['record_id'])].append(r)
selected=[]
for ds in ['Sakhi','MTS-Dialog']:
    ids=list(existing_ids[ds])
    ids += [rid for (d,rid) in sorted(by_record) if d==ds and rid not in ids][:50-len(ids)]
    for rid in ids:
        for j,r in enumerate(sorted(by_record[(ds,rid)],key=lambda x:x['component']),1):
            selected.append({'text_id':f'{rid}_p{j}','record_id':rid,'dataset':ds,'part':j,
                             'speaker_or_role':r['role'],'source_language':'en','source_text':r['source_text']})
out=Path(a.outdir); out.mkdir(parents=True,exist_ok=True)
turns=out/'selected_turns_200.jsonl'
with turns.open('w',encoding='utf-8') as f:
    for r in selected:f.write(json.dumps(r,ensure_ascii=False)+'\n')
fields=['text_id','record_id','dataset','part','speaker_or_role','source_language','source_text']
with (out/'selected_turns_200.csv').open('w',encoding='utf-8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(selected)
group=defaultdict(list)
for r in selected:group[(r['dataset'],r['record_id'])].append(r)
with (out/'selected_dialogues_100.jsonl').open('w',encoding='utf-8') as f:
    for (ds,rid),turns2 in sorted(group.items()):
        f.write(json.dumps({'dataset':ds,'record_id':rid,'turns':turns2},ensure_ascii=False)+'\n')
print(json.dumps({'dialogues':len(group),'turns':len(selected),'by_dataset':dict(Counter(x['dataset'] for x in selected))}))
