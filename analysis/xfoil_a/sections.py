#!/usr/bin/env python3
"""Step 1: cylindrical sections of the PARAMETRIC blade surface -> sections_a.json

Same logic as analysis/extract_sections.py (cut of the blade mid-surface with cylinders about the fan axis,
unrolled to u = r*theta, z), but for N_STATIONS radii, with the cut ends placed exactly on the CAD outline and
with the XFOIL profile of every station built from the camber line plus the plate thickness.

    python3 sections.py            # ~1 minute

Aerofoil frame used from here on (counter-clockwise rotation seen from +Z):
    x from the LEADING edge (the high-z edge) to the trailing edge (the low-z edge), along the chord, 0..1
    y normal to the chord, positive on the side that has a +Z component  (= suction side; thrust on the blade is +Z)
"""
import json, math, os, sys
import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from shapely.geometry import Polygon
import shapely

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "model")); sys.path.insert(0, os.path.join(ROOT, "deliverables"))
import fanmodel as fm, cad, round_rim as rr, build_cad as bc      # noqa: E402  (read-only use of the CAD model)

N_STATIONS = 240          # strips of equal width between the hub wall and (tip radius - TIP_STOP)
TIP_STOP = 0.5            # mm
MIN_CHORD = 8.0           # mm, stations with a shorter chord are dropped (reported)
N_CAMBER = 101            # points of the stored camber line (uniform in x/c)
# ---- XFOIL profile: plate of the local thickness t around the camber line -------------------------------------
LE_ELLIPSE = 1.0          # leading edge: semi-ellipse, length along the camber line = LE_ELLIPSE * t  (2:1 ellipse)
TE_TAPER = 6.0            # trailing edge: thickness tapers parabolically over the last TE_TAPER * t ...
TE_GAP = 0.10             # ... to a blunt base of TE_GAP * t (XFOIL treats a small base with its blunt-TE model)
LE_MAX_FRAC, TE_MAX_FRAC = 0.20, 0.35   # caps of the two lengths as a share of the chord (only bind near the tip)
N_SIDE = 140              # coordinate points per side handed to XFOIL (it re-panels them)


def thickness_form(x, t_c, le=LE_ELLIPSE, te=TE_TAPER, gap=TE_GAP):
    """Half thickness / chord at chord fractions x (0 = leading edge)."""
    l_le = min(le * t_c, LE_MAX_FRAC)
    l_te = min(te * t_c, TE_MAX_FRAC)
    g = np.ones_like(x)
    m = x < l_le
    g[m] = np.sqrt(np.clip(1.0 - (1.0 - x[m] / l_le) ** 2, 0.0, 1.0))
    m = x > 1.0 - l_te
    g[m] = 1.0 - (1.0 - gap) * ((x[m] - (1.0 - l_te)) / l_te) ** 2     # no kink where the taper starts
    return 0.5 * t_c * g, l_le, l_te


def profile(xc, yc, t_c, n_side=N_SIDE, **kw):
    """Closed XFOIL contour (upper TE -> LE -> lower TE) from the camber line (aerofoil frame) and thickness."""
    cs = CubicSpline(xc, yc)
    b = np.linspace(0.0, math.pi, n_side)
    x = 0.5 * (1.0 - np.cos(b))                       # cosine spacing: dense at both edges
    # extra density at the nose: blend with a quadratic clustering
    x = np.unique(np.r_[x, np.linspace(0.0, 1.0, 30) ** 2 * min(2.0 * t_c, 0.2)])
    h, l_le, l_te = thickness_form(x, t_c, **kw)
    y = cs(x); th = np.arctan(cs(x, 1))
    xu, yu = x - h * np.sin(th), y + h * np.cos(th)
    xl, yl = x + h * np.sin(th), y - h * np.cos(th)
    X = np.r_[xu[::-1], xl[1:]]; Y = np.r_[yu[::-1], yl[1:]]
    return X, Y, l_le, l_te


def main():
    p = fm.load_params(os.path.join(ROOT, "deliverables", "fan_params.json"))
    blade = fm.Blade(cad._no_azimuth(p))
    rr.OUTLINE_GROW = bc.EDGE["outline_compensation"]
    c, _, _ = rr.smooth_outline(blade, n=2000)                    # the outline used by the CAD (pattern x, y)
    poly = Polygon(c)
    # mid-surface on a fine pattern grid (tensor-product evaluation of the same B-spline as Blade.eval)
    xs = np.linspace(c[:, 0].min(), c[:, 0].max(), 2401)
    ys = np.linspace(c[:, 1].min(), c[:, 1].max(), 3001)
    Bu = fm.bspline_basis(blade.ku, blade.deg, xs); Bv = fm.bspline_basis(blade.kv, blade.deg, ys)
    Bu1 = fm.bspline_basis(blade.ku, blade.deg, xs, 1); Bv1 = fm.bspline_basis(blade.kv, blade.deg, ys, 1)
    S = np.einsum("ia,jb,abk->ijk", Bu, Bv, blade.P)
    Sx = np.einsum("ia,jb,abk->ijk", Bu1, Bv, blade.P)
    Sy = np.einsum("ia,jb,abk->ijk", Bu, Bv1, blade.P)
    Nrm = np.cross(Sx, Sy); Nrm /= np.linalg.norm(Nrm, axis=2, keepdims=True)
    chk, _, _, _ = blade.eval(xs[[100, 900, 2000]], ys[[50, 1500, 2900]])
    assert np.abs(chk - S[[100, 900, 2000], [50, 1500, 2900]]).max() < 1e-9
    Rg = np.hypot(S[..., 0], S[..., 1])
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    inside = shapely.contains_xy(poly, X.ravel(), Y.ravel()).reshape(X.shape)
    h = p["hub"]
    r_hub = float(fm.hub_outer_radius(p, -0.6 * abs(h["z_bottom"])))
    r_tip = float(Rg[inside].max())
    # dense outline (for the exact ends of every cut)
    cd, _, _ = rr.smooth_outline(blade, n=12000)
    cd = np.vstack([cd, cd[:1]])
    So, _, _, _ = blade.eval(cd[:, 0], cd[:, 1])
    Ro = np.hypot(So[:, 0], So[:, 1])

    r_out = r_tip - TIP_STOP
    dr = (r_out - r_hub) / N_STATIONS
    radii = r_hub + (np.arange(N_STATIONS) + 0.5) * dr
    out = {"units": "mm, degrees", "n_blades": int(p["global"]["n_blades"]), "r_hub_wall": r_hub, "r_tip": r_tip,
           "r_last_strip_outer": r_out, "strip_width": dr, "n_requested": N_STATIONS,
           "thickness_root": p["blade"]["thickness"], "thickness_tip": p["blade"]["thickness_tip"],
           "rim_round": bc.EDGE["blade_rim_round"],
           "profile_rule": {
               "frame": "x from the leading edge (HIGH-z edge) to the trailing edge (LOW-z edge), y toward +Z (suction side)",
               "camber": "cut of the CAD mid-surface with the cylinder, unrolled; cubic spline through %d points" % N_CAMBER,
               "thickness": "constant plate thickness t (CAD law, measured in the cylindrical cut) laid off normal to the camber line",
               "leading_edge": "semi-ellipse, length %.1f t along the camber line (cap %.2f c)" % (LE_ELLIPSE, LE_MAX_FRAC),
               "trailing_edge": "parabolic taper of the thickness, t(s) = t [1 - (1 - %.2f) s^2], over the last %.1f t "
                                "(cap %.2f c), s = 0 at the start of the taper, 1 at the trailing edge; "
                                "base (trailing-edge gap) %.2f t" % (TE_GAP,
                   TE_TAPER, TE_MAX_FRAC, TE_GAP),
               "LE_ELLIPSE": LE_ELLIPSE, "TE_TAPER": TE_TAPER, "TE_GAP": TE_GAP},
           "conventions": {"z": "+Z out of the closed hub face; the cup opens toward -Z (motor side)",
                           "theta": "counter-clockwise seen from +Z", "u": "r * theta, so +u is the ccw direction",
                           "pitch_deg": "angle of the chord line above the plane of rotation",
                           "camber_x / camber_y": "aerofoil frame, fractions of the chord"},
           "sections": [], "dropped": []}
    ii = np.arange(len(xs))
    for k, r in enumerate(radii):
        d = Rg - r
        sgn = d[:, :-1] * d[:, 1:] <= 0
        I, J = np.where(sgn)
        t = (r - Rg[I, J]) / (Rg[I, J + 1] - Rg[I, J] + 1e-15)
        yv = ys[J] + t * (ys[J + 1] - ys[J])
        ok = shapely.contains_xy(poly, xs[I], yv)
        I, J, t, yv = I[ok], J[ok], t[ok], yv[ok]
        P = S[I, J] + t[:, None] * (S[I, J + 1] - S[I, J])
        Nn = Nrm[I, J] + t[:, None] * (Nrm[I, J + 1] - Nrm[I, J])
        ypat = yv
        # exact ends: where the outline crosses the cylinder
        do = Ro - r
        ko = np.where(do[:-1] * do[1:] < 0)[0]
        to = (r - Ro[ko]) / (Ro[ko + 1] - Ro[ko])
        Pe = So[ko] + to[:, None] * (So[ko + 1] - So[ko])
        ye = cd[ko, 1] + to * (cd[ko + 1, 1] - cd[ko, 1])
        xe = cd[ko, 0] + to * (cd[ko + 1, 0] - cd[ko, 0])
        _, _, _, ne = blade.eval(xe, ye)
        n_out_cross = len(ko)
        P = np.vstack([P, Pe]); Nn = np.vstack([Nn, ne]); ypat = np.r_[ypat, ye]
        th = np.unwrap(np.arctan2(P[:, 1], P[:, 0]))
        o = np.argsort(th); th, P, Nn, ypat = th[o], P[o], Nn[o], ypat[o]
        z = P[:, 2]
        u = r * (th - th[0])
        # largest gap between neighbours: a cut that leaves the blade and re-enters would show here
        max_gap = float(np.max(np.hypot(np.diff(u), np.diff(z))))
        lo_first = z[0] < z[-1]                                    # is the cw end the low-z end?
        if not lo_first:
            u, z, Nn, ypat, P = (u[-1] - u)[::-1], z[::-1], Nn[::-1], ypat[::-1], P[::-1]
        du, dz = u[-1] - u[0], z[-1] - z[0]
        chord = math.hypot(du, dz)
        t_hat = np.array([du, dz]) / chord
        n_hat = np.array([-t_hat[1], t_hat[0]])
        if n_hat[1] < 0:
            n_hat = -n_hat
        rel = np.column_stack([u - u[0], z - z[0]])
        xc = rel @ t_hat / chord                                   # 0 at the low-z edge
        yc = rel @ n_hat / chord
        keep = np.r_[True, np.diff(xc) > 1e-7]
        xc, yc, Nn, ypat, P = xc[keep], yc[keep], Nn[keep], ypat[keep], P[keep]
        # plate thickness as it appears in the cylindrical cut
        er = np.column_stack([P[:, 0], P[:, 1]]) / np.hypot(P[:, 0], P[:, 1])[:, None]
        n_r = np.einsum("ij,ij->i", Nn[:, :2], er)
        t_loc = blade.thickness(ypat) / np.sqrt(np.clip(1.0 - n_r ** 2, 1e-6, None))
        thick = float(np.trapezoid(t_loc, xc) / (xc[-1] - xc[0]))
        if chord < MIN_CHORD:
            out["dropped"].append({"r": float(r), "chord": chord})
            continue
        # aerofoil frame: x from the HIGH-z (leading) edge
        xa, ya = (1.0 - xc)[::-1], yc[::-1]
        g = np.linspace(0.0, 1.0, N_CAMBER)
        cam = PchipInterpolator(xa, ya)(g); cam[0] = cam[-1] = 0.0
        Xp, Yp, l_le, l_te = profile(g, cam, thick / chord)
        im = int(np.argmax(np.abs(cam)))
        out["sections"].append({
            "i": len(out["sections"]), "r": float(r), "dr": dr, "chord": chord,
            "pitch_deg": math.degrees(math.atan2(abs(dz), abs(du))),
            "low_edge_is": "cw" if lo_first else "ccw", "z_te": float(z[0]), "z_le": float(z[-1]),
            "theta_span_deg": math.degrees(abs(th[-1] - th[0])),
            "solidity": out["n_blades"] * chord / (2 * math.pi * r),
            "thickness": thick, "thickness_min": float(t_loc.min()), "thickness_max": float(t_loc.max()),
            "t_over_c": thick / chord, "max_camber_frac": float(cam[im]), "max_camber_at_x": float(g[im]),
            "le_ellipse_len_c": l_le, "te_taper_len_c": l_te, "n_cut_points": int(len(xc)),
            "n_outline_crossings": int(n_out_cross), "max_point_gap_mm": max_gap,
            "camber_x": g.tolist(), "camber_y": cam.tolist(),
            "profile_x": np.round(Xp, 6).tolist(), "profile_y": np.round(Yp, 6).tolist()})
    span = r_tip - r_hub
    out["n_sections"] = len(out["sections"])
    out["span_share_not_covered"] = {
        "tip_stop_mm": TIP_STOP, "tip_stop_share_of_span": TIP_STOP / span,
        "dropped_for_short_chord": len(out["dropped"]),
        "dropped_share_of_span": len(out["dropped"]) * dr / span}
    json.dump(out, open(os.path.join(HERE, "sections_a.json"), "w"))
    print("r_hub %.3f r_tip %.3f  strips %d of width %.4f mm, kept %d, dropped %d" % (
        r_hub, r_tip, N_STATIONS, dr, len(out["sections"]), len(out["dropped"])))
    for s in out["sections"][::10] + out["sections"][-3:]:
        print("r %7.2f chord %6.2f pitch %6.2f low=%s sol %.3f t %.3f (%.3f..%.3f) t/c %.4f camber %+.4f at x %.2f "
              "npts %d cross %d gap %.3f" % (s["r"], s["chord"], s["pitch_deg"], s["low_edge_is"], s["solidity"],
                                             s["thickness"], s["thickness_min"], s["thickness_max"], s["t_over_c"],
                                             s["max_camber_frac"], s["max_camber_at_x"], s["n_cut_points"],
                                             s["n_outline_crossings"], s["max_point_gap_mm"]))


if __name__ == "__main__":
    main()
