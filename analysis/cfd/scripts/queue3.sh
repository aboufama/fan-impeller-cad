#!/bin/bash
# job queue 3 (after queue 2): bare rotor in free air ("open"), same mesh settings as mesh_h077 without the baffle
cd "$(dirname "$0")/.."
while ! grep -q QUEUE2_DONE queue2.log; do sleep 5; done
python3 scripts/make_case.py mesh --h0 0.0768 --out mesh_open_h077 --open
echo "$(date +%T) start mesh_open_h077"; mesh_open_h077/Allmesh
python3 scripts/make_case.py run --mesh mesh_open_h077 --out runs/open_ccw_h077 --rot CCW --end 500 --write 100 --open
echo "$(date +%T) start open_ccw_h077"; runs/open_ccw_h077/Allrun
python3 scripts/make_case.py run --mesh mesh_open_h077 --out runs/open_cw_h077 --rot CW --end 500 --write 100 --open
echo "$(date +%T) start open_cw_h077"; runs/open_cw_h077/Allrun
echo "$(date +%T) QUEUE3_DONE"
