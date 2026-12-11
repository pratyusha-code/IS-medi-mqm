"""Builds judge inputs: BinaryAlign + i2b2 only, 4 MT systems. One item per (sentence pair, i2b2 entity).
Bengali: all aligned items. Tamil/Telugu: 25% sample stratified by MT x tag. Judges are blind to MT system, aligner and tag."""
import json, random, collections
import os
H = os.environ.get("MEDIMQM_EXPERIMENTS", "../../04_experiments/")  # original experiments tree (not included in this repo)
jl = lambda p: [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]
mti = {r["text_id"]: r for r in jl(H + "experiment_20_final_200_sample_mt/results/mti/mti_six_models_400_turns.jsonl")}
al = jl(H + "exp21_continues/results/alignments_binaryalign_4800.jsonl")
items, stats = [], collections.Counter()
for r in al:
    lang = r["target_language"]
    links = collections.defaultdict(list)
    for s, t in r["alignment_links"]: links[s].append(t)
    for k, e in enumerate(x for x in mti.get(r["source_id"] if "source_id" in r else r["text_id"], {}).get("entities", []) if x["mti_model"] == "i2b2"):
        sids = [i for i, (a, b) in enumerate(r["source_token_offsets"]) if a < e["end_char"] and b > e["start_char"]]
        tids = sorted({t for s in sids for t in links.get(s, []) if t < len(r["target_tokens"])})
        contiguous = bool(tids) and tids == list(range(tids[0], tids[-1] + 1))
        items.append({"item_id": f'{r["pair_id"]}#{k}', "lang": lang, "dataset": r["dataset"], "mt": r["mt_model"], "tag": e["label"],
                      "en_sentence": r["source_text"], "tgt_sentence": r["target_text"], "en_span": e["text"],
                      "tgt_span": " ".join(r["target_tokens"][i] for i in tids), "aligned": bool(tids), "contiguous": contiguous})
for l in ["bn", "ta", "te"]:
    stats[l] = sum(1 for i in items if i["lang"] == l)
print("all items", dict(stats))
json.dump(items, open("llm_judge/input/all_items.json", "w"), ensure_ascii=False)
rng = random.Random("rubric-judge-v1"); sel = []
for l in ["bn", "ta", "te"]:
    pool = [i for i in items if i["lang"] == l and i["aligned"]]
    if l != "bn":
        by = collections.defaultdict(list)
        for i in pool: by[(i["mt"], i["tag"])].append(i)
        pool = []
        for k in sorted(by):
            v = by[k]; rng.shuffle(v); pool += v[:max(1, round(0.25 * len(v)))]
    rng.shuffle(pool); sel += pool
    print(l, "to judge", len(pool))
# blind judge file: only the four requested inputs + id
n = 0; CH = 80
for l in ["bn", "ta", "te"]:
    pool = [i for i in sel if i["lang"] == l]
    for c in range(0, len(pool), CH):
        n += 1
        json.dump([{"item_id": i["item_id"], "english_sentence": i["en_sentence"], "target_sentence": i["tgt_sentence"],
                    "english_term_span": i["en_span"], "target_term_span": i["tgt_span"]} for i in pool[c:c + CH]],
                  open(f"llm_judge/chunks/{l}_{c // CH:03d}.json", "w"), ensure_ascii=False, indent=0)
print("chunks", n)
