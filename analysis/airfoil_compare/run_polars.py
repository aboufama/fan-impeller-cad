"""Our blade sections against a normal airfoil (NACA 4412) of the same chord, in XFOIL at the same Reynolds number.

  python3 analysis/airfoil_compare/run_polars.py        -> analysis/airfoil_compare/polars.json, dat/naca4412.dat
  python3 analysis/airfoil_compare/run_polars.py --cw   -> polars_cw.json: the cuts turned for clockwise rotation seen from
                                                           the closed hub face (deliverables/xfoil_dat/clockwise); the
                                                           NACA 4412 polars are copied from polars.json

Sections: the S-shaped cut 6|7 near the hub and the mid-blade cut 4|5 (deliverables/xfoil_dat/cad_sharp_te).
Settings as in the rest of the project: XFOIL 6.99, Ncrit 5, 160 panel nodes, fixed Re per cut (1250 rpm).
"""
import json, os, sys
import numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "analysis", "xfoil_b"))
from xfoil_driver import run_polar

CW = "--cw" in sys.argv
DAT = os.path.join(ROOT, "deliverables", "xfoil_dat", "clockwise" if CW else "cad_sharp_te")
CUTS = {"6-7": dict(re=20424, chord_mm=43.6, label="cut 6|7, near the hub (S-shaped)"),
        "4-5": dict(re=36616, chord_mm=56.9, label="cut 4|5, mid-blade")}


def naca4(m, p, t, n=100):
    """NACA 4-digit, closed trailing edge, cosine spacing, Selig order (TE -> upper -> LE -> lower -> TE)"""
    x = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n + 1)))
    yt = 5 * t * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x**2 + 0.2843 * x**3 - 0.1036 * x**4)
    yc = np.where(x < p, m / p**2 * (2 * p * x - x**2), m / (1 - p)**2 * (1 - 2 * p + 2 * p * x - x**2))
    dy = np.where(x < p, 2 * m / p**2 * (p - x), 2 * m / (1 - p)**2 * (p - x)); th = np.arctan(dy)
    xu, yu = x - yt * np.sin(th), yc + yt * np.cos(th)
    xl, yl = x + yt * np.sin(th), yc - yt * np.cos(th)
    return np.vstack([np.c_[xu, yu][::-1], np.c_[xl, yl][1:]])


def load(path):
    return np.loadtxt(path, skiprows=1)


def job(args):
    key, name, coords, re_ = args
    r = run_polar(coords, re_, ncrit=5.0, a_min=-6.0, a_max=16.0, da=0.5, npanel=160, name=name, tbudget=420.0)
    return key, {k: (v.tolist() if hasattr(v, "tolist") else v) for k, v in r.items()}


def main():
    os.makedirs(os.path.join(HERE, "dat"), exist_ok=True)
    naca = naca4(0.04, 0.4, 0.12)
    with open(os.path.join(HERE, "dat", "naca4412.dat"), "w") as f:
        f.write("NACA 4412\n" + "\n".join(f"{x:.6f} {y:.6f}" for x, y in naca) + "\n")
    jobs = []
    for c, d in CUTS.items():
        jobs.append((f"cut_{c}", f"cut {c}", load(os.path.join(DAT, f"cut_{c}.dat")), d["re"]))
        if not CW:
            jobs.append((f"naca4412_{c}", "NACA 4412", naca, d["re"]))
    out = {"cuts": CUTS}
    if CW:
        P0 = json.load(open(os.path.join(HERE, "polars.json")))
        out.update({k: v for k, v in P0.items() if k.startswith("naca4412_")})
    with ProcessPoolExecutor(4) as ex:
        for key, r in ex.map(job, jobs):
            out[key] = r
            a = np.array(r["alpha"]); print(f"{key:16s} {len(a)} points, {a.min() if len(a) else 'nan'} .. {a.max() if len(a) else 'nan'} deg, "
                                            f"{r['seconds']:.0f} s", flush=True)
    json.dump(out, open(os.path.join(HERE, "polars_cw.json" if CW else "polars.json"), "w"))


if __name__ == "__main__":
    main()
