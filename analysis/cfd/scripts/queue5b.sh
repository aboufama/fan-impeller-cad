#!/bin/bash
# job queue 5, part 2 (started by queue5.sh when part 1 is through; can also be started alone): sensitivity study (housing variants, closure) and the momentum-diagnosis post-processing of the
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

# closure check on the coarse mesh (the medium one would have cost twice the time; the variants are on the coarse mesh too)
job ring_ccw_h102_lam --mesh mesh_h102 --rot CCW --init runs/ring_ccw_h102 --model laminar --end 150 --write 50
diag "open_ccw_h077 --open" "open_cw_h077 --open" "ring_cw_h060" "ring_cw_h102" "ring_ccw_h102" "ring_ccw_h060"
[ -e RUN_TAIL5 ] || { echo "$(date +%T) QUEUE5_DONE (tail not run: create the file RUN_TAIL5 and start scripts/queue5b.sh again to run it)"; exit 0; }
# ---- tail of the list: left out of the first session for lack of CPU time; run afterwards by the study lead (queue5.log,
#      about 20 minutes on 4 free cores).  scripts/queue6.sh then added iterations to four of these runs ----
mesh duct h102
job duct_ccw_h102 --mesh mesh_duct_h102 --variant duct --rot CCW --end 300 --write 50
mesh ring250 h102
job ring250_ccw_h102 --mesh mesh_ring250_h102 --variant ring250 --rot CCW --end 300 --write 50
job duct_cw_h102 --mesh mesh_duct_h102 --variant duct --rot CW --end 400 --write 50
job ring250_cw_h102 --mesh mesh_ring250_h102 --variant ring250 --rot CW --end 400 --write 50
job ring_ccw_h102_ke --mesh mesh_h102 --rot CCW --init runs/ring_ccw_h102 --model kEpsilon --end 200 --write 50
job ring_cw_h102_lam --mesh mesh_h102 --rot CW --init runs/ring_cw_h102 --model laminar --end 200 --write 50
echo "$(date +%T) QUEUE5_TAIL_DONE"
