"""Generates tables for the LLM-as-judge chapter from llm_judge/results (judged_merged.csv, summary_numbers.json)."""
import re, csv, json, random, statistics as st, collections
R = "../data/llm_judge_results/"
rows = list(csv.DictReader(open(R + "judged_merged.csv", encoding="utf-8")))
S = json.load(open(R + "summary_numbers.json"))
MT = ["IndicTrans2", "BhashaVerse", "TranslateGemma", "Sarvam"]; LG = {"bn": "Bengali", "ta": "Tamil", "te": "Telugu"}
FONT = {"bn": r"\bn", "ta": r"\ta", "te": r"\te"}
def esc(s):
    s = str(s)
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"), ("_", r"\_"), ("{", r"\{"), ("}", r"\}")]: s = s.replace(a, b)
    return s
f = lambda r, k: float(r[k]); W = lambda t: (lambda txt: open("generated/" + t, "w").write(re.sub(r"\s*\\\\\s*$", "", txt)))
mean = lambda v: sum(v) / len(v)
def sel(l, **kw): return [r for r in rows if r["lang"] == l and all(r[k] == v for k, v in kw.items())]
num = {}
# 1. MT x factor table (raw means, composite z), per language
o = []
for l in LG:
    n = len(sel(l)); o.append(r"\textbf{%s} (n=%d) & & & & & & \\" % (LG[l], n))
    for m in MT:
        s = sel(l, mt=m)
        o.append(" & ".join([m] + ["%.1f" % mean([f(r, "raw_" + k) for r in s]) for k in ("f1", "f2", "f3")] + ["%.1f" % mean([f(r, "raw_comp") for r in s])] + ["%+.2f" % mean([f(r, "z_" + k) for r in s]) for k in ("f1", "f2", "f3")][:0] + ["%+.2f" % mean([f(r, "z_comp") for r in s]), str(len(s))]) + r" \\")
    o.append(r"\midrule")
W("rubric_mt.tex")("\n".join(o).rsplit("\n\\midrule", 1)[0])
# 2. stage table (Bengali, % of items by consensus source) per MT + counts
o = []
for l in LG:
    for m in MT:
        s = sel(l, mt=m); c = collections.Counter(r["src"] for r in s); n = len(s)
        o.append(" & ".join([LG[l] if m == MT[0] else "", m] + ["%.1f" % (100 * c[k] / n) for k in ("NONE", "MT", "ALIGN", "MTI", "DISAGREE")] + [str(n)]) + r" \\")
    o.append(r"\midrule")
W("rubric_stage.tex")("\n".join(o).rsplit("\n\\midrule", 1)[0])
# 3. tag x MT (Bengali): mean z and %MT-error among valid English spans
o = []
for t in ("PROBLEM", "TREATMENT", "TEST"):
    cells = []
    for m in MT:
        s = sel("bn", tag=t, mt=m); v = [r for r in s if r["enok"] == "True"]
        cells.append("%+.2f / %.0f\\%%" % (mean([f(r, "z_comp") for r in s]), 100 * sum(r["src"] == "MT" for r in v) / max(1, len(v))))
    o.append(" & ".join([t, str(len(sel("bn", tag=t, mt="IndicTrans2")))] + cells) + r" \\")
W("rubric_tag.tex")("\n".join(o))
# 3b. same for Tamil / Telugu
for l in ("ta", "te"):
    o = []
    for t in ("PROBLEM", "TREATMENT", "TEST"):
        cells = []
        for m in MT:
            s = sel(l, tag=t, mt=m); v = [r for r in s if r["enok"] == "True"]
            cells.append("%+.2f / %.0f\\%%" % (mean([f(r, "z_comp") for r in s]), 100 * sum(r["src"] == "MT" for r in v) / max(1, len(v))) if s else "--")
        o.append(" & ".join([t, str(len(sel(l, tag=t, mt="IndicTrans2")))] + cells) + r" \\")
    W("rubric_tag_%s.tex" % l)("\n".join(o))
# 4. agreement
A = S["agreement"]; o = []
for k, n in (("f1", "Term accuracy"), ("f2", "Span quality"), ("f3", "Terminology \\& fluency")):
    a = A[k]; o.append(" & ".join([n, "%.1f" % a["opus_mean"], "%.1f" % a["sonnet_mean"], "%.1f" % a["opus_sd"], "%.1f" % a["sonnet_sd"], "%.2f" % a["pearson"], "%.1f" % a["mean_abs_diff"]]) + r" \\")
W("rubric_agree.tex")("\n".join(o))
num["kappa"] = A["error_source"]["cohen_kappa"]; num["agree"] = round(100 * A["error_source"]["raw_agreement"], 1)
# 5. paired differences
o = []
for k, v in S["paired_diff"].items():
    sig = "yes" if (v["lo"] > 0 or v["hi"] < 0) else "no"
    o.append(" & ".join([k.replace(" - ", " $-$ "), str(v["n"]), "%+.2f" % v["diff"], "[%+.2f, %+.2f]" % (v["lo"], v["hi"]), sig]) + r" \\")
W("rubric_paired.tex")("\n".join(o))
# 6. Bengali examples per error source (seeded)
rng = random.Random("rubric-examples"); o = []
for src, lab in (("MT", "MT stage"), ("ALIGN", "Alignment stage"), ("MTI", "MTI stage")):
    pool = [r for r in sel("bn") if r["src"] == src and r["opus_src"] == r["sonnet_src"] == src]; rng.shuffle(pool)
    seen = set(); k = 0
    for r in pool:
        if (r["mt"], r["opus_type"]) in seen: continue
        seen.add((r["mt"], r["opus_type"])); k += 1
        o.append(" & ".join([lab if k == 1 else "", esc(r["mt"]), esc(r["en_sentence"][:110]) + r" \newline \textbf{" + esc(r["en_span"]) + "}", r"\bn{" + esc(r["tgt_sentence"][:140]) + r"}\newline span: \bn{" + esc(r["tgt_span"]) + "}", esc(r["opus_type"].replace("_", " ")),
                              "%d/%d/%d" % (int(r["opus_f1"]), int(r["opus_f2"]), int(r["opus_f3"]))]) + r" \\ \midrule")
        if k == 4: break
W("rubric_examples.tex")("\n".join(o).rsplit(r" \\ \midrule", 1)[0])
# 7. headline numbers
nb = len(sel("bn")); num.update(n_bn=nb, n_ta=len(sel("ta")), n_te=len(sel("te")), n_all=len(rows))
c = collections.Counter(r["src"] for r in sel("bn")); num["bn_none"] = round(100 * c["NONE"] / nb, 1); num["bn_align"] = round(100 * c["ALIGN"] / nb, 1); num["bn_mt"] = round(100 * c["MT"] / nb, 1); num["bn_mti"] = round(100 * c["MTI"] / nb, 1); num["bn_dis"] = round(100 * c["DISAGREE"] / nb, 1)
W("rubric_numbers.tex")("\n".join(r"\newcommand{\Rb%s}{%s}" % (k.replace("_", "").replace("bn", "Bn").replace("ta", "Ta").replace("te", "Te").replace("none", "None").replace("align", "Align").replace("mti", "Mti").replace("dis", "Dis").replace("all", "All").replace("agree", "Agree").replace("kappa", "Kappa").replace("mt", "Mt"), v) for k, v in num.items()))
print(num)
print(open("generated/rubric_numbers.tex").read())
