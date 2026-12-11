# LLM-as-judge rubric evaluation (BinaryAlign + i2b2 + 4 MT systems)
- prep_inputs.py: builds items (one per i2b2 entity per sentence/MT pair) -> input/all_items.json; chunks/ = blind judge inputs (Bengali all 2,098 aligned items; Tamil/Telugu 25% stratified by MT x tag).
- JUDGE_INSTRUCTIONS.md: rubric (3 factors, 1-100) + stage labels. Judges: Claude Opus (out_opus/) and Claude Sonnet (out_sonnet/), blind to MT system, aligner, tag.
- analyze_judge.py: merges, z-scales per (judge, factor, language), writes results/ (figures PDF, judged_merged.csv, summary_numbers.json).
- MTI_CHOICE.md: why i2b2.
Report chapter: ../../08_submission_report_latex/final_report (gen_rubric_tex.py builds its tables).
