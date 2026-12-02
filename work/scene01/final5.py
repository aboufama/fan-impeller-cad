# scale.json, scene.json
import json, numpy as np, os
grid=json.load(open('scale_grid_tmp.json')); rule=json.load(open('scale_rule_tmp.json')); bl=json.load(open('blades.json')); hub=json.load(open('hub.json'))
H=1572
def sel(f=None,g=None,free=None): return [o for o in grid if (f is None or abs(o['f_px']-f)<1) and (g is None or o['hub_bottom_height_above_bench_mm']==g) and (free is None or o['axis_free']==free)]
req=[o for o in grid if round(o['f_over_image_height'],1) in (0.7,1.0,1.4)]
def spread(key,objs): v=[o[key] for o in objs]; return dict(min=round(min(v),2),max=round(max(v),2),mean=round(float(np.mean(v)),2))
keys=['hub_outer_diameter_mm','wall_height_top_face_to_bottom_rim_mm','shoulder_radius_mm','recess_top_edge_diameter_mm','recess_step_depth_mm','recess_floor_edge_diameter_mm','boss_top_edge_diameter_mm','boss_height_above_floor_mm','boss_top_above_annular_face_mm','boss_base_diameter_mm','bore_round_diameter_mm','angle_axis_to_viewing_ray_at_hub_deg']
best_set=[o for o in grid if o['f_px'] in (1000.0,1122.8)]
tip=lambda objs,z: spread('x',[dict(x=o['tip_circle'][z]['tip_circle_diameter_mm_mean']) for o in objs])
scale=dict(photo='01',
 method=("(1) Rule: 108 graduation lines (32nds 0-1 in and 16ths 3-6 in on the top edge, 10ths 3-6 in and whole-inch lines on the bottom edge / interior) and both long edges give a homography from rule coordinates (inch along, fraction across) to pixels (tick rms 0.29 px). "
  "(2) For an assumed focal length f (pinhole, principal point at the image centre) the homography is decomposed into the pose of the rule plane = bench plane (graduated face taken 0.8 mm above the bench): metric scale from the inch pitch; the across-rule column gives the rule width and an orthogonality check. "
  "(3) Hub: a 3D solid of revolution (outer radius, wall height, shoulder fillet radius, recess top-edge radius, step depth, floor-edge radius, boss top radius, boss height, boss base radius) is placed with its bottom rim at height g above the bench and its axis either along the bench normal (the requested assumption 'top face parallel to bench') or free (2 extra tilt parameters). Its circles are projected and compared (geometric distance) with the traced edge points of recess_top_edge, recess_floor_edge, boss_top_edge, boss_base; the convex hull of the projected shoulder/wall circles is compared with the far silhouette, the left wall limb and the two visible bottom-rim arcs. Robust least squares (soft-L1) over all points. "
  "(4) Tip circle: every contour point of each blade is back-projected onto planes perpendicular to the axis 5/13/21 mm below the top face; the largest radius per blade is the tip radius. "
  "(5) Marker lines: mid-points of the 6 lines back-projected onto planes 3 and 12 mm above the bottom rim; consecutive distances compared with the stated 10 mm."),
 focal_length_evidence=dict(rule=rule['rule'],f_making_rule_axes_orthogonal_px=round(rule['f_orthogonal_px'],1),
   conclusion='If the rule is the common 3/4 in (19.05 mm) width, f ~ 1000 px; orthogonality of the rule axes gives f ~ 1123 px. Both say f ~ 1000-1150 px (0.64-0.73 x image height) for this photo, PROVIDED the principal point is at the image centre (the photo is a crop, so this is not guaranteed). f = 1.0 and 1.4 x image height make the rule 20.4 and 22.3 mm wide and non-orthogonal by 1.6 and 4.2 deg.'),
 grid=grid,
 grid_note='every combination of f in {0.7, 1.0, 1.4} x image height (1100, 1572, 2201 px) plus f=1000 and f=1123 px, hub-bottom height g in {0, 5, 10} mm, axis fixed to the bench normal / free. rms_px_all is the residual of the hub model against the traced edge points.',
 spread_over_requested_grid_axis_fixed={k:spread(k,[o for o in req if not o['axis_free']]) for k in keys},
 spread_over_requested_grid_axis_free={k:spread(k,[o for o in req if o['axis_free']]) for k in keys},
 spread_at_f_1000_to_1123_all_g_both_axis_modes={k:spread(k,best_set) for k in keys},
 tip_circle_diameter_mm=dict(at_f_1000_to_1123={z:tip(best_set,z) for z in ('z_5mm_below_top','z_13mm_below_top','z_21mm_below_top')},requested_grid={z:tip(req,z) for z in ('z_5mm_below_top','z_13mm_below_top','z_21mm_below_top')},
   best_estimate_mm=211,uncertainty_mm=9,note='depends on the unknown height of the tip points (about +0.8 mm of diameter per mm of extra depth below the top face), on g (-0.7 mm per mm) and on the tilt; per-blade tip radii differ by up to 10 mm in the fixed-axis solutions and by 3-10 mm in the free-axis ones, because the tips of different blades are seen at different heights'),
 best_estimate=dict(
   hub_outer_diameter_mm=78.5,hub_outer_diameter_uncertainty_mm=2.5,
   wall_height_top_face_to_bottom_rim_mm=26.0,wall_height_uncertainty_mm=1.2,
   shoulder_fillet_radius_mm=3.5,shoulder_fillet_radius_uncertainty_mm=2.0,
   recess_top_edge_diameter_mm=53.2,recess_top_edge_diameter_uncertainty_mm=1.6,
   recess_step_depth_mm=2.9,recess_step_depth_uncertainty_mm=0.4,
   recess_floor_edge_diameter_mm=52.5,recess_floor_edge_diameter_uncertainty_mm=1.6,
   boss_top_edge_diameter_mm=24.3,boss_top_edge_diameter_uncertainty_mm=0.9,
   boss_height_above_recess_floor_mm=3.9,boss_height_uncertainty_mm=0.5,
   boss_top_above_annular_top_face_mm=1.0,boss_top_above_annular_top_face_uncertainty_mm=0.4,
   boss_base_diameter_mm=29.2,boss_base_diameter_uncertainty_mm=1.3,
   bore_diameter_round_part_mm=5.0,bore_diameter_uncertainty_mm=0.4,bore_flat_depth_mm=0.6,bore_across_flat_mm=4.4,
   dimple_pitch_radius_mm=20.0,dimple_pitch_radius_uncertainty_mm=1.5,
   tip_circle_diameter_mm=211,tip_circle_diameter_uncertainty_mm=9,
   camera_tilt_axis_to_viewing_ray_at_hub_deg=29.5,camera_tilt_uncertainty_deg=2.5,
   basis='f = 1000-1123 px, g = 5 +- 5 mm, mean of axis-fixed and axis-free solutions; OD rises ~+1 mm per +250 px of f and falls 0.26 mm per mm of g'),
 fan_not_parallel_to_bench=dict(evidence='With the axis fixed to the bench normal the hub model cannot reproduce the hub ellipses (rms 1.9-2.2 px at f=1000-1123, 3.4 px at f=1572, 6.0 px at f=2201) whereas a free axis fits to 1.05-1.09 px at any f, with a tilt of 4.5 deg (f=1000), 5.7 deg (f=1123), 10.8 deg (f=1572), 17.8 deg (f=2201) leaning toward the camera and to the screen-left. Hub ellipses are rounder (b/a 0.89-0.91, i.e. 24-27 deg) than the bench-plane view angle at the hub (31-33 deg) predicts. The photo shows a physical cause: blade 5 lies ON the caliper jaws (and the tip of blade 1 reaches the edge of the steel flat bar), so the far side of the fan is lifted. Alternatives that would mimic it: a principal point away from the image centre (cropped photo) or a shorter focal length.',
   consequence='the assumption "hub top face parallel to the bench" is doubtful for photo 01; the later fit should leave the fan attitude free (a few degrees) rather than tie it to the rule plane'),
 marker_line_cross_check=dict(spacing_mid_px=[round(s['mid_to_mid_px'],1) for s in bl['blades'][3]['marker_lines']['spacing_px']],mean_px=bl['blades'][3]['marker_lines']['mean_mid_spacing_px'],
   back_projected_spacing_mm_at_f1123_g5={k:v for k,v in sel(1122.8,5.0,True)[0].items() if k.startswith('marker_mid')},
   back_projected_spacing_mm_at_f1000_g5={k:v for k,v in sel(1000.0,5.0,True)[0].items() if k.startswith('marker_mid')},
   conclusion='With the rule-derived scale the 5 intervals measure 10.4, 9.2, 8.3, 9.8, 10.6 mm (mean 9.5-9.8 mm) in a plane perpendicular to the axis: the stated 10 mm pitch is confirmed to 2-5 % on average (individual hand-drawn lines scatter +-1 mm). Read the other way, forcing the mean to exactly 10 mm would scale the hub OD up by 2-5 % to 80-82 mm; since the blade surface is inclined (true spacing along the surface is longer than its horizontal projection) part of that deficit is expected, hence OD 78.5 +- 2.5 mm.'),
 handwriting=dict(reading='"1.1 mm" or "11 mm" after a scribbled-out mark (not resolvable here)',candidates='Nothing on the hub measures 11 mm in this photo (bore 5.0, boss top radius 12.2, annular band incl. shoulder 12.6 mm wide, recess depth 2.9, boss height 3.9). A value of ~1.1 mm would match (a) the height of the boss top above the annular top face, 1.0 +- 0.4 mm, or (b) the blade thickness: the visible edge faces of the high blade edges are ~3 px = ~1 mm wide (not measurable to better than +-0.4 mm here).'),
 rule_scale=dict(px_per_inch_along_rule=json.load(open('ruler.json'))['px_per_inch'],px_per_mm_at_hub_top_plane_perpendicular_to_view=round(132.41/ (78.5/2),3)))
json.dump(scale,open('scale.json','w'),indent=1)
files=sorted(f for f in os.listdir('.') if f in ('mask_fan.png','mask_ignore.png','contour_fan.json','hub.json','hub_edges.npz','blades.json','ruler.json','scale.json','scene.json') or f.startswith('overlay_'))
scene=dict(photo_id='01',image_path='/home/user/fan-cad/photos/01.png',image_size=dict(width=1144,height=1572),files=files+['scene.json'],
 scripts='seg3.py seg6.py refine.py finalize_mask.py (mask/contour); ell.py hubtrace.py hubtrace2.py hub_collect.py hub_extra.py bore.py (hub); ruler1.py ruler2.py ruler4.py ruler5.py (rule); marker.py marker2.py blades_extra.py (blades); scale_fit.py final1.py final2.py final3.py final4.py final5.py (assembly), run in that order',
 hub_ellipse_centre=dict(recess_top_edge=[481.02,588.89],boss_top_edge=[479.91,585.33],wall_silhouette_far=[482.86,591.68],bore=[481.16,585.27],note='recess_top_edge centre = projection of (approximately) the fan-frame origin; it was used as the hub centre for tips and angles'),
 approx_tilt_deg=dict(angle_between_fan_axis_and_viewing_ray_at_hub=29.5,uncertainty=2.5,from_ellipse_axis_ratios_weak_perspective=dict(recess_top_edge=24.5,boss_top_edge=27.1,wall_silhouette_far=28.9),optical_axis_to_bench_normal_at_f1000_to_1123=[19.4,21.5]),
 projected_plusZ_screen_direction=dict(best=[-0.05,-1.0],uncertainty_deg=9,alternatives=dict(axis_fixed_to_bench_normal=[0.018,-1.0],axis_free_fit=[-0.158,-0.987],recess_top_to_floor_centre_offset=[0.064,-0.998],minor_axis_of_recess_top_edge=[-0.164,-0.986]),note='+Z (out of the closed hub face) projects UP the screen; a raised feature is displaced toward smaller v'),
 blade_tips=[dict(index=b['index'],u=b['tip']['u'],v=b['tip']['v'],r_px=b['tip']['r_px_from_hub_centre']) for b in bl['blades']],
 marked_blade_index=3,
 contour=dict(n_points=3513,orientation='clockwise on screen',spacing_px=1.0),
 notes=[
  'Scene: intact 6-blade fan, closed hub face up, on a light wooden bench; General 6 in rule flat on the bench below the fan (zero end at left under a thumb, 6.000 in end at right).',
  'Clutter touching the fan: blade 5 (upper left) lies ON the jaws of a caliper (grey steel, bright engraved scale next to the blade edge); the tip of blade 1 (right) overlaps the edge of a steel flat bar with a round hole; steel rods pass above blade 0 without touching its outline. Contrast along all these boundaries is high; the contour there is good to <1 px.',
  'The fan is probably NOT parallel to the bench in this photo (lifted on the far side by the caliper): see scale.json/fan_not_parallel_to_bench.',
  'Blade attitude: for every blade the ccw-side edge (facing blade index-1) is the HIGH edge (nearer the hub top / camera, its edge face is visible on blades 2, 3, 4) and the cw-side edge is the LOW edge that meets the hub at the bottom rim. Seen from the closed face the blades descend clockwise.',
  'mask_fan is the filled silhouette (bore filled); marker ink on blade 3 is inside the mask; where marker lines reach the blade outline the contour was bridged with a chord (13 short runs, flagged in mask_ignore).',
  'mask_ignore: 12 hub/blade junction corners (+-2 px, some hidden in ink or shadow crevices), the ink-bridged spots on blade 3, and the short stretch near (640,620) where the low edge of blade 1 runs against blade 2 (plastic on both sides).',
  'Between blades 1 and 2 no hub outline is exposed: the two blades meet at (635.8,622.8). Between blades 0 and 1 only 20 contour points of hub silhouette are exposed.',
  'Hub: recess goes DOWN (about 2.9 mm), central boss goes UP from the recess floor (about 3.9 mm, i.e. about 1 mm proud of the annular face) with a conical/filleted flank; D-shaped bore of about 5 mm, flat on the screen-left side; 3 ejector-like dimples on the recess floor at 120 deg; handwriting on the near side of the annular face.',
  'No shoulder_inner edge exists as a sharp feature (soft shading only). wall_bottom_rim is exposed only on two short near-side arcs; its ellipse in hub.json is a model projection.',
  'Highlight lines in blades.json are automatic bright-ridge detections of low reliability (none for the marked blade).',
  'Ruler-based focal length hint: f ~ 1000-1150 px for this photo if the principal point is central and the rule is 3/4 in wide.'])
json.dump(scene,open('scene.json','w'),indent=1)
print(json.dumps(scale['spread_at_f_1000_to_1123_all_g_both_axis_modes'],indent=0)); print(scale['tip_circle_diameter_mm']['at_f_1000_to_1123']); print(files)
