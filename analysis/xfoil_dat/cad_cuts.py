#!/usr/bin/env python3
"""XFOIL airfoil files (.dat, Selig order) of the delivered CAD at the seven real saw cuts of the blade.

Run from the repository root:   python3 analysis/xfoil_dat/cad_cuts.py   [--no-xfoil]

Method, per cut (root, 6|7, 5|6, 4|5, 3|4, 2|3, 1|2):
  1. The cut line y = a + b*x (blade-pattern frame of model/fanmodel.py, mm; the six marker lines from
     deliverables/fan_params.json meta.marker_lines_ab, the root cut y = 0) is clipped to the outline the
     CAD was built with (round_rim.smooth_outline grown by build_cad.EDGE['outline_compensation']), and the
     blade mid-surface is evaluated along it (fm.blade_eval, blade k = 0 WITH the global azimuth: that is
     the blade of deliverables/fan.stl spanning theta ~ 10..53 deg).
  2. A least-squares plane is fitted through that 3D curve (SVD); a saw cut is a plane.
  3. deliverables/fan.stl is cut with the plane (trimesh mesh.section); the closed loop that contains the
     mid-surface curve is the blade section.  The same plane rotated by k*60 deg is cut on the other five
     blades and the loops, rotated back, are compared with it.  The exact section of deliverables/fan.step
     (OpenCascade) is used to check the STL section.
  4. The loop is expressed in the plane (2D), smoothed with a periodic smoothing spline (rms tolerance 0.004 mm,
     inside the STL's own deviation from the exact surface; removes the facet kinks), leading edge = high-z end of the pair of
     outline points farthest apart (XFOIL's chord: trailing-edge point to the outline point farthest from it),
     upper surface = the +Z (suction) face.  Normalised to LE (0,0), TE (1,0), resampled with cosine spacing
     in arc length (101 points per surface), written in Selig order with a closed rounded trailing edge
     (the exact as-built section: deliverables/xfoil_dat/cad_asbuilt_roundTE/).
  5. The XFOIL files (deliverables/xfoil_dat/cad_sharp_te/, the primary set): with the as-built closed rounded
     trailing edge XFOIL's viscous solution breaks down (the point farthest from the LE, i.e. XFOIL's TE and
     Kutta point, sits on the upper/aft side of the round of a tail bent down 10-30 deg).  So for every cut a
     sharp-trailing-edge variant is written: thickness tapered linearly to zero over the last 4 thicknesses of
     chord, the mean line continued along its tangent (as analysis/xfoil_b/01_sections.py build_profile), then
     re-normalised.  This rotates the chord (alpha datum) by 0.2-0.7 deg; the rotation and the sharp chord's
     angle to the rotation plane are listed in cad_cuts.json -> cuts[].sharp_te.
  6. XFOIL 6.99 test of every file (LOAD; paneling PANE (160 nodes) and, separately, PPAR N 200; inviscid
     ASEQ -4 12 1; VPAR N 5, VISC Re, ITER 200, ASEQ -4 12 0.5 with PACC); the sharp-TE files also with
     PPAR N 140/180/220/240, and the recovery after a halt (fresh process, and INIT in the same process).
     A README for each folder is generated from the results.

Root cut: the plane through the y = 0 mid-surface curve runs through the hub wall (and through the zone below
the hub's bottom rim that the CAD trims off the blades) over the aft part of the chord, so at y = 0 the
fused solid has no free-standing blade section.  The blade's own face of that saw cut lies on the blade side of
the ~1 mm kerf, i.e. at y = +0.5 mm, where the section is one closed blade loop clear of the hub; the root file
is taken there (it still contains the CAD's 0.5 mm root blend where the blade is within 1 mm of the wall).
Marker-line cuts are taken on the marker lines themselves (their two faces lie 0.5 mm either side; the
difference is reported in cad_cuts.json -> kerf_faces and is negligible).

Outputs: deliverables/xfoil_dat/cad_sharp_te/cut_<name>.dat + README.md (XFOIL files),
         deliverables/xfoil_dat/cad_asbuilt_roundTE/cut_<name>.dat + README.md (exact as-built sections),
         analysis/xfoil_dat/cad_cuts.json, analysis/xfoil_dat/xfoil_test_cad.json, analysis/xfoil_dat/cad_check.png
"""
import json, math, os, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import shapely
import trimesh
from scipy.interpolate import splev, splprep
from scipy.spatial import ConvexHull, cKDTree
from scipy.spatial.distance import pdist, squareform
from shapely.geometry import LinearRing, LineString, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "model"))
sys.path.insert(0, os.path.join(ROOT, "deliverables"))
import fanmodel as fm          # noqa: E402
import cad                     # noqa: E402
import round_rim as rr         # noqa: E402
import build_cad as bc         # noqa: E402

PARAMS = os.path.join(ROOT, "deliverables", "fan_params.json")
STL = os.path.join(ROOT, "deliverables", "fan.stl")
STEP = os.path.join(ROOT, "deliverables", "fan.step")
OUT_DAT = os.path.join(ROOT, "deliverables", "xfoil_dat", "cad_asbuilt_roundTE")
OUT_SHARP = os.path.join(ROOT, "deliverables", "xfoil_dat", "cad_sharp_te")
OLD_DAT = os.path.join(ROOT, "deliverables", "xfoil_dat", "cad")     # earlier name of OUT_DAT (removed)
NAME_MAX = 48                          # XFOIL 6.99 keeps the first 48 characters of the name line
OUT_JSON = os.path.join(HERE, "cad_cuts.json")
OUT_XF = os.path.join(HERE, "xfoil_test_cad.json")
OUT_PNG = os.path.join(HERE, "cad_check.png")
PROFILES = os.path.join(ROOT, "work", "profiles")
PHOTOS = ["03", "04", "06", "07", "08", "09", "10", "11", "12", "13"]

OMEGA = 1250 * 2 * math.pi / 60        # rad/s (130.8997)
VA = 3.3                               # m/s, mean axial speed through the blades (simulation)
NU = 1.5e-5                            # m^2/s
KERF = 1.0                             # mm, saw kerf
ROOT_FACE_SHIFT = 0.5 * KERF           # the root piece's face lies on the blade side of the kerf (y = +0.5)
N_SIDE = 100                           # intervals per surface -> 101 points per surface, 201 in the file
SMOOTH_SIGMA = 0.004                   # mm, rms tolerance of the smoothing spline through the STL section
                                       # (the STL itself deviates up to ~0.027 mm from the exact STEP surface; 4, 10
                                       # and 20 microns made no significant difference to XFOIL's convergence)
NCRIT = 5.0
XFOIL = "/usr/bin/xfoil"
NOFPE = os.path.join(ROOT, "analysis", "xfoil_b", "nofpe.so")
HALF = 0.5                             # a run converging at fewer than half the viscous points fails the test
TAPER_T = 4.0                         # sharp-TE variant: taper over the last TAPER_T thicknesses of chord

CUT_NAMES = ["6|7", "5|6", "4|5", "3|4", "2|3", "1|2"]   # order of meta.marker_lines_ab (hub outward)


# ----------------------------------------------------------------------------------------------------------
# CAD geometry
# ----------------------------------------------------------------------------------------------------------
def load_cad():
    p = fm.load_params(PARAMS)
    blade_noaz = fm.Blade(cad._no_azimuth(p))
    rr.OUTLINE_GROW = bc.EDGE["outline_compensation"]
    c, _, _ = rr.smooth_outline(blade_noaz, n=2000)           # outline of the CAD blade, pattern (x, y) mm
    ab = p["meta"]["marker_lines_ab"]
    cuts = [dict(name="root", a=0.0, b=0.0, shift=ROOT_FACE_SHIFT)]
    for i, nm in enumerate(CUT_NAMES):
        cuts.append(dict(name=nm, a=float(ab[2 * i]), b=float(ab[2 * i + 1]), shift=0.0))
    order = ["root", "6|7", "5|6", "4|5", "3|4", "2|3", "1|2"]
    cuts = sorted(cuts, key=lambda d: order.index(d["name"]))
    return p, Polygon(c), c, cuts


def mid_curve(p, poly, a, b, n=401):
    """Mid-surface of blade 0 (fan frame) along y = a + b x inside the CAD outline."""
    L = LineString([(-300.0, a - 300.0 * b), (300.0, a + 300.0 * b)])
    I = L.intersection(poly)
    segs = [I] if I.geom_type == "LineString" else list(I.geoms)
    seg = max(segs, key=lambda g: g.length)
    xs = np.array(seg.coords)[:, 0]
    x = np.linspace(xs.min(), xs.max(), n)
    y = a + b * x
    ev = fm.blade_eval(p, x, y, k=0)
    return x, y, ev["S"], ev["Sv"]


def fit_plane(S, Sv):
    O = S.mean(axis=0)
    _, _, vt = np.linalg.svd(S - O, full_matrices=False)
    n = vt[2]
    if n @ Sv.mean(axis=0) < 0:          # normal points toward the tip (increasing pattern y)
        n = -n
    d = (S - O) @ n
    return O, n, float(np.sqrt(np.mean(d * d))), float(np.abs(d).max())


def plane_basis(S, n):
    """e1: in-plane, from the high-z end of the mid-curve to the low-z end (leading -> trailing edge);
    e2: in-plane, perpendicular to e1, with a +Z component (toward the +Z face)."""
    hi, lo = (S[0], S[-1]) if S[0, 2] > S[-1, 2] else (S[-1], S[0])
    e1 = lo - hi
    e1 = e1 - (e1 @ n) * n
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1)
    if e2[2] < 0:
        e2 = -e2
    return e1, e2


def to2d(P, O, e1, e2):
    Q = np.asarray(P) - O
    return np.column_stack([Q @ e1, Q @ e2])


def to3d(Q, O, e1, e2):
    Q = np.atleast_2d(Q)
    return O + Q[:, :1] * e1 + Q[:, 1:2] * e2


def rotz(deg):
    t = math.radians(deg)
    return np.array([[math.cos(t), -math.sin(t), 0.0], [math.sin(t), math.cos(t), 0.0], [0.0, 0.0, 1.0]])


def stl_loops(mesh, O, n):
    sec = mesh.section(plane_origin=O, plane_normal=n)
    if sec is None:
        return []
    out = []
    for d in sec.discrete:
        d = np.asarray(d, float)
        if len(d) > 3 and np.linalg.norm(d[0] - d[-1]) < 1e-6:
            d = d[:-1]
        out.append(d)
    return out


def blade_loop(loops3, O, e1, e2, mid2):
    """The section loop that contains the mid-surface curve (smallest such loop)."""
    best = None
    info = []
    for L in loops3:
        L2 = to2d(L, O, e1, e2)
        if len(L2) < 4:
            continue
        P = Polygon(L2)
        if not P.is_valid:
            P = P.buffer(0)
        frac = float(shapely.contains_xy(P, mid2[:, 0], mid2[:, 1]).mean())
        info.append(dict(n_pts=len(L2), area_mm2=float(P.area), frac_mid_inside=frac))
        if frac > 0.97 and (best is None or P.area < best[1].area):
            best = (L2, P)
    return (best[0] if best else None), info


def dedupe_closed(L, tol=2e-3):
    keep = [0]
    for i in range(1, len(L)):
        if np.linalg.norm(L[i] - L[keep[-1]]) > tol:
            keep.append(i)
    L = L[keep]
    if np.linalg.norm(L[-1] - L[0]) <= tol:
        L = L[:-1]
    return L


def ring_dist(P, ring_pts):
    """Distance of points P (n,2) to the closed polyline ring_pts (m,2)."""
    return shapely.distance(shapely.points(P), LinearRing(ring_pts))


def smooth_loop(L2, sigma=SMOOTH_SIGMA, n_dense=24000):
    """Periodic smoothing cubic spline through the STL section loop (mm).  Returns the dense closed curve
    (n_dense, 2, first point not repeated) and the fit residuals."""
    L = dedupe_closed(L2)
    if Polygon(L).exterior.is_ccw is False:
        L = L[::-1]
    cl = np.vstack([L, L[:1]])
    u = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))]
    tck, _ = splprep([cl[:, 0], cl[:, 1]], u=u, per=1, k=3, s=len(cl) * sigma ** 2)
    ud = np.linspace(0.0, u[-1], n_dense + 1)[:-1]
    D = np.array(splev(ud, tck)).T
    res = ring_dist(L, D)
    return D, dict(n_stl_pts=int(len(L)), sigma_mm=sigma, resid_rms_mm=float(np.sqrt(np.mean(res ** 2))),
                   resid_max_mm=float(res.max()))


def diameter_pair(D):
    h = ConvexHull(D)
    H = h.vertices
    dd = squareform(pdist(D[H]))
    i, j = np.unravel_index(dd.argmax(), dd.shape)
    return int(H[i]), int(H[j])


def cos_resample(P, n=N_SIDE):
    """n+1 points along the polyline P (cosine spacing in arc length, ends kept exactly)."""
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = s[-1] * 0.5 * (1 - np.cos(np.linspace(0.0, math.pi, n + 1)))
    Q = np.column_stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])])
    Q[0] = P[0]; Q[-1] = P[-1]
    return Q


def normalise(D, O, e1, e2):
    """Dense closed 2D outline (mm, plane frame) -> chord frame.  Returns dict with upper (TE->LE) and
    lower (LE->TE) dense arcs in x/c, y/c and the geometry of the chord."""
    i, j = diameter_pair(D)
    z = to3d(D[[i, j]], O, e1, e2)[:, 2]
    iLE, iTE = (i, j) if z[0] > z[1] else (j, i)
    LE, TE = D[iLE].copy(), D[iTE].copy()
    c = float(np.linalg.norm(TE - LE))
    d = (TE - LE) / c
    nrm = np.array([-d[1], d[0]])
    if nrm @ np.array([0.0, 1.0]) < 0:      # +y of the airfoil = toward the +Z face (e2 side)
        nrm = -nrm
    X = (D - LE) @ d / c
    Y = (D - LE) @ nrm / c
    n = len(D)
    arcA = np.arange(iTE, iTE + ((iLE - iTE) % n) + 1) % n     # TE -> LE
    arcB = np.arange(iLE, iLE + ((iTE - iLE) % n) + 1) % n     # LE -> TE
    if Y[arcA].mean() > Y[arcB].mean():
        up, lo = arcA, arcB
    else:
        up, lo = arcB[::-1], arcA[::-1]
    U = np.column_stack([X[up], Y[up]]); Lw = np.column_stack([X[lo], Y[lo]])
    U[0] = Lw[-1] = (1.0, 0.0); U[-1] = Lw[0] = (0.0, 0.0)
    return dict(upper=U, lower=Lw, LE2=LE, TE2=TE, chord=c, d=d, nrm=nrm)


def airfoil_coords(upper, lower, n=N_SIDE):
    U = cos_resample(upper, n)
    L = cos_resample(lower, n)
    U[0] = L[-1] = (1.0, 0.0)
    U[-1] = L[0] = (0.0, 0.0)
    return finalize(U, L)


def finalize(U, L):
    """Round to the 6 decimals written to the file and drop the (rare) points whose rounded x does not strictly
    decrease along the upper / increase along the lower surface: on a blunt nose whose flat band is nearly normal
    to the chord the point next to the leading edge can round to x = 0.000000.  LE and TE are always kept."""
    U = np.round(U, 6) + 0.0
    L = np.round(L, 6) + 0.0
    ku = [0]
    for i in range(1, len(U) - 1):
        if U[i, 0] < U[ku[-1], 0] and U[i, 0] > 0.0:
            ku.append(i)
    ku.append(len(U) - 1)
    kl = [0]
    for i in range(1, len(L) - 1):
        if L[i, 0] > L[kl[-1], 0] and L[i, 0] < 1.0:
            kl.append(i)
    kl.append(len(L) - 1)
    return np.vstack([U[ku], L[kl][1:]])


def surfaces(coords):
    """split Selig coords into upper (x ascending) and lower (x ascending)."""
    k = int(np.argmin(np.hypot(coords[:, 0], coords[:, 1])))
    return coords[:k + 1][::-1], coords[k:]


def shape_stats(coords):
    up, lo = surfaces(coords)
    xg = 0.5 * (1 - np.cos(np.linspace(0, math.pi, 801)))[1:-1]
    yu = np.interp(xg, up[:, 0], up[:, 1])
    yl = np.interp(xg, lo[:, 0], lo[:, 1])
    t = yu - yl
    cm = 0.5 * (yu + yl)
    it = int(np.argmax(t)); ip = int(np.argmax(cm)); ineg = int(np.argmin(cm)); ia = int(np.argmax(np.abs(cm)))
    # plate thickness: diameter of the circle inscribed at the mean-line point (normal to the mean line)
    ring = coords[:-1] if np.allclose(coords[0], coords[-1]) else coords
    tp = 2 * ring_dist(np.column_stack([xg, cm]), ring)
    inn = (xg > 0.05) & (xg < 0.95)
    ipm = int(np.argmax(np.where(inn, tp, -1)))
    return dict(xg=xg, yu=yu, yl=yl, t=t, cm=cm,
                t_plate_max=float(tp[ipm]), x_t_plate_max=float(xg[ipm]),
                t_plate_median=float(np.median(tp[(xg > 0.25) & (xg < 0.75)])),
                t_max=float(t[it]), x_t_max=float(xg[it]),
                camber_max=float(cm[ia]), x_camber_max=float(xg[ia]),
                camber_pos=float(cm[ip]), x_camber_pos=float(xg[ip]),
                camber_neg=float(cm[ineg]), x_camber_neg=float(xg[ineg]),
                t_min_interior=float(t.min()))


def check_coords(coords):
    k = int(np.argmin(np.hypot(coords[:, 0], coords[:, 1])))
    up, lo = coords[:k + 1], coords[k:]
    d = np.linalg.norm(np.diff(coords, axis=0), axis=1)
    ring = LinearRing(coords[:-1]) if np.allclose(coords[0], coords[-1]) else LinearRing(coords)
    st = shape_stats(coords)
    inner = (st["xg"] > 1e-3) & (st["xg"] < 1 - 1e-3)
    return dict(n_points=int(len(coords)), n_upper=int(len(up)), n_lower=int(len(lo)),
                first_equals_last=bool(np.allclose(coords[0], coords[-1], atol=0, rtol=0)),
                le_point_count=int(np.sum(np.all(np.abs(coords) < 1e-12, axis=1))),
                upper_x_strictly_decreasing=bool(np.all(np.diff(up[:, 0]) < 0)),
                lower_x_strictly_increasing=bool(np.all(np.diff(lo[:, 0]) > 0)),
                min_point_spacing=float(d.min()), no_consecutive_duplicates=bool(d.min() > 1e-6),
                simple_no_self_intersection=bool(ring.is_simple),
                upper_above_lower=bool(np.all(st["t"][inner] > 0)),
                x_range=[float(coords[:, 0].min()), float(coords[:, 0].max())])


def write_dat(path, name, coords):
    assert len(name) <= NAME_MAX and not name[0].isdigit(), name
    with open(path, "w", newline="\n") as f:
        f.write(name + "\n")
        f.write("\n".join("%.6f %.6f" % (x, y) for x, y in coords))
        f.write("\n")
    # the file as XFOIL will read it (rounded to 6 decimals): no consecutive duplicates after rounding
    back = np.loadtxt(path, skiprows=1)
    d = np.linalg.norm(np.diff(back, axis=0), axis=1)
    assert d.min() > 0, path
    return back


def sharp_te(coords, t_ref=None):
    """Variant with the rounded trailing edge closed to a sharp edge: the thickness (normal to the chord) is
    tapered linearly to zero over the last TAPER_T thicknesses of chord, the mean line being continued along
    its tangent from where the round of the edge begins; then re-normalised to LE (0,0), TE (1,0)."""
    st = shape_stats(coords)
    xg, yu, yl = st["xg"], st["yu"], st["yl"]
    body = (xg > 0.25) & (xg < 0.75)
    t = float(np.median(st["t"][body])) if t_ref is None else t_ref
    xs = 1.0 - TAPER_T * t                   # start of the taper
    xe = 1.0 - 0.8 * t                       # the mean line is measured up to here (clear of the round)
    cm = 0.5 * (yu + yl)
    m = (xg > xe - 2 * t) & (xg <= xe)
    k, c0 = np.polyfit(xg[m], cm[m], 1)
    ycm = np.where(xg <= xe, cm, np.interp(xe, xg, cm) + k * (xg - xe))
    h_s = 0.5 * (np.interp(xs, xg, yu) - np.interp(xs, xg, yl))
    up, lo = surfaces(coords)
    keepu = up[up[:, 0] <= xs]
    keepl = lo[lo[:, 0] <= xs]
    xt = xs + (1 - xs) * 0.5 * (1 - np.cos(np.linspace(0, math.pi, 41)))[1:]
    yc_t = np.interp(xt, xg, ycm, right=np.interp(xe, xg, cm) + k * (1 - xe))
    h_t = h_s * (1 - xt) / (1 - xs)
    yc_s = np.interp(xs, xg, ycm)
    U = np.vstack([keepu, [xs, yc_s + h_s], np.column_stack([xt, yc_t + h_t])])
    L = np.vstack([keepl, [xs, yc_s - h_s], np.column_stack([xt, yc_t - h_t])])
    U[-1] = L[-1] = (1.0, float(yc_t[-1]))
    # re-normalise: TE = sharp tip, LE = outline point farthest from it
    allp = np.vstack([U, L])
    TE = U[-1].copy()
    # dense outline to find the LE precisely
    dense_u = cos_resample(U[::-1], 2000)
    dense_l = cos_resample(L, 2000)
    D = np.vstack([dense_u, dense_l[1:]])
    iLE = int(np.argmax(np.linalg.norm(D - TE, axis=1)))
    LE = D[iLE]
    c = float(np.linalg.norm(TE - LE)); d = (TE - LE) / c; nrm = np.array([-d[1], d[0]])
    X = (D - LE) @ d / c; Y = (D - LE) @ nrm / c
    Uo = np.column_stack([X[:iLE + 1], Y[:iLE + 1]])           # TE -> LE
    Lo = np.column_stack([X[iLE:], Y[iLE:]])                    # LE -> TE
    Uo[0] = Lo[-1] = (1.0, 0.0); Uo[-1] = Lo[0] = (0.0, 0.0)
    orig = np.vstack([U[::-1], L[1:]])                          # the variant in the as-built chord frame
    # how far the variant departs from the as-built outline (in as-built chord units), ahead of / over the taper
    ring = coords[:-1] if np.allclose(coords[0], coords[-1]) else coords
    dev = ring_dist(D, ring)
    fwd = D[:, 0] < xs - 1e-9
    return airfoil_coords(Uo, Lo), dict(t_ref=t, x_taper_start=float(xs), x_meanline_end=float(xe),
                                        te_slope_deg=float(math.degrees(math.atan(k))),
                                        chord_change_frac=float(c - 1.0), te_angle_deg=float(
                                            2 * math.degrees(math.atan(h_s / (1 - xs)))),
                                        # rotation of the sharp chord against the as-built chord, + when the
                                        # sharp TE lies toward the -Z (lower) face, i.e. TE down / nose up:
                                        # alpha(sharp chord) = alpha(as-built chord) + this
                                        chord_rotation_deg=float(-math.degrees(math.atan2(d[1], d[0]))),
                                        le_shift_pct_chord=float(100 * np.linalg.norm(LE)),
                                        te_y_pct_chord=float(100 * TE[1]),
                                        max_dev_from_asbuilt_ahead_of_taper_pct=float(100 * dev[fwd].max()),
                                        max_dev_from_asbuilt_over_taper_pct=float(100 * dev[~fwd].max()),
                                        LE_TE_in_asbuilt_frame=np.array([LE, TE]),
                                        in_original_frame=orig)


# ----------------------------------------------------------------------------------------------------------
# exact STEP section (check of the STL section)
# ----------------------------------------------------------------------------------------------------------
class StepSection:
    def __init__(self, path):
        import cadquery as cq
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
        from OCP.BRepAdaptor import BRepAdaptor_Curve
        from OCP.GCPnts import GCPnts_UniformAbscissa
        from OCP.TopAbs import TopAbs_EDGE
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopoDS import TopoDS
        from OCP.gp import gp_Dir, gp_Pln, gp_Pnt
        self.m = dict(Section=BRepAlgoAPI_Section, Adaptor=BRepAdaptor_Curve, Uniform=GCPnts_UniformAbscissa,
                      EDGE=TopAbs_EDGE, Explorer=TopExp_Explorer, TopoDS=TopoDS, Dir=gp_Dir, Pln=gp_Pln, Pnt=gp_Pnt)
        self.solid = cq.importers.importStep(path).val()

    def points(self, O, n, step=0.01):
        m = self.m
        s = m["Section"](self.solid.wrapped, m["Pln"](m["Pnt"](*map(float, O)), m["Dir"](*map(float, n))))
        s.Build()
        ex = m["Explorer"](s.Shape(), m["EDGE"])
        pts = []
        while ex.More():
            e = m["TopoDS"].Edge_s(ex.Current())
            ad = m["Adaptor"](e)
            g = m["Uniform"](ad, step)
            if g.IsDone():
                for i in range(1, g.NbPoints() + 1):
                    q = ad.Value(g.Parameter(i))
                    pts.append((q.X(), q.Y(), q.Z()))
            ex.Next()
        return np.array(pts).reshape(-1, 3)


# ----------------------------------------------------------------------------------------------------------
# one cut
# ----------------------------------------------------------------------------------------------------------
def section(p, poly, mesh, a, b):
    x, y, S, Sv = mid_curve(p, poly, a, b)
    O, n, rms, dmax = fit_plane(S, Sv)
    e1, e2 = plane_basis(S, n)
    mid2 = to2d(S, O, e1, e2)
    loops = stl_loops(mesh, O, n)
    L2, info = blade_loop(loops, O, e1, e2, mid2)
    return dict(x=x, y=y, S=S, O=O, n=n, rms=rms, dmax=dmax, e1=e1, e2=e2, mid2=mid2, loops=loops,
                loop2=L2, loop_info=info)


def profile_from_section(sec):
    D, sm = smooth_loop(sec["loop2"])
    nz = normalise(D, sec["O"], sec["e1"], sec["e2"])
    coords = airfoil_coords(nz["upper"], nz["lower"])
    return D, sm, nz, coords


def hub_clearance(p, P3):
    """min over points of the distance outside the hub (radial): r - r_wall(z) on the wall, r - r_bottom_rim
    below the bottom rim (where the CAD trims every blade)."""
    zb = p["hub"]["z_bottom"]
    r = np.hypot(P3[:, 0], P3[:, 1])
    z = P3[:, 2]
    rw = fm.hub_outer_radius(p, np.clip(z, zb, 0.0))
    rb = float(fm.hub_outer_radius(p, zb))
    gap = np.where(z >= zb, r - rw, r - rb)
    return gap


def photo_table():
    """Which photo shows which cut, from work/profiles/pNN.json (strip k: hub-side face = cut k|k+1,
    strip 7 hub side = root; tip-side face = cut (k-1)|k; strip 1 has no sawn tip-side face)."""
    def cut_of(strip, edge):
        if not isinstance(strip, int):
            return None
        if edge == "root":
            return "root" if strip == 7 else "%d|%d" % (strip, strip + 1)
        if edge == "tip":
            return None if strip == 1 else "%d|%d" % (strip - 1, strip)
        return None

    rows = []
    for nn in PHOTOS:
        f = os.path.join(PROFILES, "p%s.json" % nn)
        if not os.path.exists(f):
            continue
        d = json.load(open(f))
        s = d["strip"]; e = d["edge_facing_camera"]
        ks, ps = s["most_likely"], float(s["confidence"])
        ev, pe = e["value"], float(e["confidence"])
        other = "tip" if ev == "root" else "root"
        alt_e = e.get("alternative")
        alts = []
        for a in s.get("alternatives_not_excluded", []):
            alts.append(dict(kind="other strip, same edge", strip=a["strip"], edge=ev, p_strip=a["p"],
                             cut=cut_of(a["strip"], ev), p_joint_approx=round(a["p"] * pe, 3)))
        c_other = cut_of(ks, other)
        if alt_e:
            alts.append(dict(kind="other edge of the same strip", strip=ks, edge=alt_e.get("value", other),
                             p_edge=alt_e.get("p"), cut=alt_e.get("cut", c_other),
                             p_joint_approx=round(ps * float(alt_e.get("p", 0)), 3)))
        elif c_other is not None:
            alts.append(dict(kind="other edge of the same strip", strip=ks, edge=other,
                             p_edge=round(1 - pe, 3), p_edge_note="not given in the file; 1 - edge confidence",
                             cut=c_other, p_joint_approx=round(ps * (1 - pe), 3)))
        pj = ps if (ks == 1 and ev == "root") else ps * pe       # strip 1 has no sawn tip-side face
        # marginal probability of each cut: sum over (strip, edge) readings of p(strip) * p(edge) (independence
        # assumed; edge p from the file, else 1 - confidence; strip 1 always shows its hub-side face)
        p_edge = {ev: pe}
        p_edge[alt_e.get("value", other) if alt_e else other] = float(alt_e.get("p", 0)) if alt_e else 1 - pe
        strips = [(ks, ps)] + [(a["strip"], float(a["p"])) for a in s.get("alternatives_not_excluded", [])]
        pc = {}
        for k_s, p_s in strips:
            for ed, p_e in p_edge.items():
                if k_s == 1:
                    p_e = 1.0 if ed == "root" else 0.0
                c_ = cut_of(k_s, ed)
                if c_ is not None and p_s * p_e > 0:
                    pc[c_] = pc.get(c_, 0.0) + p_s * p_e
        pc = {k_: round(v_, 3) for k_, v_ in sorted(pc.items(), key=lambda kv: -kv[1])}
        best = next(iter(pc))
        rows.append(dict(photo=nn, strip=ks, strip_confidence=ps, edge_facing_camera=ev, edge_confidence=pe,
                         cut=cut_of(ks, ev), p_joint_approx=round(pj, 3),
                         p_cut_marginal_approx=pc, most_probable_cut=best,
                         reading_is_most_probable=bool(best == cut_of(ks, ev)), alternatives=alts,
                         note=("strip 1 has only one sawn face (its hub side), so the edge follows from the "
                               "strip" if ks == 1 else ("edge confidence < 0.5: the file calls this reading a weak "
                                                        "prior, not a measurement" if pe < 0.5 else ""))))
    return rows


def photos_for_cut(rows, name):
    """photo_reading_shows_this_cut: photos whose pNN.json reading (strip most_likely + edge_facing_camera value)
    is this cut; most_probable_for: photos for which this cut has the highest marginal probability (it differs
    from the reading for photos 06 and 11, whose edge reading has confidence < 0.5)."""
    main, alt, prob = [], [], []
    for r in rows:
        if r["cut"] == name:
            main.append(dict(photo=r["photo"], strip=r["strip"], strip_confidence=r["strip_confidence"],
                             edge=r["edge_facing_camera"], edge_confidence=r["edge_confidence"],
                             p_joint_approx=r["p_joint_approx"], p_cut_marginal_approx=r["p_cut_marginal_approx"][name],
                             reading_is_most_probable=r["reading_is_most_probable"],
                             alternatives=[dict(cut=a["cut"], kind=a["kind"], p_joint_approx=a["p_joint_approx"])
                                           for a in r["alternatives"]]))
        if r["most_probable_cut"] == name:
            prob.append(dict(photo=r["photo"], p_cut_marginal_approx=r["p_cut_marginal_approx"][name],
                             photo_reading=r["cut"], runner_up=[(k_, v_) for k_, v_ in r["p_cut_marginal_approx"].items()
                                                                 if k_ != name][:1]))
        for a in r["alternatives"]:
            if a["cut"] == name:
                alt.append(dict(photo=r["photo"], as_alternative=a["kind"], strip=a["strip"], edge=a["edge"],
                                p_joint_approx=a["p_joint_approx"], photo_reading=r["cut"]))
    return dict(photo_reading_shows_this_cut=main, most_probable_for=prob, alternative_readings_showing_this_cut=alt)


# ----------------------------------------------------------------------------------------------------------
# XFOIL
# ----------------------------------------------------------------------------------------------------------
ALPHAS_V = np.round(np.arange(-4.0, 12.0001, 0.5), 3)
ALPHAS_I = np.round(np.arange(-4.0, 12.0001, 1.0), 3)


def read_polar(path):
    rows = []
    if not os.path.exists(path):
        return np.zeros((0, 7))
    started = False
    for ln in open(path, errors="replace"):
        if ln.strip().startswith("------"):
            started = True
            continue
        if started and ln.strip():
            try:
                v = [float(t) for t in ln.split()]
            except ValueError:
                continue
            if len(v) >= 7 and all(np.isfinite(v[:7])):
                rows.append(v[:7])
    return np.array(rows).reshape(-1, 7)


PANELING = {"pane": ["PANE", "PPAR", ""],                 # XFOIL default: 160 nodes by curvature (PPAR only lists N)
            "ppar200": ["PPAR", "N 200", "", ""]}          # 200 nodes, accepted
ENSEMBLE = {"ppar%d" % n: ["PPAR", "N %d" % n, "", ""] for n in (140, 180, 220, 240)}   # robustness check only
ALL_PANELING = dict(PANELING, **ENSEMBLE)


def xfoil_run(dat_path, re_, paneling, a_start=-4.0, inviscid=True, timeout_s=150, init_from=()):
    """One XFOIL process: LOAD, paneling, [inviscid ASEQ -4 12 1], VPAR N, VISC Re, ITER 200,
    PACC, ASEQ a_start 12 0.5 [, then for each a in init_from: INIT, ASEQ a 12 0.5].  The process is killed
    after timeout_s (subprocess.run kills it on TimeoutExpired; XFOIL can loop forever on NaN).  Returns
    screen output, polars and status."""
    wd = tempfile.mkdtemp(prefix="xfcad_")
    try:
        shutil.copy(dat_path, os.path.join(wd, "foil.dat"))
        cmds = ["PLOP", "G F", "", "LOAD foil.dat"] + ALL_PANELING[paneling] + ["OPER"]
        if inviscid:
            cmds += ["PACC", "inv.pol", "", "ASEQ -4 12 1", "PACC"]
        cmds += ["VPAR", "N %g" % NCRIT, "", "VISC %.0f" % re_, "ITER 200",
                 "PACC", "visc.pol", "", "ASEQ %g 12 0.5" % a_start]
        for a_ in init_from:
            cmds += ["INIT", "ASEQ %g 12 0.5" % a_]
        cmds += ["PACC", "", "QUIT"]
        env = dict(os.environ)
        env["LD_PRELOAD"] = NOFPE
        env.pop("DISPLAY", None)
        t0 = time.time()
        try:
            pr = subprocess.run([XFOIL], input="\n".join(cmds) + "\n", cwd=wd, env=env, capture_output=True,
                                text=True, errors="replace", timeout=timeout_s)
            out, rc, timed_out = pr.stdout, pr.returncode, False
        except subprocess.TimeoutExpired as ex:
            out = ex.stdout.decode("latin1") if isinstance(ex.stdout, bytes) else (ex.stdout or "")
            rc, timed_out = None, True
        secs = time.time() - t0
        inv = read_polar(os.path.join(wd, "inv.pol"))
        vis = read_polar(os.path.join(wd, "visc.pol"))
    finally:
        shutil.rmtree(wd, ignore_errors=True)
    vout = out.split("visc.pol", 1)[-1]
    tried = [float(v) for v in re.findall(r"a =\s*([-\d.]+)\s+CL", vout)]
    return dict(out=out, vout=vout, inv=inv, vis=vis, timed_out=timed_out, rc=rc, secs=secs,
                last_alpha=(max(tried) if tried else None),
                halted=bool(re.search(r"Sequence halted since previous", vout)),
                n_halts=len(re.findall(r"Sequence halted since previous", vout)),
                init_msgs=re.findall(r"BLs (will be initialized|are assumed)", vout))


def init_resume(dat_path, re_, paneling, timeout_s=150, first=None):
    """The recovery a user can do inside one XFOIL session: after 'Sequence halted', INIT, then ASEQ from the
    next angle to 12 (repeated after each halt).  XFOIL is deterministic, so the run is replayed with the
    INIT segments appended.  Returns None when the strict run does not halt (or hangs: then only a restart
    helps, see 'resumed')."""
    starts = []
    R = first if first is not None else xfoil_run(dat_path, re_, paneling, -4.0, True, timeout_s)
    if not R["halted"] or R["timed_out"]:
        return None
    while R["halted"] and not R["timed_out"] and R["n_halts"] == len(starts) + 1 and R["last_alpha"] is not None \
            and R["last_alpha"] + 0.5 <= 12.0 + 1e-9 and len(starts) < 8:
        starts.append(round(R["last_alpha"] + 0.5, 3))
        R = xfoil_run(dat_path, re_, paneling, -4.0, True, timeout_s, init_from=starts)
    vis = R["vis"]
    conv = sorted(set(a for a in np.round(vis[:, 0], 3).tolist() if any(abs(a - b) < 1e-6 for b in ALPHAS_V)))
    i4 = np.where(np.abs(vis[:, 0] - 4.0) < 1e-6)[0]
    return dict(init_then_aseq_from=starts, converged_fraction=round(len(conv) / len(ALPHAS_V), 3),
                timed_out=R["timed_out"], init_messages=R["init_msgs"],
                cl_at_4deg=(float(vis[i4[0], 1]) if len(i4) else None))


def xfoil_test(dat_path, re_, paneling="pane", timeout_s=150, resume=True, init=False):
    """The XFOIL test of one .dat file (see the module docstring); paneling 'pane' or 'ppar200'.
    Strict result = the single ASEQ -4 12 0.5 as specified.  With resume=True, whenever XFOIL halts
    the sequence (4 consecutive unconverged points) or hangs, a fresh XFOIL process (= fresh boundary
    layer, as INIT) re-issues ASEQ from the next angle to 12; the union is reported as 'resumed'."""
    R = xfoil_run(dat_path, re_, paneling, -4.0, True, timeout_s)
    out, inv, vis, timed_out, rc, secs = R["out"], R["inv"], R["vis"], R["timed_out"], R["rc"], R["secs"]
    resumed = None
    if resume:
        rows = [vis]; restarts = []; last = R["last_alpha"]; stopped = R["halted"] or R["timed_out"]
        while stopped and last is not None and last + 0.5 <= 12.0 + 1e-9 and len(restarts) < 10:
            a0 = round(last + 0.5, 3)
            Rk = xfoil_run(dat_path, re_, paneling, a0, False, timeout_s)
            rows.append(Rk["vis"]); restarts.append(dict(from_alpha=a0, converged=int(len(Rk["vis"])),
                                                         halted=Rk["halted"], timed_out=Rk["timed_out"]))
            secs += Rk["secs"]
            if Rk["last_alpha"] is None or Rk["last_alpha"] <= last:
                break
            last = Rk["last_alpha"]; stopped = Rk["halted"] or Rk["timed_out"]
        allv = np.vstack(rows)
        keep = {}
        for rw in allv:
            k_ = round(float(rw[0]), 3)
            if any(abs(k_ - b) < 1e-6 for b in ALPHAS_V) and k_ not in keep:
                keep[k_] = rw
        A = np.array([keep[k_] for k_ in sorted(keep)]).reshape(-1, 7)
        resumed = dict(restarts=restarts, n_converged=int(len(A)), converged_fraction=round(len(A) / len(ALPHAS_V), 3),
                       failed_alpha=[float(a) for a in ALPHAS_V if round(float(a), 3) not in keep],
                       polar=dict(alpha=A[:, 0].tolist(), cl=A[:, 1].tolist(), cd=A[:, 2].tolist(), cm=A[:, 4].tolist(),
                                  xtr_top=A[:, 5].tolist(), xtr_bot=A[:, 6].tolist()))
        if len(A):
            i4 = np.where(np.abs(A[:, 0] - 4.0) < 1e-6)[0]
            im = int(np.argmax(A[:, 1])); ic = int(np.argmin(A[:, 2]))
            resumed.update(cl_at_4deg=(float(A[i4[0], 1]) if len(i4) else None), cl_max=float(A[im, 1]),
                           alpha_cl_max=float(A[im, 0]), cd_min=float(A[ic, 2]), alpha_cd_min=float(A[ic, 0]))

    def grab(pat, cast=float, txt=None):
        m = re.search(pat, txt if txt is not None else out)
        return cast(m.group(1)) if m else None

    n_in = grab(r"Number of input coordinate points:\s*(\d+)", int)
    loads = n_in is not None
    nodes = re.findall(r"Number of panel nodes\s+(\d+)", out)
    n_nodes = int(nodes[-1]) if nodes else None
    corner = grab(r"Maximum panel corner angle =\s*([-\d.]+)")
    corner_at = re.search(r"Maximum panel corner angle =\s*[-\d.]+\s+at\s+i,x,y\s+=\s+(\d+)\s+([-\d.]+)\s+([-\d.]+)", out)
    te_kind = ("sharp" if "Sharp trailing edge" in out else ("blunt" if "Blunt trailing edge" in out else None))
    load_summary = {}
    for key, pat in (("max_thickness", r"Max thickness =\s*([-\d.]+)"), ("x_max_thickness", r"Max thickness =\s*[-\d.]+\s+at x =\s*([-\d.]+)"),
                     ("max_camber", r"Max camber\s+=\s*([-\d.]+)"), ("x_max_camber", r"Max camber\s+=\s*[-\d.]+\s+at x =\s*([-\d.]+)"),
                     ("chord", r"Chord =\s*([-\d.]+)")):
        load_summary[key] = grab(pat)
    m = re.search(r"LE\s+x,y\s+=\s+([-\d.]+)\s+([-\d.]+)", out)
    if m:
        load_summary["LE_xy"] = [float(m.group(1)), float(m.group(2))]
    m = re.search(r"TE\s+x,y\s+=\s+([-\d.]+)\s+([-\d.]+)", out)
    if m:
        load_summary["TE_xy"] = [float(m.group(1)), float(m.group(2))]
    m = re.search(r"(Counterclockwise|Clockwise) ordering", out)
    load_summary["ordering"] = m.group(1) if m else None
    def flagged(txt):
        w = []
        for ln in txt.splitlines():
            s_ = ln.strip()
            if s_ and re.search(r"warn|error|\?\?|not found|cannot|bad|too |negative|corner", s_, re.I) and \
                    "xfoil.def" not in s_ and "Maximum panel corner angle" not in s_ and "Change what" not in s_:
                w.append(s_)
        return sorted(set(w), key=w.index)
    k_oper = out.find(".OPER")
    warn = flagged(out[:k_oper] if k_oper > 0 else out)         # LOAD and paneling
    solver_msgs = flagged(R["vout"])                            # viscous solution (BL messages)
    vout = R["vout"]                                          # screen output of the viscous sequence
    n_added = vout.count("Point added to stored polar")
    n_fail_visc = len(re.findall(r"VISCAL:\s+Convergence failed", vout))
    halted = re.search(r"Sequence halted since previous\s+(\d+)\s+points did not converge", vout)
    n_nan = len(re.findall(r"Res =\s+NaN|CD =\s+NaN", vout))
    conv_alpha = sorted(set(np.round(vis[:, 0], 3).tolist())) if len(vis) else []
    conv_in_range = [a for a in conv_alpha if any(abs(a - b) < 1e-6 for b in ALPHAS_V)]
    frac = len(conv_in_range) / len(ALPHAS_V)
    res = dict(file=os.path.relpath(dat_path, ROOT), paneling=paneling, reynolds=float(round(re_)), ncrit=NCRIT,
               loads=bool(loads),
               n_input_points=n_in, panel_nodes=n_nodes, te=te_kind, max_panel_corner_angle_deg=corner,
               max_corner_at=(dict(i=int(corner_at.group(1)), x=float(corner_at.group(2)), y=float(corner_at.group(3)))
                              if corner_at else None),
               load_summary=load_summary, warnings=warn[:30], solver_messages=solver_msgs[:10],
               timed_out=timed_out, return_code=rc,
               seconds=round(secs, 1),
               inviscid=dict(n_converged=int(len(inv)), alpha=inv[:, 0].tolist(), cl=inv[:, 1].tolist(),
                             cm=inv[:, 4].tolist(),
                             cl_alpha_per_deg=(float(np.polyfit(inv[:, 0], inv[:, 1], 1)[0]) if len(inv) > 2 else None),
                             alpha_zero_lift_deg=(float(-np.polyfit(inv[:, 0], inv[:, 1], 1)[1] /
                                                        np.polyfit(inv[:, 0], inv[:, 1], 1)[0]) if len(inv) > 2 else None)),
               viscous=dict(n_requested=int(len(ALPHAS_V)), n_converged=len(conv_in_range),
                            converged_fraction=round(frac, 3), n_points_added_screen=n_added,
                            n_viscal_failed_screen=n_fail_visc, nan_messages=n_nan,
                            sequence_halted=(("XFOIL halted ASEQ after %s consecutive unconverged points" % halted.group(1))
                                             if halted else None),
                            failed_alpha=[float(a) for a in ALPHAS_V if not any(abs(a - b) < 1e-6 for b in conv_in_range)],
                            polar=dict(alpha=vis[:, 0].tolist(), cl=vis[:, 1].tolist(), cd=vis[:, 2].tolist(),
                                       cdp=vis[:, 3].tolist(), cm=vis[:, 4].tolist(), xtr_top=vis[:, 5].tolist(),
                                       xtr_bot=vis[:, 6].tolist())))
    v = res["viscous"]
    if len(vis):
        i4 = np.where(np.abs(vis[:, 0] - 4.0) < 1e-6)[0]
        v["cl_at_4deg"] = float(vis[i4[0], 1]) if len(i4) else None
        im = int(np.argmax(vis[:, 1]))
        v["cl_max"] = float(vis[im, 1]); v["alpha_cl_max"] = float(vis[im, 0])
        v["cl_max_at_end_of_range"] = bool(abs(vis[im, 0] - vis[:, 0].max()) < 1e-6)
        ic = int(np.argmin(vis[:, 2]))
        v["cd_min"] = float(vis[ic, 2]); v["alpha_cd_min"] = float(vis[ic, 0])
        ld = vis[:, 1] / vis[:, 2]
        il = int(np.argmax(ld))
        v["ld_max"] = float(ld[il]); v["alpha_ld_max"] = float(vis[il, 0])
    else:
        v.update(cl_at_4deg=None, cl_max=None, alpha_cl_max=None, cd_min=None, alpha_cd_min=None)
    res["resumed"] = resumed
    res["init_resume"] = init_resume(dat_path, re_, paneling, timeout_s, first=R) if init else None
    return res


# ----------------------------------------------------------------------------------------------------------
def main():
    run_xfoil = "--no-xfoil" not in sys.argv
    if os.path.isdir(OLD_DAT):                      # the as-built files used to be in xfoil_dat/cad/
        for f_ in os.listdir(OLD_DAT):
            if f_.endswith(".dat"):
                os.remove(os.path.join(OLD_DAT, f_))
        if not os.listdir(OLD_DAT):
            os.rmdir(OLD_DAT)
    os.makedirs(OUT_DAT, exist_ok=True)
    os.makedirs(OUT_SHARP, exist_ok=True)
    p, poly, outline_xy, cuts = load_cad()
    blade = fm.Blade(p)
    mesh = trimesh.load(STL)
    try:
        step = StepSection(STEP)
    except Exception as exc:                                       # noqa: BLE001
        step = None
        print("STEP check skipped:", exc)
    photos = photo_table()
    table = []
    figdata = []
    for cut in cuts:
        name, a, b, shift = cut["name"], cut["a"], cut["b"], cut["shift"]
        a_used = a + shift
        sec = section(p, poly, mesh, a_used, b)
        if sec["loop2"] is None:
            raise RuntimeError("no closed blade loop for cut %s" % name)
        D, sm, nz, coords = profile_from_section(sec)
        O, n, e1, e2 = sec["O"], sec["n"], sec["e1"], sec["e2"]
        c = nz["chord"]
        st = shape_stats(coords)
        chk = check_coords(coords)
        LE3 = to3d(nz["LE2"], O, e1, e2)[0]; TE3 = to3d(nz["TE2"], O, e1, e2)[0]
        chord3 = TE3 - LE3
        ang = math.degrees(math.asin(abs(chord3[2]) / np.linalg.norm(chord3)))
        # 3D points of the outline and of the mean line at mid-chord
        loop3 = to3d(D, O, e1, e2)
        r_loop = np.hypot(loop3[:, 0], loop3[:, 1])
        r_mid_curve = np.hypot(sec["S"][:, 0], sec["S"][:, 1])
        ycm = float(np.interp(0.5, st["xg"], st["cm"]))
        Pm2 = nz["LE2"] + c * (0.5 * nz["d"] + ycm * nz["nrm"])
        Pm3 = to3d(Pm2, O, e1, e2)[0]
        r_mid = float(np.hypot(Pm3[0], Pm3[1]))
        Cm3 = 0.5 * (LE3 + TE3)
        U = OMEGA * r_mid * 1e-3
        W = math.hypot(U, VA)
        Re = W * c * 1e-3 / NU
        # six blades
        six = []
        for k in range(1, 6):
            R = rotz(60.0 * k)
            loops_k = stl_loops(mesh, O @ R.T, n @ R.T)
            back = [Lk @ R for Lk in loops_k]                     # rotate back onto blade 0
            Lk2, _ = blade_loop(back, O, e1, e2, sec["mid2"])
            if Lk2 is None:
                six.append(dict(blade=k, found=False))
                continue
            Lk2 = dedupe_closed(Lk2)
            L0 = dedupe_closed(sec["loop2"])
            d1 = ring_dist(Lk2, L0); d2 = ring_dist(L0, Lk2)
            six.append(dict(blade=k, rotation_deg=60.0 * k, found=True,
                            max_dev_mm=float(max(d1.max(), d2.max())), rms_dev_mm=float(np.sqrt(np.mean(np.r_[d1, d2] ** 2))),
                            area_diff_mm2=float(Polygon(Lk2).area - Polygon(L0).area)))
        # STEP check
        stepchk = None
        if step is not None:
            Pst = step.points(O, n)
            P2 = to2d(Pst, O, e1, e2)
            near = shapely.contains_xy(Polygon(sec["loop2"]).buffer(0.3), P2[:, 0], P2[:, 1])
            P2 = P2[near]
            if len(P2):
                dat_mm = nz["LE2"] + c * (coords[:, :1] * nz["d"] + coords[:, 1:2] * nz["nrm"])
                tree = cKDTree(P2)
                dd, _ = tree.query(dat_mm)
                d_stl = ring_dist(P2, dedupe_closed(sec["loop2"]))
                d_smooth = ring_dist(P2, D)
                stepchk = dict(n_step_pts=int(len(P2)), stl_section_vs_step_max_mm=float(d_stl.max()),
                               stl_section_vs_step_mean_mm=float(d_stl.mean()),
                               smoothed_outline_vs_step_max_mm=float(d_smooth.max()),
                               smoothed_outline_vs_step_mean_mm=float(d_smooth.mean()),
                               dat_points_vs_step_max_mm=float(dd.max()))
        # root: what the y = 0 plane does, and the clearance of the used section to the hub
        extra = {}
        if name == "root":
            sec0 = section(p, poly, mesh, a, b)
            gap0 = hub_clearance(p, sec0["S"])
            inside = [li for li in sec0["loop_info"] if li["frac_mid_inside"] > 0]
            extra["at_y0"] = dict(
                plane_point=sec0["O"].tolist(), plane_normal=sec0["n"].tolist(), planarity_rms_mm=sec0["rms"],
                loops_holding_mid_curve=inside,
                mid_curve_fraction_inside_hub_or_trimmed=float(np.mean(gap0 < 0)),
                mid_curve_min_clearance_mm=float(gap0.min()),
                mid_curve_x_inside_hub=[float(sec0["x"][gap0 < 0].min()), float(sec0["x"][gap0 < 0].max())] if np.any(gap0 < 0) else None,
                verdict=("no free-standing blade section: the y = 0 plane runs through the hub wall and the "
                         "trimmed zone below the bottom rim over the aft part of the chord; the section of the "
                         "fused solid splits into a piece merged with the hub wall and a separate tail piece"))
            gap_used = hub_clearance(p, loop3)
            gap_mid = hub_clearance(p, sec["S"])
            xc_mid = ((to2d(sec["S"], O, e1, e2) - nz["LE2"]) @ nz["d"]) / c       # chord position of the mid-curve
            aft = xc_mid >= 0.5
            near = gap_mid < 1.0
            extra["used_section"] = dict(
                y_shift_mm=shift, reason="blade-side face of the ~1 mm root saw kerf (y = +KERF/2)",
                outline_min_clearance_to_hub_mm=float(gap_used.min()),
                mid_curve_min_clearance_to_hub_mm=float(gap_mid.min()),
                mid_curve_clearance_to_hub_aft_half_mm=[float(gap_mid[aft].min()), float(gap_mid[aft].max())],
                x_c_range_mid_curve_within_1mm_of_hub=([float(xc_mid[near].min()), float(xc_mid[near].max())]
                                                       if np.any(near) else None),
                clearance_definition="radial distance outside the hub wall (below the bottom rim: outside the rim "
                                     "radius, where the CAD trims the blades); mid-surface = blade centre plane",
                root_blend_note=("the CAD flares each blade face by up to 0.5 mm where the mid-surface is within 1 mm "
                                 "of the hub wall (root blend); at y = +0.5 that zone is part of this section"))
            # for reference only (no file): the first plane clear of the root blend
            for yb in np.arange(0.75, 3.01, 0.25):
                sb = section(p, poly, mesh, float(yb), 0.0)
                if hub_clearance(p, sb["S"]).min() > 1.0 + 1e-3:
                    break
            Db, _, nzb, cb = profile_from_section(sb)
            stb = shape_stats(cb)
            extra["blend_free_reference"] = dict(
                y_mm=float(yb), chord_mm=nzb["chord"], t_plate_max_mm=stb["t_plate_max"] * nzb["chord"],
                t_plate_median_mm=stb["t_plate_median"] * nzb["chord"], t_max_pct=100 * stb["t_max"],
                camber_max_pct=100 * stb["camber_max"], x_camber_max=stb["x_camber_max"],
                note="first plane (0.25 mm steps) whose mid-surface curve is > 1 mm from the hub wall; no file written")
            figdata_root0 = sec0
        else:
            figdata_root0 = None
        # kerf: the two faces of a marker cut (0.5 mm either side of the line)
        kerf = None
        if name != "root":
            kerf = {}
            k_tip, k_hub = name.split("|")
            for side, da in (("strip %s face (y = a + 0.5)" % k_tip, +0.5 * KERF),
                             ("strip %s face (y = a - 0.5)" % k_hub, -0.5 * KERF)):
                sk = section(p, poly, mesh, a + da, b)
                Dk, _, nzk, ck = profile_from_section(sk)
                sk_st = shape_stats(ck)
                kerf[side] = dict(chord_mm=nzk["chord"], t_max_pct=100 * sk_st["t_max"],
                                  t_plate_median_mm=sk_st["t_plate_median"] * nzk["chord"],
                                  camber_max_pct=100 * sk_st["camber_max"],
                                  max_dy_vs_line_pct_chord=float(100 * max(np.abs(sk_st["yu"] - st["yu"]).max(),
                                                                           np.abs(sk_st["yl"] - st["yl"]).max())))
        # write: as-built (rounded TE) and the sharp-TE XFOIL file
        rlo, rhi = int(round(r_mid_curve.min())), int(round(r_mid_curve.max()))
        fname = "cut_%s.dat" % ("root" if name == "root" else name.replace("|", "-"))
        if name == "root":     # XFOIL keeps 48 characters: no room for the radius range next to the y shift
            base = "Fan blade cut root y+%gmm CAD+blend" % shift
        else:
            base = "Fan blade cut %s r%d-%dmm CAD" % (name, rlo, rhi)
        title = base + " roundTE"
        path = os.path.join(OUT_DAT, fname)
        write_dat(path, title, coords)
        sc, sinfo = sharp_te(coords)
        s_title = base + " sharpTE"
        s_path = os.path.join(OUT_SHARP, fname)
        write_dat(s_path, s_title, sc)
        sst = shape_stats(sc)
        s_orig = sinfo.pop("in_original_frame")
        sLT = sinfo.pop("LE_TE_in_asbuilt_frame")                     # as-built chord frame (x/c, y/c)
        sLT3 = to3d(nz["LE2"] + c * (sLT[:, :1] * nz["d"] + sLT[:, 1:2] * nz["nrm"]), O, e1, e2)
        s_ch3 = sLT3[1] - sLT3[0]
        s_ang = math.degrees(math.asin(abs(s_ch3[2]) / np.linalg.norm(s_ch3)))
        sharp_row = dict(
            file=os.path.relpath(s_path, ROOT), name_line=s_title,
            chord_mm=c * (1 + sinfo["chord_change_frac"]),
            chord_rotation_vs_asbuilt_deg=sinfo["chord_rotation_deg"],
            chord_rotation_sign=("+ = the sharp TE lies toward the -Z (lower, pressure) face of the as-built chord, "
                                 "i.e. TE down / nose up: alpha against the sharp chord = alpha against the as-built "
                                 "chord + chord_rotation_vs_asbuilt_deg"),
            chord_angle_to_rotation_plane_deg=s_ang,
            chord_angle_check_deg=ang + sinfo["chord_rotation_deg"],
            le_shift_pct_chord=sinfo["le_shift_pct_chord"],
            max_dev_from_asbuilt_ahead_of_taper_pct_chord=sinfo["max_dev_from_asbuilt_ahead_of_taper_pct"],
            max_dev_from_asbuilt_over_taper_pct_chord=sinfo["max_dev_from_asbuilt_over_taper_pct"],
            t_max_pct_chord=100 * sst["t_max"], x_t_max=sst["x_t_max"], t_plate_max_pct_chord=100 * sst["t_plate_max"],
            camber_max_pct_chord=100 * sst["camber_max"], x_camber_max=sst["x_camber_max"],
            camber_change_vs_asbuilt_pct_chord=100 * (sst["camber_max"] - st["camber_max"]),
            construction=dict((k_, v_) for k_, v_ in sinfo.items() if k_ not in ("chord_rotation_deg",)),
            construction_note=("thickness (normal to the as-built chord) tapered linearly to zero from x_taper_start "
                               "(TAPER_T = %.0f plate thicknesses from the TE) to the TE, the mean line continued along "
                               "its tangent from x_meanline_end (clear of the round); then re-normalised to the new TE "
                               "and the outline point farthest from it" % TAPER_T),
            dat_checks=check_coords(sc))
        row = dict(
            cut=name, file=os.path.relpath(path, ROOT), name_line=title,
            file_note="exact as-built section with the closed rounded TE; the XFOIL file is sharp_te.file",
            xfoil_file=os.path.relpath(s_path, ROOT),
            line=dict(a=a, b=b, equation="y = a + b*x (blade-pattern frame, mm)",
                      a_used=a_used, y_shift_used_mm=shift),
            pattern_x_range_mm=[float(sec["x"].min()), float(sec["x"].max())],
            plane=dict(point=O.tolist(), normal=n.tolist(), planarity_rms_mm=sec["rms"], planarity_max_mm=sec["dmax"],
                       in_plane_axes=dict(e1_le_to_te=e1.tolist(), e2_toward_plusZ=e2.tolist())),
            mid_surface_curve=dict(arc_mm=float(np.sum(np.linalg.norm(np.diff(sec["S"], axis=0), axis=1))),
                                   r_range_mm=[float(r_mid_curve.min()), float(r_mid_curve.max())],
                                   z_range_mm=[float(sec["S"][:, 2].min()), float(sec["S"][:, 2].max())]),
            outline_r_range_mm=[float(r_loop.min()), float(r_loop.max())],
            outline_z_range_mm=[float(loop3[:, 2].min()), float(loop3[:, 2].max())],
            r_mid_chord_mm=r_mid, r_mid_chord_definition="radius of the mean-line point at x/c = 0.5",
            r_chord_midpoint_mm=float(np.hypot(Cm3[0], Cm3[1])),
            leading_edge_3d=LE3.tolist(), trailing_edge_3d=TE3.tolist(),
            le_theta_deg=float(math.degrees(math.atan2(LE3[1], LE3[0]))),
            te_theta_deg=float(math.degrees(math.atan2(TE3[1], TE3[0]))),
            chord_mm=c,
            t_max_mm=st["t_max"] * c, t_max_pct_chord=100 * st["t_max"], x_t_max=st["x_t_max"],
            thickness_definition="upper minus lower surface at equal x/c (normal to the chord, as XFOIL); it is "
                                 "inflated where the profile slopes steeply (the bent-down tail), see t_plate_*",
            t_plate_max_mm=st["t_plate_max"] * c, t_plate_max_pct_chord=100 * st["t_plate_max"],
            x_t_plate_max=st["x_t_plate_max"], t_plate_median_25_75_mm=st["t_plate_median"] * c,
            t_plate_definition="diameter of the circle inscribed at the mean-line point (thickness normal to the "
                               "mean line), max over 5-95 % chord; median over 25-75 % chord",
            cad_nominal_thickness_mm=float(blade.thickness(sec["y"]).mean()),
            camber_max_pct_chord=100 * st["camber_max"], x_camber_max=st["x_camber_max"],
            camber_pos_max_pct=100 * st["camber_pos"], x_camber_pos=st["x_camber_pos"],
            camber_neg_min_pct=100 * st["camber_neg"], x_camber_neg=st["x_camber_neg"],
            camber_definition="mean of upper and lower surface at equal x/c, + toward the +Z (suction) face; "
                              "camber_max = the extreme of largest magnitude (signed)",
            chord_angle_to_rotation_plane_deg=ang,
            omega_r_mid_ms=U, W_ms=W, reynolds=Re,
            smoothing=sm, step_check=stepchk, six_blade_check=six,
            six_blade_max_dev_mm=max((s["max_dev_mm"] for s in six if s.get("found")), default=None),
            stl_loops_in_plane=sec["loop_info"], dat_checks=chk, kerf_faces=kerf,
            sharp_te=sharp_row, photos=photos_for_cut(photos, name), **extra)
        table.append(row)
        figdata.append(dict(row=row, D=D, nz=nz, coords=coords, sec=sec, root0=figdata_root0,
                            sharp=dict(coords=sc, orig=s_orig, LT=sLT)))
        print("%-5s c=%6.2f mm t=%5.2f%% (%.2f mm) camb=%+5.2f%%@%.2f angle=%5.1f r=%5.1f..%5.1f rmid=%5.1f Re=%6.0f "
              "plane rms=%.4f six=%.3f step=%s smooth=%.4f checks=%s" % (
                  name, c, 100 * st["t_max"], st["t_max"] * c, 100 * st["camber_max"], st["x_camber_max"], ang,
                  r_loop.min(), r_loop.max(), r_mid, Re, sec["rms"], row["six_blade_max_dev_mm"] or -1,
                  ("%.4f" % stepchk["smoothed_outline_vs_step_max_mm"]) if stepchk else "-", sm["resid_max_mm"],
                  all(v for k_, v in chk.items() if isinstance(v, bool))), flush=True)

    meta = dict(
        units="mm, degrees, SI for speeds and Reynolds number",
        source=dict(stl="deliverables/fan.stl (primary: sectioned with trimesh)", step="deliverables/fan.step (exact OCC section, check only)",
                    params="deliverables/fan_params.json", outline="round_rim.smooth_outline, OUTLINE_GROW = build_cad.EDGE['outline_compensation'] = %.2f mm" % bc.EDGE["outline_compensation"]),
        blade_mapping=("pattern frame -> fan frame: fm.blade_eval(p, x, y, k=0) WITH the global azimuth %.3f deg = the blade of "
                       "fan.stl spanning theta ~ 10..53 deg; checked: the section loop of that blade contains the mid-surface "
                       "curve for every cut" % math.degrees(blade.azimuth)),
        conventions=dict(frame="Z = rotation axis, +Z out of the closed hub face; rotation counter-clockwise seen from +Z",
                         leading_edge="high-z end of the section (counter-clockwise, raised edge)",
                         upper_surface="the +Z face (suction side)",
                         chord="trailing-edge point to the outline point farthest from it (the pair of outline points farthest apart)",
                         dat_order="Selig: TE -> upper surface -> LE (0,0) -> lower surface -> TE; first point = last point = (1,0)"),
        files=dict(xfoil="deliverables/xfoil_dat/cad_sharp_te/ (cuts[].xfoil_file = cuts[].sharp_te.file): sharp-TE "
                         "variant, the files to run XFOIL on; its numbers are in cuts[].sharp_te",
                   as_built="deliverables/xfoil_dat/cad_asbuilt_roundTE/ (cuts[].file): exact as-built section with the "
                            "closed rounded TE; all other per-cut numbers refer to it. Not for viscous XFOIL (see "
                            "xfoil_test_cad.json)",
                   name_line_limit="XFOIL 6.99 keeps the first %d characters of the name line" % NAME_MAX),
        sharp_te_effect=("the TE treatment is a modelling choice, not a cosmetic closure: it rotates the chord (alpha datum) "
                         "by cuts[].sharp_te.chord_rotation_vs_asbuilt_deg, reshapes the last 12-25 %% of the chord "
                         "(max_dev_from_asbuilt_over_taper_pct_chord) and raises the max camber; with it XFOIL's inviscid "
                         "zero-lift angle moves by several degrees against the rounded file (xfoil_test_cad.json summary)"),
        reynolds=dict(definition="Re = W c / nu, W = sqrt((omega r_mid)^2 + va^2)", omega_rad_s=OMEGA, rpm=1250, va_ms=VA, nu_m2s=NU),
        resampling=("cosine spacing in arc length, %d points per surface (%d in the file); coordinates rounded to 6 decimals, "
                    "and a point whose rounded x would not strictly progress (only next to a blunt leading edge) is dropped"
                    % (N_SIDE + 1, 2 * N_SIDE + 1)),
        smoothing="periodic smoothing cubic spline through the STL section points, rms tolerance %.3f mm" % SMOOTH_SIGMA,
        kerf=("saw kerf ~%.1f mm: the two faces of a marker cut lie 0.5 mm either side of the line; the files are taken on the "
              "line itself (difference listed per cut in kerf_faces). The root file is taken at y = +0.5 mm, the blade-side "
              "face of the root kerf, because the y = 0 plane runs through the hub (see cut 'root' -> at_y0)." % KERF),
        photo_mapping=("work/profiles/pNN.json: strip k + edge 'root' (hub side) = cut k|k+1 (strip 7: the root cut); edge 'tip' = "
                       "cut (k-1)|k. p_joint_approx = strip confidence x edge confidence (independence assumed, rough). "
                       "p_cut_marginal_approx = the sum of p(strip) x p(edge) over all readings giving that cut (the "
                       "two faces of one cut belong to different strips). cuts[].photos.photo_reading_shows_this_cut "
                       "lists the photos whose pNN.json reading (strip most_likely + edge value) is this cut; "
                       "most_probable_for lists the photos for which this cut has the highest marginal probability. "
                       + "Reading clearly less probable than another cut: " + "; ".join(
                           "photo %s: reading %s (p %.2f), but %s (p %.2f; edge confidence %.2f)"
                           % (r["photo"], r["cut"], r["p_cut_marginal_approx"].get(r["cut"], 0),
                              r["most_probable_cut"], r["p_cut_marginal_approx"][r["most_probable_cut"]],
                              r["edge_confidence"]) for r in photos if not r["reading_is_most_probable"] and
                           r["p_cut_marginal_approx"][r["most_probable_cut"]] - r["p_cut_marginal_approx"].get(r["cut"], 0) >= 0.05)
                       + "; near ties (runner-up within 0.05): " + (", ".join(
                           "photo %s (%s)" % (r["photo"], " vs ".join("%s %.2f" % kv for kv in list(r["p_cut_marginal_approx"].items())[:2]))
                           for r in photos if len(r["p_cut_marginal_approx"]) > 1 and
                           list(r["p_cut_marginal_approx"].values())[0] - list(r["p_cut_marginal_approx"].values())[1] < 0.05) or "none")
                       + ". Photos 03+04 show the same face, 12+13 show the same face."),
        photos=photos)
    json.dump(dict(meta=meta, cuts=table), open(OUT_JSON, "w"), indent=1)
    print("wrote", os.path.relpath(OUT_JSON, ROOT))

    # ------------------------------------------------------------------ XFOIL
    if not run_xfoil:
        print("--no-xfoil: xfoil_test_cad.json and the READMEs were not rewritten")
        make_figure(figdata, None)
        return
    modes = list(PANELING)
    NW = min(4, os.cpu_count() or 1)

    def run_all(jobs, modes_, init):
        flat = [(name, f, re_, m) for (name, f, re_) in jobs for m in modes_]
        with ThreadPoolExecutor(max_workers=NW) as ex:
            rs = list(ex.map(lambda j: xfoil_test(j[1], j[2], j[3], init=init), flat))
        out = {}
        for (name, f, re_, m), r in zip(flat, rs):
            out.setdefault(name, {})[m] = r
        return out

    def frac(r):
        return r["viscous"]["converged_fraction"] if r["loads"] else 0.0

    jobs_r = [(r["cut"], os.path.join(ROOT, r["file"]), r["reynolds"]) for r in table]
    jobs_s = [(r["cut"], os.path.join(ROOT, r["xfoil_file"]), r["reynolds"]) for r in table]
    res_r = run_all(jobs_r, modes, False)
    res_s = run_all(jobs_s, list(ALL_PANELING), True)       # the XFOIL files: both test panelings + 4 more
    tests = {}
    for row in table:
        nm_ = row["cut"]
        tests[nm_] = dict(rounded_te=res_r[nm_], sharp_te={m: res_s[nm_][m] for m in modes},
                          sharp_te_more_panelings={m: res_s[nm_][m] for m in ENSEMBLE},
                          sharp_te_geometry="cad_cuts.json -> cuts[cut=%s].sharp_te" % nm_)

    def brief(r):
        v = r["viscous"]; rz = r["resumed"] or {}; ir = r.get("init_resume") or {}
        return dict(loads=r["loads"], n_input_points=r["n_input_points"], panel_nodes=r["panel_nodes"],
                    warnings=len(r["warnings"]), converged_fraction=v["converged_fraction"],
                    cl_at_4deg=v.get("cl_at_4deg"), cl_max=v.get("cl_max"), alpha_cl_max=v.get("alpha_cl_max"),
                    cd_min=v.get("cd_min"), halted=bool(v.get("sequence_halted")), timed_out=r["timed_out"],
                    alpha_zero_lift_inviscid_deg=r["inviscid"]["alpha_zero_lift_deg"],
                    resumed_converged_fraction=rz.get("converged_fraction"), resumed_cl_at_4deg=rz.get("cl_at_4deg"),
                    resumed_cl_max=rz.get("cl_max"), resumed_alpha_cl_max=rz.get("alpha_cl_max"),
                    resumed_cd_min=rz.get("cd_min"),
                    init_resume_converged_fraction=ir.get("converged_fraction"))

    PNAME = {"pane": "PANE", "ppar200": "PPAR N 200", "ppar140": "PPAR N 140", "ppar180": "PPAR N 180",
             "ppar220": "PPAR N 220", "ppar240": "PPAR N 240"}
    summary = []
    for row in table:
        nm_ = row["cut"]
        t = tests[nm_]
        rd, sh = t["rounded_te"], dict(t["sharp_te"], **t["sharp_te_more_panelings"])
        worst_r = min(frac(r) for r in rd.values()); worst_s = min(frac(sh[m]) for m in modes)
        # paneling advice for the XFOIL (sharp-TE) file, from the strict test with 6 panelings
        strict = {m: frac(sh[m]) for m in sh}
        good = sorted([m for m in strict if strict[m] >= 0.8],
                      key=lambda m: (m not in modes, -strict[m], m != "pane"))
        best2 = max(modes, key=lambda m: (strict[m], m == "pane"))
        srow = dict(cut=nm_, reynolds=row["reynolds"],
                    xfoil_file=row["xfoil_file"], as_built_file=row["file"],
                    recommended_paneling=best2,
                    panelings_converging_0p8_or_more=good,
                    panelings_failing_below_half=[m for m in strict if strict[m] < HALF],
                    panelings_hanging=[m for m in sh if sh[m]["timed_out"]],
                    sharp_te_strict_by_paneling=strict,
                    sharp_te_runs_below_half="%d/%d" % (sum(v_ < HALF for v_ in strict.values()), len(strict)),
                    worst_of_pane_ppar200=dict(rounded_te=worst_r, sharp_te=worst_s))
        for kd, dd in (("rounded_te", rd), ("sharp_te", sh)):
            for m in dd:
                srow["%s/%s" % (kd, m)] = brief(dd[m])
        a0r = float(np.mean([rd[m]["inviscid"]["alpha_zero_lift_deg"] for m in modes]))
        a0s = float(np.mean([sh[m]["inviscid"]["alpha_zero_lift_deg"] for m in modes]))
        cl4 = {kd: [dd[m]["viscous"].get("cl_at_4deg") for m in modes if dd[m]["viscous"].get("cl_at_4deg") is not None]
               for kd, dd in (("rounded_te", rd), ("sharp_te", sh))}
        srow["te_treatment_effect"] = dict(
            alpha_zero_lift_inviscid_rounded_deg=a0r, alpha_zero_lift_inviscid_sharp_deg=a0s,
            shift_deg=a0s - a0r, of_which_chord_rotation_deg=row["sharp_te"]["chord_rotation_vs_asbuilt_deg"],
            cl_at_4deg_rounded=(float(np.mean(cl4["rounded_te"])) if cl4["rounded_te"] else None),
            cl_at_4deg_sharp=(float(np.mean(cl4["sharp_te"])) if cl4["sharp_te"] else None),
            note="inviscid zero-lift angle (mean of PANE and PPAR N 200); CL at 4 deg: mean of the strict runs that "
                 "converged at 4 deg (none for most rounded files)")
        t["recommended"] = dict(file=row["xfoil_file"], te="sharp_te", paneling=best2,
                                converged_fraction=strict[best2],
                                converged_fraction_per_paneling={m: strict[m] for m in modes},
                                strict_test_by_paneling=strict)
        summary.append(srow)
        for kd, dd in (("rounded_te", rd), ("sharp_te", sh)):
            for m in dd:
                b_ = brief(dd[m])
                print("XFOIL %-5s %-10s %-7s loads=%s pts=%s nodes=%s warn=%d conv=%.2f CL4=%s CLmax=%s@%s CDmin=%s%s%s"
                      " | resumed %s | INIT %s | aL0 %.2f" % (
                          nm_, kd, m, b_["loads"], b_["n_input_points"], b_["panel_nodes"], b_["warnings"],
                          b_["converged_fraction"], b_["cl_at_4deg"], b_["cl_max"], b_["alpha_cl_max"], b_["cd_min"],
                          " HALTED" if b_["halted"] else "", " HANG(killed)" if b_["timed_out"] else "",
                          b_["resumed_converged_fraction"], b_["init_resume_converged_fraction"],
                          b_["alpha_zero_lift_inviscid_deg"]), flush=True)
        if worst_r > worst_s:
            print("NOTE %s: the rounded-TE file converges better than the sharp-TE file in the worst case" % nm_)

    nbad = {s_["cut"]: s_["sharp_te_runs_below_half"] for s_ in summary}
    shaky = [s_["cut"] for s_ in summary if sum(v_ < HALF for v_ in s_["sharp_te_strict_by_paneling"].values()) >= 2]
    rec_res = [summary[i]["sharp_te/%s" % m]["resumed_converged_fraction"] for i in range(len(summary)) for m in modes]
    rd_fail = sum(1 for s_ in summary for m in modes if s_["rounded_te/%s" % m]["converged_fraction"] < HALF)
    xmeta = dict(
        xfoil=XFOIL + " 6.99, LD_PRELOAD=" + os.path.relpath(NOFPE, ROOT) + " (FP-trap shim, graphics off)",
        sequence=["LOAD <file>", "paneling: 'pane' = PANE (XFOIL default, 160 nodes by curvature) or "
                  "'ppar200' = PPAR N 200, accepted; both are run for every file; the sharp-TE files also with "
                  "PPAR N 140/180/220/240 (robustness)",
                  "OPER", "inviscid ASEQ -4 12 1 (accumulated with PACC so that it can be read)",
                  "VPAR N %g" % NCRIT, "VISC <Re of the cut>", "ITER 200", "PACC <file>", "ASEQ -4 12 0.5", "PACC off"],
        converged=("a viscous point counts as converged when XFOIL added it to the accumulated polar (XFOIL adds "
                   "only converged points); fraction over the 33 requested angles -4..12 step 0.5. XFOIL's ASEQ "
                   "stops by itself after 4 consecutive unconverged points (halted); timed_out = XFOIL stopped "
                   "responding (looping on NaN) and was killed after 150 s"),
        resumed=("extra, not part of the specified test: after a halt (or a hang) a fresh XFOIL process re-issues "
                 "ASEQ from the next angle to 12 with the same settings; 'resumed' is the union of the converged points"),
        init_resume=("extra, sharp-TE files only, for runs that halted: in the same XFOIL session, INIT (XFOIL answers "
                     "'BLs will be initialized on next point') and ASEQ from the next angle to 12, repeated after each "
                     "halt; does not apply to a hang"),
        files=dict(xfoil="deliverables/xfoil_dat/cad_sharp_te/ (sharp trailing edge): the files to run XFOIL on",
                   as_built="deliverables/xfoil_dat/cad_asbuilt_roundTE/ (exact as-built closed rounded TE): not for "
                            "viscous XFOIL: %d of %d strict runs (PANE and PPAR N 200) converge at < 50 %%, and where "
                            "they do converge the lift is too low: XFOIL's TE (the point farthest from the LE) sits on "
                            "the upper/aft side of the round of a tail bent down 10-30 deg, so the Kutta condition is "
                            "applied on top of the hook" % (rd_fail, 2 * len(summary))),
        robustness_note=("the strict single-ASEQ result is bimodal for these sections: a run either converges at "
                         "~0.8-1.0 or XFOIL halts the sequence early when 4 consecutive points fail, at the start "
                         "(-4 deg) or in the 1-4 deg laminar-bubble region, or (rarely) stops responding. Which run "
                         "fails changes with the paneling and, in a development ensemble of 168 runs, also with the "
                         "resampling (96/100/104 points per surface), the smoothing (4/10/20 microns) and with the "
                         "exact STEP section in place of the STL; a two-sweep ASEQ (0 to 12, INIT, 0 to -4) and an open "
                         "blunt TE (verifier) did not remove it. It is XFOIL's path through the bubble, not a defect "
                         "of a particular file. Strict runs of the sharp-TE files converging < 50 %% over 6 panelings "
                         "(PANE, PPAR N 140/180/200/220/240): %s" % ", ".join("%s %s" % kv for kv in nbad.items())),
        recommended=("per cut the sharp-TE file in deliverables/xfoil_dat/cad_sharp_te/, with summary[].recommended_paneling "
                     "(the better of PANE / PPAR N 200 in this run) or any of summary[].panelings_converging_0p8_or_more"))
    xmeta["recommended_use"] = (
        "use the sharp-TE files in deliverables/xfoil_dat/cad_sharp_te/ (the as-built rounded-TE files break XFOIL's "
        "viscous solution); paneling per cut: summary[].recommended_paneling or any of "
        "summary[].panelings_converging_0p8_or_more. A single ASEQ -4 12 0.5 can stop with 'Sequence halted since "
        "previous 4 points did not converge'" + (
            " (runs < 50 %% over 6 panelings: %s)" % ", ".join("%s %s" % (c_, nbad[c_]) for c_ in shaky) if shaky else "")
        + "; then INIT and ASEQ from the next angle to 12 (or restart XFOIL and continue from the next angle)"
        + ("; XFOIL stopped responding (killed) for %s: kill it and restart from the next angle" % ", ".join(
            "%s with %s" % (s_["cut"], "/".join(PNAME[m] for m in s_["panelings_hanging"]))
            for s_ in summary if s_["panelings_hanging"]) if any(s_["panelings_hanging"] for s_ in summary) else "")
        + ". With the restart the sharp-TE files give %.2f-%.2f of the 33 viscous points with both PANE and PPAR N 200"
        % (min(rec_res), max(rec_res)))
    json.dump(dict(meta=xmeta, summary=summary, tests=tests), open(OUT_XF, "w"), indent=1)
    print("recommended use:", xmeta["recommended_use"])
    print("wrote", os.path.relpath(OUT_XF, ROOT))
    write_readmes(table, summary, PNAME)
    make_figure(figdata, summary)


def write_readmes(table, summary, PNAME):
    """deliverables/xfoil_dat/cad_sharp_te/README.md (the XFOIL files) and cad_asbuilt_roundTE/README.md, from the
    numbers of this run."""
    sm = {s_["cut"]: s_ for s_ in summary}
    esc = lambda c_: c_.replace("|", "\\|")
    fn = lambda r: os.path.basename(r["xfoil_file"])
    root = next(r for r in table if r["cut"] == "root")
    us, bf = root["used_section"], root["blend_free_reference"]
    rot = [r["sharp_te"]["chord_rotation_vs_asbuilt_deg"] for r in table]
    sh0 = [sm[r["cut"]]["te_treatment_effect"]["shift_deg"] for r in table]
    dcl = [sm[r["cut"]]["te_treatment_effect"]["cl_at_4deg_sharp"] - sm[r["cut"]]["te_treatment_effect"]["cl_at_4deg_rounded"]
           for r in table if sm[r["cut"]]["te_treatment_effect"]["cl_at_4deg_rounded"] is not None
           and sm[r["cut"]]["te_treatment_effect"]["cl_at_4deg_sharp"] is not None]
    kerf = [v_["max_dy_vs_line_pct_chord"] for r in table if r["kerf_faces"] for v_ in r["kerf_faces"].values()]
    hangs = [(r["cut"], sm[r["cut"]]["panelings_hanging"]) for r in table if sm[r["cut"]]["panelings_hanging"]]
    res_all = [sm[r["cut"]]["sharp_te/%s" % m]["resumed_converged_fraction"] for r in table for m in PANELING]
    ini = [(sm[r["cut"]][k_]["init_resume_converged_fraction"], sm[r["cut"]][k_]["resumed_converged_fraction"])
           for r in table for k_ in sm[r["cut"]] if k_.startswith("sharp_te/")
           and sm[r["cut"]][k_]["init_resume_converged_fraction"] is not None]
    ini_bad = [(r["cut"], k_.split("/")[1], sm[r["cut"]][k_]["init_resume_converged_fraction"],
                sm[r["cut"]][k_]["resumed_converged_fraction"])
               for r in table for k_ in sm[r["cut"]] if k_.startswith("sharp_te/")
               and sm[r["cut"]][k_]["init_resume_converged_fraction"] is not None
               and sm[r["cut"]][k_]["init_resume_converged_fraction"] < sm[r["cut"]][k_]["resumed_converged_fraction"] - 1e-9]
    slopes = [-r["sharp_te"]["construction"]["te_slope_deg"] for r in table]
    bend = "%.0f-%.0f" % (min(slopes), max(slopes))
    L = []
    a = L.append
    a("# Fan blade sections at the saw cuts (from the CAD), sharp trailing edge: the XFOIL files")
    a("")
    a("One XFOIL airfoil file per saw cut of the sawn-off blade, cut from the delivered CAD (`deliverables/fan.stl`) "
      "in the plane of each cut. **These are the files to run XFOIL on.** The folder `../cad_asbuilt_roundTE/` holds "
      "the exact as-built sections with their rounded trailing edge; XFOIL's viscous solution breaks down on those "
      "(see the last section).")
    a("")
    a("Generated by `analysis/xfoil_dat/cad_cuts.py` (all numbers below are from its last run); details in "
      "`analysis/xfoil_dat/cad_cuts.json` (geometry) and `analysis/xfoil_dat/xfoil_test_cad.json` (XFOIL runs); "
      "figure `analysis/xfoil_dat/cad_check.png`.")
    a("")
    a("## Conventions")
    a("")
    a("- Selig order: trailing edge (1, 0), along the upper surface to the leading edge (0, 0), along the lower surface "
      "back to (1, 0). Line 1 is the name (XFOIL keeps its first %d characters)." % NAME_MAX)
    a("- Leading edge = the high-z edge of the blade (its counter-clockwise, raised edge); trailing edge = the low-z edge.")
    a("- Upper surface (+y) = the +Z face of the blade = suction side. The fan turns counter-clockwise seen from +Z at "
      "1250 rpm and blows toward -Z.")
    a("- Chord = trailing-edge point to the outline point farthest from it; the sharp TE is the tip of the closed tail.")
    a("- Reynolds number Re = W c / nu with W = sqrt((omega r_mid)^2 + va^2), omega = %.4f rad/s, va = %.1f m/s, "
      "nu = %.1e m^2/s, r_mid = radius of the mean line at mid-chord." % (OMEGA, VA, NU))
    a("- About 100 points per surface, cosine-clustered toward both edges.")
    a("")
    a("## Files")
    a("")
    a("| File | Cut | r (mm) | r_mid (mm) | Chord (mm) | Re | t_max | Max camber | Chord angle to rotation plane | "
      "Chord rotation vs as-built |")
    a("|---|---|---|---|---|---|---|---|---|---|")
    for r in table:
        shr = r["sharp_te"]
        a("| `%s` | %s | %.1f-%.1f | %.1f | %.1f | %.0f | %.1f %% | %+.1f %% at x/c %.2f | %.1f deg | %+.2f deg |" % (
            fn(r), esc(r["cut"]), r["outline_r_range_mm"][0], r["outline_r_range_mm"][1], r["r_mid_chord_mm"],
            shr["chord_mm"], r["reynolds"], shr["t_max_pct_chord"], shr["camber_max_pct_chord"], shr["x_camber_max"],
            shr["chord_angle_to_rotation_plane_deg"], shr["chord_rotation_vs_asbuilt_deg"]))
    a("")
    a("t_max and camber as XFOIL defines them (normal to the chord); negative camber = toward the -Z face (the root "
      "and 6|7 sections are S-shaped). The last column is explained under *Angle of attack datum*.")
    a("")
    a("## Running XFOIL")
    a("")
    a("```")
    a("LOAD cut_4-5.dat")
    a("PANE                      (or: PPAR, N 200, Enter, Enter; see the table for which one)")
    a("OPER")
    a("VPAR")
    a("N 5")
    a("                          (Enter)")
    a("VISC 36616                (the Re of the cut, table above)")
    a("ITER 200")
    a("PACC")
    a("polar_4-5.txt")
    a("                          (Enter)")
    a("ASEQ -4 12 0.5")
    a("```")
    a("")
    a("At these Reynolds numbers XFOIL often fails to converge a few angles, and the lift jumps near 1-4 deg "
      "(laminar separation bubble). A single `ASEQ -4 12 0.5` either converges at about 0.8-1.0 of the 33 angles, or "
      "XFOIL stops early with `Sequence halted since previous 4 points did not converge`. Which run stops depends on "
      "the paneling, so use a paneling that worked here:")
    a("")
    a("| File | Use | Also converged (>= 0.8) | Failed (< 0.5) | PANE | PPAR N 200 | CL at 4 deg | CL max | CD min |")
    a("|---|---|---|---|---|---|---|---|---|")
    for r in table:
        s_ = sm[r["cut"]]
        m = s_["recommended_paneling"]
        b_ = s_["sharp_te/%s" % m]
        also = [PNAME[x] for x in s_["panelings_converging_0p8_or_more"] if x != m]
        bad = [PNAME[x] + (" (hangs)" if x in s_["panelings_hanging"] else "") for x in s_["panelings_failing_below_half"]]
        a("| `%s` | **%s** | %s | %s | %.2f | %.2f | %s | %s | %s |" % (
            fn(r), PNAME[m], ", ".join(also) or "-", ", ".join(bad) or "-",
            s_["sharp_te/pane"]["converged_fraction"], s_["sharp_te/ppar200"]["converged_fraction"],
            ("%.3f" % b_["cl_at_4deg"]) if b_["cl_at_4deg"] is not None else "-",
            ("%.3f at %.1f deg" % (b_["cl_max"], b_["alpha_cl_max"])) if b_["cl_max"] is not None else "-",
            ("%.4f" % b_["cd_min"]) if b_["cd_min"] is not None else "-"))
    a("")
    a("PANE and PPAR N 200 columns: fraction of the 33 viscous angles converged in one `ASEQ -4 12 0.5` (Ncrit 5, "
      "ITER 200). CL and CD are from the run with the paneling in the *Use* column; CL max is the highest converged "
      "value in -4..12 deg (at 12 deg it is the end of the range, not a stall). Tested panelings: PANE and PPAR N "
      "140/180/200/220/240.")
    a("")
    a("If the sequence halts anyway:")
    a("")
    a("1. Type `INIT`. XFOIL must answer `BLs will be initialized on next point` (if it says the BLs are assumed to "
      "be initialized, type `INIT` again).")
    a("2. Re-issue `ASEQ <next angle> 12 0.5` (the angle after the last one XFOIL tried). Repeat after a further halt. "
      "Of the %d halted runs of these files here, INIT recovered as many angles as a fresh restart (step 3) in %d%s."
      % (len(ini), sum(1 for i_, r_ in ini if abs(i_ - r_) < 1e-9),
         ("; where it did not (%s), restart instead" % ", ".join(
             "%s with %s: %.2f vs %.2f" % (c_, PNAME[m_], i_, r_) for c_, m_, i_, r_ in ini_bad)) if ini_bad else ""))
    a("3. If XFOIL stops printing for more than a minute, it is looping on a failed solution: kill it, start XFOIL "
      "again (LOAD, paneling, OPER, VPAR N 5, VISC, ITER 200, PACC to a new polar file) and continue with `ASEQ <next "
      "angle> 12 0.5`." + (" This happened here with %s." % "; ".join(
          "`%s` with %s" % ("cut_%s.dat" % c_.replace("|", "-"), " and ".join(PNAME[x] for x in ms_)) for c_, ms_ in hangs)
          if hangs else ""))
    a("")
    a("With such a restart every file gives %.2f-%.2f of the 33 angles with both PANE and PPAR N 200."
      % (min(res_all), max(res_all)))
    a("")
    a("## Angle of attack datum and the trailing-edge treatment")
    a("")
    a("The as-built blade ends in a 0.6 mm round on a tail bent down by %s deg against the chord. The sharp-TE files "
      "close that tail: "
      "the thickness is tapered linearly to zero over the last 4 plate thicknesses of chord (the last %.0f-%.0f %% of "
      "the chord) along the continued mean line. Ahead of the taper the outline is the as-built one (within %.3f %% "
      "of the chord); over the taper it differs by up to %.1f %% chord, and the max camber reads %.1f-%.1f %% chord higher." % (
          bend, 100 * min(1 - r["sharp_te"]["construction"]["x_taper_start"] for r in table),
          100 * max(1 - r["sharp_te"]["construction"]["x_taper_start"] for r in table),
          max(r["sharp_te"]["max_dev_from_asbuilt_ahead_of_taper_pct_chord"] for r in table),
          max(r["sharp_te"]["max_dev_from_asbuilt_over_taper_pct_chord"] for r in table),
          min(r["sharp_te"]["camber_change_vs_asbuilt_pct_chord"] for r in table),
          max(r["sharp_te"]["camber_change_vs_asbuilt_pct_chord"] for r in table)))
    a("")
    a("- **Alpha datum:** the sharp TE lies slightly toward the -Z face, so the chord of these files is rotated by "
      "%.2f-%.2f deg (TE down) against the as-built chord: alpha in XFOIL = alpha against the as-built chord + the "
      "rotation in the table. The *chord angle to rotation plane* in the table is that of the sharp chord, i.e. "
      "the blade-element pitch angle to use with these files." % (min(rot), max(rot)))
    a("- **It is a modelling choice:** against the rounded as-built files, XFOIL's inviscid zero-lift angle moves by "
      "%.1f-%.1f deg toward negative angles%s. The rounded files' values come from where XFOIL puts its Kutta point (on top of the hook); an "
      "independent check with an open blunt TE (only the round removed, not shipped) gave inviscid zero-lift angles "
      "0.1-1.7 deg from those of the sharp files, so the sharp files are the better model. Still, treat the TE closure as a modelling "
      "uncertainty of the order of these differences." % (
          min(-x_ for x_ in sh0), max(-x_ for x_ in sh0), (" and the viscous CL at 4 deg rises by %.2f-%.2f where both converge" % (min(dcl), max(dcl)))
          if dcl else ""))
    a("")
    a("## The root file")
    a("")
    a("- `cut_root.dat` is taken at y = +%.1f mm from the root saw line, i.e. on the blade's own face of the ~1 mm "
      "kerf. At y = 0 the plane runs into the hub wall over the aft part of the chord (%.0f %% of the mid-surface "
      "curve is inside the hub), so there is no free-standing blade section there."
      % (us["y_shift_mm"], 100 * root["at_y0"]["mid_curve_fraction_inside_hub_or_trimmed"]))
    a("- Even at y = +%.1f mm the section comes within %.2f mm of the hub wall (its centre plane within %.2f mm), and "
      "its centre plane is less than 1 mm from the wall from x/c %.2f to %.2f. The flow there is a wall-corner flow; "
      "a 2D airfoil analysis of this section is of limited value." % (
          us["y_shift_mm"], us["outline_min_clearance_to_hub_mm"], us["mid_curve_min_clearance_to_hub_mm"],
          us["x_c_range_mid_curve_within_1mm_of_hub"][0], us["x_c_range_mid_curve_within_1mm_of_hub"][1]))
    a("- The section includes the CAD's root blend (each face flared by up to 0.5 mm where the blade is within 1 mm of "
      "the hub wall): plate thickness median %.2f mm, max %.2f mm against the nominal 2.0 mm, t_max %.1f %% at x/c "
      "%.2f. The first plane clear of the blend (y = +%.2f mm, no file) has t_max %.1f %% and max camber %+.1f %% "
      "(as-built root file: %+.1f %%)." % (root["t_plate_median_25_75_mm"], root["t_plate_max_mm"],
                                           root["sharp_te"]["t_max_pct_chord"], root["sharp_te"]["x_t_max"], bf["y_mm"],
                                           bf["t_max_pct"], bf["camber_max_pct"], root["camber_max_pct_chord"]))
    a("")
    a("## Other notes")
    a("")
    a("- The marker-line cuts are taken on the marker lines themselves. The saw kerf is ~1 mm, so the two real faces "
      "of a cut lie 0.5 mm either side; their sections differ from the files by at most %.2f %% of the chord." % max(kerf))
    a("- The sections come from the CAD, which was reverse-engineered from photos; they are the CAD's geometry, not "
      "measurements of the sawn strips.")
    a("")
    a("## The as-built files (`../cad_asbuilt_roundTE/`)")
    a("")
    a("Exact sections of the CAD with the closed rounded trailing edge (first point = last point = the outline point "
      "farthest from the LE). Use them for geometry, not for viscous XFOIL: that TE point sits on the upper/aft side "
      "of the round of the bent-down tail, so XFOIL applies its Kutta condition on top of the hook. Strict test:")
    a("")
    a("| Cut | Rounded TE: PANE | PPAR N 200 | Sharp TE: PANE | PPAR N 200 | Zero-lift angle (inviscid), rounded / sharp |")
    a("|---|---|---|---|---|---|")
    for r in table:
        s_ = sm[r["cut"]]
        te_ = s_["te_treatment_effect"]
        a("| %s | %.2f%s | %.2f%s | %.2f | %.2f | %.1f / %.1f deg |" % (
            esc(r["cut"]), s_["rounded_te/pane"]["converged_fraction"], " (halted)" if s_["rounded_te/pane"]["halted"] else "",
            s_["rounded_te/ppar200"]["converged_fraction"], " (halted)" if s_["rounded_te/ppar200"]["halted"] else "",
            s_["sharp_te/pane"]["converged_fraction"], s_["sharp_te/ppar200"]["converged_fraction"],
            te_["alpha_zero_lift_inviscid_rounded_deg"], te_["alpha_zero_lift_inviscid_sharp_deg"]))
    a("")
    txt = "\n".join(L) + "\n"
    with open(os.path.join(OUT_SHARP, "README.md"), "w", newline="\n") as f:
        f.write(txt)
    B = ["# Fan blade sections at the saw cuts (from the CAD), as built: rounded trailing edge", "",
         "Exact sections of `deliverables/fan.stl` at the saw cuts, with the closed rounded trailing edge of the CAD "
         "(R0.6 round; first point = last point = the outline point farthest from the leading edge). Same conventions "
         "and cuts as `../cad_sharp_te/`.", "",
         "**Not for viscous XFOIL.** The section ends in a tail bent down by %s deg; XFOIL's TE point sits on the "
         "upper/aft side of its round, the Kutta condition is applied on top of the hook, and the viscous solution "
         "breaks down (%d of %d strict runs with PANE / PPAR N 200 converge at fewer than half the angles); where it "
         "converges, the lift is too low. Use `../cad_sharp_te/` for XFOIL; its README has the comparison table." % (
             bend, sum(1 for s_ in summary for m in PANELING if s_["rounded_te/%s" % m]["converged_fraction"] < HALF),
             2 * len(summary)), "",
         "| File | Cut | Chord (mm) | Re | t_max | Max camber | Chord angle to rotation plane |", "|---|---|---|---|---|---|---|"]
    for r in table:
        B.append("| `%s` | %s | %.1f | %.0f | %.1f %% | %+.1f %% at x/c %.2f | %.1f deg |" % (
            os.path.basename(r["file"]), esc(r["cut"]), r["chord_mm"], r["reynolds"], r["t_max_pct_chord"],
            r["camber_max_pct_chord"], r["x_camber_max"], r["chord_angle_to_rotation_plane_deg"]))
    B += ["", "`cut_root.dat` is at y = +0.5 mm (the blade side of the root kerf) and includes the CAD root blend; see "
          "`../cad_sharp_te/README.md`. Generated by `analysis/xfoil_dat/cad_cuts.py`.", ""]
    with open(os.path.join(OUT_DAT, "README.md"), "w", newline="\n") as f:
        f.write("\n".join(B))
    print("wrote", os.path.relpath(os.path.join(OUT_SHARP, "README.md"), ROOT), "and",
          os.path.relpath(os.path.join(OUT_DAT, "README.md"), ROOT))


def make_figure(figdata, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(figdata)
    summ = {s_["cut"]: s_ for s_ in (summary or [])}
    # common x range (same mm scale in every panel) and per-panel y range; panel heights follow the data so that
    # the equal-aspect axes fill their slots (otherwise titles and tick labels of neighbouring panels collide)
    lims = []
    for fd in figdata:
        nz_ = fd["nz"]
        Qy = (fd["D"] - nz_["LE2"]) @ nz_["nrm"]
        lims.append((min(Qy.min(), -3.0) - 2.4, max(Qy.max(), 3) + 2.8))
    XMIN, XMAX = -8.0, max(max(fd["nz"]["chord"], 45) for fd in figdata) + 26
    hts = [b_ - a_ for a_, b_ in lims]
    inch_per_mm = 13.6 / (XMAX - XMIN)
    title_in = [1.0 if fd["row"]["cut"] == "root" else 0.85 for fd in figdata]
    H = sum(hts) * inch_per_mm + sum(title_in) + 0.25 * n + 1.1
    fig, axs = plt.subplots(n, 1, figsize=(15, H),
                            gridspec_kw=dict(height_ratios=[h_ * inch_per_mm + t_ for h_, t_ in zip(hts, title_in)]))
    for ax, fd, (ymin, ymax) in zip(axs, figdata, lims):
        row, nz, D, sec = fd["row"], fd["nz"], fd["D"], fd["sec"]
        c, d, nrm, LE = nz["chord"], nz["d"], nz["nrm"], nz["LE2"]
        sh = row["sharp_te"]

        def cf(Q):          # plane 2D (mm) -> chord frame in mm (x from LE along the chord, y toward +Z face)
            Q = np.atleast_2d(Q) - LE
            return np.column_stack([Q @ d, Q @ nrm])
        if fd["root0"] is not None:
            s0 = fd["root0"]
            for L in s0["loops"]:
                Q = cf(to2d(L, sec["O"], sec["e1"], sec["e2"]))
                if np.abs(Q).max() < 400:
                    Q = np.vstack([Q, Q[:1]])
                    ax.plot(Q[:, 0], Q[:, 1], color="0.6", lw=0.7, ls="--")
            ax.plot([], [], color="0.6", lw=0.7, ls="--", label="root only: fused-solid section at y = 0 (runs into the hub wall), projected")
        Q = cf(D); Q = np.vstack([Q, Q[:1]])
        ax.plot(Q[:, 0], Q[:, 1], color="#1f5fbf", lw=1.3, label="as-built section (STL, smoothed): cad_asbuilt_roundTE/")
        A = fd["coords"] * c
        ax.plot(A[:, 0], A[:, 1], ".", color="#1f5fbf", ms=1.8)
        M = cf(sec["mid2"])
        ax.plot(M[:, 0], M[:, 1], color="#d62728", lw=0.7, label="mid-surface along the cut line")
        S = fd["sharp"]["orig"] * c          # the sharp-TE variant in the as-built chord frame (before re-normalising)
        ax.plot(S[:, 0], S[:, 1], color="#ff7f0e", lw=1.0, ls="-", label="sharp-TE variant = XFOIL file: cad_sharp_te/")
        LT = fd["sharp"]["LT"] * c
        ax.plot(LT[:, 0], LT[:, 1], color="#ff7f0e", lw=0.7, ls=":", label="chord of the sharp-TE file")
        ax.plot([0, c], [0, 0], color="0.3", lw=0.6, ls=":", label="as-built chord (TE = outline point farthest from LE)")
        ax.plot(0, 0, "o", color="k", ms=5)
        ax.plot(c, 0, "s", color="k", ms=5)
        ax.annotate("LE\n(high z)", (0, 0), xytext=(-7.6, -0.6), fontsize=8, ha="left")
        su, sl = surfaces(fd["coords"])
        up = su[::-1] * c                     # TE -> LE
        k = len(up) // 2
        ax.annotate("+Z face = upper (suction)", (up[k, 0], up[k, 1]), xytext=(up[k, 0] - 4, up[k, 1] + 2.2),
                    fontsize=8, color="#2a7d2a", arrowprops=dict(arrowstyle="->", color="#2a7d2a", lw=0.8))
        lo = sl * c
        k = len(lo) // 2
        ax.annotate("-Z face = lower (pressure)", (lo[k, 0], lo[k, 1]), xytext=(lo[k, 0] + 3, ymin + 0.5),
                    fontsize=8, color="0.35", arrowprops=dict(arrowstyle="->", color="0.35", lw=0.8))
        ax.set_aspect("equal")
        ax.set_xlim(XMIN, XMAX)
        ax.set_xticks(np.arange(0.0, c + 0.1, 10.0))         # no main-axis ticks under the inset
        ax.annotate("TE\n(low z)", (c, 0), xytext=(c + 0.5, ymin + 0.4), fontsize=8, ha="left")
        ax.set_ylim(ymin, ymax)
        ax.grid(lw=0.3, alpha=0.5)
        # inset: the trailing edge, 4 mm around it
        w = 4.0
        ins = ax.inset_axes([c + 4.0, ymin + 0.3, 19.0, ymax - ymin - 0.6], transform=ax.transData)
        ins.plot(Q[:, 0], Q[:, 1], color="#1f5fbf", lw=1.2)
        ins.plot(A[:, 0], A[:, 1], ".", color="#1f5fbf", ms=2.5)
        ins.plot(S[:, 0], S[:, 1], color="#ff7f0e", lw=1.0)
        ins.plot([c - w, c], [0, 0], color="0.3", lw=0.6, ls=":")
        ins.plot(c, 0, "s", color="k", ms=4)
        ins.plot(LT[1, 0], LT[1, 1], "^", color="#ff7f0e", ms=4)
        ins.set_xlim(c - w, c + 0.4)
        ins.set_ylim(-0.5 * w - 0.6, 0.5 * w - 0.6)
        ins.set_aspect("equal")
        ins.tick_params(labelsize=6)
        ins.text(0.03, 0.97, "TE zoom", transform=ins.transAxes, fontsize=6, va="top")
        six = row["six_blade_max_dev_mm"]
        stp = row["step_check"]
        txt = ("cut %s   chord %.2f mm   plate thickness %.2f mm (max %.2f)   t_max (XFOIL def.) %.1f %% at x/c %.2f   "
               "camber %+.2f %% at %.2f   chord angle %.1f deg\n"
               "r %.1f-%.1f mm (outline), r_mid %.1f mm   Re %.0f   plane rms %.4f mm   other 5 blades max dev %.3f mm   STEP vs smoothed %.3f mm"
               % (row["cut"], row["chord_mm"], row["t_plate_median_25_75_mm"], row["t_plate_max_mm"],
                  row["t_max_pct_chord"], row["x_t_max"],
                  row["camber_max_pct_chord"], row["x_camber_max"], row["chord_angle_to_rotation_plane_deg"],
                  row["outline_r_range_mm"][0], row["outline_r_range_mm"][1], row["r_mid_chord_mm"], row["reynolds"],
                  row["plane"]["planarity_rms_mm"], six if six is not None else float("nan"),
                  stp["smoothed_outline_vs_step_max_mm"] if stp else float("nan")))
        txt += ("\nsharp-TE file: chord rotated %+.2f deg (TE down), chord angle %.1f deg, camber %+.2f %%, t_max %.1f %%"
                % (sh["chord_rotation_vs_asbuilt_deg"], sh["chord_angle_to_rotation_plane_deg"],
                   sh["camber_max_pct_chord"], sh["t_max_pct_chord"]))
        if row["cut"] in summ:
            sm_ = summ[row["cut"]]
            txt += ("\nXFOIL strict test, converged fraction PANE / PPAR N 200: sharp-TE %.2f / %.2f, rounded-TE %.2f / %.2f   "
                    "zero-lift angle (inviscid) "
                    "sharp %.1f, rounded %.1f deg" % (
                        sm_["sharp_te/pane"]["converged_fraction"], sm_["sharp_te/ppar200"]["converged_fraction"],
                        sm_["rounded_te/pane"]["converged_fraction"], sm_["rounded_te/ppar200"]["converged_fraction"],
                        sm_["te_treatment_effect"]["alpha_zero_lift_inviscid_sharp_deg"],
                        sm_["te_treatment_effect"]["alpha_zero_lift_inviscid_rounded_deg"]))
        if row["cut"] == "root":
            txt += ("\nroot: section at y = +0.5 mm (blade side of the kerf; the y = 0 plane runs through the hub wall), "
                    "includes the CAD root blend (thicker than 2 mm)")
        ax.set_title(txt, fontsize=8, loc="left")
        ax.set_ylabel("mm (toward +Z face)", fontsize=8)
        ax.tick_params(labelsize=7)
    axs[0].plot([], [], "s", color="k", ms=5, label="as-built TE = XFOIL's TE / Kutta point of the rounded file")
    axs[0].plot([], [], "^", color="#ff7f0e", ms=5, label="TE of the sharp-TE file (right: 4 mm zoom of the TE)")
    h, l = axs[0].get_legend_handles_labels()
    axs[-1].set_xlabel("mm along the as-built chord from the leading edge", fontsize=8)
    fig.legend(h, l, loc="upper center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, 1 - 0.3 / H), frameon=False)
    fig.suptitle("Blade sections of the delivered CAD (fan.stl) at the saw cuts, in the cut plane, as-built chord frame "
                 "(LE at 0, upper = +Z / suction face)", fontsize=10, y=1 - 0.05 / H)
    fig.tight_layout(rect=(0, 0, 1, 1 - 1.0 / H))
    fig.savefig(OUT_PNG, dpi=110)
    print("wrote", os.path.relpath(OUT_PNG, ROOT))


if __name__ == "__main__":
    main()
