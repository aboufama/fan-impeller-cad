#!/bin/bash
# Reproduce the whole study from deliverables/fan.stl (about 1.5 h on 4 cores).  Every step can also be run alone.
# Jobs run strictly one after the other: two 4-rank jobs at once on 4 cores are several times slower.
set -e
cd "$(dirname "$0")"
export WM_PROJECT_DIR=/usr/share/openfoam
gcc -shared -fPIC -O2 -o scripts/libsha1shim.so scripts/sha1shim.c      # see scripts/sha1shim.c
python3 scripts/make_geometry.py                                        # STL surfaces in metres -> geometry/
mk() { python3 scripts/make_case.py "$@"; }

# --- meshes: background cell 102.4 / 76.8 / 60 mm, 7 refinement levels (blade surface 0.8 / 0.6 / 0.47 mm) ---
for h in "0.1024 mesh_h102" "0.0768 mesh_h077" "0.060 mesh_h060"; do set -- $h; mk mesh --h0 $1 --out $2; $2/Allmesh; done

# --- free delivery, both directions, three meshes (500 iterations; the CW medium run needs 800) ---
for m in h102 h077 h060; do
    mk run --mesh mesh_$m --out runs/ring_ccw_$m --rot CCW --end 500; runs/ring_ccw_$m/Allrun
    mk run --mesh mesh_$m --out runs/ring_cw_$m  --rot CW  --end 500; runs/ring_cw_$m/Allrun
done
runs/ring_cw_h077/Allrun 800

# --- fan-curve points on mesh_h077: back pressure on the downstream plenum, each started from the previous point ---
mk run --mesh mesh_h077 --out runs/ring_ccw_h077_bp2p5 --rot CCW --bp 2.5 --init runs/ring_ccw_h077       --end 250 --write 125; runs/ring_ccw_h077_bp2p5/Allrun
mk run --mesh mesh_h077 --out runs/ring_ccw_h077_bp5   --rot CCW --bp 5   --init runs/ring_ccw_h077_bp2p5 --end 250 --write 125; runs/ring_ccw_h077_bp5/Allrun
mk run --mesh mesh_h077 --out runs/ring_cw_h077_bp2p5  --rot CW  --bp 2.5 --init runs/ring_cw_h077        --end 250 --write 125; runs/ring_cw_h077_bp2p5/Allrun
mk run --mesh mesh_h077 --out runs/ring_cw_h077_bp5    --rot CW  --bp 5   --init runs/ring_cw_h077_bp2p5  --end 250 --write 125; runs/ring_cw_h077_bp5/Allrun
mk run --mesh mesh_h077 --out runs/ring_ccw_h077_bp10  --rot CCW --bp 10  --init runs/ring_ccw_h077_bp5   --end 250 --write 125; runs/ring_ccw_h077_bp10/Allrun

# --- bare rotor in free air ---
mk mesh --h0 0.0768 --out mesh_open_h077 --open; mesh_open_h077/Allmesh
mk run --mesh mesh_open_h077 --out runs/open_ccw_h077 --rot CCW --end 500 --open; runs/open_ccw_h077/Allrun
mk run --mesh mesh_open_h077 --out runs/open_cw_h077  --rot CW  --end 500 --open; runs/open_cw_h077/Allrun

# --- numbers ---
python3 scripts/collect.py      # history.csv / summary.json per run, histories/, plot_data/, results_raw.json
python3 scripts/finalize.py     # results.json, results_tables.md
