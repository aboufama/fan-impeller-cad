#!/usr/bin/env python3
"""Assemble deliverables/process.mp4 (about 35 s, 1280x720): how the CAD was derived from the photos.

    python3 deliverables/render_cad.py turntable      # stills + turntable frames first
    python3 deliverables/make_process_video.py

Every picture in the clip is an artefact of the pipeline: the reference photos, the hub fit overlays
(work/hub), the blade-fit overlays saved after each stage (fit/A/ov_*), the harness overlays of the delivered
CAD (deliverables/score, JPEG copies) and renders of deliverables/fan.stl."""
import json, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "deliverables")
W, H, FPS = 1280, 720, 30
BG = (30, 26, 24)                                             # BGR
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def rd(*parts):
    path = os.path.join(ROOT, *parts)
    im = cv2.imread(path)
    if im is None:                                            # the repository keeps JPEG copies of the big overlays
        base, ext = os.path.splitext(path)
        im = cv2.imread(base + (".jpg" if ext == ".png" else ".png"))
    if im is None:
        raise FileNotFoundError(path)
    return im


def canvas():
    return np.full((H, W, 3), BG, np.uint8)


def place(cv, im, box, cover=False):
    """Fit (or cover) image im into box = (x, y, w, h) of canvas cv."""
    x, y, w, h = box
    s = (max if cover else min)(w / im.shape[1], h / im.shape[0])
    im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    if cover:
        oy, ox = (im.shape[0] - h) // 2, (im.shape[1] - w) // 2
        cv[y:y + h, x:x + w] = im[oy:oy + h, ox:ox + w]
    else:
        oy, ox = y + (h - im.shape[0]) // 2, x + (w - im.shape[1]) // 2
        cv[oy:oy + im.shape[0], ox:ox + im.shape[1]] = im
    return cv


def text(cv, items):
    """items: (string, x, y, size, colour RGB, bold[, anchor])."""
    pil = Image.fromarray(cv[..., ::-1])
    dr = ImageDraw.Draw(pil)
    for it in items:
        s, x, y, size, col, bold = it[:6]
        dr.text((x, y), s, font=ImageFont.truetype(BOLD if bold else FONT, size), fill=col,
                anchor=it[6] if len(it) > 6 else "la")
    return np.asarray(pil)[..., ::-1].copy()


WHITE, GREY, ACC = (245, 245, 245), (176, 184, 194), (255, 196, 92)


def header(cv, step, title, sub=None):
    items = [(title, 40, 22, 30, WHITE, True)]
    if step:
        items = [(step, 40, 26, 24, ACC, True), (title, 40 + 20 * len(step) + 10, 22, 30, WHITE, True)]
    if sub:
        items.append((sub, 40, 64, 19, GREY, False))
    return text(cv, items)


def fan_crop(im, sid, cams, half, pad=1.14):
    """Square crop around the fan; cams are in half-resolution photo pixels."""
    c = cams[sid]["camera"]
    t = np.asarray(c["tvec"], float)
    s = im.shape[1] / half[sid]
    cx, cy = (c["f"] * t[0] / t[2] + c["cx"]) * s, (c["f"] * t[1] / t[2] + c["cy"]) * s
    r = 0.5 * pad * 210.8 / cams[sid]["mm_per_px"] * s
    x0, y0 = int(max(0, cx - r)), int(max(0, cy - r))
    x1, y1 = int(min(im.shape[1], cx + r)), int(min(im.shape[0], cy + r))
    return im[y0:y1, x0:x1]


def main():
    score = json.load(open(os.path.join(D, "score", "score.json")))
    cams = json.load(open(os.path.join(ROOT, "fit", "A", "cams.json")))["views"]
    half = {}
    for sid in ("01", "02", "05"):
        cams[sid]["mm_per_px"] = score["views"][sid]["mm_per_px"]
        half[sid] = rd("fit", "A", "overlays", f"ov_final_{sid}.jpg").shape[1]
    rep = json.load(open(os.path.join(D, "cad_report.json")))
    scenes = []                                                # (frames list or single frame, n frames)

    # 1 title
    cv = place(canvas(), rd("deliverables", "renders", "iso_top.png"), (0, 0, W, H), cover=True)
    cv = (cv * 0.55).astype(np.uint8)
    cv = text(cv, [("Fan impeller: CAD from photos", 60, 250, 54, WHITE, True),
                   ("13 phone photos and one 224 x 128 video  ->  parametric B-rep solid (STEP / STL)", 62, 330, 24, GREY, False),
                   ("silhouette fit of a B-spline blade + revolved hub, checked by overlaying the model on the photos", 62, 368, 20, GREY, False)])
    scenes.append((cv, 80))

    # 2 inputs
    cv = header(canvas(), "", "Input", "the part on the bench, a steel rule for scale, one blade sawn into 7 strips, pen lines every 10 mm")
    for i, sid in enumerate(("01", "02", "05")):
        place(cv, rd("photos", sid + ".png"), (40 + i * 270, 110, 255, 400))
    for i, sid in enumerate(("03", "04", "06", "07", "08", "09", "10", "11", "12", "13")):
        place(cv, rd("photos", sid + ".png"), (860 + (i % 4) * 100, 110 + (i // 4) * 136, 94, 130))
    place(cv, rd("video", "contact.png"), (40, 530, 1200, 170))
    scenes.append((cv, 90))

    # 3 hub
    cv = header(canvas(), "1", "Hub and cameras",
                "one axisymmetric hub profile + three cameras sharing a single fan frame, fitted to rim / recess / boss / bore edges")
    for i, sid in enumerate(("01", "02", "05")):
        place(cv, rd("work", "hub", f"c{sid}_hub.png"), (40 + i * 405, 110, 390, 560))
    cv = text(cv, [("hub OD 79.1 mm, wall 27.0 mm high, 6 mm D-bore, 3 dimples; reprojection about 0.5 px rms on sharp edges", 40, 684, 18, GREY, False)])
    scenes.append((cv, 90))

    # 4 blade fit convergence
    stages = [("init", "start: outline of the loose blade, flat section"), ("coarse", "coarse pose: pitch, twist, axial position"),
              ("fine", "outline control points + cameras"), ("fine2", "refined outline, bent blade excluded"),
              ("camber", "camber from the pen lines"), ("cam3", "camber fused with the sawn-strip sections"),
              ("final", "final: thickness taper, principal points")]
    for k, (st, lab) in enumerate(stages):
        cv = header(canvas(), "2", "Blade fit",
                    "8 design stations (pitch, twist, camber) + free outline, Levenberg-Marquardt on silhouette distances in 3 photos")
        for i, sid in enumerate(("01", "02", "05")):
            place(cv, fan_crop(rd("fit", "A", "overlays", f"ov_{st}_{sid}.jpg"), sid, cams, half), (40 + i * 405, 110, 390, 500))
        cv = text(cv, [(f"stage {k + 1} / {len(stages)}:  {lab}", 40, 630, 24, ACC, True)])
        cv2.rectangle(cv, (40, 676), (1240, 684), (70, 64, 60), -1)
        cv2.rectangle(cv, (40, 676), (40 + int(1200 * (k + 1) / len(stages)), 684), (92, 196, 255), -1)
        scenes.append((cv, 32))

    # 5 camber evidence
    cv = header(canvas(), "3", "Camber inside the outline",
                "silhouettes do not see the section shape: pen lines on one blade and the sawn strips give the S-shaped camber")
    place(cv, fan_crop(rd("fit", "A", "overlays", "ov_cam3_01.jpg"), "01", cams, half, pad=1.0), (40, 110, 560, 560))
    place(cv, rd("photos", "09.png"), (640, 110, 290, 560))
    place(cv, rd("photos", "11.png"), (950, 110, 290, 560))
    cv = text(cv, [("hump 7-9 % of chord, about 30 % from the low edge; pen-line spacing on the model surface 9.3-10.6 mm", 40, 684, 18, GREY, False)])
    scenes.append((cv, 90))

    # 6 result overlays
    cv = header(canvas(), "4", "Delivered CAD on the photos",
                "magenta = silhouette of the exported solid (rounded rims included), cameras fixed")
    for i, sid in enumerate(("01", "02", "05")):
        v = score["views"][sid]
        place(cv, fan_crop(rd("deliverables", "score", f"overlay_{sid}.jpg"), sid, cams, half), (40 + i * 405, 110, 390, 500))
        cv = text(cv, [(f"photo {sid}", 40 + i * 405, 622, 22, WHITE, True),
                       (f"IoU {v['iou']:.3f}   boundary {v['boundary_px']['mean']:.2f} px = {v['boundary_mm']['mean']:.2f} mm",
                        40 + i * 405, 652, 18, GREY, False),
                       (f"95 % within {v['boundary_px']['p95']:.1f} px = {v['boundary_mm']['p95']:.2f} mm", 40 + i * 405, 678, 18, GREY, False)])
    scenes.append((cv, 130))

    # 7 video check
    cv = header(canvas(), "5", "Check on frames the fit never saw",
                "the same model overlaid on frames of the walk-around video (only the camera is solved per frame)")
    place(cv, rd("deliverables", "score_video", "_sheet.jpg"), (40, 110, 1200, 540))
    vs = sorted(v["iou"] for v in json.load(open(os.path.join(D, "score_video", "score.json")))["views"].values())
    cv = text(cv, [(f"224 x 128 px video: IoU {vs[3]:.2f}-{vs[-1]:.2f} on 9 of 12 frames; the 3 others ({vs[0]:.2f}-{vs[2]:.2f}) are low side views, partly hidden by the hand",
                    40, 670, 18, GREY, False)])
    scenes.append((cv, 80))

    # 8 turntable
    turn = sorted(os.listdir(os.path.join(D, "renders", "turn")))
    cap = [("6", 40, 26, 24, ACC, True), ("One valid solid", 70, 22, 30, WHITE, True),
           (f"{rep['n_faces']} faces, watertight; tip diameter 210.8 mm (8.3 in), hub 79.1 mm, blades 2.0 -> 1.6 mm, 6 mm D-bore", 40, 64, 19, GREY, False),
           ("fan.step / fan.stl + parametric source", 40, 676, 20, GREY, False)]
    frames = []
    for f in turn:
        fr = text(rd("deliverables", "renders", "turn", f), cap)
        frames += [fr, fr]
    scenes.append((frames, len(frames)))

    # 9 edge details
    cv = header(canvas(), "7", "Small edge details", "read off the photos at 0.26-0.30 mm per pixel")
    det = [("detail_blade_tip.png", "blade rims: full rounds R0.6"), ("detail_blade_root.png", "root blend 0.5 x 1.0 where blades meet the hub"),
           ("detail_hub_top.png", "boss blends R0.6 / R0.8, bore lead-in chamfer 0.4"), ("detail_bottom_rim.png", "bottom rim R0.4; ribs, posts and sleeve underneath")]
    for i, (f, lab) in enumerate(det):
        x, y = 40 + (i % 2) * 610, 100 + (i // 2) * 305
        place(cv, rd("deliverables", "renders", f), (x, y, 590, 270), cover=True)
        cv[y + 232:y + 270, x:x + 590] = (cv[y + 232:y + 270, x:x + 590] * 0.35).astype(np.uint8)
        cv = text(cv, [(lab, x + 10, y + 240, 18, WHITE, True)])
    scenes.append((cv, 110))

    # 10 end card
    cv = place(canvas(), rd("deliverables", "renders", "top.png"), (640, 60, 600, 600))
    cv = text(cv, [("What is measured, what is assumed", 40, 80, 30, WHITE, True),
                   ("Outline, pitch, twist, hub: fitted to 3 photos,", 40, 150, 21, GREY, False),
                   ("mean silhouette error 0.16-0.26 mm.", 40, 180, 21, GREY, False),
                   ("Scale: published 8.3 in blade diameter (+-0.6 %).", 40, 230, 21, GREY, False),
                   ("Camber between the edges: pen lines + strips,", 40, 280, 21, GREY, False),
                   ("about +-1 mm.", 40, 310, 21, GREY, False),
                   ("Edge radii: +-0.3 mm.", 40, 360, 21, GREY, False),
                   ("Underside ribs / posts / sleeve: estimated from", 40, 410, 21, GREY, False),
                   ("the low-resolution video only.", 40, 440, 21, GREY, False),
                   ("deliverables/README.md has the numbers.", 40, 520, 21, ACC, False)])
    scenes.append((cv, 110))

    out = os.path.join(D, "process.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "21",
                           "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    prev, total = None, 0
    for fr, n in scenes:
        seq = fr if isinstance(fr, list) else [fr] * n
        for i, f in enumerate(seq):
            if f.shape[:2] != (H, W):
                f = cv2.resize(f, (W, H))
            if prev is not None and i < 9:                      # short cross-fade between scenes
                a = (i + 1) / 10.0
                f = cv2.addWeighted(f, a, prev, 1 - a, 0)
            ff.stdin.write(np.ascontiguousarray(f).tobytes())
            total += 1
        prev = seq[-1] if seq[-1].shape[:2] == (H, W) else cv2.resize(seq[-1], (W, H))
    ff.stdin.close()
    ff.wait()
    print(f"wrote {out}: {total} frames = {total / FPS:.1f} s")
    for name, (fr, n) in zip(("title", "inputs", "hub", "s1", "s2", "s3", "s4", "s5", "s6", "s7", "camber", "result", "video", "turn", "details", "end"), scenes):
        if os.environ.get("PROCESS_VIDEO_KEYFRAMES"):
            cv2.imwrite(os.path.join(os.environ["PROCESS_VIDEO_KEYFRAMES"], name + ".jpg"), fr[0] if isinstance(fr, list) else fr)


if __name__ == "__main__":
    main()
