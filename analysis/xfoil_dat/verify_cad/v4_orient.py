#!/usr/bin/env python3
"""Trace .dat points back to the fan frame (builder's LE/TE/plane) and check orientation physics."""
import json, math, os, sys
import numpy as np
ROOT = "/home/user/fan-impeller-cad"
sys.path.insert(0, ROOT + "/model")
import fanmodel as fm
p = fm.load_params(ROOT + "/deliverables/fan_params.json")
CC = {r["cut"]: r for r in json.load(open(ROOT + "/analysis/xfoil_dat/cad_cuts.json"))["cuts"]}
OMEGA = 1250 * 2 * math.pi / 60
for cut in ["4|5", "1|2", "root"]:
    r = CC[cut]
    dat = np.loadtxt(ROOT + "/" + r["file"], skiprows=1)
    LE3 = np.array(r["leading_edge_3d"]); TE3 = np.array(r["trailing_edge_3d"]); N = np.array(r["plane"]["normal"])
    c = np.linalg.norm(TE3 - LE3); d = (TE3 - LE3) / c
    yv = np.cross(N, d); yv = yv if yv[2] > 0 else -yv
    k0 = int(np.where((dat[:, 0] == 0) & (dat[:, 1] == 0))[0][0])
    U = dat[:k0 + 1]; L = dat[k0:]
    def at(S, x):
        i = int(np.argmin(np.abs(S[:, 0] - x))); return S[i]
    pts = {"TE (1,0), first point": dat[0], "upper x~0.25": at(U, 0.25), "upper x~0.5": at(U, 0.5), "upper x~0.75": at(U, 0.75),
           "LE (0,0)": dat[k0], "lower x~0.5": at(L, 0.5)}
    print("cut", cut, " chord %.2f mm" % c)
    P3 = {}
    for k, q in pts.items():
        P = LE3 + c * (q[0] * d + q[1] * yv)
        P3[k] = P
        print("   %-22s dat (%.4f, %+.4f) -> fan xyz (%7.2f %7.2f %7.2f)  r %.2f  theta %.2f deg" % (
            k, q[0], q[1], *P, math.hypot(P[0], P[1]), math.degrees(math.atan2(P[1], P[0]))))
    # mid-surface normal near mid-chord (blade k=0 WITH azimuth); evaluate at pattern points along the cut
    a = 0.0 if cut == "root" else r["line"]["a"]; b = r["line"]["b"]
    xs = np.linspace(*r["pattern_x_range_mm"], 401); ys = (r["line"]["a_used"]) + b * xs
    ev = fm.blade_eval(p, xs, ys, 0)
    S = ev["S"]; n = ev["n"]
    i = int(np.argmin(np.linalg.norm(S - 0.5 * (P3["upper x~0.5"] + P3["lower x~0.5"]), axis=1)))
    nn = n[i] if (P3["upper x~0.5"] - P3["lower x~0.5"]) @ n[i] > 0 else -n[i]   # normal pointing to the upper face
    th = math.atan2(S[i, 1], S[i, 0]); eth = np.array([-math.sin(th), math.cos(th), 0])
    print("   upper-minus-lower at x 0.5: dz %+.3f mm, |d| %.3f mm; mid-surface normal toward upper face: n_z %+.3f, n_theta %+.3f"
          % ((P3["upper x~0.5"] - P3["lower x~0.5"])[2], np.linalg.norm(P3["upper x~0.5"] - P3["lower x~0.5"]), nn[2], nn @ eth))
    print("   LE z %.2f > TE z %.2f: %s ; LE theta %.1f > TE theta %.1f (LE is the ccw edge): %s" % (
        LE3[2], TE3[2], LE3[2] > TE3[2], math.degrees(math.atan2(LE3[1], LE3[0])), math.degrees(math.atan2(TE3[1], TE3[0])),
        math.atan2(LE3[1], LE3[0]) > math.atan2(TE3[1], TE3[0])))
    rm = r["r_mid_chord_mm"]; U_ = OMEGA * rm * 1e-3
    print("   geometric alpha vs as-built chord = pitch %.2f - atan(va/U) %.2f = %.2f deg (positive -> -Z face is the pressure side)" % (
        r["chord_angle_to_rotation_plane_deg"], math.degrees(math.atan2(3.3, U_)), r["chord_angle_to_rotation_plane_deg"] - math.degrees(math.atan2(3.3, U_))))
