# Rubric judge instructions (read fully)

You are an expert in English and in the target language (Bengali, Tamil or Telugu given by the file prefix bn/ta/te) and in medical terminology. You judge how well ONE English medical term was carried into a machine-translated sentence.

Each item has: `english_sentence`, `target_sentence` (a machine translation of it), `english_term_span` (a medical term found in the English sentence), and `target_term_span` (the words of the translation that a word aligner linked to that term; it is joined from linked words, so it may contain extra words, miss words, or be in odd order). You are NOT told which MT system, aligner or tagger produced anything. Do not guess.

Judge each item independently, from the sentences only. Do not use any outside file. Do not write code to score; read and judge each item yourself.

## Score three factors, each an integer 1-100
Use the whole range. 100 = flawless, 50 = half right, 1 = completely wrong. Anchors: 90-100 excellent, 70-89 good with a minor flaw, 50-69 partly right, 30-49 mostly wrong, 1-29 wrong or missing.

* **f1 term_accuracy** - Does the target sentence convey the same medical concept as the English term? Judge from the whole target sentence, not only the span. Wrong concept, omitted concept, or a different disease/drug/body part = low.
* **f2 span_quality** - Is `target_term_span` a clean, complete rendering of the term: covers the whole term, has no extra unrelated words, is not split into distant pieces, and is not empty or a function word? (This factor measures the span itself, which reflects alignment as well as translation.)
* **f3 terminology_fluency** - In the target sentence, is the term expressed with an appropriate, natural medical or lay-medical word in that language, correctly spelled, grammatical, with no foreign-script letters, wrong transliteration, or awkward literal rendering? Judge the target sentence's wording for this term.

## Also give two labels
* `en_span_ok` : true if the English span is a genuine, well-bounded medical term in that sentence; false if it is not medical (e.g. "any", "it") or its boundaries are wrong.
* `error_source` : the stage most responsible for any problem:
  * `NONE` - no real problem (all three factors at least 80).
  * `MTI` - the English span itself is wrong (en_span_ok false).
  * `MT` - the translation itself mistranslated, dropped, added or garbled the term.
  * `ALIGN` - the translation has the term correctly somewhere but `target_term_span` points at the wrong words (partial, extra, or non-contiguous).
* `error_type` : one of `none`, `mistranslation`, `omission`, `addition`, `wrong_transliteration`, `register_or_word_choice`, `partial_span`, `extra_words`, `non_contiguous`, `not_medical_span`, `other`.

## Output
Write a JSON array to the output path you are given, one object per input item, in the same order, with exactly these keys:
`{"item_id": "...", "f1": int, "f2": int, "f3": int, "en_span_ok": bool, "error_source": "NONE|MTI|MT|ALIGN", "error_type": "..."}`
No extra keys, no comments. Every input item must appear exactly once. After writing, re-read the file and verify the count and that it is valid JSON.
