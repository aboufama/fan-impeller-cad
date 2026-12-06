#!/usr/bin/env python3
"""Compare the builder's .dat files with the verifier's independent sections (v2_sections.npz)."""
import json, math, os, sys
import numpy as np
import shapely
from shapely.geometry import LinearRing, LineString, Polygon

ROOT = "/home/user/fan-impeller-cad"
HERE = os.path.join(ROOT, "analysis/xfoil_dat/verify_cad")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "model"))
import fanmodel as fm  # noqa
from v2_geometry import normalise, dat_to_3d  # noqa

Z = np.load(os.path.join(HERE, "v2_sections.npz"))
CC = json.load(open(os.path.join(ROOT, "analysis/xfoil_dat/cad_cuts.json")))
rows = {r["cut"]: r for r in CC["cuts"]}
p = fm.load_params(os.path.join(ROOT, "deliverables/fan_params.json"))
OMEGA = 1250 * 2 * math.pi / 60; VA = 3.3; NU = 1.5e-5


def load_dat(f):
    return np.loadtxt(f, skiprows=1)


def dist_poly(P, ring):
    return shapely.distance(shapely.points(P), LinearRing(ring))


def shape(dat):
    k = int(np.where((dat[:, 0] == 0) & (dat[:, 1] == 0))[0][0])
    U = dat[:k + 1][::-1]; L = dat[k:]
    xg = 0.5 * (1 - np.cos(np.linspace(0, math.pi, 801)))[1:-1]
    yu = np.interp(xg, U[:, 0], U[:, 1]); yl = np.interp(xg, L[:, 0], L[:, 1])
    return xg, yu, yl


def main():
    out = {}
    for cut in ["root", "6|7", "5|6", "4|5", "3|4", "2|3", "1|2"]:
        r = rows[cut]
        f = os.path.join(ROOT, r["file"])
        dat = load_dat(f)
        key = "root@+0.5" if cut == "root" else cut
        loop = Z[key + "_loop"]; N = Z[key + "_N"]; tag = Z[key + "_tag"]
        nz = normalise(loop, N)
        mine2 = np.column_stack([nz["X"], nz["Y"]])
        # 1) shape difference in % chord, both directions (own normalisation of both)
        d1 = dist_poly(dat, mine2)                      # dat points -> my outline
        d2 = dist_poly(mine2[::20], dat[:-1])           # my outline -> dat polyline
        # 2) 3D: dat mapped with MY LE/TE/plane -> distance to my 3D loop (mm)
        P3_mine = dat_to_3d(dat, nz)
        # 3) dat mapped with the BUILDER's frame (LE3, TE3, plane normal from cad_cuts.json)
        LE3 = np.array(r["leading_edge_3d"]); TE3 = np.array(r["trailing_edge_3d"]); Nb = np.array(r["plane"]["normal"])
        c = np.linalg.norm(TE3 - LE3); d = (TE3 - LE3) / c
        yv = np.cross(Nb, d); yv = yv if yv[2] > 0 else -yv
        P3_b = LE3 + c * (dat[:, :1] * d + dat[:, 1:2] * yv)
        # distance from P3_b to my 3D loop (polyline distance, dense)
        cl = np.vstack([loop, loop[:1]])
        from scipy.spatial import cKDTree
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))]
        sd = np.linspace(0, s[-1], 200000)
        Dd = np.column_stack([np.interp(sd, s, cl[:, k]) for k in range(3)])
        tree = cKDTree(Dd)
        db, ib = tree.query(P3_b)
        dm, _ = tree.query(P3_mine)
        # which face do the upper / lower dat points land on (by tag of nearest loop vertex)
        tagd = np.interp(sd, s[:-1], np.arange(len(loop)))   # index along loop
        near_idx = np.round(tagd[ib]).astype(int) % len(loop)
        tags = tag[near_idx]
        k0 = int(np.where((dat[:, 0] == 0) & (dat[:, 1] == 0))[0][0])
        up_tags = tags[:k0 + 1]; lo_tags = tags[k0:]
        upper_mid = (dat[:k0 + 1, 0] > 0.05) & (dat[:k0 + 1, 0] < 0.9)
        lower_mid = (dat[k0:, 0] > 0.05) & (dat[k0:, 0] < 0.9)
        # z of upper vs lower at same x (3D): upper must be the +Z face
        mid = Z[key + "_mid"]
        xg, yu, yl = shape(dat)
        t = yu - yl; cm = 0.5 * (yu + yl)
        # numbers
        Pm = nz["LE"] + nz["chord"] * (0.5 * nz["d"] + np.interp(0.5, xg, cm) * nz["yv"])
        r_mid = float(np.hypot(Pm[0], Pm[1]))
        W = math.hypot(OMEGA * r_mid * 1e-3, VA)
        Re = W * nz["chord"] * 1e-3 / NU
        ch = nz["TE"] - nz["LE"]
        ang = math.degrees(math.asin(abs(ch[2]) / np.linalg.norm(ch)))
        LEth = math.degrees(math.atan2(nz["LE"][1], nz["LE"][0])); TEth = math.degrees(math.atan2(nz["TE"][1], nz["TE"][0]))
        rl = np.hypot(loop[:, 0], loop[:, 1])
        res = dict(
            max_diff_pct_chord_dat_to_mine=float(100 * d1.max()), rms_pct=float(100 * np.sqrt(np.mean(d1 ** 2))),
            x_at_max=dat[int(np.argmax(d1))].tolist(),
            max_diff_pct_chord_mine_to_dat=float(100 * d2.max()),
            max_dist_mm_dat_in_builder_frame_to_my_3d=float(db.max()),
            max_dist_mm_dat_in_my_frame_to_my_3d=float(dm.max()),
            LE_offset_mm=float(np.linalg.norm(LE3 - nz["LE"])), TE_offset_mm=float(np.linalg.norm(TE3 - nz["TE"])),
            plane_angle_deg=float(math.degrees(math.acos(min(1, abs(Nb @ N))))),
            plane_offset_mm=float(abs((np.array(r["plane"]["point"]) - Z[key + "_O"]) @ N)),
            upper_mid_points_on_top_face=float(np.mean(up_tags[upper_mid] == "top")),
            lower_mid_points_on_bot_face=float(np.mean(lo_tags[lower_mid] == "bot")),
            LE_z=float(nz["LE"][2]), TE_z=float(nz["TE"][2]), LE_theta=LEth, TE_theta=TEth,
            chord_mine=nz["chord"], chord_builder=r["chord_mm"],
            t_max_pct_mine_from_dat=float(100 * t.max()), x_tmax=float(xg[np.argmax(t)]), t_builder=r["t_max_pct_chord"],
            camber_absmax_pct=float(100 * cm[np.argmax(np.abs(cm))]), x_cmax=float(xg[np.argmax(np.abs(cm))]),
            camber_builder=r["camber_max_pct_chord"],
            r_mid_mine=r_mid, r_mid_builder=r["r_mid_chord_mm"], Re_mine=Re, Re_builder=r["reynolds"],
            Re_from_builder_numbers=math.hypot(OMEGA * r["r_mid_chord_mm"] * 1e-3, VA) * r["chord_mm"] * 1e-3 / NU,
            chord_angle_mine=ang, chord_angle_builder=r["chord_angle_to_rotation_plane_deg"],
            outline_r=[float(rl.min()), float(rl.max())], outline_r_builder=r["outline_r_range_mm"],
            outline_z=[float(loop[:, 2].min()), float(loop[:, 2].max())], outline_z_builder=r["outline_z_range_mm"])
        out[cut] = res
        print("%-5s diff dat->mine max %.3f%% rms %.3f%% at %s | mine->dat max %.3f%% | 3D builder-frame max %.3f mm, my-frame %.3f mm |"
              " LE off %.3f TE off %.3f mm, plane ang %.2f deg off %.3f mm | up on top %.2f lo on bot %.2f"
              % (cut, res["max_diff_pct_chord_dat_to_mine"], res["rms_pct"], np.round(res["x_at_max"], 4).tolist(),
                 res["max_diff_pct_chord_mine_to_dat"], res["max_dist_mm_dat_in_builder_frame_to_my_3d"],
                 res["max_dist_mm_dat_in_my_frame_to_my_3d"], res["LE_offset_mm"], res["TE_offset_mm"],
                 res["plane_angle_deg"], res["plane_offset_mm"], res["upper_mid_points_on_top_face"],
                 res["lower_mid_points_on_bot_face"]))
        print("      chord %.3f/%.3f  t %.2f/%.2f  camb %+.2f/%+.2f@%.2f  rmid %.2f/%.2f  Re %.0f/%.0f (recalc %.0f)  ang %.2f/%.2f  "
              "LE z %.2f th %.1f TE z %.2f th %.1f  r %s/%s" % (
                  res["chord_mine"], res["chord_builder"], res["t_max_pct_mine_from_dat"], res["t_builder"],
                  res["camber_absmax_pct"], res["camber_builder"], res["x_cmax"], r_mid, r["r_mid_chord_mm"], Re,
                  r["reynolds"], res["Re_from_builder_numbers"], ang, r["chord_angle_to_rotation_plane_deg"],
                  res["LE_z"], LEth, res["TE_z"], TEth, np.round(res["outline_r"], 2).tolist(),
                  np.round(r["outline_r_range_mm"], 2).tolist()))
    json.dump(out, open(os.path.join(HERE, "v3_compare.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
