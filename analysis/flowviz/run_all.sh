#!/bin/bash
# Rebuild the 3D flow view from the stored simulation analysis/cfd/runs/ring_ccw_h077 (needs its processor*/500 fields).
set -e
cd "$(dirname "$0")"
mkdir -p work/case
for p in 0 1 2 3; do ln -sfn ../../../cfd/runs/ring_ccw_h077/processor$p work/case/processor$p; done
ln -sfn ../../../cfd/runs/ring_ccw_h077/system work/case/system
ln -sfn ../../../cfd/runs/ring_ccw_h077/constant work/case/constant
touch work/case/case.foam
python3 extract.py        # work/field.npz, work/patches.npz, work/grid.vtu
python3 sections.py       # blade_sections_mesh.json
python3 cfd_radial.py     # cfd_radial_profiles.json
python3 trace.py          # work/lines.pkl
python3 export_web.py     # web/flowdata.json
python3 blade_cuts.py     # web/blade_cuts_wide.png, web/blade_cuts_tall.png
python3 build_page.py     # fills the table of web/impeller-flow-view.html, writes web/local.html
node shot.js work/shots desk,room,dir,tip,phone,poster,figure   # screenshots of the local copy (headless Chromium)
# the still picture the page shows before (or instead of) the 3D view
python3 -c "from PIL import Image; Image.open('work/shots/poster.png').convert('RGB').resize((1600,1002), Image.LANCZOS).save('web/poster.jpg', quality=82)"
# the two figures of deliverables/AIRFLOW.md
python3 static_figure.py                                                  # deliverables/airflow/flow_3d.png
python3 blade_cuts.py --deck                                             # deliverables/airflow/flow_over_blades.png
