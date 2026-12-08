"""TikTok-style teardown video: our own clips and photos only, popup labels naming the parts, step captions, music.

  python3 analysis/dissect/teardown_tiktok.py            ->  deliverables/dissection/fan_teardown_tiktok.mp4  (1080 x 1920, 30 fps)
  python3 analysis/dissect/teardown_tiktok.py --check    ->  one still per labelled shot, all labels showing (for checking)

Sources: work/dissect/src/Photos (the uploaded zip), photos/07.png, and the music track
work/dissect/music/life_of_riley.mp3 ("Life of Riley", Kevin MacLeod, incompetech.com, CC BY 4.0).
"""
import os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "work", "dissect", "src", "Photos")
MUSIC = os.path.join(ROOT, "work", "dissect", "music", "life_of_riley.mp3")
OUT = os.path.join(ROOT, "deliverables", "dissection", "fan_teardown_tiktok.mp4")
CHECK = os.path.join(ROOT, "work", "dissect", "tiktok_check")
W, H, FPS, XF = 1080, 1920, 30, 9            # crossfade 0.3 s
CREDIT = ['Music: "Life of Riley" by Kevin MacLeod (incompetech.com)', "Licensed under Creative Commons: By Attribution 4.0",
          "creativecommons.org/licenses/by/4.0"]


def font(style, size):
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{style}.otf", size)


def raw_frames(cmd, n):
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    got, last = 0, None
    while got < n:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        last = np.frombuffer(b, np.uint8).reshape(H, W, 3); got += 1; yield last
    p.stdout.close(); p.wait()
    while got < n and last is not None:          # clip ran short: hold the last frame
        got += 1; yield last


# ---------------------------------------------------------------- shots
# Every shot has frames(dur) and xy(u, v, t): where the point (u, v) of the source picture (fractions of its width and
# height, as shown upright) lands in the 1080 x 1920 frame at time t.
class Clip:
    """portrait clip filling the frame; plays `play` seconds from `start` at `speed`, then holds its last frame"""
    def __init__(self, name, start, play, speed=1.0):
        self.name, self.start, self.play, self.speed = name, start, play, speed

    def frames(self, dur):
        n_play = int(round(self.play * FPS))
        vf = f"setpts=(PTS-STARTPTS)/{self.speed},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
        cmd = ["ffmpeg", "-v", "error", "-ss", str(self.start), "-t", str(self.play * self.speed + 0.5), "-i",
               os.path.join(SRC, self.name), "-frames:v", str(n_play), "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        last = None
        for i, fr in enumerate(raw_frames(cmd, n_play)):
            last = fr; yield fr
        for _ in range(int(round(dur * FPS)) - n_play):
            yield last

    def xy(self, u, v, t):
        return u * W, v * H


class WideClip(Clip):
    """landscape clip across the full width (FG px wide, sides cropped) over a blurred copy of itself"""
    FG = 1352

    def frames(self, dur):
        n_play = int(round(self.play * FPS))
        fc = (f"[0:v]setpts=(PTS-STARTPTS)/{self.speed},fps={FPS},split[a][b];"
              f"[a]scale={W // 4}:{H // 4}:force_original_aspect_ratio=increase,crop={W // 4}:{H // 4},boxblur=12:2,"
              f"eq=brightness=-0.18:saturation=0.85,scale={W}:{H}[bg];"
              f"[b]scale={self.FG}:-2,crop={W}:ih[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
        cmd = ["ffmpeg", "-v", "error", "-ss", str(self.start), "-t", str(self.play * self.speed + 0.5), "-i",
               os.path.join(SRC, self.name), "-frames:v", str(n_play), "-filter_complex", fc, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
        last = None
        for fr in raw_frames(cmd, n_play):
            last = fr; yield fr
        for _ in range(int(round(dur * FPS)) - n_play):
            yield last

    def xy(self, u, v, t):
        fh = self.FG * 9 / 16
        return u * self.FG - (self.FG - W) / 2, (H - fh) / 2 + v * fh


class Photo:
    """photo fitted inside the frame (scaled by `fit`, sides cropped if wider) over a blurred copy, slow push-in;
    cx = the picture's u at the frame centre, a number or (start, end) for a pan"""
    def __init__(self, path, rotate=0, fit=1.0, zoom=(1.0, 1.05), cy=0.5, cx=0.5):
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        if rotate:
            im = im.rotate(rotate, expand=True)
        self.zoom, self.cx = zoom, (cx, cx) if np.isscalar(cx) else cx
        k = min(W / im.width, H / im.height) * fit
        self.fw, self.fh = im.width * k, im.height * k
        self.oy = H * cy - self.fh / 2
        bg = ImageOps.fit(im, (W // 4, H // 4)).filter(ImageFilter.GaussianBlur(14)).resize((W, H))
        self.bg = Image.blend(bg, Image.new("RGB", bg.size, (12, 14, 20)), 0.5)
        self.fg = im.resize((round(self.fw), round(self.fh)), Image.LANCZOS)
        self.dur = 1.0

    def s(self, t):                               # 0 -> 1 over the shot, eased
        x = min(1.0, max(0.0, t / self.dur)); return x * x * (3 - 2 * x)

    def z(self, t):
        return self.zoom[0] + (self.zoom[1] - self.zoom[0]) * min(1.0, t / self.dur)

    def ox(self, t):
        c = self.cx[0] + (self.cx[1] - self.cx[0]) * self.s(t)
        return W / 2 - c * self.fw

    def frames(self, dur):
        self.dur = dur
        still = self.cx[0] == self.cx[1]
        base = None
        for i in range(int(round(dur * FPS))):
            t = i / FPS
            if base is None or not still:
                base = self.bg.copy(); base.paste(self.fg, (round(self.ox(t)), round(self.oy)))
            z = self.z(t); cw, ch = W / z, H / z; x0, y0 = (W - cw) / 2, (H - ch) / 2
            yield np.asarray(base.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)))

    def xy(self, u, v, t):
        z = self.z(t)
        x, y = self.ox(t) + u * self.fw, self.oy + v * self.fh
        return W / 2 + (x - W / 2) * z, H / 2 + (y - H / 2) * z


class Collage:
    """team photos in rounded tiles: tiles = (picture, (x, y, w, h) in px)"""
    def __init__(self, tiles):
        bg = Image.new("RGB", (W, H), (14, 16, 22))
        for im, (x, y, w, h) in tiles:
            im = ImageOps.fit(im, (w, h), Image.LANCZOS)
            m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 28, fill=255)
            bg.paste(im, (x, y), m)
        self.base = np.asarray(bg)

    def frames(self, dur):
        for _ in range(int(round(dur * FPS))):
            yield self.base

    def xy(self, u, v, t):
        return u * W, v * H


class Card:
    def __init__(self, color=(14, 16, 22)):
        self.base = np.full((H, W, 3), color, np.uint8)

    def frames(self, dur):
        for _ in range(int(round(dur * FPS))):
            yield self.base

    def xy(self, u, v, t):
        return u * W, v * H


# ---------------------------------------------------------------- popups
def pill_image(lines, size=40, style="SemiBold", fill=(255, 255, 255), ink=(18, 20, 26), pad=(30, 18), radius=None,
               sub=None):
    """rounded pill with one or more lines; `sub` = small line above in a lighter weight"""
    rows = ([(sub, font("Bold", int(size * 0.62)), 0.75)] if sub else []) + [(t, font(style, size), 1.0) for t in lines]
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    boxes = [d0.textbbox((0, 0), t, font=f) for t, f, _ in rows]
    gap = int(size * 0.28)
    tw = max(b[2] - b[0] for b in boxes); th = sum(b[3] - b[1] for b in boxes) + gap * (len(rows) - 1)
    im = Image.new("RGBA", (tw + 2 * pad[0] + 8, th + 2 * pad[1] + 8), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    r = radius if radius is not None else min(36, (th + 2 * pad[1]) // 2)
    ImageDraw.Draw(sh).rounded_rectangle((4, 7, im.width - 5, im.height - 2), r, fill=(0, 0, 0, 110))
    im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(4)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((4, 4, im.width - 5, im.height - 5), r, fill=fill + (255,))
    y = 4 + pad[1]
    for (t, f, a), b in zip(rows, boxes):
        x = 4 + pad[0] + (tw - (b[2] - b[0])) / 2 - b[0]
        col = tuple(int(c * a + (255 if fill[0] > 128 else 0) * (1 - a)) for c in ink) if a < 1 else ink
        d.text((x, y - b[1]), t, font=f, fill=col + (255,)); y += b[3] - b[1] + gap
    return im


def ease_back(x):
    x = min(max(x, 0.0), 1.0); c = 1.6
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


class Pop:
    """a popup that springs in at t0 and fades at t1; `at` = centre (fractions of the frame); `targets` = points on the
    picture (u, v) it points at, with a dot on each"""
    def __init__(self, text, at, t0, t1, targets=(), size=40, rel=None, **kw):
        lines = text.split("\n")
        self.im = pill_image(lines, size=size, **kw)
        self.at, self.t0, self.t1, self.targets, self.rel = at, t0, t1, list(targets), rel

    def centre(self, t, shot):
        if self.rel is not None:                 # sits at an offset from its target, moving with it
            x, y = shot.xy(*self.targets[0], t); return x + self.rel[0] * W, y + self.rel[1] * H
        return self.at[0] * W, self.at[1] * H

    def draw(self, fr, t, shot):
        if t < self.t0 or t > self.t1:
            return fr
        a_in = (t - self.t0) / 0.28
        k_out = min(1.0, (self.t1 - t) / 0.25)
        s = (0.55 + 0.45 * ease_back(a_in)) * (0.9 + 0.1 * k_out)
        alpha = min(1.0, a_in * 1.6) * k_out
        if alpha <= 0:
            return fr
        cx, cy = self.centre(t, shot)
        if self.targets:                         # leader lines + dots under the pill, anti-aliased
            ov = fr.copy()
            for u, v in self.targets:
                x, y = shot.xy(u, v, t)
                lx, ly = cx + (x - cx) * min(1.0, a_in * 1.3), cy + (y - cy) * min(1.0, a_in * 1.3)
                p0, p1 = (int(cx * 16), int(cy * 16)), (int(lx * 16), int(ly * 16))
                cv2.line(ov, (p0[0] + 32, p0[1] + 40), (p1[0] + 32, p1[1] + 40), (0, 0, 0), 7, cv2.LINE_AA, 4)
                cv2.line(ov, p0, p1, (255, 255, 255), 5, cv2.LINE_AA, 4)
                if a_in >= 0.75:
                    rr = int(16 * 16 * min(1.0, (a_in - 0.75) / 0.25 + 0.4))
                    cv2.circle(ov, p1, rr + 48, (0, 0, 0), -1, cv2.LINE_AA, 4)
                    cv2.circle(ov, p1, rr + 16, (255, 255, 255), -1, cv2.LINE_AA, 4)
                    cv2.circle(ov, p1, int(rr * 0.55), (255, 196, 0), -1, cv2.LINE_AA, 4)
            fr = (fr.astype(np.float32) * (1 - alpha) + ov.astype(np.float32) * alpha).astype(np.uint8)
        im = self.im if abs(s - 1) < 1e-3 else self.im.resize((max(1, round(self.im.width * s)), max(1, round(self.im.height * s))), Image.BILINEAR)
        x0, y0 = round(cx - im.width / 2), round(cy - im.height / 2)
        return paste(fr, im, x0, y0, alpha)


def paste(fr, im, x0, y0, alpha=1.0):
    a = np.asarray(im).astype(np.float32) / 255.0
    xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + im.width, W), min(y0 + im.height, H)
    if xa >= xb or ya >= yb:
        return fr
    sub = a[ya - y0:yb - y0, xa - x0:xb - x0]
    k = sub[..., 3:] * alpha
    fr = np.array(fr, copy=True)
    reg = fr[ya:yb, xa:xb].astype(np.float32)
    fr[ya:yb, xa:xb] = (reg * (1 - k) + sub[..., :3] * 255.0 * k).astype(np.uint8)
    return fr


def label(text, at, t0, targets, t1=99):
    return Pop(text, at, t0, t1, targets)


def caption(text, at=(0.5, 0.075), t0=0.15, t1=99, size=50):
    return Pop(text, at, t0, t1, size=size, style="Bold", fill=(255, 214, 10))


# ---------------------------------------------------------------- the cut
P = {"unscrew": "2AA4DC7F-58D4-4986-8373-A14C33C17617_1_106_c.jpeg", "bench": "94EE08FA-0635-475B-BB76-8CDB4CB94CD8_1_105_c.jpeg",
     "cover": "952D7037-D848-4CA0-A682-03220B561970_1_105_c.jpeg", "board_in": "545B87C9-F28B-4A48-87EF-3F08C7BE5F93_1_105_c.jpeg"}
src = lambda f: os.path.join(SRC, f)


def stagger(t0, dt, items):
    """labels appearing one after another: items = (text, at, targets)"""
    return [label(tx, at, t0 + k * dt, tg) for k, (tx, at, tg) in enumerate(items)]


def grab(name, t, path=None):
    """one frame of a clip, upright"""
    out = os.path.join(ROOT, "work", "dissect", f"grab_{os.path.splitext(name)[0]}_{t:g}.png")
    if not os.path.exists(out):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", path or src(name), "-frames:v", "1", out], check=True)
    return Image.open(out).convert("RGB")


def pan_labels(shot, dur, items, t_min=0.6, edge=0.86):
    """labels that ride with a panning photo, each popping up once its part has come into view"""
    shot.dur = dur
    out = []
    for text, (u, v), dy in items:
        t = next((k / FPS for k in range(int(dur * FPS)) if shot.xy(u, v, k / FPS)[0] < edge * W), dur)
        out.append(Pop(text, None, max(t, t_min), 99, [(u, v)], rel=(0, dy)))
    return out


def cut():
    S = []
    # 1. the fan as we got it
    S.append((Clip("Fan Stationary.mov", 0.2, 4.6, 1.5), 9.4,
              [Pop("Twin window fan\nteardown", (0.5, 0.42), 0.2, 4.3, size=76, style="Bold"),
               caption("The front", at=(0.5, 0.93), t0=4.7)]
              + stagger(5.0, 0.5, [
                  ("Speed knobs (x2)", (0.52, 0.035), [(0.37, 0.115), (0.66, 0.11)]),
                  ("Airflow-direction switch", (0.30, 0.215), [(0.51, 0.12)]),
                  ("Thermostat dial", (0.78, 0.25), [(0.53, 0.175)]),
                  ("Spiral front grilles", (0.28, 0.40), [(0.22, 0.30)]),
                  ("Brand label", (0.76, 0.50), [(0.70, 0.575)]),
                  ("Power cord", (0.38, 0.75), [(0.62, 0.66)])])))
    # 2. running
    S.append((Clip("Fan Running.mov", 0.3, 3.0), 3.0, [caption("Here it is running", t0=0.1)]))
    # 3. the back
    S.append((Clip("Fan Stationary More In Depth.mov", 0.0, 1.5), 5.0,
              [caption("The back", t0=0.1)] + stagger(1.6, 0.5, [
                  ("Rear wire grille", (0.66, 0.20), [(0.5, 0.3)]),
                  ("Impeller", (0.30, 0.52), [(0.2, 0.4)]),
                  ("Rating label", (0.62, 0.58), [(0.5, 0.66)]),
                  ("Carry handle", (0.40, 0.90), [(0.5, 0.82)])])))
    # 4. unscrewing, with the team
    S.append((Photo(src(P["unscrew"]), rotate=90, fit=1.5), 4.0,
              [caption("Whole team on it", t0=0.3)]
              + stagger(0.9, 0.5, [("Screwdriver", (0.80, 0.69), [(0.50, 0.74)])])))
    S.append((WideClip("IMG_7643.MOV", 3.8, 4.2), 4.2, []))
    # 5. on the bench
    S.append((Photo(src(P["bench"])), 5.6, stagger(0.7, 0.5, [
        ("Carry handle", (0.50, 0.25), [(0.5, 0.17)]),
        ("Rating label", (0.80, 0.31), [(0.5, 0.24)]),
        ("Impellers (x2)", (0.50, 0.52), [(0.3, 0.38), (0.67, 0.38)]),
        ("Rear wire grille", (0.47, 0.875), [(0.40, 0.62)]),
        ("Screwdriver", (0.78, 0.79), [(0.62, 0.69)]),
        ("Power cord + plug", (0.22, 0.78), [(0.12, 0.81)])])))
    # 6. splitting the housing
    S.append((WideClip("IMG_7643.MOV", 9.0, 3.5), 7.6, stagger(3.7, 0.5, [
        ("Motor", (0.56, 0.255), [(0.50, 0.25)]),
        ("Wiring + board", (0.22, 0.23), [(0.30, 0.25)]),
        ("Adjustable wrench", (0.78, 0.33), [(0.685, 0.40)]),
        ("Front housings", (0.30, 0.76), [(0.38, 0.55)]),
        ("Screwdriver", (0.76, 0.76), [(0.68, 0.82)])])))
    # 7. cover off
    S.append((Photo(src(P["cover"])), 5.2, [caption("Cover off")] + stagger(0.6, 0.5, [
        ("Impellers (x2)", (0.55, 0.235), [(0.5, 0.27), (0.73, 0.3)]),
        ("Front housing", (0.84, 0.30), [(0.86, 0.25)]),
        ("Rear housing + grille", (0.24, 0.30), [(0.3, 0.5)]),
        ("Carry handle", (0.25, 0.80), [(0.3, 0.66)]),
        ("Expandable side panel", (0.66, 0.80), [(0.8, 0.65)])])))
    # 8. inside the front housing
    S.append((Photo(src(P["board_in"])), 5.6, [caption("Inside the front housing")] + stagger(0.6, 0.45, [
        ("Impellers", (0.55, 0.30), [(0.33, 0.38), (0.27, 0.73)]),
        ("Control board", (0.17, 0.47), [(0.25, 0.54)]),
        ("Spiral grille", (0.60, 0.50), [(0.45, 0.62)]),
        ("Side panel", (0.82, 0.22), [(0.8, 0.25)]),
        ("Screwdriver", (0.82, 0.45), [(0.75, 0.6)]),
        ("Power cord", (0.52, 0.78), [(0.62, 0.72)]),
        ("Marker", (0.86, 0.79), [(0.7, 0.78)])])))
    # 9. motors + board out
    S.append((Clip("IMG_7364.mov", 0.0, 4.5), 8.2, stagger(4.6, 0.5, [
        ("Motors (x2)", (0.50, 0.30), [(0.12, 0.42), (0.86, 0.43)]),
        ("Front housing", (0.78, 0.205), [(0.88, 0.13)]),
        ("Wiring", (0.16, 0.56), [(0.30, 0.58)]),
        ("Control board (PCB)", (0.45, 0.80), [(0.46, 0.66)]),
        ("Impeller blade", (0.78, 0.70), [(0.86, 0.58)])])))
    # 10. board close-up
    S.append((Photo(src("IMG_7374.jpeg"), fit=1.5), 3.6, [caption("The control board")] + stagger(0.6, 0.5, [
        ("Control board (PCB)", (0.62, 0.72), [(0.47, 0.6)]),
        ("Wires to the motors", (0.30, 0.30), [(0.27, 0.57)])])))
    # 11. motors apart: pan along the row of parts
    sh = Photo(src("IMG_7373.jpeg"), fit=1.78, zoom=(1.0, 1.0), cx=(0.285, 0.53))
    S.append((sh, 8.0, pan_labels(sh, 8.0, [
        ("End cover", (0.087, 0.54), 0.085), ("Stator\n(copper coils)", (0.18, 0.51), 0.17),
        ("Rotor + shaft", (0.268, 0.50), 0.085), ("Impeller", (0.204, 0.415), -0.08),
        ("End cover\n+ bearing", (0.402, 0.50), 0.17), ("Stator", (0.524, 0.51), 0.085),
        ("Impeller", (0.605, 0.415), -0.08), ("Rotor + shaft", (0.725, 0.48), 0.17)])))
    # 12-13. the blade
    S.append((Photo(src("IMG_7432.jpeg")), 4.6, stagger(0.8, 0.5, [
        ("Calipers", (0.22, 0.20), [(0.1, 0.3)]),
        ("Hub", (0.72, 0.30), [(0.43, 0.38)]),
        ("Blade", (0.76, 0.50), [(0.4, 0.55)]),
        ("Steel rule", (0.62, 0.66), [(0.4, 0.65)])])))
    S.append((Photo(src("IMG_7433.jpeg")), 4.0, stagger(0.8, 0.5, [
        ("Hub", (0.80, 0.25), [(0.53, 0.27)])])))
    S.append((Photo(os.path.join(ROOT, "photos", "07.png")), 3.0, []))
    # 14. team
    g, tw = 24, (W - 3 * 24) // 2
    team = ImageOps.exif_transpose(Image.open(src(P["unscrew"]))).convert("RGB").rotate(90, expand=True)
    S.append((Collage([(team, (g, 230, W - 2 * g, 590)),
                       (grab("IMG_7643.MOV", 10), (g, 230 + 590 + g, tw, 520)),
                       (grab("IMG_7364.mov", 1.0), (2 * g + tw, 230 + 590 + g, tw, 520)),
                       (Image.open(os.path.join(ROOT, "photos", "01.png")).convert("RGB"), (g, 230 + 590 + 520 + 2 * g, tw, 520)),
                       (Image.open(os.path.join(ROOT, "photos", "07.png")).convert("RGB"), (2 * g + tw, 230 + 590 + 520 + 2 * g, tw, 520))]),
              4.2, [Pop("Teardown by the whole team", (0.5, 0.06), 0.15, 99, size=50, style="Bold", fill=(255, 214, 10))]))
    # 15. credit
    S.append((Card(), 3.4, [Pop("Thanks for watching", (0.5, 0.44), 0.1, 99, size=64, style="Bold"),
                            Pop("\n".join(CREDIT), (0.5, 0.58), 0.3, 99, size=30, style="Regular", fill=(14, 16, 22),
                                ink=(200, 204, 212))]))
    return S


def layout_problems(shot, pops, t):
    """pills off the frame or overlapping, and leader lines that cross each other or run under another pill"""
    rects, segs, out = [], [], []
    for k, p in enumerate(pops):
        if t < p.t0 or t > p.t1:
            continue
        cx, cy = p.centre(t, shot); w, h = p.im.width - 8, p.im.height - 8
        rects.append((k, (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)))
        segs += [(k, (cx, cy), shot.xy(u, v, t)) for u, v in p.targets]
    txt = lambda k: pops[k].lines if hasattr(pops[k], "lines") else k
    for k, (x0, y0, x1, y1) in rects:
        if x0 < 6 or y0 < 6 or x1 > W - 6 or y1 > H - 6:
            out.append(f"pill {k} off the frame")
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i][1], rects[j][1]
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                out.append(f"pills {rects[i][0]} and {rects[j][0]} overlap")

    def cross(p1, p2, p3, p4):
        d = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return d(p1, p2, p3) * d(p1, p2, p4) < 0 and d(p3, p4, p1) * d(p3, p4, p2) < 0
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            if segs[i][0] != segs[j][0] and cross(segs[i][1], segs[i][2], segs[j][1], segs[j][2]):
                out.append(f"lines of {segs[i][0]} and {segs[j][0]} cross")
    for k, a, b in segs:
        for kk, (x0, y0, x1, y1) in rects:
            if kk == k:
                continue
            for s_ in np.linspace(0.02, 1, 60):
                x, y = a[0] + (b[0] - a[0]) * s_, a[1] + (b[1] - a[1]) * s_
                if x0 < x < x1 and y0 < y < y1:
                    out.append(f"line of {k} runs under pill {kk}"); break
    return out


def render(check=False):
    S = cut()
    if check:
        os.makedirs(CHECK, exist_ok=True)
        for k, (shot, dur, pops) in enumerate(S):
            fr = None
            for fr in shot.frames(dur):
                pass
            t = dur - 0.05
            for p in pops:
                fr = p.draw(fr, t, shot)
            for tt in sorted({dur / 2, t}):
                for msg in layout_problems(shot, pops, tt):
                    print(f"  shot {k} t={tt:.1f}: {msg}")
            Image.fromarray(fr).resize((W // 2, H // 2), Image.LANCZOS).save(os.path.join(CHECK, f"s{k:02d}.jpg"), quality=88)
            print("check", k, flush=True)
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    silent = OUT.replace(".mp4", "_silent.mp4")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "6M", "-bufsize", "12M",
                            "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    tail, total = [], 0
    for k, (shot, dur, pops) in enumerate(S):
        n, new_tail, last_seg = int(round(dur * FPS)), [], k == len(S) - 1
        for i, fr in enumerate(shot.frames(dur)):
            t = i / FPS
            for p in pops:
                fr = p.draw(fr, t, shot)
            if i < len(tail):
                a = (i + 1) / (len(tail) + 1)
                fr = (tail[i].astype(np.float32) * (1 - a) + fr.astype(np.float32) * a).astype(np.uint8)
            if not last_seg and i >= n - XF:
                new_tail.append(fr); continue
            enc.stdin.write(np.ascontiguousarray(fr).tobytes()); total += 1
        tail = new_tail
        print(f"shot {k + 1}/{len(S)}, {total / FPS:.1f} s", flush=True)
    enc.stdin.close(); enc.wait()
    secs = total / FPS
    # music: from the top, faded in and out, loudness-normalised for phones
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", MUSIC, "-filter_complex",
                    f"[1:a]atrim=0:{secs:.2f},afade=t=in:d=0.4,afade=t=out:st={secs - 2.5:.2f}:d=2.5,"
                    f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    "-movflags", "+faststart", OUT], check=True)
    os.remove(silent)
    print("wrote", OUT, f"{secs:.1f} s, {os.path.getsize(OUT) / 1e6:.1f} MB")


if __name__ == "__main__":
    render(check="--check" in sys.argv)
