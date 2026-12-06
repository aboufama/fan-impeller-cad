#!/usr/bin/env python3
"""Independent format / order check of the CAD .dat files (verifier's own code)."""
import glob, json, math, os, sys
import numpy as np
from shapely.geometry import LinearRing, LineString, Polygon

ROOT = "/home/user/fan-impeller-cad"
OUT = os.path.join(ROOT, "analysis/xfoil_dat/verify_cad/v1_format.json")


def check(path):
    raw = open(path, "rb").read()
    r = {}
    r["crlf"] = b"\r" in raw
    r["ends_with_single_newline"] = raw.endswith(b"\n") and not raw.endswith(b"\n\n")
    r["tabs"] = b"\t" in raw
    lines = raw.decode("ascii").split("\n")
    if lines[-1] == "":
        lines = lines[:-1]
    name = lines[0]
    r["name"] = name
    r["name_leading_digit"] = bool(name[:1].isdigit())
    r["name_parses_as_numbers"] = False
    try:
        [float(t) for t in name.split()]
        r["name_parses_as_numbers"] = True
    except ValueError:
        pass
    bad_fmt = []
    pts = []
    for i, ln in enumerate(lines[1:], start=2):
        tok = ln.split(" ")
        ok = len(tok) == 2
        if ok:
            for t in tok:
                s = t.lstrip("-")
                if not (len(s.split(".")) == 2 and len(s.split(".")[1]) == 6 and s.replace(".", "").isdigit()):
                    ok = False
        if not ok:
            bad_fmt.append((i, ln))
        pts.append([float(t) for t in ln.split()])
    r["bad_format_lines"] = bad_fmt[:5]
    r["n_bad_format_lines"] = len(bad_fmt)
    P = np.array(pts)
    n = len(P)
    r["n_points"] = n
    # LE = (0,0) exactly
    le = np.where((P[:, 0] == 0.0) & (P[:, 1] == 0.0))[0]
    r["le_exact_count"] = int(len(le))
    k = int(le[0]) if len(le) else int(np.argmin(np.hypot(*P.T)))
    r["le_index"] = k
    r["first_point"] = P[0].tolist(); r["last_point"] = P[-1].tolist()
    r["first_is_TE_1_0"] = bool(P[0, 0] == 1.0)
    r["first_equals_last"] = bool(np.all(P[0] == P[-1]))
    U = P[:k + 1]           # TE -> LE
    L = P[k:]               # LE -> TE
    r["n_upper"] = len(U); r["n_lower"] = len(L)
    r["upper_x_strictly_decreasing"] = bool(np.all(np.diff(U[:, 0]) < 0))
    r["lower_x_strictly_increasing"] = bool(np.all(np.diff(L[:, 0]) > 0))
    r["x_min"] = float(P[:, 0].min()); r["x_max"] = float(P[:, 0].max())
    r["x_min_is_LE"] = bool(P[:, 0].min() == 0.0)
    d = np.hypot(*np.diff(P, axis=0).T)
    r["min_spacing"] = float(d.min()); r["max_spacing"] = float(d.max())
    r["consecutive_duplicates"] = int(np.sum(d == 0))
    # any duplicate points anywhere (other than first/last)
    Q = P[:-1] if r["first_equals_last"] else P
    uniq = np.unique(np.round(Q, 6), axis=0)
    r["duplicate_points_anywhere"] = int(len(Q) - len(uniq))
    # self intersection
    ring = LinearRing(Q)
    r["ring_is_simple"] = bool(ring.is_simple)
    # brute-force segment intersection check (non-adjacent)
    segs = [LineString([P[i], P[i + 1]]) for i in range(n - 1)]
    nint = 0
    for i in range(len(segs)):
        for j in range(i + 2, len(segs)):
            if i == 0 and j == len(segs) - 1 and r["first_equals_last"]:
                continue
            if segs[i].intersects(segs[j]):
                nint += 1
    r["segment_intersections"] = nint
    # orientation: Selig = upper first going TE->LE then lower => clockwise?  (x decreasing on top, y>0) => CCW
    area = 0.5 * np.sum(Q[:, 0] * np.roll(Q[:, 1], -1) - np.roll(Q[:, 0], -1) * Q[:, 1])
    r["signed_area"] = float(area)
    r["counterclockwise"] = bool(area > 0)
    # upper above lower at equal x
    xs = np.linspace(0.0005, 0.9995, 4000)
    Ua = U[::-1]
    yu = np.interp(xs, Ua[:, 0], Ua[:, 1]); yl = np.interp(xs, L[:, 0], L[:, 1])
    r["upper_above_lower_min_gap"] = float((yu - yl).min())
    r["upper_above_lower"] = bool(np.all(yu - yl > 0))
    # upper surface mean y > lower mean y
    r["mean_y_upper"] = float(U[:, 1].mean()); r["mean_y_lower"] = float(L[:, 1].mean())
    # farthest point from TE is the LE?
    TE = P[0]
    dist = np.hypot(*(P - TE).T)
    r["farthest_from_TE_index"] = int(np.argmax(dist)); r["farthest_dist"] = float(dist.max())
    r["LE_is_farthest_from_TE"] = bool(abs(dist.max() - dist[k]) < 2e-6)
    # chord unit, TE (1,0)
    # clustering: spacing at ends vs middle (arc-length)
    def clus(S):
        dd = np.hypot(*np.diff(S, axis=0).T)
        m = len(dd)
        return dict(first=float(dd[0]), last=float(dd[-1]), middle=float(dd[m // 2]),
                    ratio_mid_to_ends=float(dd[m // 2] / max(min(dd[0], dd[-1]), 1e-12)))
    r["clustering_upper"] = clus(U); r["clustering_lower"] = clus(L)
    # max turning angle between consecutive segments (rounded edges resolved?)
    v = np.diff(P, axis=0)
    ang = np.degrees(np.arctan2(v[:, 1], v[:, 0]))
    dang = (np.diff(ang) + 180) % 360 - 180
    r["max_turn_deg"] = float(np.abs(dang).max()); r["max_turn_at"] = P[1 + int(np.argmax(np.abs(dang)))].tolist()
    # TE region: is the trailing edge rounded (first segments vertical-ish)
    r["te_first_segment_dir_deg"] = float(ang[0]); r["te_last_segment_dir_deg"] = float(ang[-1])
    # LE radius estimate: circle through LE and neighbours
    def circ(a, b, c):
        A = np.array([[b[0] - a[0], b[1] - a[1]], [c[0] - a[0], c[1] - a[1]]]) * 2
        rhs = np.array([b @ b - a @ a, c @ c - a @ a])
        try:
            o = np.linalg.solve(A, rhs)
            return float(np.hypot(*(o - a)))
        except np.linalg.LinAlgError:
            return float("nan")
    r["le_radius_3pt"] = circ(P[k - 3], P[k], P[k + 3])
    r["te_radius_3pt"] = circ(P[3], P[0], P[-4]) if r["first_equals_last"] else None
    # thickness, camber at equal x
    xg = 0.5 * (1 - np.cos(np.linspace(0, math.pi, 801)))[1:-1]
    yu = np.interp(xg, Ua[:, 0], Ua[:, 1]); yl = np.interp(xg, L[:, 0], L[:, 1])
    t = yu - yl; cm = 0.5 * (yu + yl)
    r["t_max_pct"] = float(100 * t.max()); r["x_t_max"] = float(xg[np.argmax(t)])
    ia = int(np.argmax(np.abs(cm)))
    r["camber_absmax_pct"] = float(100 * cm[ia]); r["x_camber_absmax"] = float(xg[ia])
    r["camber_posmax_pct"] = float(100 * cm.max()); r["camber_negmin_pct"] = float(100 * cm.min())
    return r, P


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "deliverables/xfoil_dat/cad_asbuilt_roundTE/*.dat"))) + \
        sorted(glob.glob(os.path.join(ROOT, "deliverables/xfoil_dat/cad_sharp_te/*.dat")))
    out = {}
    for f in files:
        r, P = check(f)
        rel = os.path.relpath(f, ROOT)
        out[rel] = r
        probs = []
        if r["crlf"] or not r["ends_with_single_newline"] or r["tabs"]:
            probs.append("line endings")
        if r["name_leading_digit"] or r["name_parses_as_numbers"]:
            probs.append("name")
        if r["n_bad_format_lines"]:
            probs.append("format %d" % r["n_bad_format_lines"])
        if r["le_exact_count"] != 1:
            probs.append("LE count %d" % r["le_exact_count"])
        if not r["first_is_TE_1_0"]:
            probs.append("first not TE")
        if not (r["upper_x_strictly_decreasing"] and r["lower_x_strictly_increasing"]):
            probs.append("x monotonic")
        if r["consecutive_duplicates"]:
            probs.append("dup")
        if not r["ring_is_simple"] or r["segment_intersections"]:
            probs.append("self-int")
        if not r["upper_above_lower"]:
            probs.append("upper/lower")
        if not r["LE_is_farthest_from_TE"]:
            probs.append("LE not farthest (idx %d vs %d, %.6f)" % (r["farthest_from_TE_index"], r["le_index"], r["farthest_dist"]))
        if r["mean_y_upper"] <= r["mean_y_lower"]:
            probs.append("upper mean below lower")
        print("%-50s n=%3d up=%3d lo=%3d first=%s last=%s closed=%s ccw=%s minsp=%.2e maxturn=%.1f@%s "
              "LEr=%.5f TEr=%s t=%.2f%%@%.3f camb=%+.2f%%@%.2f  %s" % (
                  rel, r["n_points"], r["n_upper"], r["n_lower"], r["first_point"], r["last_point"],
                  r["first_equals_last"], r["counterclockwise"], r["min_spacing"], r["max_turn_deg"],
                  np.round(r["max_turn_at"], 4).tolist(), r["le_radius_3pt"],
                  ("%.5f" % r["te_radius_3pt"]) if r["te_radius_3pt"] else "-", r["t_max_pct"], r["x_t_max"],
                  r["camber_absmax_pct"], r["x_camber_absmax"], "PROBLEMS: " + ", ".join(probs) if probs else "ok"))
        print("     clustering up", {k: round(v, 6) for k, v in r["clustering_upper"].items()},
              "lo", {k: round(v, 6) for k, v in r["clustering_lower"].items()})
    json.dump(out, open(OUT, "w"), indent=1)


if __name__ == "__main__":
    main()
