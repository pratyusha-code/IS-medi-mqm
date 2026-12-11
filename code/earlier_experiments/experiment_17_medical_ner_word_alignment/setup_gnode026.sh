#!/usr/bin/env bash
set -euo pipefail
ROOT=/scratch/pratyusha_medi_mqm_02nov/experiment_17
ALIGN_ENV="$ROOT/envs/align"
if [ ! -x "$ALIGN_ENV/bin/python" ]; then
  /usr/bin/python3.10 -m venv "$ALIGN_ENV"
fi
source "$ALIGN_ENV/bin/activate"
python -m pip install --upgrade pip
python -m pip install 'torch==2.2.2' 'transformers==4.38.2' stanza 'spacy<3.8' 'simalign==0.4' 'numpy<2' pandas
python -m pip install 'https://s3-us-west-2.amazonaws.com/ai2-s2-scispacy/releases/v0.5.4/en_ner_bc5cdr_md-0.5.4.tar.gz'
python -m pip install 'git+https://github.com/neulab/awesome-align.git'
python - <<'PY'
import stanza
stanza.download('en', package='mimic', processors={'tokenize':'mimic','ner':'i2b2'}, verbose=False)
print('Stanza i2b2 downloaded')
PY

touch "$ROOT/logs/setup.complete"
echo 'SETUP COMPLETE'
