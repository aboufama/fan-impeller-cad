"""Collect the presentation figures and videos into deliverables/presentation_figures.zip, grouped by topic, with an
INDEX.txt of one-line captions.

  python3 analysis/presentation/build_zip.py
"""
import os, subprocess, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
D = os.path.join(ROOT, "deliverables")
OUT = os.path.join(D, "presentation_figures.zip")

# (folder in zip, name in zip, source under deliverables/, caption)
ITEMS = [
    # ---- 1. CAD model
    ("01_cad_model", "top.png", "renders/top.png", "CAD impeller from the closed hub face."),
    ("01_cad_model", "side.png", "renders/side.png", "CAD impeller from the side."),
    ("01_cad_model", "iso_top.png", "renders/iso_top.png", "CAD impeller, angled view of the hub face."),
    ("01_cad_model", "iso_underside.png", "renders/iso_underside.png", "CAD impeller, angled view of the open cup (motor side)."),
    ("01_cad_model", "detail_blade_root.png", "renders/detail_blade_root.png", "Where the blades meet the hub."),
    ("01_cad_model", "detail_blade_tip.png", "renders/detail_blade_tip.png", "Blade tip."),
    ("01_cad_model", "detail_bottom_rim.png", "renders/detail_bottom_rim.png", "Rim of the open cup."),
    ("01_cad_model", "detail_hub_top.png", "renders/detail_hub_top.png", "Hub face: rings and the D-shaped shaft bore."),
    ("01_cad_model", "detail_root_above.png", "renders/detail_root_above.png", "Blade root from above."),
    ("01_cad_model", "detail_root_below.png", "renders/detail_root_below.png", "Blade root from below."),
    ("01_cad_model", "photo_fit_01.jpg", "score/overlay_01.jpg", "CAD outline (pink) laid over a photo of the real part."),
    ("01_cad_model", "photo_fit_02.jpg", "score/overlay_02.jpg", "CAD outline over a photo of the part, with the sawn blade."),
    ("01_cad_model", "photo_fit_05.jpg", "score/overlay_05.jpg", "CAD outline over a second photo of the part."),
    ("01_cad_model", "photo_fit_blade_02.png", "score/overlay_loose_02.png", "CAD blade outline over the loose blade in the photo."),
    ("01_cad_model", "photo_fit_blade_05.png", "score/overlay_loose_05.png", "Same, second photo."),
    # ---- 2. Blade shape
    ("02_blade_shape", "potato_chip_views.png", "potato_chip/blade_views.png", "The blade's twisted \"potato chip\" shape from four views; blue = saw cuts."),
    ("02_blade_shape", "potato_chip_blade.png", "potato_chip/hero.png", "One blade, with the saw-cut lines in blue."),
    ("02_blade_shape", "potato_chip_leading_edge.png", "potato_chip/edge.png", "The blade from its leading edge."),
    ("02_blade_shape", "potato_chip_tip.png", "potato_chip/tip.png", "The blade seen in from the tip."),
    ("02_blade_shape", "potato_chip_on_fan.png", "potato_chip/fan.png", "Where the blade sits on the fan."),
    ("02_blade_shape", "saw_cut_locations.png", "xfoil_dat/cut_locations.png", None),
    ("02_blade_shape", "sections_cad_vs_photos.png", "xfoil_dat/cuts_overview.png", None),
    # ---- 3. Airflow
    ("03_airflow", "airflow_vs_published.png", "airflow/comparison.png", None),
    ("03_airflow", "fan_curve.png", "airflow/fan_curve.png", None),
    ("03_airflow", "housings.png", "airflow/housing.png", None),
    ("03_airflow", "flow_field.png", "airflow/flow_field.png", None),
    ("03_airflow", "xfoil_thrust.png", "airflow/xfoil_thrust.png", None),
    ("03_airflow", "flow_over_blades.png", "airflow/flow_over_blades.png", None),
    ("03_airflow", "flow_3d.png", "airflow/flow_3d.png", None),
    ("03_airflow", "fan_vortex.png", "airflow/fan_vortex.png", "Air paths around the spinning fan (artistic 3D view)."),
    # ---- 4. Our blade vs a normal airfoil
    ("04_vs_normal_airfoil", "airflow_vs_naca.png", "airfoil_compare/airflow_vs_naca_real_direction.png", None),
    ("04_vs_normal_airfoil", "where_the_air_goes.png", "airfoil_compare/where_the_air_goes.png", None),
    ("04_vs_normal_airfoil", "midblade_section_vs_naca4412.png", "airfoil_compare/midblade_cut_vs_naca4412_real_direction.png", None),
    ("04_vs_normal_airfoil", "s_section_vs_naca4412.png", "airfoil_compare/s_cut_vs_naca4412_real_direction.png", None),
    ("04_vs_normal_airfoil/other_direction", "airflow_vs_naca.png", "airfoil_compare/airflow_vs_naca.png", None),
    ("04_vs_normal_airfoil/other_direction", "where_the_air_goes.png", "airfoil_compare/where_the_air_goes_other_direction.png", None),
    ("04_vs_normal_airfoil/other_direction", "midblade_section_vs_naca4412.png", "airfoil_compare/midblade_cut_vs_naca4412.png", None),
    ("04_vs_normal_airfoil/other_direction", "s_section_vs_naca4412.png", "airfoil_compare/s_cut_vs_naca4412.png", None),
    # ---- 5. Less S vs more S
    ("05_less_vs_more_S", "blade_shapes.png", "s_blade/blade_shapes.png", None),
    ("05_less_vs_more_S", "swirl_comparison.png", "s_blade/swirl_comparison_real_direction.png", None),
    ("05_less_vs_more_S/other_direction", "swirl_comparison.png", "s_blade/swirl_comparison.png", None),
    # ---- 6. Flow past the blades (cross-sections)
    ("06_flow_past_blades", "r50_near_hub.png", "blade_flow/real_direction_r50.png",
     "Near the hub: thin separation pocket behind the nose; losses only in the pocket, on the blade and in the wake."),
    ("06_flow_past_blades", "r72.5_mid_blade.png", "blade_flow/real_direction_r72.5.png",
     "Mid-blade: separation pocket over the front of the blade; Bernoulli holds outside it (line A: p and 1/2 rho W^2 trade)."),
    ("06_flow_past_blades", "r92_outer_blade.png", "blade_flow/real_direction_r92.png",
     "Outer blade: big separation pocket; incoming air already ~20 Pa down from backflow around the tips."),
    ("06_flow_past_blades/other_direction", "r50_near_hub.png", "blade_flow/other_direction_r50.png",
     "Other direction, near the hub: attached flow, losses only in a thin layer and the wake."),
    ("06_flow_past_blades/other_direction", "r72.5_mid_blade.png", "blade_flow/other_direction_r72.5.png",
     "Other direction, mid-blade: attached flow, no separation pocket."),
    ("06_flow_past_blades/other_direction", "r92_outer_blade.png", "blade_flow/other_direction_r92.png",
     "Other direction, outer blade: attached, but the air leaving has lost ~50 Pa (thick wakes, tip mixing)."),
    # ---- 7. Videos
    ("07_videos", "fan_dissection.mp4", "dissection/fan_dissection.mp4",
     "97 s: the fan taken apart blade by blade, sections and flow (flow scenes show the other direction)."),
    ("07_videos", "blade_slice_flow.mp4", "dissection/blade_slice_flow.mp4", "Air streaming past blade sections (other direction)."),
    ("07_videos", "process_overview.mp4", "process.mp4", "How the CAD model was built from photos and measurements."),
    ("07_videos", "turntable.mp4", None, "The CAD impeller turning (9 s)."),
]
CAPTIONS = {   # source -> caption
    'xfoil_dat/cut_locations.png': 'Where the seven saw-cut sections lie on the blade; numbers 1-7 are the strips from tip to root.',
    'xfoil_dat/cuts_overview.png': 'The seven sections: CAD outline against traces from the photos (chord = 1, leading edge left).',
    'airfoil_compare/airflow_vs_naca_real_direction.png': 'Same fan with NACA 4412 / 8412 blades: only the cross-section changes; ours moves the most air.',
    'airfoil_compare/where_the_air_goes.png': 'Slice through the axis: our blade sprays a wide cone, the NACA blades throw a straight jet.',
    'airfoil_compare/midblade_cut_vs_naca4412_real_direction.png': 'XFOIL, mid-blade section vs NACA 4412 at the same chord and Reynolds number (36,616).',
    'airfoil_compare/s_cut_vs_naca4412_real_direction.png': 'XFOIL, S-shaped hub section vs NACA 4412 at the same chord and Reynolds number (20,424).',
    'airfoil_compare/airflow_vs_naca.png': 'Airflow with NACA blades, fan turning the other way.',
    'airfoil_compare/where_the_air_goes_other_direction.png': 'Slice through the axis, fan turning the other way: all three throw a straight jet.',
    'airfoil_compare/midblade_cut_vs_naca4412.png': 'XFOIL, mid-blade section vs NACA 4412, other direction.',
    'airfoil_compare/s_cut_vs_naca4412.png': 'XFOIL, hub section vs NACA 4412, other direction.',
    's_blade/blade_shapes.png': 'Way less S (camber x 0.3), as built, way more S (x 1.7): same outline, chord and pitch.',
    's_blade/swirl_comparison_real_direction.png': 'Swirl and axial speed leaving the fan for less S, as built and more S, with airflow, thrust and power.',
    's_blade/swirl_comparison.png': 'Same comparison, fan turning the other way.',
    'airflow/comparison.png': 'Two impellers at 1250 rpm: simulation, blade theory and XFOIL estimates against published and catalogue figures.',
    'airflow/fan_curve.png': 'One impeller in a plain 9 in opening: airflow against back pressure; grey curves = grille resistance, hollow points did not settle.',
    'airflow/flow_field.png': 'Air speed on a slice through the axis, one impeller in a 9 in opening in a wall, both directions.',
    'airflow/housing.png': 'One impeller in five housings (coarse mesh, no grilles), both directions.',
    'airflow/xfoil_thrust.png': 'Blade thrust from XFOIL strip estimates against the flow simulation (other direction).',
    'airflow/flow_over_blades.png': 'Flow relative to the blade at 55, 75 and 102 mm radius, unrolled; return flow near the tip (other direction).',
    'airflow/flow_3d.png': '3D air paths seen riding with the impeller; air rising through the rim gap is thrown back down (other direction).',
}


def main():
    tmp = tempfile.mkdtemp()
    turn = os.path.join(tmp, "turntable.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "2", "-framerate", "30", "-i",
                    os.path.join(D, "renders", "turn", "%03d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
                    turn], check=True)
    lines = ["Fan impeller: figures and videos for the presentation", "",
             "\"Real direction\" = the way the real fan turns (counter-clockwise seen from the motor side).",
             "Folders named other_direction hold the same plots for the fan turning the other way.", ""]
    last = None
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, name, src, cap in ITEMS:
            path = turn if src is None else os.path.join(D, src)
            arc = f"{folder}/{name}"
            z.write(path, arc, compress_type=zipfile.ZIP_STORED if name.endswith((".mp4", ".jpg", ".png")) else zipfile.ZIP_DEFLATED)
            top = folder.split("/")[0]
            if top != last:
                lines += ["", top.upper()]; last = top
            lines.append(f"  {arc}: {cap or CAPTIONS.get(src, '')}")
        z.writestr("INDEX.txt", "\n".join(lines) + "\n")
    print("wrote", OUT, f"{os.path.getsize(OUT) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
