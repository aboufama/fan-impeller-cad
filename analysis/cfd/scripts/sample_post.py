#!/usr/bin/env python3
"""Turn the raw sampled data of a run (postProcessing/planes, lines; last write time) into tidy CSV files.

  sample_post.py runs/ring_ccw_h077          -> plot_data/<run>_planeY0.csv, _exitplane_{minus,plus}.csv,
                                                _exit_profile_{minus,plus}.csv, _exit_line_*.csv, _axis.csv
planeY0      : velocity / pressure on the plane y = 0.2 mm (x, z in m; U in m/s; p in Pa gauge, = rho * p_kinematic)
exit profile : azimuthal average of the velocity 1 mm outside the ring end (z = -41.1 mm 'minus', z = +6.1 mm 'plus')
               on a polar grid (2 mm x 1 deg); Uz, Ur, Utheta (theta counter-clockwise seen from +Z)
"""
import glob, os, sys
import numpy as np
from scipy.interpolate import griddata

RHO = 1.20
run = sys.argv[1].rstrip("/")
name = os.path.basename(run)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "plot_data")
os.makedirs(out, exist_ok=True)


def latest(sub):
    d = [x for x in glob.glob(os.path.join(run, "postProcessing", sub, "*")) if os.path.isdir(x)]
    return max(d, key=lambda x: float(os.path.basename(x)))


pl = latest("planes")
it = os.path.basename(pl)
load = lambda f: np.loadtxt(os.path.join(pl, f), comments="#")


def plane(tag):
    U = load(f"U_{tag}.raw"); p = load(f"p_{tag}.raw")
    if os.path.exists(os.path.join(pl, f"k_{tag}.raw")):
        k = load(f"k_{tag}.raw"); nut = load(f"nut_{tag}.raw")
    else:                                   # laminar run: no turbulence fields
        k = nut = np.zeros((len(U), 4))
    return np.c_[U, p[:, 3] * RHO, k[:, 3], nut[:, 3]]


hdr = "x_m,y_m,z_m,Ux_ms,Uy_ms,Uz_ms,p_Pa,k_m2s2,nut_m2s"
A = plane("planeY0")
np.savetxt(os.path.join(out, f"{name}_planeY0.csv"), A, delimiter=",", header=hdr, comments="", fmt="%.6g")
if os.path.exists(os.path.join(pl, "U_planeX0.raw")):
    np.savetxt(os.path.join(out, f"{name}_planeX0.csv"), plane("planeX0"), delimiter=",", header=hdr, comments="", fmt="%.6g")
for tag, side in (("planeZexitMinus", "minus"), ("planeZexitPlus", "plus")):
    A = plane(tag)
    np.savetxt(os.path.join(out, f"{name}_exitplane_{side}.csv"), A, delimiter=",", header=hdr, comments="", fmt="%.6g")
    r = np.arange(0.001, 0.200, 0.002); th = np.deg2rad(np.arange(0.5, 360, 1.0))
    R, T = np.meshgrid(r, th, indexing="ij")
    X, Y = R * np.cos(T), R * np.sin(T)
    g = lambda col: griddata(A[:, :2], A[:, col], (X, Y), method="linear")
    Ux, Uy, Uz, P = g(3), g(4), g(5), g(6)
    Ur = Ux * np.cos(T) + Uy * np.sin(T); Ut = -Ux * np.sin(T) + Uy * np.cos(T)
    m = lambda F: np.nanmean(F, axis=1)
    prof = np.c_[r * 1e3, m(Uz), np.nanmin(Uz, axis=1), np.nanmax(Uz, axis=1), m(Ur), m(Ut), m(P)]
    # cumulative volume flow from the axis outwards (uses the azimuthal mean), for a quick check against Q
    q = np.cumsum(np.nan_to_num(prof[:, 1]) * 2 * np.pi * r * 0.002)
    np.savetxt(os.path.join(out, f"{name}_exit_profile_{side}.csv"), np.c_[prof, q], delimiter=",", comments="",
               header="r_mm,Uz_mean_ms,Uz_min_ms,Uz_max_ms,Ur_mean_ms,Utheta_mean_ms,p_mean_Pa,Q_cumulative_m3s", fmt="%.6g")
ln = latest("lines")
for f in sorted(glob.glob(os.path.join(ln, "*_U.xy"))):
    tag = os.path.basename(f)[:-5]
    U = np.loadtxt(f); p = np.loadtxt(f.replace("_U.xy", "_p.xy"))
    np.savetxt(os.path.join(out, f"{name}_{'axis' if tag == 'axis' else 'exit_line_' + tag}.csv"),
               np.c_[U, p[:, 1] * RHO], delimiter=",", comments="", header="coord_m,Ux_ms,Uy_ms,Uz_ms,p_Pa", fmt="%.6g")
print(f"{name}: sampled data of iteration {it} written to {os.path.normpath(out)}")
