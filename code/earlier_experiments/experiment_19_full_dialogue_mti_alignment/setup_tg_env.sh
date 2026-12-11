#!/usr/bin/env bash
set -euo pipefail
EXP=/scratch/pratyusha_medi_mqm_10nov/experiment_19
python3 -m venv "$EXP/envs/tg"
source "$EXP/envs/tg/bin/activate"
pip install -q --upgrade pip
pip install -q torch==2.6.0 --index-url https://download.pytorch.org/whl/cu118
pip install -q transformers==4.57.3 accelerate sentencepiece pandas pillow protobuf
python -c 'import torch,transformers; print(torch.__version__,transformers.__version__,torch.cuda.is_available())'
