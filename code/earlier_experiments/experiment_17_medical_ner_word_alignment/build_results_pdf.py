#!/usr/bin/env python3
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle

ROOT=Path(__file__).resolve().parents[1]
RES=ROOT/'results'; ANA=RES/'analysis'; OUT=RES/'MEDI-MQM-MEDICAL-NER-AND-WORD-ALIGNMENT-RESULTS-02NOV2026.pdf'
S=json.loads((ANA/'experiment_summary.json').read_text())
sim=[json.loads(x) for x in (ANA/'term_projections_simalign.jsonl').read_text().splitlines()]
awe=[json.loads(x) for x in (ANA/'term_projections_awesome.jsonl').read_text().splitlines()]

pdfmetrics.registerFont(TTFont('Arial','/System/Library/Fonts/Supplemental/Arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Bold','/System/Library/Fonts/Supplemental/Arial Bold.ttf'))
for n,p in [('Bangla','/System/Library/Fonts/KohinoorBangla.ttc'),('Tamil','/System/Library/Fonts/Supplemental/Tamil MN.ttc'),('Telugu','/System/Library/Fonts/KohinoorTelugu.ttc')]:
    try: pdfmetrics.registerFont(TTFont(n,p,subfontIndex=0))
    except Exception: pass

NAVY=colors.HexColor('#17324D'); BLUE=colors.HexColor('#286C97'); PALE=colors.HexColor('#EAF3F8'); LIGHT=colors.HexColor('#F5F7F9'); GREY=colors.HexColor('#4D5965'); GREEN=colors.HexColor('#EAF5EF'); AMBER=colors.HexColor('#FFF4DA')
ss=getSampleStyleSheet()
ss.add(ParagraphStyle(name='TitleX',fontName='Arial-Bold',fontSize=21,leading=26,textColor=NAVY,alignment=TA_CENTER,spaceAfter=9))
ss.add(ParagraphStyle(name='SubX',fontName='Arial',fontSize=10.2,leading=14,textColor=GREY,alignment=TA_CENTER,spaceAfter=12))
ss.add(ParagraphStyle(name='H1X',fontName='Arial-Bold',fontSize=15,leading=19,textColor=NAVY,spaceBefore=7,spaceAfter=7))
ss.add(ParagraphStyle(name='H2X',fontName='Arial-Bold',fontSize=11.3,leading=14,textColor=BLUE,spaceBefore=6,spaceAfter=4))
ss.add(ParagraphStyle(name='BodyX',fontName='Arial',fontSize=8.8,leading=12.3,textColor=colors.HexColor('#20272E'),spaceAfter=5))
ss.add(ParagraphStyle(name='BulletX',parent=ss['BodyX'],leftIndent=12,firstLineIndent=-7,spaceAfter=3))
ss.add(ParagraphStyle(name='CellX',fontName='Arial',fontSize=7.1,leading=9.1,textColor=colors.HexColor('#20272E')))
ss.add(ParagraphStyle(name='CellBoldX',fontName='Arial-Bold',fontSize=7.1,leading=9.1,textColor=NAVY))
ss.add(ParagraphStyle(name='SmallX',fontName='Arial',fontSize=7.5,leading=10,textColor=GREY,spaceAfter=3))
ss.add(ParagraphStyle(name='CalloutX',fontName='Arial',fontSize=9,leading=12.7,textColor=NAVY,leftIndent=8,rightIndent=8,spaceAfter=5))
for lang,font in [('bn','Bangla'),('ta','Tamil'),('te','Telugu')]:
    ss.add(ParagraphStyle(name=f'Indic_{lang}',fontName=font if font in pdfmetrics.getRegisteredFontNames() else 'Arial',fontSize=8.5,leading=12,textColor=colors.HexColor('#20272E')))

def p(x,style='BodyX'): return Paragraph(str(x),ss[style])
def bullets(xs): return [p('• '+x,'BulletX') for x in xs]
def tab(rows,widths,tint=PALE):
    cooked=[[p(x,'CellBoldX' if i==0 else 'CellX') for x in r] for i,r in enumerate(rows)]
    t=Table(cooked,colWidths=widths,repeatRows=1,hAlign='LEFT')
    cmds=[('VALIGN',(0,0),(-1,-1),'TOP'),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#B9C5CE')),('BACKGROUND',(0,0),(-1,0),tint),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]
    for i in range(2,len(rows),2): cmds.append(('BACKGROUND',(0,i),(-1,i),LIGHT))
    t.setStyle(TableStyle(cmds)); return t
def hf(canvas,doc):
    canvas.saveState(); canvas.setFont('Arial',7.4); canvas.setFillColor(GREY); canvas.drawString(18*mm,11*mm,'Medi-MQM | Medical NER and word alignment'); canvas.drawRightString(192*mm,11*mm,f'Page {doc.page}'); canvas.setStrokeColor(colors.HexColor('#CDD6DD')); canvas.line(18*mm,15*mm,192*mm,15*mm); canvas.restoreState()

doc=BaseDocTemplate(str(OUT),pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=18*mm,bottomMargin=20*mm,title='Medi-MQM Medical NER and Word Alignment Results',author='Medi-MQM project')
frame=Frame(doc.leftMargin,doc.bottomMargin,doc.width,doc.height,id='main'); doc.addPageTemplates([PageTemplate(id='std',frames=frame,onPage=hf)])

st=S['ner']['stanza_i2b2']; sc=S['ner']['scispacy_bc5cdr']; si=S['alignment']['SimAlign/XLM-R']; aw=S['alignment']['AWESOME-align/mBERT']; cp=S['aligner_comparison']
story=[Spacer(1,18*mm),p('Medical-Term Identification and Word Alignment','TitleX'),p('Medi-MQM experiment results | gnode026 | 2 November 2026','SubX'),Spacer(1,4*mm),tab([
['Experiment','Models','Data','Completed output'],
['English medical-term identification','Stanza i2b2; scispaCy BC5CDR','400 English question/response components','Two record-level JSONL files with entity spans, labels and offsets'],
['English→Indic word alignment','SimAlign/XLM-R; AWESOME-align/mBERT','90-pair stratified pilot across Bengali, Tamil and Telugu','Two alignment JSONL files and term-level target projections'],
],[45*mm,43*mm,44*mm,42*mm]),Spacer(1,8*mm),p('Headline result','H2X'),p('<b>Stanza detected broader clinical content</b> (524 PROBLEM/TEST/TREATMENT predictions) than the focused scispaCy disease/chemical model (262 predictions). In the alignment pilot, SimAlign linked every evaluated entity instance to at least one target token, while AWESOME-align linked 91.8%. These are coverage statistics—not gold-standard accuracy.', 'CalloutX'),p('All inference ran on gnode026. Results and this report were copied to the local Medi-MQM repository.','SmallX'),PageBreak()]

story += [p('1. Data and experimental design','H1X')]
story += bullets([
'The source collection contains 400 unique English components: questions and responses/turns from Sakhi and MTS-Dialog.',
'The retained MT collection contains 1,440 source–target pairs: 1,200 Bengali and 120 each for Tamil and Telugu, spanning BhashaVerse, IndicTrans2 and TranslateGemma.',
'NER was run on all 400 English components because entity identification depends only on the English source.',
'For direct aligner comparison, a deterministic 90-pair pilot was used: five shortest available pairs from each dataset × target language × MT-model stratum (18 strata). This controls pathological long generations and keeps both aligners on identical data.',
'Whitespace-aware word tokenization was used to preserve complete Bengali, Tamil and Telugu orthographic units. Encoder input was capped at 200 tokens, with truncation metadata retained.',
])
story += [p('Models and outputs','H2X'),tab([
['Model','Role','Output'],
['Stanza i2b2','Clinical NER','PROBLEM, TEST and TREATMENT spans with character offsets'],
['scispaCy BC5CDR','Focused biomedical NER baseline','DISEASE and CHEMICAL spans with character offsets'],
['SimAlign + XLM-R','Contextual unsupervised word alignment','Source/target tokens, offsets and source–target links'],
['AWESOME-align + mBERT','Neural comparison aligner','Source/target tokens, offsets and source–target links'],
],[40*mm,52*mm,82*mm])]
story += [p('Critical interpretation rule','H2X'),p('Neither the NER outputs nor the alignments were compared with manually annotated gold labels in this run. Therefore entity counts measure model behaviour, and alignment coverage measures whether a link was emitted. They do not establish medical correctness. Manual bilingual review is required before any candidate is classified as omission or mistranslation.', 'CalloutX')]

story += [p('2. English medical-term identification results','H1X'),tab([
['Measure','Stanza i2b2','scispaCy BC5CDR'],
['English records processed','400','400'],
['Records with ≥1 predicted entity',f"{st['records_with_entity']} (51.3%)",f"{sc['records_with_entity']} (32.0%)"],
['Total predicted entities',st['entities'],sc['entities']],
['Predicted label counts','PROBLEM 280; TREATMENT 208; TEST 36','DISEASE 160; CHEMICAL 102'],
['Sakhi / MTS-Dialog entities','420 / 104','205 / 57'],
],[65*mm,54*mm,55*mm],tint=GREEN)]
story += bullets([
'Stanza produced twice as many spans because its clinical schema covers problems, tests and treatments rather than only diseases and chemicals.',
'The two systems are complementary, not directly rankable by raw count: the label inventories and training domains differ.',
'Both systems predicted far more entities in Sakhi than MTS-Dialog. This can reflect record length/content and model-domain fit; it is not evidence that Sakhi is inherently “more medical” without normalization and gold review.',
'Stanza is the practical primary candidate for Medi-MQM because PROBLEM/TEST/TREATMENT maps naturally to patient-safety analysis. scispaCy remains valuable for focused disease/drug checks.',
])
story.append(PageBreak())

story += [p('3. Word-alignment comparison','H1X'),tab([
['Measure','SimAlign/XLM-R','AWESOME-align/mBERT'],
['Pilot pairs','90','90'],
['Total predicted links',si['links'],aw['links']],
['Mean links per pair',si['mean_links_per_pair'],aw['mean_links_per_pair']],
['NER entity instances in pilot',si['entity_projections'],aw['entity_projections']],
['Entity instances with ≥1 target link',f"{si['entities_with_target_alignment']} (100.0%)",f"{aw['entities_with_target_alignment']} (91.8%)"],
],[70*mm,52*mm,52*mm],tint=GREEN)]
story += [p('Cross-aligner agreement','H2X')]
story += bullets([
f"The two aligners were compared on {cp['comparable_entity_instances']} identical NER entity instances.",
f"Exact target-token-index agreement occurred for {cp['exact_target_index_agreement']} instances ({cp['exact_agreement_rate']*100:.1f}%).",
f"When both systems emitted a target span, their spans overlapped for {cp['nonempty_overlap']} of {cp['both_nonempty']} instances ({cp['overlap_rate_when_both_nonempty']*100:.1f}%).",
'SimAlign emits denser alignments and higher coverage; AWESOME-align is more selective. Higher coverage alone can include false links, while lower coverage can miss valid translations.',
'The 28.6% exact agreement shows that word-alignment choice materially affects which target term is presented to the Medi-MQM reviewer.',
])
story += [p('Operational recommendation','H2X'),p('<b>Use SimAlign/XLM-R as the primary candidate generator</b> and AWESOME-align/mBERT as a confirmation signal. Prioritize cases where both agree; manually inspect null links and disagreements. Do not label every null alignment as an omission.', 'CalloutX')]

# Pick compact examples with readable phrases and aligner disagreement/agreement.
akey=lambda x:(x['pair_id'],x['ner_model'],x['entity_start_char'],x['entity_end_char'])
am={akey(x):x for x in awe}; examples=[]
for x in sim:
    y=am.get(akey(x))
    if not y or not x['target_phrase'] or len(x['target_phrase'])>70: continue
    if x['target_language'] not in {e['target_language'] for e in examples} or (x['target_phrase']!=y['target_phrase'] and len(examples)<6):
        examples.append({**x,'awesome_phrase':y['target_phrase'] or '[no link]'})
    if len(examples)>=6: break

story += [p('4. Qualitative examples','H1X'),p('The table shows model-proposed target spans. It illustrates alignment behaviour; it does not certify the translation as correct.')]
rows=[['Language / MT','English entity','SimAlign target span','AWESOME-align target span']]
for e in examples:
    rows.append([f"{e['target_language']} / {e['mt_model']}",f"{e['entity_text']} ({e['entity_label']})",e['target_phrase'],e['awesome_phrase']])
story.append(tab(rows,[33*mm,47*mm,47*mm,47*mm],tint=AMBER))
story += bullets([
'Agreement on a phrase is useful evidence that the entity’s target realization is stable enough for review.',
'Disagreement can reflect tokenization, transliteration, reordering, a poor translation, or an aligner error.',
'For BhashaVerse’s noisy generations, even a non-null alignment may point to unrelated text. Target-span semantics must be checked, not merely link existence.',
])
story.append(PageBreak())

story += [p('5. Implications for Medi-MQM','H1X')]
story += bullets([
'The experiment supplies a reproducible bridge from an English medical entity to the candidate target phrase in Bengali, Tamil or Telugu.',
'A missing or implausible target realization can now be queued for medical-term omission, wrong medical concept, specificity loss, unsupported addition, transliteration-only, or inconsistent terminology review.',
'COMET/XCOMET should remain sentence-level quality signals. NER + alignment adds explainability by identifying which clinical concept may be affected.',
'The observed aligner disagreement supports a review-based framework: automatic alignments should nominate error candidates, not assign final MQM labels autonomously.',
])
story += [p('Recommended next validation','H2X'),tab([
['Step','Action','Required output'],
['1','Manually annotate medical entities for a balanced English subset.','Gold spans and compact Medi-MQM entity categories'],
['2','Manually align those entities to Bengali, Tamil and Telugu targets.','Gold target spans plus valid-null cases'],
['3','Compute entity-level precision/recall/F1 for both NER models.','Evidence-based model selection'],
['4','Compute alignment precision/recall or alignment error rate.','Evidence-based aligner selection'],
['5','Review disagreements by MT model and language.','Validated Medi-MQM candidate errors and severity reasoning'],
],[14*mm,78*mm,82*mm])]
story += [p('Files produced','H2X')]
story += bullets([
'ner_stanza_i2b2.jsonl and ner_scispacy_bc5cdr.jsonl — complete English NER outputs.',
'alignments_simalign_xlmr_pilot90.jsonl and alignments_awesome_mbert_pilot90.jsonl — identical 90-pair alignment pilot.',
'term_projections_simalign.jsonl and term_projections_awesome.jsonl — NER-to-target projections.',
'experiment_summary.json — machine-readable aggregate statistics.',
])
story += [p('Conclusion','H2X'),p('For the next Medi-MQM stage, Stanza i2b2 is the stronger primary English term candidate because its clinical categories are broader and directly useful for error review. SimAlign/XLM-R is the practical primary aligner because it achieved complete candidate coverage in this pilot, while AWESOME-align should be retained as an independent confirmation model. A manually annotated bilingual gold subset is the required next step before reporting either model as more accurate.', 'CalloutX')]

doc.build(story); print(OUT)
