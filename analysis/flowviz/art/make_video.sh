#!/bin/sh
# frames (1620 px) -> 1080 px H.264 with the caption strip (caption.py) below the picture
cd "$(dirname "$0")"
python3 caption.py
N=${N:-242}      # the stored clip uses the first 242 frames (8 s)
ffmpeg -y -framerate 30 -i work/frames/f%04d.jpg -i work/caption.png -frames:v "$N" \
  -filter_complex "[0:v]scale=1080:1080:flags=lanczos,pad=1080:1212:0:0:white[v];[v][1:v]overlay=0:1080" \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart ../../../deliverables/airflow/fan_vortex.mp4
