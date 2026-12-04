#!/bin/bash
# Re-runs the checks of the flow-view page against the raw simulation data (needs ../flowviz/work/ and ../cfd/runs/ring_ccw_h077).
# One process at a time; about 25 minutes on a quiet machine.
set -e
cd "$(dirname "$0")"
python3 c01_grid.py            # mesh, cell types, own cell centres (Cm.npy)
python3 c02_badcentres.py      # stored cell centres of field.npz against own centres
python3 c03_badwhere.py
python3 c10_balance.py         # claim 1: flow split through planes, own probe
python3 c11_phi.py             # claim 1: the same from the solver's face fluxes
python3 c12_bands.py           # claim 2: up/down flow by radius band and height
python3 c13_centre_effect.py   # effect of the wrong centres on the page numbers
python3 c20_blade_geom.py      # blade sections (pitch, chord), blade_tri.npz
python3 c30_trace.py hybrid Up fwd; python3 c31_analyse_fwd.py trace_hybrid_Up_fwd.npz     # claim 2: where the back flow goes
python3 c30_trace.py hybrid Up bwd; python3 c32_analyse_bwd.py trace_hybrid_Up_bwd.npz     # claim 2: where it comes from
NTH=18 python3 c30_trace.py hybrid Uc fwd; python3 c31_analyse_fwd.py trace_hybrid_Uc_fwd.npz
NTH=12 DS=2.0e-3 NMAX=2500 TMAX=0.25 TAG=_coarse python3 c30_trace.py rel Up fwd; python3 c31_analyse_fwd.py trace_rel_Up_fwd_coarse.npz
python3 c33_page_rim_lines.py  # what the page's own rim lines do
python3 c40_suction.py         # claim 3: backward flow next to the blade faces
python3 c41_bubble.py; python3 c42_layer.py
python3 c50_table.py           # claim 4: table rows
python3 c60_figure.py          # claim 5: unrolled cuts
python3 c70_flowdata.py        # claim 7: flowdata.json against lines.pkl and the field
python3 c80_room.py            # claim 6: room view, slow-motion factor
