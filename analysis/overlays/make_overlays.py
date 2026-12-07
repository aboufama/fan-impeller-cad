#!/usr/bin/env python3
"""CAD laid over the photos with the fitted cameras (deliverables/score/cams.json), and the seven saw-cut
sections of the XFOIL .dat files drawn on photo 01's marked blade.

Run from the repository root:  python3 analysis/overlays/make_overlays.py
Writes deliverables/overlays/*.jpg"""
import json, math, os, sys, tempfile
import cv2
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for p in ("deliverables", "harness", "model"):
    sys.path.insert(0, os.path.join(ROOT, p))
import fanview as fv
import render_cad as rc

OUT = os.path.join(ROOT, "deliverables", "overlays")
os.makedirs(OUT, exist_ok=True)
CAMS = json.load(open(os.path.join(ROOT, "deliverables", "score", "cams.json")))["views"]
parts = fv.load_model(os.path.join(ROOT, "deliverables", "cad_model"))
CUTS = json.load(open(os.path.join(ROOT, "analysis", "xfoil_dat", "cad_cuts.json")))["cuts"]
ORANGE = (36, 102, 231)            # BGR of #e76624
BLUE = np.array([224, 125, 37], np.float32)   # BGR of #257de0


def model_for(missing):
    m = fv.build_fan(parts, missing=tuple(missing))
    path = os.path.join(tempfile.mkdtemp(), "m.stl")
    trimesh.Trimesh(m.v, m.f, process=False).export(path)
    return rc.load_mesh(path)


def render(model, cam, size, ss=2):
    """Shaded CAD from the fitted camera (rc.shade with this camera instead of a centred one)."""
    big = fv.Camera(cam.f * ss, cam.cx * ss + (ss - 1) / 2, cam.cy * ss + (ss - 1) / 2, cam.rvec, cam.tvec)
    orig = fv.Camera.for_size
    fv.Camera.for_size = classmethod(lambda cls, f, s, R, t: big)
    try:
        img = rc.shade(model, cam.R, cam.t, 1.0, size, ss=ss)
    finally:
        fv.Camera.for_size = orig
    mesh, _ = model
    idm, _ = fv.render_idz(mesh, big, (size[0] * ss, size[1] * ss))
    mask = cv2.resize((idm >= 0).astype(np.float32), size, interpolation=cv2.INTER_AREA)
    return img, mask


def dat_loop(c):
    L = open(os.path.join(ROOT, c["file"])).read().split("\n")
    xy = np.array([list(map(float, l.split())) for l in L[1:] if l.strip()])
    le, te, n = (np.array(c[k]) for k in ("leading_edge_3d", "trailing_edge_3d")), None, np.array(c["plane"]["normal"])
    le, te = np.array(c["leading_edge_3d"]), np.array(c["trailing_edge_3d"])
    e1 = (te - le) / np.linalg.norm(te - le)
    e2 = np.cross(n, e1); e2 /= np.linalg.norm(e2)
    if e2 @ np.array(c["plane"]["in_plane_axes"]["e2_toward_plusZ"]) < 0:
        e2 = -e2
    return le + c["chord_mm"] * (xy[:, :1] * e1 + xy[:, 1:2] * e2)


def label(img, text, org, scale=1.0):
    (w, h), base = cv2.getTextSize(text, cv2.FONT_HERSHEY_DUPLEX, scale, 2)
    x, y = org
    cv2.rectangle(img, (x - 8, y - h - 10), (x + w + 8, y + base + 4), (25, 25, 25), -1)
    cv2.putText(img, text, (x, y), cv2.FONT_HERSHEY_DUPLEX, scale, (255, 255, 255), 2, cv2.LINE_AA)


# blade 0 of the parts model vs blade 0 of fan.stl (the .dat sections are taken on fan.stl's blade 0)
bt = parts["blade"].v
th_parts = math.degrees(math.atan2(bt[:, 1].mean(), bt[:, 0].mean()))
loops0 = [dat_loop(c) for c in CUTS]
th_loops = math.degrees(math.atan2(np.mean([l[:, 1].mean() for l in loops0]), np.mean([l[:, 0].mean() for l in loops0])))
print(f"blade 0 centre azimuth: parts model {th_parts:.1f} deg, .dat sections {th_loops:.1f} deg")

for view in ("01", "02", "05"):
    v = CAMS[view]
    c = v["camera"]
    cam = fv.Camera(c["f"], c["cx"], c["cy"], c["rvec"], c["tvec"])
    photo = cv2.imread(os.path.join(ROOT, "photos", f"{view}.png"))
    H, W = photo.shape[:2]
    model = model_for(v["missing_model"])
    shaded, mask = render(model, cam, (W, H))
    m3 = mask[..., None]
    # 1) ghost: the CAD render, tinted, laid over the photo
    tint = shaded.astype(np.float32) * 0.55 + BLUE * 0.45
    ghost = (photo * (1 - 0.62 * m3) + tint * 0.62 * m3).astype(np.uint8)
    edge = cv2.Canny((mask > 0.5).astype(np.uint8) * 255, 50, 150)
    edge = cv2.dilate(edge, np.ones((2, 2), np.uint8)) > 0
    ghost[edge] = (255, 255, 0)
    # 2) split: left of the fan centre = photo, right = CAD render
    ctr = cam.project(np.array([[0.0, 0, 0]]))[0]
    split = photo.copy()
    xs = int(round(ctr[0]))
    bg = photo[:, xs:].astype(np.float32)
    split[:, xs:] = (bg * (1 - m3[:, xs:]) + shaded[:, xs:] * m3[:, xs:]).astype(np.uint8)
    cv2.line(split, (xs, 0), (xs, H), (255, 255, 255), 3)
    # crop around the fan (+ the loose pieces in 02/05)
    ys, xs_ = np.nonzero(mask > 0.5)
    pad = 60
    x0, x1 = max(0, xs_.min() - pad), min(W, xs_.max() + pad)
    y0, y1 = max(0, ys.min() - pad), min(H, ys.max() + pad)
    trio = [photo[y0:y1, x0:x1].copy(), ghost[y0:y1, x0:x1].copy(), split[y0:y1, x0:x1].copy()]
    for im, t in zip(trio, ["Photo " + view, "CAD laid over the photo", "Left: photo   Right: CAD"]):
        label(im, t, (14, im.shape[0] - 18), 0.9)
    gap = np.full((y1 - y0, 12, 3), 255, np.uint8)
    cv2.imwrite(os.path.join(OUT, f"overlay_{view}.jpg"),
                np.hstack([trio[0], gap, trio[1], gap, trio[2]]), [cv2.IMWRITE_JPEG_QUALITY, 92])

    if view == "01":
        # the marked blade: the one whose centre projects closest to the drawn marker lines
        best = None
        for k in range(6):
            rot = fv.rot_z(2 * math.pi * k / 6)
            cpt = (bt.mean(0) @ rot.T)[None]
            uv = cam.project(cpt)[0]
            # marker lines are black ink on the white blade: count dark pixels inside this blade's footprint


            score = -np.hypot(uv[0] - 452, uv[1] - 833)
            if best is None or score > best[0]:
                best = (score, k, uv)
        k = best[1]
        dth = math.radians(th_parts - th_loops) + 2 * math.pi * k / 6
        R = np.array([[math.cos(dth), -math.sin(dth), 0], [math.sin(dth), math.cos(dth), 0], [0, 0, 1]])
        print(f"photo 01 marked blade = model blade {k}; sections rotated by {math.degrees(dth):.1f} deg")
        bu = cam.project((bt @ fv.rot_z(2 * math.pi * k / 6).T))
        bx0, by0 = np.maximum((bu.min(0) - 40).astype(int), 0)
        bx1, by1 = (bu.max(0) + 40).astype(int)
        sc = 1000 / (by1 - by0)
        a = cv2.resize(photo[by0:by1, bx0:bx1], None, fx=sc, fy=sc, interpolation=cv2.INTER_CUBIC)
        b = a.copy()
        for c, L in zip(CUTS, loops0):
            up = (L @ R.T)[:len(L) // 2 + 1]                 # the +Z face (TE -> LE), the face seen in photo 01
            uv = (cam.project(up) - [bx0, by0]) * sc + (sc - 1) / 2
            cv2.polylines(b, [np.round(uv * 4).astype(np.int32)], False, ORANGE, 3, cv2.LINE_AA, shift=2)
            if c["cut"] == "root":
                q = uv[np.argmax(uv[:, 0])]
                label(b, "root cut", (int(q[0]) + 12, int(q[1]) + 8), 0.7)
        label(a, "Photo 01: the marker lines", (16, a.shape[0] - 20), 0.85)
        label(b, "Orange: the 7 CAD .dat sections", (16, b.shape[0] - 20), 0.85)
        gap = np.full((a.shape[0], 12, 3), 255, np.uint8)
        cv2.imwrite(os.path.join(OUT, "cuts_on_photo01.jpg"), np.hstack([a, gap, b]), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("wrote", view)
