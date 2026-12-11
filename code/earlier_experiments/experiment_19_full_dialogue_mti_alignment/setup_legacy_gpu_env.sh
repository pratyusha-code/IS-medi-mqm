#!/usr/bin/env bash
set -euo pipefail
EXP=/scratch/pratyusha_medi_mqm_10nov/experiment_19
BASE=/home2/pratyusha.mitra/miniconda3/envs/user_name1/bin/python
"$BASE" -m venv --system-site-packages "$EXP/envs/legacy_gpu"
source "$EXP/envs/legacy_gpu/bin/activate"
python -m pip install -q IndicTransToolkit sentencepiece
python -c 'import torch; from IndicTransToolkit.processor import IndicProcessor; print(torch.__version__,torch.cuda.is_available())'
