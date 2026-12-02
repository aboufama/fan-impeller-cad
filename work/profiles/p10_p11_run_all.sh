#!/bin/sh
# Reproduces p10.json / p11.json and the overlays (about 1 minute, single thread).
cd /home/user/fan-cad/work/profiles || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 p10_p11_crops.py           # reference / strip / bench crops
python3 p10_p11_straight1.py       # straighten along the hand-seeded centre line
python3 p10_p11_prof1.py           # Lab profiles + p{10,11}_straight1_lab.npz
python3 p10_p11_edges1.py          # raw boundaries (DP) in the straightened frame
python3 p10_p11_trace.py           # upper-edge spline, body thickness, centre line
python3 p10_p11_measure_extra.py   # edge blur, visible broad-face width
python3 p10_p11_overlay.py         # p10_overlay.png, p11_overlay.png and 8x tiles
python3 p10_p11_report.py          # p10.json, p11.json (reads scene02/scene05 strips fresh)
