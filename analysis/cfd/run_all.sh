#!/bin/bash
# Reproduce the whole study from deliverables/fan.stl (about 3 h on 4 cores: 2.3 h of solver time by the logs of the 22 runs,
# the rest meshing, diagnosis and collect.py).  Every step can also be run alone.
# Jobs run strictly one after the other: two 4-rank jobs at once on 4 cores are several times slower.
set -e
cd "$(dirname "$0")"
# A run directory that already holds a solver log is continued, not repeated (and its start-up iterations are skipped),
# so a repeat of the study needs an empty runs/ directory.
if ls runs/*/log.simpleFoam >/dev/null 2>&1; then
    echo "analysis/cfd/runs holds earlier runs: move it away first (mv runs runs.stored), otherwise they are continued, not repeated" >&2
    exit 1
fi
export WM_PROJECT_DIR=/usr/share/openfoam
gcc -shared -fPIC -O2 -o scripts/libsha1shim.so scripts/sha1shim.c      # see scripts/sha1shim.c
python3 scripts/make_geometry.py                                        # STL surfaces in metres -> geometry/
mk() { python3 scripts/make_case.py "$@"; }

# --- meshes: background cell 102.4 / 76.8 / 60 mm, 7 refinement levels (blade surface 0.8 / 0.6 / 0.47 mm) ---
for h in "0.1024 mesh_h102" "0.0768 mesh_h077" "0.060 mesh_h060"; do set -- $h; mk mesh --h0 $1 --out $2; $2/Allmesh; done

# --- free delivery, both directions, three meshes (500 iterations; the CW medium run needs 800, the CW fine run was
#     continued to 1000 as in scripts/queue2b.sh: the tabulated values are those of the longer runs) ---
for m in h102 h077 h060; do
    mk run --mesh mesh_$m --out runs/ring_ccw_$m --rot CCW --end 500; runs/ring_ccw_$m/Allrun
    mk run --mesh mesh_$m --out runs/ring_cw_$m  --rot CW  --end 500; runs/ring_cw_$m/Allrun
done
runs/ring_cw_h077/Allrun 800
runs/ring_cw_h060/Allrun 1000

# --- fan-curve points on mesh_h077: back pressure on the downstream plenum, each started from the previous point ---
mk run --mesh mesh_h077 --out runs/ring_ccw_h077_bp2p5 --rot CCW --bp 2.5 --init runs/ring_ccw_h077       --end 250 --write 125; runs/ring_ccw_h077_bp2p5/Allrun
mk run --mesh mesh_h077 --out runs/ring_ccw_h077_bp5   --rot CCW --bp 5   --init runs/ring_ccw_h077_bp2p5 --end 250 --write 125; runs/ring_ccw_h077_bp5/Allrun
mk run --mesh mesh_h077 --out runs/ring_cw_h077_bp2p5  --rot CW  --bp 2.5 --init runs/ring_cw_h077        --end 250 --write 125; runs/ring_cw_h077_bp2p5/Allrun
mk run --mesh mesh_h077 --out runs/ring_cw_h077_bp5    --rot CW  --bp 5   --init runs/ring_cw_h077_bp2p5  --end 250 --write 125; runs/ring_cw_h077_bp5/Allrun
runs/ring_ccw_h077_bp5/Allrun 500                                       # as scripts/queue4.sh: the 5 Pa point had not settled after 250, and the 10 Pa point starts from the longer run
mk run --mesh mesh_h077 --out runs/ring_ccw_h077_bp10  --rot CCW --bp 10  --init runs/ring_ccw_h077_bp5   --end 250 --write 125; runs/ring_ccw_h077_bp10/Allrun

# --- bare rotor in free air ---
mk mesh --h0 0.0768 --out mesh_open_h077 --open; mesh_open_h077/Allmesh
mk run --mesh mesh_open_h077 --out runs/open_ccw_h077 --rot CCW --end 500 --open; runs/open_ccw_h077/Allrun
mk run --mesh mesh_open_h077 --out runs/open_cw_h077  --rot CW  --end 500 --open; runs/open_cw_h077/Allrun

# --- sensitivity: housing variants (scripts/variants.py) and closure check, both on the coarse mesh settings ---
python3 scripts/make_geometry.py --variant all                          # baffle surfaces of ringR, ring250, duct
for v in ringR duct ring250; do
    case $v in ringR) cw=350;; *) cw=400;; esac                         # first runs as in the study (scripts/queue5.sh, queue5b.sh)
    mk mesh --h0 0.1024 --out mesh_${v}_h102 --variant $v; mesh_${v}_h102/Allmesh
    mk run --mesh mesh_${v}_h102 --out runs/${v}_ccw_h102 --variant $v --rot CCW --end 300 --write 50 --diag --novtk; runs/${v}_ccw_h102/Allrun
    mk run --mesh mesh_${v}_h102 --out runs/${v}_cw_h102  --variant $v --rot CW  --end $cw --write 50 --diag --novtk; runs/${v}_cw_h102/Allrun
done
mk run --mesh mesh_h102 --out runs/ring_ccw_h102_lam --rot CCW --init runs/ring_ccw_h102 --model laminar  --end 150 --write 50 --diag --novtk; runs/ring_ccw_h102_lam/Allrun
mk run --mesh mesh_h102 --out runs/ring_ccw_h102_ke  --rot CCW --init runs/ring_ccw_h102 --model kEpsilon --end 200 --write 50 --diag --novtk; runs/ring_ccw_h102_ke/Allrun
mk run --mesh mesh_h102 --out runs/ring_cw_h102_lam  --rot CW  --init runs/ring_cw_h102  --model laminar  --end 200 --write 50 --diag --novtk; runs/ring_cw_h102_lam/Allrun
# more iterations for the four runs that had not settled (as scripts/queue6.sh did): the tabulated values are those of the longer runs
runs/duct_ccw_h102/Allrun 700
runs/duct_cw_h102/Allrun 800
runs/ring250_cw_h102/Allrun 800
runs/ring_ccw_h102_ke/Allrun 500

# --- momentum diagnosis of the runs made without --diag: forces on ring / wall and jet planes of the last time step ---
SHIM="$PWD/scripts/libsha1shim.so"
for r in ring_ccw_h102 ring_cw_h102 ring_ccw_h077 ring_cw_h077 ring_ccw_h060 ring_cw_h060 open_ccw_h077 open_cw_h077; do
    case $r in open*) mk diag --out runs/$r --open;; *) mk diag --out runs/$r;; esac
    ( cd runs/$r && LD_PRELOAD="$SHIM" mpirun --allow-run-as-root --oversubscribe -x LD_PRELOAD -np 4 \
          simpleFoam -parallel -postProcess -dict system/diagDict -latestTime > log.diag 2>&1 )
done

# --- numbers ---
python3 scripts/collect.py      # history.csv / summary.json / diagnosis.json per run, histories/, plot_data/, results_raw.json
python3 scripts/finalize.py     # results.json, results_tables.md, the tables of README.md, plot_data/fan_curve.csv, housing_variants.csv
                                # (reads ../review_cfd/result.json, the independent review, if it is there)
# --- text blocks of README.md (Result, Details, What limits the accuracy) ---
python3 scripts/readme_judgements.py   # hand-written sentences with their numbers from results.json; stops if a statement no longer holds
python3 scripts/readme_notes.py
python3 scripts/readme_fill.py
python3 scripts/check_readme.py        # every flow rate quoted in the Result block against results.json
