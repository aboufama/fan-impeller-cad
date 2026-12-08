"""Video segment: the air flowing past the blades on two slices (cylinders at r = 55 and 75 mm, unrolled flat),
as the blade sees it, animated.  Same flow simulation and colours as deliverables/airflow/flow_over_blades.png.

  python3 analysis/dissect/section_flow.py [seconds] [--test]  ->  work/dissect/section/s%04d.jpg (1080 x 1920, 30 fps)

Field: analysis/flowviz/work/field.npz (OpenFOAM run ring_ccw_h077, 1250 rpm), velocity relative to the blade
W = U - omega x r, averaged over the six blade passages (so the slice repeats exactly every 60 degrees).
White streaks are particles carried by W, slowed down SLOW times.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, binary_dilation

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FV = os.path.join(ROOT, "analysis", "flowviz")
sys.path.insert(0, FV)
OUT = os.path.join(ROOT, "work", "dissect", "section")
W, H, FPS, SS = 1080, 1920, 30, 2
OMEGA = 130.899694
SLOW = 420.0                                     # slow motion factor
RAMP = ['#0f4a96', '#1b64be', '#257de0', '#519ced', '#84b9f3', '#b6d5f8', '#cce3fd']
CMAP = LinearSegmentedColormap.from_list('speed', RAMP[:5])          # stop at a mid blue so the white streaks stay visible
VMAX = 14.0
PX = 8.4                                         # pixels per mm
PANEL_W_MM = 1000 / PX
Z0, Z1 = -58.0, 18.0                             # mm, slice window along the axis
PANELS = [(0.055, "Near the hub", 236), (0.075, "Middle of the blade", 936)]   # radius, label, top y (px)
NPART = 620
TRAIL = 15


def font(s, z):
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{s}.otf", z)


def load_field():
    cwd = os.getcwd(); os.chdir(os.path.join(FV, "work"))
    try:
        from sections import blades
        F = np.load("field.npz"); C, U = F["C"], F["U"]
    finally:
        os.chdir(cwd)
    return blades, C, U


def outline(tt, zz, r):
    """chain the cut segments of one blade into its closed outline (x = r*theta in mm, z in mm); from flowviz/blade_cuts.py"""
    A = np.c_[r * tt[:, 0], zz[:, 0]] * 1e3; B = np.c_[r * tt[:, 1], zz[:, 1]] * 1e3
    pts = np.r_[A, B]; n = len(A); tr = cKDTree(pts)
    mate = np.full(2 * n, -1)
    d, i = tr.query(pts, k=2)
    for k in range(2 * n):
        mate[k] = i[k, 1] if i[k, 0] == k else i[k, 0]
    other = lambda k: (k + n) % (2 * n)
    loop = [0]; cur = other(0); guard = 0
    while guard < 4 * n:
        loop.append(cur); nxt = mate[cur]
        if nxt == 0 or nxt == -1:
            break
        cur = other(nxt); guard += 1
        if cur == 0:
            break
    return pts[loop]


def panel_field(r, blades, tree, U, dmm=0.25):
    """phase-averaged (wt, wz) on one blade period: x = r*theta in mm (0 .. period), z in mm"""
    per = 2 * np.pi * r / 6 * 1e3
    xs = np.arange(0, per, dmm); zs = np.arange(Z0 - 6, Z1 + 6, dmm)
    X, Zg = np.meshgrid(xs, zs)
    wt = np.zeros(X.shape); wz = np.zeros(X.shape)
    for k in range(6):
        th = X / 1e3 / r + k * np.pi / 3
        P = np.c_[r * np.cos(th.ravel()), r * np.sin(th.ravel()), Zg.ravel() / 1e3]
        d, i = tree.query(P, k=4); w = 1 / np.maximum(d, 1e-9) ** 2; w /= w.sum(1, keepdims=True)
        u = (U[i] * w[..., None]).sum(1)
        t = th.ravel()
        wt += (-u[:, 0] * np.sin(t) + u[:, 1] * np.cos(t) - OMEGA * r).reshape(X.shape)
        wz += u[:, 2].reshape(X.shape)
    wt /= 6; wz /= 6
    # blade outline (blade 0), moved into the period, kept with its neighbours for drawing
    tt, zb = blades(r)[0]
    o = outline(tt, zb, r)                         # mm, x = r*theta
    o[:, 0] -= np.floor(o[:, 0].min() / per) * per
    solid = np.zeros(X.shape, bool)
    for sh in (-per, 0, per):
        solid |= Path(o + [sh, 0]).contains_points(np.c_[X.ravel(), Zg.ravel()]).reshape(X.shape)
    return dict(per=per, xs=xs, zs=zs, dmm=dmm, wt=wt, wz=wz, solid=solid, outline=o)


def sample(F, x, z):
    """bilinear (wt, wz) at points (x mm, any value: wrapped into the period; z mm)"""
    i = (z - F["zs"][0]) / F["dmm"]; j = np.mod(x, F["per"]) / F["dmm"]
    return (map_coordinates(F["wt"], [i, j], order=1, mode="wrap"), map_coordinates(F["wz"], [i, j], order=1, mode="nearest"),
            map_coordinates(F["solid"].astype(float), [i, j], order=0, mode="wrap") > 0.5)


def background(F, x0):
    """speed image of one panel (PANEL_W x PANEL_H px) with the blades drawn on it, at supersampling SS"""
    pw, ph = int(1000 * SS), int((Z1 - Z0) * PX * SS)
    xx = x0 + (np.arange(pw) + 0.5) / (PX * SS); zz = Z1 - (np.arange(ph) + 0.5) / (PX * SS)
    XX, ZZ = np.meshgrid(xx, zz)
    wt, wz, solid = sample(F, XX.ravel(), ZZ.ravel())
    sp = np.hypot(wt, wz).reshape(XX.shape)
    rgb = (CMAP(np.clip(sp / VMAX, 0, 1))[..., :3] * 255).astype(np.uint8)
    im = Image.fromarray(rgb)
    d = ImageDraw.Draw(im)
    o = F["outline"]
    for k in range(-3, 4):
        pts = [((x + k * F["per"] - x0) * PX * SS, (Z1 - z) * PX * SS) for x, z in o]
        d.polygon(pts, fill=(201, 206, 214), outline=(29, 35, 48), width=int(1.6 * SS))
    return im, solid.reshape(XX.shape)


class Particles:
    def __init__(self, F, x0, n, rng):
        self.F, self.x0, self.rng = F, x0, rng
        self.p = np.zeros((n, 2)); self.age = np.zeros(n); self.life = np.zeros(n)
        self.hist = np.full((TRAIL, n, 2), np.nan)
        for i in range(n):
            self.spawn(i, warm=True)

    def spawn(self, i, warm=False):
        while True:
            x = self.x0 + self.rng.uniform(-10, PANEL_W_MM + 25); z = self.rng.uniform(Z0 - 4, Z1 + 6)
            if not sample(self.F, np.array([x]), np.array([z]))[2][0]:
                break
        self.p[i] = (x, z); self.life[i] = self.rng.uniform(1.6, 3.4)
        self.age[i] = self.rng.uniform(0, self.life[i]) if warm else 0.0
        self.hist[:, i] = np.nan

    def step(self, dt):
        """dt in seconds of video; the air moves dt / SLOW seconds; positions in mm"""
        h = dt / SLOW * 1e3                          # m/s * s -> mm
        x, z = self.p[:, 0], self.p[:, 1]
        u1, v1, _ = sample(self.F, x, z)
        u2, v2, _ = sample(self.F, x + 0.5 * h * u1, z + 0.5 * h * v1)
        self.p[:, 0] += h * u2; self.p[:, 1] += h * v2
        self.age += dt
        _, _, inside = sample(self.F, self.p[:, 0], self.p[:, 1])
        out = (self.age > self.life) | inside | (self.p[:, 1] < Z0 - 8) | (self.p[:, 1] > Z1 + 10) | \
              (self.p[:, 0] < self.x0 - 15) | (self.p[:, 0] > self.x0 + PANEL_W_MM + 30)
        self.hist = np.roll(self.hist, 1, axis=0); self.hist[0] = self.p
        for i in np.where(out)[0]:
            self.spawn(i)

    def alpha(self):
        a = np.minimum(self.age / 0.4, 1.0) * np.minimum((self.life - self.age) / 0.4, 1.0)
        return np.clip(a, 0, 1)


def legend():
    im = Image.new("RGBA", (W, 150), (255, 255, 255, 0)); d = ImageDraw.Draw(im)
    bw, bh, x0, y0 = 520, 16, (W - 520) // 2, 58
    g = (CMAP(np.linspace(0, 1, bw))[:, :3] * 255).astype(np.uint8)
    im.paste(Image.fromarray(np.repeat(g[None], bh, 0)), (x0, y0))
    f = font("Medium", 30)
    d.text((x0 - 18, y0 + bh // 2), "slow", font=f, fill=(29, 35, 48, 255), anchor="rm")
    d.text((x0 + bw + 18, y0 + bh // 2), "fast", font=f, fill=(29, 35, 48, 255), anchor="lm")
    d.text((W // 2, y0 - 14), "speed of the air past the blade", font=font("Regular", 28), fill=(85, 85, 85, 255), anchor="md")
    return im


def chip(text, size=30):
    f = font("SemiBold", size); d0 = ImageDraw.Draw(Image.new("L", (1, 1))); b = d0.textbbox((0, 0), text, font=f)
    im = Image.new("RGBA", (b[2] - b[0] + 36, b[3] - b[1] + 22), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, im.width - 1, im.height - 1), 14, fill=(255, 255, 255, 225))
    d.text((18 - b[0], 11 - b[1]), text, font=f, fill=(29, 35, 48, 255))
    return im


def main():
    secs = float(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else 9.5
    test = "--test" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    blades, C, U = load_field(); tree = cKDTree(C)
    rng = np.random.default_rng(7)
    ph = int((Z1 - Z0) * PX)
    base = Image.new("RGB", (W, H), "white")
    masks, parts, bgs = [], [], []
    for r, lab, top in PANELS:
        F = panel_field(r, blades, tree, U)
        x0 = F["outline"][:, 0].min() - 0.35 * F["per"]          # window starts a little ahead of a blade
        bg, _ = background(F, x0)
        bgs.append(bg); parts.append(Particles(F, x0, NPART, rng))
        m = Image.new("L", (1000, ph), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 999, ph - 1), 26, fill=255)
        masks.append(m)
        print(f"r = {r * 1e3:.0f} mm: period {F['per']:.1f} mm, max speed {np.hypot(F['wt'], F['wz'])[~F['solid']].max():.1f} m/s", flush=True)
    lg = legend(); base.paste(lg, (0, 1610), lg)
    arrow = chip("blade moves  →", 28)
    labels = [chip(lab, 32) for _, lab, _ in PANELS]
    n = 3 if test else int(round(secs * FPS))
    for _ in range(45):                                          # settle the trails before the first frame
        for P in parts:
            P.step(1 / FPS)
    for f in range(n):
        fr = base.copy()
        for k, ((r, lab, top), P, bg) in enumerate(zip(PANELS, parts, bgs)):
            layer = Image.new("L", bg.size, 0); d = ImageDraw.Draw(layer)
            a = P.alpha()
            for i in range(len(a)):
                h = P.hist[:, i]
                ok = ~np.isnan(h[:, 0])
                if ok.sum() < 2 or a[i] <= 0.02:
                    continue
                pts = [((x - P.x0) * PX * SS, (Z1 - z) * PX * SS) for x, z in h[ok]]
                m = len(pts)
                for c0 in range(m - 1, 0, -3):                    # oldest chunk first, fading toward the tail
                    seg = pts[max(c0 - 3, 0):c0 + 1][::-1]
                    v = int(255 * a[i] * (1 - c0 / (m + 1)) ** 1.2)
                    if len(seg) >= 2 and v > 6:
                        d.line(seg, fill=v, width=int(2.4 * SS), joint="curve")
            img = Image.composite(Image.new("RGB", bg.size, (255, 255, 255)), bg, layer)
            img = img.resize((1000, ph), Image.LANCZOS)
            fr.paste(img, (40, top), masks[k])
            fr.paste(labels[k], (64, top + 22), labels[k])
            if k == 0:
                fr.paste(arrow, (40 + 1000 - arrow.width - 24, top + 22), arrow)
            P.step(1 / FPS)
        fr.save(os.path.join(OUT, f"s{f:04d}.jpg"), quality=93)
        if f % 30 == 0:
            print("frame", f, "/", n, flush=True)
    print("done", n)


if __name__ == "__main__":
    main()
