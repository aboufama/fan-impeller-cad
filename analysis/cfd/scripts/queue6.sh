#!/bin/bash
# job queue 6: more iterations for the extra runs of queue 5 that had not settled.  Safe to start again:
# a run that already has the requested number of iterations is skipped.  Takes the CPU lock per job.
cd "$(dirname "$0")/.."
export WM_PROJECT_DIR=/usr/share/openfoam
LOCK="$PWD/.cpu.lock"
ext() {            # ext <run> <end iteration>
    n=$1; e=$2
    have=$(grep -o "^Time = [0-9]*" runs/$n/log.simpleFoam | tail -1 | cut -d" " -f3)
    if [ "${have:-0}" -ge "$e" ]; then echo "$(date +%T) skip $n (has $have)"; else
        echo "$(date +%T) extend $n from ${have:-0} to $e"
        flock "$LOCK" runs/$n/Allrun $e
    fi
    python3 scripts/post.py runs/$n > /dev/null 2>&1
    echo "$(date +%T) end $n"
}
ext duct_ccw_h102 700
ext duct_cw_h102 800
ext ring250_cw_h102 800
ext ring_ccw_h102_ke 500
echo "$(date +%T) QUEUE6_DONE"
