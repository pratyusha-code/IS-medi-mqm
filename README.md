# Medi-MQM: Which Medical Terms Survive Machine Translation into Indian Languages?

Independent study (IS) project. We evaluate machine translation of English patient and doctor text into **Bengali, Tamil and Telugu** at the level of individual medical terms. An eight-step pipeline builds a bilingual medical term lexicon, and an LLM-as-judge rubric evaluation with z-scaling shows which MT system fails on which kind of medical information, and at which pipeline stage.

- Final report (PDF): [`report/main.pdf`](report/main.pdf) (LaTeX source in `report/`)
- Slides: [`slides/Medi-MQM_IS_final.pptx`](slides/Medi-MQM_IS_final.pptx)
- Scale-up study and related literature: [`docs/scaleup_study.pdf`](docs/scaleup_study.pdf)

## Pipeline

1. **Source data:** Sakhi (health questions) and MTS-Dialog (doctor-patient dialogue); 100 dialogues each, 400 turns.
2. **Machine translation:** IndicTrans2, BhashaVerse, TranslateGemma, Sarvam Translate (4 systems x 3 languages = 4,800 translations).
3. **Word alignment:** SimAlign, AWESOME-align, BinaryAlign.
4. **Medical term identification (MTI):** six Stanza biomedical taggers on the English text.
5. **Tag sets:** each tagger keeps its own tags.
6. **Term extraction:** the English term span is projected through the alignment links to a target-language span (no extra translation).
7. **Validation:** Claude judges a random sample; every other row is marked "Manual needed".
8. **Lexicon:** all rows kept with a status column; approved pairs form the lexicon.

The rubric evaluation (Chapter 10 of the report) fixes BinaryAlign, the i2b2 MTI model and the four MT systems, and scores each term with two LLM judges (Claude Opus and Sonnet) on three factors (term accuracy, span quality, terminology and fluency; 1-100 each). Scores are z-scaled per judge, factor and language.

## Main results (Bengali unless stated)

| Result | Value |
|---|---|
| Strict approval, same data: BinaryAlign / SimAlign / AWESOME-align | 66.1% / 33.3% / 30.2% |
| First validation round (1,152 pairs): strict approval | 39.8% |
| Rubric ranking (composite z) | Sarvam > IndicTrans2 > TranslateGemma ~ BhashaVerse |
| Stage responsible (2,098 items) | none 60.6%, alignment 17.6%, MT 6.6%, MTI 2.4%, judges disagree 12.8% |
| Judge agreement | r = 0.87-0.92 on scores; 86.5% on stage labels (kappa 0.74) |
| Most problematic information | Treatment terms (BhashaVerse 17.0%, TranslateGemma 14.6% MT-stage errors; problems 7.3% and 9.8%) |

Main conclusions: alignment quality and term filtering limit an alignment-derived lexicon more than the MT system does; treatment terms (drug names) are the most fragile; Sarvam and IndicTrans2 translate medical terms best.

## Repository layout

```
code/
  pipeline_exp21/        Steps 1-8 scripts (pair preparation, BinaryAlign, workbook build, span projection)
  earlier_experiments/   MT, NER/MTI and alignment experiment scripts (experiments 12-20)
  llm_judge/             rubric evaluation: prep_inputs.py, JUDGE_INSTRUCTIONS.md, analyze_judge.py
  report_build/          scripts that generate report tables and figures
data/
  exp21_workbooks/       one Excel workbook per language (all steps, 144 combinations)
  llm_judge_raw/         judge inputs (chunks) and Opus/Sonnet outputs
  llm_judge_results/     judged_merged.csv, summary_numbers.json and the figures
report/                  main.tex, references.bib, figures/, generated/, main.pdf
slides/                  Medi-MQM_IS_final.pptx and build_slides.py
docs/                    scale-up plan and related-literature study
```

## Reproducing

```bash
pip install -r requirements.txt

# rubric analysis: merges Opus + Sonnet outputs, z-scales, writes CSV, figures, summary_numbers.json
python3 code/llm_judge/analyze_judge.py

# report tables from the workbooks and judged data (run from report/)
cd report
python3 ../code/report_build/gen_rubric_tex.py
python3 ../code/report_build/gen_pipeline_examples.py
python3 ../code/report_build/gen_tag_examples.py
tectonic main.tex            # needs XeTeX fonts: Kohinoor Bangla/Telugu/Devanagari/Gujarati, Tamil MN, Times New Roman (macOS)

# slides
python3 slides/build_slides.py
```

Notes
- The alignment (BinaryAlign, SimAlign, AWESOME-align) and MT scripts were run on a GPU cluster; their shell scripts keep the cluster paths. The large alignment files (about 40 MB) are not in this repository.
- `code/report_build/build_data.py` regenerates the earlier report figures and needs the original experiment tree, which is not included.
- `analyze_judge.py` reproduces `summary_numbers.json` and `judged_merged.csv` exactly from the included judge outputs.

## Limitations

- All judging is by Claude models; there are no human gold labels. Judge agreement shows consistency, not correctness.
- Tamil and Telugu rubric results are 25% samples; firm conclusions are for Bengali only.
- Per-tag cells are small (TEST has about 40 items per system).
- i2b2 was chosen for coverage, not accuracy.
- MTS-Dialog is simulated US-style dialogue, so results may not reflect Indian consultations.
- An early workbook bug (silently dropped rows from an MT-name mismatch) was fixed and is disclosed in the report.

## Future work

Scale up the study:
- **More datasets:** real, simulated and synthetic doctor-patient conversations (for example ACI-Bench, NoteChat, MedDialog-EN, and Indian-context sets).
- **More Indian languages:** Hindi, Odia and Assamese (Indo-Aryan, **IA**, with Bengali), and Kannada and Malayalam (Dravidian, with Tamil and Telugu).
- **Low-resource languages:** Mizo (Tibeto-Burman) and Khasi (Austroasiatic), starting with a pilot and a native-speaker check.
- **1-2 more MT systems**, for example NLLB-200 and a general LLM translator.

Improve the method: human validation of "Manual needed" rows, gold word alignments, a generic-word filter for MTI, and a single-turn versus multi-turn analysis. See the report (Future work) and `docs/scaleup_study.pdf`.
