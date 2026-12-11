#!/usr/bin/env bash
set -euo pipefail
EXP=/scratch/pratyusha_medi_mqm_10nov/experiment_19
MODEL="$EXP/external/binaryalign/models/align6/model.safetensors"
EXPECTED=1110146980
while [[ ! -f "$MODEL" ]] || [[ "$(stat -c %s "$MODEL" 2>/dev/null || echo 0)" -ne "$EXPECTED" ]]; do
  if ! pgrep -f "git-lfs pull.*models/align6" >/dev/null; then
    echo "BinaryAlign checkpoint download stopped before completion" >&2
    exit 2
  fi
  sleep 30
done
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
