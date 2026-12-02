#!/usr/bin/env python3
"""Final step: apply the metric scale, snap the shaft bore to its nominal size, export model + cameras."""
import copy, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fit as F, fitlib as fl
from fitlib import fm, fv

# Metric scale.  The steel rule in photo 01 gave x1.012 +-2 % (length 1.0145, width 1.002, free plane 1.018).
# The part is the impeller of a Utilitech WDF9-1 twin window fan, whose published blade diameter is 8.3 in
# (210.8 mm, rounded to 0.1 in = +-0.6 %).  That is the tighter number, so the scale is set to give the
# delivered CAD a tip diameter of 8.3 in (kernel tip radius 105.21 mm + 0.20 mm rim compensation in the CAD).
SCALE = 1.0294
HUB_LEN = ["r_outer", "z_bottom", "shoulder_fillet", "recess_r_top", "recess_r_floor", "recess_depth", "recess_top_fillet",
           "recess_floor_fillet", "boss_r_base", "boss_r_top", "boss_height", "boss_top_fillet", "boss_base_fillet", "bore_d",
           "bore_across_flat", "dimple_r", "dimple_d", "dimple_depth", "wall_t", "top_t", "sleeve_d", "sleeve_z_end", "rib_t",
           "rib_z_end", "post_circle_r", "post_d", "post_z_end", "ring_r", "ring_t", "ring_z_end"]

st = F.load("state_final.pkl")
p = copy.deepcopy(st["params"])
s = SCALE
for k in HUB_LEN:
    if p["hub"].get(k) is not None:
        p["hub"][k] = float(p["hub"][k]) * s
p["hub"]["bore_d"], p["hub"]["bore_across_flat"] = 6.0, 4.5          # standard 6 mm D-shaft (measured 5.98 / 4.47)
d = p["design"]
for k in ("stations_y", "r", "z", "half_chord"):
    d[k] = [float(v) * s for v in d[k]]
b = p["blade"]
b["surface"]["x_range"] = [v * s for v in b["surface"]["x_range"]]
b["surface"]["y_range"] = [v * s for v in b["surface"]["y_range"]]
b["outline"]["ctrl"] = (np.array(b["outline"]["ctrl"]) * s).tolist()
b["outline"]["center"] = [v * s for v in b["outline"]["center"]]
b["thickness"], b["thickness_tip"], b["thickness_y_tip"] = 2.0, 1.6, 66.0 * s
ab = np.array(p["meta"]["marker_lines_ab"]).reshape(-1, 2); ab[:, 0] *= s
p["meta"]["marker_lines_ab"] = ab.ravel().tolist()
p["meta"]["note"] = ("fitted to photos 01/02/05 (silhouettes, hub rings, marker lines); scale x%.4f set by the published 8.3 in blade diameter (steel rule: x1.012 +-2 %%); "
                     "underside (ribs, posts, sleeve) guessed from the video" % s)
F.rebuild(p)
for v in st["views"]:
    c = v.cam
    v.cam = fv.Camera.from_Rt(c.f, c.cx, c.cy, c.R, np.asarray(c.tvec) * s)
st["params"] = p
F.save("state_scaled.pkl", st)
fm.save_params(p, os.path.join(F.OUT, "params.json"))
fl.jsave(os.path.join(F.OUT, "cams.json"), fl.cams_dict(st["views"]))
fm.export_model_dir(p, os.path.join(F.OUT, "model"))
print("warnings:", fm.check_params(p))
print("hub OD top %.2f mm, bottom rim z %.2f, tip radius %.2f, lowest z %.2f" % (
    2 * p["hub"]["r_outer"], p["hub"]["z_bottom"], fm.axial_extent(p)["tip_radius"], fm.lowest_point(p)["z"]))
