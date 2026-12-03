#!/bin/bash
# Review queue (restartable, finished steps are skipped).  ONE extra check: the MRF (frozen rotor) zone is extended axially from
# z = -38...+3 mm (3.6 / 5 mm from the blade edges) to z = -120...+85 mm (80 mm beyond both ring ends), same radius 110 mm,
# same mesh settings otherwise (h0 = 0.0768).  Every multi-core job takes the shared CPU lock for itself only.
cd "$(dirname "$0")/.." || exit 1
export WM_PROJECT_DIR=/usr/share/openfoam
LOCK=/home/user/fan-impeller-cad/analysis/cfd/.cpu.lock
mk() { python3 scripts/make_case_rv.py "$@"; }
if ! grep -q MESH_DONE mesh_mrfz_h077/log.checkMesh 2>/dev/null; then
    echo "$(date +%T) start mesh_mrfz_h077"
    mk mesh --h0 0.0768 --out mesh_mrfz_h077 --mrfz0 -0.120 --mrfz1 0.085 && flock "$LOCK" mesh_mrfz_h077/Allmesh
    echo "$(date +%T) mesh done"
fi
job() {
    n=$1; shift
    if [ -e runs/$n/.done ]; then echo "$(date +%T) skip $n"; return; fi
    if [ -e runs/$n/log.simpleFoam ] && ls runs/$n/processor0 2>/dev/null | grep -qE '^[1-9][0-9]*$'; then
        echo "$(date +%T) continue $n"                      # cut off by a restart: continue from the latest written time
        sed -i '/RUN_DONE/d' runs/$n/log.simpleFoam
    else
        rm -rf runs/$n; echo "$(date +%T) start $n"; mk run --out runs/$n "$@" || return
    fi
    flock "$LOCK" runs/$n/Allrun && touch runs/$n/.done && python3 scripts/post.py runs/$n > runs/$n/post.log 2>&1
    echo "$(date +%T) end $n"
}
job mrfz_ccw_h077 --mesh mesh_mrfz_h077 --rot CCW --end 500 --write 100
job mrfz_cw_h077  --mesh mesh_mrfz_h077 --rot CW  --end 500 --write 100
echo "$(date +%T) QUEUE_RV_DONE"
