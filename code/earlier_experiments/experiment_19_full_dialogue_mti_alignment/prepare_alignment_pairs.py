#!/usr/bin/env python3
import argparse,json
from pathlib import Path
ap=argparse.ArgumentParser(); ap.add_argument('--translations',nargs='+',required=True); ap.add_argument('--output',required=True); a=ap.parse_args()
rows=[]
for p in a.translations:
    if not Path(p).exists(): continue
    rows += [json.loads(x) for x in open(p,encoding='utf-8') if x.strip()]
out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
with out.open('w',encoding='utf-8') as f:
    for r in rows:
        model=r.get('mt_model','unknown'); tgt=r.get('translation',r.get('target_text',''))
        x={**r,'source_id':r['text_id'],'pair_id':f"{r['text_id']}|{r['target_language']}|{model}",
           'component':f"Part {r.get('part','')}",'role':r.get('speaker_or_role',''),
           'target_text':tgt,'mt_model':model}
        f.write(json.dumps(x,ensure_ascii=False)+'\n')
print(json.dumps({'pairs':len(rows),'output':str(out)}))
