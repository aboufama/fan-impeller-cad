#!/bin/bash
# job queue 4: the jobs of queue2b / queue3 that were still open when the machine restarted (plus a longer
# run of the 5 Pa point, which had not settled after 250 iterations).  Safe to start again: finished steps are skipped.
# Every solver job takes the lock .cpu.lock, so that jobs started by different people run one after the other.
cd "$(dirname "$0")/.."
export WM_PROJECT_DIR=/usr/share/openfoam
LOCK="$PWD/.cpu.lock"
[ -f scripts/libsha1shim.so ] || gcc -shared -fPIC -O2 -o scripts/libsha1shim.so scripts/sha1shim.c
mk() { python3 scripts/make_case.py "$@"; }
job() {            # job <run name> <make_case.py run arguments>: create the case and run it, unless it has finished
    n=$1; shift
    if [ -e runs/$n/.done ]; then echo "$(date +%T) skip $n"; return; fi
    rm -rf runs/$n
    echo "$(date +%T) start $n"
    mk run --out runs/$n "$@" && flock "$LOCK" runs/$n/Allrun && touch runs/$n/.done
}
job ring_cw_h077_bp2p5 --mesh mesh_h077 --rot CW  --bp 2.5 --init runs/ring_cw_h077       --end 250 --write 125
job ring_cw_h077_bp5   --mesh mesh_h077 --rot CW  --bp 5   --init runs/ring_cw_h077_bp2p5 --end 250 --write 125
if [ ! -e runs/ring_ccw_h077_bp5/.extended ]; then
    echo "$(date +%T) extend ring_ccw_h077_bp5 to 500"
    flock "$LOCK" runs/ring_ccw_h077_bp5/Allrun 500 && touch runs/ring_ccw_h077_bp5/.extended
fi
job ring_ccw_h077_bp10 --mesh mesh_h077 --rot CCW --bp 10  --init runs/ring_ccw_h077_bp5   --end 250 --write 125
if ! grep -q MESH_DONE mesh_open_h077/log.checkMesh 2>/dev/null; then
    echo "$(date +%T) start mesh_open_h077"
    mk mesh --h0 0.0768 --out mesh_open_h077 --open && flock "$LOCK" mesh_open_h077/Allmesh
fi
job open_ccw_h077 --mesh mesh_open_h077 --rot CCW --end 500 --write 100 --open
job open_cw_h077  --mesh mesh_open_h077 --rot CW  --end 500 --write 100 --open
echo "$(date +%T) QUEUE4_DONE"
