#!/usr/bin/env bash
# Run ON gnode026. Creates /scratch/pratyusha_mitra/exp21_continues and the alignment env.
set -euo pipefail
ROOT=${ROOT:-/scratch/pratyusha_mitra/exp21_continues}
mkdir -p "$ROOT"/{scripts,data,results,logs,envs,hf,tmp,pipcache,external}
export TMPDIR=$ROOT/tmp PIP_CACHE_DIR=$ROOT/pipcache HF_HOME=$ROOT/hf
PYBIN=$(command -v python3.10 || command -v python3)
[ -x "$ROOT/envs/align/bin/python" ] || $PYBIN -m venv "$ROOT/envs/align"
source "$ROOT/envs/align/bin/activate"
python -m pip install --no-cache-dir --upgrade pip
python -m pip install --no-cache-dir 'torch==2.2.2' 'transformers==4.38.2' 'numpy<2' scipy scikit-learn tqdm regex sentencepiece protobuf networkx pandas openpyxl
python -m pip install --no-cache-dir --no-deps 'simalign==0.4'
python -m pip install --no-cache-dir 'git+https://github.com/neulab/awesome-align.git' || python -m pip install --no-cache-dir --no-deps 'git+https://github.com/neulab/awesome-align.git'
# BinaryAlign: reuse exp19 checkout if still on this machine, else set BINARYALIGN_REPO
OLD=/scratch/pratyusha_medi_mqm_10nov/experiment_19/external/binaryalign
if [ -d "$OLD/models/align6" ] && [ ! -d "$ROOT/external/binaryalign" ]; then cp -r "$OLD" "$ROOT/external/binaryalign"; fi
if [ ! -d "$ROOT/external/binaryalign" ] && [ -n "${BINARYALIGN_REPO:-}" ]; then
  git lfs install || true; git clone "$BINARYALIGN_REPO" "$ROOT/external/binaryalign"; fi
[ -d "$ROOT/external/binaryalign/models/align6" ] && echo "BinaryAlign checkpoint: OK" || echo "WARNING: BinaryAlign checkpoint missing (set BINARYALIGN_REPO and rerun)"
python - <<'P'
import torch, simalign, transformers
print("torch", torch.__version__, "cuda", torch.cuda.is_available(), "transformers", transformers.__version__)
P
which awesome-align || echo "WARNING: awesome-align CLI not found"
echo SETUP COMPLETE
