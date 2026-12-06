#!/usr/bin/env python3
"""Verifier: independent re-derivation of the seven cut sections from the MODEL (not the STL):
faces = mid-surface +/- half thickness (incl. the root blend) along the unit normal, trimmed by the CAD outline
inset by the rim radius; rim = the round_rim construction (quarter rounds R0.6 + flat band) evaluated with a
continuous profile parameter.  Plane: through 3 points of the mid-surface curve along the marker line (ends + point
of maximum sagitta), not a least-squares fit.  Section: root-finding on the faces in the pattern domain and
sign-change search on the rim; no mesh is used.  Normalisation: own code (diameter pair, LE = higher z,
+y = side of the +Z face).  Output: v2_sections.npz / v2_geometry.json."""
import json, math, os, sys
import numpy as np
from shapely.geometry import Polygon, Point, LineString
import shapely

ROOT = "/home/user/fan-impeller-cad"
sys.path.insert(0, os.path.join(ROOT, "model")); sys.path.insert(0, os.path.join(ROOT, "deliverables"))
import fanmodel as fm, cad, round_rim as rr, build_cad as bc  # noqa

HERE = os.path.join(ROOT, "analysis/xfoil_dat/verify_cad")
p = fm.load_params(os.path.join(ROOT, "deliverables/fan_params.json"))
blade = fm.Blade(cad._no_azimuth(p))            # control-net frame (pattern -> 3D, before the azimuth)
AZ = math.radians(p["global"]["azimuth_deg"])
RZ = np.array([[math.cos(AZ), -math.sin(AZ), 0], [math.sin(AZ), math.cos(AZ), 0], [0, 0, 1.0]])
zb = p["hub"]["z_bottom"]
rr.OUTLINE_GROW = bc.EDGE["outline_compensation"]
rr.ROOT_A, rr.ROOT_W = bc.EDGE["root_blend"], 2 * bc.EDGE["root_blend"]
rr.WALL = (lambda z: fm.hub_outer_radius(p, z), zb)
R_RIM = bc.EDGE["blade_rim_round"]

NOUT = 6000
c_out, m_out, _ = rr.smooth_outline(blade, n=NOUT)          # CAD outline (grown 0.22), ccw, outward normals
q_out = c_out - R_RIM * m_out                               # face trim boundary (inset by the rim radius)
POLY_C = Polygon(c_out); POLY_Q = Polygon(q_out)


def ev(x, y):
    S, Su, Sv, n = blade.eval(x, y)
    return S, n


def half_t(S, y):
    return rr.half_thickness(blade, S, y)


ab = p["meta"]["marker_lines_ab"]
CUTS = [("root", 0.0, 0.0)] + [(nm, ab[2 * i], ab[2 * i + 1]) for i, nm in
                                enumerate(["6|7", "5|6", "4|5", "3|4", "2|3", "1|2"])]


def mid_curve(a, b, n=601):
    L = LineString([(-200, a - 200 * b), (200, a + 200 * b)])
    I = L.intersection(POLY_C)
    g = max([I] if I.geom_type == "LineString" else list(I.geoms), key=lambda s: s.length)
    xs = np.array(g.coords)[:, 0]
    x = np.linspace(xs.min(), xs.max(), n)
    y = a + b * x
    S, n_ = ev(x, y)
    return x, y, S


def plane3(S):
    """plane through the two ends and the point of maximum distance from the end-to-end line."""
    A, B = S[0], S[-1]
    u = (B - A) / np.linalg.norm(B - A)
    d = S - A
    perp = d - np.outer(d @ u, u)
    k = int(np.argmax(np.linalg.norm(perp, axis=1)))
    N = np.cross(B - A, S[k] - A); N /= np.linalg.norm(N)
    O = (A + B + S[k]) / 3
    dev = (S - O) @ N
    return O, N, dict(i_sag=k, sagitta_mm=float(np.linalg.norm(perp[k])), plane_dev_rms=float(np.sqrt(np.mean(dev ** 2))),
                      plane_dev_max=float(np.abs(dev).max()))


def face_curve(a, b, O, N, sg, xlo, xhi, nx=3000):
    """zero set of (S + sg*h*n - O).N in the pattern, one y per x (vectorised secant), kept inside POLY_Q."""
    x = np.linspace(xlo - 2, xhi + 2, nx)
    def F(y):
        S, n = ev(x, y)
        h = half_t(S, y)
        P = S + sg * h[:, None] * n
        return (P - O) @ N, P
    yl = a + b * x
    offs = np.arange(-4.0, 4.0001, 0.1)
    Fg = np.array([F(yl + o)[0] for o in offs])            # (n_off, nx)
    lo = np.full(len(x), np.nan); hi = np.full(len(x), np.nan)
    best = np.full(len(x), np.inf)
    for k in range(len(offs) - 1):
        ch = np.sign(Fg[k]) != np.sign(Fg[k + 1])
        dist = np.abs(offs[k] + 0.05)
        sel = ch & (dist < best)
        lo[sel] = yl[sel] + offs[k]; hi[sel] = yl[sel] + offs[k + 1]; best[sel] = dist
    ok = np.isfinite(lo)
    x = x[ok]; lo = lo[ok]; hi = hi[ok]
    def F2(yy):
        S, n = ev(x, yy)
        h = half_t(S, yy)
        P = S + sg * h[:, None] * n
        return (P - O) @ N, P
    flo, _ = F2(lo)
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        fm_, _ = F2(mid)
        same = np.sign(fm_) == np.sign(flo)
        lo = np.where(same, mid, lo); flo = np.where(same, fm_, flo)
        hi = np.where(same, hi, mid)
    y1 = 0.5 * (lo + hi)
    f, P = F2(y1)
    inside = shapely.contains_xy(POLY_Q, x, y1)
    return x[inside], y1[inside], P[inside], float(np.abs(f[inside]).max())


def rim_points(O, N, n_arc=60, n_band=20):
    """rim surface (round_rim construction, continuous profile parameter) cut by the plane.
    Returns list of (profile_param, [crossing points 3D]) ; profile param s in [0, 2*90 + 1]."""
    q, c = q_out, c_out
    A, _ = ev(q[:, 0], q[:, 1]); B, nB = ev(c[:, 0], c[:, 1])
    _, nA = ev(q[:, 0], q[:, 1])
    h = half_t(A, q[:, 1])
    rrad = np.minimum(R_RIM, 0.95 * h)[:, None]
    E = {+1: A + h[:, None] * nA, -1: A - h[:, None] * nA}     # face edges (exact offset; CAD uses a fit)
    prof = []
    for a in np.linspace(0, 90, n_arc + 1):
        prof.append(("top", a, E[1] - rrad * nB + math.sin(math.radians(a)) * (B - A) + math.cos(math.radians(a)) * rrad * nB))
    T90 = prof[-1][2]
    B90 = E[-1] + rrad * nB + (B - A)
    for u in np.linspace(0, 1, n_band + 1)[1:-1]:
        prof.append(("band", u, (1 - u) * T90 + u * B90))
    for a in np.linspace(90, 0, n_arc + 1):
        prof.append(("bot", a, E[-1] + rrad * nB + math.sin(math.radians(a)) * (B - A) - math.cos(math.radians(a)) * rrad * nB))
    out = []
    for kind, val, P in prof:
        d = (P - O) @ N
        dn = np.roll(d, -1)
        idx = np.where(np.sign(d) != np.sign(dn))[0]
        pts = []
        for i in idx:
            j = (i + 1) % len(P)
            t = d[i] / (d[i] - d[j])
            pts.append(P[i] + t * (P[j] - P[i]))
        out.append((kind, val, np.array(pts)))
    return out


def section(a, b, root_shift=0.0):
    a = a + root_shift
    x, y, S = mid_curve(a, b)
    S3 = S
    O, N, pinfo = plane3(S3)
    xt, yt, Pt, ft = face_curve(a, b, O, N, +1, x.min(), x.max())
    xb, yb, Pb, fb = face_curve(a, b, O, N, -1, x.min(), x.max())
    rim = rim_points(O, N)
    # which face is +Z?  normal z of the mid-surface along the curve
    _, nmid = ev(x, y)
    top_is_plusZ = bool(np.mean(nmid[:, 2]) > 0)
    # ends: low-x end of the faces and high-x end
    endL = 0.5 * (Pt[0] + Pb[0]); endH = 0.5 * (Pt[-1] + Pb[-1])
    rimL, rimH = [], []
    for kind, val, pts in rim:
        if len(pts) == 0:
            continue
        dL = np.linalg.norm(pts - endL, axis=1); dH = np.linalg.norm(pts - endH, axis=1)
        iL = int(np.argmin(dL)); iH = int(np.argmin(dH))
        if dL[iL] < 3.0:
            rimL.append(pts[iL])
        if dH[iH] < 3.0:
            rimH.append(pts[iH])
    rimL = np.array(rimL); rimH = np.array(rimH)     # ordered top -> bottom
    loop = np.vstack([Pt, rimH, Pb[::-1], rimL[::-1]])
    # dedupe
    keep = [0]
    for i in range(1, len(loop)):
        if np.linalg.norm(loop[i] - loop[keep[-1]]) > 1e-4:
            keep.append(i)
    loop = loop[keep]
    tag = np.array(["top"] * len(Pt) + ["rimH"] * len(rimH) + ["bot"] * len(Pb) + ["rimL"] * len(rimL))[keep]
    # to fan frame
    loop_f = loop @ RZ.T; O_f = O @ RZ.T; N_f = N @ RZ.T; S_f = S3 @ RZ.T
    return dict(x=x, y=y, mid=S_f, O=O_f, N=N_f, plane=pinfo, loop=loop_f, tag=tag, top_is_plusZ=top_is_plusZ,
                face_resid=max(ft, fb), n_top=len(Pt), n_bot=len(Pb), n_rimL=len(rimL), n_rimH=len(rimH))


def normalise(loop, N):
    """diameter pair (max distance) -> LE = higher z; 2D chord frame, +y toward the +Z side."""
    from scipy.spatial import ConvexHull
    from scipy.spatial.distance import cdist
    # densify for accuracy
    cl = np.vstack([loop, loop[:1]])
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))]
    sd = np.linspace(0, s[-1], 40000, endpoint=False)
    D = np.column_stack([np.interp(sd, s, cl[:, k]) for k in range(3)])
    O = D.mean(axis=0)
    e1 = np.array([0, 0, 1.0]) - (np.array([0, 0, 1.0]) @ N) * N; e1 /= np.linalg.norm(e1)
    e2 = np.cross(N, e1)
    D2 = np.column_stack([(D - O) @ e1, (D - O) @ e2])
    H = ConvexHull(D2).vertices
    dd = cdist(D2[H], D2[H])
    i, j = np.unravel_index(np.argmax(dd), dd.shape)
    i, j = H[i], H[j]
    iLE, iTE = (i, j) if D[i, 2] > D[j, 2] else (j, i)
    LE, TE = D[iLE], D[iTE]
    c = float(np.linalg.norm(TE - LE))
    d = (TE - LE) / c
    yv = np.cross(N, d)
    if yv[2] < 0:
        yv = -yv
    X = (D - LE) @ d / c; Y = (D - LE) @ yv / c
    return dict(LE=LE, TE=TE, chord=c, d=d, yv=yv, X=X, Y=Y, D=D, iLE=iLE, iTE=iTE)


def dat_to_3d(dat, nz):
    return nz["LE"] + nz["chord"] * (dat[:, :1] * nz["d"] + dat[:, 1:2] * nz["yv"])


def main():
    res = {}
    npz = {}
    for name, a, b in CUTS:
        for shift in ([0.0, 0.5] if name == "root" else [0.0]):
            sec = section(a, b, shift)
            nz = normalise(sec["loop"], sec["N"])
            key = name if shift == 0 else name + "@+0.5"
            r_mid_curve = np.hypot(sec["mid"][:, 0], sec["mid"][:, 1])
            res[key] = dict(plane_point=sec["O"].tolist(), plane_normal=sec["N"].tolist(), plane=sec["plane"],
                            chord=nz["chord"], LE=nz["LE"].tolist(), TE=nz["TE"].tolist(),
                            top_face_is_plusZ=sec["top_is_plusZ"], face_resid=sec["face_resid"],
                            n=[sec["n_top"], sec["n_rimH"], sec["n_bot"], sec["n_rimL"]],
                            mid_r=[float(r_mid_curve.min()), float(r_mid_curve.max())],
                            mid_arc=float(np.sum(np.linalg.norm(np.diff(sec["mid"], axis=0), axis=1))))
            npz[key + "_loop"] = sec["loop"]; npz[key + "_tag"] = sec["tag"]; npz[key + "_mid"] = sec["mid"]
            npz[key + "_N"] = sec["N"]; npz[key + "_O"] = sec["O"]
            print("%-9s chord %.3f  LE z %.2f TE z %.2f  plane sag %.2f mm dev rms %.4f max %.4f  N=%s  n=%s resid %.1e top+Z=%s"
                  % (key, nz["chord"], nz["LE"][2], nz["TE"][2], sec["plane"]["sagitta_mm"], sec["plane"]["plane_dev_rms"],
                     sec["plane"]["plane_dev_max"], np.round(sec["N"], 4), res[key]["n"], sec["face_resid"],
                     sec["top_is_plusZ"]), flush=True)
    np.savez(os.path.join(HERE, "v2_sections.npz"), **npz)
    json.dump(res, open(os.path.join(HERE, "v2_geometry.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
