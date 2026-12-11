"""Tag-wise MT-error examples and error-type counts (Bengali, valid English spans, MT-stage items)."""
import csv, collections, os
import re
def fb(t):
    """wrap Devanagari / Gujarati runs in the fallback fonts used by the report"""
    t = re.sub(r"[\u0900-\u097F]+", lambda m: "\\dnf{" + m.group(0) + "}", t)
    return re.sub(r"[\u0A80-\u0AFF]+", lambda m: "\\guf{" + m.group(0) + "}", t)
R = "../data/llm_judge_results/judged_merged.csv"
rows = [r for r in csv.DictReader(open(R, encoding="utf-8")) if r["lang"] == "bn"]
ok = lambda r: r["enok"] in ("True", "1", "true")
mt = [r for r in rows if r["src"] == "MT" and ok(r)]
TYPES = ["wrong_transliteration", "mistranslation", "omission", "register_or_word_choice", "other"]
lab = {"wrong_transliteration": "wrong translit.", "mistranslation": "mistranslation", "omission": "omission", "register_or_word_choice": "word choice", "other": "other"}
out = []
for t in ("TREATMENT", "PROBLEM", "TEST"):
    a = [r for r in mt if r["tag"] == t]; c = collections.Counter(r["opus_type"] for r in a)
    out.append(f"{t} & {len(a)} & " + " & ".join(str(c.get(k, 0)) for k in TYPES) + r" \\")
open("generated/tag_errtypes.tex", "w").write("\n".join(out).rstrip("\\ \n") + "\n")
PICK = [("TREATMENT", "BhashaVerse", "paracetamol"), ("TREATMENT", "BhashaVerse", "alpha methyldopa"),
        ("TREATMENT", "BhashaVerse", "carbetocin"), ("TREATMENT", "BhashaVerse", "aspirin"),
        ("TREATMENT", "BhashaVerse", "a heart procedure"), ("TREATMENT", "BhashaVerse", "iron-rich meals"),
        ("PROBLEM", "BhashaVerse", "anemia"), ("PROBLEM", "TranslateGemma", "diabetes"),
        ("PROBLEM", "TranslateGemma", "hyperglycemia"), ("PROBLEM", "BhashaVerse", "vomiting"),
        ("TEST", "BhashaVerse", "your iron levels"), ("TEST", "TranslateGemma", "a urine pregnancy test")]
seen = set(); res = []
for tag, m, en in PICK:
    for r in mt:
        if r["tag"] == tag and r["mt"] == m and r["en_span"] == en and (tag, m, en) not in seen:
            seen.add((tag, m, en))
            esc = lambda s: s.replace("_", r"\_").replace("&", r"\&")
            sc = "/".join(str(int(float(r["raw_f" + k]))) for k in "123")
            res.append(f"{tag} & {m} & {esc(en)} & \\bn{{{fb(r['tgt_span'])}}} & {esc(r['opus_type'].replace('_',' '))} & {sc}")
            break
open("generated/tag_examples.tex", "w", encoding="utf-8").write(" \\\\\n".join(res) + "\n")
print(len(res), open("generated/tag_errtypes.tex").read())

# ---- Tamil and Telugu examples (25% samples)
ALL = list(csv.DictReader(open(R, encoding="utf-8")))
PICK2 = {
 "ta": ("ta", [("TREATMENT","Sarvam","iron"),("TREATMENT","BhashaVerse","folic acid"),("TREATMENT","BhashaVerse","tubal ligation"),
               ("TREATMENT","TranslateGemma","tubal ligation"),("PROBLEM","TranslateGemma","syphilis"),("PROBLEM","Sarvam","an elbow injury"),
               ("PROBLEM","IndicTrans2","allergic"),("TEST","IndicTrans2","my blood work")]),
 "te": ("te", [("TREATMENT","TranslateGemma","Paracetamol"),("TREATMENT","BhashaVerse","hydralazine"),("TREATMENT","TranslateGemma","appendix surgery"),
               ("TREATMENT","TranslateGemma","antiplatelet medicines"),("PROBLEM","IndicTrans2","dizzy"),("PROBLEM","BhashaVerse","pregnancy"),
               ("PROBLEM","IndicTrans2","Any nausea"),("TEST","Sarvam","a urine pregnancy test")]),
}
for lang, (fnt, pk) in PICK2.items():
    pool = [r for r in ALL if r["lang"] == lang and r["src"] == "MT" and ok(r)]
    res = []
    for tag, m, en in pk:
        for r in pool:
            if r["tag"] == tag and r["mt"] == m and r["en_span"] == en:
                esc = lambda s: s.replace("_", r"\_").replace("&", r"\&")
                sc = "/".join(str(int(float(r["raw_f" + k]))) for k in "123")
                res.append(f"{tag} & {m} & {esc(en)} & \\{fnt}{{{fb(r['tgt_span'])}}} & {esc(r['opus_type'].replace('_',' '))} & {sc}")
                break
    open(f"generated/tag_examples_{lang}.tex", "w", encoding="utf-8").write(" \\\\\n".join(res) + "\n")
    print(lang, len(res))
