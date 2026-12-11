#!/usr/bin/env python3
import argparse, json, re
TOKEN_RE = re.compile(r"\S+", re.UNICODE)
ap=argparse.ArgumentParser(); ap.add_argument('--input',required=True); ap.add_argument('--output',required=True); a=ap.parse_args()
with open(a.output,'w',encoding='utf-8') as out:
    for line in open(a.input,encoding='utf-8'):
        x=json.loads(line); s=' '.join(TOKEN_RE.findall(x['source_text'])); t=' '.join(TOKEN_RE.findall(x['target_text']))
        out.write(f'{s} ||| {t}\n')
