#!/usr/bin/env python3
import argparse, collections, json, re

ap = argparse.ArgumentParser()
ap.add_argument('--input', required=True)
ap.add_argument('--output', required=True)
ap.add_argument('--per-stratum', type=int, default=5)
a = ap.parse_args()
rows = [json.loads(x) for x in open(a.input, encoding='utf-8') if x.strip()]
groups = collections.defaultdict(list)
for row in rows:
    key = (row['dataset'], row['target_language'], row['mt_model'])
    length = len(re.findall(r'\S+', row['target_text']))
    groups[key].append((length, row))
selected = []
for key in sorted(groups):
    # Deterministic length-controlled exploration prevents pathological noisy
    # generations from exceeding contextual-encoder limits on the CPU pilot.
    selected.extend(row for _, row in sorted(groups[key], key=lambda x: (x[0], x[1]['pair_id']))[:a.per_stratum])
with open(a.output, 'w', encoding='utf-8') as f:
    for row in selected:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')
print(json.dumps({'pairs': len(selected), 'strata': len(groups), 'per_stratum': a.per_stratum}))
