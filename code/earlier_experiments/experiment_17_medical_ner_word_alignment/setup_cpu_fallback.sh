#!/usr/bin/env bash
set -euo pipefail
ROOT=/scratch/pratyusha_medi_mqm_02nov/experiment_17
ENV="$ROOT/envs/cpu_fast"
export TMPDIR="$ROOT/tmp"
export PIP_NO_CACHE_DIR=1
export HF_HOME="$ROOT/model_cache/huggingface"
export STANZA_RESOURCES_DIR="$ROOT/model_cache/stanza"
mkdir -p "$TMPDIR" "$HF_HOME" "$STANZA_RESOURCES_DIR"
if [ ! -x "$ENV/bin/python" ]; then
  /usr/bin/python3.10 -m venv "$ENV"
fi
"$ENV/bin/python" -m pip install --upgrade pip
"$ENV/bin/python" -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.2.2+cpu'
"$ENV/bin/python" -m pip install 'transformers==4.38.2' stanza 'spacy<3.8' 'simalign==0.4' 'numpy<2' pandas
"$ENV/bin/python" -m pip install 'https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_ner_bc5cdr_md-0.5.4.tar.gz'
"$ENV/bin/python" -m pip install 'git+https://github.com/neulab/awesome-align.git'
"$ENV/bin/python" - <<'PY'
import stanza
stanza.download('en', package='mimic', processors={'tokenize':'mimic','ner':'i2b2'}, verbose=False)
print('Stanza i2b2 downloaded')
PY
touch "$ROOT/logs/setup_cpu.complete"
echo 'CPU SETUP COMPLETE'
