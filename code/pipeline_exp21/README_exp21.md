# exp21_continues - Steps 1-8, 2 datasets x 3 languages x 4 MT x 6 MTI x 3 aligners

Workbooks (one per language): results/MEDI-MQM-EXP21-CONTINUES-{Bengali,Tamil,Telugu}.xlsx
Sheets: Overview (counts) | S1_S2_Source_MT | S3_WordAlign | S4_MTI | S5_TagSets | S6_BilingualTerms | S7_Validation_Claude | S8_Lexicon | Tracker (144 rows = 2 datasets x 4 MT x 6 MTI x 3 aligners, tick per step).

Inputs reused (not recomputed): MT outputs (exp20), 6 Stanza MTI models on 400 English turns (exp20), SimAlign + AWESOME-align 4800-pair alignments (gnode026 /scratch/pratyusha_medi_mqm_final_23nov).
Computed here: BinaryAlign (Align6, official checkpoint, threshold 0.5, bidirectional average) on all 4800 pairs on gnode026 /scratch/pratyusha_mitra/exp21_continues (3 GPU shards). Pair file data/pairs_4800.jsonl.

Step 6 = English MTI span projected through alignment links (target tokens in target order, edge punctuation stripped); no extra translation. Identical rows within a (dataset, MT, MTI, aligner) cell are merged with an occurrence count.
Step 7 = random sample (seed 42, 8 unique aligned pairs per dataset/MT/MTI/aligner cell; 1,152 per language = 768 first-batch + 384 second-batch) judged by Claude Sonnet agents; every other aligned row is flagged "Manual needed" in S8 with empty manual-verdict column.
Step 8 = all rows kept, with a Validation status column (Approved/Rejected (Claude), Manual needed, No alignment).

Caveats
- Judges are Claude only; no human gold labels. Verdict codes: A, R:NOT_MEDICAL, R:WRONG_TAG, R:BAD_BOUNDARY, R:PARTIAL, R:EXTRA, R:WRONG.
- First-pass agents for some chunks (ta_04, te_04, te_05, bn_04, te_03, bn_01) admitted judging from terms only or used a stricter extra-word rule, so they were re-judged item by item (S7 "judge pass").
- The re-judge addendum made R:WRONG mandatory when the target term is not a contiguous string in the target sentence (aligner joins non-adjacent words). First-pass chunks did not apply that rule, so re-judged chunks are stricter than the others. Use the "target span contiguous?" column to separate that effect.
- Re-judge vs first pass: approve/reject agreement bn 87%, ta 93%, te 86%.
- Tracker step 7 is ticked for all 144 rows per language after the second batch.
Scripts: scripts/ (prepare_pairs.py, run_binaryalign.py, build_workbooks.py, merge_judgments.py, cluster setup/run shell scripts).

CORRECTION (26 Nov 2026): the first workbook build silently dropped SimAlign and AWESOME-align rows for TranslateGemma and Sarvam (MT-name mismatch in pair ids: 'google/translategemma-4b-it', 'sarvamai/sarvam-translate' vs 'TranslateGemma', 'Sarvam'). Fixed in scripts/build_workbooks.py (names normalised, build aborts on any unmatched pair). Final term rows: Bengali 15,474, Tamil 15,816, Telugu 15,759.
Judging passes (workbook S7 'judge pass' column): first pass; re-judge (per-item, sentence-checked, contiguity required); batch 2 (same rules). For a uniform comparison the report uses a strict criterion: Claude approved AND target span contiguous in the sentence.
Report: ../../08_submission_report_latex/final_report/main.pdf
