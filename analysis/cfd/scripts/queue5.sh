#!/bin/bash
# job queue 5: sensitivity study (housing variants, closure) and the momentum-diagnosis post-processing of the
# baseline runs.  Safe to start again: finished steps are skipped.  Every multi-core job takes the lock .cpu.lock
# for itself, so it queues behind / between the jobs of the other queues.  Ordered by value; the tail may be cut.
cd "$(dirname "$0")/.."
export WM_PROJECT_DIR=/usr/share/openfoam
LOCK="$PWD/.cpu.lock"
SHIM="$PWD/scripts/libsha1shim.so"
[ -f scripts/libsha1shim.so ] || gcc -shared -fPIC -O2 -o scripts/libsha1shim.so scripts/sha1shim.c
mk() { python3 scripts/make_case.py "$@"; }
stop() { [ -e STOP5 ] && { echo "$(date +%T) STOP5 found: queue stops"; exit 0; }; }
H0() { case $1 in h102) echo 0.1024;; h077) echo 0.0768;; h060) echo 0.060;; esac; }
mesh() {           # mesh <variant> <h102|h077|h060>: mesh_<variant>_<size>
    stop; v=$1; d=mesh_${v}_$2
    if grep -q MESH_DONE $d/log.checkMesh 2>/dev/null; then echo "$(date +%T) skip $d"; return; fi
    echo "$(date +%T) start $d"
    [ -f geometry/baffleRing_$v.stl ] || python3 scripts/make_geometry.py --variant $v
    mk mesh --h0 $(H0 $2) --out $d --variant $v && flock "$LOCK" $d/Allmesh
}
job() {            # job <run name> <make_case.py run arguments>: create the case and run it, unless it has finished
    stop; n=$1; shift
    if [ -e runs/$n/.done ]; then echo "$(date +%T) skip $n"; return; fi
    rm -rf runs/$n
    echo "$(date +%T) start $n"
    mk run --out runs/$n --diag --novtk "$@" && flock "$LOCK" runs/$n/Allrun && touch runs/$n/.done
    echo "$(date +%T) end $n"
}
diag1() {          # forces on ring / wall and jet planes of the last time step of an existing run (postProcess)
    n=$1; shift
    [ -e runs/$n/.diag_done ] && return
    [ -e runs/$n/log.simpleFoam ] && grep -q RUN_DONE runs/$n/log.simpleFoam || { echo "$(date +%T) diag: $n not finished"; return; }
    mk diag --out runs/$n "$@"
    ( cd runs/$n && LD_PRELOAD="$SHIM" mpirun --allow-run-as-root --oversubscribe -x LD_PRELOAD -np 4 \
          simpleFoam -parallel -postProcess -dict system/diagDict -latestTime > log.diag 2>&1 ) && touch runs/$n/.diag_done
    echo "$(date +%T) diag $n: $(tail -1 runs/$n/log.diag)"
}
export -f diag1 mk; export LOCK SHIM
diag() {           # diag "<run> [options]" ...: one lock for a handful of 30 s post-processing jobs
    stop; todo=0
    for a in "$@"; do set -- "$@"; n=${a%% *}; [ -e runs/$n/.diag_done ] || todo=1; done
    [ $todo = 1 ] || return 0                      # nothing to do: do not queue for the lock
    flock "$LOCK" bash -c 'for a in "$@"; do diag1 $a; done' _ "$@"
}

diag "ring_ccw_h077" "ring_cw_h077"
# Housing variants on the COARSE mesh settings (h0 = 102.4 mm), not the medium ones: three queues share the 4 cores
# (queue4, the reviewer's queue, this one) and the medium mesh would not have fitted into the time that was left.
# The baseline ring exists on this mesh (ring_ccw_h102, ring_cw_h102; within 1.3 % of the medium mesh).
mesh ringR h102
job ringR_ccw_h102 --mesh mesh_ringR_h102 --variant ringR --rot CCW --end 300 --write 50
job ringR_cw_h102  --mesh mesh_ringR_h102 --variant ringR --rot CW  --end 400 --write 50
job ring_ccw_h077_lam --mesh mesh_h077 --rot CCW --init runs/ring_ccw_h077 --model laminar --end 160 --write 40
echo "$(date +%T) QUEUE5_PART1_DONE"
# the rest of the list (duct, ring250, kEpsilon, CW of the variants, remaining diagnosis jobs) is in queue5b.sh
[ -x scripts/queue5b.sh ] && exec scripts/queue5b.sh
