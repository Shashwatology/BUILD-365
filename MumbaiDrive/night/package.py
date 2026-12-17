from pathlib import Path
from hashlib import sha256
import os
os.chdir(Path(__file__).resolve().parent)
s="""(
set -eu
umask 077
unset PYTHONPATH PYTHONHOME HF_TOKEN HUGGING_FACE_HUB_TOKEN
export PYTHONNOUSERSITE=1
P=/home/apps/miniconda3/envs/transformers/bin/python
test -x "$P" || { echo "Transformers Python unavailable";exit 1; }
minutes=${MINUTES:-240}
case "$minutes" in ''|*[!0-9]*) exit 1;; esac
[ "$minutes" -ge 15 ] && [ "$minutes" -le 480 ] || { echo 'Use 15 to 480 minutes within your allocation';exit 1; }
busy=$(squeue -h -u "$(id -un)" -n KPnight)
[ -z "$busy" ] || { echo 'KPnight already queued or running';exit 1; }
mkdir -p "$HOME/AI"
D=$(mktemp -d "$HOME/AI/MumbaiNight-XXXXXXXX")
cd "$D"
echo "Output $D"
echo "$minutes" >minutes
"""
for n in ['city.py','generate.py','finish.py']:
    p=Path(n)
    s+=f"cat >{n} <<'PYEND'\n"+p.read_text()+"PYEND\n"+f"echo '{sha256(p.read_bytes()).hexdigest()}  {n}' | sha256sum -c -\n"
s+="""
"$P" -m py_compile *.py
"$P" - <<'PYEND'
import shutil
from generate import locate
import torch,numpy,PIL
if shutil.disk_usage('.').free<3*1024**3:raise SystemExit('Low filesystem space')
found=[locate(k) for k in ('story','art','score','film')]
for k,p in zip(('story','art','score','film'),found): print(k,p or 'missing or incomplete')
if not any(found):raise SystemExit('No compatible model directories found')
PYEND
cat >batch.sh <<'BATCH'
#!/bin/bash
set -eu
umask 077
export BUDGET=$(cat minutes)
export PYTHONNOUSERSITE=1 HF_HOME="$PWD/hf" TORCH_HOME="$PWD/torch" TRITON_CACHE_DIR="$PWD/triton" XDG_CACHE_HOME="$PWD/cache"
export OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
unset HF_TOKEN HUGGING_FACE_HUB_TOKEN PYTHONHOME PYTHONPATH
P=/home/apps/miniconda3/envs/transformers/bin/python
V=/home/apps/miniconda3/envs/vllm/bin/python
nvidia-smi --query-gpu=name,memory.total --format=csv || true
if [ "${MEDIA_SETUP:-1}" = 1 ]; then
  echo "Checking media dependencies"
  if ! "$P" -c 'from diffusers import WanPipeline,Flux2KleinPipeline,AceStepPipeline;import accelerate,soundfile,imageio_ffmpeg' >probe.log 2>&1; then
    if "$P" -m venv --system-site-packages media && timeout 300 media/bin/python -m pip install --only-binary=:all: --no-cache-dir --retries 1 --timeout 12 --no-deps 'diffusers>=0.37,<1' 'accelerate>=1,<2' sentencepiece ftfy imageio imageio-ffmpeg soundfile regex importlib-metadata zipp cffi pycparser wcwidth einops >setup.log 2>&1; then
      media/bin/python -m pip freeze > runtime.txt || true
    else echo "Media setup unavailable, using installed runtimes"; fi
  fi
fi
export BUDGET=$((BUDGET-(SECONDS+59)/60))
status=0
"$P" -u generate.py || status=$?
"$P" -u finish.py || status=1
echo "Runner exit $status" >> REPORT.txt
exit "$status"
BATCH
id=$(sbatch --parsable --partition=Standard --gres=gpu:rtx5000ada:1 --cpus-per-task=6 --mem=64G --time="$minutes" --job-name=KPnight --chdir="$D" --output="$D/slurm-%j.log" batch.sh)
id=${id%%;*}
echo "$id" > jobid
echo "Submitted batch job $id"
echo "Results directory $D"
echo "Check with squeue -j $id"
echo "Stop with scancel $id"
squeue -j "$id" || true
)
"""
Path('../MumbaiNight.txt').write_text(s)
