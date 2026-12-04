#!/bin/bash
# audit run: coarse baseline restarted with omega doubled (2500 rpm), 400 iterations.  Wrapped in the shared CPU lock.
cd "$(dirname "$0")" && export WM_PROJECT_DIR=/usr/share/openfoam
export LD_PRELOAD=/home/user/fan-impeller-cad/analysis/cfd/scripts/libsha1shim.so
flock /home/user/fan-impeller-cad/analysis/cfd/.cpu.lock mpirun --allow-run-as-root --oversubscribe -x LD_PRELOAD -np 4 simpleFoam -parallel > log.simpleFoam 2>&1
echo RUN_DONE >> log.simpleFoam
