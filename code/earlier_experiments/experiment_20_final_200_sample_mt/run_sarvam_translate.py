#!/usr/bin/env python3
"""Resumable Sarvam-Translate inference for the frozen Medi-MQM turns."""
import argparse,json,time
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer

MODEL='sarvamai/sarvam-translate'; LANGS={'bn':'Bengali','ta':'Tamil','te':'Telugu'}
ap=argparse.ArgumentParser();ap.add_argument('--input',required=True);ap.add_argument('--output',required=True)
ap.add_argument('--languages',nargs='+',default=['bn','ta','te']);ap.add_argument('--limit',type=int,default=0)
ap.add_argument('--max-new-tokens',type=int,default=512);a=ap.parse_args()
rows=[json.loads(x) for x in open(a.input,encoding='utf-8') if x.strip()]
if a.limit:rows=rows[:a.limit]
out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True);done=set()
if out.exists():
    for line in open(out,encoding='utf-8'):
        x=json.loads(line)
        if x.get('translation','').strip():done.add((x['text_id'],x['target_language']))
tokenizer=AutoTokenizer.from_pretrained(MODEL)
max_memory={i:'9GiB' for i in range(torch.cuda.device_count())};max_memory['cpu']='48GiB'
model=AutoModelForCausalLM.from_pretrained(MODEL,torch_dtype=torch.float32,device_map='auto',
                                           max_memory=max_memory,low_cpu_mem_usage=True).eval()
device=next(model.parameters()).device;started=time.time()
with out.open('a',encoding='utf-8') as f:
  for lang in a.languages:
    pending=[r for r in rows if (r['text_id'],lang) not in done]
    for i,row in enumerate(pending,1):
      messages=[{'role':'system','content':f'Translate the text below to {LANGS[lang]}.'},
                {'role':'user','content':row['source_text']}]
      prompt=tokenizer.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
      inputs=tokenizer(prompt,return_tensors='pt').to(device);n=inputs['input_ids'].shape[-1]
      with torch.inference_mode():gen=model.generate(**inputs,max_new_tokens=a.max_new_tokens,do_sample=False)
      text=tokenizer.decode(gen[0][n:],skip_special_tokens=True).strip()
      result={**row,'target_language':lang,'mt_model':'sarvamai/sarvam-translate',
              'translation':text,'status':'success' if text else 'failed'}
      f.write(json.dumps(result,ensure_ascii=False)+'\n');f.flush();print(lang,i,'/',len(pending),flush=True)
print(json.dumps({'seconds':round(time.time()-started,1)}))
