#!/usr/bin/env python3
"""Build reusable nested JSONL and readable Excel from final MT/MTI outputs."""
import argparse,json
from collections import defaultdict
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment,Font,PatternFill,Border,Side
from openpyxl.utils import get_column_letter

FONTS={'bn':'Kohinoor Bangla','ta':'Tamil Sangam MN','te':'Kohinoor Telugu'}
MODELS=['IndicTrans2','BhashaVerse','IIIT-H OneMT/SSMT API','google/translategemma-4b-it','sarvamai/sarvam-translate']
MODEL_LABEL={'IndicTrans2':'IndicTrans2','BhashaVerse':'BhashaVerse','IIIT-H OneMT/SSMT API':'SSMT/OneMT',
             'google/translategemma-4b-it':'TranslateGemma','sarvamai/sarvam-translate':'Sarvam-Translate'}

def jl(p):
    return [json.loads(x) for x in open(p,encoding='utf-8') if x.strip()] if Path(p).exists() else []

ap=argparse.ArgumentParser();ap.add_argument('--dialogues',required=True);ap.add_argument('--translations',nargs='+',required=True)
ap.add_argument('--mti',required=True);ap.add_argument('--json-output',required=True);ap.add_argument('--excel-output',required=True);a=ap.parse_args()
dialogues=jl(a.dialogues);translations=[]
for p in a.translations:translations+=jl(p)
mt={}
for x in translations:
    if x.get('translation','').strip():mt[(x['text_id'],x['target_language'],x['mt_model'])]=x['translation'].strip()
mti={x['text_id']:x.get('entities',[]) for x in jl(a.mti)}

def source_block(turns):return '\n\n'.join(f"{x['speaker_or_role']}: {x['source_text']}" for x in turns)
def target_block(turns,lang,model):
    vals=[mt.get((x['text_id'],lang,model),'[missing]') for x in turns]
    return '\n'.join(f"{x['speaker_or_role']}: {v}" for x,v in zip(turns,vals))
def mti_block(turns):
    groups=defaultdict(list)
    for t in turns:
        for e in mti.get(t['text_id'],[]):
            item=f"{t['speaker_or_role']} | {e['text']} → {e['label']}"
            if item not in groups[e['mti_model']]:groups[e['mti_model']].append(item)
    order=['i2b2','radiology','anatem','bc5cdr','bionlp13cg','ncbi_disease']
    return '\n\n'.join(f"{name}:\n"+'\n'.join(groups[name]) for name in order if groups[name]) or '[no MTI spans identified]'

records=[]
for d in dialogues:
    turns=sorted(d['turns'],key=lambda x:int(x['part']))
    nested={lang:{MODEL_LABEL[m]:target_block(turns,lang,m) for m in MODELS} for lang in ['bn','ta','te']}
    records.append({'dataset':d['dataset'],'record_id':d['record_id'],'turns':turns,
                    'source_dialogue':source_block(turns),'translations':nested,
                    'mti_by_turn':{t['text_id']:mti.get(t['text_id'],[]) for t in turns}})
jo=Path(a.json_output);jo.parent.mkdir(parents=True,exist_ok=True)
with jo.open('w',encoding='utf-8') as f:
    for x in records:f.write(json.dumps(x,ensure_ascii=False)+'\n')

headers=['dataset','record_id','complete English dialogue','MTI model outputs']
for lang,name in [('bn','Bengali'),('ta','Tamil'),('te','Telugu')]:
    headers += [f'{name}: {MODEL_LABEL[m]}' for m in MODELS]
wb=Workbook();wb.remove(wb.active);thin=Side(style='thin',color='B7C9D6')
for dataset in ['Sakhi','MTS-Dialog']:
    ws=wb.create_sheet(dataset);ws.append(headers)
    for r in [x for x in records if x['dataset']==dataset]:
        turns=r['turns'];row=[dataset,r['record_id'],r['source_dialogue'],mti_block(turns)]
        for lang in ['bn','ta','te']:
            row += [target_block(turns,lang,m) for m in MODELS]
        ws.append(row)
    ws.freeze_panes='C2';ws.auto_filter.ref=ws.dimensions;ws.sheet_view.showGridLines=False
    for c in ws[1]:
        c.fill=PatternFill('solid',fgColor='1F4E78');c.font=Font(name='Arial',bold=True,color='FFFFFF',size=10)
        c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
    for ridx,row in enumerate(ws.iter_rows(min_row=2),2):
        ws.row_dimensions[ridx].height=180
        for c in row:
            c.alignment=Alignment(vertical='top',wrap_text=True);c.border=Border(bottom=thin);c.font=Font(name='Arial',size=9)
            if ridx%2==0:c.fill=PatternFill('solid',fgColor='EAF2F8')
        for idx in range(4,9):row[idx].font=Font(name=FONTS['bn'],size=9)
        for idx in range(9,14):row[idx].font=Font(name=FONTS['ta'],size=9)
        for idx in range(14,19):row[idx].font=Font(name=FONTS['te'],size=9)
    widths=[13,16,55,48]+[48]*15
    for i,w in enumerate(widths,1):ws.column_dimensions[get_column_letter(i)].width=w
eo=Path(a.excel_output);eo.parent.mkdir(parents=True,exist_ok=True);wb.save(eo)
print(json.dumps({'dialogues':len(records),'translations_nonempty':len(mt),'json':str(jo),'excel':str(eo)}))
