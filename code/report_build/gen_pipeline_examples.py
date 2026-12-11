"""Builds generated/pipeline_examples_{Bengali,Tamil,Telugu}.tex: 12 end-to-end examples per language (6 Sakhi + 6 MTS-Dialog)."""
import openpyxl, json, random, re
R = "../data/exp21_workbooks/MEDI-MQM-EXP21-CONTINUES-%s.xlsx"
FONT = {"Bengali": r"\bn", "Tamil": r"\ta", "Telugu": r"\te"}
def esc(s):
    s = str(s)
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\^{}")]:
        s = s.replace(a, b)
    return s
def sheet(wb, n):
    rows = list(wb[n].iter_rows(values_only=True)); h = rows[0]
    return [dict(zip(h, r)) for r in rows[1:]]
STATUS_NOTE = {"A": "approved", "R:NOT_MEDICAL": "not medical", "R:WRONG_TAG": "wrong tag", "R:BAD_BOUNDARY": "bad boundary",
               "R:PARTIAL": "partial span", "R:EXTRA": "extra words", "R:WRONG": "wrong span"}
for lang in FONT:
    wb = openpyxl.load_workbook(R % lang, read_only=True)
    s7, s6, s3, s12, s8 = (sheet(wb, n) for n in ["S7_Validation_Claude", "S6_BilingualTerms", "S3_WordAlign", "S1_S2_Source_MT", "S8_Lexicon"])
    s6 = {r["id"]: r for r in s6}; s8 = {r["id"]: r for r in s8}
    s3 = {(r["text_id"], r["MT"]): r for r in s3}
    s12 = {r["text_id"]: r for r in s12}
    mtcol = {k: [c for c in s12["sakhi_001_p1"] if c.startswith(k)][0] for k in ["IndicTrans2", "BhashaVerse", "TranslateGemma", "Sarvam"]}
    alcol = {"SimAlign": "SimAlign tuples", "AWESOME-align": "AWESOME-align tuples", "BinaryAlign": "BinaryAlign tuples"}
    cand = []
    for r in s7:
        e = s6.get(r["id"]); 
        if not e: continue
        tid = e["example text_id"]; src = s12[tid]
        sent = src["English (Step 1)"]; mt = src[mtcol[r["MT"]]]
        if not (25 <= len(sent) <= 95) or len(mt) > 120 or r["English term"].lower() not in sent.lower(): continue
        if r["aligner"] not in alcol or (tid, r["MT"]) not in s3: continue
        cand.append((r, e, tid, sent, mt))
    rng = random.Random("pipeline-examples|" + lang); chosen = []
    for ds in ["Sakhi", "MTS-Dialog"]:
        pool = [c for c in cand if c[0]["dataset"] == ds]; rng.shuffle(pool)
        ok = [c for c in pool if c[0]["reason"] == "A"]; bad = [c for c in pool if c[0]["reason"] != "A"]
        pick, seen = [], set()
        for c in ok[:200] + bad[:2]:
            key = (c[0]["MT"], c[0]["aligner"]) if c[0]["reason"] == "A" else None
            if key and key in seen: continue
            if key: seen.add(key)
            pick.append(c)
            if len([p for p in pick if p[0]["reason"] == "A"]) >= 5 and len(pick) >= 5: break
        pick = [p for p in pick if p[0]["reason"] == "A"][:5] + [b for b in bad if b[0]["reason"] != "A"][:1]
        chosen += pick
    f = FONT[lang]; out = []
    for i, (r, e, tid, sent, mt) in enumerate(chosen, 1):
        term = r["English term"]
        m = re.search(re.escape(term), sent, re.I)
        sent_t = esc(sent[:m.start()]) + r"\textbf{" + esc(sent[m.start():m.end()]) + "}" + esc(sent[m.end():])
        tup = json.loads(s3[(tid, r["MT"])][alcol[r["aligner"]]])
        words = set(w.lower().strip(".,?!;:()") for w in term.split())
        links = [(a, b) for a, b in tup if a.lower().strip(".,?!;:()") in words and b]
        links_t = r"\newline ".join(esc(a) + r"$\to$\newline " + "%s{%s}" % (f, esc(b)) for a, b in links[:5]) or "--"
        ok = r["reason"] == "A"
        verdict = (r"\checkmark{} A" if ok else r"$\times$ " + esc(r["reason"].replace("R:", "R:").replace("_", " ")))
        lex = s8.get(r["id"], {}).get("Validation status", "")
        step8 = "In lexicon" if ok else "Rejected"
        out.append(" & ".join([
            "%d" % i,
            r"\textit{%s}\newline %s" % (esc(r["dataset"]), sent_t),
            r"\textit{%s}\newline %s{%s}" % (esc(r["MT"]), f, esc(mt)),
            r"\textit{%s}\newline %s" % (esc(r["aligner"]), links_t),
            r"\textit{%s}\newline %s" % (esc(r["MTI model"]).replace(r"\_", r"\_\allowbreak "), esc(term)),
            esc(r["tag set"]).replace(r"\_", r"\_\allowbreak "),
            "%s{%s}" % (f, esc(r[lang + " term"])),
            verdict, step8]) + r" \\ \midrule")
    open("generated/pipeline_examples_%s.tex" % lang, "w").write("\n".join(out).rsplit(" \\\\ \\midrule", 1)[0])
    print(lang, len(chosen), sum(1 for c in chosen if c[0]["reason"] != "A"), "rejected;", len(cand), "candidates")
