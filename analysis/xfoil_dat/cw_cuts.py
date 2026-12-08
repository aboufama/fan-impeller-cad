#!/usr/bin/env python3
"""XFOIL files of the seven saw cuts for the fan turning CLOCKWISE seen from the closed hub face
(counter-clockwise seen from the motor side).

Turning that way the low edge of the blade leads and the -Z face (motor side) is the suction face, so each as-built
section is turned 180 degrees in its own plane: x -> 1 - x, y -> -y.  The camber that bulged toward +Z is now on the
lower surface (negative camber).  The round edge that used to be the trailing edge becomes the nose, and the old
leading edge, now the trailing edge, is closed to a sharp edge exactly as for deliverables/xfoil_dat/cad_sharp_te/.

  python3 analysis/xfoil_dat/cw_cuts.py   ->  deliverables/xfoil_dat/clockwise/cut_<name>.dat (sharp TE, for XFOIL)
                                              deliverables/xfoil_dat/clockwise/as_built_round/cut_<name>.dat
"""
import glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import cad_cuts as cc

SRC = os.path.join(ROOT, "deliverables", "xfoil_dat", "cad_asbuilt_roundTE")
OUT = os.path.join(ROOT, "deliverables", "xfoil_dat", "clockwise"); OUT_R = os.path.join(OUT, "as_built_round")


def turn(coords):
    """Selig coords of the counter-clockwise section -> Selig coords of the same section turned 180 deg"""
    i_le = int(np.argmin(np.hypot(coords[:, 0], coords[:, 1])))
    up, lo = coords[:i_le + 1], coords[i_le:]                # TE -> LE, LE -> TE
    R = lambda p: np.column_stack([1.0 - p[:, 0], -p[:, 1]])
    return np.vstack([R(lo), R(up)[1:]])                     # new upper = old lower turned (TE -> LE), then new lower


def main():
    os.makedirs(OUT_R, exist_ok=True)
    for f in sorted(glob.glob(os.path.join(SRC, "cut_*.dat"))):
        name = open(f).readline().strip()
        base = name.replace(" roundTE", "").replace(" CAD", " CW")
        c = turn(np.loadtxt(f, skiprows=1))
        cc.write_dat(os.path.join(OUT_R, os.path.basename(f)), base + " roundTE", c)
        s, info = cc.sharp_te(c)
        cc.write_dat(os.path.join(OUT, os.path.basename(f)), base + " sharpTE", s)
        st = cc.shape_stats(s)
        cam = 0.5 * (st["yu"] + st["yl"])
        print(f"{os.path.basename(f):14s} {base + ' sharpTE':44s} thick {100 * st['t'].max():.1f} %  "
              f"camber {100 * cam.min():+.1f} / {100 * cam.max():+.1f} %  chord rot {info['chord_rotation_deg']:+.2f} deg")


if __name__ == "__main__":
    main()
