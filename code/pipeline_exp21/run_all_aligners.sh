#!/usr/bin/env bash
# Run ON gnode026 after setup_env.sh and after data/pairs_4800.jsonl is uploaded.
# Usage: nohup bash scripts/run_all_aligners.sh > logs/run_all.log 2>&1 &
set -uo pipefail
ROOT=${ROOT:-/scratch/pratyusha_mitra/exp21_continues}; cd "$ROOT"
export TMPDIR=$ROOT/tmp HF_HOME=$ROOT/hf OMP_NUM_THREADS=6 TOKENIZERS_PARALLELISM=false
source envs/align/bin/activate
PAIRS=data/pairs_4800.jsonl; R=results
echo "== SimAlign $(date)"
python scripts/run_simalign_pairs.py $PAIRS $R/align_simalign.jsonl && touch logs/simalign.done
echo "== AWESOME-align (official, pretrained mBERT) $(date)"
python scripts/make_awesome_input.py --input $PAIRS --output $R/awesome_in.txt
awesome-align --output_file=$R/awesome_raw.align --model_name_or_path=bert-base-multilingual-cased \
  --data_file=$R/awesome_in.txt --extraction 'softmax' --batch_size 32 \
  && python scripts/awesome_links_to_jsonl.py --input $PAIRS --alignments $R/awesome_raw.align --output $R/align_awesome.jsonl \
  && touch logs/awesome.done
echo "== BinaryAlign $(date)"
export PYTHONPATH=$ROOT/external/binaryalign:${PYTHONPATH:-}
python scripts/run_binaryalign.py --input $PAIRS --model external/binaryalign/models/align6 \
  --output $R/align_binaryalign.jsonl --batch-size 8 --threshold 0.5 && touch logs/binaryalign.done
echo "ALL FINISHED $(date)"; ls -la logs/*.done
