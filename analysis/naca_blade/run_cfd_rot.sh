#!/bin/bash
# CFD of any impeller STL exactly as the baseline coarse runs (sharp 9 in ring, 1250 rpm, h0 = 0.1024 m, 500 iterations,
# --diag), in either direction.   analysis/naca_blade/run_cfd_rot.sh <tag> <abs path to fan stl> <CCW|CW> [more triples]
#   -> analysis/naca_blade/cfd_<tag>/runs/ring_<ccw|cw>_h102/summary.json
cd "$(dirname "$0")" && HERE=$PWD
export WM_PROJECT_DIR=/usr/share/openfoam
while [ $# -ge 3 ]; do
  tag=$1; stl=$2; rot=$3; shift 3; r=$(echo $rot | tr A-Z a-z)
  C=$HERE/cfd_$tag
  mkdir -p $C && rm -rf $C/scripts && cp -r ../cfd/scripts $C/scripts && rm -rf $C/scripts/__pycache__
  sed -i "s#os.path.join(ROOT, \"deliverables\", \"fan.stl\")#\"$stl\"#" $C/scripts/make_geometry.py
  grep -q "$stl" $C/scripts/make_geometry.py || { echo "patch failed"; exit 1; }
  cd $C
  if [ ! -f mesh_h102/log.checkMesh ]; then
    echo "$(date +%T) $tag geometry"; python3 scripts/make_geometry.py > log.geometry 2>&1 || exit 1
    echo "$(date +%T) $tag mesh"; python3 scripts/make_case.py mesh --h0 0.1024 --out mesh_h102 > /dev/null && mesh_h102/Allmesh || exit 1
    grep -q "Finished meshing" mesh_h102/log.snappyHexMesh || { echo "mesh failed"; exit 1; }; grep -h "Finished meshing" mesh_h102/log.snappyHexMesh
  fi
  echo "$(date +%T) $tag run $rot"
  python3 scripts/make_case.py run --mesh mesh_h102 --out runs/ring_${r}_h102 --rot $rot --end 500 --write 100 --diag > /dev/null
  runs/ring_${r}_h102/Allrun
  python3 scripts/post.py runs/ring_${r}_h102 > log.post_$r 2>&1; python3 scripts/diag.py runs/ring_${r}_h102 > log.diag_$r 2>&1
  echo "$(date +%T) $tag $rot done: $(python3 -c "import json;d=json.load(open('runs/ring_${r}_h102/summary.json'));print(round(d['cfm'],1),'CFM',round(d['shaft_power_W'],2),'W',round(d['thrust_N'],3),'N','var',round(d['Q_variation_last_iters_percent'],2),'%')")"
  cd $HERE
done
echo ALL_CFD_DONE
