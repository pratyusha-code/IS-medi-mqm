#!/usr/bin/env python3
"""Reuse validated local TranslateGemma records matching the expanded frozen set."""
import argparse,json

ap=argparse.ArgumentParser();ap.add_argument('--turns',required=True);ap.add_argument('--question-json',required=True)
ap.add_argument('--small-jsonl',required=True);ap.add_argument('--current',required=True);ap.add_argument('--output',required=True)
a=ap.parse_args()
turns=[json.loads(x) for x in open(a.turns,encoding='utf-8') if x.strip()]
by_text={x['source_text']:x for x in turns}; by_id={x['text_id']:x for x in turns}
found={}
old=json.load(open(a.question_json,encoding='utf-8'))['samples']
for x in old:
    base=by_text.get(x['source_text'])
    if base and x.get('translation','').strip():
        lang=x['target_language'];found[(base['text_id'],lang)]={**base,'target_language':lang,'target_code':lang,
            'mt_model':'google/translategemma-4b-it','translation':x['translation'].strip(),'reused_from_local':True}
for line in open(a.small_jsonl,encoding='utf-8'):
    x=json.loads(line);base=by_id.get(x['text_id'])
    if base and x.get('translation','').strip():
        lang=x['target_language'];found[(base['text_id'],lang)]={**base,'target_language':lang,'target_code':lang,
            'mt_model':'google/translategemma-4b-it','translation':x['translation'].strip(),'reused_from_local':True}
for line in open(a.current,encoding='utf-8'):
    x=json.loads(line)
    if x.get('translation','').strip():found[(x['text_id'],x['target_language'])]=x
with open(a.output,'w',encoding='utf-8') as f:
    for x in found.values():f.write(json.dumps(x,ensure_ascii=False)+'\n')
print(json.dumps({'reused_or_completed':len(found)}))
