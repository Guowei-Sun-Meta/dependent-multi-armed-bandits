#!/bin/zsh
# Runs after E1 finishes, so that at most two processes are busy at a time.
cd /Users/qian/Documents/research/dependent-multi-armed-bandits
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
while pgrep -f e1_certs_real.py > /dev/null; do sleep 20; done
date
.venv/bin/python -I OVERNIGHT_2026-11-26/code/e2b_scaling.py 200 200000 > OVERNIGHT_2026-11-26/logs/e2b.log 2>&1
date
.venv/bin/python -I OVERNIGHT_2026-11-26/code/e2_toy.py --config independent --seeds 100 --jobs 2 > OVERNIGHT_2026-11-26/logs/e2_independent.log 2>&1
date
.venv/bin/python -I OVERNIGHT_2026-11-26/code/e2_toy.py --config correlated --seeds 100 --jobs 2 > OVERNIGHT_2026-11-26/logs/e2_correlated.log 2>&1
date
echo QUEUE1-DONE
