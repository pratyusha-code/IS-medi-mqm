"""Builds Medi-MQM_IS_final.pptx (simple 15-slide deck). Run: python3 build_slides.py"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from PIL import Image
import os
HERE = os.path.dirname(os.path.abspath(__file__)); IMG = os.path.join(HERE, "img")
NAVY = RGBColor(0x00, 0x28, 0x4D); ORANGE = RGBColor(0xC2, 0x54, 0x0A); GREY = RGBColor(0x44, 0x4B, 0x55); LIGHT = RGBColor(0xEE, 0xF2, 0xF7)
prs = Presentation(); prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]

def tb(sl, x, y, w, h, text="", size=18, bold=False, color=GREY, align=None):
    box = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = box.text_frame; tf.word_wrap = True
    p = tf.paragraphs[0]; r = p.add_run(); r.text = text; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = "Calibri"
    if align: p.alignment = align
    return tf

def bullets(sl, x, y, w, h, items, size=18):
    box = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = box.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        sub = it.startswith("- "); txt = it[2:] if sub else it
        r = p.add_run(); r.text = ("– " if sub else "• ") + txt; r.font.size = Pt(size - 3 if sub else size); r.font.name = "Calibri"; r.font.color.rgb = GREY
        p.level = 1 if sub else 0; p.space_after = Pt(8)
    return tf

def slide(title, notes=""):
    sl = prs.slides.add_slide(blank)
    bar = sl.shapes.add_shape(1, 0, 0, prs.slide_width, Inches(1.0)); bar.fill.solid(); bar.fill.fore_color.rgb = NAVY; bar.line.fill.background()
    tb(sl, 0.5, 0.18, 12.3, 0.7, title, 30, True, RGBColor(255, 255, 255))
    if notes: sl.notes_slide.notes_text_frame.text = notes
    return sl

def pic(sl, name, x, y, w, h):
    path = os.path.join(IMG, name); iw, ih = Image.open(path).size; s = min(w / iw, h / ih)
    pw, ph = iw * s, ih * s; sl.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))

# 1 title
sl = prs.slides.add_slide(blank)
bg = sl.shapes.add_shape(1, 0, 0, prs.slide_width, prs.slide_height); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
tb(sl, 0.8, 2.0, 11.7, 1.8, "Medi-MQM: Which Medical Terms Survive Machine Translation into Indian Languages?", 40, True, RGBColor(255, 255, 255))
tb(sl, 0.8, 4.2, 11.7, 0.6, "Term-level evaluation with word alignment, medical term identification and LLM-as-judge rubrics", 22, False, RGBColor(0x93, 0xC5, 0xFD))
tb(sl, 0.8, 5.6, 11.7, 0.5, "Independent Study  |  English to Bengali, Tamil, Telugu  |  December 2026", 18, False, RGBColor(255, 255, 255))

# 2 problem
sl = slide("Problem: fluent translation can still change a medical term",
           "BLEU/COMET give one number per sentence. We want to know which medical terms survive, which MT system fails on which information, and at which stage the failure starts.")
bullets(sl, 0.6, 1.4, 12.1, 5.4, [
    "Medical MT into Indian languages is only useful if drug, symptom and test terms survive translation",
    "Sentence-level metrics (BLEU, COMET) give one score and cannot say which terms were kept",
    "Questions of this study:",
    "- Which medical terms are translated correctly, and which are lost or changed?",
    "- Which MT system is weakest on which kind of medical information (by MTI tag)?",
    "- At which pipeline stage does an error start: term identification, alignment or translation?",
    "Output: a bilingual medical term lexicon (with status per pair) and a stage-wise error analysis"], 22)

# 3 pipeline
sl = slide("Method: eight-step pipeline and the evaluation built on it")
pic(sl, "pipeline.png", 0.4, 1.15, 8.6, 6.1)
bullets(sl, 9.2, 1.5, 3.9, 5.5, [
    "Left: Steps 1-8 build the lexicon",
    "Term extraction (Step 6) projects the English term through alignment links; no extra translation",
    "Right: rubric evaluation on Step 6 output",
    "Judges see: English sentence, target sentence, English span, target span"], 16)

# 4 setup
sl = slide("Study set-up in numbers")
rows = [("Datasets", "Sakhi (health Q&A) and MTS-Dialog (doctor-patient); 100 dialogues each, 400 turns"),
        ("Target languages", "Bengali, Tamil, Telugu"),
        ("MT systems (4)", "IndicTrans2, BhashaVerse, TranslateGemma, Sarvam Translate; 4,800 translations"),
        ("MTI models (6)", "Stanza biomedical taggers; i2b2 chosen for the rubric study (best coverage)"),
        ("Word aligners (3)", "SimAlign, AWESOME-align, BinaryAlign"),
        ("Pipeline grid", "2 datasets x 4 MT x 6 MTI x 3 aligners = 144 combinations per language"),
        ("Judging", "Claude Opus and Sonnet; Bengali 2,098 items, Tamil 522 and Telugu 525 (25% samples)")]
t = sl.shapes.add_table(len(rows), 2, Inches(0.6), Inches(1.4), Inches(12.1), Inches(5.2)).table
t.columns[0].width = Inches(3.0); t.columns[1].width = Inches(9.1)
for i, (a, b) in enumerate(rows):
    for j, v in enumerate((a, b)):
        c = t.cell(i, j); c.text = v; p = c.text_frame.paragraphs[0]; p.runs[0].font.size = Pt(18); p.runs[0].font.bold = (j == 0)
        p.runs[0].font.color.rgb = NAVY if j == 0 else GREY; c.fill.solid(); c.fill.fore_color.rgb = LIGHT if i % 2 == 0 else RGBColor(255, 255, 255)

# 5 aligner
sl = slide("Finding 1: the aligner decides how many usable terms we get",
           "Same data and conditions; strict approval = Claude approved and the target span is contiguous in the sentence. Bengali.")
cd = CategoryChartData(); cd.categories = ["BinaryAlign", "SimAlign", "AWESOME-align"]; cd.add_series("Strict approval (%)", (66.1, 33.3, 30.2))
gf = sl.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(1.4), Inches(6.6), Inches(5.4), cd); ch = gf.chart
ch.has_legend = False; ch.has_title = True; ch.chart_title.text_frame.text = "Strict approval, Bengali (%)"
ch.chart_title.text_frame.paragraphs[0].runs[0].font.size = Pt(18)
pl = ch.plots[0]; pl.has_data_labels = True; pl.data_labels.font.size = Pt(16); pl.data_labels.number_format = '0.0'; pl.data_labels.number_format_is_linked = False
pl.series[0].format.fill.solid(); pl.series[0].format.fill.fore_color.rgb = NAVY; ch.value_axis.maximum_scale = 100; ch.value_axis.tick_labels.font.size = Pt(14); ch.category_axis.tick_labels.font.size = Pt(16)
bullets(sl, 7.5, 1.6, 5.4, 5.2, [
    "BinaryAlign: 90.2% of words aligned, 83.7% of spans contiguous",
    "SimAlign: 99.1% aligned but only 45.6% contiguous",
    "AWESOME-align: 74.0% aligned, 56.6% contiguous",
    "High recall alone is the wrong trade-off for extracting terms: scattered spans are not usable"], 19)

# 6 validation
sl = slide("Finding 2: first validation round (Bengali, 1,152 pairs)")
bullets(sl, 0.6, 1.4, 12.1, 5.4, [
    "Strict approval 39.8% (459 pairs); lenient approval 47.8%",
    "Of 601 rejections about 35% come from the term-identification stage and 65% from alignment or translation",
    "Ranking under strict approval: IndicTrans2 first, Sarvam last",
    "MTI models are not interchangeable: disease/chemical taggers were most reliable; anatomy, general-biology and radiology taggers give more non-medical spans on patient text",
    "A pipeline bug (silently dropped rows from an MT-name mismatch) was found, fixed and is reported in the report",
    "Limit: all verdicts are by Claude models; no human gold labels yet"], 22)

# 7 rubric design
sl = slide("Rubric evaluation: 3 factors, 2 judges, z-scaling",
           "Z-scaling per judge, factor and language removes judge generosity. Illustration: mean 90.4, sd 11.5, raw 80 gives z = -0.90.")
bullets(sl, 0.6, 1.4, 6.3, 5.5, [
    "Fixed: BinaryAlign + i2b2 + 4 MT systems",
    "Item = one i2b2 term in one translation",
    "Judges (Opus, Sonnet), blind to MT system, aligner and tag",
    "F1 Term accuracy (1-100)",
    "F2 Span quality (1-100)",
    "F3 Terminology and fluency (1-100)",
    "Also: error stage = MT / alignment / MTI"], 20)
tb(sl, 7.3, 1.5, 5.6, 0.5, "Z-scaling", 24, True, ORANGE)
tb(sl, 7.3, 2.1, 5.6, 0.9, "z = (x - mean) / sd", 28, True, NAVY)
bullets(sl, 7.3, 3.2, 5.6, 3.6, [
    "mean and sd per judge, factor and language",
    "z = 0 is an average item; +1 is one sd above",
    "The two judges' z are averaged; composite = mean of the 3 factors",
    "Judges agree: r = 0.87-0.92; stage labels 86.5% (kappa 0.74)"], 18)

# 8 MT results
sl = slide("Result: MT systems on the three factors (Bengali)")
pic(sl, "fig_mt_factors_z.png", 0.4, 1.2, 8.4, 5.8)
bullets(sl, 8.9, 1.4, 4.2, 5.6, [
    "Sarvam best on all three (z +0.25 / +0.12 / +0.28)",
    "IndicTrans2 second",
    "TranslateGemma and BhashaVerse below average; BhashaVerse weakest on terminology and fluency (-0.27)",
    "Raw scores are 82-93 for every system: all are good in absolute terms; z shows relative order"], 16)

# 9 stage
sl = slide("Result: which stage causes the problems (Bengali)")
pic(sl, "fig_error_source_by_mt.png", 0.4, 1.2, 7.4, 5.8)
bullets(sl, 8.0, 1.4, 5.1, 5.6, [
    "No problem: 66.9% IndicTrans2, 66.2% Sarvam, 54.7% BhashaVerse and TranslateGemma",
    "MT-stage errors: Sarvam 1.3%, IndicTrans2 3.8%, TranslateGemma 10.6%, BhashaVerse 10.7%",
    "Alignment-stage errors are 16-20% for all systems: the largest single source",
    "MTI-stage errors are small (2-3%): about 90% of i2b2 spans are valid terms"], 17)

# 10 alignment and MT errors
sl = slide("Error analysis: alignment and MT stages")
pic(sl, "fig_alignment_errors.png", 0.3, 1.3, 6.4, 3.4); pic(sl, "fig_mt_error_types.png", 6.8, 1.2, 6.2, 3.6)
bullets(sl, 0.6, 4.9, 12.1, 2.4, [
    "Alignment: extra words attached to the term are the main error (310 of 369); non-contiguous spans score 60 on span quality against 89 for contiguous",
    "MT: TranslateGemma mostly respells terms wrongly (22 of 55); BhashaVerse leaves terms in English or mixed script; Sarvam has only 7 errors"], 17)

# 11 key question
sl = slide("Key question: what medical information is problematic for an MT model?",
           "Bengali, valid English spans. Percent of items with an MT-stage error. TEST has only about 40 items per system.")
pic(sl, "fig_heat_mterr_bn.png", 0.4, 1.3, 6.8, 5.6)
bullets(sl, 7.4, 1.4, 5.6, 5.6, [
    "Treatment terms are the hardest: drugs, supplements, herbal products, procedures",
    "BhashaVerse 17.0% and TranslateGemma 14.6% of treatment terms have an MT error, against 7.3% and 9.8% for problems (symptoms, diseases)",
    "Cause: wrong transliteration (31 of 74 treatment errors)",
    "Problem errors change the meaning (mistranslation, omission)",
    "Sarvam and IndicTrans2 stay below 7% on every tag",
    "Dialogue (MTS-Dialog) is harder than written Q&A for all systems"], 16)

# 12 examples
sl = slide("Examples: how treatment and problem terms fail (Bengali)")
pic(sl, "tag_examples.png", 0.5, 1.3, 12.3, 4.6)
tb(sl, 0.6, 6.1, 12.1, 1.2, "Treatment: the term is recognisable but misspelled (F1 52-81, F3 10-25). Problem: the wrong condition is named (vomiting -> stomach pain, anemia -> bleeding; F1 5-12). Tamil and Telugu examples are in the report.", 17)

# 13 conclusions
sl = slide("Conclusions")
bullets(sl, 0.6, 1.4, 12.1, 5.6, [
    "Lexicon quality is limited more by alignment and term filtering than by the MT system",
    "BinaryAlign gives about twice the usable spans of SimAlign and AWESOME-align",
    "Sarvam and IndicTrans2 translate medical terms best; BhashaVerse is weakest on terminology",
    "Treatment information (drug names) is the most fragile for MT; symptoms are safest but fail by meaning",
    "For a trustworthy lexicon: filter generic MTI words, use BinaryAlign, review treatment terms and the 'Manual needed' rows"], 22)

# 14 limitations
sl = slide("Limitations")
bullets(sl, 0.6, 1.4, 12.1, 5.6, [
    "All judging is by Claude models; no human labels; judge agreement shows consistency, not correctness",
    "Tamil and Telugu are 25% samples: firm conclusions are for Bengali only",
    "Small cells (TEST: about 40 items per system)",
    "i2b2 was chosen for coverage, not accuracy",
    "Two judging rounds use different criteria and should not be compared directly",
    "MTS-Dialog is simulated US-style dialogue, so results may not reflect Indian consultations"], 22)

# 15 future
sl = slide("Future work: scale up",
           "IA = Indo-Aryan. No medical test set was found for Mizo or Khasi, so start with a small pilot and a native-speaker check.")
bullets(sl, 0.6, 1.4, 12.1, 5.6, [
    "More datasets: real, simulated and synthetic doctor-patient conversations (ACI-Bench, NoteChat, MedDialog-EN, Indian-context sets)",
    "More Indian languages:",
    "- Indo-Aryan (IA): Hindi, Odia, Assamese (Bengali done)",
    "- Dravidian: Kannada, Malayalam (Tamil, Telugu done)",
    "Low-resource: Mizo (Tibeto-Burman) and Khasi (Austroasiatic), starting with a 100-sentence pilot",
    "1-2 more MT systems (for example NLLB-200 and a general LLM translator)",
    "Method: human validation, gold word alignments, a generic-word filter for MTI, single- vs multi-turn analysis"], 20)

out = os.path.join(HERE, "Medi-MQM_IS_final.pptx"); prs.save(out); print("saved", out, len(prs.slides._sldIdLst), "slides")
