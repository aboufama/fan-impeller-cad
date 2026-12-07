#!/usr/bin/env python3
"""Caption strip for the bottom of the animation: the software used, and that it is not an AI-generated video."""
import os, sys
from PIL import Image, ImageDraw, ImageFont
import subprocess

W, H = 1080, 132
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work", "caption.png")


def font(style, size):
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{style}.otf", size)


img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
d.line([(40, 6), (W - 40, 6)], fill=(226, 229, 233), width=2)
lines = [
    ("Airflow simulated in OpenFOAM  ·  air paths traced with VTK  ·  strokes built in Python (NumPy, SciPy)", font("Regular", 18), (85, 90, 98)),
    ("Rendered with three.js (WebGL) in headless Chromium via Playwright  ·  encoded with ffmpeg", font("Regular", 18), (85, 90, 98)),
    ("Not an AI-generated video: every frame is a 3D render of the simulated airflow around the CAD model.", font("SemiBold", 19), (30, 33, 38)),
]
y = 22
for text, f, colour in lines:
    w = d.textlength(text, font=f)
    if w > W - 60:
        sys.exit(f"line too wide ({w:.0f} px): {text}")
    d.text(((W - w) / 2, y), text, font=f, fill=colour)
    y += 34
img.save(OUT)
print("wrote", OUT)
