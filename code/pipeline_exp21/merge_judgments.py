#!/usr/bin/env python3
"""Merge Claude judge chunk outputs into results/judgments/judgments_{lang}.csv (id,verdict,reason); validate coverage + codes."""
import json, csv, pathlib, sys, collections
R = pathlib.Path(__file__).resolve().parent.parent / "results"
OK = {"A", "R:NOT_MEDICAL", "R:WRONG_TAG", "R:BAD_BOUNDARY", "R:PARTIAL", "R:EXTRA", "R:WRONG"}
for lg in ("bn", "ta", "te"):
    items = json.load(open(R / "judge_input" / f"claude_judge_input_{lg}.json", encoding="utf-8"))
    ids = [i["id"] for i in items]; got = {}; bad = []
    for p in sorted((R / "judgments" / "chunks_out").glob(f"{lg}_*.json")):
        for k, v in json.load(open(p, encoding="utf-8")).items():
            if v not in OK: bad.append((p.name, k, v))
            got[k] = v
    for p in sorted((R / "judgments" / "chunks2_out").glob(f"{lg}_*.json")):
        for k, v in json.load(open(p, encoding="utf-8")).items():
            if v not in OK: bad.append((p.name, k, v))
            got[k] = v
    first = dict(got); re_n = 0; same = 0; ar = 0
    for p in sorted((R / "judgments" / "rejudge_out").glob("*.json")):
        if not p.name.startswith(tuple(f"{c}_" for c in ("bn","ta","te") if c == lg)): continue
        for k, v in json.load(open(p, encoding="utf-8")).items():
            if v not in OK: bad.append((p.name, k, v)); continue
            if k in first:
                re_n += 1; same += first[k] == v; ar += first[k].startswith("A") == v.startswith("A")
            got[k] = v
    if re_n: print(lg, "re-judged", re_n, "items; exact-code agreement with first pass", same, f"({same/re_n:.0%}); approve/reject agreement", ar, f"({ar/re_n:.0%})")
    missing = [i for i in ids if i not in got]
    print(lg, "judged", len(got), "/", len(ids), "missing", len(missing), "invalid", len(bad), collections.Counter(got.values()).most_common())
    with open(R / "judgments" / f"judgments_{lg}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["id", "verdict", "reason"])
        for i in ids:
            if i in got and got[i] in OK: w.writerow([i, got[i].split(":")[0], got[i]])
