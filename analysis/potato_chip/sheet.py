"""One sheet of the four blade renders with short labels  ->  deliverables/potato_chip/blade_views.png"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
D = os.path.join(ROOT, "deliverables", "potato_chip")
F = lambda s, z: ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{s}.otf", z)
VIEWS = [("hero", "One blade"), ("tip", "Looking in from the tip"), ("edge", "From the leading edge"), ("fan", "Where it sits on the fan")]
CW, CH = 1500, 1000


def crop(im, pad=60):
    a = np.asarray(im.convert("L")); ys, xs = np.where(a < 250)
    return im.crop((max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, im.width), min(ys.max() + pad, im.height)))


sheet = Image.new("RGB", (2 * CW, 2 * CH + 170), "white"); d = ImageDraw.Draw(sheet)
d.text((60, 40), "The blade's “potato chip” shape", font=F("Bold", 64), fill=(29, 35, 48))
d.text((60, 118), "Blue lines: where we sawed the blade into seven strips", font=F("Regular", 38), fill=(85, 85, 85))
for i, (v, lab) in enumerate(VIEWS):
    im = crop(Image.open(os.path.join(D, f"{v}.png")).convert("RGB")); im.thumbnail((CW - 80, CH - 130), Image.LANCZOS)
    x0, y0 = (i % 2) * CW, 170 + (i // 2) * CH
    sheet.paste(im, (x0 + (CW - im.width) // 2, y0 + 90 + (CH - 90 - im.height) // 2))
    d.text((x0 + 60, y0 + 30), lab, font=F("SemiBold", 44), fill=(29, 35, 48))
sheet.save(os.path.join(D, "blade_views.png")); print("wrote", sheet.size)
