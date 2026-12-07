#!/bin/sh
# frames (1620 px) -> 1080 px H.264 loop, plus a 720 px version that plays easily on a phone
cd "$(dirname "$0")"
ffmpeg -y -framerate 30 -i work/frames/f%04d.jpg -vf "scale=1080:1080:flags=lanczos" -c:v libx264 -preset slow -crf 17 \
  -pix_fmt yuv420p -movflags +faststart ../../../deliverables/airflow/fan_vortex.mp4
ffmpeg -y -framerate 30 -i work/frames/f%04d.jpg -vf "scale=720:720:flags=lanczos" -c:v libx264 -preset slow -crf 21 \
  -pix_fmt yuv420p -movflags +faststart ../../../deliverables/airflow/fan_vortex_720.mp4
