"""Dissection video: the user's clips and photos of the teardown, then the rendered ending (record_end.js).

python3 analysis/dissect/compose.py  ->  deliverables/dissection/fan_dissection.mp4   (1080 x 1920, 30 fps)
Sources: work/dissect/src/Photos (the uploaded zip), ending frames in work/dissect/end/e%04d.jpg.
"""
import os, subprocess
import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "work", "dissect", "src", "Photos")
END = os.path.join(ROOT, "work", "dissect", "end")
SECTION = os.path.join(ROOT, "work", "dissect", "section")
OUT = os.path.join(ROOT, "deliverables", "dissection", "fan_dissection.mp4")
W, H, FPS, XF = 1080, 1920, 30, 15          # crossfade 0.5 s


def font(style, size):
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{style}.otf", size)


# ---------------------------------------------------------------- sources
def video(name, start, dur, speed=1.0):
    """frames of a clip, rotated upright, filling 1080 x 1920"""
    vf = f"setpts=(PTS-STARTPTS)/{speed},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur * speed), "-i", os.path.join(SRC, name),
           "-vf", vf, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n, got, last = int(round(dur * FPS)), 0, None
    while got < n:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        last = np.frombuffer(b, np.uint8).reshape(H, W, 3); got += 1; yield last
    p.stdout.close(); p.wait()
    while got < n and last is not None:         # clip ran short: hold the last frame
        got += 1; yield last


def video_fit(name, start, dur, speed=1.0, fg_w=1352):
    """landscape clip shown across the full width (fg_w wide, cropped to 1080) over a blurred, darkened copy of itself"""
    fc = (f"[0:v]setpts=(PTS-STARTPTS)/{speed},fps={FPS},split[a][b];"
          f"[a]scale={W // 4}:{H // 4}:force_original_aspect_ratio=increase,crop={W // 4}:{H // 4},boxblur=12:2,"
          f"eq=brightness=-0.16:saturation=0.85,scale={W}:{H}[bg];"
          f"[b]scale={fg_w}:-2,crop={W}:ih[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur * speed), "-i", os.path.join(SRC, name),
           "-filter_complex", fc, "-an", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n, got, last = int(round(dur * FPS)), 0, None
    while got < n:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        last = np.frombuffer(b, np.uint8).reshape(H, W, 3); got += 1; yield last
    p.stdout.close(); p.wait()
    while got < n and last is not None:
        got += 1; yield last


def still(name, dur, rotate=0, zoom=(1.0, 1.06)):
    """photo fitted inside the frame over a blurred, darkened copy of itself, slow push-in"""
    im = ImageOps.exif_transpose(Image.open(os.path.join(SRC, name))).convert("RGB")
    if rotate:
        im = im.rotate(rotate, expand=True)
    S = 1.08
    BW, BH = int(W * S), int(H * S)
    bg = ImageOps.fit(im, (BW // 4, BH // 4)).filter(ImageFilter.GaussianBlur(14)).resize((BW, BH))
    bg = Image.blend(bg, Image.new("RGB", bg.size, (12, 14, 20)), 0.55)
    fg = im.copy(); fg.thumbnail((BW, BH), Image.LANCZOS)
    if fg.width < BW and fg.height < BH:
        k = min(BW / fg.width, BH / fg.height); fg = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    bg.paste(fg, ((BW - fg.width) // 2, (BH - fg.height) // 2))
    n = int(round(dur * FPS))
    for i in range(n):
        z = zoom[0] + (zoom[1] - zoom[0]) * (i / max(n - 1, 1))
        cw, ch = BW / z, BH / z
        x0, y0 = (BW - cw) / 2, (BH - ch) / 2
        yield np.asarray(bg.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)))


def ending(dur, start=0.0):
    n, i0 = int(round(dur * FPS)), int(round(start * FPS))
    for i in range(i0, i0 + n):
        yield np.asarray(Image.open(os.path.join(END, f"e{i:04d}.jpg")).convert("RGB"))


def section(dur):
    """the slice through the blades (section_flow.py), work/dissect/section/s%04d.jpg"""
    for i in range(int(round(dur * FPS))):
        yield np.asarray(Image.open(os.path.join(SECTION, f"s{i:04d}.jpg")).convert("RGB"))


# ---------------------------------------------------------------- captions
def pill(lines, sizes, styles, pad=(34, 22), gap=10, alpha=170):
    fs = [font(s, z) for s, z in zip(styles, sizes)]
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    boxes = [d0.textbbox((0, 0), t, font=f) for t, f in zip(lines, fs)]
    tw = max(b[2] - b[0] for b in boxes); th = sum(b[3] - b[1] for b in boxes) + gap * (len(lines) - 1)
    im = Image.new("RGBA", (tw + 2 * pad[0], th + 2 * pad[1]), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), 22, fill=(10, 12, 18, alpha))
    y = pad[1]
    for t, f, b in zip(lines, fs, boxes):
        d.text((pad[0] - b[0], y - b[1]), t, font=f, fill=(255, 255, 255, 255)); y += b[3] - b[1] + gap
    return im


def say(text, size=48, maxw=940):
    """one caption, wrapped to fit the frame"""
    f, words, lines = font("SemiBold", size), text.split(), [""]
    for w in words:
        t = (lines[-1] + " " + w).strip()
        if f.getlength(t) > maxw and lines[-1]:
            lines.append(w)
        else:
            lines[-1] = t
    return pill(lines, [size] * len(lines), ["SemiBold"] * len(lines))


class Cap:
    """caption image shown from t0 to t1 (seconds within its segment), centred at y (fraction of height)"""
    def __init__(self, im, t0, t1, y=0.80):
        self.im, self.t0, self.t1, self.y = im, t0, t1, y
        a = np.asarray(im).astype(np.float32) / 255.0
        self.rgb, self.a = a[..., :3] * 255.0, a[..., 3:]
        self.x = (W - im.width) // 2; self.top = int(H * y - im.height / 2)

    def draw(self, fr, t):
        k = min(1.0, max(0.0, (t - self.t0) / 0.35), max(0.0, (self.t1 - t) / 0.35))
        if k <= 0:
            return fr
        h, w = self.im.height, self.im.width
        sl = fr[self.top:self.top + h, self.x:self.x + w].astype(np.float32)
        a = self.a * k
        fr[self.top:self.top + h, self.x:self.x + w] = (sl * (1 - a) + self.rgb * a).astype(np.uint8)
        return fr


# ---------------------------------------------------------------- the cut
P = {k: v for k, v in [
    ("unscrew", "2AA4DC7F-58D4-4986-8373-A14C33C17617_1_106_c.jpeg"), ("bench", "94EE08FA-0635-475B-BB76-8CDB4CB94CD8_1_105_c.jpeg"),
    ("cover", "952D7037-D848-4CA0-A682-03220B561970_1_105_c.jpeg"), ("board_in", "545B87C9-F28B-4A48-87EF-3F08C7BE5F93_1_105_c.jpeg")]}
SEG = [  # (frames generator factory, duration s, captions)
    (lambda: video("Fan Stationary.mov", 0.2, 8.5), 8.5,
     [Cap(say("We took apart a twin window fan", 56), 0.4, 4.2, 0.12), Cap(say("Here it is before we opened it up"), 0.6, 8.2)]),
    (lambda: video("Fan Running.mov", 0.2, 9.5), 9.5, [Cap(say("And here it is running"), 0.6, 9.2)]),
    (lambda: video("Fan Stationary More In Depth.mov", 0.0, 14.2, 1.7), 14.2, [Cap(say("Looking in through the grille"), 0.6, 13.9)]),
    (lambda: video_fit("IMG_7643.MOV", 4.1, 8.9), 8.9, [Cap(say("Time to take it apart"), 0.5, 4.6)]),
    (lambda: still(P["bench"], 3.6), 3.6, [Cap(say("We laid it flat to get the case open"), 0.5, 3.3)]),
    (lambda: still(P["cover"], 3.6), 3.6, [Cap(say("With the cover off you can see both impellers"), 0.5, 3.3)]),
    (lambda: still(P["board_in"], 3.6), 3.6, [Cap(say("The control board and wiring sit right in the case"), 0.5, 3.3)]),
    (lambda: video("IMG_7364.mov", 0.0, 5.5), 5.5, [Cap(say("We pulled out the motors and the control board"), 0.5, 5.2)]),
    (lambda: still("IMG_7374.jpeg", 3.6), 3.6, [Cap(say("Here's the control board up close"), 0.5, 3.3)]),
    (lambda: still("IMG_7373.jpeg", 3.6), 3.6, [Cap(say("Everything apart: the motors and impellers"), 0.5, 3.3)]),
    (lambda: still("IMG_7432.jpeg", 3.8), 3.8, [Cap(say("We marked one blade where we'd cut it"), 0.5, 3.5)]),
    (lambda: still("IMG_7433.jpeg", 4.0), 4.0, [Cap(say("Then we sawed it into seven strips"), 0.5, 3.7)]),
    (lambda: ending(17.0), 17.0, [
        Cap(say("We built a CAD model and lined it up with the photo"), 0.8, 4.2),
        Cap(say("Then we spun it up in a flow simulation"), 10.2, 16.6),
        Cap(pill(["1250 rpm in OpenFOAM, slowed down 83 times.", "The lines show the air the way the blades see it."], [34, 34], ["Regular", "Regular"]), 10.6, 16.6, 0.89)]),
    (lambda: section(9.5), 9.5, [
        Cap(say("Here's a slice through the blades, laid out flat"), 0.5, 4.6, 0.065),
        Cap(say("Each blade bends the air as it goes by, and that's what pushes it through the fan"), 4.9, 9.2, 0.065)]),
    (lambda: ending(5.2, 16.9), 5.2, [
        Cap(pill(["This isn't AI-generated.", "The clips and photos are ours, the model is our CAD",
                  "rendered in three.js, and the airflow is from OpenFOAM."], [40, 32, 32], ["SemiBold", "Regular", "Regular"]),
            0.3, 5.6, 0.84)]),
]


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-maxrate", "4M", "-bufsize", "8M", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT],
                           stdin=subprocess.PIPE)
    tail, total = [], 0                         # tail: last XF frames of the previous segment, held back for the crossfade
    for k, (make, dur, caps) in enumerate(SEG):
        n, new_tail, last_seg = int(round(dur * FPS)), [], k == len(SEG) - 1
        for i, fr in enumerate(make()):
            fr = np.array(fr, copy=True)
            for c in caps:
                c.draw(fr, i / FPS)
            if i < len(tail):
                a = (i + 1) / (len(tail) + 1)
                fr = (tail[i].astype(np.float32) * (1 - a) + fr.astype(np.float32) * a).astype(np.uint8)
            if not last_seg and i >= n - XF:
                new_tail.append(fr); continue
            enc.stdin.write(fr.tobytes()); total += 1
        tail = new_tail
        print(f"segment {k + 1}/{len(SEG)} done, {total / FPS:.1f} s written", flush=True)
    enc.stdin.close(); enc.wait()
    print("wrote", OUT, f"{total / FPS:.1f} s")


if __name__ == "__main__":
    main()
