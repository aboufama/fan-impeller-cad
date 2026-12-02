#!/usr/bin/env python3
"""Build the final CAD of the fan impeller from the fitted parameters (fit/A/params.json).

    python3 deliverables/build_cad.py            # writes deliverables/fan.step, fan.stl, fan_params.json, cad_report.json

Geometry: model/fanmodel.py + model/cad.py (hub = revolve + D-bore + dimples + underside, blade = thickened
B-spline surface, six copies fused).  This script adds the small edge details seen in the photos:
rounded blade rims (built by construction, round_rim.py), the blends on the boss, the radius on the bottom
rim, the lead-in chamfer of the shaft bore and a root blend where each blade meets the hub wall.  Every
detail is attempted separately and kept only when the solid stays valid; cad_report.json says which ones
were applied.
"""
import json, math, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "model"))
sys.path.insert(0, os.path.join(ROOT, "deliverables"))
import cadquery as cq
import fanmodel as fm
import cad
import round_rim

OUT = os.path.join(ROOT, "deliverables")
EDGE = {            # mm; read off the photos (0.26-0.3 mm per pixel), so good to about +-0.3 mm
    "blade_rim_round": 0.6,     # moulded blade edges are fully rounded, not square
    "boss_top_fillet": 0.6,     # soft top edge of the central boss
    "boss_base_fillet": 0.8,    # concave blend where the boss cone meets the recess floor
    "root_blend": 0.5,          # blade / hub-wall junction: concave blend, 0.5 high at the wall, 1.0 wide
    "bore_chamfer": 0.4,        # lead-in ring around the D-bore mouth
    "bottom_rim_round": 0.4,    # outer edge of the cup's bottom rim
    # The outline was fitted with a square-edged blade.  Rounding the rim pulls the silhouette in by
    # r (sin a + cos a - 1) at view inclination a, so the outline is grown by this much to keep the fitted
    # silhouettes (value chosen by re-scoring photos 01/02/05: 0.12 / 0.22 / 0.32 were tried).
    "outline_compensation": 0.22,
}


def edge_pts(e, n=7):
    return np.array([e.positionAt(t).toTuple() for t in np.linspace(0.0, 1.0, n)])


def try_op(solid, name, fn, report):
    try:
        res = fn(solid)
        sols = res.Solids()
        if len(sols) == 1 and sols[0].isValid():
            report[name] = "applied"
            return sols[0]
        report[name] = "skipped: result not a single valid solid"
    except Exception as exc:                                   # noqa: BLE001
        report[name] = "skipped: " + str(exc)[:120]
    return solid


def main():
    p = fm.load_params(os.path.join(ROOT, "fit", "A", "params.json"))
    p["hub"]["boss_top_fillet"] = EDGE["boss_top_fillet"]
    p["hub"]["boss_base_fillet"] = EDGE["boss_base_fillet"]
    p["blade"]["rim_round"] = 0.0                       # the kernel's edge fillet fails on the rim; see round_rim.py
    round_rim.RIM_R = EDGE["blade_rim_round"]
    round_rim.OUTLINE_GROW = EDGE["outline_compensation"]
    cad.BLADE_METHODS["shell"] = round_rim.blade_shell_round
    finish = cad._finish_solid                          # the kernel compares with the square-edged mesh volume;
    cad._finish_solid = lambda shape, vol_ref, what: finish(shape, None, what)   # rounds / blend change it by design
    rep = {"edge_details_mm": EDGE}
    h = p["hub"]
    zb, zt = h["z_bottom"], h["boss_height"]

    def wall_r(z):
        return float(fm.hub_outer_radius(p, z))

    def wall_r_vec(z):
        return fm.hub_outer_radius(p, z)

    # 1. bottom rim, outer edge: rounded on the hub before the blades are fused on
    def rim(s):
        sel = []
        rb = wall_r(zb)
        for e in s.Edges():
            P = edge_pts(e)
            if np.all(np.abs(P[:, 2] - zb) < 1e-3) and np.all(np.abs(np.hypot(P[:, 0], P[:, 1]) - rb) < 0.02):
                sel.append(e)
        rep["bottom_rim_edges"] = len(sel)
        return s.fillet(EDGE["bottom_rim_round"], sel)

    hub = try_op(cad.build_hub(p, True, True), "bottom_rim_round", rim, rep)
    round_rim.ROOT_A, round_rim.ROOT_W, round_rim.WALL = EDGE["root_blend"], 2 * EDGE["root_blend"], (wall_r_vec, zb)
    fan, info = cad.build_cad_info(p, underside=True, method="shell", hub=hub)
    rep["blade_method"] = info["blade"].get("method")
    rep["blade_rim_round"] = ("applied by construction, R%.2f" % info["blade"]["rim_round_by_construction"]
                              if "rim_round_by_construction" in info["blade"] else "not applied")
    rb_ = info["blade"].get("root_blend_by_construction")
    rep["root_blend"] = ("applied by construction, %.2f high x %.2f wide" % tuple(rb_)) if rb_ else "not applied"
    rep["offset_fit"] = {k: info["blade"][k] for k in ("offset_fit_top", "offset_fit_bottom") if k in info["blade"]}
    rep["blade_fallbacks"] = info["blade"].get("fallbacks")
    rep["blade_volume_mm3"] = info["blade"].get("volume_mm3")
    rep["blade_volume_square_edged_mesh_mm3"] = info["blade"].get("mesh_volume_mm3")
    rep["fuse_attempts"] = info.get("fuse_attempts")
    rep["blade_trim_fuzzy_tol"] = info.get("blade_trim_fuzzy_tol")
    # the CAD parts as a model directory for harness/score.py (so the photo overlays score the delivered CAD)
    mdir = os.path.join(OUT, "cad_model")
    p["blade"]["rim_round"] = EDGE["blade_rim_round"]
    fm.export_model_dir(p, mdir)
    V, T = cad._tess(info["parts"]["hub"])
    fm.write_stl(os.path.join(mdir, "hub.stl"), V[T])
    az = math.degrees(fm.Blade(p).azimuth)
    V, T = cad._tess(info["parts"]["blade0_trimmed"].rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), az))
    fm.write_stl(os.path.join(mdir, "blade.stl"), V[T])

    # 2. bore lead-in chamfer
    def bore(s):
        sel = []
        for e in s.Edges():
            P = edge_pts(e)
            if np.all(np.abs(P[:, 2] - zt) < 1e-3) and np.all(np.hypot(P[:, 0], P[:, 1]) < 0.5 * h["bore_d"] + 0.02):
                sel.append(e)
        rep["bore_chamfer_edges"] = len(sel)
        return s.chamfer(EDGE["bore_chamfer"], None, sel)

    fan = try_op(fan, "bore_chamfer", bore, rep)

    cq.exporters.export(cq.Workplane("XY").add(fan), os.path.join(OUT, "fan.step"))
    V, T = cad._tess(fan)
    fm.write_stl(os.path.join(OUT, "fan.stl"), V[T])
    import trimesh
    m = trimesh.Trimesh(V, T, process=True)
    rep.update({"valid": bool(fan.isValid()), "n_faces": len(fan.Faces()), "volume_mm3": float(abs(m.volume)),
                "stl_triangles": int(len(T)), "stl_watertight": bool(m.is_watertight),
                "bbox_mm": np.round(m.bounds, 2).tolist()})
    p["blade"]["rim_round"] = EDGE["blade_rim_round"]
    fm.save_params(p, os.path.join(OUT, "fan_params.json"))
    with open(os.path.join(OUT, "cad_report.json"), "w") as fh:
        json.dump(rep, fh, indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
