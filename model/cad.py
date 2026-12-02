#!/usr/bin/env python3
"""cad.py - B-rep (CadQuery / OCP) construction of exactly the geometry of fanmodel.py.

build_cad(params, underside=True) -> one cq.Solid (hub + n blades fused).
export(params, out_dir)           -> fan.step, fan.stl, hub.step, blade.step (+ report)
verify_cad_vs_mesh(params)        -> two-sided sampled distances CAD tessellation <-> fast mesh

Blade construction (method "shell", the default):
  * the mid-surface is the kernel's bicubic B-spline (same knots / control points);
  * the +t/2 and -t/2 faces are B-spline surfaces over the SAME (x, y) parameter rectangle,
    least-squares fitted (refined knots, error < 2e-4 mm, reported) to S +- t(y)/2 * n;
  * the outline is the kernel's periodic cubic B-spline as a Geom2d curve in the surfaces'
    own (u, v) = (x, y) parameter space -> edge on surface -> trimmed face;
  * the rim is the ruled surface between the two rim edges (rulings along the normal);
  * sewing -> closed shell -> solid.
Fallbacks, tried automatically and reported in info["method"]:
  "thicken": trimmed face on the exact mid-surface offset by -t/2, BRepOffset thickening;
  "prism":   thickened untrimmed patch intersected with a prism swept from the outline
             along the mean surface normal (the rim then follows the mean normal).
"""
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fanmodel as fm  # noqa: E402

import cadquery as cq  # noqa: E402
from OCP.BRep import BRep_Tool  # noqa: E402
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace,  # noqa: E402
                                BRepBuilderAPI_MakeSolid, BRepBuilderAPI_MakeWire, BRepBuilderAPI_Sewing)
from OCP.BRepCheck import BRepCheck_Analyzer  # noqa: E402
from OCP.BRepGProp import BRepGProp  # noqa: E402
from OCP.BRepLib import BRepLib  # noqa: E402
from OCP.Geom import Geom_BSplineSurface  # noqa: E402
from OCP.Geom2d import Geom2d_BSplineCurve  # noqa: E402
from OCP.GeomFill import GeomFill  # noqa: E402
from OCP.GProp import GProp_GProps  # noqa: E402
from OCP.TColgp import TColgp_Array1OfPnt2d, TColgp_Array2OfPnt  # noqa: E402
from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal  # noqa: E402
from OCP.TopAbs import TopAbs_SHELL, TopAbs_SOLID  # noqa: E402
from OCP.TopExp import TopExp_Explorer  # noqa: E402
from OCP.TopoDS import TopoDS  # noqa: E402
from OCP.gp import gp_Pnt, gp_Pnt2d  # noqa: E402

OFFSET_FIT_TOL = 2e-4      # mm, accepted fit error of the +-t/2 surfaces
STL_DEFLECTION = 0.02      # mm


# ----------------------------------------------------------------------------
# OCP helpers
# ----------------------------------------------------------------------------
def _real_array(vals):
    a = TColStd_Array1OfReal(1, len(vals))
    for i, v in enumerate(vals):
        a.SetValue(i + 1, float(v))
    return a


def _int_array(vals):
    a = TColStd_Array1OfInteger(1, len(vals))
    for i, v in enumerate(vals):
        a.SetValue(i + 1, int(v))
    return a


def _knots_mults(kn):
    u, c = np.unique(np.round(np.asarray(kn, float), 12), return_counts=True)
    return u, c


def make_bspline_surface(ctrl, ku, kv, degree=3):
    """Geom_BSplineSurface from kernel data: ctrl (nu, nv, 3), full knot vectors ku, kv."""
    ctrl = np.asarray(ctrl, float)
    nu, nv = ctrl.shape[:2]
    poles = TColgp_Array2OfPnt(1, nu, 1, nv)
    for i in range(nu):
        for j in range(nv):
            poles.SetValue(i + 1, j + 1, gp_Pnt(*map(float, ctrl[i, j])))
    uk, um = _knots_mults(ku); vk, vm = _knots_mults(kv)
    return Geom_BSplineSurface(poles, _real_array(uk), _real_array(vk), _int_array(um), _int_array(vm),
                               degree, degree, False, False)


def make_outline_curve2d(blade):
    """The kernel's periodic cubic outline as a Geom2d_BSplineCurve (counter-clockwise)."""
    O = blade.O if blade.ccw else blade.O[::-1]
    K = len(O)
    poles = TColgp_Array1OfPnt2d(1, K)
    for i in range(K):
        poles.SetValue(i + 1, gp_Pnt2d(float(O[i, 0]), float(O[i, 1])))
    return Geom2d_BSplineCurve(poles, _real_array(np.arange(K + 1)), _int_array(np.ones(K + 1)), 3, True)


def _volume(shape, defl=0.01):
    """Volume (mm^3) from a tessellation with an absolute deflection of 0.01 mm.
    (BRepGProp's Gauss integration proved unreliable on the trimmed B-spline faces of the
    blades: errors of 1-3 % were observed, with and without an explicit tolerance.)"""
    sh = shape if isinstance(shape, cq.Shape) else cq.Shape.cast(shape)
    V, T = _tess(sh, defl, 0.1)
    return fm.mesh_volume(V[T])


def _is_valid(shape):
    return bool(BRepCheck_Analyzer(shape).IsValid())


def _count(shape, kind):
    ex = TopExp_Explorer(shape, kind)
    n = 0
    while ex.More():
        n += 1
        ex.Next()
    return n


def _solids(shape):
    out = []
    ex = TopExp_Explorer(shape, TopAbs_SOLID)
    while ex.More():
        out.append(TopoDS.Solid_s(ex.Current()))
        ex.Next()
    return out


# ----------------------------------------------------------------------------
# Blade
# ----------------------------------------------------------------------------
def _refined_knots(kn, sub, deg=3):
    """Knot vector for the +-t/2 surfaces: the kernel's interior knots doubled (the offset of
    a C2 surface is only C1 there) plus sub-1 simple knots inside every span."""
    u = np.unique(np.round(np.asarray(kn, float), 12))
    ks = [u[0]] * (deg + 1)
    for i in range(len(u) - 1):
        for s in range(1, sub):
            ks.append(u[i] + (u[i + 1] - u[i]) * s / sub)
        if i < len(u) - 2:
            ks += [u[i + 1]] * 2
    ks += [u[-1]] * (deg + 1)
    return np.array(ks)


def offset_surface_fit(blade, sign, tol=OFFSET_FIT_TOL):
    """Bicubic B-spline over the kernel's (x, y) rectangle approximating S + sign*t(y)/2*n.
    Returns (ctrl, ku, kv, info)."""
    O = blade.outline(blade.outline_s(400))
    bb = (O[:, 0].min() - 1, O[:, 0].max() + 1, O[:, 1].min() - 1, O[:, 1].max() + 1)
    info = {}

    def target(xx, yy):
        X, Y = np.meshgrid(xx, yy, indexing="ij")
        S, _, _, n = blade.eval(X.ravel(), Y.ravel())
        return (S + sign * 0.5 * blade.thickness(Y.ravel())[:, None] * n).reshape(len(xx), len(yy), 3)

    xc = np.linspace(blade.xr[0], blade.xr[1], 151); yc = np.linspace(blade.yr[0], blade.yr[1], 167)
    Tc = target(xc, yc)
    m = (xc[:, None] >= bb[0]) & (xc[:, None] <= bb[1]) & (yc[None, :] >= bb[2]) & (yc[None, :] <= bb[3])
    for sub in (2, 3, 4, 6, 8):
        ku = _refined_knots(blade.ku, sub, 3) if blade.deg == 3 else fm.clamped_uniform_knots(8 * sub, 3, *blade.xr)
        kv = _refined_knots(blade.kv, sub, 3) if blade.deg == 3 else fm.clamped_uniform_knots(8 * sub, 3, *blade.yr)
        uu = np.unique(ku); vv = np.unique(kv)
        x = np.unique(np.concatenate([np.linspace(a, c, 7) for a, c in zip(uu[:-1], uu[1:])]))
        y = np.unique(np.concatenate([np.linspace(a, c, 7) for a, c in zip(vv[:-1], vv[1:])]))
        Bu = fm.bspline_basis(ku, 3, x); Bv = fm.bspline_basis(kv, 3, y)
        P = np.einsum("ia,ajk,bj->ibk", np.linalg.pinv(Bu), target(x, y), np.linalg.pinv(Bv))
        fit = np.einsum("ai,ijk,bj->abk", fm.bspline_basis(ku, 3, xc), P, fm.bspline_basis(kv, 3, yc))
        err = np.linalg.norm(fit - Tc, axis=2)
        info = {"n_ctrl": [len(ku) - 4, len(kv) - 4], "knot_subdivision": sub,
                "max_err_mm_in_outline_bbox": float(err[m].max()), "max_err_mm_whole_patch": float(err.max())}
        if info["max_err_mm_in_outline_bbox"] < tol:
            break
    return P, ku, kv, info


def _face_on_surface(surf, c2d):
    edge = BRepBuilderAPI_MakeEdge(c2d, surf).Edge()
    BRepLib.BuildCurves3d_s(edge)
    wire = BRepBuilderAPI_MakeWire(edge).Wire()
    mf = BRepBuilderAPI_MakeFace(surf, wire, True)
    if not mf.IsDone():
        raise RuntimeError("MakeFace failed")
    return mf.Face(), edge


def _finish_solid(shape, vol_ref, what):
    """shape -> validated, positively oriented cq.Solid (raises on failure)."""
    sols = _solids(shape)
    if len(sols) != 1:
        raise RuntimeError(f"{what}: {len(sols)} solids")
    s = sols[0]
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(s, g)
    if g.Mass() < 0:                                   # inside-out shell
        s = TopoDS.Solid_s(s.Reversed())
    v = _volume(s)
    if not _is_valid(s):
        raise RuntimeError(f"{what}: BRepCheck invalid")
    if vol_ref and abs(v - vol_ref) > 0.02 * vol_ref:
        raise RuntimeError(f"{what}: volume {v:.2f} differs from mesh volume {vol_ref:.2f}")
    return cq.Solid(s), v


def _blade_shell(blade, info):
    c2d = make_outline_curve2d(blade)
    faces, edges = [], []
    for sign, name in ((+1, "top"), (-1, "bottom")):
        P, ku, kv, fi = offset_surface_fit(blade, sign)
        info[f"offset_fit_{name}"] = fi
        f, e = _face_on_surface(make_bspline_surface(P, ku, kv), c2d)
        faces.append(f if sign > 0 else TopoDS.Face_s(f.Reversed()))
        edges.append(e)
    curves = []
    for e in edges:
        c = BRep_Tool.Curve_s(e, 0.0, 1.0)
        curves.append(c)
    ruled = GeomFill.Surface_s(curves[0], curves[1])
    rim = BRepBuilderAPI_MakeFace(ruled, 1e-7).Face()
    sew = BRepBuilderAPI_Sewing(1e-4)
    for f in faces + [rim]:
        sew.Add(f)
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
    ms = BRepBuilderAPI_MakeSolid(shell)
    return ms.Solid()


def _blade_thicken(blade, info):
    from OCP.BRepOffset import BRepOffset_MakeOffset, BRepOffset_Skin
    from OCP.Geom import Geom_OffsetSurface
    from OCP.GeomAbs import GeomAbs_Intersection
    if blade.t_tip is not None and abs(float(blade.t_tip) - blade.t0) > 1e-9:
        raise RuntimeError("thicken route supports constant thickness only")
    surf = make_bspline_surface(blade.P, blade.ku, blade.kv, blade.deg)
    base = Geom_OffsetSurface(surf, -0.5 * blade.t0)
    face, _ = _face_on_surface(base, make_outline_curve2d(blade))
    mk = BRepOffset_MakeOffset()
    mk.Initialize(face, blade.t0, 1e-6, BRepOffset_Skin, False, False, GeomAbs_Intersection, True)
    mk.MakeOffsetShape()
    if not mk.IsDone():
        raise RuntimeError("BRepOffset_MakeOffset failed")
    return mk.Shape()


def _blade_prism(blade, info):
    surf = make_bspline_surface(blade.P, blade.ku, blade.kv, blade.deg)
    patch = cq.Face(BRepBuilderAPI_MakeFace(surf, 1e-7).Face())
    t = blade.t0
    slab = patch.thicken(0.5 * t).fuse(patch.thicken(-0.5 * t)).clean()
    O = blade.outline(blade.outline_s(240))
    S, Su, Sv, n = blade.eval(O[:, 0], O[:, 1])
    g = fm._blade_grid(blade)
    nm = np.cross(g["Au"] @ blade.Pf, g["Av"] @ blade.Pf).mean(axis=0)
    nm /= np.linalg.norm(nm)
    xd = Su.mean(axis=0); xd -= np.dot(xd, nm) * nm; xd /= np.linalg.norm(xd)
    yd = np.cross(nm, xd)
    c0 = S.mean(axis=0)
    uv = np.column_stack([(S - c0) @ xd, (S - c0) @ yd])
    hmax = float(np.abs((S - c0) @ nm).max()) + 5 * t + 5
    plane = cq.Plane(origin=tuple(c0 - hmax * nm), xDir=tuple(xd), normal=tuple(nm))
    prism = cq.Workplane(plane).spline([tuple(p) for p in uv], periodic=True).close().extrude(2 * hmax)
    info["rim_note"] = "prism fallback: rim follows the mean surface normal, not the local normal"
    return slab.intersect(prism.val()).wrapped


BLADE_METHODS = {"shell": _blade_shell, "thicken": _blade_thicken, "prism": _blade_prism}


def build_blade(params, method="auto"):
    """Blade 0 WITHOUT the global azimuth (pattern -> fan frame of the control net) as a
    validated cq.Solid.  Returns (solid, info); info["method"] names the route that worked
    and info["fallbacks"] lists the failed ones."""
    blade = fm.Blade(params)
    vol_ref = fm.mesh_volume(fm.blade_mesh(_no_azimuth(params), 0, res=(384, 32)))
    info = {"fallbacks": [], "mesh_volume_mm3": vol_ref}
    order = ["shell", "thicken", "prism"] if method == "auto" else [method]
    if blade.rim_round > 0:
        info["rim_round_note"] = "CAD rim is square; rim_round is applied as an edge fillet when possible"
    for m in order:
        t0 = time.time()
        try:
            raw = BLADE_METHODS[m](blade, info)
            solid, vol = _finish_solid(raw, vol_ref, f"blade/{m}")
        except Exception as exc:                      # noqa: BLE001 - any OCC failure -> next route
            info["fallbacks"].append({"method": m, "error": f"{type(exc).__name__}: {exc}"[:300]})
            continue
        info.update({"method": m, "volume_mm3": vol, "seconds": round(time.time() - t0, 3)})
        if blade.rim_round > 0:
            try:
                r = min(blade.rim_round, 0.49 * blade.t0)
                edges = [e for e in solid.Edges() if e.IsClosed() or e.Length() > 20]
                sf = solid.fillet(r, edges)
                if sf.isValid() and len(sf.Solids()) == 1:
                    solid = sf.Solids()[0]; info["rim_fillet"] = r
                    info["volume_mm3"] = _volume(solid.wrapped)
            except Exception as exc:                  # noqa: BLE001
                info["rim_fillet_error"] = str(exc)[:200]
        return solid, info
    raise RuntimeError("all blade construction routes failed: " + json.dumps(info["fallbacks"]))


def _no_azimuth(params):
    p = dict(params)
    p["global"] = dict(params.get("global", {}), azimuth_deg=0.0)
    return p


# ----------------------------------------------------------------------------
# Hub
# ----------------------------------------------------------------------------
def _v(r, z):
    return cq.Vector(float(r), 0.0, float(z))


def _revolve_polygon(edges):
    wire = cq.Wire.assembleEdges(edges)
    return cq.Solid.revolve(wire, [], 360.0, cq.Vector(0, 0, 0), cq.Vector(0, 0, 1))


def _profile_edges(segs):
    edges = []
    for s in segs:
        if s[0] == "line":
            edges.append(cq.Edge.makeLine(_v(*s[1]), _v(*s[2])))
        else:
            edges.append(cq.Edge.makeThreePointArc(_v(*s[1]), _v(*s[2]), _v(*s[3])))
    return edges


def _d_prism(h, z0, z1):
    R = 0.5 * h["bore_d"]
    cyl = cq.Solid.makeCylinder(R, z1 - z0, cq.Vector(0, 0, z0), cq.Vector(0, 0, 1))
    af = h.get("bore_across_flat")
    if af is None or af >= 2 * R - 1e-9:
        return cyl
    f = max(af - R, 0.05 * R)
    box = cq.Solid.makeBox(f + 2 * R, 4 * R, z1 - z0, cq.Vector(-2 * R, -2 * R, z0))
    box = box.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), h.get("bore_flat_angle_deg", 0.0))
    return cyl.intersect(box)


def build_hub(params, underside=True, dimples=True):
    """Hub as a cq solid: revolve of the kernel's exact profile (lines + fillet arcs),
    D-bore, dimples, and (underside) ribs / posts / ring."""
    h = params["hub"]
    prof = fm.hub_profile_segments(params, underside)
    d = prof["dims"]; segs = prof["segments"]
    edges = _profile_edges(segs)
    p_first = segs[0][1]
    p_last = segs[-1][2] if segs[-1][0] == "line" else segs[-1][3]
    if p_last[0] > 1e-9:
        edges.append(cq.Edge.makeLine(_v(*p_last), _v(0, p_last[1])))
    edges.append(cq.Edge.makeLine(_v(0, p_last[1]), _v(0, p_first[1])))
    edges.append(cq.Edge.makeLine(_v(0, p_first[1]), _v(*p_first)))
    hub = _revolve_polygon(edges)
    z_lo = prof["z_end"] - 1.0 if prof["through"] else d["zbt"] - float(h["bore_depth"])
    hub = hub.cut(_d_prism(h, z_lo, d["zbt"] + 1.0))
    if dimples and h.get("dimple_depth", 0) > 0 and h.get("dimple_d", 0) > 0:
        tools = []
        for dm in fm.hub_features(params)["dimples"]:
            tools.append(cq.Solid.makeCylinder(0.5 * dm["d"], dm["depth"] + 0.5,
                                               cq.Vector(dm["x"], dm["y"], dm["z"] - dm["depth"]), cq.Vector(0, 0, 1)))
        if tools:
            hub = hub.cut(*tools)
    if underside:
        adds = []
        for pr in fm.hub_underside_primitives(params):
            if pr["type"] == "box":
                b = cq.Solid.makeBox(pr["r1"] - pr["r0"], 2 * pr["half_t"], pr["z1"] - pr["z0"],
                                     cq.Vector(pr["r0"], -pr["half_t"], pr["z0"]))
                adds.append(b.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), math.degrees(pr["angle"])))
            elif pr["type"] == "cyl":
                adds.append(cq.Solid.makeCylinder(pr["r"], pr["z1"] - pr["z0"], cq.Vector(pr["x"], pr["y"], pr["z0"]),
                                                  cq.Vector(0, 0, 1)))
            elif pr["type"] == "tube":
                o = cq.Solid.makeCylinder(pr["r1"], pr["z1"] - pr["z0"], cq.Vector(0, 0, pr["z0"]), cq.Vector(0, 0, 1))
                i = cq.Solid.makeCylinder(pr["r0"], pr["z1"] - pr["z0"] + 2, cq.Vector(0, 0, pr["z0"] - 1), cq.Vector(0, 0, 1))
                adds.append(o.cut(i))
        if adds:
            hub = hub.fuse(*adds).clean()
    sols = hub.Solids()
    if len(sols) != 1 or not hub.isValid():
        raise RuntimeError(f"hub: {len(sols)} solids, valid={hub.isValid()}")
    return sols[0]


def cavity_cutter(params, underside=True):
    """Solid removed from every blade: the cup interior (inside the inner wall, below the
    ceiling) plus everything inside the outer rim radius below the bottom rim."""
    prof = fm.hub_profile_segments(params, True)
    d = prof["dims"]
    zlow = d["zb"] - 80.0
    below = cq.Solid.makeCylinder(d["rbot"], 80.0, cq.Vector(0, 0, zlow), cq.Vector(0, 0, 1))
    if not underside:
        return below
    V = prof["vertices"]
    k0 = next(i for i, v in enumerate(V) if abs(v[0] - d["rin_bot"]) < 1e-9 and abs(v[1] - d["zb"]) < 1e-9)
    k1 = next(i for i, v in enumerate(V) if abs(v[0] - d["rsl"]) < 1e-9 and abs(v[1] - d["z_in"]) < 1e-9)
    sub = [V[k0]] + list(V[k0 + 1:k1]) + [(0.0, d["z_in"], 0.0)]
    sub = [(d["rin_bot"], d["zb"] - 1.0, 0.0)] + sub
    segs, _, _ = fm._resolve_fillets(sub)
    edges = _profile_edges(segs)
    edges.append(cq.Edge.makeLine(_v(0, d["z_in"]), _v(0, d["zb"] - 1.0)))
    edges.append(cq.Edge.makeLine(_v(0, d["zb"] - 1.0), _v(d["rin_bot"], d["zb"] - 1.0)))
    cav = _revolve_polygon(edges)
    return cav.fuse(below).clean()


# ----------------------------------------------------------------------------
# Whole fan
# ----------------------------------------------------------------------------
def _fuse(base, tools, tol=None):
    """General fuse base + tools with oriented-bounding-box pair filtering (neighbouring
    blades do not touch; OBBs spare the expensive face/face checks between them)."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
    from OCP.TopTools import TopTools_ListOfShape
    args = TopTools_ListOfShape(); args.Append(base.wrapped)
    tl = TopTools_ListOfShape()
    for t in tools:
        tl.Append(t.wrapped)
    op = BRepAlgoAPI_Fuse()
    op.SetArguments(args); op.SetTools(tl)
    op.SetUseOBB(True); op.SetRunParallel(False)
    if tol:
        op.SetFuzzyValue(float(tol))
    op.Build()
    if not op.IsDone():
        raise RuntimeError("BRepAlgoAPI_Fuse failed")
    return cq.Shape.cast(op.Shape())


def _cut_valid(base, tool):
    """base - tool as solids sorted by volume, largest first.  The plain boolean can leave a face fragment
    inside the tool (the result is then an invalid solid), so the cut is retried with a growing fuzzy
    tolerance until the largest piece is valid.  Returns (solids, fuzzy tolerance used)."""
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.TopTools import TopTools_ListOfShape
    for tol in (None, 1e-5, 1e-4, 1e-3):
        args = TopTools_ListOfShape(); args.Append(base.wrapped)
        tl = TopTools_ListOfShape(); tl.Append(tool.wrapped)
        op = BRepAlgoAPI_Cut()
        op.SetArguments(args); op.SetTools(tl)
        if tol:
            op.SetFuzzyValue(float(tol))
        op.Build()
        if not op.IsDone():
            continue
        ts = sorted(cq.Shape.cast(op.Shape()).Solids(), key=lambda s: -_volume(s.wrapped))
        if ts and ts[0].isValid():
            return ts, tol
    raise RuntimeError("blade trim: no valid result for any fuzzy tolerance")


def build_cad_info(params, underside=True, dimples=True, missing=(), method="auto", hub=None, cutter=None):
    """Returns (solid, info).  The solid is ONE valid cq.Solid: hub + blades fused, blade
    roots protruding into the cup interior removed."""
    t0 = time.time()
    info = {}
    blade0, binfo = build_blade(params, method)
    info["blade"] = binfo
    if hub is None:                 # a prebuilt hub / cutter may be passed when only the blade changes
        hub = build_hub(params, underside, dimples)
    if cutter is None:
        cutter = cavity_cutter(params, underside)
    ts, info["blade_trim_fuzzy_tol"] = _cut_valid(blade0, cutter)
    if len(ts) != 1:                # the largest piece is kept (a sliver may be split off by the cut)
        info["blade_trim_pieces_dropped"] = len(ts) - 1
    trimmed = ts[0]
    info["blade_trimmed_volume_mm3"] = _volume(trimmed.wrapped)
    blade = fm.Blade(params)
    blades = []
    for k in range(blade.n_blades):
        if k in missing:
            continue
        ang = math.degrees(blade.azimuth + k * 2 * math.pi / blade.n_blades)
        blades.append(trimmed.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), ang))
    fan = None
    attempts = []
    for tol in (None, 1e-5, 1e-4, 1e-3):
        try:
            raw = _fuse(hub, blades, tol)
            sols = raw.Solids()
            ok = len(sols) == 1 and sols[0].isValid()
            att = {"fuzzy_tol": tol, "solids": len(sols), "valid": bool(ok)}
            if ok:
                fan = sols[0]
                try:                                    # merge co-surface faces when that stays valid
                    cl = fan.clean()
                    cs = cl.Solids()
                    if len(cs) == 1 and cs[0].isValid():
                        fan = cs[0]; att["cleaned"] = True
                    else:
                        att["cleaned"] = False
                except Exception:                       # noqa: BLE001
                    att["cleaned"] = False
            attempts.append(att)
            if ok:
                break
        except Exception as exc:                       # noqa: BLE001
            attempts.append({"fuzzy_tol": tol, "error": str(exc)[:200]})
    info["fuse_attempts"] = attempts
    if fan is None:
        raise RuntimeError("fuse failed: " + json.dumps(attempts))
    info.update({"volume_mm3": _volume(fan.wrapped), "valid": bool(fan.isValid()), "n_solids": 1,
                 "n_faces": len(fan.Faces()), "seconds": round(time.time() - t0, 2),
                 "hub_volume_mm3": _volume(hub.wrapped)})
    info["parts"] = {"hub": hub, "blade0_untrimmed": blade0, "blade0_trimmed": trimmed}
    return fan, info


def build_cad(params, underside=True):
    """One CadQuery solid of the whole fan (see build_cad_info for the report)."""
    return build_cad_info(params, underside)[0]


def _tess(shape, defl=STL_DEFLECTION, ang=0.2):
    """Triangulation with an ABSOLUTE linear deflection (mm); returns (V, T), outward
    oriented.  (cq's Shape.tessellate uses a relative deflection.)"""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.TopAbs import TopAbs_REVERSED
    from OCP.TopLoc import TopLoc_Location
    w = shape.wrapped
    BRepTools.Clean_s(w)
    BRepMesh_IncrementalMesh(w, float(defl), False, float(ang), False)
    verts, tris, off = [], [], 0
    for f in shape.Faces():
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f.wrapped, loc)
        if tri is None:
            continue
        trsf = loc.Transformation()
        n = tri.NbNodes()
        pts = np.empty((n, 3))
        for i in range(1, n + 1):
            q = tri.Node(i).Transformed(trsf)
            pts[i - 1] = (q.X(), q.Y(), q.Z())
        tt = np.empty((tri.NbTriangles(), 3), int)
        for i in range(1, tri.NbTriangles() + 1):
            tt[i - 1] = tri.Triangle(i).Get()
        tt -= 1
        if f.wrapped.Orientation() == TopAbs_REVERSED:
            tt = tt[:, ::-1]
        verts.append(pts); tris.append(tt + off); off += n
    return np.vstack(verts), np.vstack(tris)


def export(params, out_dir, underside=True):
    """fan.step, fan.stl (deflection <= 0.02 mm), hub.step, blade.step (one untrimmed blade
    at index 0), blade_trimmed.step and cad_report.json."""
    os.makedirs(out_dir, exist_ok=True)
    fan, info = build_cad_info(params, underside)
    parts = info.pop("parts")
    blade = fm.Blade(params)
    rot0 = math.degrees(blade.azimuth)

    def rot(s):
        return s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), rot0) if rot0 else s

    def step(shape, name):
        tmp = os.path.join(out_dir, f".tmp{os.getpid()}_{name}")
        cq.exporters.export(cq.Workplane(obj=shape), tmp, exportType="STEP")
        os.replace(tmp, os.path.join(out_dir, name))

    step(fan, "fan.step")
    step(parts["hub"], "hub.step")
    step(rot(parts["blade0_untrimmed"]), "blade.step")
    step(rot(parts["blade0_trimmed"]), "blade_trimmed.step")
    V, T = _tess(fan)
    fm.write_stl(os.path.join(out_dir, "fan.stl"), V[T])
    info["stl"] = {"triangles": int(len(T)), "deflection_mm": STL_DEFLECTION, "angular_rad": 0.2}
    try:
        import trimesh
        m = trimesh.load(os.path.join(out_dir, "fan.stl"))
        info["stl"].update({"watertight": bool(m.is_watertight), "volume_mm3": float(m.volume),
                            "bodies": int(m.body_count)})
    except Exception as exc:                           # noqa: BLE001
        info["stl"]["check_error"] = str(exc)
    fm.save_json(os.path.join(out_dir, "cad_report.json"), info)
    return info


# ----------------------------------------------------------------------------
# Verification CAD <-> fast mesh
# ----------------------------------------------------------------------------
def _subdivide(tris, max_edge):
    t = np.asarray(tris, float)
    for _ in range(40):
        e = np.stack([np.linalg.norm(t[:, 1] - t[:, 0], axis=1), np.linalg.norm(t[:, 2] - t[:, 1], axis=1),
                      np.linalg.norm(t[:, 0] - t[:, 2], axis=1)], axis=1)
        k = np.argmax(e, axis=1)
        big = e.max(axis=1) > max_edge
        if not big.any():
            break
        tb = t[big]; kb = k[big]
        idx = np.arange(len(tb))
        a = tb[idx, kb]; b = tb[idx, (kb + 1) % 3]; c = tb[idx, (kb + 2) % 3]
        m = 0.5 * (a + b)
        t = np.concatenate([t[~big], np.stack([a, m, c], axis=1), np.stack([m, b, c], axis=1)])
    return t


def _seg_d2(p, a, b):
    ab = b - a
    tt = np.clip(np.einsum("ij,ij->i", p - a, ab) / np.maximum(np.einsum("ij,ij->i", ab, ab), 1e-300), 0, 1)
    q = a + tt[:, None] * ab
    return np.einsum("ij,ij->i", p - q, p - q)


def _pt_tri_dist(p, a, b, c):
    n = np.cross(b - a, c - a)
    nn = np.einsum("ij,ij->i", n, n)
    ok = nn > 1e-24
    nsafe = np.where(ok, nn, 1.0)
    w = p - a
    g = np.einsum("ij,ij->i", np.cross(b - a, w), n) / nsafe
    be = np.einsum("ij,ij->i", np.cross(w, c - a), n) / nsafe
    al = 1 - g - be
    inside = ok & (al >= 0) & (be >= 0) & (g >= 0)
    dpl = np.einsum("ij,ij->i", w, n) ** 2 / nsafe
    de = np.minimum(np.minimum(_seg_d2(p, a, b), _seg_d2(p, b, c)), _seg_d2(p, c, a))
    return np.sqrt(np.where(inside, dpl, de))


class MeshDistance:
    """Point -> triangle-mesh distance (exact point-triangle distance on k candidates found
    through a KD-tree of the centroids of the subdivided mesh)."""

    def __init__(self, tris, max_edge=1.5, labels=None):
        from scipy.spatial import cKDTree
        t = np.asarray(tris, float)
        if labels is not None:
            # keep labels through subdivision by subdividing per label
            parts, labs = [], []
            for lb in np.unique(labels):
                s = _subdivide(t[labels == lb], max_edge)
                parts.append(s); labs.append(np.full(len(s), lb))
            self.t = np.concatenate(parts); self.labels = np.concatenate(labs)
        else:
            self.t = _subdivide(t, max_edge); self.labels = None
        self.cen = self.t.mean(axis=1)
        self.cmax = float(np.linalg.norm(self.t - self.cen[:, None, :], axis=2).max())
        self.tree = cKDTree(self.cen)

    def query(self, P, dmax=0.4, chunk=20000):
        """Exact distances for every point whose true distance is <= dmax: ALL triangles
        whose centroid lies within cmax + dmax are tested (cmax = largest centroid-to-corner
        distance), so the nearest triangle cannot be missed.  Farther points get the
        distance to the triangle with the nearest centroid (an upper bound, > dmax)."""
        P = np.asarray(P, float)
        best = np.full(len(P), np.inf)
        r = self.cmax + dmax
        for s in range(0, len(P), chunk):
            Q = P[s:s + chunk]
            lists = self.tree.query_ball_point(Q, r)
            cnt = np.fromiter((len(x) for x in lists), int, len(Q))
            if cnt.sum():
                pi = np.repeat(np.arange(len(Q)), cnt)
                ti = np.concatenate([np.asarray(x, int) for x in lists if len(x)])
                tr = self.t[ti]
                dd = _pt_tri_dist(Q[pi], tr[:, 0], tr[:, 1], tr[:, 2])
                bq = np.full(len(Q), np.inf)
                np.minimum.at(bq, pi, dd)
                best[s:s + chunk] = bq
        miss = ~np.isfinite(best)
        if miss.any():
            _, i = self.tree.query(P[miss])
            tr = self.t[i]
            best[miss] = _pt_tri_dist(P[miss], tr[:, 0], tr[:, 1], tr[:, 2])
        return best, None


def _stats(d):
    d = np.asarray(d, float)
    if d.size == 0:
        return {"n": 0, "max": None, "p99": None, "rms": None}
    return {"n": int(d.size), "max": float(d.max()), "p99": float(np.percentile(d, 99)),
            "rms": float(np.sqrt(np.mean(d * d)))}


def _samples(V, T):
    """Tessellation vertices + triangle centroids."""
    return np.vstack([V, V[T].mean(axis=1)])


def verify_cad_vs_mesh(params, res=None, underside=True, whole_fan=True, fine_res=(384, 48)):
    """Two-sided sampled distance (mm) between the CAD tessellation and the fast mesh.

    blade (untrimmed, blade 0): 'faces' = samples farther than 0.6 mm from the rim polyline,
    'rim' = the others (the fast mesh rim is the inscribed polygon of the outline, so its
    deviation is the chordal sag of the outline sampling).  The same at fine_res shows the
    convergence.  'exact_vertices': mesh vertices against the exact CAD solid (OCC extrema).
    whole fan: CAD -> mesh for all CAD samples (dimples and root-trim faces listed apart);
    mesh -> CAD for mesh samples that are not hidden inside the fused solid."""
    from scipy.spatial import cKDTree
    out = {}
    p0 = _no_azimuth(params)
    blade0, binfo = build_blade(p0)
    out["blade_method"] = binfo["method"]; out["blade_fallbacks"] = binfo["fallbacks"]
    Vc, Tc = _tess(blade0, 0.004, 0.05)
    Pc = _samples(Vc, Tc)
    cad_md = MeshDistance(Vc[Tc], max_edge=1.0)
    for tag, rs in (("default_res", res), ("fine_res", fine_res)):
        Vm, F = fm.blade_mesh(p0, 0, rs, return_vertices=True)
        tm = Vm[F]
        rimc = fm.blade_rim_curves(p0, 2000)
        rim_tree = cKDTree(np.vstack([rimc["top"], rimc["bot"], rimc["mid"]]))
        md = MeshDistance(tm, max_edge=1.0)
        d_cm, _ = md.query(Pc)
        near_rim_c = rim_tree.query(Pc)[0] < 0.6
        Pm = np.vstack([Vm, tm.mean(axis=1)])
        d_mc, _ = cad_md.query(Pm)
        near_rim_m = rim_tree.query(Pm)[0] < 0.6
        out[f"blade_{tag}"] = {
            "res": list(rs) if rs else list(fm.DEFAULT_RES), "mesh_triangles": int(len(tm)),
            "cad_to_mesh_faces": _stats(d_cm[~near_rim_c]), "cad_to_mesh_rim": _stats(d_cm[near_rim_c]),
            "mesh_to_cad_faces": _stats(d_mc[~near_rim_m]), "mesh_to_cad_rim": _stats(d_mc[near_rim_m])}
    # exact check of a subset of mesh vertices against the B-rep
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    Vm, F = fm.blade_mesh(p0, 0, res, return_vertices=True)
    rng = np.random.default_rng(0)
    sel = rng.choice(len(Vm), size=min(150, len(Vm)), replace=False)
    shell = blade0.Shells()[0].wrapped
    dd = []
    for i in sel:
        vx = BRepBuilderAPI_MakeVertex(gp_Pnt(*map(float, Vm[i]))).Vertex()
        ex = BRepExtrema_DistShapeShape(vx, shell)
        dd.append(ex.Value())
    out["blade_exact_vertices"] = _stats(dd)
    if not whole_fan:
        return out
    fan, info = build_cad_info(params, underside)
    Vf, Tf = _tess(fan, 0.01, 0.1)
    Pf = _samples(Vf, Tf)
    mesh = fm.fan_mesh(params, res=res, underside=underside)
    md = MeshDistance(mesh["tris"], max_edge=1.5)
    d, _ = md.query(Pf)
    h = params["hub"]
    feat = fm.hub_features(params)
    dim = np.zeros(len(Pf), bool)
    for dm in feat["dimples"]:
        dim |= (np.hypot(Pf[:, 0] - dm["x"], Pf[:, 1] - dm["y"]) < 0.5 * dm["d"] + 0.05) & \
               (np.abs(Pf[:, 2] - dm["z"]) < dm["depth"] + 0.05)
    rr = np.hypot(Pf[:, 0], Pf[:, 1])
    dims = fm.hub_profile_segments(params, True)["dims"]
    trim = (Pf[:, 2] < dims["zb"] - 1e-6) & (rr < dims["rbot"] + 0.05)
    # rim zone of any blade
    rims = []
    for k in range(int(params["global"]["n_blades"])):
        rc = fm.blade_rim_curves(params, 1500, k)
        rims += [rc["top"], rc["bot"], rc["mid"]]
    rim_tree = cKDTree(np.vstack(rims))
    near_rim = rim_tree.query(Pf)[0] < 0.6
    rest = ~(dim | trim | near_rim)
    iw = np.nonzero(rest)[0][np.argsort(-d[rest])[:5]]
    out["fan_cad_to_mesh"] = {"faces": _stats(d[rest]), "blade_rims": _stats(d[near_rim & ~trim & ~dim]),
                              "worst_face_samples": [{"point": Pf[i].tolist(), "dist": float(d[i])} for i in iw],
                              "dimples_not_meshed": _stats(d[dim]), "root_trim_faces_below_rim": _stats(d[trim])}
    # mesh -> CAD: every mesh sample must be on the CAD surface unless it is hidden inside
    # the fused solid (blade root in the wall, rib inside the plate, ...) or trimmed away
    cad_md = MeshDistance(Vf[Tf], max_edge=1.5)
    blade = fm.Blade(params)
    comps = [("blade", k, t) for k, t in mesh["blades"].items()]
    hub_parts = fm.hub_mesh_parts(params, underside=underside)
    comps += [("hub", i, t) for i, (_, t) in enumerate(hub_parts)]
    prims = [pr for pr, _ in hub_parts]
    bb = fm.blade_basis(params, (192, 24))
    mid0 = bb["A"] @ blade.Pf
    mid_tris = np.concatenate([(mid0 @ blade.rot(k).T)[bb["faces_top"]] for k in mesh["blades"]])
    mid_md = MeshDistance(mid_tris, max_edge=1.5)
    d_all, rimflag, hubflag = [], [], []
    n_env = n_hidden = n_dimple = 0
    worst = []
    for kind, idx, t in comps:
        Pm = _subdivide(t, 3.0).mean(axis=1)
        dm_, _ = cad_md.query(Pm)
        far = dm_ > 0.05
        hid = np.zeros(len(Pm), bool)
        if far.any():
            Q = Pm[far]
            if kind == "blade":
                rq = np.hypot(Q[:, 0], Q[:, 1])
                h_ = (rq < fm.hub_outer_radius(params, Q[:, 2]) + 0.02) & (Q[:, 2] < 1e-6)
                n_env += int(h_.sum())
            else:
                h_ = np.zeros(len(Q), bool)
                for j, pr in enumerate(prims):
                    if j == idx:
                        continue
                    h_ |= fm.points_in_hub_body(params, Q, underside) if pr is None else fm.points_in_primitive(Q, pr, 0.01)
                if prims[idx] is None:                 # hub body under a blade root
                    dmid, _ = mid_md.query(Q)
                    rq = np.hypot(Q[:, 0], Q[:, 1])
                    h_ |= (dmid < 0.5 * blade.t0 + 0.02) & (rq > dims["rin_bot"] - 2.0)
                n_hidden += int(h_.sum())
            hid[np.nonzero(far)[0][h_]] = True
        if kind == "hub" and prims[idx] is None:     # recess floor above the (unmeshed) dimples
            for dmp in feat["dimples"]:
                over = (np.hypot(Pm[:, 0] - dmp["x"], Pm[:, 1] - dmp["y"]) < 0.5 * dmp["d"] + 0.35) & \
                       (np.abs(Pm[:, 2] - dmp["z"]) < 0.05)
                n_dimple += int(over.sum()); hid |= over
        keep = ~hid
        d_all.append(dm_[keep]); rimflag.append(rim_tree.query(Pm[keep])[0] < 0.6)
        hubflag.append(np.full(int(keep.sum()), kind == "hub"))
        bad = keep & far
        for q, dq in zip(Pm[bad][:5], dm_[bad][:5]):
            worst.append({"part": f"{kind}{idx}", "point": q.tolist(), "dist": float(dq)})
    d_all = np.concatenate(d_all); rimflag = np.concatenate(rimflag); hubflag = np.concatenate(hubflag)
    out["fan_mesh_to_cad"] = {
        "n_exposed_samples": int(len(d_all)),
        "blade_samples_inside_hub_envelope_excluded": n_env,
        "hub_samples_hidden_inside_other_parts_excluded": n_hidden,
        "hub_samples_over_unmeshed_dimples_excluded": n_dimple,
        "n_exposed_over_0.05": int((d_all > 0.05).sum()),
        "exposed_faces": _stats(d_all[~rimflag]), "exposed_blade_rims": _stats(d_all[rimflag]),
        "exposed_hub_only": _stats(d_all[hubflag]), "examples_over_0.05": worst[:12]}
    out["fan_cad"] = {k: v for k, v in info.items() if k != "parts"}
    return out


def _main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="Export the fan as STEP / STL from a parameter JSON")
    ap.add_argument("--params")
    ap.add_argument("--out", required=True)
    ap.add_argument("--no-underside", action="store_true")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args(argv)
    p = fm.load_params(a.params) if a.params else fm.default_params()
    info = export(p, a.out, underside=not a.no_underside)
    print(json.dumps(fm._jsonable(info), indent=1))
    if a.verify:
        rep = verify_cad_vs_mesh(p)
        fm.save_json(os.path.join(a.out, "cad_vs_mesh.json"), rep)
        print(json.dumps(fm._jsonable(rep), indent=1))


if __name__ == "__main__":
    _main(sys.argv[1:])
