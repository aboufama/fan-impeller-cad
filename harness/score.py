#!/usr/bin/env python3
"""Overlay scoring of a candidate fan model against the photos and the video views.

CLI
  python3 score.py --model DIR [--photos 01,02,05|none] [--video core|all|none|v0094,v0137]
                   [--out DIR/score] [--cams cams.json] [--no-refit] [--fast] [--no-polish] [--no-checks] [--verbose]

In-process
  from score import score_model, view_residuals, residual_vector
  res = score_model(parts_or_dir, cams=None, refit=True, views=("01", "02", "05"))
"""
import argparse
import json
import math
import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fanview as fv  # noqa: E402
import checks  # noqa: E402

MAGENTA, CYAN = (255, 0, 255), (255, 255, 0)  # BGR
PNGQ = [cv2.IMWRITE_PNG_COMPRESSION, 7]
_SCENES = {}


def get_scene(sid):
    """Scene cache; reloaded automatically when the files in work/ change on disk."""
    sid = str(sid)
    d = os.path.join(fv.WORK, "scene" + sid) if sid in fv.PHOTO_IDS else os.path.join(fv.WORK, "video", sid)
    names = ("scene.json", "mask_fan.png", "mask_ignore.png", "contour_fan.json", "hub.json", "hub_edges.npz")
    key = tuple(os.path.getmtime(os.path.join(d, n)) if os.path.exists(os.path.join(d, n)) else 0 for n in names)
    if sid not in _SCENES or _SCENES[sid][0] != key:
        _SCENES[sid] = (key, fv.load_scene(sid))
    return _SCENES[sid][1]


def resolve_views(photos="01,02,05", video="core"):
    out = []
    if photos and photos != "none":
        out += [p.strip() for p in photos.split(",") if p.strip()]
    if video and video != "none":
        if video in ("core", "all"):
            out += fv.list_views("core" if video == "core" else "video")
        else:
            out += [v.strip() for v in video.split(",") if v.strip()]
    return out


def _cam_entries(cams):
    if not cams:
        return {}
    if isinstance(cams, str):
        with open(cams) as fh:
            cams = json.load(fh)
    return cams.get("views", cams)


def _record(sc, res):
    m = res["metrics"]
    rec = {"kind": sc.kind, "image_size": [sc.W, sc.H], "camera": res["camera"].to_dict(),
           "iou": m["iou"], "mm_per_px": m["mm_per_px"],
           "boundary_px": m["boundary_px"], "boundary_mm": m["boundary_mm"],
           "model_to_image_px": m["model_to_image_px"], "image_to_model_px": m["image_to_model_px"],
           "signed_mean_px": m["signed_mean_px"],
           "model_only_area_px": m["model_only_area_px"], "image_only_area_px": m["image_only_area_px"],
           "feature_circles": res.get("features", {}),
           "missing_model": res.get("missing_model", []), "missing_screen": res.get("missing_screen", []),
           "missing_expected_screen": res.get("missing_expected_screen", []),
           "view": res.get("view"), "f_over_long_side": res.get("f_over_long_side"),
           "ignored_boundary_fraction": sc.target.ignored_boundary_fraction}
    if res.get("missing_expected_screen"):
        rec["missing_matches_scene"] = res["missing_screen"] == sorted(res["missing_expected_screen"])
    for k in ("seconds", "polish"):
        if res.get(k) is not None:
            rec[k] = res[k]
    if res.get("starts"):
        rec["starts"] = [{k: v for k, v in s.items() if k != "cam1"} | ({"f1": s["cam1"]["f"]} if "cam1" in s else {})
                         for s in res["starts"]]
    return rec


def _aggregate(views, kind):
    vs = {k: v for k, v in views.items() if v["kind"] == kind}
    if not vs:
        return None
    g = lambda f: [f(v) for v in vs.values()]
    worst = max(vs, key=lambda k: vs[k]["boundary_px"]["mean"] or 0)
    return {"n_views": len(vs), "mean_iou": float(np.mean(g(lambda v: v["iou"]))), "min_iou": float(np.min(g(lambda v: v["iou"]))),
            "mean_boundary_mean_px": float(np.mean(g(lambda v: v["boundary_px"]["mean"]))),
            "mean_boundary_median_px": float(np.mean(g(lambda v: v["boundary_px"]["median"]))),
            "mean_boundary_p95_px": float(np.mean(g(lambda v: v["boundary_px"]["p95"]))),
            "max_boundary_max_px": float(np.max(g(lambda v: v["boundary_px"]["max"]))),
            "mean_boundary_mean_mm": float(np.mean(g(lambda v: v["boundary_mm"]["mean"]))),
            "mean_boundary_p95_mm": float(np.mean(g(lambda v: v["boundary_mm"]["p95"]))),
            "worst_view_by_boundary_mean": worst}


def score_model(parts, cams=None, refit=True, views=("01", "02", "05"), fast=True, polish=False, verbose=False,
                keep=False):
    """Score a model in-process (no file I/O).

    parts  parts dict (fanview.load_model / parts_from_arrays) or a model directory
    cams   None, or {view id: {"camera": {...}, "missing_model": [...]}} (the "views" dict of
           cams.json, or the cams.json dict / path itself)
    refit  True: refine each camera (from cams when present, otherwise from the generic
           initialisation); False: cameras in `cams` are used unchanged (views without one are fitted)
    fast   with refit: full-resolution refinement only (3 outer iterations), no polish
    Returns {"views": {id: record}, "aggregate": {"photos": ..., "video": ...}, "cams": {...}}.
    With keep=True each record also carries the raw fit result under "_res" (not JSON-serialisable)."""
    if isinstance(parts, str):
        parts = fv.load_model(parts)
    ent = _cam_entries(cams)
    out = {"views": {}, "aggregate": {}, "cams": {}}
    meshes = {}
    for sid in views:
        sc = get_scene(sid)
        e = ent.get(sid)
        t0 = time.time()
        if e is not None:
            cam = fv.Camera.from_dict(e["camera"])
            mm = tuple(e.get("missing_model", ()))
            if mm not in meshes:
                meshes[mm] = fv.build_fan(parts, 6, mm)
            if refit:
                res = fv.fit_camera(sc, parts, init=cam, missing=mm, fast=fast, polish=polish, mesh=meshes[mm], verbose=verbose)
            else:
                res = fv.evaluate_view(sc, parts, cam, mm, mesh=meshes[mm])
        else:
            res = fv.fit_camera(sc, parts, polish=polish, verbose=verbose)
        res.setdefault("seconds", time.time() - t0)
        rec = _record(sc, res)
        if keep:
            rec["_res"] = res
        out["views"][sid] = rec
        out["cams"][sid] = {"camera": rec["camera"], "missing_model": rec["missing_model"], "kind": sc.kind,
                            "image_size": [sc.W, sc.H]}
        if verbose:
            print(f"  {sid}: IoU {rec['iou']:.4f}  boundary mean {rec['boundary_px']['mean']:.2f} px "
                  f"({rec['boundary_mm']['mean']:.2f} mm)  p95 {rec['boundary_px']['p95']:.2f} px  f/L {rec['f_over_long_side']:.3f}  "
                  f"{rec.get('seconds', 0):.1f}s", flush=True)
    out["aggregate"]["photos"] = _aggregate(out["views"], "photo")
    out["aggregate"]["video"] = _aggregate(out["views"], "video")
    return out


def view_residuals(parts, sid, cam_entry, units="px", clip_px=40.0):
    """Signed per-boundary-point residuals of one view (see fanview.view_residuals).  `cam_entry` is
    a Camera, a camera dict or a cams.json entry {"camera": ..., "missing_model": [...]}."""
    if isinstance(parts, str):
        parts = fv.load_model(parts)
    mm = ()
    if isinstance(cam_entry, dict) and "camera" in cam_entry:
        mm = tuple(cam_entry.get("missing_model", ()))
        cam_entry = cam_entry["camera"]
    cam = cam_entry if isinstance(cam_entry, fv.Camera) else fv.Camera.from_dict(cam_entry)
    return fv.view_residuals(get_scene(sid), parts, cam, mm, clip_px=clip_px, units=units)


def residual_vector(parts, cams, views=None, units="mm", clip_px=40.0):
    """Fixed-length residual vector over several views (concatenated 'fixed' vectors, each divided by
    sqrt(its length) so that every view has the same total weight) for least-squares shape fitting."""
    ent = _cam_entries(cams)
    vs = views or list(ent.keys())
    out = []
    for sid in vs:
        r = view_residuals(parts, sid, ent[sid], units, clip_px)["fixed"]
        out.append(r / math.sqrt(max(len(r), 1)))
    return np.concatenate(out)


# --------------------------------------------------------------------------
# pictures
# --------------------------------------------------------------------------
def _draw_edges(img, mesh, cam, thick_sil=2):
    H, W = img.shape[:2]
    sh = fv.render_shaded(mesh, cam, (W, H))
    ed = fv.model_edges(sh["depth"], sh["normals"], cam.mm_per_px())
    out = img.copy()
    out[ed >= 2] = CYAN
    sil = (ed == 1).astype(np.uint8)
    if thick_sil > 1:
        sil = cv2.dilate(sil, np.ones((thick_sil, thick_sil), np.uint8))
    out[sil > 0] = MAGENTA
    return out, sh


def overlay_image(sc, mesh, cam, scale):
    img = sc.image()
    if scale != 1:
        img = cv2.resize(img, (sc.W * scale, sc.H * scale), interpolation=cv2.INTER_CUBIC)
    out, _ = _draw_edges(img, mesh, cam.scaled(scale), 2)
    return out


def diff_image(sc, mesh, cam):
    img = sc.image()
    tg = sc.target
    mm = fv.render_silhouette(mesh, cam, (sc.W, sc.H)) > 0
    tm = tg.mask[:sc.H, :sc.W]
    out = (img.astype(np.float32) * 0.45).astype(np.uint8)
    red, blue = mm & ~tm, tm & ~mm
    out[red] = (0.4 * out[red] + 0.6 * np.array([40, 40, 255])).astype(np.uint8)
    out[blue] = (0.4 * out[blue] + 0.6 * np.array([255, 90, 40])).astype(np.uint8)
    ign = ~tg.valid[:sc.H, :sc.W]
    yy, xx = np.mgrid[:sc.H, :sc.W]
    hatch = ign & (((xx + yy) % 6) < 2)
    out[hatch] = (150, 150, 150)
    cs, _ = cv2.findContours(tm.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(out, cs, -1, (60, 220, 60), 1)
    return out


def shaded_image(sc, mesh, cam):
    img = sc.image()
    sh = fv.render_shaded(mesh, cam, (sc.W, sc.H))
    out = img.copy()
    m = sh["mask"]
    tint = np.stack([sh["shade"] * 0.55, sh["shade"] * 0.9, sh["shade"]], -1)  # warm tint, BGR
    out[m] = (0.5 * img[m] + 0.5 * tint[m]).astype(np.uint8)
    return out


def zoom_tiles(sc, mesh, cam, bbox, zoom=4, tile_src=300, step=280):
    """4x tiles (image + outline) covering bbox = (x0, y0, x1, y1) in source px."""
    img = sc.image()
    x0, y0, x1, y1 = bbox
    xs = list(range(max(0, x0), max(x0 + 1, x1), step))
    ys = list(range(max(0, y0), max(y0 + 1, y1), step))
    tiles = []
    for ty in ys:
        for tx in xs:
            tx2, ty2 = min(tx, max(0, sc.W - tile_src)), min(ty, max(0, sc.H - tile_src))
            crop = img[ty2:ty2 + tile_src, tx2:tx2 + tile_src]
            h, w = crop.shape[:2]
            big = cv2.resize(crop, (w * zoom, h * zoom), interpolation=cv2.INTER_CUBIC)
            c = fv.Camera(cam.f * zoom, (cam.cx + 0.5 - tx2) * zoom - 0.5, (cam.cy + 0.5 - ty2) * zoom - 0.5, cam.rvec, cam.tvec)
            out, _ = _draw_edges(big, mesh, c, 2)
            cv2.rectangle(out, (0, 0), (430, 30), (0, 0, 0), -1)
            cv2.putText(out, f"{sc.id} x{zoom}  src ({tx2},{ty2})-({tx2 + w},{ty2 + h})", (8, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
            tiles.append(((tx2, ty2, tx2 + w, ty2 + h), out))
    return tiles


def write_pictures(out_dir, sid, parts, rec):
    sc = get_scene(sid)
    cam = fv.Camera.from_dict(rec["camera"])
    mesh = fv.build_fan(parts, 6, tuple(rec["missing_model"]))
    scale = 2 if sc.kind == "photo" else 1
    files = {}
    ov = overlay_image(sc, mesh, cam, scale)
    cv2.imwrite(os.path.join(out_dir, f"overlay_{sid}.png"), ov, PNGQ)
    cv2.imwrite(os.path.join(out_dir, f"diff_{sid}.png"), diff_image(sc, mesh, cam), PNGQ)
    cv2.imwrite(os.path.join(out_dir, f"shaded_{sid}.png"), shaded_image(sc, mesh, cam), PNGQ)
    files.update(overlay=f"overlay_{sid}.png", diff=f"diff_{sid}.png", shaded=f"shaded_{sid}.png")
    if sc.kind == "photo":
        mm = fv.render_silhouette(mesh, cam, (sc.W, sc.H)) > 0
        both = mm | sc.target.mask[:sc.H, :sc.W]
        ys, xs = np.nonzero(both)
        bbox = (max(0, xs.min() - 12), max(0, ys.min() - 12), min(sc.W, xs.max() + 12), min(sc.H, ys.max() + 12))
        files["zoom"] = []
        for k, (rect, im) in enumerate(zoom_tiles(sc, mesh, cam, bbox)):
            fn = f"overlay_{sid}_zoom_{k}.png"
            cv2.imwrite(os.path.join(out_dir, fn), im, PNGQ)
            files["zoom"].append({"file": fn, "src_rect_x0y0x1y1": list(rect)})
    return files, ov


def contact_sheet(out_dir, tiles, cols=4, name="contact_video.png"):
    if not tiles:
        return None
    th = [cv2.resize(im, (448, 256), interpolation=cv2.INTER_AREA) for _, im, _ in tiles]
    for t, (sid, _, lab) in zip(th, tiles):
        cv2.rectangle(t, (0, 0), (447, 22), (0, 0, 0), -1)
        cv2.putText(t, f"{sid} {lab}", (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    while len(th) % cols:
        th.append(np.zeros_like(th[0]))
    sheet = np.vstack([np.hstack(th[i:i + cols]) for i in range(0, len(th), cols)])
    cv2.imwrite(os.path.join(out_dir, name), sheet)
    return name


def loose_overlay(out_dir, sid, parts, rep, mask):
    sc = get_scene(sid)
    ce = rep["_camera"]
    ys, xs = np.nonzero(mask)
    x0, y0 = max(0, xs.min() - 40), max(0, ys.min() - 40)
    x1, y1 = min(sc.W, xs.max() + 40), min(sc.H, ys.max() + 40)
    z = 3
    crop = sc.image()[y0:y1, x0:x1]
    big = cv2.resize(crop, ((x1 - x0) * z, (y1 - y0) * z), interpolation=cv2.INTER_CUBIC)
    c = fv.Camera(ce.f * z, (ce.cx + 0.5 - x0) * z - 0.5, (ce.cy + 0.5 - y0) * z - 0.5, ce.rvec, ce.tvec)
    out, _ = _draw_edges(big, parts["blade_cut"], c, 2)
    cs, _ = cv2.findContours(cv2.resize(mask[y0:y1, x0:x1].astype(np.uint8), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST),
                             cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(out, cs, -1, (60, 220, 60), 1)
    fn = f"overlay_loose_{sid}.png"
    cv2.imwrite(os.path.join(out_dir, fn), out)
    return fn


def run_checks(parts, result, out_dir=None, verbose=False):
    """Ruler check (photo 01) and loose-blade check (photos 02 / 05, needs blade_cut.stl)."""
    extra = {}
    if "01" in result["views"]:
        rp = os.path.join(fv.WORK, "scene01", "ruler.json")
        if os.path.exists(rp):
            with open(rp) as fh:
                ruler = json.load(fh)
            extra["ruler_check"] = checks.ruler_check(parts, fv.Camera.from_dict(result["views"]["01"]["camera"]), ruler)
            if verbose:
                r = extra["ruler_check"]
                print(f"  ruler_check: {r['mm_per_inch']:.3f} mm/inch -> scale_correction {r['scale_correction']:.4f} "
                      f"(free plane {r.get('free_plane', {}).get('scale_correction')})", flush=True)
    if parts.get("blade_cut") is not None:
        zb = float(fv.build_fan(parts, 6).v[:, 2].min())
        for sid in ("02", "05"):
            mp = os.path.join(fv.WORK, "scene" + sid, "mask_loose_blade.png")
            if sid in result["views"] and os.path.exists(mp):
                mask = cv2.imread(mp, 0) > 127
                rep = checks.loose_blade_check(parts, fv.Camera.from_dict(result["views"][sid]["camera"]), mask, zb)
                if out_dir:
                    rep["overlay"] = loose_overlay(out_dir, sid, parts, rep, mask)
                rep.pop("_camera", None)
                extra.setdefault("loose_blade_check", {})[sid] = rep
                if verbose:
                    print(f"  loose_blade_check {sid}: IoU {rep['iou']:.4f} boundary mean {rep['boundary_px']['mean']:.2f} px, "
                          f"{rep['face']}, resting height {rep['resting_height_mm']:.2f} mm", flush=True)
    return extra


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--photos", default="01,02,05")
    ap.add_argument("--video", default="core")
    ap.add_argument("--out", default=None)
    ap.add_argument("--cams", default=None)
    ap.add_argument("--no-refit", action="store_true")
    ap.add_argument("--fast", action="store_true", help="metrics only, no pictures, quick refinement")
    ap.add_argument("--no-polish", action="store_true", help="skip the derivative-free polish of the cameras")
    ap.add_argument("--no-checks", action="store_true", help="skip the ruler and loose-blade checks")
    ap.add_argument("--verbose", "-v", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    out_dir = a.out or os.path.join(a.model, "score")
    os.makedirs(out_dir, exist_ok=True)
    parts = fv.load_model(a.model)
    views = resolve_views(a.photos, a.video)
    res = score_model(parts, cams=a.cams, refit=not a.no_refit, views=views, fast=a.fast,
                      polish=not (a.no_polish or a.fast), verbose=a.verbose)
    res["model_dir"] = os.path.abspath(a.model)
    res["n_triangles"] = {"hub": len(parts["hub"]), "blade": len(parts["blade"])}
    if not a.no_checks:
        res.update(run_checks(parts, res, None if a.fast else out_dir, a.verbose))
    if not a.fast:
        vt = []
        for sid, rec in res["views"].items():
            files, ov = write_pictures(out_dir, sid, parts, rec)
            rec["files"] = files
            if rec["kind"] == "video":
                vt.append((sid, ov, f"IoU {rec['iou']:.3f} mean {rec['boundary_px']['mean']:.1f}px el {rec['view']['elevation_deg']:.0f}"))
        cs = contact_sheet(out_dir, vt)
        if cs:
            res["contact_sheet"] = cs
    res["seconds_total"] = time.time() - t0
    cams = {"model_dir": res["model_dir"], "views": res.pop("cams")}
    fv.atomic_write_json(os.path.join(out_dir, "cams.json"), cams)
    fv.atomic_write_json(os.path.join(out_dir, "score.json"), res)
    for k in ("photos", "video"):
        g = res["aggregate"].get(k)
        if g:
            print(f"{k}: n={g['n_views']} mean IoU {g['mean_iou']:.4f} (min {g['min_iou']:.4f}), boundary mean "
                  f"{g['mean_boundary_mean_px']:.2f} px = {g['mean_boundary_mean_mm']:.2f} mm, p95 {g['mean_boundary_p95_px']:.2f} px")
    if "ruler_check" in res and res["ruler_check"].get("scale_correction"):
        print(f"ruler_check: scale_correction {res['ruler_check']['scale_correction']:.4f}")
    print(f"wrote {out_dir}/score.json ({res['seconds_total']:.1f}s)")
    return res


if __name__ == "__main__":
    main()
