#!/bin/sh
# Reproduces every p03_/p04_ result in this directory (about one minute). Inputs are read-only photos 02..05.
set -e
cd "$(dirname "$0")"
python3 p03_p04_crops.py        # context crops (bench, held strip, reference strips)
python3 p03_p04_refstrips.py    # gridded crops of strip 1 in photos 02/05 (plan-view proportions)
python3 p04_seg0.py             # L / chroma maps
python3 p04_trace1.py           # 04: chroma mask -> initial centre curve -> straightened image
python3 p04_trace2.py           # 04: first edge detection
python3 p04_trace3.py           # 04: re-straighten along the clean upper edge
python3 p04_trace4.py           # 04: final edge detection (upper edge, white band, silhouette)
python3 p04_sharp.py            # 04: edge sharpness along the strip (focus check)
python3 p04_final.py            # 04: robust fits -> p04_trace.npz
python3 p03_trace1.py           # 03: DP ridge on smoothed chroma -> straightened image
python3 p03_trace2.py           # 03: first edge detection
python3 p03_pass2.py            # 03: re-straighten along the upper edge, re-detect
python3 p03_p04_match.py        # ink-speckle landmark match 03 <-> 04 (same strip proof, scale map)
python3 p03_final.py            # 03: robust fits -> p03_trace.npz
python3 p03_p04_report.py       # p03.json, p04.json, p03_overlay.png, p04_overlay.png
