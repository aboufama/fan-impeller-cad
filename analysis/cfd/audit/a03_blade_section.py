#!/usr/bin/env python3
"""Audit step: blade sections of deliverables/fan.stl on cylinders r = const (unrolled: s = r*theta, z).
Reports chord, chord (stagger) angle from the plane of rotation, camber, thickness, and which end is which."""
import numpy as np, trimesh, json
ROOT = "/home/user/fan-impeller-cad"
m = trimesh.load(f"{ROOT}/deliverables/fan.stl", process=False)
V, F = m.vertices, m.faces
out = {}
for R in (50.0, 60.0, 70.0, 80.0, 90.0, 100.0):
    r = np.hypot(V[:, 0], V[:, 1])
    d = r - R
    tri = F[(np.sign(d[F]).min(axis=1) < 0) & (np.sign(d[F]).max(axis=1) > 0)]
    pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        da, db = d[tri[:, a]], d[tri[:, b]]
        cut = (da * db) < 0
        t = da[cut] / (da[cut] - db[cut])
        pts.append(V[tri[cut, a]] + t[:, None] * (V[tri[cut, b]] - V[tri[cut, a]]))
    P = np.vstack(pts)
    th = np.arctan2(P[:, 1], P[:, 0])
    # isolate one blade: cluster by angle gaps
    order = np.argsort(th); ths = th[order]
    gaps = np.where(np.diff(ths) > np.radians(3))[0]
    # take the cluster that does not wrap around +-pi
    bounds = np.r_[0, gaps + 1, len(ths)]
    best = None
    for i in range(len(bounds) - 1):
        seg = order[bounds[i]:bounds[i + 1]]
        if ths[bounds[i]] > -np.pi + 0.2 and ths[bounds[i + 1] - 1] < np.pi - 0.2 and len(seg) > 50:
            best = seg; break
    Q = P[best]; thq = th[best]
    s = R * thq; z = Q[:, 2]           # s increases with theta (CCW seen from +Z)
    # chord: the two points farthest apart
    X = np.c_[s, z]
    from scipy.spatial import ConvexHull
    from scipy.spatial.distance import pdist, squareform
    H = X[ConvexHull(X).vertices]
    D = squareform(pdist(H)); i, j = np.unravel_index(D.argmax(), D.shape)
    A, B = H[i], H[j]
    if A[0] > B[0]:
        A, B = B, A                    # A = low-theta end, B = high-theta end
    chord = np.linalg.norm(B - A)
    e = (B - A) / chord; nrm = np.array([-e[1], e[0]])
    xi = (X - A) @ e; eta = (X - A) @ nrm
    # thickness and camber along the chord
    bins = np.linspace(0, chord, 41); mid = 0.5 * (bins[1:] + bins[:-1])
    up = np.array([eta[(xi >= bins[k]) & (xi < bins[k + 1])].max() if ((xi >= bins[k]) & (xi < bins[k + 1])).any() else np.nan for k in range(40)])
    lo = np.array([eta[(xi >= bins[k]) & (xi < bins[k + 1])].min() if ((xi >= bins[k]) & (xi < bins[k + 1])).any() else np.nan for k in range(40)])
    thick = up - lo; camber = 0.5 * (up + lo)
    ang = np.degrees(np.arctan2(B[1] - A[1], B[0] - A[0]))   # angle of the chord from the +theta direction toward +z
    kmax = np.nanargmax(np.abs(camber))
    out[R] = dict(r_mm=R, chord_mm=float(chord), chord_angle_from_plane_deg=float(ang),
                  lowTheta_end_s_z=[float(A[0]), float(A[1])], highTheta_end_s_z=[float(B[0]), float(B[1])],
                  max_thickness_mm=float(np.nanmax(thick)), median_thickness_mm=float(np.nanmedian(thick)),
                  thickness_near_lowTheta_end_mm=float(np.nanmean(thick[1:4])), thickness_near_highTheta_end_mm=float(np.nanmean(thick[-4:-1])),
                  max_camber_mm=float(camber[kmax]), max_camber_at_chord_frac=float(mid[kmax] / chord),
                  camber_over_chord=float(camber[kmax] / chord),
                  solidity=float(6 * chord / (2 * np.pi * R)),
                  camberline_xi_eta=[[float(a), float(b)] for a, b in zip(mid, camber)],
                  theta_span_deg=float(np.degrees(thq.max() - thq.min())))
    print(f"r={R:5.1f} chord={chord:6.2f} mm  angle={ang:7.2f} deg  lowTheta end (s,z)=({A[0]:.1f},{A[1]:.1f}) highTheta end=({B[0]:.1f},{B[1]:.1f})"
          f"  tmax={np.nanmax(thick):.2f} tmed={np.nanmedian(thick):.2f}  camber={camber[kmax]:+.2f} mm at {mid[kmax]/chord:.2f}c  solidity={6*chord/(2*np.pi*R):.2f}")
    # local surface angles near both ends (mean camber-line slope over the first / last 15 % of the chord)
    ok = ~np.isnan(camber)
    for nm, sel in (("lowTheta", (mid < 0.15 * chord) & ok), ("highTheta", (mid > 0.85 * chord) & ok)):
        if sel.sum() >= 2:
            sl = np.polyfit(mid[sel], camber[sel], 1)[0]
            out[R][f"camber_slope_{nm}_deg"] = float(np.degrees(np.arctan(sl)))
            print(f"      camber-line angle rel. chord near {nm} end: {np.degrees(np.arctan(sl)):+.1f} deg -> metal angle from plane {ang + np.degrees(np.arctan(sl)):.1f} deg")
            out[R][f"metal_angle_{nm}_deg"] = float(ang + np.degrees(np.arctan(sl)))
json.dump(out, open("a03_blade_sections.json", "w"), indent=1)
