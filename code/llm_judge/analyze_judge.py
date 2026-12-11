"""Merge two rubric judges, z-scale per (judge, factor, language), build tables + graphs.
Usage: python3 analyze_judge.py [--figdir DIR]   (works on whatever chunks are finished; prints coverage)"""
import json, glob, os, sys, collections, random, math, csv
import statistics as st
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "..", "..", "data", "llm_judge_raw")   # judge inputs and outputs
FIG = sys.argv[sys.argv.index("--figdir") + 1] if "--figdir" in sys.argv else os.path.join(HERE, "..", "..", "data", "llm_judge_results")
os.makedirs(FIG, exist_ok=True)
MT_ORDER = ["IndicTrans2", "BhashaVerse", "TranslateGemma", "Sarvam"]
FACT = [("f1", "Term accuracy"), ("f2", "Span quality"), ("f3", "Terminology & fluency")]
LANG = {"bn": "Bengali", "ta": "Tamil", "te": "Telugu"}
COL = {"IndicTrans2": "#1f4e79", "BhashaVerse": "#2e86ab", "TranslateGemma": "#e08e0b", "Sarvam": "#a23b72"}

meta = {i["item_id"]: i for i in json.load(open(os.path.join(RAW, "input/all_items.json")))}
rows, cover = [], collections.Counter()
for path in sorted(glob.glob(os.path.join(RAW, "chunks/*.json"))):
    name = os.path.basename(path)
    po, ps = os.path.join(RAW, "out_opus", name), os.path.join(RAW, "out_sonnet", name)
    if not (os.path.exists(po) and os.path.exists(ps)):
        continue
    inp = json.load(open(path)); o = {x["item_id"]: x for x in json.load(open(po))}; s = {x["item_id"]: x for x in json.load(open(ps))}
    for it in inp:
        i = it["item_id"]
        if i not in o or i not in s:
            raise SystemExit(f"{name}: missing {i}")
        m = meta[i]
        r = {"item_id": i, "lang": m["lang"], "dataset": m["dataset"], "mt": m["mt"], "tag": m["tag"], "contiguous": m["contiguous"],
             "en_span": m["en_span"], "tgt_span": m["tgt_span"], "en_sentence": m["en_sentence"], "tgt_sentence": m["tgt_sentence"]}
        for j, d in (("opus", o[i]), ("sonnet", s[i])):
            for f, _ in FACT:
                v = d[f]
                if not isinstance(v, int) or not 1 <= v <= 100:
                    raise SystemExit(f"{name} {j} {i}: bad {f}={v}")
                r[f"{j}_{f}"] = v
            r[f"{j}_src"] = d["error_source"]; r[f"{j}_type"] = d["error_type"]; r[f"{j}_enok"] = bool(d["en_span_ok"])
        rows.append(r); cover[m["lang"]] += 1
print("judged items by language:", dict(cover), "total", len(rows))
if not rows:
    raise SystemExit("nothing judged yet")

# ---- z-scaling: per judge, per factor, per language (so a generous judge or a different language does not shift results)
for lang in set(r["lang"] for r in rows):
    sub = [r for r in rows if r["lang"] == lang]
    for j in ("opus", "sonnet"):
        for f, _ in FACT:
            vals = [r[f"{j}_{f}"] for r in sub]; mu, sd = st.mean(vals), st.pstdev(vals) or 1.0
            for r in sub: r[f"{j}_z{f}"] = (r[f"{j}_{f}"] - mu) / sd
for r in rows:
    for f, _ in FACT:
        r[f"raw_{f}"] = (r[f"opus_{f}"] + r[f"sonnet_{f}"]) / 2
        r[f"z_{f}"] = (r[f"opus_z{f}"] + r[f"sonnet_z{f}"]) / 2
    r["z_comp"] = sum(r[f"z_{f}"] for f, _ in FACT) / 3
    r["raw_comp"] = sum(r[f"raw_{f}"] for f, _ in FACT) / 3
    # consensus error source: agree -> that label, else 'DISAGREE'
    r["src"] = r["opus_src"] if r["opus_src"] == r["sonnet_src"] else "DISAGREE"
    r["enok"] = r["opus_enok"] and r["sonnet_enok"]

with open(os.path.join(FIG, "judged_merged.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def mean_ci(vals, n=1000, seed=7):
    rng = random.Random(seed); vals = list(vals)
    if len(vals) < 2: return (vals[0] if vals else float("nan"),) * 3
    bs = sorted(st.mean(rng.choices(vals, k=len(vals))) for _ in range(n))
    return st.mean(vals), bs[int(0.025 * n)], bs[int(0.975 * n)]
def sel(lang, **kw): return [r for r in rows if r["lang"] == lang and all(r[k] == v for k, v in kw.items())]
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "font.family": "serif"})
S = {}   # numbers for the report

# ---- Fig 1/2: MT x factor, raw and z (language panel: Bengali main; all three in one figure)
for kind, ylab, key in (("raw", "Mean rubric score (1-100, 2 judges)", "raw_"), ("z", "Mean z-score (per judge, factor, language)", "z_")):
    langs = [l for l in ("bn", "ta", "te") if cover[l]]
    fig, axes = plt.subplots(1, len(langs), figsize=(7.6, 4.2), sharey=True, squeeze=False)
    for ax, l in zip(axes[0], langs):
        w = 0.2
        for k, mt in enumerate(MT_ORDER):
            ms, lo, hi = zip(*[mean_ci([r[key + f] for r in sel(l, mt=mt)]) for f, _ in FACT])
            x = np.arange(3) + (k - 1.5) * w
            ax.bar(x, ms, w, color=COL[mt], label=mt, yerr=[np.array(ms) - np.array(lo), np.array(hi) - np.array(ms)], capsize=2, error_kw={"lw": 0.8})
            S[f"{kind}_{l}_{mt}"] = {f: round(m, 2) for (f, _), m in zip(FACT, ms)}
        ax.set_xticks(range(3)); ax.set_xticklabels([n for _, n in FACT], fontsize=8, rotation=15)
        ax.set_title(f"{LANG[l]} (n={cover[l]})"); ax.axhline(0, color="k", lw=0.5) if kind == "z" else None
        if kind == "raw": ax.set_ylim(50, 100)
    axes[0][0].set_ylabel(ylab); h, lb = axes[0][0].get_legend_handles_labels(); fig.legend(h, lb, fontsize=8, frameon=False, loc="upper center", ncol=4)
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(os.path.join(FIG, f"fig_mt_factors_{kind}.pdf")); plt.close(fig)

# ---- Fig 3: heatmap tag x MT, composite z (Bengali) + error-rate attributable to MT
def heat(lang, valfn, title, fname, fmt="{:.2f}", cmap="RdYlGn", vmin=None, vmax=None):
    tags = sorted({r["tag"] for r in rows if r["lang"] == lang}); M = np.full((len(tags), 4), np.nan); N = np.zeros((len(tags), 4), int)
    for a, t in enumerate(tags):
        for b, mt in enumerate(MT_ORDER):
            sub = sel(lang, tag=t, mt=mt); N[a, b] = len(sub)
            if sub: M[a, b] = valfn(sub)
    fig, ax = plt.subplots(figsize=(5.2, 2.2 + 0.2 * len(tags)))
    im = ax.imshow(M, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    ax.set_xticks(range(4)); ax.set_xticklabels(MT_ORDER, fontsize=8); ax.set_yticks(range(len(tags))); ax.set_yticklabels(tags)
    for a in range(len(tags)):
        for b in range(4):
            if not np.isnan(M[a, b]):
                lo_, hi_ = np.nanmin(M), np.nanmax(M); dark = (cmap == "Reds" and M[a, b] > lo_ + 0.6 * (hi_ - lo_))
                ax.text(b, a, fmt.format(M[a, b]) + f"\n(n={N[a, b]})", ha="center", va="center", fontsize=7, color="white" if dark else "black")
    ax.set_title(title, fontsize=9); fig.colorbar(im, ax=ax, fraction=0.04); fig.tight_layout()
    fig.savefig(os.path.join(FIG, fname)); plt.close(fig)
    return {t: {mt: (None if np.isnan(M[a, b]) else round(float(M[a, b]), 3)) for b, mt in enumerate(MT_ORDER)} for a, t in enumerate(tags)}, dict(zip(tags, N.tolist()))
for l in [x for x in ("bn", "ta", "te") if cover[x]]:
    S[f"heat_z_{l}"], S[f"heat_n_{l}"] = heat(l, lambda s: st.mean(r["z_comp"] for r in s), f"{LANG[l]}: mean composite z by MTI tag and MT system", f"fig_heat_z_{l}.pdf")
    # MT-stage error rate among valid English spans (alignment and MTI errors excluded)
    S[f"heat_mterr_{l}"], _ = heat(l, lambda s: 100 * sum(r["src"] == "MT" for r in s if r["enok"]) / max(1, sum(1 for r in s if r["enok"])),
                                   f"{LANG[l]}: % MT-stage errors (valid English spans only)", f"fig_heat_mterr_{l}.pdf", fmt="{:.0f}%", cmap="Reds", vmin=0)

# ---- Error analysis by pipeline stage (Bengali main; others reported in tables)
def src_counts(sub): return collections.Counter(r["src"] for r in sub)
stage = {}
for l in [x for x in ("bn", "ta", "te") if cover[x]]:
    stage[l] = {mt: dict(src_counts(sel(l, mt=mt))) for mt in MT_ORDER}
S["stage_by_mt"] = stage
fig, ax = plt.subplots(figsize=(5.4, 3.2)); labs = ["NONE", "MT", "ALIGN", "MTI", "DISAGREE"]; cc = ["#7fb77e", "#d1495b", "#edae49", "#00798c", "#aaaaaa"]
bottom = np.zeros(4); l = "bn"
for lab, c in zip(labs, cc):
    v = np.array([100 * src_counts(sel(l, mt=mt)).get(lab, 0) / max(1, len(sel(l, mt=mt))) for mt in MT_ORDER])
    ax.bar(MT_ORDER, v, bottom=bottom, color=c, label=lab); bottom += v
ax.set_ylabel("% of judged Bengali items"); ax.legend(fontsize=7, frameon=False, ncol=5, loc="upper center", bbox_to_anchor=(0.5, 1.12))
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_error_source_by_mt.pdf")); plt.close(fig)

# MTI step: English span validity by tag and dataset
mti_tab = {}
for l in [x for x in ("bn", "ta", "te") if cover[x]]:
    for key in ("tag", "dataset"):
        for v in sorted({r[key] for r in rows if r["lang"] == l}):
            sub = [r for r in sel(l, **{key: v}) if r["mt"] == "IndicTrans2"]  # English span is identical across MT systems: count each span once
            mti_tab[f"{l}|{key}|{v}"] = {"n": len(sub), "valid_pct": round(100 * sum(r["enok"] for r in sub) / max(1, len(sub)), 1)}
S["mti_validity"] = mti_tab
fig, ax = plt.subplots(figsize=(4.8, 2.8)); l = "bn"
for k, key in enumerate(("tag",)):
    tg = sorted({r["tag"] for r in rows if r["lang"] == l})
    v = [mti_tab[f"{l}|tag|{t}"]["valid_pct"] for t in tg]; n = [mti_tab[f"{l}|tag|{t}"]["n"] for t in tg]
    ax.bar(tg, v, color="#00798c")
    for x, (a, b) in enumerate(zip(v, n)): ax.text(x, a + 1, f"{a:.0f}%\n(n={b})", ha="center", fontsize=7)
ax.set_ylim(0, 115); ax.set_ylabel("% English spans judged valid"); ax.set_title("MTI step (i2b2): English-span validity by tag", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_mti_validity.pdf")); plt.close(fig)

# Alignment step: ALIGN-labelled rate by MT, and contiguity of the span vs mean span-quality
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3)); l = "bn"
al = [100 * sum(r["src"] == "ALIGN" for r in sel(l, mt=mt)) / max(1, len(sel(l, mt=mt))) for mt in MT_ORDER]
axs[0].bar(MT_ORDER, al, color=[COL[m] for m in MT_ORDER]); axs[0].set_ylabel("% items with alignment-stage error"); axs[0].tick_params(axis="x", labelsize=7, rotation=15)
cont = [mean_ci([r["raw_f2"] for r in sel(l) if r["contiguous"] == c]) for c in (True, False)]
axs[1].bar(["contiguous", "non-contiguous"], [c[0] for c in cont], color=["#7fb77e", "#d1495b"], yerr=[[c[0] - c[1] for c in cont], [c[2] - c[0] for c in cont]], capsize=3)
axs[1].set_ylabel("mean span-quality score"); axs[1].set_ylim(0, 100)
for x, c in enumerate((True, False)): axs[1].text(x, 5, f"n={len(sel(l, contiguous=c))}", ha="center", fontsize=8, color="w")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_alignment_errors.pdf")); plt.close(fig)
S["align_contig"] = {"contig_mean_f2": round(cont[0][0], 1), "noncontig_mean_f2": round(cont[1][0], 1)}

# MT step: error types by MT (Bengali; only MT-labelled)
types = collections.Counter(r["opus_type"] for r in sel("bn") if r["src"] == "MT")
top = [t for t, _ in types.most_common(6)]
fig, ax = plt.subplots(figsize=(5.4, 3)); bottom = np.zeros(4)
for t, c in zip(top, plt.cm.tab10.colors):
    v = np.array([sum(1 for r in sel("bn", mt=mt) if r["src"] == "MT" and r["opus_type"] == t) for mt in MT_ORDER]); ax.bar(MT_ORDER, v, bottom=bottom, label=t, color=c); bottom += v
ax.set_ylabel("# MT-stage errors (Bengali)"); ax.legend(fontsize=7, frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0)); fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_mt_error_types.pdf")); plt.close(fig)
S["mt_error_types"] = dict(types)

# ---- Dataset effect
fig, ax = plt.subplots(figsize=(5, 3)); w = 0.35
for k, ds in enumerate(("Sakhi", "MTS-Dialog")):
    ms = [mean_ci([r["z_comp"] for r in sel("bn", mt=mt, dataset=ds)])[0] for mt in MT_ORDER]
    ax.bar(np.arange(4) + (k - 0.5) * w, ms, w, label=ds)
ax.set_xticks(range(4)); ax.set_xticklabels(MT_ORDER, fontsize=8); ax.axhline(0, color="k", lw=0.5); ax.set_ylabel("mean composite z (Bengali)"); ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_dataset_effect.pdf")); plt.close(fig)
S["dataset_z"] = {f"{ds}|{mt}": round(mean_ci([r["z_comp"] for r in sel("bn", mt=mt, dataset=ds)])[0], 3) for ds in ("Sakhi", "MTS-Dialog") for mt in MT_ORDER}

# ---- Judge agreement
def corr(x, y):
    mx, my = st.mean(x), st.mean(y); return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (len(x) * st.pstdev(x) * st.pstdev(y))
agree = {}
for f, n in FACT:
    o = [r[f"opus_{f}"] for r in rows]; s = [r[f"sonnet_{f}"] for r in rows]
    agree[f] = {"pearson": round(corr(o, s), 3), "opus_mean": round(st.mean(o), 1), "sonnet_mean": round(st.mean(s), 1),
                "opus_sd": round(st.pstdev(o), 1), "sonnet_sd": round(st.pstdev(s), 1), "mean_abs_diff": round(st.mean(abs(a - b) for a, b in zip(o, s)), 1)}
labs = ["NONE", "MT", "ALIGN", "MTI"]; po = sum(r["opus_src"] == r["sonnet_src"] for r in rows) / len(rows)
pe = sum((sum(r["opus_src"] == l for r in rows) / len(rows)) * (sum(r["sonnet_src"] == l for r in rows) / len(rows)) for l in labs)
agree["error_source"] = {"raw_agreement": round(po, 3), "cohen_kappa": round((po - pe) / (1 - pe), 3)}
S["agreement"] = agree
fig, axs = plt.subplots(1, 3, figsize=(8, 2.7))
for ax, (f, n) in zip(axs, FACT):
    ax.scatter([r[f"opus_{f}"] for r in rows], [r[f"sonnet_{f}"] for r in rows], s=4, alpha=0.3, color="#1f4e79"); ax.plot([0, 100], [0, 100], "k--", lw=0.6)
    ax.set_title(f"{n} (r={agree[f]['pearson']})", fontsize=8); ax.set_xlabel("Opus"); ax.set_ylabel("Sonnet") if f == "f1" else None
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_judge_agreement.pdf")); plt.close(fig)

# ---- MT ranking significance: paired bootstrap on composite z (Bengali), same sentence+entity across MT systems
by = collections.defaultdict(dict)
for r in sel("bn"): by[r["item_id"].split("|")[0] + "|" + r["item_id"].split("#")[1] + "|" + r["en_span"]][r["mt"]] = r["z_comp"]
sig = {}
rng = random.Random(3)
for i, a in enumerate(MT_ORDER):
    for b in MT_ORDER[i + 1:]:
        d = [v[a] - v[b] for v in by.values() if a in v and b in v]
        if len(d) > 20:
            bs = sorted(st.mean(rng.choices(d, k=len(d))) for _ in range(1000)); sig[f"{a} - {b}"] = {"n": len(d), "diff": round(st.mean(d), 3), "lo": round(bs[25], 3), "hi": round(bs[975], 3)}
S["paired_diff"] = sig
json.dump(S, open(os.path.join(FIG, "summary_numbers.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: S[k] for k in ("agreement", "paired_diff", "align_contig")}, indent=1)); print("raw bn:", {m: S.get(f"raw_bn_{m}") for m in MT_ORDER})
