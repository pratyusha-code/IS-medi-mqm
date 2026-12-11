#!/usr/bin/env python3
"""Build dialogue- and term-level workbook from completed experiment outputs."""
import argparse,json
from collections import defaultdict
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment,Font,PatternFill

LANG_FONTS={'bn':'Kohinoor Bangla','ta':'Tamil Sangam MN','te':'Kohinoor Telugu'}

def jl(p): return [json.loads(x) for x in open(p,encoding='utf-8') if x.strip()] if p and Path(p).exists() else []
ap=argparse.ArgumentParser(); ap.add_argument('--dialogues',required=True); ap.add_argument('--mti',required=True)
ap.add_argument('--translations',nargs='*',default=[]); ap.add_argument('--projections',nargs='*',default=[])
ap.add_argument('--output',required=True); a=ap.parse_args()
dialogues=jl(a.dialogues); mti=jl(a.mti); trans=[]
for p in a.translations: trans+=jl(p)
projections=[]
for p in a.projections: projections+=jl(p)
tr=defaultdict(dict)
for x in trans: tr[(x['text_id'],x['target_language'])][x.get('mt_model','unknown')]=x.get('translation',x.get('target_text',''))
ents={x['text_id']:x.get('entities',[]) for x in mti}
wb=Workbook(); ws=wb.active; ws.title='Complete Dialogues'
headers=['dataset','record_id','source_complete_dialogue','Bengali MT outputs','Tamil MT outputs','Telugu MT outputs','all source MTI spans and tags']
ws.append(headers)
for d in dialogues:
    turns=d['turns']; src='\n\n'.join(f"{x['speaker_or_role']}: {x['source_text']}" for x in turns)
    langs=[]
    for lang in ['bn','ta','te']:
        blocks=[]
        models=sorted({m for x in turns for m in tr[(x['text_id'],lang)]})
        for model in models:
            parts=[f"{x['speaker_or_role']}: {tr[(x['text_id'],lang)].get(model,'[missing]')}" for x in turns]
            blocks.append(model+'\n'+'\n'.join(parts))
        langs.append('\n\n'.join(blocks) if blocks else '[pending]')
    eblocks=[]
    for x in turns:
        for e in ents.get(x['text_id'],[]): eblocks.append(f"{x['speaker_or_role']} | {e['text']} | {e['label']} | {e['mti_model']}")
    ws.append([d['dataset'],d['record_id'],src,*langs,'\n'.join(eblocks)])
wt=wb.create_sheet('Term-Level MTI'); wt.append(['dataset','record_id','text_id','speaker','source_turn','source_MTI_span','MTI_tag','MTI_model'])
lookup={x['text_id']:x for d in dialogues for x in d['turns']}
for tid,es in ents.items():
    x=lookup[tid]
    for e in es: wt.append([x['dataset'],x['record_id'],tid,x['speaker_or_role'],x['source_text'],e['text'],e['label'],e['mti_model']])
wp=wb.create_sheet('Aligned Target MTI Spans')
wp.append(['dataset','record_id','text_id','speaker','target_language','MT_model','source_turn','target_turn','source_MTI_span','MTI_tag','MTI_model','aligner','target_MTI_span','has_alignment'])
for x in projections:
    wp.append([x.get(k,'') for k in ['dataset','record_id','text_id','speaker','target_language','mt_model','source_text','target_text','source_MTI_span','MTI_tag','MTI_model','aligner','target_MTI_span','has_alignment']])
for sh in wb:
    sh.freeze_panes='A2'; sh.auto_filter.ref=sh.dimensions; sh.sheet_view.showGridLines=False
    for c in sh[1]: c.fill=PatternFill('solid',fgColor='1F4E78'); c.font=Font(color='FFFFFF',bold=True); c.alignment=Alignment(wrap_text=True,vertical='top')
    for row in sh.iter_rows(min_row=2):
        for c in row: c.alignment=Alignment(wrap_text=True,vertical='top'); c.font=Font(name='Arial Unicode MS',size=10)
    for col in sh.columns: sh.column_dimensions[col[0].column_letter].width=min(70,max(14,max(len(str(c.value or '')) for c in col[:30])//3))
# Apply fonts that Excel for macOS can render reliably.
for row in ws.iter_rows(min_row=2):
    for c in row:
        if c.column==4: c.font=Font(name=LANG_FONTS['bn'],size=10)
        elif c.column==5: c.font=Font(name=LANG_FONTS['ta'],size=10)
        elif c.column==6: c.font=Font(name=LANG_FONTS['te'],size=10)
        else: c.font=Font(name='Arial',size=10)
headers={c.value:c.column for c in wp[1]}
for row in wp.iter_rows(min_row=2):
    lang=row[headers['target_language']-1].value
    for c in row:
        if c.column in {headers['target_turn'],headers['target_MTI_span']}:
            c.font=Font(name=LANG_FONTS.get(lang,'Arial'),size=10)
        else: c.font=Font(name='Arial',size=10)
for row in wt.iter_rows(min_row=2):
    for c in row: c.font=Font(name='Arial',size=10)
Path(a.output).parent.mkdir(parents=True,exist_ok=True); wb.save(a.output); print(a.output)
