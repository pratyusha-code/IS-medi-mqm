#!/usr/bin/env python3
"""Exploratory POS-constrained filtering of existing SimAlign Tamil/Telugu links.

This is not the unreleased fine-tuned model from James & Krishnamurthy (2025).
"""
import argparse,json
from pathlib import Path
import stanza

ap=argparse.ArgumentParser(); ap.add_argument('--input',required=True); ap.add_argument('--output',required=True); ap.add_argument('--cache',required=True)
a=ap.parse_args(); stanza.resources.common.DEFAULT_MODEL_DIR=a.cache
rows=[json.loads(x) for x in open(a.input,encoding='utf-8') if x.strip() and json.loads(x)['target_language'] in {'ta','te'}]
langs={'ta':'ta','te':'te'}; pipes={}
for code in langs:
    try: pipes[code]=stanza.Pipeline(code,processors='tokenize,pos',tokenize_pretokenized=True,use_gpu=False,verbose=False,dir=a.cache)
    except Exception:
        stanza.download(code,processors='tokenize,pos',verbose=False,model_dir=a.cache)
        pipes[code]=stanza.Pipeline(code,processors='tokenize,pos',tokenize_pretokenized=True,use_gpu=False,verbose=False,dir=a.cache)
try: en=stanza.Pipeline('en',processors='tokenize,pos',tokenize_pretokenized=True,use_gpu=False,verbose=False,dir=a.cache)
except Exception:
    stanza.download('en',processors='tokenize,pos',verbose=False,model_dir=a.cache); en=stanza.Pipeline('en',processors='tokenize,pos',tokenize_pretokenized=True,use_gpu=False,verbose=False,dir=a.cache)

nominal={'NOUN','PROPN','ADJ'}; functional={'ADP','AUX','CCONJ','SCONJ','DET','PART','PRON'}
def tags(pipe,toks):
    d=pipe([toks]); return [w.upos for s in d.sentences for w in s.words]
def ok(a,b): return a==b or (a in nominal and b in nominal) or (a in functional and b in functional)

out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
with out.open('w',encoding='utf-8') as f:
  for i,r in enumerate(rows,1):
    st=tags(en,r['source_tokens']); tt=tags(pipes[r['target_language']],r['target_tokens'])
    kept=[[s,t] for s,t in r['alignment_links'] if s<len(st) and t<len(tt) and ok(st[s],tt[t])]
    x={**r,'alignment_model':'POS-constrained SimAlign (exploratory; not paper checkpoint)','alignment_links':kept,
       'source_upos':st,'target_upos':tt,'method_warning':'Heuristic POS filtering; published POS-fine-tuned checkpoint/data were not released.'}
    f.write(json.dumps(x,ensure_ascii=False)+'\n')
    if i%25==0: print(i,len(rows),flush=True)
print(json.dumps({'pairs':len(rows)}))
