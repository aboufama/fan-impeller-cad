"""Data for the blade renders: the single blade, the whole fan and the seven saw-cut lines on the blade.

  python3 analysis/potato_chip/make_data.py   ->  analysis/potato_chip/web/{blade.stl, fan.stl, cuts.json}
"""
import json, os, shutil
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
WEB = os.path.join(HERE, "web")
blade = trimesh.load(os.path.join(ROOT, "deliverables", "cad_model", "blade.stl"))
C = json.load(open(os.path.join(ROOT, "analysis", "xfoil_dat", "cad_cuts.json")))["cuts"]
loops = []
for c in C:
    pl = c["plane"]; s = blade.section(plane_origin=pl["point"], plane_normal=pl["normal"])
    if s is None:
        print("no section", c["cut"]); continue
    best = max(s.discrete, key=len)                          # the blade's own loop
    loops.append(dict(cut=c["cut"], pts=np.round(best, 3).tolist()))
    print(c["cut"], len(best))
cen = blade.vertices.mean(0); az = float(np.degrees(np.arctan2(cen[1], cen[0])))
json.dump(dict(loops=loops, centroid=cen.round(2).tolist(), azimuth_deg=az), open(os.path.join(WEB, "cuts.json"), "w"))
shutil.copy(os.path.join(ROOT, "deliverables", "cad_model", "blade.stl"), os.path.join(WEB, "blade.stl"))
shutil.copy(os.path.join(ROOT, "deliverables", "fan.stl"), os.path.join(WEB, "fan.stl"))
print("azimuth", az, "centroid", cen)
