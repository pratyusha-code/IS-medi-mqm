#!/usr/bin/env bash
set -euo pipefail
EXP=/scratch/pratyusha_medi_mqm_10nov/experiment_19
python3 -m venv "$EXP/envs/gpu"
source "$EXP/envs/gpu/bin/activate"
python -m pip install -q --upgrade pip
if [ -f /tmp/pip-unpack-r9mifd4p/torch-2.5.1+cu118-cp312-cp312-linux_x86_64.whl ]; then
  python -m pip install -q /tmp/pip-unpack-r9mifd4p/torch-2.5.1+cu118-cp312-cp312-linux_x86_64.whl
else
  python -m pip install -q torch==2.5.1 --index-url https://download.pytorch.org/whl/cu118
fi
python -m pip install -q transformers==4.46.3 sentencepiece pandas openpyxl accelerate protobuf
python -m pip install -q git+https://github.com/VarunGumma/IndicTransToolkit.git
python -c 'import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))'
