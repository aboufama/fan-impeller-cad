"""Caption-free export of the blade-slice streamline animation (analysis/dissect/section_flow.py), with editable layers.

  python3 analysis/dissect/section_flow_export.py [other|real] [seconds]   ->  work/dissect/export/<dir>_direction/

  other = the run the original clip was made from (ring_ccw_h077: clockwise seen from the motor side)
  real  = the way the real fan turns (ring_cw_h077: counter-clockwise seen from the motor side)

The real-direction field and blade are turned 180 degrees about the x axis, (x, y, z) -> (x, -y, -z), a plain rotation of
the whole scene.  Then both directions are drawn the same way: air goes down the page and the blade moves to the right.

Outputs per direction (30 fps):
  composed_no_captions.mp4      1080 x 1920, the original layout with no labels and no legend
  panel_r55mm.mp4, panel_r75mm.mp4                 each slice on its own, 2000 x 1276 (16.8 px per mm)
  panel_r55mm_background.png, ..._r75mm_...        the speed colours with the blades, no streaks, 2000 x 1276
  panel_r55mm_streaks.mp4, ..._r75mm_...           the streaks alone, white on black (use as a luma matte / screen)
  panel_r55mm_particles.npz, ..._r75mm_...         every particle per frame: x_mm, z_mm (as drawn), alpha
  panel_r55mm_flow.npz, ..._r75mm_...              the slice field the particles follow: Wt, Wz (m/s), blade mask, outline
"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import section_flow as sf

WHICH = "real" if "real" in sys.argv[1:] else "other"
SECS = next((float(a) for a in sys.argv[1:] if a.replace(".", "").isdigit()), 9.5)
OUT = os.path.join(ROOT, "work", "dissect", "export", f"{WHICH}_direction")
CW_GRID = os.path.join(ROOT, "analysis", "blade_flow", "work", "ring_cw_h077", "grid.vtu")
CW_FIELD = os.path.join(ROOT, "analysis", "blade_flow", "work", "ring_cw_h077", "field_cu.npz")
FPS = sf.FPS
if WHICH == "real":
    # the turned blade row spans z = +2 .. +33 mm instead of -33 .. -2 mm: move the window with it (same margins)
    sf.Z0, sf.Z1 = sf.Z0 + 35.0, sf.Z1 + 35.0


def real_field():
    """cell centres and velocity of the real-direction run, cached"""
    if not os.path.exists(CW_FIELD):
        import vtk
        from vtk.util.numpy_support import vtk_to_numpy as v2n
        r = vtk.vtkXMLUnstructuredGridReader(); r.SetFileName(CW_GRID); r.Update(); g = r.GetOutput()
        cc = vtk.vtkCellCenters(); cc.SetInputData(g); cc.Update()
        np.savez(CW_FIELD, C=v2n(cc.GetOutput().GetPoints().GetData()).astype(np.float64),
                 U=v2n(g.GetCellData().GetArray("U")).astype(np.float64))
    F = np.load(CW_FIELD); return F["C"].copy(), F["U"].copy()


def load():
    blades, C, U = sf.load_field()                 # imports flowviz/sections.py (blade mesh) and the other-direction field
    if WHICH == "real":
        import sections
        C, U = real_field()
        flip = np.array([1.0, -1.0, -1.0])         # 180 deg about x: the real run then turns like the other one
        C = C * flip; U = U * flip
        sections.bp = sections.bp * flip           # blade mesh used by sections.blades()
    return blades, C, U


def encoder(path, w, h, pix="rgb24", crf=16):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", pix, "-s", f"{w}x{h}", "-r", str(FPS),
                             "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
                             "-movflags", "+faststart", path], stdin=subprocess.PIPE)


def main():
    os.makedirs(OUT, exist_ok=True)
    blades, C, U = load(); tree = cKDTree(C)
    rng = np.random.default_rng(7)
    ph = int((sf.Z1 - sf.Z0) * sf.PX)
    pw2, ph2 = int(1000 * sf.SS), int((sf.Z1 - sf.Z0) * sf.PX * sf.SS)
    n = int(round(SECS * FPS))
    base = Image.new("RGB", (sf.W, sf.H), "white")
    panels = []
    for r, lab, top in sf.PANELS:
        F = sf.panel_field(r, blades, tree, U)
        x0 = F["outline"][:, 0].min() - 0.35 * F["per"]
        bg, _ = sf.background(F, x0)
        tag = f"r{r * 1e3:.0f}mm"
        bg.save(os.path.join(OUT, f"panel_{tag}_background.png"))
        np.savez_compressed(os.path.join(OUT, f"panel_{tag}_flow.npz"), x_mm=F["xs"].astype(np.float32), z_mm=F["zs"].astype(np.float32),
                            Wt=F["wt"].astype(np.float32), Wz=F["wz"].astype(np.float32), blade=F["solid"],
                            outline_mm=F["outline"].astype(np.float32), period_mm=F["per"], radius_m=r, x0_mm=x0,
                            note=np.array("one blade period, x = r*theta (mm), z up (mm); Wt, Wz = air velocity relative to the "
                                          "blade (m/s); the panels show x0_mm .. x0_mm + %.2f mm, z %g .. %g mm"
                                          % (sf.PANEL_W_MM, sf.Z0, sf.Z1)))
        m = Image.new("L", (1000, ph), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, 999, ph - 1), 26, fill=255)
        panels.append(dict(F=F, P=sf.Particles(F, x0, sf.NPART, rng), bg=bg, mask=m, top=top, tag=tag,
                           enc=encoder(os.path.join(OUT, f"panel_{tag}.mp4"), pw2, ph2),
                           mat=encoder(os.path.join(OUT, f"panel_{tag}_streaks.mp4"), pw2, ph2, pix="gray"),
                           pos=np.zeros((n, sf.NPART, 2), np.float32), alpha=np.zeros((n, sf.NPART), np.float32)))
        print(f"{WHICH}: r = {r * 1e3:.0f} mm, max speed {np.hypot(F['wt'], F['wz'])[~F['solid']].max():.1f} m/s", flush=True)
    comp = encoder(os.path.join(OUT, "composed_no_captions.mp4"), sf.W, sf.H, crf=14)
    white = Image.new("RGB", (pw2, ph2), (255, 255, 255))
    for _ in range(45):                                          # settle the trails, as in the original
        for p in panels:
            p["P"].step(1 / FPS)
    for f in range(n):
        fr = base.copy()
        for p in panels:
            P, bg = p["P"], p["bg"]
            layer = Image.new("L", bg.size, 0); d = ImageDraw.Draw(layer)
            a = P.alpha()
            for i in range(len(a)):
                h = P.hist[:, i]; ok = ~np.isnan(h[:, 0])
                if ok.sum() < 2 or a[i] <= 0.02:
                    continue
                pts = [((x - P.x0) * sf.PX * sf.SS, (sf.Z1 - z) * sf.PX * sf.SS) for x, z in h[ok]]
                mm = len(pts)
                for c0 in range(mm - 1, 0, -3):
                    seg = pts[max(c0 - 3, 0):c0 + 1][::-1]
                    v = int(255 * a[i] * (1 - c0 / (mm + 1)) ** 1.2)
                    if len(seg) >= 2 and v > 6:
                        d.line(seg, fill=v, width=int(2.4 * sf.SS), joint="curve")
            img = Image.composite(white, bg, layer)
            p["enc"].stdin.write(img.tobytes()); p["mat"].stdin.write(layer.tobytes())
            p["pos"][f] = P.p; p["alpha"][f] = a
            fr.paste(img.resize((1000, ph), Image.LANCZOS), (40, p["top"]), p["mask"])
            P.step(1 / FPS)
        comp.stdin.write(fr.tobytes())
        if f % 60 == 0:
            print(f"{WHICH}: frame {f} / {n}", flush=True)
    for e in [comp] + [p[k] for p in panels for k in ("enc", "mat")]:
        e.stdin.close(); e.wait()
    for p in panels:
        np.savez_compressed(os.path.join(OUT, f"panel_{p['tag']}_particles.npz"), x_mm=p["pos"][..., 0], z_mm=p["pos"][..., 1],
                            alpha=p["alpha"], x0_mm=p["P"].x0, px_per_mm=sf.PX * sf.SS, fps=FPS, slow_motion=sf.SLOW,
                            note=np.array("particle positions per frame (frame, particle), mm as drawn: pixel x = (x_mm - x0_mm) "
                                          "* px_per_mm, pixel y = (%g - z_mm) * px_per_mm in the 2000 px panel; a jump = "
                                          "the particle was respawned; alpha = fade in/out" % sf.Z1))
    g = (sf.CMAP(np.linspace(0, 1, 1040))[:, :3] * 255).astype(np.uint8)
    Image.fromarray(np.repeat(g[None], 40, 0)).save(os.path.join(OUT, "colour_scale_0_to_14_ms.png"))
    print("done", WHICH, n)


if __name__ == "__main__":
    main()
