#!/usr/bin/env bash
set -euo pipefail
EXP=/scratch/pratyusha_medi_mqm_10nov/experiment_19
D="$EXP/external/binaryalign/models/align6/ranges"
MODEL="$EXP/external/binaryalign/models/align6/model.safetensors"
EXPECTED=1110146980
EXPECTED_SHA=b3ff8d18bf2f7b0767e4c4d03b0ca98fa92d7df7b90c79a38446b0bc23870b1a
while :; do
  total=0
  ready=1
  for i in 0 1 2 3 4 5 6 7; do
    [[ -f "$D/part_$i" ]] || ready=0
    size=$(stat -c %s "$D/part_$i" 2>/dev/null || echo 0)
    total=$((total+size))
  done
  [[ "$ready" -eq 1 && "$total" -eq "$EXPECTED" ]] && break
  pgrep -f "curl.*model.safetensors" >/dev/null || { echo "Range downloads stopped at $total bytes" >&2; exit 2; }
  sleep 30
done
tmp="$MODEL.assembling"
cp "$D/part_0" "$tmp"
for i in 1 2 3 4 5 6 7; do dd if="$D/part_$i" of="$tmp" oflag=append conv=notrunc status=none; done
echo "$EXPECTED_SHA  $tmp" | sha256sum -c -
mv "$tmp" "$MODEL"
export PYTHONPATH="$EXP/external/binaryalign:${PYTHONPATH:-}"
"$EXP/envs/gpu/bin/python" "$EXP/scripts/run_binaryalign.py" \
  --input "$EXP/results/alignments_simalign_indictrans2_300.jsonl" \
  --model "$EXP/external/binaryalign/models/align6" \
  --output "$EXP/results/alignments_binaryalign_indictrans2_300.jsonl" \
  --batch-size 8 --threshold 0.5
"$EXP/envs/gpu/bin/python" "$EXP/scripts/project_mti_spans.py" \
  --mti "$EXP/results/mti_stanza_ensemble_100_turns.jsonl" \
  --alignment "$EXP/results/alignments_binaryalign_indictrans2_300.jsonl" \
  --output "$EXP/results/projections_binaryalign_indictrans2.jsonl"
