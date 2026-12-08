"""The fan with "normal" airfoil blades: every blade section becomes a NACA 4-digit airfoil on the same chord line.

At each radius the as-built section (cylinder r = const, unrolled to s = r*theta, z) keeps its leading edge, trailing
edge, chord and pitch. Each blade point is moved across the chord so that:
  - the mid line follows the NACA camber line instead of the measured one;
  - the thickness becomes the NACA thickness (the 2 mm plate is scaled up; the rounded leading/trailing/tip rims stay
    where the NACA shape is thinner than the plate).
The outline, hub and root blend (r = 39.9 ... 46 mm) stay as built.

  python3 analysis/naca_blade/make_naca_fan.py 4412        ->  out/fan_naca4412.stl   (nose at the high edge: counter-clockwise from the closed face)
  python3 analysis/naca_blade/make_naca_fan.py 4412 --cw   ->  out/fan_naca4412cw.stl (nose at the low edge: clockwise from the closed face)
"""
import json, math, os, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "analysis", "s_blade"))
from make_variants import camber_table, to_blade0, R_HUB, R_BLEND, XI, NB
OUT = os.path.join(HERE, "out")


def naca(code, xi):
    m, p, t = int(code[0]) / 100, int(code[1]) / 10, int(code[2:]) / 100
    yt = 5 * t * (0.2969 * np.sqrt(xi) - 0.1260 * xi - 0.3516 * xi**2 + 0.2843 * xi**3 - 0.1036 * xi**4)
    yc = np.where(xi < p, m / p**2 * (2 * p * xi - xi**2), m / (1 - p)**2 * (1 - 2 * p + 2 * p * xi - xi**2)) if m > 0 else 0 * xi
    return yc, yt


def plate_half(r):
    """half thickness of the as-built blade, mm (2.0 mm at the root to 1.6 mm at the tip)"""
    return 0.5 * np.interp(r, [40.0, 105.0], [2.0, 1.6])


def morph(mesh, table, code, flip=False):
    """flip: nose at the low edge and camber toward -Z, for clockwise rotation seen from the closed hub face"""
    v = mesh.vertices.copy()
    r, th, z, k = to_blade0(v)
    w = np.clip((r - R_HUB) / (R_BLEND - R_HUB), 0, 1); w = w * w * (3 - 2 * w)
    R = np.array([t["r"] for t in table]); LE = np.array([t["le"] for t in table]); TE = np.array([t["te"] for t in table])
    CAM = np.array([t["camber"] for t in table])
    for i in np.where(r > R_HUB)[0]:
        rr = min(max(r[i], R[0]), R[-1])
        j = min(np.searchsorted(R, rr), len(R) - 1); j0 = max(j - 1, 0); a = 0 if j == j0 else (rr - R[j0]) / (R[j] - R[j0])
        le = ((1 - a) * LE[j0] + a * LE[j]) * np.array([r[i], 1.0]); te = ((1 - a) * TE[j0] + a * TE[j]) * np.array([r[i], 1.0])
        c = te - le; L = np.linalg.norm(c); e1 = c / L
        e2 = np.array([-e1[1], e1[0]]); e2 = e2 if e2[1] > 0 else -e2
        s = np.array([th[i] * r[i], z[i]])
        xi = float(np.clip((s - le) @ e1 / L, 0, 1)); eta = (s - le) @ e2
        mid0 = (1 - a) * np.interp(xi, XI, CAM[j0]) + a * np.interp(xi, XI, CAM[j])
        h = eta - mid0                                           # signed distance from the as-built mid line
        yc, yt = naca(code, np.array([1.0 - xi if flip else xi]))
        if flip:
            yc = -yc
        scale = max(float(yt[0]) * L / plate_half(r[i]), 1.0)     # thicken, never thin
        eta_new = float(yc[0]) * L + h * scale
        s2 = s + w[i] * (eta_new - eta) * e2
        th2 = s2[0] / r[i] + k[i] * 2 * np.pi / NB
        v[i] = [r[i] * math.cos(th2), r[i] * math.sin(th2), s2[1]]
    return trimesh.Trimesh(v, mesh.faces.copy(), process=False)


def main():
    code = sys.argv[1] if len(sys.argv) > 1 else "4412"
    flip = "--cw" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    base = trimesh.load(os.path.join(ROOT, "deliverables", "fan.stl"), process=False)
    t0 = camber_table(base)
    m = morph(base, t0, code, flip)
    tag = f"naca{code}" + ("cw" if flip else "")
    path = os.path.join(OUT, f"fan_{tag}.stl"); m.export(path)
    t1 = camber_table(m)
    print(f"NACA {code}: watertight {m.is_watertight}, volume {m.volume:.0f} mm3 (as built {base.volume:.0f})")
    for rr in (52.0, 72.5, 95.0):
        a = next(t for t in t0 if abs(t["r"] - rr) < 0.26); b = next(t for t in t1 if abs(t["r"] - rr) < 0.26)
        print(f"  r {rr}: chord {a['chord']:.1f} -> {b['chord']:.1f} mm, pitch {a['angle_deg']:.1f} -> {b['angle_deg']:.1f} deg, "
              f"max camber {max(a['camber'], key=abs):+.2f} -> {max(b['camber'], key=abs):+.2f} mm")
    json.dump({"base": t0, "naca": t1, "code": code, "flip": flip}, open(os.path.join(OUT, f"sections_{tag}.json"), "w"))


if __name__ == "__main__":
    main()
