#!/usr/bin/env bash
set -euo pipefail
EXP=/scratch/pratyusha_medi_mqm_final_23nov
count_lines() { [[ -f "$1" ]] && wc -l < "$1" || echo 0; }
while [[ $(count_lines "$EXP/results/translations/bhashaverse_400x3.jsonl") -lt 1200 ]] || \
      [[ $(count_lines "$EXP/results/translations/indictrans2_400x3.jsonl") -lt 1200 ]]; do
  if ! pgrep -f 'run_bhashaverse_final.py|run_indictrans2_gpu.py' >/dev/null; then
    echo 'NMT prerequisite stopped before 1200 records' >&2; exit 2
  fi
  sleep 30
done
while ! "$EXP/envs/llm/bin/python" -c 'import torch,transformers,accelerate' >/dev/null 2>&1; do sleep 30; done
export HF_HOME=/home2/pratyusha.mitra/.cache/huggingface
CUDA_VISIBLE_DEVICES=0,1,2 "$EXP/envs/llm/bin/python" "$EXP/scripts/run_translategemma.py" \
  --input "$EXP/data/frozen_turns_400.csv" \
  --output "$EXP/results/translations/translategemma_400x3.jsonl" \
  --languages bn ta te --dtype fp32 --device-map --max-new-tokens 512
CUDA_VISIBLE_DEVICES=0,1,2 "$EXP/envs/llm/bin/python" "$EXP/scripts/run_sarvam_translate.py" \
  --input "$EXP/data/frozen_turns_400.jsonl" \
  --output "$EXP/results/translations/sarvam_translate_400x3.jsonl" \
  --languages bn ta te --max-new-tokens 512
