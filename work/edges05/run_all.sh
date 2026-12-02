#!/bin/sh
# full reproducible pipeline for work/edges05 (loads scene05 data fresh)
cd /home/user/fan-cad/work/edges05 || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 edges1.py 2>/dev/null && python3 ridges1.py && python3 cands.py && python3 rim1.py > rim1.log && python3 build.py > build.log && python3 final.py > final.log && python3 fillet.py > fillet.log && python3 scar_wedge.py > scar_wedge.log && python3 finalize.py && python3 ov_final.py
