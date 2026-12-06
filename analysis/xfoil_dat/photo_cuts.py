#!/usr/bin/env python3
"""XFOIL airfoil files (.dat) of the blade cuts PHOTOGRAPHED in photos 03, 04, 06-13 (one file per photo; one of them
recommended per cut, the others in extra_views/).

Run from the repository root:   python3 analysis/xfoil_dat/photo_cuts.py  [--no-xfoil]

Inputs   work/profiles/pNN.json          traced cut faces (camber line over the VISIBLE chord, scale, thickness)
         deliverables/fan_params.json    CAD (mid-surface, outline, marker lines) for the cross-check and Re
         work/scene02/strips_outline_mm.json   rectified strip edges of photo 02 (length of each photographed face)
Outputs  deliverables/xfoil_dat/photos/photoNN_cut_<cut>.dat   ONE recommended Selig-order file per cut (7 files)
         deliverables/xfoil_dat/photos/extra_views/            second views (03 = 04, 12 = 13) and photo 09
                                                               (root or 6|7, free-end zone unsettled), not recommended
         analysis/xfoil_dat/photo_cuts.json                    per-photo decisions, geometry, CAD comparison, Re,
                                                               recommended file per cut, hand-over notes
         analysis/xfoil_dat/xfoil_test_photos.json             XFOIL 6.99 load / inviscid / viscous test + controls
         analysis/xfoil_dat/photo_check.png                    photo profiles over the CAD camber line of their cut

Conventions (fixed for the whole project)
  Fan frame mm, Z = rotation axis, +Z out of the closed hub face; rotation counter-clockwise seen from +Z.
  Leading edge (LE) = high-z (ccw) edge, trailing edge (TE) = low-z (cw) edge, +Z face = suction side = UPPER.
  .dat: LE (0,0), TE (1,0), upper (+Z) surface on +y; Selig order TE -> upper -> LE -> lower -> TE.
  Blade-pattern frame (x, y): origin at the root-cut midpoint, +y to the tip, +x toward the cw (TE) edge when the
  +Z face is seen tip-up.  Photo 02 shows the strips labelled (+Z, marker) face up, tip cap at the top, so the
  strips' LEFT ends are the leading edge and their RIGHT ends the trailing edge.

Orientation of the photo traces (rule R1, used for all ten photos; per-photo confidence in DECISIONS)
  pNN.json gives the camber line from the FREE end (x=0) to the last visible point at the fingers (x=1), +y on the
  convex side of the dominant (free-end) hump.  R1: the dominant hump is convex toward the +Z (labelled) face and
  the face seen is the strip's root-side (hub-side) cut, hence (chirality of a root-side view) the free end is the
  TRAILING edge and the fingers hold the LEADING-edge end.  In the .dat frame: x_dat = 1 - x_norm, y_dat = +y_norm.
  This is the fit's convention (fit/A/fit.py: template measured from the free end, hump on the cw side, bulging
  toward +Z).
  Alternatives: the 180-degree rotation (other hold of the same root-side face: x -> 1-x, y -> -y, hump toward -Z
  near the LE) is the only residual one; it keeps the S-sense and is contradicted for strips 3-7 by the photo-02
  arches (bent-down TE ends), so it is a real alternative only for the flat S of strip 1 (03/04).  A tip-side
  (mirror, x -> 1-x) view is excluded: all ten pNN.json frames have the same image handedness, strip 1 can only
  show its root-side face, and a tip-side view of the same blade would show the mirrored S.

Outline: camber line +- t/2 along its normal over the VISIBLE chord only (the part in the fingers is not
  extrapolated), LE = semicircle of radius t/2.  x = 0 of every .dat is therefore where the fingers held the strip,
  not the blade's leading edge: 3-16 % of the chord (pNN.json) is missing there and XFOIL's alpha is measured from
  the visible chord.  TE = blunt open base of thickness t: the as-built round TE cap is left off because XFOIL 6.99
  cannot solve a closed round trailing edge (0/33 viscous points, wrong inviscid CL for every photo; the script
  re-runs that control each time).  XFOIL's CD then includes the base drag of that blunt base; a sharp-TE control
  (thickness tapered to zero over the last 4 t, as the CAD set's cad_sharp_te variant) is run to size it; it also
  shows that the viscous CL depends on the TE model (xfoil_test_photos.json te_model_effect).
"""
import argparse, json, math, os, re, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.interpolate import CubicSpline
from shapely.geometry import LineString, LinearRing, Polygon

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "model")); sys.path.insert(0, os.path.join(ROOT, "deliverables"))
import fanmodel as fm, cad, round_rim as rr, build_cad as bc   # noqa: E402

OUT_DAT = os.path.join(ROOT, "deliverables", "xfoil_dat", "photos")
OUT_EXTRA = os.path.join(OUT_DAT, "extra_views")
OUT_AN = os.path.join(ROOT, "analysis", "xfoil_dat")
SCENE02 = os.path.join(ROOT, "work", "scene02", "strips_outline_mm.json")
XFOIL = "/usr/bin/xfoil"
NOFPE = os.path.join(ROOT, "analysis", "xfoil_b", "nofpe.so")

OMEGA = 1250 * 2 * math.pi / 60          # rad/s (130.8997)
VA = 3.3                                 # m/s mean axial speed through the blades (simulation)
NU = 1.5e-5                              # m^2/s
NCRIT = 5
N_SURF = 100                             # intervals per surface (101 points each, LE shared)
TAPER_T = 4.0                            # sharp-TE control: thickness tapered to 0 over the last TAPER_T * t (as CAD)

PHOTOS = ["03", "04", "06", "07", "08", "09", "10", "11", "12", "13"]
CUTS = ["root", "6|7", "5|6", "4|5", "3|4", "2|3", "1|2"]        # hub outward
FILE_CUT = {c: ("root" if c == "root" else c.replace("|", "-")) for c in CUTS}

# one recommended file per cut (main folder); the other views go to extra_views/
RECOMMENDED = {
    "1|2": ("04", "crisp trace of the strip-1 face with a measured thickness (1.58 mm); photo 03 shows the same face "
                  "blurred (lower edge transferred from 04, CAD thickness)"),
    "2|3": ("06", "only photo of strip 2 (defocused; CAD thickness)"),
    "3|4": ("07", "only photo of cut 3|4"),
    "4|5": ("08", "only photo of cut 4|5"),
    "5|6": ("11", "only photo of cut 5|6"),
    "6|7": ("10", "only photo read as cut 6|7"),
    "root": ("13", "p12/p13.json: 13 is the better view of the same face (less broad face visible, uniform "
                   "background); photo 09 is excluded because its free-end (TE) zone is unsettled and its cut is root "
                   "or 6|7"),
}
EXTRA = {
    "03": "second view of the face in photo 04 (cut 1|2), kept for comparison",
    "12": "second view of the face in photo 13 (root cut), kept for comparison",
    "09": "NOT a reliable root section: free-end (TE) zone unsettled (drives the lift), cut root or 6|7; use photo 13",
}
NAME_EXTRA = {"03": " (same face as 04)", "12": " (same face as 13)"}


def dat_name(nn, cut):
    """file name and XFOIL name line (<= 48 characters, no leading digit)"""
    if nn == "09":
        return "photo09_cut_root-or-6-7.dat", "Photo 09 root or 6|7 visible part, TE unsure"
    return ("photo%s_cut_%s.dat" % (nn, FILE_CUT[cut]),
            "Photo %s cut %s visible part%s" % (nn, cut, NAME_EXTRA.get(nn, "")))


def strip_face_cut(strip, face):
    """cut name of the face of strip k: hub side -> k|k+1 (strip 7: root), tip side -> (k-1)|k."""
    if face == "root":
        return "root" if strip == 7 else "%d|%d" % (strip, strip + 1)
    return None if strip == 1 else "%d|%d" % (strip - 1, strip)


# ----------------------------------------------------------------------------------------------------------------
# Per-photo decisions (judgement, documented).  free_end / plus_y follow rule R1 for every photo; 'conf' is the
# probability that the .dat orientation (which end is LE, which face is +Z) is right, given the evidence listed.
# ----------------------------------------------------------------------------------------------------------------
R1_TEXT = ("R1: dominant free-end hump convex toward the +Z (labelled/marker) face; root-side (hub-side) cut face "
           "toward the camera; then the chirality of a root-side view puts the TRAILING edge at the free end and "
           "the LEADING edge in the fingers (x_dat = 1 - x_norm, y_dat = +y_norm). Same as the fit's convention.")
DECISIONS = {
    "03": dict(conf=0.5, agrees_with_json=False,
               json_reading="pinched right / free = sharp left end (LE), visible broad face = labelled (p 0.55)",
               evidence_for=["strip 1 has only a root-side sawn face (0.9), so the S-sense is fixed: LE half toward -Z, "
                             "TE half toward +Z, whatever the hold",
                             "same hold as every other photo (TE end free, LE end pinched) and as the fit's convention",
                             "the grey broad-face sliver seen on the concave side near the fingers is then the back "
                             "face, as in photos 07/08 (back face visible on the finger side)",
                             "saw burr on the -y (lower-left) side, as in 07/08: saw exit = back face if the strip was "
                             "sawn from the marked face as 07/08 indicate"],
               evidence_against=["p04.json: the sliver vanishing over the last 30 % toward the free end follows the "
                                 "gradual taper of the SHARP (left = LE) end of the tip cap -> free end = LE (0.6); "
                                 "blade twist could also explain it"],
               effect_if_wrong="180-degree rotation: the 2.3 % lobe would sit near the LE bulging toward -Z and the "
                               "1.7 % lobe near the TE bulging toward +Z; the S-sense is unchanged; hidden part at TE"),
    "04": None,   # filled from 03 below (same face, same grip)
    "06": dict(conf=0.45, agrees_with_json=True,
               json_reading="edge = root-side (prior 0.4), visible broad face (convex side) = labelled (0.45), "
                            "pinched end indeterminable",
               evidence_for=["same picture as the sharp photos (hump near the free end bulging to image right, broad "
                             "face opening on the image right toward the free end) -> same hold",
                             "strips lie labelled face up as arches in photo 02 (convex toward +Z)"],
               evidence_against=["nothing in this defocused photo fixes the edge or the end; all values are priors"],
               effect_if_wrong="180-degree rotation (x -> 1-x, y -> -y): the hump would sit near the LE bulging toward "
                               "-Z, hidden part at the TE; not checked directly for strip 2 (the photo-02 arches are "
                               "read on strips 3-7), unlikely by continuity with strips 1 and 3. (A tip-side mirror "
                               "view is excluded: same image handedness as all ten photos.)"),
    "07": dict(conf=0.75, agrees_with_json=True,
               json_reading="labelled face up + pinched left + root edge near (joint 0.55)",
               evidence_for=["joint probability 0.55 vs 0.14 for the mirror (tip-edge) reading that also keeps the "
                             "hump on +Z",
                             "free end carries the steep down-turned end zone seen at the RIGHT (TE) ends of the "
                             "strips in photos 02/05; burr on the far side = saw exit when sawn from the marked face"],
               evidence_against=["edge facing camera inferred (0.72), not read"],
               effect_if_wrong="180-degree rotation (x -> 1-x, y -> -y): hump near the LE bulging toward -Z, hidden "
                               "part at the TE; contradicted for strips 3-7 by the photo-02 arches (bent-down TE "
                               "ends). (A tip-side mirror view, cut 2|3, is excluded: same image handedness as all "
                               "ten photos, and strip 1 can only show its root-side face.)"),
    "08": dict(conf=0.78, agrees_with_json=True,
               json_reading="labelled face up + pinched left + root edge near (joint 0.55)",
               evidence_for=["ink strokes of the label '4' seen on the convex (+y) face -> convex face = labelled/+Z",
                             "same grip and same down-turned free (TE) end zone as photo 07"],
               evidence_against=["edge facing camera inferred (0.72), not read"],
               effect_if_wrong="180-degree rotation (x -> 1-x, y -> -y): hump near the LE bulging toward -Z, hidden "
                               "part at the TE; contradicted for strips 3-7 by the photo-02 arches (bent-down TE "
                               "ends) and by the label ink on the convex face. (A tip-side mirror view, cut 3|4, is "
                               "excluded: same image handedness as all ten photos.)"),
    "09": dict(conf=0.5, agrees_with_json=True,
               json_reading="labelled face right + root cut near + right end free (joint 0.45); alternative "
                            "labelled face right + cut 6|7 near + left end free (0.38)",
               evidence_for=["sawn face free of ink along the body (root cut was not marked)",
                             "free end hooks toward the burr side like the steep right (TE) end zones of strips 4-7 "
                             "in photos 02/05; same picture as photos 10-13"],
               evidence_against=["black ink line along the corner at the free end suggests a marker cut (6|7); p09.json "
                                 "reads that as strip 7's tip-side face with the left (LE) end free (0.38), a mirror "
                                 "view that the image handedness shared by all ten photos excludes, so cut 6|7 "
                                 "would need strip 6's root-side face (bench misread, p09.json 0.08)",
                                 "free-end (TE) zone, the last ~35 % of the trace, unsettled (p09.json flags): see "
                                 "trace_note"],
               effect_if_wrong="cut 6|7 seen as the root-side face of strip 6: same orientation (R1), Re 20 278 "
                               "instead of 15 940 (a tip-side mirror view of strip 7 is excluded by the image "
                               "handedness shared by all ten photos)"),
    "10": dict(conf=0.6, agrees_with_json=False,
               json_reading="root edge near (0.55), pinched right / free = left end (LE) (0.45, taken over from photo "
                            "11), visible broad face = back (0.45) -> dominant hump toward -Z",
               evidence_for=["photo 02/05: strips lie labelled (+Z) face up as ARCHES and their right (TE) ends show "
                             "the steep bent-down end zone -> dominant hump convex toward +Z near the TE",
                             "identical picture to photos 12/13 (glossy convex face on the image right near the free "
                             "end, burr on the left), read there as root cut + TE end free (0.7)",
                             "photo 08: label ink on the convex face; fit convention"],
               evidence_against=["photo 11's square free end (strip 5's left end is square, its right end 4 mm "
                                 "oblique) -> free end = LE (0.55); marker ink on the burr side"],
               effect_if_wrong="JSON reading: 180-degree rotation -> 7 % hump near the LE bulging toward -Z (a "
                               "negatively cambered section); hidden part at the TE"),
    "11": None,   # filled from 10 below
    "12": dict(conf=0.7, agrees_with_json=True,
               json_reading="root cut near + right end free (0.7); alternative cut 6|7 near + left end free (0.25)",
               evidence_for=["far edge overhangs the near edge by ~20 px at the free end (trapezoid of strip 7)",
                             "strongly curled end is free, as the bent-down right (TE) ends in photos 02/05",
                             "no ink smudge where the alternative predicts one"],
               evidence_against=["dark specks on the sawn face near the free end look like marker ink (p12.json's cut "
                                 "6|7 alternative, 0.25, is strip 7's tip-side face with the left end free: a mirror "
                                 "view, excluded by the image handedness shared by all ten photos)"],
               effect_if_wrong="180-degree rotation (x -> 1-x, y -> -y): the 7-8 % hump would sit near the LE bulging "
                               "toward -Z, hidden part at the TE; contradicted for strips 3-7 by the photo-02 arches "
                               "(bent-down TE ends). (A tip-side mirror view, cut 6|7, is excluded: same image "
                               "handedness as all ten photos.)"),
    "13": None,   # filled from 12 below
}
DECISIONS["04"] = dict(DECISIONS["03"], conf=0.5)
DECISIONS["11"] = dict(DECISIONS["10"], conf=0.55,
                       json_reading="root edge near (0.45), pinched right / free = left end (LE) (0.55: square free "
                                    "end), visible broad face = back (0.45) -> dominant hump toward -Z",
                       evidence_against=["square free end: on strip 5 the left (LE) end is square, the right (TE) end "
                                         "4 mm oblique -> free end = LE (0.55, conditional on strip 5 and root view); "
                                         "marker ink on the burr side"])
DECISIONS["13"] = dict(DECISIONS["12"])

TRACE_NOTES = {
    "03": "blurred photo: lower edge of the sawn face transferred from photo 04 (same face); thickness not measurable "
          "here, so the CAD value is used (photo 04 measured 1.58 mm on the same face)",
    "04": "crisp trace; thickness 1.58 +- 0.25 mm dominated by the unknown hidden fraction",
    "06": "defocused photo; the hump lies in the weakly measured zones (sigma of max camber 1.5 % c); thickness not "
          "resolved, CAD value used",
    "07": "free-end (TE) zone of ~3 mm is thickened, ink-stained and turned down (end slope 32 deg); may be partly saw "
          "tear-out burr rather than blade shape (pNN flags); kept as traced",
    "08": "free-end (TE) zone of ~2.5 mm turned down as in photo 07; kept as traced",
    "09": "free-end (TE) zone = last ~35 % of the trace unsettled (p09.json flags): the two readings of the grey face "
          "there (inked corner = primary, silhouette = alt_centerline_A) differ by 5-11 px, systematic up to 11 px = "
          "3.8 % of the 290 px chord. The primary trace, kept here, is nearly flat at the free end (camber 0.15 % c at "
          "x_norm 0.05 against 1.8-2.4 % in 08/10/12/13, hooked last ~15 px with a -0.3 % reflex) and gives an "
          "inviscid CL(0 deg) of 0.08 against 1.07-1.42 for 12/13; with p09.json's alternative centre line A it is "
          "about 1.6 (xfoil_test_photos.json, alt_centerline_A_control). Cut root (p09.json 0.5) or 6|7 (0.4; as "
          "strip 6's root-side face, see orientation). Use photo 13 (12) for the root; this file is in extra_views/. "
          "The visible chord (41.8 mm) is not independent evidence for 6|7: the px/mm was set from the longest "
          "extent of piece 7 (44.1 mm), not from the face",
    "10": "last 23 px at the free end (TE) are a spline continuation, not data",
    "11": "last 29 px at the free end (TE) are a spline continuation, not data",
    "12": "sawn-face thickness 8 px = 1.25 +- 0.3 mm (1.45 mm if the face were cut 6|7), well below the CAD 2.0 mm",
    "13": "sawn-face thickness 8.5 px = 1.28 +- 0.3 mm; same face as photo 12 (camber rms difference 0.6 % c)",
}

TIP_SIDE_EXCLUDED = ("excluded: all ten pNN.json frames have the same image handedness (the same S sense), strip 1 "
                     "can only show its root-side face, and a tip-side view of the same blade would show the mirrored "
                     "S; the photo-02 arches (bent-down TE ends on strips 3-7) contradict it as well. Value kept for "
                     "reference only.")

CAD_CAMBER_NOTE = (
    "The CAD camber between the blade edges is the weakest part of the CAD (README: about +-1 mm). It is "
    "h/(2w) = (1-xi^2)(c0 + c1 xi), xi = X/w with a FIXED half chord w = 28.8 mm about pattern x = 0 at every "
    "station (fan_params.json design.half_chord). Mid-span sections (cuts 5|6, 4|5, 3|4: chord 51-60 mm) see the whole "
    "camber function, which was fitted to the strip template of photos 07, 08, 10-13 read with the same rule R1, so "
    "the good agreement there (1.0-1.2 % c) is partly circular. The root and 6|7 sections (39-43 mm) span only "
    "xi = -1.1 .. +0.3, the leading-edge half of that function: relative to their own chord this gives the CAD's "
    "S-shape with its dominant -Z lobe near the LE (root: -5.9 % at x/c 0.29). The photos of strips 6-7 instead show "
    "one +Z hump near the TE (R1), hence rms 3-6.6 % c there; the 180-degree 'other hold' reading of the same photos "
    "would match the CAD at 0.6-1.2 % c, but it contradicts the direct photo evidence (strips lie labelled face up "
    "as arches with bent-down TE ends in photos 02/05; label ink on the convex face in photos 08 and 12). At the tip "
    "(1|2) the CAD keeps a 5 % hump that the nearly flat photo S (+2.3/-1.8 %) does not have.")


# ----------------------------------------------------------------------------------------------------------------
# CAD sections along the marker lines
# ----------------------------------------------------------------------------------------------------------------
def cad_sections():
    p = fm.load_params(os.path.join(ROOT, "deliverables", "fan_params.json"))
    blade0 = fm.Blade(cad._no_azimuth(p))
    rr.OUTLINE_GROW = bc.EDGE["outline_compensation"]
    c_out, _, _ = rr.smooth_outline(blade0, n=2000)        # CAD outline (pattern frame), as extract_sections.py
    poly = Polygon(c_out)
    ab = np.array(p["meta"]["marker_lines_ab"], float).reshape(-1, 2)
    lines = {"root": (float(p["blade"].get("y_cut", 0.0)), 0.0)}
    for name, (a, b) in zip(CUTS[1:], ab):
        lines[name] = (float(a), float(b))
    out = {}
    for name in CUTS:
        a, b = lines[name]
        I = LineString([(-300, a - 300 * b), (300, a + 300 * b)]).intersection(poly)
        if I.geom_type != "LineString":
            I = max(I.geoms, key=lambda g: g.length)
        (x0, _), (x1, _) = np.array(I.coords)[[0, -1]]
        x = np.linspace(min(x0, x1), max(x0, x1), 2001)
        y = a + b * x
        E = fm.blade_eval(p, x, y, 0)                        # WITH azimuth: lies on blade 0 of fan.stl
        S, nrm = E["S"], E["n"]
        if nrm[:, 2].mean() < 0:
            nrm = -nrm
        if S[0, 2] < S[-1, 2]:                               # order LE (high z) -> TE (low z)
            S, nrm, x, y = S[::-1], nrm[::-1], x[::-1], y[::-1]
        TE = S[-1]
        iLE = int(np.argmax(np.linalg.norm(S - TE, axis=1)))
        LE = S[iLE]
        chord = float(np.linalg.norm(TE - LE))
        ex = (TE - LE) / chord
        Q = S - S.mean(axis=0)
        _, _, Vt = np.linalg.svd(Q, full_matrices=False)
        m = Vt[2]
        ey = np.cross(m, ex); ey /= np.linalg.norm(ey)
        if ey @ nrm.mean(axis=0) < 0:
            ey = -ey
        rel = S - LE
        xc, yc = rel @ ex / chord, rel @ ey / chord
        off_plane = float(np.abs(rel @ m).max())
        r = np.hypot(S[:, 0], S[:, 1])
        k_mid = int(np.argmin(np.abs(xc - 0.5)))
        r_hub = np.array([float(fm.hub_outer_radius(p, z)) for z in S[::50, 2]])
        t_cut = float(blade0.thickness(np.array([y[k_mid]]))[0])
        r_mid = float(r[k_mid])
        W = math.hypot(OMEGA * r_mid / 1000.0, VA)
        out[name] = dict(
            line_ab=[a, b], x_range=[float(x.min()), float(x.max())], xc=xc, yc=yc, chord_mm=chord,
            arc_mm=float(np.sum(np.linalg.norm(np.diff(S, axis=0), axis=1))),
            r_range=[float(r.min()), float(r.max())], z_LE=float(S[0, 2]), z_TE=float(S[-1, 2]), r_mid=r_mid,
            t_mm=t_cut, W=W, Re=W * chord / 1000.0 / NU, off_plane_mm=off_plane,
            min_r_minus_hub_wall_mm=float((r[::50] - r_hub).min()),
            pitch_deg=float(math.degrees(math.asin(min(1.0, abs(S[0, 2] - S[-1, 2]) / chord)))),
            max_camber=float(yc.max()), x_max_camber=float(xc[np.argmax(yc)]),
            min_camber=float(yc.min()), x_min_camber=float(xc[np.argmin(yc)]))
    return out


def truncate_cad(sec, vis_mm):
    """CAD camber of the part a photo shows: the hidden part is at the LE (fingers), the visible piece runs from the
    point at chord distance vis_mm from the TE to the TE; renormalised to its own chord (x from its LE end)."""
    c = sec["chord_mm"]
    P = np.column_stack([sec["xc"], sec["yc"]]) * c
    TE = P[-1]
    d = np.linalg.norm(P - TE, axis=1)
    if vis_mm >= d.max():
        Q = P
    else:
        k = int(np.where(d >= vis_mm)[0][-1])
        f = (d[k] - vis_mm) / (d[k] - d[k + 1])
        A = P[k] + f * (P[k + 1] - P[k])
        Q = np.vstack([A, P[k + 1:]])
    A, B = Q[0], Q[-1]
    L = np.linalg.norm(B - A)
    ex = (B - A) / L
    ey = np.array([-ex[1], ex[0]])
    rel = Q - A
    return rel @ ex / L, rel @ ey / L


def rms_diff(xa, ya, xb, yb):
    g = np.linspace(0.0, 1.0, 401)
    return float(np.sqrt(np.mean((np.interp(g, xa, ya) - np.interp(g, xb, yb)) ** 2)))


def photo02_edges():
    """Length of each cut face in photo 02 (rectified onto the bench plane, three assumed focal lengths): cut k|k+1 =
    root-side edge of strip k, root = root-side edge of strip 7 (ragged and concave in plan: chord < polyline)."""
    try:
        pf = json.load(open(SCENE02))["per_focal_length"]
    except (OSError, KeyError, ValueError):
        return {}
    out = {}
    for cut in CUTS:
        key = "7_edge_root_side" if cut == "root" else "%s_edge_root_side" % cut.split("|")[0]
        ch, pl = {}, {}
        for f, v in pf.items():
            if key in v:
                P = np.array(v[key], float)
                ch[f] = float(np.linalg.norm(P[-1] - P[0]))
                pl[f] = float(np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)))
        if ch:
            out[cut] = {"edge": key, "chord_mm_by_focal": ch, "polyline_mm_by_focal": pl,
                        "chord_mm": ch.get("1.0", float(np.median(list(ch.values())))),
                        "chord_mm_range": [min(ch.values()), max(ch.values())]}
    return out


# ----------------------------------------------------------------------------------------------------------------
# Outline construction
# ----------------------------------------------------------------------------------------------------------------
def build_outline(X, Y, tau, te="blunt", n_dense=8000, n_arc=3000):
    """Outline from the camber line (x 0..1 = visible chord, LE side first) and thickness tau (fraction of the visible
    chord): camber line +- tau/2 along its normal, LE = semicircle of radius tau/2.
      te="blunt" (.dat files): the TE is the plain end of the plate, an open base of thickness tau perpendicular to the
                 camber line (XFOIL 'blunt trailing edge'); the as-built round TE cap is left off because XFOIL 6.99
                 cannot solve a closed round TE (see xfoil_test_photos.json, rounded_te_control).
      te="round" (as built): TE = semicircle as well, closed (first point = last point).
      te="sharp" (control only): half-thickness tapered linearly to zero over the last TAPER_T * tau of the chord,
                 ending at the camber-line end (closed, sharp), as the CAD set's cad_sharp_te variant.
    Normalised with the XFOIL chord: TE point = TE midpoint (blunt), the sharp tip (sharp) or the outline point
    farthest from the LE (round), LE = outline point farthest from the TE point.  Returns Selig-order points,
    back-transform, diagnostics."""
    cs = CubicSpline(X, Y, bc_type="not-a-knot")
    u = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n_dense)))
    C = np.column_stack([u, cs(u)])
    T = np.column_stack([np.ones_like(u), cs(u, 1)])
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    N = np.column_stack([-T[:, 1], T[:, 0]])                 # +y side (upper, +Z face)
    r = 0.5 * tau
    if te == "sharp":
        rr_ = r * np.clip((1.0 - u) / (TAPER_T * tau), 0.0, 1.0)[:, None]
        up, lo = C + rr_ * N, C - rr_ * N
    else:
        up, lo = C + r * N, C - r * N
    kap = cs(u, 2) / (1 + cs(u, 1) ** 2) ** 1.5
    min_radius_over_r = float(np.min(1.0 / np.maximum(np.abs(kap), 1e-12)) / r)

    def arc(c0, v0, n):
        ph0 = math.atan2(v0[1], v0[0])
        ph = ph0 + np.linspace(0, np.pi, n)
        return c0 + r * np.column_stack([np.cos(ph), np.sin(ph)])
    le_arc = arc(C[0], N[0], n_arc)                          # N0 -> -T0 -> -N0
    if te == "round":
        te_arc = arc(C[-1], -N[-1], n_arc)                   # -N1 -> T1 -> N1
        loop = np.vstack([up[::-1], le_arc[1:-1], lo, te_arc[1:-1]])
        iTE = len(up) + len(le_arc) - 2 + len(lo) + (n_arc - 2) // 2
        for _ in range(10):                                  # TE = farthest from LE and vice versa
            iLE = int(np.argmax(np.linalg.norm(loop - loop[iTE], axis=1)))
            iTE_new = int(np.argmax(np.linalg.norm(loop - loop[iLE], axis=1)))
            if iTE_new == iTE:
                break
            iTE = iTE_new
        loop = np.roll(loop, -iTE, axis=0)
        TEp = loop[0].copy()
    else:
        loop = np.vstack([up[::-1], le_arc[1:-1], lo])       # upper TE corner ... lower TE corner (open; sharp: tip)
        TEp = 0.5 * (loop[0] + loop[-1])
    iLE = int(np.argmax(np.linalg.norm(loop - TEp, axis=1)))
    LEp = loop[iLE].copy()
    ch = np.linalg.norm(TEp - LEp)
    ex = (TEp - LEp) / ch
    R = np.array([[ex[0], ex[1]], [-ex[1], ex[0]]])
    Ln = (loop - LEp) @ R.T / ch
    Ln[iLE] = [0.0, 0.0]
    upper = Ln[:iLE + 1]                                     # TE -> LE
    lower = np.vstack([Ln[iLE:], Ln[:1]]) if te == "round" else Ln[iLE:]

    def resample(P, n):
        s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        q = s[-1] * 0.5 * (1 - np.cos(np.linspace(0, np.pi, n + 1)))
        return np.column_stack([np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])])
    U = resample(upper, N_SURF); Lw = resample(lower, N_SURF)
    U[-1] = [0.0, 0.0]; Lw[0] = [0.0, 0.0]
    if te in ("round", "sharp"):
        U[0] = [1.0, 0.0]; Lw[-1] = [1.0, 0.0]
    pts = np.vstack([U, Lw[1:]])
    diag = dict(te=te, outline_chord_over_visible_chord=float(ch), half_t_over_visible_chord=float(r),
                min_camber_radius_over_half_t=min_radius_over_r,
                te_gap=(float(np.linalg.norm(pts[0] - pts[-1])) if te == "blunt" else 0.0),
                te_upper_corner=pts[0].tolist(), te_lower_corner=pts[-1].tolist())
    if te == "sharp":
        diag["taper_start_x_visible"] = float(1.0 - TAPER_T * tau)
        diag["te_included_angle_deg"] = float(2 * math.degrees(math.atan(r / (TAPER_T * tau))))
    back = dict(LEp=LEp, R=R, ch=ch)                         # .dat frame -> visible-chord frame: LEp + ch * p @ R
    return pts, back, diag


def check_dat(pts):
    U = pts[:N_SURF + 1]; L = pts[N_SURF:]
    ok = {}
    closed = bool(np.allclose(pts[0], pts[-1]))
    ok["closed_te_first_eq_last"] = closed
    ok["te_midpoint"] = (0.5 * (pts[0] + pts[-1])).round(6).tolist()
    ok["le_exactly_once"] = int(np.sum(np.all(np.abs(pts) < 1e-12, axis=1))) == 1
    ok["upper_x_decreasing"] = bool(np.all(np.diff(U[:, 0]) < 0))
    ok["lower_x_increasing"] = bool(np.all(np.diff(L[:, 0]) > 0))
    r6 = np.round(pts, 6)
    ok["no_consecutive_duplicates"] = bool(np.all(np.any(np.diff(r6, axis=0) != 0, axis=1)))
    ok["simple"] = bool(LinearRing(pts[:-1] if closed else pts).is_simple)
    g = np.linspace(0.002, min(U[0, 0], L[-1, 0]) - 0.002, 997)
    yu = np.interp(g, U[::-1, 0], U[::-1, 1]); yl = np.interp(g, L[:, 0], L[:, 1])
    ok["upper_above_lower"] = bool(np.all(yu > yl))
    ok["min_thickness_interior"] = float((yu - yl).min())
    ok["x_range"] = [float(pts[:, 0].min()), float(pts[:, 0].max())]
    ok["n_points"] = int(len(pts))
    return ok


def f6(v):
    s = "%.6f" % v
    return "0.000000" if s == "-0.000000" else s


def write_dat(path, name, pts):
    with open(path, "w", newline="\n") as f:
        f.write(name + "\n")
        f.write("\n".join("%s %s" % (f6(x), f6(y)) for x, y in pts) + "\n")


# ----------------------------------------------------------------------------------------------------------------
# XFOIL test
# ----------------------------------------------------------------------------------------------------------------
def xfoil_test(dat_path, Re, tmo=900):
    work = tempfile.mkdtemp(prefix="xfph_")
    try:
        shutil.copy(dat_path, os.path.join(work, "af.dat"))
        # the inviscid sweep prints nothing with graphics off, so it is captured through its own PACC polar
        cmds = ["PLOP", "G F", "", "LOAD af.dat", "PPAR", "N 200", "", "", "PANE",
                "OPER", "PACC", "inviscid.txt", "", "ASEQ -4 12 1", "PACC",
                "VPAR", "N %d" % NCRIT, "", "VISC %.0f" % Re, "ITER 200",
                "PACC", "polar.txt", "", "ASEQ -4 12 0.5", "PACC", "", "QUIT", ""]
        env = dict(os.environ, LD_PRELOAD=NOFPE, GFORTRAN_UNBUFFERED_ALL="1")
        env.pop("DISPLAY", None)
        try:
            pr = subprocess.run(["timeout", str(tmo), XFOIL], input="\n".join(cmds).encode(), cwd=work, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=tmo + 30)
            out, rc = pr.stdout.decode("latin1"), pr.returncode
        except subprocess.TimeoutExpired as e:
            out, rc = (e.stdout or b"").decode("latin1"), -9
        res = {"returncode": rc, "timed_out": rc in (124, -9)}
        load_txt = out[:out.find(".OPERi") if ".OPERi" in out else len(out)]
        m = re.search(r"Number of input coordinate points:\s*(\d+)", out)
        res["loads"] = bool(m) and "File OPEN error" not in out
        res["input_points_seen"] = int(m.group(1)) if m else None
        m = re.findall(r"airfoil nodes set from buffer airfoil nodes\s*\(\s*(\d+)\s*\)", out)
        res["panel_nodes_after_load"] = int(m[0]) if m else None
        m = re.findall(r"Number of panel nodes\s+(\d+)", out)
        res["panel_nodes_after_pane"] = int(m[-1]) if m else None
        m = re.search(r"Name:\s*(.*)", out)
        res["name_seen"] = m.group(1).strip() if m else None
        m = re.search(r"(Counterclockwise|Clockwise) ordering", out)
        res["ordering_seen"] = m.group(0) if m else None
        for key, pat in [("max_thickness", r"Max thickness =\s*([-\d.]+)\s+at x =\s*([-\d.]+)"),
                         ("max_camber", r"Max camber\s*=\s*([-\d.]+)\s+at x =\s*([-\d.]+)")]:
            mm = re.findall(pat, out)
            res[key + "_xfoil"] = [float(mm[0][0]), float(mm[0][1])] if mm else None
        m = re.findall(r"(Sharp trailing edge|Blunt trailing edge\.\s*Gap =\s*[-\d.]+)", out)
        res["te_seen"] = re.sub(r"\s+", " ", m[-1]) if m else None
        m = re.findall(r"Maximum panel corner angle =\s*([\d.]+)\s+at\s+i,x,y\s+=\s+(\d+)\s+([-\d.]+)\s+([-\d.]+)", out)
        res["max_panel_corner_angle_deg"] = ({"angle": float(m[-1][0]), "i": int(m[-1][1]), "x": float(m[-1][2]),
                                              "y": float(m[-1][3])} if m else None)
        warn = []
        for ln in load_txt.splitlines():
            if re.search(r"(?i)warning|error|fail|singular|exceed|too many|unconverged|crossed", ln) \
                    and not re.match(r"^\s*[.A-Z]{3,5}\s", ln):   # skip menu lines
                warn.append(ln.strip())
        res["load_and_pane_warnings"] = sorted(set(warn))

        def read_polar(fn):
            rows = []
            pp = os.path.join(work, fn)
            if os.path.exists(pp):
                started = False
                for ln in open(pp, errors="replace"):
                    if ln.strip().startswith("------"):
                        started = True; continue
                    if started and ln.strip():
                        try:
                            v = [float(t) for t in ln.split()]
                        except ValueError:
                            continue
                        if len(v) >= 7 and all(np.isfinite(v)):
                            rows.append(v[:7])
            return np.array(rows).reshape(-1, 7)
        I = read_polar("inviscid.txt")
        res["inviscid"] = {"n_points": int(len(I)), "alpha": I[:, 0].tolist(), "CL": I[:, 1].tolist(),
                           "CM": I[:, 4].tolist()}
        ia = {round(a, 3): c for a, c in zip(I[:, 0], I[:, 1])}
        if 0.0 in ia and 4.0 in ia:
            res["inviscid"]["CL_at_4deg"] = ia[4.0]
            res["inviscid"]["dCL_dalpha_per_rad"] = (ia[4.0] - ia[0.0]) / math.radians(4.0)
            res["inviscid"]["alpha_L0_deg"] = -ia[0.0] / ((ia[4.0] - ia[0.0]) / 4.0)
        res["viscous_convergence_failed_msgs"] = out.count("Convergence failed")
        P = read_polar("polar.txt")
        n_req = len(np.arange(-4, 12.0001, 0.5))
        res["viscous"] = {"Re": Re, "Ncrit": NCRIT, "n_requested": n_req, "n_converged": int(len(P)),
                          "converged_fraction": len(P) / n_req,
                          "polar": {"alpha": P[:, 0].tolist(), "CL": P[:, 1].tolist(), "CD": P[:, 2].tolist(),
                                    "CM": P[:, 4].tolist(), "xtr_top": P[:, 5].tolist(), "xtr_bot": P[:, 6].tolist()}}
        if len(P):
            k4 = np.where(np.abs(P[:, 0] - 4.0) < 1e-6)[0]
            res["viscous"]["CL_at_4deg"] = float(P[k4[0], 1]) if len(k4) else None
            k = int(np.argmax(P[:, 1]))
            res["viscous"]["CLmax"] = float(P[k, 1]); res["viscous"]["alpha_CLmax"] = float(P[k, 0])
            res["viscous"]["CLmax_at_sweep_end"] = bool(P[k, 0] >= 11.99)
            k = int(np.argmin(P[:, 2]))
            res["viscous"]["CDmin"] = float(P[k, 2]); res["viscous"]["alpha_CDmin"] = float(P[k, 0])
            ld = P[:, 1] / P[:, 2]
            k = int(np.argmax(ld))
            res["viscous"]["LDmax"] = float(ld[k]); res["viscous"]["alpha_LDmax"] = float(P[k, 0])
            miss = [float(a) for a in np.arange(-4, 12.0001, 0.5) if not np.any(np.abs(P[:, 0] - a) < 1e-6)]
            res["viscous"]["alpha_not_converged"] = miss
        res["stdout_tail"] = out[-600:]
        return res
    finally:
        shutil.rmtree(work, ignore_errors=True)


# ----------------------------------------------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-xfoil", action="store_true")
    args = ap.parse_args()
    os.makedirs(OUT_DAT, exist_ok=True); os.makedirs(OUT_AN, exist_ok=True)

    secs = cad_sections()
    for name in CUTS:
        s = secs[name]
        print("CAD %-4s chord %5.1f  r %5.1f-%5.1f  r_mid %5.1f  t %.2f  Re %6.0f  camber %+.3f@%.2f %+.3f@%.2f" % (
            name, s["chord_mm"], *s["r_range"], s["r_mid"], s["t_mm"], s["Re"], s["max_camber"], s["x_max_camber"],
            s["min_camber"], s["x_min_camber"]))

    edge02 = photo02_edges()
    results, cams, written = [], {}, set()
    for nn in PHOTOS:
        d = json.load(open(os.path.join(ROOT, "work", "profiles", "p%s.json" % nn)))
        dec = DECISIONS[nn]
        strip = d["strip"]["most_likely"]
        efc = d["edge_facing_camera"]
        face = efc["value"]
        cut = strip_face_cut(strip, face)
        sec = secs[cut]
        cam = np.array(d["normalised"]["camber_norm"], float)
        # R1 orientation: free end = TE, +y_norm = +Z
        X, Y = 1.0 - cam[::-1, 0], cam[::-1, 1]
        X[0], X[-1] = 0.0, 1.0
        sc = d["scale"]
        ppm = float(sc["px_per_mm_estimate"])
        vis_mm = float(d["normalised"]["chord_px"]) / ppm
        if sc.get("blade_thickness_mm") is not None:
            t_mm, t_src = float(sc["blade_thickness_mm"]), "photo (scale.blade_thickness_mm, +-%s mm)" % sc.get(
                "blade_thickness_mm_sigma", "?")
        else:
            t_mm, t_src = sec["t_mm"], "CAD thickness at cut %s (not measurable in this photo)" % cut
        tau = t_mm / vis_mm
        pts, back, diag = build_outline(X, Y, tau, te="blunt")          # the .dat (XFOIL) outline
        pts_r, back_r, diag_r = build_outline(X, Y, tau, te="round")    # as built (round TE), control only
        pts_s, back_s, diag_s = build_outline(X, Y, tau, te="sharp")    # sharp TE (as the CAD set), control only
        chk = check_dat(pts)
        chk_r = check_dat(pts_r)
        chk_s = check_dat(pts_s)
        fname, title = dat_name(nn, cut)
        recommended = RECOMMENDED[cut][0] == nn
        out_dir = OUT_DAT if recommended else OUT_EXTRA
        os.makedirs(out_dir, exist_ok=True)
        write_dat(os.path.join(out_dir, fname), title, pts)
        written.add(os.path.join(out_dir, fname))
        # photo 09 only: the same build from p09.json's alternative centre line A (free-end zone read as silhouette)
        altA = None
        if nn == "09":
            na = d["normalised_alt_A"]["full_silhouette"]
            camA = np.array(na["camber_norm"], float)
            XA, YA = 1.0 - camA[::-1, 0], camA[::-1, 1]
            XA[0], XA[-1] = 0.0, 1.0
            visA = float(na["chord_px"]) / ppm
            ptsA, _, _ = build_outline(XA, YA, t_mm / visA, te="blunt")
            altA = dict(X=XA, Y=YA, pts=ptsA, vis_mm=visA, tau=t_mm / visA, checks=check_dat(ptsA),
                        camber_at_xnorm_005_pct=100 * float(np.interp(0.05, camA[:, 0], camA[:, 1])),
                        max_camber_pct=100 * float(camA[:, 1].max()),
                        x_max_camber_dat=float(1 - camA[np.argmax(camA[:, 1]), 0]))
        # photo-02 length of the photographed face (rectified, three assumed focal lengths)
        p02 = edge02.get(cut)

        # camber statistics in the oriented visible-chord frame
        g = np.linspace(0, 1, 2001)
        yg = CubicSpline(X, Y)(g)
        kmax, kmin = int(np.argmax(yg)), int(np.argmin(yg))
        # CAD comparison
        h_cad = 1.0 - vis_mm / sec["chord_mm"]
        h_json = float(d["trace"].get("hidden_fraction_estimate", np.nan))
        xv, yv = truncate_cad(sec, min(vis_mm, sec["chord_mm"]))
        rms_vis = rms_diff(X, Y, xv, yv)
        rms_full = rms_diff(X, Y, sec["xc"], sec["yc"])
        xvj, yvj = truncate_cad(sec, sec["chord_mm"] * (1 - h_json))
        rms_json_h = rms_diff(X, Y, xvj, yvj)
        # alternatives: 180-deg rotation (other hold, same face) and mirror (tip-side face)
        Xr, Yr = cam[:, 0], -cam[:, 1]                       # free end = LE, +y = -Z ; hidden part at TE
        Xm, Ym = cam[:, 0], cam[:, 1]                        # mirror: free end = LE, +y = +Z (tip-side face)

        def trunc_te(sec_, vis):                             # hidden part at the TE: mirror trick
            s2 = dict(sec_, xc=1 - sec_["xc"][::-1], yc=sec_["yc"][::-1])
            a, b = truncate_cad(s2, vis)
            return 1 - a[::-1], b[::-1]
        alt_rot = rms_diff(Xr, Yr, *trunc_te(sec, min(vis_mm, sec["chord_mm"])))
        tip_cut = strip_face_cut(strip, "tip")
        alt_mirror = None
        if tip_cut:
            s3 = secs[tip_cut]
            alt_mirror = rms_diff(Xm, Ym, *trunc_te(s3, min(vis_mm, s3["chord_mm"])))
        # strip alternatives (same rule, other strip)
        alts = []
        for a in d["strip"].get("alternatives_not_excluded", []):
            if not isinstance(a.get("strip"), int):
                alts.append({"cut": None, "p": a.get("p"), "why": a.get("why")}); continue
            c2 = strip_face_cut(a["strip"], face)
            s2 = secs[c2]
            xa, ya = truncate_cad(s2, min(vis_mm, s2["chord_mm"]))
            alts.append({"cut": c2, "strip": a["strip"], "p_strip": a.get("p"), "why": a.get("why"),
                         "orientation": "same rule R1", "rms_vs_cad_pct": 100 * rms_diff(X, Y, xa, ya),
                         "Re_cad": s2["Re"]})
        if tip_cut:
            alts.append({"cut": tip_cut, "face": "tip-side face of strip %d" % strip,
                         "status": TIP_SIDE_EXCLUDED,
                         "p_face_pNN_json": round(1 - float(efc.get("confidence", 0.5)), 2),
                         "orientation": "mirror image of the .dat (LE <-> TE), still convex toward +Z",
                         "rms_vs_cad_pct": 100 * alt_mirror, "Re_cad": secs[tip_cut]["Re"]})
        # length of the photographed face: from the trace (visible / (1 - hidden)) and from photo 02
        ch_trace = vis_mm / (1.0 - h_json) if np.isfinite(h_json) else vis_mm
        ch_p02 = p02["chord_mm"] if p02 else None
        dev_t = ch_trace / sec["chord_mm"] - 1.0
        dev_p = (ch_p02 / sec["chord_mm"] - 1.0) if ch_p02 else None
        chord_mismatch = dev_p is not None and abs(dev_t) > 0.10 and abs(dev_p) > 0.10 and dev_t * dev_p > 0
        Re_photo = sec["Re"] * ch_trace / sec["chord_mm"]
        cams[nn] = dict(X=X, Y=Y, pts=pts, back=back, pts_r=pts_r, back_r=back_r, pts_s=pts_s, title=title, cut=cut,
                        vis_mm=vis_mm, tau=tau, t_mm=t_mm, xv=xv, yv=yv, Xr=Xr, Yr=Yr, fname=fname, h=h_cad,
                        altA=altA, recommended=recommended, Re_photo=Re_photo if chord_mismatch else None)
        if chord_mismatch:
            h_note = ("CAD/photo chord mismatch at %s, not a hidden fraction: 1 - visible/CAD chord = %.2f, but the "
                      "photographed face is ~%.1f mm long (visible %.1f mm + %.0f %% hidden per pNN.json = %.1f mm; "
                      "photo-02 edge %.1f-%.1f mm) against %.1f mm in the CAD. Hidden fraction per pNN.json: %.2f."
                      % (cut, h_cad, ch_trace, vis_mm, 100 * h_json, ch_trace, *p02["chord_mm_range"],
                         sec["chord_mm"], h_json))
        else:
            h_note = ("1 - visible chord / CAD chord. Not independent of the pNN.json estimate: px/mm was itself "
                      "derived from an assumed hidden fraction and the strip lengths in photos 02/05 (or, for 10/11, "
                      "a finger-size check; for 09, the longest extent of piece 7), so it mostly measures the "
                      "CAD-vs-photo-02 chord difference plus the assumed grip.")
        role = ("recommended file for cut %s: %s" % (cut, RECOMMENDED[cut][1]) if recommended else
                "extra view (deliverables/xfoil_dat/photos/extra_views): " + EXTRA[nn])
        rec = {
            "photo": nn, "file": os.path.relpath(os.path.join(out_dir, fname), ROOT), "name_line": title,
            "role": role, "recommended": recommended,
            "strip": {"most_likely": strip, "confidence": d["strip"]["confidence"],
                      "alternatives": d["strip"].get("alternatives_not_excluded", [])},
            "face": {"value": "%s-side (%s) cut face of strip %d" % (face, "hub" if face == "root" else "tip", strip),
                     "confidence": efc.get("confidence"), "json_note": efc.get("note", "")[:300]},
            "cut_most_likely": cut, "cut_alternatives": alts,
            "kerf_note": "saw kerf ~1 mm: the photographed face lies ~0.5 mm tipward of marker line %s (negligible: "
                         "<0.1 mm of chord change)" % cut if cut != "root" else
                         "root saw cut; the hub-side face of strip 7 lies ~0.5 mm outboard of y = 0 (negligible)",
            "orientation": {"rule": R1_TEXT, "free_end_is": "TE (low-z, cw edge)", "fingers_end_is": "LE",
                            "plus_y_norm_is": "+Z (suction, upper) face", "x_dat": "1 - x_norm", "y_dat": "+y_norm",
                            "confidence": dec["conf"], "agrees_with_pNN_json_adopted_reading": dec["agrees_with_json"],
                            "pNN_json_reading": dec["json_reading"], "evidence_for": dec["evidence_for"],
                            "evidence_against": dec["evidence_against"], "effect_if_wrong": dec["effect_if_wrong"]},
            "visible_chord_px": float(d["normalised"]["chord_px"]), "px_per_mm": ppm,
            "visible_chord_mm": vis_mm, "cad_chord_mm": sec["chord_mm"],
            "hidden_end": "LE (held in the fingers)",
            "hidden_fraction_from_cad_chord": h_cad,
            "hidden_fraction_pNN_json": h_json,
            "hidden_fraction_note": h_note,
            "photographed_chord": {
                "from_trace_mm": ch_trace, "from_trace_definition": "visible chord / (1 - pNN.json hidden fraction)",
                "photo02_edge": p02, "cad_chord_mm": sec["chord_mm"],
                "trace_vs_cad_pct": 100 * dev_t, "photo02_vs_cad_pct": (100 * dev_p) if dev_p is not None else None,
                "cad_photo_chord_mismatch": chord_mismatch,
                "Re_with_photographed_chord": Re_photo,
                "note": ("photographed face ~%.0f mm against the CAD chord %.1f mm: Re %.0f with that chord instead "
                         "of %.0f (CAD chord); xfoil_test_photos.json re_photographed_chord_control"
                         % (ch_trace, sec["chord_mm"], Re_photo, sec["Re"])) if chord_mismatch else
                        ("photographed and CAD chord agree within ~10 %; Re uses the CAD chord" if dev_p is not None
                         and abs(dev_p) <= 0.10 and abs(dev_t) <= 0.10 else
                         "trace-based and photo-02 lengths disagree (the trace-based one rests on an assumed scale, "
                         "see trace_note); Re uses the CAD chord")},
            "thickness_mm": t_mm, "thickness_source": t_src, "thickness_cad_mm": sec["t_mm"],
            "t_over_visible_chord": tau,
            "max_camber_pct": 100 * float(yg[kmax]), "x_max_camber": float(g[kmax]),
            "reflex_camber_pct": 100 * float(min(0.0, yg[kmin])), "x_reflex_camber": float(g[kmin]) if yg[kmin] < 0 else None,
            "camber_frame": "visible chord, x/c from the fingers end (LE side, 0) to the free end (TE, 1), y toward +Z",
            "rms_vs_cad_pct": 100 * rms_vis,
            "rms_vs_cad_definition": "rms over x/c in [0,1] of photo camber minus CAD mid-surface camber of the SAME "
                                     "visible piece (CAD cut truncated at the LE end to the photo's visible chord in "
                                     "mm, both normalised to that chord), % of chord",
            "rms_vs_cad_full_chord_pct": 100 * rms_full,
            "rms_vs_cad_with_json_hidden_fraction_pct": 100 * rms_json_h,
            "rms_vs_cad_if_other_hold_pct": 100 * alt_rot,
            "rms_vs_cad_if_tip_side_face_pct": (100 * alt_mirror) if alt_mirror is not None else None,
            "tip_side_face_reading": TIP_SIDE_EXCLUDED if alt_mirror is not None else
                                     "not possible (strip 1 has no tip-side sawn face)",
            "cad_at_cut": {"chord_mm": sec["chord_mm"], "arc_mm": sec["arc_mm"], "r_range_mm": sec["r_range"],
                           "r_mid_mm": sec["r_mid"], "t_mm": sec["t_mm"], "pitch_deg": sec["pitch_deg"],
                           "max_camber_pct_full_chord": 100 * sec["max_camber"], "x_max_camber": sec["x_max_camber"],
                           "min_camber_pct_full_chord": 100 * sec["min_camber"], "x_min_camber": sec["x_min_camber"]},
            "reynolds": {"Re": sec["Re"], "W_m_s": sec["W"], "r_mid_mm": sec["r_mid"], "chord_mm": sec["chord_mm"],
                         "definition": "Re = W c / nu, W = sqrt((omega r_mid)^2 + va^2), omega 130.8997 rad/s, "
                                       "va 3.3 m/s, nu 1.5e-5 m^2/s, CAD mid-surface chord and radius at mid-chord",
                         **({"note": "CAD chord %.1f mm; the photographed %s face is ~%.0f mm long (photo 02, "
                                     "p%s.json): Re ~%.0f with that chord" % (sec["chord_mm"], cut, ch_trace, nn,
                                                                            round(Re_photo, -2))}
                            if chord_mismatch else {})},
            "outline": {"leading_edge": "semicircle of radius t/2 about the camber-line end at the fingers (the "
                                        "trace stops there; the hidden part is not extrapolated)",
                        "leading_edge_note": "x = 0 is where the fingers held the strip, not the blade's leading "
                                             "edge: about %.0f %% of the chord (pNN.json) is missing at the LE, and "
                                             "XFOIL's alpha is relative to the visible chord" % (100 * h_json),
                        "trailing_edge": "BLUNT (open) base of thickness t, perpendicular to the camber line at the "
                                         "free end; first point = upper TE corner, last point = lower TE corner, "
                                         "TE midpoint at (1,0). The as-built round TE cap (radius t/2, closed) is "
                                         "left off because XFOIL 6.99 cannot solve a closed round TE: 0 of 33 "
                                         "viscous points and a wrong inviscid CL for every photo "
                                         "(xfoil_test_photos.json, rounded_te_control). Dropping the cap shortens "
                                         "the section by t/2 at the TE. XFOIL's CD includes the base drag of this "
                                         "blunt base (sharp_te_control sizes it); the CAD set uses a sharp TE.",
                        "te_gap_over_chord": diag["te_gap"],
                        "points_per_surface": N_SURF + 1,
                        "spacing": "cosine in arc length on each surface (dense at LE and TE)"},
            "geometry_checks": chk, "outline_diag": diag, "geometry_checks_round_te_control": chk_r,
            "geometry_checks_sharp_te_control": chk_s, "outline_diag_sharp_te_control": diag_s,
            "trace_note": TRACE_NOTES[nn],
            "pNN_flags": d.get("flags", [])[:3] if isinstance(d.get("flags"), list) else d.get("flags"),
        }
        if altA is not None:
            rec["free_end_zone_alt_centerline_A"] = {
                "what": "same build from p09.json normalised_alt_A.full_silhouette (free-end zone read along the "
                        "silhouette instead of the inked corner); control only, not delivered",
                "visible_chord_mm": altA["vis_mm"], "t_over_visible_chord": altA["tau"],
                "camber_at_xnorm_0.05_pct": altA["camber_at_xnorm_005_pct"],
                "camber_at_xnorm_0.05_pct_primary": 100 * float(np.interp(0.05, cam[:, 0], cam[:, 1])),
                "max_camber_pct": altA["max_camber_pct"], "x_max_camber_dat": altA["x_max_camber_dat"],
                "geometry_checks": altA["checks"]}
        results.append(rec)
        print("p%s cut %-4s vis %5.1f mm (CAD %5.1f, h %.2f) t %.2f (%s) cam %+.2f%%@%.2f reflex %+.2f%% rms %.2f%% "
              "(full %.2f, other hold %.2f, tip face %s)  ok=%s" % (
                  nn, cut, vis_mm, sec["chord_mm"], h_cad, t_mm, "CAD" if t_src.startswith("CAD") else "photo",
                  rec["max_camber_pct"], rec["x_max_camber"], rec["reflex_camber_pct"], rec["rms_vs_cad_pct"],
                  rec["rms_vs_cad_full_chord_pct"], rec["rms_vs_cad_if_other_hold_pct"],
                  "%.2f" % rec["rms_vs_cad_if_tip_side_face_pct"] if alt_mirror is not None else "-",
                  all(v for k, v in chk.items() if isinstance(v, bool) and k != "closed_te_first_eq_last")))

    # stale .dat files of earlier runs (e.g. the old photo09_cut_root.dat, or 03/12 in the main folder)
    for dd in (OUT_DAT, OUT_EXTRA):
        if os.path.isdir(dd):
            for fn in os.listdir(dd):
                pth = os.path.join(dd, fn)
                if re.match(r"photo\d\d_cut_.*\.dat$", fn) and pth not in written:
                    os.remove(pth)
                    print("removed stale", os.path.relpath(pth, ROOT))

    byphoto = {r["photo"]: r for r in results}
    rec_per_cut = {}
    for cut in CUTS[::-1]:
        nn, why = RECOMMENDED[cut]
        r = byphoto[nn]
        rec_per_cut[cut] = {"file": r["file"], "photo": nn, "Re": r["reynolds"]["Re"], "why": why,
                            "orientation_confidence": r["orientation"]["confidence"],
                            "other_views": [{"file": o["file"], "photo": o["photo"], "role": o["role"]}
                                            for o in results if o["photo"] != nn and (o["cut_most_likely"] == cut
                                                                                      or o["photo"] == "09" and cut in
                                                                                      ("root", "6|7"))]}
    meta = {"generated_by": "analysis/xfoil_dat/photo_cuts.py",
            "inputs": ["work/profiles/pNN.json", "deliverables/fan_params.json",
                       "work/scene02/strips_outline_mm.json"],
            "recommended_per_cut": rec_per_cut,
            "extra_views": {nn: {"file": byphoto[nn]["file"], "why": EXTRA[nn]} for nn in EXTRA},
            "handover_notes": [
                "One recommended photo file per cut in deliverables/xfoil_dat/photos (1|2 = photo 04, 2|3 = 06, "
                "3|4 = 07, 4|5 = 08, 5|6 = 11, 6|7 = 10, root = 13). extra_views/ holds 03 and 12 (second views of "
                "the faces in 04 and 13, kept for comparison) and 09 (root or 6|7; its free-end (TE) zone is unsettled "
                "and changes the inviscid CL(0 deg) from 0.08 to about 1.6 between the two readings in p09.json: do "
                "not use it as the root section).",
                "Photo files: x = 0 is where the fingers held the strip, not the blade leading edge; about 3-16 % of "
                "the chord (pNN.json) is missing at the LE, and XFOIL's alpha is relative to the visible chord.",
                "Photo files: blunt open TE, base = blade thickness (gap 3.2-5.4 % c), because a closed round TE gives "
                "0/33 viscous points in XFOIL 6.99; XFOIL's CD includes the base drag of that blunt base. The CAD set "
                "uses a sharp-TE variant instead. The TE model matters at these Re: with a sharp TE (control, same "
                "camber line) CDmin is ~0.003-0.011 lower and the viscous CL at 4 deg ~0.2-0.5 lower, while the "
                "inviscid CL hardly changes (xfoil_test_photos.json te_model_effect); the sharp-TE control converges "
                "poorly for 07 and 11. Compare CL and CD between the two sets with care.",
                "Cut 1|2 (photos 03/04): Re uses the CAD chord 41.7 mm; the photographed 1|2 face is only ~34 mm "
                "long (photo 02 edge 33.7-35.9 mm; visible 31 mm + 10 % hidden), so Re ~30 000 with that chord "
                "(xfoil_test_photos.json re_photographed_chord_control). The other cuts agree with the CAD chord "
                "within ~5 %.",
                "Orientation: one rule (R1) for all photos; the only residual alternative is the 180-degree reading "
                "(other hold of the same face), real only for the flat S of strip 1 (03/04); a tip-side mirror view "
                "is excluded for every photo.",
                "Saw kerf ~1 mm: each photographed face lies ~0.5 mm from its marker line (negligible)."],
            "conventions": __doc__.split("Conventions (fixed for the whole project)")[1].strip(),
            "orientation_rule": R1_TEXT,
            "tip_side_face_alternative": TIP_SIDE_EXCLUDED,
            "cad_camber_note": CAD_CAMBER_NOTE,
            "trailing_edge_note": "Each .dat has a rounded LE (semicircle, radius t/2) and a BLUNT open TE of thickness "
                                  "t (first point = upper TE corner, last point = lower TE corner, TE midpoint at "
                                  "(1,0)). The closed round TE asked for was built too (photo_check.png, dashed) but "
                                  "XFOIL 6.99 converges at 0 of 33 viscous points on it and gives a wrong inviscid "
                                  "CL, for every photo (xfoil_test_photos.json rounded_te_control). XFOIL's CD for "
                                  "the blunt base includes its base drag; the sharp-TE control (thickness tapered to "
                                  "zero over the last %.0f t, as the CAD set's cad_sharp_te variant) shows how much, "
                                  "and that the viscous CL depends on the TE model as well (xfoil_test_photos.json "
                                  "sharp_te_control, te_model_effect). The CAD set delivers sharp-TE files for XFOIL, "
                                  "so the two sets use different TE models." % TAPER_T,
            "cad_frame_check": "fm.blade_eval(p, x, y, k=0) with the global azimuth (31.62 deg) lies on blade 0 of "
                               "deliverables/fan.stl (median distance to the STL surface 0.93 mm = t/2, i.e. the "
                               "mid-surface); without the azimuth it is 12-21 mm off every blade. Section shapes, r "
                               "and z do not depend on the azimuth.",
            "cad_sections": {n: {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in secs[n].items()
                                 if k not in ("xc", "yc")} for n in CUTS},
            "photos": results}
    json.dump(meta, open(os.path.join(OUT_AN, "photo_cuts.json"), "w"), indent=1)

    make_figure(cams, secs, results)

    if not args.no_xfoil:
        jobs = [(r["photo"], os.path.join(ROOT, r["file"]), r["reynolds"]["Re"]) for r in results]
        tmpd = tempfile.mkdtemp(prefix="photo_ctrl_")
        jobs_r, jobs_s, jobs_x = [], [], {}
        for r in results:
            nn = r["photo"]; c = cams[nn]; Re = r["reynolds"]["Re"]
            pr_ = os.path.join(tmpd, "round_" + os.path.basename(r["file"]))    # as-built round TE
            write_dat(pr_, c["title"][:40] + " roundTE", c["pts_r"])
            jobs_r.append((nn, pr_, Re))
            ps_ = os.path.join(tmpd, "sharp_" + os.path.basename(r["file"]))    # sharp TE (as the CAD set)
            write_dat(ps_, c["title"][:40] + " sharpTE", c["pts_s"])
            jobs_s.append((nn, ps_, Re))
            if c["Re_photo"]:                                # Re with the photographed chord (cut 1|2)
                jobs_x[(nn, "re")] = (os.path.join(ROOT, r["file"]), c["Re_photo"])
            if c["altA"] is not None:                        # photo 09 free-end zone, alternative centre line A
                pa_ = os.path.join(tmpd, "altA_" + os.path.basename(r["file"]))
                write_dat(pa_, "Photo 09 alt centre line A", c["altA"]["pts"])
                jobs_x[(nn, "altA")] = (pa_, Re)
        allj = ([("main", j[0], j[1], j[2]) for j in jobs] + [("round", j[0], j[1], j[2]) for j in jobs_r]
                + [("sharp", j[0], j[1], j[2]) for j in jobs_s]
                + [(k[1], k[0], v[0], v[1]) for k, v in jobs_x.items()])
        allj.sort(key=lambda j: j[0] != "round")             # the slow non-converging round-TE runs first
        with ThreadPoolExecutor(max_workers=min(10, os.cpu_count() or 2)) as ex:
            res_all = dict(zip([(j[0], j[1]) for j in allj], ex.map(lambda j: xfoil_test(j[2], j[3]), allj)))
        shutil.rmtree(tmpd, ignore_errors=True)
        outs = [res_all[("main", j[0])] for j in jobs]
        outs_r = [res_all[("round", j[0])] for j in jobs_r]
        outs_s = [res_all[("sharp", j[0])] for j in jobs_s]

        def brief(o, what):
            v = o.get("viscous", {})
            return {"what": what, "loads": o.get("loads"), "te_seen": o.get("te_seen"),
                    "load_and_pane_warnings": o.get("load_and_pane_warnings"),
                    "inviscid_CL_at_0deg": dict(zip([round(a, 3) for a in o.get("inviscid", {}).get("alpha", [])],
                                                    o.get("inviscid", {}).get("CL", []))).get(0.0),
                    "inviscid_CL_at_4deg": o.get("inviscid", {}).get("CL_at_4deg"),
                    "inviscid_alpha_L0_deg": o.get("inviscid", {}).get("alpha_L0_deg"),
                    "Re": v.get("Re"), "viscous_converged": v.get("n_converged"),
                    "viscous_converged_fraction": v.get("converged_fraction"),
                    "CL_at_4deg": v.get("CL_at_4deg"), "CLmax": v.get("CLmax"), "alpha_CLmax": v.get("alpha_CLmax"),
                    "CDmin": v.get("CDmin"), "alpha_CDmin": v.get("alpha_CDmin"), "LDmax": v.get("LDmax"),
                    "polar": v.get("polar")}
        xt = {"xfoil": "XFOIL 6.99 (/usr/bin/xfoil) with LD_PRELOAD analysis/xfoil_b/nofpe.so (graphics off)",
              "procedure": ["LOAD file", "PPAR N 200 (accept) + PANE", "OPER: inviscid ASEQ -4 12 1",
                            "VPAR N %d" % NCRIT, "VISC Re of the cut (CAD chord, r_mid)", "ITER 200",
                            "PACC polar; ASEQ -4 12 0.5"],
              "converged_definition": "points written to the PACC polar (XFOIL adds only converged points)",
              "inviscid_capture": "with graphics off XFOIL prints nothing for inviscid points, so the inviscid sweep is "
                                  "accumulated into its own PACC polar (PACC is switched off again before VISC)",
              "controls": {"rounded_te_control": "same profile with the as-built closed round TE (not delivered)",
                           "sharp_te_control": "same profile with a sharp TE: half-thickness tapered linearly to zero "
                                               "over the last %.0f t of the chord along the camber line, as the CAD "
                                               "set's cad_sharp_te variant (not delivered); CDmin(blunt) - "
                                               "CDmin(sharp) ~ base drag of the blunt base" % TAPER_T,
                           "re_photographed_chord_control": "cut 1|2 only: the delivered file at Re with the "
                                                            "photographed chord (~34 mm) instead of the CAD chord",
                           "alt_centerline_A_control": "photo 09 only: the same build from p09.json's alternative "
                                                       "centre line A (free-end zone read along the silhouette)"},
              "files": []}
        for (nn, path, Re), o, orr, osh in zip(jobs, outs, outs_r, outs_s):
            o = dict(o)
            ctrl = {"what": "same profile with the as-built closed round TE (not delivered)",
                    "loads": orr.get("loads"), "te_seen": orr.get("te_seen"),
                    "max_panel_corner_angle_deg": orr.get("max_panel_corner_angle_deg"),
                    "inviscid_CL_at_4deg": orr.get("inviscid", {}).get("CL_at_4deg"),
                    "viscous_converged": orr.get("viscous", {}).get("n_converged"),
                    "viscous_converged_fraction": orr.get("viscous", {}).get("converged_fraction"),
                    "viscous_convergence_failed_msgs": orr.get("viscous_convergence_failed_msgs")}
            entry = dict(photo=nn, file=os.path.relpath(path, ROOT), recommended=cams[nn]["recommended"], **o,
                         rounded_te_control=ctrl)
            sh = brief(osh, "same profile with a sharp TE (taper over the last %.0f t; not delivered)" % TAPER_T)
            vb = o.get("viscous", {})
            sh_ok = (sh["viscous_converged_fraction"] or 0) >= 0.5
            sh["comparable"] = sh_ok
            if sh_ok and vb.get("CDmin") is not None and sh["CDmin"] is not None:
                sh["CDmin_blunt_minus_sharp"] = vb["CDmin"] - sh["CDmin"]
            if sh_ok and vb.get("CL_at_4deg") is not None and sh["CL_at_4deg"] is not None:
                sh["CL_at_4deg_blunt_minus_sharp"] = vb["CL_at_4deg"] - sh["CL_at_4deg"]
            entry["sharp_te_control"] = sh
            if ("re", nn) in res_all:
                entry["re_photographed_chord_control"] = brief(
                    res_all[("re", nn)], "delivered file at Re %.0f (photographed chord ~%.0f mm instead of the CAD "
                                         "chord)" % (cams[nn]["Re_photo"],
                                                     cams[nn]["Re_photo"] / Re * secs[cams[nn]["cut"]]["chord_mm"]))
            if ("altA", nn) in res_all:
                entry["alt_centerline_A_control"] = brief(
                    res_all[("altA", nn)], "p09.json alternative centre line A (free-end zone along the silhouette), "
                                           "same thickness, Re and build; not delivered")
            xt["files"].append(entry)
            v = o.get("viscous", {})
            print("XFOIL p%s loads=%s pts=%s nodes=%s %s warn=%d inv CL4=%s | Re %.0f conv %d/%d CL4=%s CLmax=%s@%s "
                  "CDmin=%s | roundTE: conv %s, inv CL4 %s | sharpTE: conv %s CL4 %s CDmin %s" % (
                      nn, o.get("loads"), o.get("input_points_seen"), o.get("panel_nodes_after_pane"), o.get("te_seen"),
                      len(o.get("load_and_pane_warnings", [])),
                      "%.3f" % o["inviscid"]["CL_at_4deg"] if "CL_at_4deg" in o.get("inviscid", {}) else None,
                      Re, v.get("n_converged", 0), v.get("n_requested", 0), v.get("CL_at_4deg"),
                      v.get("CLmax"), v.get("alpha_CLmax"), v.get("CDmin"), ctrl["viscous_converged"],
                      ctrl["inviscid_CL_at_4deg"], sh["viscous_converged"], sh["CL_at_4deg"], sh["CDmin"]))
            for key in ("re_photographed_chord_control", "alt_centerline_A_control"):
                if key in entry:
                    e = entry[key]
                    print("   %s: Re %.0f inv CL0 %s CL4 %s | conv %s CL4 %s CLmax %s@%s CDmin %s" % (
                        key, e["Re"], e["inviscid_CL_at_0deg"], e["inviscid_CL_at_4deg"], e["viscous_converged"],
                        e["CL_at_4deg"], e["CLmax"], e["alpha_CLmax"], e["CDmin"]))
        xt["summary"] = [{"photo": e["photo"], "file": e["file"], "recommended": e["recommended"],
                          "loads": e["loads"], "warnings": e["load_and_pane_warnings"],
                          "panel_nodes": e["panel_nodes_after_pane"], "Re": e["viscous"]["Re"],
                          "converged": "%d/%d" % (e["viscous"]["n_converged"], e["viscous"]["n_requested"]),
                          "converged_fraction": e["viscous"]["converged_fraction"],
                          "CL_at_4deg": e["viscous"].get("CL_at_4deg"), "CLmax": e["viscous"].get("CLmax"),
                          "alpha_CLmax": e["viscous"].get("alpha_CLmax"), "CDmin": e["viscous"].get("CDmin"),
                          "inviscid_CL_at_4deg": e["inviscid"].get("CL_at_4deg"),
                          "sharp_te_CDmin": e["sharp_te_control"]["CDmin"],
                          "sharp_te_converged_fraction": e["sharp_te_control"]["viscous_converged_fraction"],
                          "round_te_converged": e["rounded_te_control"]["viscous_converged"]} for e in xt["files"]]
        dcd = {e["photo"]: e["sharp_te_control"]["CDmin_blunt_minus_sharp"] for e in xt["files"]
               if "CDmin_blunt_minus_sharp" in e["sharp_te_control"]}
        dcl = {e["photo"]: e["sharp_te_control"]["CL_at_4deg_blunt_minus_sharp"] for e in xt["files"]
               if "CL_at_4deg_blunt_minus_sharp" in e["sharp_te_control"]}
        poor = sorted(e["photo"] for e in xt["files"] if not e["sharp_te_control"]["comparable"])
        xt["te_model_effect"] = {
            "what": "delivered blunt TE minus the sharp-TE control, viscous, same Re (photos whose sharp-TE run "
                    "converged at >= half the points)",
            "CDmin_blunt_minus_sharp": dcd, "CL_at_4deg_blunt_minus_sharp": dcl,
            "sharp_te_converged_under_half": poor,
            "note": ("The TE model matters at these Re: the blunt base adds CDmin %.3f-%.3f (base drag) and gives "
                     "viscous CL(4 deg) %.2f-%.2f higher than a sharp TE, while the inviscid CL changes little; the "
                     "sharp-TE control converges at under half the points for %s. Neither is the as-built round TE, "
                     "which XFOIL 6.99 cannot solve; the CAD set's sharp-TE files sit at the low-CL, low-CD end."
                     % (min(dcd.values()), max(dcd.values()), min(dcl.values()), max(dcl.values()),
                        ", ".join(poor) or "none")) if dcd and dcl else None}
        for e in xt["files"]:
            if e["photo"] in ("09",):
                a = e.get("alt_centerline_A_control", {})
                xt["photo09_free_end_zone"] = {
                    "inviscid_CL_at_0deg_primary": dict(
                        zip([round(v, 3) for v in e["inviscid"]["alpha"]], e["inviscid"]["CL"])).get(0.0),
                    "inviscid_CL_at_0deg_alt_centerline_A": a.get("inviscid_CL_at_0deg"),
                    "viscous_CL_at_4deg_primary": e["viscous"].get("CL_at_4deg"),
                    "viscous_CL_at_4deg_alt_centerline_A": a.get("CL_at_4deg"),
                    "note": "the two readings of the free-end zone in p09.json give very different lift; 09 is not "
                            "recommended (root: photo 13)"}
        print("TE model effect:", xt["te_model_effect"]["note"])
        json.dump(xt, open(os.path.join(OUT_AN, "xfoil_test_photos.json"), "w"), indent=1)


# ----------------------------------------------------------------------------------------------------------------
def make_figure(cams, secs, results):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(5, 2, figsize=(16, 17.5), layout="constrained")
    fig.get_layout_engine().set(h_pad=0.08, hspace=0.02)
    hl = {}
    for ax, rec in zip(axes.T.ravel(), results):
        nn = rec["photo"]; c = cams[nn]; sec = secs[c["cut"]]
        ch = sec["chord_mm"]
        # CAD camber line (full chord, mm, LE at 0) and its +-t/2 band
        xc, yc = sec["xc"] * ch, sec["yc"] * ch
        ax.fill_between(xc, yc - sec["t_mm"] / 2, yc + sec["t_mm"] / 2, color="0.85", lw=0, label="CAD section (mid-surface +- t/2)")
        ax.plot(xc, yc, color="0.25", lw=1.4, label="CAD camber line of the cut")
        # photo profile placed on the CAD visible piece: its TE on the CAD TE, its chord along the CAD chord of the
        # visible piece (rotation only, scale = visible chord in mm)
        P = np.column_stack([sec["xc"], sec["yc"]]) * ch
        TE = P[-1]
        dist = np.linalg.norm(P - TE, axis=1)
        vis = min(c["vis_mm"], dist.max())
        k = int(np.where(dist >= vis)[0][-1]); f = (dist[k] - vis) / (dist[k] - dist[k + 1])
        A = P[k] + f * (P[k + 1] - P[k])
        e = (TE - A) / np.linalg.norm(TE - A); n = np.array([-e[1], e[0]])
        L = c["vis_mm"]

        def place(x, y, Lc=L):
            return TE + np.outer(x - 1.0, e * Lc) + np.outer(y, n * Lc)
        b = c["back"]
        Pv = b["LEp"] + b["ch"] * c["pts"] @ b["R"]          # .dat points back in the visible-chord frame
        Q = place(Pv[:, 0], Pv[:, 1])
        b = c["back_r"]
        Pr = b["LEp"] + b["ch"] * c["pts_r"] @ b["R"]
        Qr = place(Pr[:, 0], Pr[:, 1])
        ax.plot(Qr[:, 0], Qr[:, 1], color="#1f77b4", lw=0.7, ls="--", label="as-built round TE cap (not in .dat)")
        ax.fill(Q[:, 0], Q[:, 1], color="#1f77b4", alpha=0.35, lw=0)
        ax.plot(Q[:, 0], Q[:, 1], color="#1f77b4", lw=0.8, label="photo %s outline (.dat)" % nn)
        Cp = place(c["X"], c["Y"])
        ax.plot(Cp[:, 0], Cp[:, 1], color="#d62728", lw=1.4, label="photo camber (R1: free end = TE, hump to +Z)")
        # 'other hold' (180-degree rotation): free end = LE, so it is placed with its free end on the CAD LE
        LEc = P[0]
        dl = np.linalg.norm(P - LEc, axis=1)
        vl = min(c["vis_mm"], dl.max())
        k2 = int(np.where(dl <= vl)[0][-1])
        B2 = P[k2] + ((vl - dl[k2]) / max(dl[k2 + 1] - dl[k2], 1e-12)) * (P[k2 + 1] - P[k2]) if k2 + 1 < len(P) else P[k2]
        e2 = (B2 - LEc) / np.linalg.norm(B2 - LEc); n2 = np.array([-e2[1], e2[0]])
        Cr = LEc + np.outer(c["Xr"], e2 * L) + np.outer(c["Yr"], n2 * L)
        ax.plot(Cr[:, 0], Cr[:, 1], color="#d62728", lw=0.9, ls=":",
                label="other hold (180 deg: free end = LE, hump to -Z), placed from the CAD LE")
        if c["altA"] is not None:                            # photo 09: the other reading of the free-end zone
            CA = place(c["altA"]["X"], c["altA"]["Y"], Lc=c["altA"]["vis_mm"])
            ax.plot(CA[:, 0], CA[:, 1], color="#ff7f0e", lw=1.2, ls="--",
                    label="photo 09 camber with p09.json alt. centre line A (free-end zone)")
        ax.plot([A[0]], [A[1]], marker="|", color="k", ms=12)
        ax.set_aspect(2.0)
        ax.set_xlim(-3, ch + 3)
        if c["recommended"]:
            head = "Photo %s  cut %s  -  RECOMMENDED file for this cut" % (nn, c["cut"])
        elif nn == "09":
            head = "Photo 09  root or 6|7  -  extra view, NOT recommended (free-end zone unsettled)"
        else:
            head = "Photo %s  cut %s  -  extra view (%s)" % (nn, c["cut"], NAME_EXTRA[nn].strip(" ()"))
        mism = (" (face ~%.0f mm)" % rec["photographed_chord"]["from_trace_mm"]
                if rec["photographed_chord"]["cad_photo_chord_mismatch"] else "")
        ax.set_title("%s\norientation conf %.2f, rms vs CAD %.1f %% c (other hold %.1f)  |  visible %.1f of %.1f mm "
                     "CAD chord%s, t %.2f mm" % (head, rec["orientation"]["confidence"], rec["rms_vs_cad_pct"],
                                                 rec["rms_vs_cad_if_other_hold_pct"], c["vis_mm"], ch, mism,
                                                 c["t_mm"]),
                     fontsize=9.2)
        ax.text(0.0, 0.03, "LE (hidden in fingers)", transform=ax.transAxes, fontsize=8, color="0.3")
        ax.text(1.0, 0.03, "TE (free end)", transform=ax.transAxes, fontsize=8, color="0.3", ha="right")
        ax.grid(alpha=0.3); ax.tick_params(labelsize=8)
        for h_, l_ in zip(*ax.get_legend_handles_labels()):
            l_ = re.sub(r"photo \d\d outline", "photo outline", l_)
            if l_ not in hl:
                hl[l_] = h_
    fig.suptitle("Photo cut profiles over the CAD camber line of their cut: mm, x along the CAD chord from the LE, y "
                 "toward +Z (y exaggerated 2x); photo placed with its free end on the CAD TE. Black tick = start of "
                 "the visible part.", fontsize=11)
    fig.legend(list(hl.values()), list(hl.keys()), loc="outside lower center", ncol=4, fontsize=9, frameon=False)
    fig.savefig(os.path.join(OUT_AN, "photo_check.png"), dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    main()
