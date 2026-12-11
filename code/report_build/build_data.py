#!/usr/bin/env python3
"""Compute every number, figure and table used in the report from the project files.
Outputs: figures/*.pdf, generated/*.tex (tables + macros). Re-run after any data change."""
import json, re, csv, random, collections, statistics as st
from pathlib import Path
import openpyxl
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
EXP = HERE.parents[1] / "04_experiments"
E20 = EXP / "experiment_20_final_200_sample_mt"
C = EXP / "exp21_continues"
FIG, GEN = HERE / "figures", HERE / "generated"
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
NAVY, TEAL, ORANGE, GREY = "#1F3864", "#2A9D8F", "#E76F51", "#8D99AE"

def jl(p): return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]
def esc(s):
    s = str(s)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("$", r"\$"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")):
        s = s.replace(a, b)
    return s
def bn(s):
    """Bengali text; stray Devanagari/Gujarati letters (seen in some MT outputs) get fallback fonts so nothing renders blank."""
    out, cur, kind = [], "", "bn"
    def flush():
        nonlocal cur
        if cur:
            out.append({"bn": r"\bn{%s}", "dn": r"\dnf{%s}", "gu": r"\guf{%s}"}[kind] % esc(cur)); cur = ""
    for ch in s:
        o = ord(ch)
        k = "gu" if 0x0A80 <= o <= 0x0AFF else ("dn" if 0x0900 <= o <= 0x097F and o not in (0x0964, 0x0965) else "bn")
        if k != kind: flush(); kind = k
        cur += ch
    flush()
    return "".join(out)
def pct(a, b): return f"{100*a/b:.1f}\\%" if b else "--"
MAC = {}
def mac(name, val): MAC[name] = val

# ---------------------------------------------------------------- load
turns = jl(E20 / "data/frozen_turns_400.jsonl")
mti_rows = {r["text_id"]: r for r in jl(E20 / "results/mti/mti_six_models_400_turns.jsonl")}
pairs = jl(C / "data/pairs_4800.jsonl")
MTS = ["IndicTrans2", "BhashaVerse", "TranslateGemma", "Sarvam"]
MTIS = ["i2b2", "radiology", "anatem", "bc5cdr", "bionlp13cg", "ncbi_disease"]
ALN = {"simalign": "SimAlign", "awesome": "AWESOME-align", "binaryalign": "BinaryAlign"}
DS = ["Sakhi", "MTS-Dialog"]
wb_bn = openpyxl.load_workbook(C / "results/MEDI-MQM-EXP21-CONTINUES-Bengali.xlsx", read_only=True)
S6 = [r for r in wb_bn["S6_BilingualTerms"].iter_rows(min_row=2, values_only=True)]
S7 = [r for r in wb_bn["S7_Validation_Claude"].iter_rows(min_row=2, values_only=True)]
MT_NORM = {"google/translategemma-4b-it": "TranslateGemma", "sarvamai/sarvam-translate": "Sarvam"}
def npid(r): return f"{r.get('text_id', r.get('source_id'))}|{r['target_language']}|{MT_NORM.get(r['mt_model'], r['mt_model'])}"
aligns = {k: {npid(r): r for r in jl(C / f"results/alignments_{k}_4800.jsonl")} for k in ALN}
for k in ALN:
    miss = [p["pair_id"] for p in pairs if p["pair_id"] not in aligns[k]]
    assert not miss, (k, miss[:3])
words = lambda s: s.split()

# ---------------------------------------------------------------- EDA (Chapter datasets)
def sent_count(s): return max(1, len([x for x in re.split(r"[.?!]+\s", s.strip()) if x.strip()]))
eda = {}
for ds in DS:
    for role in sorted({t["speaker_or_role"] for t in turns if t["dataset"] == ds}) + ["ALL"]:
        ts = [t for t in turns if t["dataset"] == ds and (role == "ALL" or t["speaker_or_role"] == role)]
        wl = [len(words(t["source_text"])) for t in ts]
        eda[(ds, role)] = dict(n=len(ts), words=sum(wl), mean=st.mean(wl), med=st.median(wl), mn=min(wl), mx=max(wl), sd=st.pstdev(wl),
                               chars=st.mean(len(t["source_text"]) for t in ts), sents=st.mean(sent_count(t["source_text"]) for t in ts),
                               digits=sum(1 for t in ts for w in words(t["source_text"]) if re.search(r"\d", w)))
STOP = set("the a an and or of to in on for with is are was were be been it you your i my me we they he she this that these those at by from as can do does did have has had not no if so but about what when how any there their them will would should could may might than then also just more some very all into up out one like get".split())
def top_words(ds, k=12):
    c = collections.Counter(w.lower().strip(".,?!;:\"'()") for t in turns if t["dataset"] == ds for w in words(t["source_text"]))
    return [(w, n) for w, n in c.most_common(200) if w and w not in STOP and len(w) > 2][:k]
vocab = {ds: len({w.lower().strip(".,?!;:\"'()") for t in turns if t["dataset"] == ds for w in words(t["source_text"])}) for ds in DS}
with open(GEN / "tab_eda.tex", "w") as f:
    f.write("\\begin{tabular}{llrrrrrrr}\\toprule\nDataset & Turn type & Turns & Words & Mean & Median & Min--Max & Std & Digit tokens \\\\\\midrule\n")
    for (ds, role), d in eda.items():
        if role == "ALL": f.write("\\midrule\n")
        rl = role if role != 'ALL' else '\\textbf{all}'
        f.write(f"{ds} & {rl} & {d['n']} & {d['words']:,} & {d['mean']:.1f} & {d['med']:.0f} & {d['mn']}--{d['mx']} & {d['sd']:.1f} & {d['digits']} \\\\\n")
    f.write("\\bottomrule\\end{tabular}\n")
with open(GEN / "tab_topwords.tex", "w") as f:
    f.write("\\begin{tabular}{lp{0.38\\textwidth}p{0.38\\textwidth}}\\toprule\nDataset & Most frequent content words (count) & Vocabulary \\\\\\midrule\n")
    for ds in DS:
        tw_ = ', '.join(esc(w) + ' (' + str(n) + ')' for w, n in top_words(ds))
        f.write(f"{ds} & {tw_} & {vocab[ds]:,} distinct word forms \\\\\n")
    f.write("\\bottomrule\\end{tabular}\n")
for ds, key in (("Sakhi", "Sakhi"), ("MTS-Dialog", "Mts")):
    d = eda[(ds, "ALL")]
    mac(f"{key}Turns", d["n"]); mac(f"{key}Words", f"{d['words']:,}"); mac(f"{key}Mean", f"{d['mean']:.1f}")
mac("TotalWords", f"{sum(eda[(d,'ALL')]['words'] for d in DS):,}")
fig, ax = plt.subplots(1, 2, figsize=(7, 2.6))
for i, ds in enumerate(DS):
    for role, col in zip(sorted({t["speaker_or_role"] for t in turns if t["dataset"] == ds}), (NAVY, ORANGE)):
        ax[i].hist([len(words(t["source_text"])) for t in turns if t["dataset"] == ds and t["speaker_or_role"] == role], bins=15, alpha=.7, color=col, label=role)
    ax[i].set_title(ds); ax[i].set_xlabel("words per turn"); ax[i].set_ylabel("turns"); ax[i].legend(frameon=False)
plt.tight_layout(); plt.savefig(FIG / "eda_lengths.pdf"); plt.close()

# ---------------------------------------------------------------- MT outputs
LANGS = {"bn": "Bengali", "ta": "Tamil", "te": "Telugu"}
RANGE = {"bn": (0x0980, 0x09FF), "ta": (0x0B80, 0x0BFF), "te": (0x0C00, 0x0C7F)}
def script_ratio(s, lg):
    lo, hi = RANGE[lg]; letters = [c for c in s if c.isalpha()]
    return sum(lo <= ord(c) <= hi for c in letters) / len(letters) if letters else 0
FOREIGN = (0x0900, 0x0DFF)
def foreign_indic(s, lg):
    lo, hi = RANGE[lg]
    return any(FOREIGN[0] <= ord(c) <= FOREIGN[1] and not (lo <= ord(c) <= hi) and ord(c) not in (0x0964, 0x0965) and c.isalpha() for c in s)
def degenerate(s):
    w = s.split(); run = 1
    for a, b in zip(w, w[1:]):
        run = run + 1 if a == b else 1
        if run >= 4: return True
    g = [tuple(w[i:i+3]) for i in range(len(w)-2)]
    return bool(g) and len(set(g)) / len(g) < 0.6
mtstat = {}
for p in pairs:
    mtstat.setdefault((p["mt_model"], p["target_language"]), []).append(p)
with open(GEN / "tab_mt_stats.tex", "w") as f:
    f.write("\\begin{tabular}{llrrrrr}\\toprule\nMT system & Lang. & Outputs & Words src$\\to$tgt & Target script & Degenerate & Foreign script \\\\\\midrule\n")
    for mt in MTS:
        for lg in LANGS:
            ps = mtstat[(mt, lg)]; sw = st.mean(len(p["source_tokens"]) for p in ps); tw = st.mean(len(p["target_tokens"]) for p in ps)
            sr = st.mean(script_ratio(p["target_text"], lg) for p in ps); dg = sum(degenerate(p["target_text"]) for p in ps); fi = sum(foreign_indic(p["target_text"], lg) for p in ps)
            f.write(f"{mt} & {LANGS[lg]} & {len(ps)} & {sw:.1f} $\\to$ {tw:.1f} & {100*sr:.1f}\\% & {dg} & {fi} \\\\\n")
        if mt != MTS[-1]: f.write("\\midrule\n")
    f.write("\\bottomrule\\end{tabular}\n")

SAMPLES = ["sakhi_001_p1", "sakhi_001_p2", "mts_003_p1", "mts_003_p2", "mts_006_p1"]
def first_sentences(s, n=2):
    parts = re.split(r"(?<=[.?!।])\s+", s.strip()); return " ".join(parts[:n])
trun = {t["text_id"]: t for t in turns}
bnpair = {(p["text_id"], p["mt_model"]): p for p in pairs if p["target_language"] == "bn"}
with open(GEN / "mt_samples.tex", "w") as f:
    for sid in SAMPLES:
        t = trun[sid]
        f.write(f"\\paragraph{{{esc(sid)} ({t['dataset']}, {esc(t['speaker_or_role'])}).}} \\emph{{{esc(first_sentences(t['source_text']))}}}\n\\begin{{description}}[leftmargin=1.2em,itemsep=1pt]\n")
        for mt in MTS:
            f.write(f"\\item[{mt}] {bn(first_sentences(bnpair[(sid, mt)]['target_text']))}\n")
        f.write("\\end{description}\n")

# COMET / XCOMET (Bengali, 400 components, from experiment 16 interpretation report)
COMET = {"BhashaVerse": (-0.7222, 0.2016, 112, 41, 0), "IndicTrans2": (0.5529, 0.8691, 15, 546, 111), "TranslateGemma": (0.5945, 0.8795, 16, 463, 108)}
with open(GEN / "tab_comet.tex", "w") as f:
    f.write("\\begin{tabular}{lrrrrr}\\toprule\nMT system (Bengali, 400 turns) & COMET-QE & XCOMET-XL & Critical spans & Major spans & Minor spans \\\\\\midrule\n")
    for mt, (c, x, cr, ma, mi) in COMET.items(): f.write(f"{mt} & {c:+.3f} & {x:.3f} & {cr} & {ma} & {mi} \\\\\n")
    f.write("\\bottomrule\\end{tabular}\n")
fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.4))
names = list(COMET); cols = [ORANGE, NAVY, TEAL]
ax[0].bar(names, [COMET[n][0] for n in names], color=cols); ax[0].axhline(0, color="k", lw=.6); ax[0].set_title("COMET-QE (reference-free)")
ax[1].bar(names, [COMET[n][1] for n in names], color=cols); ax[1].set_title("XCOMET-XL"); ax[1].set_ylim(0, 1)
for a in ax: a.tick_params(axis="x", labelrotation=20)
plt.tight_layout(); plt.savefig(FIG / "comet_xcomet.pdf"); plt.close()

# ---------------------------------------------------------------- MTI
ents = collections.defaultdict(list)
for tid, r in mti_rows.items():
    for e in r["entities"]: ents[e["mti_model"]].append((tid, e))
tags = {m: collections.Counter(e["label"] for _, e in ents[m]) for m in MTIS}
with open(GEN / "tab_mti_models.tex", "w") as f:
    f.write("\\begin{tabular}{lrrrrrr}\\toprule\nMTI model & Entities & Turns $\\ge$1 & Sakhi & MTS & Per 100 w. & Tags \\\\\\midrule\n")
    tw = sum(d['words'] for k, d in eda.items() if k[1] == 'ALL')
    for m in MTIS:
        e = ents[m]; ds_c = collections.Counter(trun[t]["dataset"] for t, _ in e)
        f.write(f"{esc(m)} & {len(e)} & {len({t for t, _ in e})} & {ds_c['Sakhi']} & {ds_c['MTS-Dialog']} & {100*len(e)/tw:.2f} & {len(tags[m])} \\\\\n")
    f.write("\\bottomrule\\end{tabular}\n")
with open(GEN / "tab_tagsets.tex", "w") as f:
    f.write("\\begin{tabular}{lp{0.78\\textwidth}}\\toprule\nMTI model & Tag set built from the 400 turns (entity count) \\\\\\midrule\n")
    for m in MTIS:
        tg = ', '.join(esc(t) + ' (' + str(n) + ')' for t, n in tags[m].most_common())
        f.write(f"{esc(m)} & {tg} \\\\\n")
    f.write("\\bottomrule\\end{tabular}\n")
mac("MtiTotal", sum(len(ents[m]) for m in MTIS)); mac("TagTotal", sum(len(tags[m]) for m in MTIS))
with open(GEN / "mti_samples.tex", "w") as f:
    for sid in ("sakhi_001_p2", "mts_003_p2", "mts_006_p1"):
        f.write(f"\\paragraph{{{esc(sid)}.}} \\emph{{{esc(first_sentences(trun[sid]['source_text'], 3))}}}\\\\\n")
        f.write("\\begin{tabular}{lp{0.74\\textwidth}}\\toprule\nModel & (term, tag) \\\\\\midrule\n")
        for m in MTIS:
            ee = [e for t, e in ents[m] if t == sid]
            txt = '; '.join('(' + esc(e['text']) + ', ' + esc(e['label']) + ')' for e in ee) or '--'
            f.write(f"{esc(m)} & {txt} \\\\\n")
        f.write("\\bottomrule\\end{tabular}\\medskip\n\n")
fig, ax = plt.subplots(figsize=(6.2, 2.5)); x = range(len(MTIS)); w = .38
for i, (ds, col) in enumerate(zip(DS, (NAVY, ORANGE))):
    wc = eda[(ds, "ALL")]["words"]
    ax.bar([j + (i-.5)*w for j in x], [100*sum(1 for t, _ in ents[m] if trun[t]["dataset"] == ds)/wc for m in MTIS], w, label=ds, color=col)
ax.set_xticks(list(x)); ax.set_xticklabels(MTIS, rotation=20); ax.set_ylabel("entities per 100 words"); ax.legend(frameon=False)
plt.tight_layout(); plt.savefig(FIG / "mti_density.pdf"); plt.close()

# ---------------------------------------------------------------- Alignment (Bengali)
bn_pairs = [p for p in pairs if p["target_language"] == "bn"]
al_stat = {}
for k in ALN:
    ls, sf, tf = [], [], []
    for p in bn_pairs:
        a = aligns[k][p["pair_id"]]["alignment_links"]; ls.append(len(a))
        sf.append(len({s for s, _ in a}) / max(1, len(p["source_tokens"]))); tf.append(len({t for _, t in a}) / max(1, len(p["target_tokens"])))
    rows6 = [r for r in S6 if r[4] == ALN[k]]
    al_stat[k] = dict(links=st.mean(ls), src=st.mean(sf), tgt=st.mean(tf), terms=len(rows6), aligned=sum(r[8] == "Yes" for r in rows6),
                      contig=sum(r[9] == "Yes" for r in rows6 if r[8] == "Yes"))
with open(GEN / "tab_aligners.tex", "w") as f:
    f.write("\\begin{tabular}{lrrrrrr}\\toprule\nAligner & Links/pair & Src aligned & Tgt aligned & Term pairs & Aligned & Contiguous \\\\\\midrule\n")
    for k, v in al_stat.items():
        f.write(f"{ALN[k]} & {v['links']:.1f} & {100*v['src']:.1f}\\% & {100*v['tgt']:.1f}\\% & {v['terms']:,} & {pct(v['aligned'], v['terms'])} & {pct(v['contig'], v['aligned'])} \\\\\n")
    f.write("\\bottomrule\\end{tabular}\n")
# entity-level agreement between aligners
def proj(p, links, e):
    sids = [i for i, (a, b) in enumerate(p["source_token_offsets"]) if a < e["end_char"] and b > e["start_char"]]
    l = collections.defaultdict(list)
    for s, t in links: l[s].append(t)
    return frozenset(t for s in sids for t in l.get(s, []))
agree = collections.defaultdict(lambda: [0, 0, 0.0])
for p in bn_pairs:
    for e in mti_rows[p["text_id"]]["entities"]:
        pr = {k: proj(p, aligns[k][p["pair_id"]]["alignment_links"], e) for k in ALN}
        for a, b in (("simalign", "awesome"), ("simalign", "binaryalign"), ("awesome", "binaryalign")):
            agree[(a, b)][0] += 1; agree[(a, b)][1] += pr[a] == pr[b]
            u = pr[a] | pr[b]; agree[(a, b)][2] += (len(pr[a] & pr[b]) / len(u)) if u else 1
with open(GEN / "tab_agreement.tex", "w") as f:
    f.write("\\begin{tabular}{lrrr}\\toprule\nAligner pair & Entity instances & Identical projected span & Mean Jaccard overlap \\\\\\midrule\n")
    for (a, b), (n, ex, j) in agree.items(): f.write(f"{ALN[a]} vs {ALN[b]} & {n:,} & {pct(ex, n)} & {j/n:.2f} \\\\\n")
    f.write("\\bottomrule\\end{tabular}\n")
fig, ax = plt.subplots(1, 2, figsize=(6.5, 2.4)); nm = [ALN[k] for k in ALN]
ax[0].bar(nm, [100*al_stat[k]["src"] for k in ALN], color=[NAVY, ORANGE, TEAL]); ax[0].set_title("English words aligned (%)")
ax[1].bar(nm, [100*al_stat[k]["contig"]/al_stat[k]["aligned"] for k in ALN], color=[NAVY, ORANGE, TEAL]); ax[1].set_title("Projected spans contiguous (%)")
for a in ax: a.tick_params(axis="x", labelrotation=20)
plt.tight_layout(); plt.savefig(FIG / "aligner_stats.pdf"); plt.close()
sample_p = bnpair[("sakhi_001_p2", "IndicTrans2")]
def sent_tuples(k, sid, mt, nwords=14):
    p = bnpair[(sid, mt)]; l = collections.defaultdict(list)
    for s, t in aligns[k][p["pair_id"]]["alignment_links"]: l[s].append(t)
    return [(re.sub(r"[.,;:!?]+$", "", w), " ".join(re.sub(r"[.,;:!?।]+$", "", p["target_tokens"][t]) for t in sorted(l.get(i, []))) ) for i, w in enumerate(p["source_tokens"])][:nwords]
with open(GEN / "align_samples.tex", "w") as f:
    f.write("\\begin{tabular}{lll}\\toprule\nEnglish & SimAlign & AWESOME-align / BinaryAlign \\\\\\midrule\n")
    T = {k: sent_tuples(k, "mts_003_p2", "IndicTrans2", 12) for k in ALN}
    for i in range(len(T["simalign"])):
        g = lambda k: bn(T[k][i][1]) if T[k][i][1] else '--'
        f.write(esc(T['simalign'][i][0]) + ' & ' + g('simalign') + ' & ' + g('awesome') + ' / ' + g('binaryalign') + ' \\\\\n')
    f.write("\\bottomrule\\end{tabular}\n")
with open(GEN / "align_samples_long.tex", "w") as f:
    for k in ALN:
        tup = sent_tuples(k, "sakhi_001_p2", "IndicTrans2", 22)
        items = ", ".join("(" + esc(a) + ", " + (bn(b) if b else '""') + ")" for a, b in tup)
        f.write("\\paragraph{" + ALN[k] + ".} {\\small " + items + "}\n")

# ---------------------------------------------------------------- Step 6/7/8 (Bengali, Claude validation)
ok = lambda r: r[8] == "\u2705"
A = [r for r in S7 if ok(r)]; R = [r for r in S7 if not ok(r)]
mac("BnSampled", len(S7)); mac("BnApproved", len(A)); mac("BnRejected", len(R)); mac("BnApprovePct", f"{100*len(A)/len(S7):.1f}")
mac("BnSixRows", f"{len(S6):,}"); mac("BnSixAligned", f"{sum(r[8]=='Yes' for r in S6):,}")
mac("BnManual", f"{sum(1 for r in S6 if r[8]=='Yes') - len(S7):,}")
def rate_table(path, key, order, label):
    """raw = Claude approved; strict = Claude approved AND the target span is a contiguous string in the sentence (uniform rule)."""
    with open(path, "w") as f:
        f.write(f"\\begin{{tabular}}{{lrrrrr}}\\toprule\n{label} & Judged & Approved (raw) & Raw rate & Approved (strict) & Strict rate \\\\\\midrule\n")
        for v in order:
            rs = [r for r in S7 if key(r) == v]
            a = sum(map(ok, rs)); sa = sum(1 for r in rs if ok(r) and r[11] == "Yes")
            f.write(f"{esc(v)} & {len(rs)} & {a} & {pct(a, len(rs))} & {sa} & {pct(sa, len(rs))} \\\\\n")
        f.write("\\bottomrule\\end{tabular}\n")
rate_table(GEN / "tab_val_aligner.tex", lambda r: r[4], list(ALN.values()), "Aligner")
rate_table(GEN / "tab_val_mti.tex", lambda r: r[3], MTIS, "MTI model")
rate_table(GEN / "tab_val_mt.tex", lambda r: r[2], MTS, "MT system")
rate_table(GEN / "tab_val_ds.tex", lambda r: r[1], DS, "Dataset")
PASSES = ["first pass", "re-judge (per-item, sentence-checked)", "batch 2 (per-item, sentence-checked)"]
with open(GEN / "tab_val_pass.tex", "w") as f:
    f.write("\\begin{tabular}{lrrrrrr}\\toprule\nJudge pass & SimAlign & AWESOME & BinaryAlign & Judged & Raw rate & Strict rate \\\\\\midrule\n")
    for ps in PASSES:
        rs = [r for r in S7 if r[10] == ps]
        cnt_a = [sum(1 for r in rs if r[4] == v) for v in ALN.values()]
        a = sum(map(ok, rs)); sa = sum(1 for r in rs if ok(r) and r[11] == "Yes")
        f.write(f"{esc(ps)} & {cnt_a[0]} & {cnt_a[1]} & {cnt_a[2]} & {len(rs)} & {pct(a, len(rs))} & {pct(sa, len(rs))} \\\\\n")
    f.write("\\bottomrule\\end{tabular}\n")
def ctrl_table(path, rows_, key, order, label):
    with open(path, "w") as f:
        f.write(f"\\begin{{tabular}}{{lrrr}}\\toprule\n{label} & Judged & Approved (strict) & Strict rate \\\\\\midrule\n")
        for v in order:
            rs = [r for r in rows_ if key(r) == v]; sa = sum(1 for r in rs if ok(r) and r[11] == "Yes")
            f.write(f"{esc(v)} & {len(rs)} & {sa} & {pct(sa, len(rs))} \\\\\n")
        f.write("\\bottomrule\\end{tabular}\n")
fair = [r for r in S7 if r[2] in ("IndicTrans2", "BhashaVerse")]
ctrl_table(GEN / "tab_fair_aligner.tex", fair, lambda r: r[4], list(ALN.values()), "Aligner (IndicTrans2 + BhashaVerse only)")
ba = [r for r in S7 if r[4] == "BinaryAlign"]
ctrl_table(GEN / "tab_fair_mt.tex", ba, lambda r: r[2], MTS, "MT system (BinaryAlign only)")
ctrl_table(GEN / "tab_fair_mti.tex", ba, lambda r: r[3], MTIS, "MTI model (BinaryAlign only)")
mac("BnStrictApproved", sum(1 for r in S7 if ok(r) and r[11] == "Yes")); mac("BnStrictPct", f"{100*sum(1 for r in S7 if ok(r) and r[11]=='Yes')/len(S7):.1f}")
CODES = ["R:NOT_MEDICAL", "R:WRONG_TAG", "R:BAD_BOUNDARY", "R:PARTIAL", "R:EXTRA", "R:WRONG"]
STAGE = {"R:NOT_MEDICAL": "MTI (term is not medical)", "R:WRONG_TAG": "MTI (wrong semantic tag)", "R:BAD_BOUNDARY": "MTI (span boundary)",
         "R:PARTIAL": "Alignment (part of term missing)", "R:EXTRA": "Alignment (extra words)", "R:WRONG": "Alignment/MT (wrong or non-contiguous)"}
cnt = collections.Counter(r[9] for r in R)
with open(GEN / "tab_errors.tex", "w") as f:
    f.write("\\begin{tabular}{llrrr}\\toprule\nVerdict code & Pipeline stage responsible & Count & Share & of which span non-contiguous \\\\\\midrule\n")
    for c in CODES:
        nc = sum(1 for r in R if r[9] == c and r[11] == "No")
        f.write(f"{esc(c)} & {STAGE[c]} & {cnt[c]} & {pct(cnt[c], len(R))} & {nc} \\\\\n")
    f.write("\\bottomrule\\end{tabular}\n")
mti_err = sum(cnt[c] for c in CODES[:3]); al_err = sum(cnt[c] for c in CODES[3:])
mac("BnMtiErr", mti_err); mac("BnAlErr", al_err); mac("BnMtiErrPct", f"{100*mti_err/len(R):.0f}"); mac("BnAlErrPct", f"{100*al_err/len(R):.0f}")
contig_no_rej = sum(1 for r in R if r[11] == "No"); mac("BnNonContigRej", contig_no_rej)
mac("BnContigApproved", sum(1 for r in A if r[11] == "Yes")); mac("BnNoncontigApproved", sum(1 for r in A if r[11] == "No"))
fig, ax = plt.subplots(1, 2, figsize=(7, 2.7)); cols = {"R:NOT_MEDICAL": GREY, "R:WRONG_TAG": "#6C757D", "R:BAD_BOUNDARY": NAVY, "R:PARTIAL": TEAL, "R:EXTRA": "#F4A261", "R:WRONG": ORANGE}
for a, (key, order, title) in zip(ax, ((lambda r: r[4], list(ALN.values()), "by aligner"), (lambda r: r[3], MTIS, "by MTI model"))):
    bottom = [0]*len(order)
    for c in CODES:
        h = [100*sum(1 for r in S7 if key(r) == v and r[9] == c)/max(1, sum(1 for r in S7 if key(r) == v)) for v in order]
        a.bar(order, h, bottom=bottom, color=cols[c], label=c.replace("R:", "")); bottom = [x+y for x, y in zip(bottom, h)]
    a.set_title(f"Rejected share of judged pairs, {title}", fontsize=8); a.tick_params(axis="x", labelrotation=25); a.set_ylabel("% of judged")
ax[0].legend(frameon=False, fontsize=6, ncol=2)
plt.tight_layout(); plt.savefig(FIG / "validation_errors.pdf"); plt.close()
rnd = random.Random(7)
def ctx(sent, term):
    i = sent.lower().find(term.lower())
    if i < 0: return esc(sent[:90]) + "..."
    a, b = max(0, i-45), min(len(sent), i+len(term)+45)
    return ("..." if a else "") + esc(sent[a:i]) + r"\textbf{" + esc(sent[i:i+len(term)]) + "}" + esc(sent[i+len(term):b]) + ("..." if b < len(sent) else "")
with open(GEN / "error_examples.tex", "w") as f:
    for c in CODES:
        rs = [r for r in R if r[9] == c]; rnd.shuffle(rs)
        f.write(f"\\subsection*{{{esc(c)} --- {STAGE[c]}; {cnt[c]} cases}}\n\\begin{{longtable}}{{p{{0.27\\textwidth}}p{{0.17\\textwidth}}p{{0.13\\textwidth}}p{{0.31\\textwidth}}}}\\toprule\n")
        f.write("English term (tag) & Bengali span & MT / MTI / aligner & English context \\\\\\midrule\\endhead\n")
        for r in rs[:4]:
            f.write(f"{esc(r[6])} ({esc(r[5])}) & {bn(r[7])} & {esc(r[2])} / {esc(r[3])} / {esc(r[4])} & {ctx(r[12], r[6])} \\\\\n")
        f.write("\\bottomrule\\end{longtable}\n")
with open(GEN / "approved_examples.tex", "w") as f:
    f.write("\\begin{longtable}{p{0.27\\textwidth}p{0.25\\textwidth}p{0.16\\textwidth}p{0.18\\textwidth}}\\caption{Approved Bengali term pairs (contiguous span), up to two per tag set.}\\label{tab:approved}\\\\\n\\toprule\nTag set & English term & Bengali term & MT / MTI / aligner \\\\\\midrule\\endfirsthead\n\\toprule\nTag set & English term & Bengali term & MT / MTI / aligner \\\\\\midrule\\endhead\n")
    seen = set(); shown = collections.Counter()
    rnd2 = random.Random(3)
    cand = [r for r in A if r[11] == "Yes"]; rnd2.shuffle(cand)
    for r in sorted(cand, key=lambda r: r[5]):
        key = (r[5], r[6].lower())
        if key in seen or shown[r[5]] >= 2 or len(r[6].split()) > 4: continue
        seen.add(key); shown[r[5]] += 1
        f.write(f"{esc(r[5])} & {esc(r[6])} & {bn(r[7])} & {esc(r[2])} / {esc(r[3])} / {esc(r[4])} \\\\\n")
    f.write("\\bottomrule\\end{longtable}\n")
lex = {(r[5], r[6].lower(), r[7]) for r in A if r[11] == "Yes"}
mac("BnLexiconPairs", len(lex)); mac("BnLexiconTags", len({k[0] for k in lex}))
ap_s6 = [r for r in S6 if r[8] == "Yes"]
mac("BnSixUnaligned", f"{sum(r[8]=='No' for r in S6):,}")
with open(GEN / "numbers.tex", "w") as f:
    for k, v in MAC.items(): f.write(f"\\newcommand{{\\{k}}}{{{v}}}\n")
print(json.dumps(MAC, indent=1)); print(al_stat); print(dict(agree))
