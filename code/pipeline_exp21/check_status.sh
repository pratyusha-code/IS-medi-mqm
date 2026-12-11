#!/usr/bin/env bash
ROOT=${ROOT:-/scratch/pratyusha_mitra/exp21_continues}; cd $ROOT
ls logs/*.done 2>/dev/null; tail -3 logs/run_all.log; wc -l results/align_*.jsonl 2>/dev/null; nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv 2>/dev/null
