#!/usr/bin/env python3
import argparse,collections,json
from pathlib import Path
def jl(p): return [json.loads(x) for x in open(p,encoding='utf-8') if x.strip()]
ap=argparse.ArgumentParser(); ap.add_argument('--mti',required=True); ap.add_argument('--alignment',required=True); ap.add_argument('--output',required=True); a=ap.parse_args()
mti={r['text_id']:r for r in jl(a.mti)}; out=[]
for r in jl(a.alignment):
    links=collections.defaultdict(list)
    for s,t in r['alignment_links']: links[s].append(t)
    for e in mti.get(r['source_id'],{}).get('entities',[]):
        sids=[i for i,(x,y) in enumerate(r['source_token_offsets']) if x<e['end_char'] and y>e['start_char']]
        tids=sorted({t for s in sids for t in links.get(s,[]) if t<len(r['target_tokens'])})
        out.append({'pair_id':r['pair_id'],'dataset':r['dataset'],'record_id':r['record_id'],'text_id':r['source_id'],
                    'speaker':r.get('role',''),'target_language':r['target_language'],'mt_model':r['mt_model'],
                    'source_text':r['source_text'],'target_text':r['target_text'],'source_MTI_span':e['text'],
                    'MTI_tag':e['label'],'MTI_model':e['mti_model'],'aligner':r['alignment_model'],
                    'target_MTI_span':' '.join(r['target_tokens'][i] for i in tids),'target_token_ids':tids,
                    'has_alignment':bool(tids)})
p=Path(a.output);p.parent.mkdir(parents=True,exist_ok=True)
with p.open('w',encoding='utf-8') as f:
    for x in out:f.write(json.dumps(x,ensure_ascii=False)+'\n')
print(json.dumps({'projections':len(out),'with_span':sum(x['has_alignment'] for x in out)}))
