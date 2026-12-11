#!/usr/bin/env python3
"""Resumable IndicTrans2 translation on a selected CSV using one GPU."""
import argparse,csv,json,time
from pathlib import Path
import torch
from IndicTransToolkit.processor import IndicProcessor
from transformers import AutoModelForSeq2SeqLM,AutoTokenizer

LANGS={'bn':'ben_Beng','ta':'tam_Taml','te':'tel_Telu'}
ap=argparse.ArgumentParser(); ap.add_argument('--input',required=True); ap.add_argument('--output',required=True)
ap.add_argument('--batch-size',type=int,default=4); ap.add_argument('--languages',nargs='+',default=['bn','ta','te']); a=ap.parse_args()
rows=list(csv.DictReader(open(a.input,encoding='utf-8'))); out=Path(a.output); out.parent.mkdir(parents=True,exist_ok=True)
done=set()
if out.exists():
    for x in open(out,encoding='utf-8'):
        r=json.loads(x); done.add((r['text_id'],r['target_language']))
model_id='ai4bharat/indictrans2-en-indic-1B'; tok=AutoTokenizer.from_pretrained(model_id,trust_remote_code=True)
model=AutoModelForSeq2SeqLM.from_pretrained(model_id,trust_remote_code=True,torch_dtype=torch.float16).cuda().eval()
proc=IndicProcessor(inference=True); start=time.time()
with out.open('a',encoding='utf-8') as f:
  for lang in a.languages:
    pending=[r for r in rows if (r['text_id'],lang) not in done]
    for i in range(0,len(pending),a.batch_size):
      block=pending[i:i+a.batch_size]; text=[r['source_text'] for r in block]
      prep=proc.preprocess_batch(text,src_lang='eng_Latn',tgt_lang=LANGS[lang])
      enc={k:v.cuda() for k,v in tok(prep,truncation=True,padding=True,return_tensors='pt').items()}
      with torch.inference_mode(): gen=model.generate(**enc,max_length=512,num_beams=1,do_sample=False,use_cache=False)
      dec=proc.postprocess_batch(tok.batch_decode(gen,skip_special_tokens=True),lang=LANGS[lang])
      for r,t in zip(block,dec):
        f.write(json.dumps({**r,'target_language':lang,'mt_model':'IndicTrans2','translation':t.strip()},ensure_ascii=False)+'\n'); f.flush()
      print(lang,min(i+a.batch_size,len(pending)),'/',len(pending),flush=True)
print(json.dumps({'status':'complete','turns':len(rows),'seconds':round(time.time()-start,1)}))
