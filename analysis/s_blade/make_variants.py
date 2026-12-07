"""Less-S and more-S versions of the impeller, for the question "what does the S-shaped blade section do?"

At every radius the blade is cut by a cylinder r = const and unrolled (s = r*theta, z): that is the section the air
meets.  Its camber line is measured from the straight chord LE -> TE, and every blade point is moved across the
chord by (k - 1) * camber(r, xi).  So k = 1 is the as-built blade, k < 1 flattens the S toward a flat plate on the
same chord line, k > 1 exaggerates it.  Leading and trailing edge, chord angle, thickness, outline and hub stay put;
the root blends into the unchanged hub over r = 39.9 ... 46 mm.

  python3 analysis/s_blade/make_variants.py 0.3 1.7      -> analysis/s_blade/out/fan_k0.30.stl, fan_k1.70.stl (mm)
                                                            plus out/sections.json (camber lines before / after)
"""
import json, math, os, sys
import numpy as np
import trimesh

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
P = json.load(open(os.path.join(ROOT, "deliverables", "cad_model", "params.json")))
AZ0, NB = math.radians(P["global"]["azimuth_deg"]), P["global"]["n_blades"]
R_HUB, R_BLEND = 39.9, 46.0
RADII = np.arange(40.5, 105.01, 0.5)
XI = np.linspace(0.0, 1.0, 101)


def blade_index(theta):
    """which blade a point belongs to (blade k is centred near AZ0 + k*60 deg)"""
    return np.round(((theta - AZ0) % (2 * np.pi)) / (2 * np.pi / NB)).astype(int) % NB


def to_blade0(v):
    """cylindrical coordinates of points rotated back onto blade 0"""
    r = np.hypot(v[:, 0], v[:, 1]); th = np.arctan2(v[:, 1], v[:, 0])
    k = blade_index(th)
    th0 = th - k * 2 * np.pi / NB
    th0 = (th0 - AZ0 + np.pi) % (2 * np.pi) - np.pi + AZ0          # unwrap around blade 0
    return r, th0, v[:, 2], k


def cyl_section(mesh, r0):
    """(theta, z) points where blade-0 triangles cross the cylinder r = r0"""
    v = mesh.vertices; r, th, z, k = to_blade0(v)
    f = mesh.faces
    keep = (k[f] == 0).all(1) & (r[f] > R_HUB - 1).all(1)
    pts = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        ia, ib = f[keep, a], f[keep, b]
        ra, rb = r[ia], r[ib]
        m = (ra - r0) * (rb - r0) < 0
        t = (r0 - ra[m]) / (rb[m] - ra[m])
        pts.append(np.column_stack((th[ia[m]] + t * (th[ib[m]] - th[ia[m]]), z[ia[m]] + t * (z[ib[m]] - z[ia[m]]))))
    return np.unique(np.round(np.vstack(pts), 9), axis=0)


def camber_table(mesh):
    """LE, TE (theta, z) and camber eta(xi) [mm, + toward +Z side of the chord] for each radius"""
    rows = []
    for r0 in RADII:
        p = cyl_section(mesh, r0)
        if len(p) < 20:
            rows.append(None); continue
        s = np.column_stack((p[:, 0] * r0, p[:, 1]))
        le, te = s[np.argmax(s[:, 0])], s[np.argmin(s[:, 0])]          # LE leads (CCW = larger theta)
        c = te - le; L = np.linalg.norm(c); e1 = c / L
        e2 = np.array([-e1[1], e1[0]]); e2 = e2 if e2[1] > 0 else -e2
        xi = (s - le) @ e1 / L; eta = (s - le) @ e2
        # mid line: split the points into the +Z and -Z surface about the current mid line, interpolate each
        # surface on the xi grid, average; three passes, then a light running mean
        mid = np.polyval(np.polyfit(xi, eta, 4), XI)
        for _ in range(3):
            up = eta >= np.interp(xi, XI, mid)
            surf = []
            for m in (up, ~up):
                o = np.argsort(xi[m]); surf.append(np.interp(XI, xi[m][o], eta[m][o]))
            mid = 0.5 * (surf[0] + surf[1])
        mid = np.convolve(np.pad(mid, 4, mode="edge"), np.ones(9) / 9, "valid")
        mid -= mid[0] + (mid[-1] - mid[0]) * XI                  # camber about the line joining the mid line's ends
        rows.append(dict(r=float(r0), le=[le[0] / r0, le[1]], te=[te[0] / r0, te[1]], chord=float(L),
                         camber=mid.tolist(), angle_deg=float(math.degrees(math.atan2(-e1[1], -e1[0])))))   # le/te: (theta, z)
    good = [i for i, x in enumerate(rows) if x is not None]
    cam = np.array([rows[i]["camber"] for i in good]); sm = cam.copy()
    for n in range(len(good)):                                  # 5-point running mean across radius (2 mm)
        lo, hi = max(0, n - 2), min(len(good), n + 3); sm[n] = cam[lo:hi].mean(0)
    for n, i in enumerate(good):
        rows[i]["camber"] = sm[n].tolist()
    for i, x in enumerate(rows):               # fill radii with no section from the nearest one
        if x is None:
            rows[i] = dict(rows[min(good, key=lambda j: abs(j - i))], r=float(RADII[i]))
    return rows


def morph(mesh, table, kfac):
    v = mesh.vertices.copy()
    r, th, z, k = to_blade0(v)
    sel = r > R_HUB
    w = np.clip((r - R_HUB) / (R_BLEND - R_HUB), 0, 1); w = w * w * (3 - 2 * w)
    R = np.array([t["r"] for t in table])
    LE = np.array([t["le"] for t in table]); TE = np.array([t["te"] for t in table])
    CAM = np.array([t["camber"] for t in table])
    for i in np.where(sel)[0]:
        rr = min(max(r[i], R[0]), R[-1])
        j = min(np.searchsorted(R, rr), len(R) - 1); j0 = max(j - 1, 0); a = 0 if j == j0 else (rr - R[j0]) / (R[j] - R[j0])
        le = ((1 - a) * LE[j0] + a * LE[j]) * np.array([r[i], 1.0])      # (theta, z) -> (s, z) at this radius
        te = ((1 - a) * TE[j0] + a * TE[j]) * np.array([r[i], 1.0])
        c = te - le; L = np.linalg.norm(c); e1 = c / L
        e2 = np.array([-e1[1], e1[0]]); e2 = e2 if e2[1] > 0 else -e2
        s = np.array([th[i] * r[i], z[i]])
        xi = float(np.clip((s - le) @ e1 / L, 0, 1))
        cam = (1 - a) * np.interp(xi, XI, CAM[j0]) + a * np.interp(xi, XI, CAM[j])
        s2 = s + (kfac - 1.0) * cam * w[i] * e2
        th2 = s2[0] / r[i] + k[i] * 2 * np.pi / NB
        v[i] = [r[i] * math.cos(th2), r[i] * math.sin(th2), s2[1]]
    return trimesh.Trimesh(v, mesh.faces.copy(), process=False)


def main():
    os.makedirs(OUT, exist_ok=True)
    base = trimesh.load(os.path.join(ROOT, "deliverables", "fan.stl"), process=False)
    t0 = camber_table(base)
    out = {"k": {}, "base": t0}
    for a in sys.argv[1:]:
        kf = float(a)
        m = morph(base, t0, kf)
        name = f"fan_k{kf:.2f}.stl"
        m.export(os.path.join(OUT, name))
        t1 = camber_table(m)
        out["k"][f"{kf:.2f}"] = t1
        mid = next(t for t in t1 if abs(t["r"] - 72.5) < 0.26); mid0 = next(t for t in t0 if abs(t["r"] - 72.5) < 0.26)
        print(f"k={kf:.2f}: watertight {m.is_watertight}, volume {m.volume:.0f} mm3 (base {base.volume:.0f}); "
              f"r=72.5 chord {mid['chord']:.1f} (base {mid0['chord']:.1f}) max camber {max(mid['camber'], key=abs):+.2f} mm "
              f"(base {max(mid0['camber'], key=abs):+.2f})")
    json.dump(out, open(os.path.join(OUT, "sections.json"), "w"))


if __name__ == "__main__":
    main()
