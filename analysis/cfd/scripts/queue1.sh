#!/bin/bash
# job queue 1: runs strictly one after the other (4 cores each)
cd "$(dirname "$0")/.."
while pgrep -f "simpleFoam -parallel" > /dev/null; do sleep 3; done
echo "$(date +%T) start cw_h077"; runs/ring_cw_h077/Allrun
echo "$(date +%T) start ccw_h102"; runs/ring_ccw_h102/Allrun
echo "$(date +%T) start cw_h102"; runs/ring_cw_h102/Allrun
echo "$(date +%T) start mesh_h060"; mesh_h060/Allmesh
python3 scripts/make_case.py run --mesh mesh_h060 --out runs/ring_ccw_h060 --rot CCW --end 500 --write 100
python3 scripts/make_case.py run --mesh mesh_h060 --out runs/ring_cw_h060 --rot CW --end 500 --write 100
echo "$(date +%T) start ccw_h060"; runs/ring_ccw_h060/Allrun
echo "$(date +%T) start cw_h060"; runs/ring_cw_h060/Allrun
echo "$(date +%T) QUEUE1_DONE"
