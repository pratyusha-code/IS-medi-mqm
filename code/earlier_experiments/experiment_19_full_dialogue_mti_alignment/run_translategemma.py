#!/usr/bin/env python3
"""Translate with Google's open TranslateGemma model (not the Google Translate API)."""
import argparse, json, os, platform, time
from pathlib import Path

import pandas as pd
import torch
from transformers import AutoModelForImageTextToText, AutoProcessor

MODEL="google/translategemma-4b-it"
LANGS={"bn":"bn","ta":"ta","te":"te"}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--input",required=True); ap.add_argument("--output",required=True)
    ap.add_argument("--languages",nargs="+",choices=sorted(LANGS),default=sorted(LANGS))
    ap.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--dtype", choices=("fp16","fp32"), default="fp16")
    ap.add_argument("--device-map", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args=ap.parse_args(); torch.set_num_threads(min(18,os.cpu_count() or 1))
    device = "cuda" if args.device == "auto" and torch.cuda.is_available() else args.device
    if device == "auto": device = "cpu"
    dtype = torch.float32 if args.dtype == "fp32" or device == "cpu" else torch.float16
    rows=pd.read_csv(args.input).fillna("").to_dict(orient="records")
    if args.limit: rows=rows[:args.limit]
    out=Path(args.output); out.parent.mkdir(parents=True,exist_ok=True); completed=set()
    if out.exists():
        for line in out.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r=json.loads(line); completed.add((r["text_id"],r["target_language"]))
    processor=AutoProcessor.from_pretrained(MODEL)
    load_kwargs=dict(torch_dtype=dtype,low_cpu_mem_usage=True,attn_implementation="eager")
    if args.device_map:
        load_kwargs["device_map"]="auto"
        load_kwargs["max_memory"]={i:"9GiB" for i in range(torch.cuda.device_count())}
        load_kwargs["max_memory"]["cpu"]="48GiB"
    model=AutoModelForImageTextToText.from_pretrained(MODEL,**load_kwargs)
    if not args.device_map: model=model.to(device)
    model.eval()
    started=time.time()
    with out.open("a",encoding="utf-8") as fh:
        for lang in args.languages:
            code=LANGS[lang]
            pending=[r for r in rows if (r["text_id"],lang) not in completed]
            for i,row in enumerate(pending,1):
                messages=[{"role":"user","content":[{"type":"text","source_lang_code":"en",
                           "target_lang_code":code,"text":row["source_text"]}]}]
                inputs=processor.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,
                                                     return_dict=True,return_tensors="pt")
                input_device=next(model.parameters()).device
                inputs={k:v.to(input_device) for k,v in inputs.items()}
                input_len=inputs["input_ids"].shape[-1]
                with torch.inference_mode():
                    gen=model.generate(**inputs,max_new_tokens=args.max_new_tokens,do_sample=False)
                # Decoder-only variants return prompt+generation, while some
                # Gemma3 image-text configurations return only generated IDs.
                # Do not slice away the complete output in the latter case.
                ids = gen[0][input_len:] if gen.shape[-1] > input_len else gen[0]
                tr=processor.decode(ids,skip_special_tokens=True).strip()
                result={**row,"target_language":lang,"target_code":code,"mt_model":MODEL,"translation":tr}
                fh.write(json.dumps(result,ensure_ascii=False)+"\n"); fh.flush()
                print(lang,i,"/",len(pending),flush=True)
    print(json.dumps({"status":"complete","host":platform.node(),"device":device,
                      "seconds":round(time.time()-started,2)}))

if __name__ == "__main__": main()
