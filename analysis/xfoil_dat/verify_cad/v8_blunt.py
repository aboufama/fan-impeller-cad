#!/usr/bin/env python3
"""Candidate fix (verifier scratch only): open blunt-TE variant of each delivered rounded-TE file.
The TE round of the bent-down tail is cut off by a line normal to the tail direction, R_RIM back from the tail's
extreme point along that direction (removes the R0.6 rim round and the flat band, keeps everything else as built).
Renormalised: TE = midpoint of the base -> (1,0), LE = outline point farthest from it -> (0,0)."""
import glob, json, math, os, sys
import numpy as np

ROOT = "/home/user/fan-impeller-cad"
OUT = os.path.join(ROOT, "analysis/xfoil_dat/verify_cad/blunt")
os.makedirs(OUT, exist_ok=True)
CC = {r["file"]: r for r in json.load(open(os.path.join(ROOT, "analysis/xfoil_dat/cad_cuts.json")))["cuts"]}
R_RIM = 0.6
N_SIDE = 100


def cos_resample(P, n):
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = s[-1] * 0.5 * (1 - np.cos(np.linspace(0.0, math.pi, n + 1)))
    Q = np.column_stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])])
    Q[0] = P[0]; Q[-1] = P[-1]
    return Q


def densify(P, n=20000):
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n)
    return np.column_stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])])


def make(f):
    r = CC[os.path.relpath(f, ROOT)]
    c = r["chord_mm"]
    P = np.loadtxt(f, skiprows=1)
    k = int(np.where((P[:, 0] == 0) & (P[:, 1] == 0))[0][0])
    U = densify(P[:k + 1]); L = densify(P[k:])          # U: TE->LE, L: LE->TE
    # tail direction: mean line from nearest-point pairs over x in [0.86, 0.94]
    from scipy.spatial import cKDTree
    tu = cKDTree(U)
    sel = (L[:, 0] > 0.86) & (L[:, 0] < 0.94)
    _, j = tu.query(L[sel])
    M = 0.5 * (L[sel] + U[j])
    slope = np.polyfit(M[:, 0], M[:, 1], 1)[0]
    th = np.array([1.0, slope]) / math.hypot(1.0, slope)
    D = np.vstack([U, L[1:]])
    proj = D @ th
    cut = proj.max() - R_RIM / c
    # keep the part with proj <= cut; U runs TE->LE: find first index where proj<=cut ; L: last index
    iu = int(np.argmax(U @ th <= cut)); il = len(L) - 1 - int(np.argmax((L @ th <= cut)[::-1]))
    # exact intersection points
    def xcut(A, B):
        pa, pb = A @ th - cut, B @ th - cut
        return A + (B - A) * pa / (pa - pb)
    cu = xcut(U[iu - 1], U[iu]); cl = xcut(L[il], L[il + 1])
    Uo = np.vstack([cu, U[iu:]]); Lo = np.vstack([L[:il + 1], cl])
    # renormalise
    TE = 0.5 * (cu + cl)
    Dn = np.vstack([Uo, Lo[1:]])
    iLE = int(np.argmax(np.linalg.norm(Dn - TE, axis=1)))
    LE = Dn[iLE]
    ch = np.linalg.norm(TE - LE); d = (TE - LE) / ch; nr = np.array([-d[1], d[0]])
    X = (Dn - LE) @ d / ch; Y = (Dn - LE) @ nr / ch
    Un = np.column_stack([X[:iLE + 1], Y[:iLE + 1]]); Ln = np.column_stack([X[iLE:], Y[iLE:]])
    Un[-1] = Ln[0] = (0.0, 0.0)
    Ur = cos_resample(Un, N_SIDE); Lr = cos_resample(Ln, N_SIDE)
    Ur[-1] = Lr[0] = (0.0, 0.0)
    C = np.vstack([Ur, Lr[1:]])
    C = np.round(C, 6) + 0.0
    # drop non-monotonic near LE after rounding
    k0 = N_SIDE
    keep = [0]
    for i in range(1, k0):
        if C[i, 0] < C[keep[-1], 0] and C[i, 0] > 0:
            keep.append(i)
    keep.append(k0)
    for i in range(k0 + 1, len(C) - 1):
        if C[i, 0] > C[keep[-1], 0]:
            keep.append(i)
    keep.append(len(C) - 1)
    C = C[keep]
    gap = float(np.linalg.norm(C[0] - C[-1]))
    rot = math.degrees(math.atan2(-(TE - LE)[1], (TE - LE)[0]))   # chord rotation vs the as-built chord
    name = r["name_line"].replace(" CAD", " CAD bluntTE")
    out = os.path.join(OUT, os.path.basename(f))
    with open(out, "w", newline="\n") as fh:
        fh.write(name + "\n" + "\n".join("%.6f %.6f" % (x, y) for x, y in C) + "\n")
    print("%-14s tail slope %.1f deg, chord %.4f of as-built (%.2f mm), TE gap %.4f (%.2f mm), chord rotation %+.2f deg, n=%d"
          % (os.path.basename(f), math.degrees(math.atan(slope)), ch, ch * c, gap, gap * ch * c, rot, len(C)))
    return out, r["reynolds"]


if __name__ == "__main__":
    jobs = [make(f) for f in sorted(glob.glob(os.path.join(ROOT, "deliverables/xfoil_dat/cad_asbuilt_roundTE/*.dat")))]
    print(" ".join("%s:%.0f" % j for j in jobs))
