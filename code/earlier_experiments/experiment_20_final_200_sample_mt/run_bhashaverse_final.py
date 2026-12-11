#!/usr/bin/env python3
"""Resumable BhashaVerse translation using its official HF inference implementation."""
import argparse,importlib.util,json
from pathlib import Path

LANGS={'bn':'ben','ta':'tam','te':'tel'}
ap=argparse.ArgumentParser();ap.add_argument('--input',required=True);ap.add_argument('--output',required=True)
ap.add_argument('--official-script',required=True);ap.add_argument('--languages',nargs='+',default=['bn','ta','te'])
ap.add_argument('--batch-size',type=int,default=4);ap.add_argument('--limit',type=int,default=0)
a=ap.parse_args()
spec=importlib.util.spec_from_file_location('bhashaverse_official',a.official_script)
official=importlib.util.module_from_spec(spec);spec.loader.exec_module(official)
rows=[json.loads(x) for x in open(a.input,encoding='utf-8') if x.strip()]
if a.limit:rows=rows[:a.limit]
out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);done=set()
if out.exists():
    for line in open(out,encoding='utf-8'):
        x=json.loads(line);done.add((x['text_id'],x['target_language']))
with out.open('a',encoding='utf-8') as f:
    for lang in a.languages:
        pending=[r for r in rows if (r['text_id'],lang) not in done]
        for start in range(0,len(pending),a.batch_size):
            block=pending[start:start+a.batch_size]
            translated=official.translate_batch([x['source_text'] for x in block],'eng',LANGS[lang],a.batch_size)
            for row,text in zip(block,translated):
                result={**row,'target_language':lang,'target_language_model_code':LANGS[lang],
                        'mt_model':'BhashaVerse','translation':text.strip(),'status':'success' if text.strip() else 'failed'}
                f.write(json.dumps(result,ensure_ascii=False)+'\n');f.flush()
            print(lang,min(start+a.batch_size,len(pending)),'/',len(pending),flush=True)
