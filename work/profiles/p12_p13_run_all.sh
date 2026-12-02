#!/bin/bash
# Reproduces p12.json / p13.json and the overlays (agent p12_p13). ~20 s on one core.
set -e
cd /home/user/fan-cad/work/profiles
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 p12_p13_crops.py        # reference / bench / strip crops (inspection only)
python3 p12_p13_bench2.py; python3 p12_p13_bench3.py   # pile crops used for the strip identification (inspection only)
python3 p12_p13_straight1.py    # straightened strip images (p1x_straight1.npz)
python3 p12_p13_trace1.py       # top silhouette T, burr silhouette Bs
python3 p12_p13_trace2.py       # crease candidates Cw (luminance plateau end), Cb (yellowness)
python3 p12_p13_report.py       # imports p12_p13_final.py (stage 3) -> traces, normalisation, JSON, overlays
