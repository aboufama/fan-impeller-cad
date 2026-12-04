#!/usr/bin/env python3
"""Reviewer: independent cylinder cuts of deliverables/fan.stl at five radii of my own.

Method (deliberately different from both builders): every triangle that straddles the cylinder r = R gives
one straight segment (two edge crossings, found by bisection-free closed form on r^2 along the edge).  The
segments of one blade are kept as an UNORDERED point cloud in the unrolled plane (u = R*theta, z).  From it:
  * chord / pitch, definition 1: farthest pair of outline points (hull diameter)
  * chord / pitch, definition 2: through the centres of circles fitted to the two rounded ends (B's rule)
  * mid-line and thickness: upper and lower envelope of the cloud in the chord frame
Nothing here uses the builders' code.
Output: review_cuts.json, review_cuts.npz
"""
import json, os
import numpy as np
import trimesh
from scipy.spatial import ConvexHull

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..'))
RADII = [45.0, 60.0, 75.0, 90.0, 102.0]

mesh = trimesh.load(os.path.join(REPO, 'deliverables', 'fan.stl'))
V = np.asarray(mesh.vertices, float); F = np.asarray(mesh.faces)
R2 = (V[:, :2] ** 2).sum(1)


def cut(R):
    s = R2 > R * R
    sf = s[F]
    k = sf.sum(1)
    tri = F[(k == 1) | (k == 2)]
    segs = []
    for t in tri:
        pts = []
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if s[a] != s[b]:
                p, q = V[a], V[b]
                d = q - p
                A = d[0] ** 2 + d[1] ** 2; B = 2 * (p[0] * d[0] + p[1] * d[1]); C = p[0] ** 2 + p[1] ** 2 - R * R
                disc = max(B * B - 4 * A * C, 0.0) ** 0.5
                for tt in ((-B + disc) / (2 * A), (-B - disc) / (2 * A)):
                    if -1e-12 <= tt <= 1 + 1e-12:
                        pts.append(p + tt * d); break
        if len(pts) == 2:
            segs.append(pts)
    return np.array(segs)          # (n, 2, 3)


def analyse(R):
    segs = cut(R)
    # densify every segment (about every 0.01 mm) so that the cloud is a dense picture of the outline
    out = []
    for a, b in segs:
        nn = max(int(np.linalg.norm(b - a) / 0.01), 1) + 1
        w = np.linspace(0, 1, nn)[:, None]
        p = a + w * (b - a)
        # put the interpolated points back on the cylinder (chord of the triangle is slightly inside)
        rr = np.hypot(p[:, 0], p[:, 1]); p[:, 0] *= R / rr; p[:, 1] *= R / rr
        out.append(p)
    P = np.vstack(out)
    th = np.arctan2(P[:, 1], P[:, 0])
    # six blades: cluster by theta (gaps between blades are large)
    o = np.argsort(th); ths = th[o]
    gaps = np.diff(np.r_[ths, ths[0] + 2 * np.pi])
    big = np.where(gaps > np.radians(8.0))[0]
    assert len(big) == 6, (R, len(big))
    # blade = points between two big gaps; take the first complete one
    start = big[0] + 1; end = big[1] + 1
    idx = o[start:end]
    thb = np.unwrap(th[idx]); u = R * thb; z = P[idx, 2]
    Q = np.c_[u, z]
    hull = Q[ConvexHull(Q).vertices]
    D = np.hypot(hull[:, None, 0] - hull[None, :, 0], hull[:, None, 1] - hull[None, :, 1])
    i, j = np.unravel_index(D.argmax(), D.shape)
    LE, TE = (hull[i], hull[j]) if hull[i, 1] > hull[j, 1] else (hull[j], hull[i])
    c1 = float(np.hypot(*(LE - TE)))
    pitch1 = float(np.degrees(np.arctan2(LE[1] - TE[1], abs(LE[0] - TE[0]))))
    le_leads_ccw = bool(LE[0] > TE[0])          # is the high-z edge at the larger theta (ahead for ccw rotation)?
    e = (TE - LE) / c1
    n = np.array([e[1], -e[0]]);  n = n if n[1] > 0 else -n
    X = (Q - LE) @ e; Y = (Q - LE) @ n            # mm, chord frame: x LE->TE, y toward +z
    # envelopes
    nb = 500
    edges = np.linspace(0, c1, nb + 1); xm = 0.5 * (edges[:-1] + edges[1:])
    b = np.clip(np.digitize(X, edges) - 1, 0, nb - 1)
    yu = np.full(nb, np.nan); yl = np.full(nb, np.nan)
    for k in range(nb):
        m = b == k
        if m.sum() >= 2:
            yu[k] = Y[m].max(); yl[k] = Y[m].min()
    ok = np.isfinite(yu)
    xm, yu, yl = xm[ok], yu[ok], yl[ok]
    mid = 0.5 * (yu + yl); th_ = yu - yl
    core = (xm > 0.15 * c1) & (xm < 0.85 * c1)
    slope = np.gradient(mid, xm)
    tn = th_ * np.cos(np.arctan(slope))            # thickness normal to the mid-line
    # definition 2: circles fitted to the rounded ends
    def fit_circle(S):
        A = np.c_[2 * S, np.ones(len(S))]
        sol = np.linalg.lstsq(A, (S ** 2).sum(1), rcond=None)[0]
        cen = sol[:2]; return cen, float(np.sqrt(sol[2] + cen @ cen))
    t_med = float(np.median(tn[core]))
    cL, rL = fit_circle(Q[X < 0.3 * t_med]); cT, rT = fit_circle(Q[X > c1 - 0.3 * t_med])
    uvec = (cL - cT) / np.hypot(*(cL - cT))
    LE2 = cL + rL * uvec; TE2 = cT - rT * uvec
    c2 = float(np.hypot(*(LE2 - TE2)))
    pitch2 = float(np.degrees(np.arctan2(LE2[1] - TE2[1], abs(LE2[0] - TE2[0]))))
    # definition 3: straight line through the mid-line points at 2 % and 98 % chord is not robust; instead give
    # the mid-line end tangents and the least-squares line of the mid-line for orientation checks
    im = int(np.nanargmax(np.abs(mid[core])))
    return dict(R=R, n_points=int(len(Q)), le_high_z_is_at_larger_theta=le_leads_ccw,
                chord_farthest=c1, pitch_farthest=pitch1, chord_circles=c2, pitch_circles=pitch2,
                edge_radius_le=rL, edge_radius_te=rT,
                thickness_median=t_med, thickness_min=float(tn[core].min()), thickness_max=float(tn[core].max()),
                camber_max_mm=float(mid[core][im]), camber_max_frac=float(mid[core][im] / c1),
                camber_max_x=float(xm[core][im] / c1),
                z_le=float(LE[1]), z_te=float(TE[1]),
                theta_le_deg=float(np.degrees(LE[0] / R)), theta_te_deg=float(np.degrees(TE[0] / R))), \
        dict(Q=Q, LE=LE, TE=TE, X=X, Y=Y, xm=xm, yu=yu, yl=yl)


if __name__ == '__main__':
    rows = []; store = {}
    for R in RADII:
        row, arr = analyse(R)
        rows.append(row)
        for k, v in arr.items():
            store['%s_%g' % (k, R)] = np.asarray(v)
        print(json.dumps(row))
    json.dump(rows, open(os.path.join(HERE, 'review_cuts.json'), 'w'), indent=1)
    np.savez_compressed(os.path.join(HERE, 'review_cuts.npz'), **store)
