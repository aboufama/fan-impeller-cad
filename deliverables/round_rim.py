"""Blade solid with a rounded rim, built by construction (OCC's edge fillet fails on the closed rim edges).

Top and bottom faces are the kernel's offset B-spline surfaces trimmed by the outline inset by the rim radius;
the rim is a smooth loft from the top edge around a rounded profile (two quarter rounds joined by a flat band)
to the bottom edge.  The two sharp outline corners that lie INSIDE the hub wall (pattern y < -2.5 mm) are
rounded to R_OPEN first, otherwise the inset outline would loop on itself there; the visible outline is
unchanged.

Root blend: OCC cannot fillet the blade / hub-wall junction (the blade edge meets the wall at a very shallow
angle), so the blend is part of the blade faces: within ROOT_W of the hub wall each face flares outward by
ROOT_A * (1 - d / ROOT_W)^2, d = distance outside the wall."""
import numpy as np
from scipy.interpolate import splev, splprep
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
from OCP.BRep import BRep_Tool
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_MakeWire,
                                BRepBuilderAPI_Sewing)
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.Geom2dAPI import Geom2dAPI_Interpolate
from OCP.GeomAPI import GeomAPI_Interpolate
from OCP.TColStd import TColStd_HArray1OfReal
from OCP.TColgp import TColgp_HArray1OfPnt, TColgp_HArray1OfPnt2d
from OCP.TopAbs import TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Pnt, gp_Pnt2d

import cad

RIM_R = 0.6
R_OPEN = 1.2          # minimum convex radius of the outline used for the rounded build
N = 420               # sections points around the outline
ARC_DEG = (22.5, 45.0, 67.5)
ROOT_A = 0.0          # height of the root blend at the wall (per face), 0 = none
ROOT_W = 1.0          # width of the root blend
WALL = None           # (wall_radius(z) callable, z of the hub's bottom rim); set by build_cad.py
OUTLINE_GROW = 0.0    # outline offset compensating the silhouette lost to the rim rounds (see build_cad.py)
KNOT_STEP = 0.5       # knot spacing of the blade faces over the root band when the blend is on


def _smoothstep(s):
    s = np.clip(s, 0.0, 1.0)
    return s * s * (3 - 2 * s)


def half_thickness(blade, S, y):
    """Half thickness at mid-surface points S (pattern ordinate y), including the root blend."""
    h = 0.5 * blade.thickness(y)
    if ROOT_A <= 0 or WALL is None:
        return h
    wall_r, _ = WALL
    d = np.hypot(S[:, 0], S[:, 1]) - wall_r(S[:, 2])
    q = np.clip((ROOT_W - d) / ROOT_W, 0.0, 1.5)           # 0 at the outer end of the blend, 1 at the wall
    psi = np.where(q <= 1.0, q * q, 1 + 2 * (q - 1) - 2 * (q - 1) ** 2)      # levels off 0.5 W inside the wall
    return h + ROOT_A * psi * _smoothstep((d + 0.5 * ROOT_W + 1.2) / 1.2)    # plain thickness deeper inside


def offset_fit(blade, sign):
    """Bicubic B-spline approximating S + sign * half_thickness * n over the kernel's (x, y) rectangle
    (cad.offset_surface_fit plus the root blend).  The hub wall crosses the pattern obliquely, so with the
    blend on the knots are refined to 0.5 mm in both directions over the root band.
    Returns (ctrl, ku, kv, info)."""
    flare = ROOT_A > 0 and WALL is not None
    if not flare:
        return cad.offset_surface_fit(blade, sign)
    O = blade.outline(blade.outline_s(2000))

    def target(xx, yy):
        X, Y = np.meshgrid(xx, yy, indexing="ij")
        S, _, _, n = blade.eval(X.ravel(), Y.ravel())
        return (S + sign * half_thickness(blade, S, Y.ravel())[:, None] * n).reshape(len(xx), len(yy), 3)

    def refine(kn, lo, hi, step):
        kn = np.asarray(kn, float)
        for v in np.arange(lo, hi + 1e-9, step):
            if kn[0] < v < kn[-1] and np.abs(kn - v).min() > 0.2 * step:
                kn = np.sort(np.r_[kn, v])
        return kn

    ku = refine(cad._refined_knots(blade.ku, 4, 3), O[:, 0].min() - 0.5, O[:, 0].max() + 0.5, KNOT_STEP)
    kv = refine(cad._refined_knots(blade.kv, 4, 3), O[:, 1].min() - 0.5, 2.5, KNOT_STEP)
    uu = np.unique(ku); vv = np.unique(kv)
    x = np.unique(np.concatenate([np.linspace(a, c, 5) for a, c in zip(uu[:-1], uu[1:])]))
    y = np.unique(np.concatenate([np.linspace(a, c, 5) for a, c in zip(vv[:-1], vv[1:])]))
    Bu = cad.fm.bspline_basis(ku, 3, x); Bv = cad.fm.bspline_basis(kv, 3, y)
    P = np.einsum("ia,ajk,bj->ibk", np.linalg.pinv(Bu), target(x, y), np.linalg.pinv(Bv))
    xc = np.linspace(O[:, 0].min(), O[:, 0].max(), 301)
    yc = np.unique(np.r_[np.linspace(O[:, 1].min(), 4.0, 131), np.linspace(4.0, O[:, 1].max(), 60)])
    err = np.linalg.norm(eval_fit(P, ku, kv, *[g.ravel() for g in np.meshgrid(xc, yc, indexing="ij")])
                         - target(xc, yc).reshape(-1, 3), axis=1)
    info = {"n_ctrl": [len(ku) - 4, len(kv) - 4], "max_err_mm_in_outline_bbox": float(err.max()),
            "p99_err_mm": float(np.percentile(err, 99))}
    return P, ku, kv, info


def eval_fit(P, ku, kv, x, y, chunk=4000):
    out = np.empty((len(x), 3))
    for i in range(0, len(x), chunk):
        Bu = cad.fm.bspline_basis(ku, 3, x[i:i + chunk]); Bv = cad.fm.bspline_basis(kv, 3, y[i:i + chunk])
        out[i:i + chunk] = np.einsum("ai,ijk,aj->ak", Bu, P, Bv)
    return out


def _params(t):
    h = TColStd_HArray1OfReal(1, len(t))
    for i, v in enumerate(t):
        h.SetValue(i + 1, float(v))
    return h


def _closed_curve3d(P, t):
    h = TColgp_HArray1OfPnt(1, len(P))
    for i, q in enumerate(P):
        h.SetValue(i + 1, gp_Pnt(float(q[0]), float(q[1]), float(q[2])))
    it = GeomAPI_Interpolate(h, _params(t), True, 1e-7)
    it.Perform()
    if not it.IsDone():
        raise RuntimeError("3D interpolation failed")
    return BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(it.Curve()).Edge()).Wire()


def _closed_curve2d(P, t):
    h = TColgp_HArray1OfPnt2d(1, len(P))
    for i, q in enumerate(P):
        h.SetValue(i + 1, gp_Pnt2d(float(q[0]), float(q[1])))
    it = Geom2dAPI_Interpolate(h, _params(t), True, 1e-9)
    it.Perform()
    if not it.IsDone():
        raise RuntimeError("2D interpolation failed")
    return it.Curve()


def smooth_outline(blade, n=N, r_open=R_OPEN):
    """(c, m, t): n outline points (ccw, corners with convex radius < r_open rounded), unit outward normals
    and the curve parameters shared by all rim sections (denser where the outline curves)."""
    c0 = blade.outline(blade.outline_s(6000))
    poly = orient(Polygon(c0).buffer(-r_open, quad_segs=48).buffer(r_open + OUTLINE_GROW, quad_segs=48), 1.0)
    xy = np.asarray(poly.exterior.coords)[:-1]
    keep = np.r_[True, np.linalg.norm(np.diff(xy, axis=0), axis=1) > 1e-5]
    xy = xy[keep]
    lo = np.where(xy[:, 1] < xy[:, 1].min() + 2.0)[0]                 # seam in the middle of the buried edge
    xy = np.roll(xy, -int(lo[np.argmin(np.abs(xy[lo, 0] - xy[lo, 0].mean()))]), axis=0)
    cl = np.vstack([xy, xy[:1]])
    u = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(cl, axis=0), axis=1))]
    tck, _ = splprep([cl[:, 0], cl[:, 1]], u=u, per=True, s=len(cl) * 1e-7, k=3)
    ud = np.linspace(0.0, u[-1], 20001)
    d1 = np.array(splev(ud, tck, der=1)).T
    d2 = np.array(splev(ud, tck, der=2)).T
    kap = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / np.linalg.norm(d1, axis=1) ** 3
    dens = 1 + 4 * np.minimum(kap, 1.5)
    w = np.r_[0.0, np.cumsum(0.5 * (dens[1:] + dens[:-1]) * np.diff(ud))]
    us = np.interp(np.linspace(0.0, w[-1], n + 1)[:-1], w, ud)
    c = np.array(splev(us, tck)).T
    d = np.array(splev(us, tck, der=1)).T
    m = np.column_stack([d[:, 1], -d[:, 0]]) / np.linalg.norm(d, axis=1)[:, None]      # outward for ccw
    return c, m, np.r_[us, u[-1]]


def blade_shell_round(blade, info, r=None):
    r = RIM_R if r is None else r
    c, m, t = smooth_outline(blade)
    q = c - r * m                                                                       # inset outline
    c2d = _closed_curve2d(q, t)
    faces, ends = [], []
    for sign, name in ((+1, "top"), (-1, "bottom")):
        P, ku, kv, fi = offset_fit(blade, sign)
        info[f"offset_fit_{name}"] = fi
        f, e = cad._face_on_surface(cad.make_bspline_surface(P, ku, kv), c2d)
        faces.append(f if sign > 0 else TopoDS.Face_s(f.Reversed()))
        ends.append(eval_fit(P, ku, kv, q[:, 0], q[:, 1]))          # the face's edge, sampled
    A, _, _, _ = blade.eval(q[:, 0], q[:, 1])           # mid-surface at the inset outline
    B, _, _, n = blade.eval(c[:, 0], c[:, 1])           # mid-surface at the outline
    h = half_thickness(blade, A, q[:, 1])[:, None]
    rr = np.minimum(r, 0.95 * h)
    sections = [ends[0]]
    for sg, E in ((+1.0, ends[0]), (-1.0, ends[1])):
        arc = [E - sg * rr * n + np.sin(np.radians(a)) * (B - A) + sg * np.cos(np.radians(a)) * rr * n
               for a in ARC_DEG + (90.0,)]              # quarter round from the face edge to the flat edge band
        sections += arc if sg > 0 else arc[::-1]
    sections.append(ends[1])
    loft = BRepOffsetAPI_ThruSections(False, False, 1e-6)
    loft.CheckCompatibility(False)
    for S in sections:                                  # same parameters -> same knots for every section
        loft.AddWire(_closed_curve3d(S, t))
    loft.Build()
    if not loft.IsDone():
        raise RuntimeError("rim loft failed")
    sew = BRepBuilderAPI_Sewing(2e-3)
    for f in faces:
        sew.Add(f)
    sew.Add(loft.Shape())
    sew.Perform()
    sh = sew.SewedShape()
    if sh.ShapeType() != TopAbs_SHELL:
        ex = TopExp_Explorer(sh, TopAbs_SHELL)
        if not ex.More():
            raise RuntimeError("sewing produced no shell")
        sh = ex.Current()
    shell = TopoDS.Shell_s(sh)
    if not BRep_Tool.IsClosed_s(shell):
        raise RuntimeError("sewn shell is not closed")
    info["rim_round_by_construction"] = r
    info["root_blend_by_construction"] = [ROOT_A, ROOT_W] if (ROOT_A > 0 and WALL is not None) else None
    return BRepBuilderAPI_MakeSolid(shell).Solid()
