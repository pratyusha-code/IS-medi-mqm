#!/usr/bin/env python3
"""Run multiple official Stanza biomedical/clinical NER packages."""
import argparse,json
from pathlib import Path
import stanza

ap=argparse.ArgumentParser(); ap.add_argument('--input',required=True); ap.add_argument('--output',required=True)
ap.add_argument('--models',nargs='+',default=['i2b2','radiology','anatem','bc5cdr','bionlp13cg','ncbi_disease'])
a=ap.parse_args(); rows=[json.loads(x) for x in open(a.input,encoding='utf-8') if x.strip()]
pipelines={}
for model in a.models:
    try:
        pipelines[model]=stanza.Pipeline('en',package=None,processors={'tokenize':'default','ner':model},use_gpu=False,verbose=False)
    except Exception:
        stanza.download('en',package=None,processors={'tokenize':'default','ner':model},verbose=False)
        pipelines[model]=stanza.Pipeline('en',package=None,processors={'tokenize':'default','ner':model},use_gpu=False,verbose=False)
out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
with out.open('w',encoding='utf-8') as f:
    for i,r in enumerate(rows,1):
        allents=[]
        for model,nlp in pipelines.items():
            for e in nlp(r['source_text']).ents:
                allents.append({'text':e.text,'label':e.type,'start_char':e.start_char,'end_char':e.end_char,'mti_model':model})
        f.write(json.dumps({**r,'entities':allents},ensure_ascii=False)+'\n')
        if i%10==0: print(f'{i}/{len(rows)}',flush=True)
print(json.dumps({'turns':len(rows),'models':a.models}))
