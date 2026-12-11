#!/usr/bin/env python3
"""Build one Excel workbook per target language (bn/ta/te) covering Steps 1-8 + a Tracker.

Inputs (all local):
  data/pairs_4800.jsonl                       (Step 1-2: English + 4 MT outputs)
  results/alignments_{simalign,awesome,binaryalign}_4800.jsonl   (Step 3)
  ../experiment_20_final_200_sample_mt/results/mti/mti_six_models_400_turns.jsonl  (Step 4)
  results/judgments/judgments_{lang}.csv      (optional; id,verdict[A/R],reason  -> Step 7)
Outputs:
  results/MEDI-MQM-EXP21-CONTINUES-{Bengali,Tamil,Telugu}.xlsx
  results/judge_input/claude_judge_input_{lang}.json   (sampled items for Claude judges)
Nothing is translated or invented here: target terms come only from alignment links.
"""
import json, re, csv, random, hashlib, collections, sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

HERE = Path(__file__).resolve().parent.parent
RES, DATA = HERE / "results", HERE / "data"
MTI_PATH = HERE.parent / "experiment_20_final_200_sample_mt/results/mti/mti_six_models_400_turns.jsonl"
LANGS = {"bn": "Bengali", "ta": "Tamil", "te": "Telugu"}
MTS = ["IndicTrans2", "BhashaVerse", "TranslateGemma", "Sarvam"]
MTIS = ["i2b2", "radiology", "anatem", "bc5cdr", "bionlp13cg", "ncbi_disease"]
ALIGNERS = {"simalign": "SimAlign", "awesome": "AWESOME-align", "binaryalign": "BinaryAlign"}
DATASETS = ["Sakhi", "MTS-Dialog"]
PER_CELL_SAMPLE = 8      # unique term pairs per (dataset, MT, MTI, aligner) cell sent to Claude judges
SEED = 42
PUNCT = ".,;:!?\"“”()[]।'’‘"
TICK, TODO = "✅", "⬜"

def jl(p):
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]

def clean(tok):
    return tok.strip(PUNCT)

def rid(*parts):
    return "T" + hashlib.md5("|".join(parts).encode()).hexdigest()[:10]

pairs = jl(DATA / "pairs_4800.jsonl")
mti = {r["text_id"]: r for r in jl(MTI_PATH)}
MT_NORM = {"google/translategemma-4b-it": "TranslateGemma", "sarvamai/sarvam-translate": "Sarvam"}
def norm_pair_id(r):
    return f"{r['text_id'] if 'text_id' in r else r['source_id']}|{r['target_language']}|{MT_NORM.get(r['mt_model'], r['mt_model'])}"
aligns = {}
for k in ALIGNERS:
    p = RES / f"alignments_{k}_4800.jsonl"
    if p.exists():
        aligns[k] = {norm_pair_id(r): r for r in jl(p)}
        missing = [pr["pair_id"] for pr in pairs if pr["pair_id"] not in aligns[k]]
        if missing:
            raise SystemExit(f"{k}: {len(missing)} pairs have no alignment, e.g. {missing[:3]}")
        print("loaded", k, len(aligns[k]), "(all 4800 pairs covered)")
    else:
        print("MISSING", k, "(its columns/ticks stay empty)")

def project(pr, links, ent):
    """English MTI span -> target tokens via alignment links (no extra translation)."""
    sids = [i for i, (a, b) in enumerate(pr["source_token_offsets"]) if a < ent["end_char"] and b > ent["start_char"]]
    l = collections.defaultdict(list)
    for s, t in links:
        l[s].append(t)
    tids = sorted({t for s in sids for t in l.get(s, []) if t < len(pr["target_tokens"])})
    return " ".join(clean(pr["target_tokens"][t]) for t in tids).strip(), tids

# ---- Step 6 rows: one row per (pair, aligner, MTI entity), then deduped per cell with an occurrence count
def build_terms(lang):
    cells = collections.OrderedDict()
    for pr in pairs:
        if pr["target_language"] != lang:
            continue
        ents = mti.get(pr["text_id"], {}).get("entities", [])
        for ak, amap in aligns.items():
            ar = amap[pr["pair_id"]]
            for e in ents:
                tgt, tids = project(pr, ar["alignment_links"], e)
                key = (pr["dataset"], pr["mt_model"], e["mti_model"], ak, e["label"], e["text"].lower(), tgt)
                c = cells.setdefault(key, {"dataset": pr["dataset"], "mt": pr["mt_model"], "mti": e["mti_model"], "aligner": ak,
                                           "tag": e["label"], "en": e["text"], "tgt": tgt, "n": 0, "examples": []})
                c["n"] += 1
                if len(c["examples"]) < 1:
                    c["examples"].append((pr["text_id"], pr["source_text"], pr["target_text"]))
                    c["contig"] = (not tgt) or (tgt in " ".join(clean(t) for t in pr["target_tokens"]))
    rows = list(cells.values())
    for r in rows:
        r["id"] = rid(lang, r["dataset"], r["mt"], r["mti"], r["aligner"], r["tag"], r["en"].lower(), r["tgt"])
        r["aligned"] = bool(r["tgt"])
    return rows

def choose_sample(rows, judged_ids):
    """Keep every item already judged; for cells with none, add PER_CELL_SAMPLE random aligned pairs (cell-seeded)."""
    by = collections.defaultdict(list)
    for r in rows:
        if r["aligned"]:
            by[(r["dataset"], r["mt"], r["mti"], r["aligner"])].append(r)
    chosen = {r["id"] for r in rows if r["id"] in judged_ids}
    for k in sorted(by):
        if any(r["id"] in chosen for r in by[k]):
            continue
        lst = sorted(by[k], key=lambda r: r["id"]); random.Random(f"{SEED}|{k}").shuffle(lst)
        for r in lst[:PER_CELL_SAMPLE]:
            chosen.add(r["id"])
    return chosen

def rejudged_ids(lang):
    ids = set()
    for p in (RES / "judgments" / "rejudge_out").glob(f"{lang}_*.json"):
        ids |= set(json.load(open(p, encoding="utf-8")))
    return ids

def batch2_ids(lang):
    ids = set()
    for p in (RES / "judgments" / "chunks2_out").glob(f"{lang}_*.json"):
        ids |= set(json.load(open(p, encoding="utf-8")))
    return ids

def load_judgments(lang):
    p = RES / "judgments" / f"judgments_{lang}.csv"
    d = {}
    if p.exists():
        for r in csv.DictReader(open(p, encoding="utf-8-sig")):
            d[r["id"]] = (r["verdict"].strip(), r.get("reason", ""))
    return d

HDR_FILL = PatternFill("solid", fgColor="1F3864"); HDR_FONT = Font(bold=True, color="FFFFFF")
def sheet(wb, name, header, rows, widths=None):
    ws = wb.create_sheet(name)
    ws.append(header)
    for c in ws[1]:
        c.fill, c.font, c.alignment = HDR_FILL, HDR_FONT, Alignment(wrap_text=True, vertical="top")
    for r in rows:
        ws.append(r)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for i, h in enumerate(header, 1):
        w = (widths or {}).get(h, min(max(len(str(h)) + 2, 12), 40))
        ws.column_dimensions[get_column_letter(i)].width = w
    return ws

def build(lang):
    L = LANGS[lang]
    wb = Workbook(); wb.remove(wb.active)
    lp = [p for p in pairs if p["target_language"] == lang]
    turns = collections.OrderedDict()
    for p in lp:
        t = turns.setdefault(p["text_id"], {"p": p, "mt": {}})
        t["mt"][p["mt_model"]] = p
    terms = build_terms(lang)
    judg = load_judgments(lang)
    sample = choose_sample(terms, set(judg))
    rej = rejudged_ids(lang)
    b2 = batch2_ids(lang)
    status = {}
    for r in terms:
        if not r["aligned"]:
            s = "No alignment"
        elif r["id"] in sample:
            v = judg.get(r["id"])
            s = "Pending Claude" if not v else ("Approved (Claude)" if v[0].startswith("A") else "Rejected (Claude)")
        else:
            s = "Manual needed"
        status[r["id"]] = s

    # ---- Step 1 / 2
    sheet(wb, "S1_S2_Source_MT",
          ["text_id", "dataset", "role", "English (Step 1)"] + [f"{m} ({L}) (Step 2)" for m in MTS],
          [[tid, t["p"]["dataset"], t["p"]["role"], t["p"]["source_text"]] + [t["mt"].get(m, {}).get("target_text", "") for m in MTS]
           for tid, t in turns.items()],
          {"English (Step 1)": 60, **{f"{m} ({L}) (Step 2)": 60 for m in MTS}})
    # ---- Step 3 (word alignment as (English word, target phrase) tuples, English order)
    wa_rows = []
    for tid, t in turns.items():
        for m in MTS:
            pr = t["mt"].get(m)
            if not pr:
                continue
            row = [tid, pr["dataset"], m]
            for ak in ALIGNERS:
                ar = aligns[ak][pr["pair_id"]] if ak in aligns else None
                if not ar:
                    row.append(""); continue
                l = collections.defaultdict(list)
                for s_, t_ in ar["alignment_links"]:
                    l[s_].append(t_)
                tup = [(clean(w), " ".join(clean(pr["target_tokens"][x]) for x in sorted(l.get(i, [])) if x < len(pr["target_tokens"])))
                       for i, w in enumerate(pr["source_tokens"])]
                row.append(json.dumps([x for x in tup if x[0]], ensure_ascii=False))
            wa_rows.append(row)
    sheet(wb, "S3_WordAlign", ["text_id", "dataset", "MT"] + [f"{v} tuples" for v in ALIGNERS.values()], wa_rows,
          {f"{v} tuples": 70 for v in ALIGNERS.values()})
    # ---- Step 4 MTI
    mrows = []
    for tid, t in turns.items():
        ents = mti.get(tid, {}).get("entities", [])
        row = [tid, t["p"]["dataset"], t["p"]["role"], t["p"]["source_text"]]
        for m in MTIS:
            row.append("; ".join(f"({e['text']}, {e['label']})" for e in ents if e["mti_model"] == m))
        mrows.append(row)
    sheet(wb, "S4_MTI", ["text_id", "dataset", "role", "English"] + MTIS, mrows,
          {"English": 50, **{m: 40 for m in MTIS}})
    # ---- Step 5 tag sets
    tags = collections.defaultdict(collections.Counter)
    for r in mti.values():
        for e in r["entities"]:
            tags[e["mti_model"]][e["label"]] += 1
    sheet(wb, "S5_TagSets", ["MTI model", "tag", "entity count (400 turns)", "tag set size"],
          [[m, tg, c, len(tags[m])] for m in MTIS for tg, c in tags[m].most_common()])
    # ---- Step 6
    s6 = [[r["id"], r["dataset"], r["mt"], r["mti"], ALIGNERS[r["aligner"]], r["tag"], r["en"], r["tgt"],
           "Yes" if r["aligned"] else "No", "Yes" if r["contig"] else "No", r["n"], r["examples"][0][0]] for r in terms]
    sheet(wb, "S6_BilingualTerms", ["id", "dataset", "MT", "MTI model", "aligner", "tag set", "English term", f"{L} term", "aligned?", "target span contiguous in sentence?", "occurrences", "example text_id"],
          s6, {"English term": 30, f"{L} term": 30})
    # ---- Step 7 (sampled for Claude) + judge input
    s7, ji = [], []
    for r in terms:
        if r["id"] in sample:
            v = judg.get(r["id"], ("", ""))
            s7.append([r["id"], r["dataset"], r["mt"], r["mti"], ALIGNERS[r["aligner"]], r["tag"], r["en"], r["tgt"],
                       "✅" if v[0].startswith("A") else ("❌" if v[0].startswith("R") else ""), v[1], ("batch 2 (per-item, sentence-checked)" if r["id"] in b2 else ("re-judge (per-item, sentence-checked)" if r["id"] in rej else "first pass")), "Yes" if r["contig"] else "No", r["examples"][0][1], r["examples"][0][2]])
            ji.append({"id": r["id"], "tag": r["tag"], "english_term": r["en"], "target_term": r["tgt"], "language": L,
                       "english_sentence": r["examples"][0][1], "target_sentence": r["examples"][0][2]})
    sheet(wb, "S7_Validation_Claude", ["id", "dataset", "MT", "MTI model", "aligner", "tag set", "English term", f"{L} term",
                                       "Validation (Claude)", "reason", "judge pass", "target span contiguous?", "English sentence", f"{L} sentence"], s7,
          {"English term": 28, f"{L} term": 28, "English sentence": 50, f"{L} sentence": 50})
    (RES / "judge_input").mkdir(parents=True, exist_ok=True)
    json.dump(ji, open(RES / "judge_input" / f"claude_judge_input_{lang}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # ---- Step 8 lexicon (everything kept; status column; manual-needed flagged)
    s8 = [[r["tag"], r["en"], r["tgt"], r["dataset"], r["mt"], r["mti"], ALIGNERS[r["aligner"]], status[r["id"]],
           "Yes" if status[r["id"]] == "Manual needed" else "", "", r["id"]] for r in terms]
    sheet(wb, "S8_Lexicon", ["Tag set", "English term", f"{L} term", "dataset", "MT", "MTI model", "aligner", "Validation status",
                             "Manual needed", "Manual verdict (✅/❌)", "id"], s8, {"English term": 30, f"{L} term": 30, "Validation status": 20})
    # ---- Tracker
    cnt = collections.Counter(); al = collections.Counter(); smp = collections.Counter(); jd = collections.Counter()
    for r in terms:
        k = (r["dataset"], r["mt"], r["mti"], r["aligner"])
        cnt[k] += 1; al[k] += r["aligned"]
        smp[k] += r["id"] in sample; jd[k] += status[r["id"]].endswith("(Claude)")
    trows = []
    for d in DATASETS:
        for m in MTS:
            for t in MTIS:
                for ak, av in ALIGNERS.items():
                    k = (d, m, t, ak); have = ak in aligns
                    trows.append([d, m, t, av, TICK, TICK, TICK if have else TODO, TICK, TICK, TICK if have else TODO,
                                  cnt[k], al[k], smp[k], f"{jd[k]}/{smp[k]}",
                                  TICK if have and smp[k] and jd[k] == smp[k] else (TODO if have else TODO),
                                  TICK if have else TODO])
    tr = sheet(wb, "Tracker", ["dataset", "MT", "MTI model", "aligner", "1 Source", "2 MT", "3 WordAlign", "4 MTI", "5 TagSet",
                               "6 Bilingual terms", "# term pairs", "# aligned", "# sampled (Claude)", "judged/sampled",
                               "7 Validation (sample judged)", "8 Lexicon"], trows)
    # ---- Overview with counts
    ov = wb.create_sheet("Overview", 0)
    nmanual = sum(1 for v in status.values() if v == "Manual needed")
    info = [["Language", L], ["Datasets", f"{len(DATASETS)} ({', '.join(DATASETS)})"],
            ["Source turns (Question + AI response = 1 turn)", len(turns)], ["MT systems", f"{len(MTS)}: {', '.join(MTS)}"],
            ["MT outputs (turns x MT)", len(lp)], ["MTI models", f"{len(MTIS)}: {', '.join(MTIS)}"],
            ["Aligners", f"{len(ALIGNERS)}: {', '.join(ALIGNERS.values())} (available now: {', '.join(ALIGNERS[a] for a in aligns)})"],
            ["Combos per dataset (MT x MTI x aligner)", len(MTS) * len(MTIS) * len(ALIGNERS)],
            ["Combos total for this language", len(DATASETS) * len(MTS) * len(MTIS) * len(ALIGNERS)],
            ["Step 6 unique term-pair rows", len(terms)], ["  of which aligned", sum(r["aligned"] for r in terms)],
            ["Step 7 sampled for Claude", len(sample)], ["Step 7 judged so far", sum(1 for v in status.values() if v.endswith('(Claude)'))],
            ["Step 8 'Manual needed' rows", nmanual],
            ["Sampling", f"random, seed {SEED}, {PER_CELL_SAMPLE} unique aligned pairs per (dataset, MT, MTI, aligner) cell"],
            ["Note", "Term = projected from English MTI span through alignment links; no extra translation. Rows with no alignment are kept with status 'No alignment'."]]
    for r in info:
        ov.append(r)
    ov.column_dimensions["A"].width = 48; ov.column_dimensions["B"].width = 110
    for c in ov["A"]:
        c.font = Font(bold=True)
    out = RES / f"MEDI-MQM-EXP21-CONTINUES-{L}.xlsx"
    wb.save(out)
    print(L, "->", out.name, "| terms", len(terms), "| sampled", len(sample), "| manual", nmanual)

if __name__ == "__main__":
    for lg in (sys.argv[1:] or LANGS):
        build(lg)
