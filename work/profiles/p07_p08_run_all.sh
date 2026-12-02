#!/bin/bash
# Reproduce p07.json / p08.json and overlays (photos 07 and 08). Run from any directory.
cd /home/user/fan-cad/work/profiles || exit 1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python3 p07_p08_crops2.py            # inspection crops (bench strips, held strip)
python3 p07_p08_straight.py          # band straightened along the hand seed curve (p07_p08_lib.SEED)
python3 p07_p08_detect1.py 07 08     # pass 0: whiteness crossings -> p0X_det1.npz
python3 p07_p08_pass1.py 07 08       # pass 1: silhouette / dark-corner-line candidates around anchors
python3 p07_p08_pass2.py 07 08       # pass 2: joint robust fit upper corner + linear thickness
python3 p07_p08_final_trace.py 07 08 # final trace in image coordinates, overlays, straightened check images
python3 p07_p08_shading.py           # shading of the strips in photos 02/05 (orientation evidence)
python3 p07_p08_report.py            # p07.json, p08.json (reads scene02/05 strips_outline_mm.json fresh)
