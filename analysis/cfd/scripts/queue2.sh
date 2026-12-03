#!/bin/bash
# job queue 2 (after queue 1): longer CW run, fan-curve points with back pressure on the h0 = 76.8 mm mesh, open rotor
cd "$(dirname "$0")/.."
while ! grep -q QUEUE1_DONE queue1.log; do sleep 5; done
mk() { python3 scripts/make_case.py run "$@"; }
echo "$(date +%T) extend cw_h077 to 800"; runs/ring_cw_h077/Allrun 800
echo "$(date +%T) ccw bp 2.5"; mk --mesh mesh_h077 --out runs/ring_ccw_h077_bp2p5 --rot CCW --bp 2.5 --init runs/ring_ccw_h077 --end 250 --write 125; runs/ring_ccw_h077_bp2p5/Allrun
echo "$(date +%T) ccw bp 5";   mk --mesh mesh_h077 --out runs/ring_ccw_h077_bp5 --rot CCW --bp 5 --init runs/ring_ccw_h077_bp2p5 --end 250 --write 125; runs/ring_ccw_h077_bp5/Allrun
echo "$(date +%T) cw bp 2.5";  mk --mesh mesh_h077 --out runs/ring_cw_h077_bp2p5 --rot CW --bp 2.5 --init runs/ring_cw_h077 --end 250 --write 125; runs/ring_cw_h077_bp2p5/Allrun
echo "$(date +%T) cw bp 5";    mk --mesh mesh_h077 --out runs/ring_cw_h077_bp5 --rot CW --bp 5 --init runs/ring_cw_h077_bp2p5 --end 250 --write 125; runs/ring_cw_h077_bp5/Allrun
echo "$(date +%T) ccw bp 10";  mk --mesh mesh_h077 --out runs/ring_ccw_h077_bp10 --rot CCW --bp 10 --init runs/ring_ccw_h077_bp5 --end 250 --write 125; runs/ring_ccw_h077_bp10/Allrun
echo "$(date +%T) QUEUE2_DONE"
