#!/bin/bash
# CFD of each NACA-section fan exactly as the baseline coarse run analysis/cfd/runs/ring_ccw_h102:
# sharp 9 in ring, CCW 1250 rpm, mesh h0 = 0.1024 m, 500 iterations, plus the momentum diagnosis (--diag).
#   analysis/naca_blade/run_cfd.sh naca4412   (needs out/fan_naca4412.stl from make_naca_fan.py)
cd "$(dirname "$0")" && HERE=$PWD
export WM_PROJECT_DIR=/usr/share/openfoam
for k in "$@"; do
  C=$HERE/cfd_$k
  mkdir -p $C && rm -rf $C/scripts && cp -r ../cfd/scripts $C/scripts && rm -rf $C/scripts/__pycache__
  # the only change to the baseline scripts: read this variant's impeller instead of deliverables/fan.stl
  sed -i "s#os.path.join(ROOT, \"deliverables\", \"fan.stl\")#\"$HERE/out/fan_$k.stl\"#" $C/scripts/make_geometry.py
  grep -q "fan_$k.stl" $C/scripts/make_geometry.py || { echo "patch failed"; exit 1; }
  cd $C
  echo "$(date +%T) k=$k geometry"; python3 scripts/make_geometry.py > log.geometry 2>&1 || exit 1
  echo "$(date +%T) k=$k mesh"; python3 scripts/make_case.py mesh --h0 0.1024 --out mesh_h102 > /dev/null && mesh_h102/Allmesh || exit 1
  grep -q "Finished meshing" mesh_h102/log.snappyHexMesh || { echo "mesh failed"; exit 1; }; grep -h "Finished meshing" mesh_h102/log.snappyHexMesh
  echo "$(date +%T) k=$k run"
  python3 scripts/make_case.py run --mesh mesh_h102 --out runs/ring_ccw_h102 --rot CCW --end 500 --write 100 --diag > /dev/null
  runs/ring_ccw_h102/Allrun
  python3 scripts/post.py runs/ring_ccw_h102 > log.post 2>&1; python3 scripts/diag.py runs/ring_ccw_h102 > log.diag 2>&1
  echo "$(date +%T) k=$k done: $(python3 -c "import json;d=json.load(open('runs/ring_ccw_h102/summary.json'));print(round(d['Q_m3s'],4),'m3/s',round(d['shaft_power_W'],2),'W',round(d['thrust_N'],3),'N')")"
  cd $HERE
done
echo ALL_CFD_DONE
