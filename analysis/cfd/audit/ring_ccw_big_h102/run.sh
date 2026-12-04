#!/bin/bash
# audit run: coarse baseline (CCW, 1250 rpm, free delivery) in a box twice as wide and twice as deep; fresh start:
# 60 first-order iterations (as in the study's Allrun), then the main second-order settings up to iteration 700.
cd "$(dirname "$0")" && export WM_PROJECT_DIR=/usr/share/openfoam
export LD_PRELOAD=/home/user/fan-impeller-cad/analysis/cfd/scripts/libsha1shim.so
LOCK=/home/user/fan-impeller-cad/analysis/cfd/.cpu.lock
MPI="mpirun --allow-run-as-root --oversubscribe -x LD_PRELOAD -np 4 simpleFoam -parallel"
cp system/fvSchemes.start system/fvSchemes; cp system/fvSolution.start system/fvSolution
sed -i "s/endTime [0-9]*;/endTime 60;/; s/writeInterval [0-9]*; purgeWrite/writeInterval 60; purgeWrite/" system/controlDict
flock $LOCK $MPI >> log.simpleFoam 2>&1
sed -i "s/endTime [0-9]*;/endTime 700;/; s/writeInterval [0-9]*; purgeWrite/writeInterval 320; purgeWrite/" system/controlDict
cp system/fvSchemes.main system/fvSchemes; cp system/fvSolution.main system/fvSolution
flock $LOCK $MPI >> log.simpleFoam 2>&1
echo RUN_DONE >> log.simpleFoam
