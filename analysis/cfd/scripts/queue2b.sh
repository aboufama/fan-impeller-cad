#!/bin/bash
# job queue 2b: replaces queue2.sh after its first job (the fine CW run needed more iterations and was moved ahead)
cd "$(dirname "$0")/.."
while pgrep -f "simpleFoam -parallel" > /dev/null; do sleep 3; done
mk() { python3 scripts/make_case.py run "$@"; }
echo "$(date +%T) extend cw_h060 to 1000"; runs/ring_cw_h060/Allrun 1000
echo "$(date +%T) ccw bp 2.5"; mk --mesh mesh_h077 --out runs/ring_ccw_h077_bp2p5 --rot CCW --bp 2.5 --init runs/ring_ccw_h077 --end 250 --write 125; runs/ring_ccw_h077_bp2p5/Allrun
echo "$(date +%T) ccw bp 5";   mk --mesh mesh_h077 --out runs/ring_ccw_h077_bp5 --rot CCW --bp 5 --init runs/ring_ccw_h077_bp2p5 --end 250 --write 125; runs/ring_ccw_h077_bp5/Allrun
echo "$(date +%T) cw bp 2.5";  mk --mesh mesh_h077 --out runs/ring_cw_h077_bp2p5 --rot CW --bp 2.5 --init runs/ring_cw_h077 --end 250 --write 125; runs/ring_cw_h077_bp2p5/Allrun
echo "$(date +%T) cw bp 5";    mk --mesh mesh_h077 --out runs/ring_cw_h077_bp5 --rot CW --bp 5 --init runs/ring_cw_h077_bp2p5 --end 250 --write 125; runs/ring_cw_h077_bp5/Allrun
echo "$(date +%T) ccw bp 10";  mk --mesh mesh_h077 --out runs/ring_ccw_h077_bp10 --rot CCW --bp 10 --init runs/ring_ccw_h077_bp5 --end 250 --write 125; runs/ring_ccw_h077_bp10/Allrun
echo "$(date +%T) QUEUE2_DONE"
