"""Zip the caption-free streamline animation with its layers, data and source.

  python3 analysis/dissect/section_flow_export.py other
  python3 analysis/dissect/section_flow_export.py real
  python3 analysis/dissect/package_animation.py      ->  deliverables/streamline_animation.zip
"""
import io, os, zipfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EXP = os.path.join(ROOT, "work", "dissect", "export")
OUT = os.path.join(ROOT, "deliverables", "streamline_animation.zip")
EDIT = ["composed_no_captions.mp4", "panel_r55mm.mp4", "panel_r75mm.mp4", "panel_r55mm_background.png",
        "panel_r75mm_background.png", "panel_r55mm_streaks.mp4", "panel_r75mm_streaks.mp4", "colour_scale_0_to_14_ms.png"]
DATA = ["panel_r55mm_flow.npz", "panel_r75mm_flow.npz", "panel_r55mm_particles.npz", "panel_r75mm_particles.npz"]

README = """Streamline animation: air flowing past the fan blades, without captions
========================================================================

Two slices through the blade row, on cylinders at r = 55 mm (near the hub, top panel) and r = 75 mm (mid-blade,
bottom panel), unrolled flat and seen riding with the blade. White streaks are particles carried by the air relative to
the blade, slowed down 420 times. Colour = speed of the air past the blade, 0 to 14 m/s, dark blue = slow, light blue =
fast (colour_scale_0_to_14_ms.png). 9.5 s, 30 fps, H.264.

Both directions are drawn the same way: the air goes down the screen and the blade moves to the right.
  real_direction/    the way the real fan turns (counter-clockwise seen from the motor side). The sharp edge leads,
                     and the air separates behind the nose.
  other_direction/   the fan turning the other way. This is the flow in the original clip (blade_slice_flow.mp4).

In each direction folder
  composed_no_captions.mp4          1080 x 1920 portrait, both slices, the original layout with no text
  panel_r55mm.mp4, panel_r75mm.mp4  each slice on its own, 2000 x 1276 (16.8 px per mm), square corners
  panel_*_background.png            the speed colours with the blades, no streaks, same size as the panel
  panel_*_streaks.mp4               the streaks alone, white on black. Put it over the background with a Screen or
                                    Add blend (or use it as a luma matte) to get panel_*.mp4 back, or recolour it.
  colour_scale_0_to_14_ms.png       the colour bar, no text

raw/  the data the animation is made from
  <direction>/panel_*_flow.npz      the slice the particles follow: x_mm (around the circle, x = r*theta), z_mm (along
                                    the axis, up), Wt and Wz (air velocity relative to the blade, m/s), blade (mask),
                                    outline_mm (blade outline), period_mm (one blade spacing, the field repeats)
  <direction>/panel_*_particles.npz every streak particle in every frame: x_mm, z_mm (frame, particle) and alpha. Pixel
                                    in the 2000 px panel: x = (x_mm - x0_mm) * 16.8, y = (z_top - z_mm) * 16.8 with z_top
                                    = 18 mm (other direction) or 53 mm (real direction). A jump = a respawned particle.
  source/section_flow.py            the original animation script
  source/section_flow_export.py     this caption-free export (and the real direction)
  source/package_animation.py       makes this zip
  source/sections.py                cuts the blade surface on a cylinder (blade outlines)
  source/cfd_field_<direction>.npz  the flow simulation: C = cell centres (m), U = air velocity (m/s), one row per cell.
                                    OpenFOAM, 1250 rpm, one impeller in a 9 in opening in a wall (runs ring_cw_h077 =
                                    real, ring_ccw_h077 = other). The fan's own frame: +z = closed hub face.
  source/blade_mesh.npz             the blade surface the outlines are cut from: pts (m), tri

The real direction is drawn after turning the whole scene 180 degrees about the x axis, (x, y, z) -> (x, -y, -z), so that
it moves the same way on screen as the other one; that is a rotation, not a mirror, so the flow is unchanged.
To re-render: put the repository at the same commit, then run the three commands at the top of package_animation.py.
"""


def main():
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("README.txt", README)
        for d in ("real", "other"):
            src = os.path.join(EXP, f"{d}_direction")
            for f in EDIT:
                z.write(os.path.join(src, f), f"{d}_direction/{f}", compress_type=zipfile.ZIP_STORED if f.endswith(".mp4") else zipfile.ZIP_DEFLATED)
            for f in DATA:
                z.write(os.path.join(src, f), f"raw/{d}_direction/{f}")
        for f in ("analysis/dissect/section_flow.py", "analysis/dissect/section_flow_export.py",
                  "analysis/dissect/package_animation.py", "analysis/flowviz/sections.py"):
            z.write(os.path.join(ROOT, f), f"raw/source/{os.path.basename(f)}")
        F = np.load(os.path.join(ROOT, "analysis", "flowviz", "work", "field.npz"))
        G = np.load(os.path.join(ROOT, "analysis", "blade_flow", "work", "ring_cw_h077", "field_cu.npz"))
        P = np.load(os.path.join(ROOT, "analysis", "flowviz", "work", "patches.npz"))
        for name, arrs in (("cfd_field_other_direction.npz", dict(C=F["C"], U=F["U"])),
                           ("cfd_field_real_direction.npz", dict(C=G["C"], U=G["U"])),
                           ("blade_mesh.npz", dict(pts=P["rotorBlades_pts"], tri=P["rotorBlades_tri"]))):
            b = io.BytesIO(); np.savez_compressed(b, **arrs); z.writestr(f"raw/source/{name}", b.getvalue())
    print("wrote", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
