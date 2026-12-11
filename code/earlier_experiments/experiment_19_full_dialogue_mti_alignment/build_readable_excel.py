#!/usr/bin/env python3
"""Build a compact meeting workbook: one complete dialogue per row."""
import argparse, json
from collections import defaultdict
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

FONTS={"bn":"Kohinoor Bangla","ta":"Tamil Sangam MN","te":"Kohinoor Telugu"}

def jl(path):
    return [json.loads(x) for x in open(path,encoding="utf-8") if x.strip()] if path and Path(path).exists() else []

def uniq(seq):
    seen=set(); out=[]
    for x in seq:
        key=tuple(x) if isinstance(x,(list,tuple)) else x
        if key not in seen: seen.add(key); out.append(x)
    return out

ap=argparse.ArgumentParser()
ap.add_argument("--dialogues",required=True); ap.add_argument("--mti",required=True)
ap.add_argument("--translations",nargs="+",required=True); ap.add_argument("--projections",nargs="+",required=True)
ap.add_argument("--output",required=True); a=ap.parse_args()

dialogues=jl(a.dialogues); mti=jl(a.mti)
translations=[]
for p in a.translations: translations+=jl(p)
projections=[]
for p in a.projections: projections+=jl(p)

tr=defaultdict(dict)
for x in translations:
    tr[(x["text_id"],x["target_language"])][x.get("mt_model","unknown")]=x.get("translation",x.get("target_text",""))
entities={x["text_id"]:x.get("entities",[]) for x in mti}
proj=defaultdict(list)
for x in projections:
    proj[(x["text_id"],x["target_language"],x["aligner"])].append(x)

headers=["dataset","record_id","complete source dialogue","Bengali complete MT","Tamil complete MT","Telugu complete MT",
         "MTI model outputs",
         "Bengali aligner comparison","Tamil aligner comparison","Telugu aligner comparison"]

def source_dialogue(turns):
    return "\n\n".join(f"{x['speaker_or_role']}: {x['source_text']}" for x in turns)

def target_dialogue(turns,lang):
    models=sorted({m for x in turns for m in tr[(x["text_id"],lang)]})
    blocks=[]
    for model in models:
        parts=[f"{x['speaker_or_role']}: {tr[(x['text_id'],lang)].get(model,'[missing]')}" for x in turns]
        blocks.append(model+"\n"+"\n".join(parts))
    return "\n\n".join(blocks) if blocks else "[pending]"

def source_annotations(turns):
    items=[]
    for turn in turns:
        for e in entities.get(turn["text_id"],[]):
            items.append((turn["speaker_or_role"],e["text"],e["label"],e["mti_model"]))
    items=uniq(items)
    spans="\n".join(f"{role}: {span}" for role,span,tag,model in items)
    tags="\n".join(f"{span}: {tag} ({model})" for role,span,tag,model in items)
    return spans,tags

def model_annotations(turns,model):
    vals=[]
    for turn in turns:
        for e in entities.get(turn["text_id"],[]):
            if e["mti_model"]==model:
                vals.append((turn["speaker_or_role"],e["text"],e["label"]))
    return "\n".join(f"{role}: {span} → {tag}" for role,span,tag in uniq(vals))

def grouped_model_annotations(turns):
    labels=[("i2b2","i2b2"),("Radiology","radiology"),("AnatEM","anatem"),
            ("BC5CDR","bc5cdr"),("BioNLP13CG","bionlp13cg"),("NCBI-Disease","ncbi_disease")]
    blocks=[]
    for heading,model in labels:
        value=model_annotations(turns,model)
        if value:
            blocks.append(f"{heading}:\n{value}")
    return "\n\n".join(blocks) or "[no MTI spans identified]"

def projected(turns,aligner,lang):
    lines=[]
    vals=[]
    for turn in turns:
        for x in proj.get((turn["text_id"],lang,aligner),[]):
            phrase=x.get("target_MTI_span","").strip() or "[no span]"
            vals.append((turn["speaker_or_role"],x["source_MTI_span"],phrase,x["MTI_tag"]))
    vals=uniq(vals)
    lines.extend(f"{role} | {src} → {tgt} [{tag}]" for role,src,tgt,tag in vals)
    return "\n".join(lines)

def aligner_comparison(turns,lang):
    """One readable block per unique source medical term."""
    by_key=defaultdict(dict)
    order=[]
    for turn in turns:
        role=turn["speaker_or_role"]
        for aligner in ["SimAlign/XLM-R","AWESOME-align/mBERT","BinaryAlign/Align6",
                        "POS-constrained SimAlign (exploratory; not paper checkpoint)"]:
            for x in proj.get((turn["text_id"],lang,aligner),[]):
                key=(role,x["source_MTI_span"],x["MTI_tag"],x["MTI_model"])
                if key not in by_key: order.append(key)
                by_key[key][aligner]=x.get("target_MTI_span","").strip() or "[no aligned span]"
    blocks=[]
    for role,span,tag,mti_model in order:
        vals=by_key[(role,span,tag,mti_model)]
        lines=[f"Source span: {role} | {span} → {tag} ({mti_model})",
               f"SimAlign: {vals.get('SimAlign/XLM-R','[not available]')}",
               f"AWESOME-align: {vals.get('AWESOME-align/mBERT','[not available]')}",
               f"BinaryAlign: {vals.get('BinaryAlign/Align6','[pending official checkpoint run]')}"]
        if lang in {"ta","te"}:
            lines.append("POS-aware exploratory: "+vals.get("POS-constrained SimAlign (exploratory; not paper checkpoint)","[not available]"))
        else:
            lines.append("POS-aware exploratory: [not applicable: Tamil/Telugu experiment only]")
        lines.append("Gold target span: [manual annotation pending]")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)

records=[]
for d in dialogues:
    turns=sorted(d["turns"],key=lambda x:int(x.get("part",0)))
    records.append([d["dataset"],d["record_id"],source_dialogue(turns),target_dialogue(turns,"bn"),
                    target_dialogue(turns,"ta"),target_dialogue(turns,"te"),
                    grouped_model_annotations(turns),
                    aligner_comparison(turns,"bn"),aligner_comparison(turns,"ta"),aligner_comparison(turns,"te")])

wb=Workbook(); wb.remove(wb.active)
for sheet_name,subset in [("Sakhi",[r for r in records if r[0]=="Sakhi"]),
                          ("MTS-Dialog",[r for r in records if r[0]=="MTS-Dialog"])]:
    ws=wb.create_sheet(sheet_name); ws.append(headers)
    for row in subset: ws.append(row)
    ws.freeze_panes="C2"; ws.auto_filter.ref=ws.dimensions; ws.sheet_view.showGridLines=False
    ws.row_dimensions[1].height=42
    thin=Side(style="thin",color="B7C9D6")
    for c in ws[1]:
        c.fill=PatternFill("solid",fgColor="1F4E78"); c.font=Font(name="Arial",bold=True,color="FFFFFF",size=10)
        c.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True); c.border=Border(bottom=thin)
    for ridx,row in enumerate(ws.iter_rows(min_row=2),2):
        ws.row_dimensions[ridx].height=210
        for c in row:
            c.alignment=Alignment(vertical="top",wrap_text=True); c.border=Border(bottom=thin)
            c.font=Font(name="Arial",size=9)
            if ridx%2==0: c.fill=PatternFill("solid",fgColor="EAF2F8")
        row[3].font=Font(name=FONTS["bn"],size=9)
        row[4].font=Font(name=FONTS["ta"],size=9)
        row[5].font=Font(name=FONTS["te"],size=9)
        row[7].font=Font(name=FONTS["bn"],size=9)
        row[8].font=Font(name=FONTS["ta"],size=9)
        row[9].font=Font(name=FONTS["te"],size=9)
    widths=[13,16,55,55,55,55,46,58,58,58]
    for i,w in enumerate(widths,1): ws.column_dimensions[get_column_letter(i)].width=w
    ws.page_setup.orientation="landscape"; ws.page_setup.fitToWidth=1; ws.sheet_properties.pageSetUpPr.fitToPage=True

Path(a.output).parent.mkdir(parents=True,exist_ok=True); wb.save(a.output); print(a.output)
