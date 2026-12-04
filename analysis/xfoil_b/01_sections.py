#!/usr/bin/env python3
"""Builder B, step 1: blade sections straight from the solid (deliverables/fan.stl).

For each of N_SEC cylinders r = const the triangle mesh is intersected exactly
(edge/cylinder crossings, chained through shared mesh edges into closed loops), the
loops are unrolled to the plane (s = r*theta, z), one blade is taken (the six are
compared), and chord, pitch, mid-line and thickness are derived from the outline itself.
The profile handed to XFOIL is then built from the fitted mid-line and the measured
plate thickness (see build_profile()).

Outputs: sections_b.json (table), sections_b.npz (outlines, mid-lines, XFOIL coordinates),
         fig_sections_check.png (diagnostic).
"""
import json, os, sys
from collections import defaultdict
import numpy as np
import trimesh
from scipy.spatial.distance import pdist, squareform
from common import *

mesh = trimesh.load(STL)
V = np.asarray(mesh.vertices, float)        # mm
F = np.asarray(mesh.faces)
RV2 = V[:, 0] ** 2 + V[:, 1] ** 2


def cut_cylinder(R):
    """Exact intersection of the triangle mesh with the cylinder x^2+y^2=R^2.
    Returns list of closed loops (n,3) and the number of open chain nodes (0 if clean)."""
    inside = RV2 >= R * R
    sf = inside[F]
    n = sf.sum(1)
    idx = np.where((n == 1) | (n == 2))[0]
    adj = defaultdict(list)
    pos = {}
    for k in idx:
        tri = F[k]; st = sf[k]
        ks = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if st[a] != st[b]:
                i, j = int(tri[a]), int(tri[b])
                key = (i, j) if i < j else (j, i)
                if key not in pos:
                    p0 = V[key[0]]; d = V[key[1]] - p0
                    A = d[0] ** 2 + d[1] ** 2
                    B = 2 * (p0[0] * d[0] + p0[1] * d[1])
                    C = p0[0] ** 2 + p0[1] ** 2 - R * R
                    disc = np.sqrt(max(B * B - 4 * A * C, 0.0))
                    t1 = (-B + disc) / (2 * A); t2 = (-B - disc) / (2 * A)
                    t = t1 if 0.0 <= t1 <= 1.0 else t2
                    t = min(max(t, 0.0), 1.0)
                    pos[key] = p0 + t * d
                ks.append(key)
        adj[ks[0]].append(ks[1]); adj[ks[1]].append(ks[0])
    nbad = sum(1 for v in adj.values() if len(v) != 2)
    seen = set(); loops = []
    for k0 in adj:
        if k0 in seen:
            continue
        loop = [k0]; seen.add(k0); prev = None; cur = k0
        while True:
            nb = adj[cur]
            nxt = nb[0] if nb[0] != prev else nb[1]
            if nxt == k0 or nxt in seen:
                break
            loop.append(nxt); seen.add(nxt); prev, cur = cur, nxt
        loops.append(np.array([pos[k] for k in loop]))
    return loops, nbad


def unroll(L, R):
    th = np.unwrap(np.arctan2(L[:, 1], L[:, 0]))
    return np.c_[R * th, L[:, 2]], th


def dedupe(P, tol=1e-7):
    keep = [0]
    for i in range(1, len(P)):
        if np.hypot(*(P[i] - P[keep[-1]])) > tol:
            keep.append(i)
    if np.hypot(*(P[keep[-1]] - P[keep[0]])) <= tol and len(keep) > 1:
        keep.pop()
    return P[keep]


def poly_dist(P, Q):
    """max over points of P of the distance to the closed polyline Q."""
    A = Q; B = np.roll(Q, -1, axis=0)
    d = B - A; L2 = (d ** 2).sum(1); L2[L2 == 0] = 1e-30
    out = 0.0
    for p in P:
        t = np.clip(((p - A) * d).sum(1) / L2, 0, 1)
        c = A + t[:, None] * d
        out = max(out, np.sqrt(((p - c) ** 2).sum(1).min()))
    return out


def fit_circle(Q):
    """algebraic least-squares circle through points Q (n,2): centre, radius."""
    A = np.c_[2 * Q, np.ones(len(Q))]
    sol, *_ = np.linalg.lstsq(A, (Q ** 2).sum(1), rcond=None)
    cen = sol[:2]
    return cen, float(np.sqrt(sol[2] + cen @ cen))


def end_points(P):
    """Leading and trailing edge points of a closed outline P (n,2) in (s,z), mm.
    Start: the two vertices that are farthest apart. Refinement (removes the facet noise of the
    STL at the rounded edges): a circle is fitted to the outline vertices of each rounded end
    (those within 0.3*t_local of the extreme vertex, measured along the chord), and the end
    points are taken where the line through the two circle centres leaves the circles."""
    D = squareform(pdist(P))
    i, j = np.unravel_index(D.argmax(), D.shape)
    if P[i, 1] < P[j, 1]:
        i, j = j, i                        # i = leading edge (high z)
    LE, TE = P[i].copy(), P[j].copy()
    info = {}
    for it in range(3):
        c = np.hypot(*(TE - LE)); e = (TE - LE) / c
        x = (P - LE) @ e
        y = (P - LE) @ np.array([-e[1], e[0]])
        # local thickness from the outline width normal to the chord near each end
        ends = []
        for sgn, x0 in ((+1, 0.0), (-1, c)):
            d = sgn * (x - x0)                      # distance into the blade from the end
            band = (d > 1.5) & (d < 4.0)
            tl = (y[band].max() - y[band].min()) if band.sum() > 3 else 1.8
            tl = min(tl, 0.5 * c)
            sel = d < 0.30 * tl
            if sel.sum() < 5:
                sel = d < 0.45 * tl
            if sel.sum() < 4:
                ends.append((None, None)); continue
            ends.append(fit_circle(P[sel]))
        if ends[0][0] is None or ends[1][0] is None:
            break
        (c1, r1), (c2, r2) = ends
        u = (c1 - c2) / np.hypot(*(c1 - c2))
        LE = c1 + r1 * u; TE = c2 - r2 * u
        info = dict(r_le=r1, r_te=r2)
    return LE, TE, P[i], P[j], info


def analyse_outline(P):
    """P (n,2) closed outline in (s,z) mm. Chord frame: x from the leading edge (high-z end) to the
    trailing edge, y toward +z (the convex / suction side), both divided by the chord."""
    LE, TE, LEv, TEv, info = end_points(P)
    c = float(np.hypot(*(TE - LE)))
    e = (TE - LE) / c
    pitch = np.degrees(np.arctan2(LE[1] - TE[1], LE[0] - TE[0]))
    nrm = np.array([e[1], -e[0]])
    if nrm[1] < 0:
        nrm = -nrm                        # toward +z
    X = (P - LE) @ e / c
    Y = (P - LE) @ nrm / c
    n = len(P)
    i = int(np.argmin(X)); j = int(np.argmax(X))
    if i < j:
        a = np.arange(i, j + 1); b = np.r_[np.arange(j, n), np.arange(0, i + 1)][::-1]
    else:
        a = np.r_[np.arange(i, n), np.arange(0, j + 1)]; b = np.arange(j, i + 1)[::-1]
    sa = np.c_[X[a], Y[a]]; sb = np.c_[X[b], Y[b]]
    xg = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 241)))
    def side(sd):
        o = np.argsort(sd[:, 0], kind='stable')
        return np.interp(xg, sd[o, 0], sd[o, 1])
    ya = side(sa); yb = side(sb)
    yu = np.maximum(ya, yb); yl = np.minimum(ya, yb)
    yc = 0.5 * (yu + yl)
    tn = yu - yl
    cv = float(np.hypot(*(TEv - LEv)))
    pv = float(np.degrees(np.arctan2(LEv[1] - TEv[1], LEv[0] - TEv[0])))
    return dict(c=c, pitch=pitch, LE=LE, TE=TE, X=X, Y=Y, xg=xg, yu=yu, yl=yl, yc=yc, tn=tn,
                c_vertex=cv, pitch_vertex=pv, r_le=info.get('r_le', np.nan), r_te=info.get('r_te', np.nan))


CAMBER_DEG = 8


def fit_camber(xg, yc, tn):
    """mid-line = polynomial (degree CAMBER_DEG) fitted to the mean of the two outline sides,
    using only chord stations at least 0.8 local thicknesses away from either end (clear of the
    rounded edges); two passes so the thickness used for the limits is the plate thickness."""
    t = float(np.median(tn[(xg > 0.25) & (xg < 0.75)]))
    for _ in range(2):
        lo = min(0.8 * t, 0.2); hi = 1 - lo
        m = (xg >= lo) & (xg <= hi)
        deg = CAMBER_DEG if lo < 0.08 else 4
        coef = np.polyfit(2 * xg[m] - 1, yc[m], deg)
        dy = np.polyval(np.polyder(coef), 2 * xg - 1) * 2
        tl = tn * np.cos(np.arctan(dy))
        t = float(np.median(tl[(xg > 0.25) & (xg < 0.75)]))
    res = np.polyval(coef, 2 * xg[m] - 1) - yc[m]
    return coef, t, tl, float(np.sqrt((res ** 2).mean())), float(np.abs(res).max()), lo


def camber_eval(coef, x, lo=0.0):
    """mid-line ordinate and slope; outside [lo, 1-lo] the line is continued along its tangent."""
    x = np.asarray(x, float)
    xc = np.clip(x, lo, 1 - lo)
    y = np.polyval(coef, 2 * xc - 1)
    dy = np.polyval(np.polyder(coef), 2 * xc - 1) * 2
    y = y + dy * (x - xc)
    return y, dy


TE_GAP = 0.002          # trailing-edge thickness handed to XFOIL, fraction of chord
TAPER_T = 4.0           # the tail taper starts this many plate thicknesses ahead of the trailing edge
NOSE_ASPECT = 1.0       # nose cap = semi-ellipse, length = NOSE_ASPECT * t/2 (1.0 = semicircle, as built)


def build_profile(coef, t, lo, n_side=140, n_nose=41, nose_aspect=NOSE_ASPECT, te_gap=TE_GAP,
                  taper_t=TAPER_T, as_built=False):
    """Outline (x/c, y/c) ordered upper trailing edge -> nose -> lower trailing edge.

    Plate of constant thickness t on the fitted mid-line:
      nose : cap centred on the mid-line at x = a (a = nose_aspect*t/2): semi-ellipse with
             semi-axes a (along the local mid-line tangent) and t/2 (normal) -- a semicircle
             of radius t/2 for nose_aspect = 1, which is what the solid has
      body : the two faces are the mid-line offset by +-t/2 along its normal
      tail : as_built=True -> the same round cap as at the nose (the real blade; used only
             for checking the reconstruction against the STL outline);
             as_built=False (XFOIL) -> from x = 1 - taper_t*t the offset falls linearly from
             t/2 to te_gap/2 at x = 1, the mid-line being continued along its tangent.
    """
    a = min(nose_aspect * t / 2, 0.2)
    lt = min(taper_t * t, 0.45)
    x_end = 1 - t / 2 if as_built else 1.0
    # body stations, clustered toward both ends
    b = np.linspace(0, np.pi, n_side)
    xs = a + (x_end - a) * 0.5 * (1 - np.cos(b))
    half = np.full_like(xs, t / 2)
    if not as_built:
        mt = xs > 1 - lt
        half[mt] = te_gap / 2 + (t / 2 - te_gap / 2) * (1 - xs[mt]) / lt
    yc, dyc = camber_eval(coef, xs, lo)
    th = np.arctan(dyc)
    up = np.c_[xs - half * np.sin(th), yc + half * np.cos(th)]
    dn = np.c_[xs + half * np.sin(th), yc - half * np.cos(th)]
    # nose cap about (a, yc(a))
    c0 = np.array([a, float(yc[0])]); tng = np.array([np.cos(th[0]), np.sin(th[0])])
    nrm = np.array([-np.sin(th[0]), np.cos(th[0])])
    ang = np.linspace(0, np.pi, n_nose)[1:-1]
    nose = c0 + np.outer(np.cos(ang), nrm) * (t / 2) - np.outer(np.sin(ang), tng) * a
    parts = [up[::-1], nose, dn]
    if as_built:
        c1 = np.array([x_end, float(yc[-1])]); tg1 = np.array([np.cos(th[-1]), np.sin(th[-1])])
        n1 = np.array([-np.sin(th[-1]), np.cos(th[-1])])
        tail = c1 - np.outer(np.cos(ang), n1) * (t / 2) + np.outer(np.sin(ang), tg1) * (t / 2)
        parts.append(tail)
    return np.vstack(parts)


def main():
    edges = np.linspace(R_HUB, R_TIP, N_SEC + 1) * 1e3     # mm
    rmid = 0.5 * (edges[:-1] + edges[1:])
    rows = []; store = {}
    th_ref = None
    for k, R in enumerate(rmid):
        Rcut = R
        loops, nbad = cut_cylinder(Rcut)
        note = ''
        # the innermost strip(s) can fall inside the root fillet where blades and hub form one loop:
        # move the cut outward (inside the same strip if possible) until six separate blade loops appear
        tries = 0
        while (len(loops) != NB or nbad) and tries < 40:
            Rcut += 0.02; tries += 1
            loops, nbad = cut_cylinder(Rcut)
            note = 'cut moved outward to clear the root fillet'
        if len(loops) != NB:
            raise RuntimeError(f'no clean six-blade cut near r={R}')
        outl = []
        for L in loops:
            P, th = unroll(L, Rcut)
            outl.append((th.mean(), dedupe(P)))
        # reference blade: follow the same blade from cut to cut
        if th_ref is None:
            th_ref = min(o[0] for o in outl if o[0] > 0)
        cand = [(abs(((o[0] - th_ref + np.pi) % (2 * np.pi)) - np.pi), n) for n, o in enumerate(outl)]
        n0 = min(cand)[1]
        th0, P0 = outl[n0]
        th_ref = th0
        A0 = analyse_outline(P0)
        # the other five blades, rotated onto the reference one
        cs = []; ps = []; dmax = 0.0
        for n, (thm, P) in enumerate(outl):
            A = analyse_outline(P)
            cs.append(A['c']); ps.append(A['pitch'])
            if n != n0:
                kk = np.round((thm - th0) / (np.pi / 3))
                Pr = P - np.array([Rcut * kk * np.pi / 3, 0.0])
                dmax = max(dmax, poly_dist(Pr, P0))
        xg = A0['xg']; yc = A0['yc']; tn = A0['tn']
        c = A0['c']
        coef, t0, t_loc, rms, emax, lo = fit_camber(xg, yc, tn)
        ycf, dycf = camber_eval(coef, xg, lo)
        mid = (xg > 0.25) & (xg < 0.75)
        imax = np.argmax(np.abs(ycf))
        prof = build_profile(coef, t0, lo)
        # check: plate with both edges round (as built) against the STL outline
        asb = build_profile(coef, t0, lo, as_built=True)
        dev_recon = poly_dist(np.c_[A0['X'], A0['Y']] * c, asb * c)
        U = OMEGA * R * 1e-3
        rows.append(dict(
            i=k, r_mm=float(R), r_cut_mm=float(Rcut), dr_mm=float(edges[k + 1] - edges[k]),
            chord_mm=float(c), pitch_deg=float(A0['pitch']),
            thickness_mm=float(t0 * c), t_over_c=float(t0),
            thickness_min_mm=float(t_loc[mid].min() * c), thickness_max_mm=float(t_loc[mid].max() * c),
            camber_max_frac=float(ycf[imax]), camber_max_x=float(xg[imax]),
            camber_pos_max_frac=float(ycf.max()), camber_neg_min_frac=float(ycf.min()),
            camber_slope_le_deg=float(np.degrees(np.arctan(camber_eval(coef, 0.02, lo)[1]))),
            camber_slope_te_deg=float(np.degrees(np.arctan(camber_eval(coef, 0.98, lo)[1]))),
            camber_fit_rms_mm=float(rms * c), camber_fit_max_mm=float(emax * c), camber_fit_lo=float(lo),
            recon_as_built_maxdev_mm=float(dev_recon),
            edge_radius_le_mm=float(A0['r_le']), edge_radius_te_mm=float(A0['r_te']),
            chord_vertex_mm=float(A0['c_vertex']), pitch_vertex_deg=float(A0['pitch_vertex']),
            le_s_mm=float(A0['LE'][0]), le_z_mm=float(A0['LE'][1]),
            te_s_mm=float(A0['TE'][0]), te_z_mm=float(A0['TE'][1]),
            le_theta_deg=float(np.degrees(A0['LE'][0] / Rcut)), te_theta_deg=float(np.degrees(A0['TE'][0] / Rcut)),
            solidity=float(NB * c / (2 * np.pi * R)),
            six_blade_chord_spread_mm=float(max(cs) - min(cs)),
            six_blade_pitch_spread_deg=float(max(ps) - min(ps)),
            six_blade_outline_maxdev_mm=float(dmax),
            n_outline_pts=int(len(P0)), U_ms=float(U), Re_static=float(U * c * 1e-3 / NU),
            camber_coef=[float(v) for v in coef], note=note))
        store[f'outline_{k}'] = np.c_[A0['X'], A0['Y']]
        store[f'mid_{k}'] = np.c_[xg, A0['yu'], A0['yl'], yc, ycf, t_loc]
        store[f'prof_{k}'] = prof
        if k % 20 == 0 or k == N_SEC - 1:
            r_ = rows[-1]
            print(f"{k:3d} r={R:7.3f} c={c:6.2f} pitch={r_['pitch_deg']:6.2f} t={r_['thickness_mm']:.3f} "
                  f"camb={r_['camber_max_frac']:+.4f}@{r_['camber_max_x']:.2f} fit rms={r_['camber_fit_rms_mm']:.4f} "
                  f"max={r_['camber_fit_max_mm']:.4f} recon={r_['recon_as_built_maxdev_mm']:.3f} rLE={r_['edge_radius_le_mm']:.2f} rTE={r_['edge_radius_te_mm']:.2f} six: dc={r_['six_blade_chord_spread_mm']:.4f} "
                  f"dpitch={r_['six_blade_pitch_spread_deg']:.4f} dev={dmax:.4f} {note}", flush=True)
    meta = dict(
        source='deliverables/fan.stl cut with %d cylinders (own edge/cylinder intersection)' % N_SEC,
        n_sections=N_SEC, r_hub_mm=R_HUB * 1e3, r_tip_mm=R_TIP * 1e3,
        definitions=dict(
            chord='distance between the two outline points that are farthest apart in the unrolled plane (r*theta, z)',
            leading_edge='the high-z end of that line (leads for counter-clockwise rotation seen from +Z)',
            pitch='angle of the chord line above the plane of rotation',
            mid_line='mean of the two outline sides at equal chord station, fitted by a polynomial of degree 8 over the stations at least 0.8 thicknesses from either end',
            end_points='farthest pair of outline vertices, refined by fitting a circle to the vertices of each rounded edge and taking the points where the line of centres leaves the circles',
            thickness='side-to-side distance normal to the fitted mid-line, median over 25-75 % chord',
            camber='mid-line ordinate / chord, positive toward +z (convex face up-stream = suction side)'),
        xfoil_profile=dict(te_gap_frac_chord=TE_GAP, taper_start_thicknesses=TAPER_T, nose_aspect=NOSE_ASPECT,
                           text='fitted mid-line + constant measured plate thickness applied normal to it; '
                                'nose = semicircle of radius t/2 centred on the mid-line, as built; '
                                'tail: the as-built full-round edge is replaced by a linear taper of the thickness that starts '
                                '4 plate thicknesses ahead of the trailing edge and ends with a gap of 0.2 % chord at x/c = 1, '
                                'the mid-line being continued along its tangent'))
    json.dump(dict(meta=meta, sections=rows), open(os.path.join(HERE, 'sections_b.json'), 'w'), indent=1)
    np.savez_compressed(os.path.join(HERE, 'sections_b.npz'), **store)
    print('sections written:', len(rows))


if __name__ == '__main__':
    main()
