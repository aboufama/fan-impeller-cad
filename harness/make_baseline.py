#!/usr/bin/env python3
"""Write the crude placeholder model harness/baseline/ (hub.stl, blade.stl, blade_cut.stl, features.json).

Dimensions are the scene agents' own rough estimates (work/scene01/hub.json model_projected_ellipses,
work/scene02/scene.json key_dimensions_mm_f1p0); nothing here is a measurement of this harness.
  hub   : plain cylinder cup, outer radius 39.4 mm, height 25.75 mm, 2 mm wall, 3 mm shoulder fillet
  blade : cambered elliptical plate, root radius 38.4 mm, tip radius 106 mm, half width 30 mm,
          pitch 25 deg (counter-clockwise edge high, seen from +Z), camber 6 mm, 1.5 mm thick
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import synth  # noqa: E402

PARAMS = {"hub": {"R": 39.4, "height": 25.75, "wall": 2.0, "top": 2.0, "fillet": 3.0, "nseg": 96},
          "blade": {"R_root": 38.4, "R_tip": 106.0, "half_width": 30.0, "pitch_deg": 25.0, "twist_deg": 0.0,
                    "camber": 6.0, "thickness": 1.5, "z_mid": -13.5, "nr": 40, "nc": 24},
          "features": {"circles": [{"name": "recess_top_edge", "r": 26.5, "z": 0.0},
                                   {"name": "boss_top_edge", "r": 12.1, "z": 1.2}]}}


def main(out=None):
    out = out or os.path.join(os.path.dirname(os.path.abspath(__file__)), "baseline")
    os.makedirs(out, exist_ok=True)
    synth.write_stl(os.path.join(out, "hub.stl"), synth.hub_cup(**PARAMS["hub"]))
    blade = synth.blade_plate(**PARAMS["blade"])
    synth.write_stl(os.path.join(out, "blade.stl"), blade)
    synth.write_stl(os.path.join(out, "blade_cut.stl"), blade)
    tmp = os.path.join(out, "features.json.tmp")
    with open(tmp, "w") as fh:
        json.dump(PARAMS["features"], fh, indent=1)
    os.replace(tmp, os.path.join(out, "features.json"))
    with open(os.path.join(out, "params.json.tmp"), "w") as fh:
        json.dump(PARAMS, fh, indent=1)
    os.replace(os.path.join(out, "params.json.tmp"), os.path.join(out, "params.json"))
    print("wrote", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
