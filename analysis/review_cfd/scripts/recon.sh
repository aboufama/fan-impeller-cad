#!/bin/bash
# Serial reconstruction of the decomposed baseline runs into review_cfd/recon/<run> (nothing is written to analysis/cfd).
# Restartable: finished steps are skipped.   usage: scripts/recon.sh [run mesh]
cd "$(dirname "$0")/.." || exit 1
export WM_PROJECT_DIR=/usr/share/openfoam
CFD=${SRC:-$PWD/../cfd}      # SRC=$PWD reconstructs the review's own runs:  SRC=$PWD scripts/recon.sh mrfz_ccw_h077 mesh_mrfz_h077
mkdir -p recon
mk() {   # mk <run> <mesh>
    run=$1; mesh=$2; c=recon/$run; base=recon/mesh_$mesh
    if [ ! -e $base/.meshdone ]; then
        mkdir -p $base/constant; cp -r $CFD/runs/$run/system $base/
        sed -i '/functions/,$d' $base/system/controlDict
        for i in 0 1 2 3; do mkdir -p $base/processor$i; cp -rL $CFD/$mesh/processor$i/constant $base/processor$i/; done
        (cd $base && reconstructParMesh -constant > log.reconstructParMesh 2>&1) && touch $base/.meshdone
    fi
    [ -e $c/.done ] && { echo "skip $run"; return; }
    mkdir -p $c/constant; cp -r $CFD/runs/$run/system $c/; cp $CFD/runs/$run/constant/* $c/constant/ 2>/dev/null
    sed -i '/functions/,$d' $c/system/controlDict
    ln -sfn ../../mesh_$mesh/constant/polyMesh $c/constant/polyMesh
    for i in 0 1 2 3; do
        mkdir -p $c/processor$i; ln -sfn ../../mesh_$mesh/processor$i/constant $c/processor$i/constant
        t=$(ls $CFD/runs/$run/processor$i | grep -E '^[0-9]+$' | sort -n | tail -1)
        [ -d $c/processor$i/$t ] || cp -r $CFD/runs/$run/processor$i/$t $c/processor$i/
    done
    (cd $c && reconstructPar -latestTime > log.reconstructPar 2>&1) && touch $c/.done && echo "done $run t=$t"
}
if [ -n "$1" ]; then mk "$1" "$2"; exit; fi
mk ring_ccw_h077 mesh_h077
mk ring_cw_h077 mesh_h077
mk ring_ccw_h060 mesh_h060
mk ring_cw_h060 mesh_h060
mk ring_ccw_h102 mesh_h102
mk ring_cw_h102 mesh_h102
echo RECON_DONE
