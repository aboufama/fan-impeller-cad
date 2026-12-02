import numpy as np, cv2, json, os
from lib import *
from ell import *
im,L,C_=load(); H,W=L.shape
C=np.load('cont_fan_final.npy')
T=np.load('final_c_tmp.npy',allow_pickle=True).item()
hub=json.load(open('hub.json'))
# patch handwriting bboxes (drop the wall-edge component at u>=640)
hw=hub['marks']['handwriting']; comps=[c for c in hw['ink_components_bbox_u0v0u1v1_npx'] if c[0]<640]
hw['ink_components_bbox_u0v0u1v1_npx']=comps
hw['bbox_scribble']=[598,390,616,408]; hw['bbox_text']=[609,418,625,469]
hw['strokes']=dict(tick_1=[609,418,619,424],tick_2=[613,429,620,434],mm_squiggle=[612,439,625,469])
json.dump(hub,open('hub.json','w'),indent=1)
# patch blade 4 ccw junction azimuth (point lies on the bottom-rim line, not on the top-of-wall circle)
bl=json.load(open('blades.json'))
for b in bl['blades']:
    if b['index']==4:
        b['junctions']['ccw_side']['azimuth_fan_deg']=256.2; b['junctions']['ccw_side']['note']='crossing of the blade ccw edge with the bottom-rim line of the wall (azimuth evaluated on the rim circle); the root itself starts higher, see root_attachment'
json.dump(bl,open('blades.json','w'),indent=1)
F={f['name']:f for f in hub['features']}
per=T['per_f']; sp=T['spread']; tc=T['tc']; lo=T['loose']
unc=lambda k:round(0.5*(sp[k]['max']-sp[k]['min']),2)
best=dict(
 hub_outer_diameter_mm=per['1.0']['hub_outer_diameter_mm'],hub_outer_diameter_uncertainty_mm=4.0,
 wall_height_top_face_to_bottom_rim_mm=30.0,wall_height_uncertainty_mm=4.0,wall_height_note='weakly constrained here (wall seen only ~17 deg off-axis; values 25..34 over the grid and rim model); photo 01 is the better source',
 shoulder_tangent_circle_below_top_face_mm=per['1.0']['shoulder_silhouette_circle_below_top_face_mm'],shoulder_fillet_radius_mm_estimate=4.5,shoulder_fillet_radius_uncertainty_mm=1.5,
 recess_top_edge_diameter_mm=per['1.0']['recess_top_edge_diameter_mm'],recess_top_edge_diameter_uncertainty_mm=3.0,
 recess_floor_edge_diameter_mm=per['1.0']['recess_floor_edge_diameter_mm'],recess_floor_edge_diameter_uncertainty_mm=2.6,
 recess_step_depth_mm=per['1.0']['recess_step_depth_mm'],recess_step_depth_uncertainty_mm=0.5,
 boss_base_diameter_mm=per['1.0']['boss_base_diameter_mm'],boss_base_diameter_uncertainty_mm=1.5,
 boss_top_edge_diameter_mm=per['1.0']['boss_top_edge_diameter_mm'],boss_top_edge_diameter_uncertainty_mm=1.3,
 boss_height_above_recess_floor_mm=per['1.0']['boss_height_above_floor_mm'],boss_height_uncertainty_mm=0.9,
 boss_top_above_annular_top_face_mm=per['1.0']['boss_top_above_annular_face_mm'],boss_top_above_annular_top_face_uncertainty_mm=1.0,
 bore_round_diameter_mm=per['1.0']['bore_round_diameter_mm'],bore_diameter_uncertainty_mm=0.5,bore_note='half-level contour of a blurred, chamfered hole: reads ~0.7 mm larger than the 5.0 mm found in photo 01',
 dimple_pitch_radius_mm=round(float(np.mean(hub['dimples']['pitch_radius_mm'])),2),
 tip_circle_diameter_mm=tc['z_15mm_below_top_face']['diameter_mm_mean'],tip_circle_diameter_uncertainty_mm=9.0,
 bench_px_per_mm_at_strips=per['1.0']['bench_px_per_mm_at_strips'],px_per_mm_hub_top_face=per['1.0']['px_per_mm_hub_top_face'],
 camera_tilt_axis_to_viewing_ray_at_hub_deg=per['1.0']['angle_axis_to_viewing_ray_at_hub_deg'],camera_tilt_uncertainty_deg=2.0,
 hub_plane_tilt_vs_image_plane_deg=per['1.0']['hub_plane_tilt_vs_image_plane_deg'],
 basis='f = 1.0 x image height (1360 px), mean over rim-radius-free/fixed and hub-rim clearance 0/3/6 units; absolute scale from strips 2..6 with kerf 1.0 mm and 25 % ink margin. All lengths scale together by -5.6 %/+5.6 % for kerf 1.5/0.5 mm and by +-3.4 % for ink margin 0.5/0, and by -2.5 %/+2 % for f = 0.7/1.4 x H.')
scale=dict(photo='05',
 method='(1) Camera pose relative to the fan: a coaxial-circle 3D hub model (circles: recess floor edge, boss base, boss top, bore, top-of-wall silhouette circle, bottom rim, soft recess top edge; unknowns: 2 tilt angles, 3 translations, radii, heights) is fitted by least squares to the traced sub-pixel edge points of hub_edges.npz for an assumed focal length f, pinhole camera, principal point at the image centre (476.5, 679.5). The model fits all sharp edge sets to 0.25-0.55 px rms (rim 0.9-1.7 px). Gauge: recess floor edge radius = 26 model units. NOTE: the naive tilt arccos(b/a) of the hub ellipses (b/a 0.947-0.968 -> 15-19 deg about an axis at -37 deg) is NOT the camera tilt direction: the hub sits 215 px above the principal point of a camera looking nearly straight down, so the wall parallax (bottom rim displaced toward screen ~63..75 deg) and the ellipse orientation differ; only the full pinhole fit is consistent with both. (2) Bench plane: assumed parallel to the hub top face (task assumption), at H_wall + clearance below it (clearance 0, 3 or 6 model units: the video suggests the hub rim does not touch the bench). (3) Scale: the six dark saw-cut bands between the numbered strips are traced (centre, crisp upper boundary, ragged lower boundary), back-projected onto the bench plane with the pose of (1); the un-inked widths of strips 2..6 plus 25 % of the dark band above each are summed and equated to 5 x 10 mm - 5 x kerf (kerf 1.0 mm). This fixes mm per model unit and with it every hub dimension. (4) Loose blade and strip outlines are back-projected onto the same bench plane. (5) Tip circle: the four blade-tip image points are back-projected onto planes 5/15/25 mm below the top face (tip height unknown) and their distance from the fan axis taken. Repeated for f = 0.7, 1.0, 1.4 x image height.',
 assumed_focal_lengths_px=[952.0,1360.0,1904.0],principal_point=[476.5,679.5],
 per_focal_length_mean=per,spread_over_grid=sp,grid=T['grid'],
 scale_sensitivity_to_kerf_and_ink_margin=T['sens'],
 best_estimate=best,
 tip_circle_diameter_mm=dict(baseline_f1p0=tc,mean_at_z15_per_f=T['tc_f'],note='rises ~0.77 mm per mm of extra tip depth below the top face; individual blades agree to +-1 mm at z = -15 mm, which suggests the tips (farthest contour points) sit roughly 15 mm below the top face on average'),
 loose_blade_mm=dict(root_chord_mm=lo['root_chord_mm'],length_root_chord_to_farthest_point_mm=lo['length_root_chord_to_farthest_point_mm'],length_root_mid_to_tip_point_mm=lo['length_root_mid_to_tip_point_mm'],max_width_mm=lo['max_width_mm'],
        width_at_10mm_stations_from_tip=lo['width_at_10mm_stations_from_tip'],area_mm2=lo['area_mm2'],file='loose_blade_outline_mm.json',
        spread_note='all values scale with mm_per_model_unit x bench geometry: -0.3 %/+0.3 % for f = 0.7/1.4 x H (the bench-plane scale at the strips is the calibration itself, so the loose blade next to them is almost independent of f), +-5 % for the kerf assumption'),
 strips_mm=dict(width_centre_to_centre_mm={str(k):v for k,v in T['strip_w_mm'].items()},width_white_mm={str(k):v for k,v in T['wm'].items()},edge_length_tipward_rootward_mm={str(k):list(v) for k,v in T['strip_len_mm'].items()},file='strips_outline_mm.json',
        stack_note='centre-to-centre widths of strips 2..6 sum to %.1f mm; cap (max %.1f mm) + root piece (mean %.1f mm) bring the stack to ~%.0f mm, to be compared with the loose blade length %.1f mm'%(sum(T['strip_w_mm'][k]['mean'] for k in range(2,7)),max(T['strip_w_mm'][1]['stations']),T['strip_w_mm'][7]['mean'],sum(T['strip_w_mm'][k]['mean'] for k in range(2,8))+max(T['strip_w_mm'][1]['stations']),lo['length_root_chord_to_farthest_point_mm'])),
 cross_checks=dict(photo01_rule_based='photo-01 analysis (steel rule) reports hub OD 78.5 +- 2.5, recess floor edge dia 52.5, boss top dia 24.3, boss base dia 29.2, recess depth 2.9, tip circle 211 +- 9 mm: all within the uncertainty of the strip-based values here (77.3, 50.5, 23.7, 28.8, 2.5, 206). Scaling this photo to OD = 78.5 mm would mean a kerf+margin loss of ~0.85 mm per cut instead of the assumed 1.0 mm.',
                   ratios_independent_of_scale=dict(recess_floor_over_outer=round(26.0/float(np.mean([g['hub_outer_diameter_mm']/g['mm_per_model_unit']/2 for g in T['grid']])),4),boss_top_over_outer=round(per['1.0']['boss_top_edge_diameter_mm']/per['1.0']['hub_outer_diameter_mm'],4),boss_base_over_outer=round(per['1.0']['boss_base_diameter_mm']/per['1.0']['hub_outer_diameter_mm'],4),bore_over_outer=round(per['1.0']['bore_round_diameter_mm']/per['1.0']['hub_outer_diameter_mm'],4),recess_top_over_outer=round(per['1.0']['recess_top_edge_diameter_mm']/per['1.0']['hub_outer_diameter_mm'],4))),
 handwriting=dict(reading='scribbled-out blob, then two short ticks and "mm": "11 mm" or "1.1 mm" (not resolvable)',
   candidates='~11 mm: radial width of the annular top face from the recess top edge to the outer wall = (%.1f - %.1f)/2 = %.1f mm (flat part to the shoulder onset ~9 mm); nothing else on the hub measures 11 mm (boss top radius %.1f, boss base radius %.1f). ~1.1 mm: plausible blade thickness (not measurable in this photo) or the height of the boss top above the annular face (%.1f +- 1 mm here, 1.0 +- 0.4 in photo 01).'%(per['1.0']['hub_outer_diameter_mm'],per['1.0']['recess_top_edge_diameter_mm'],(per['1.0']['hub_outer_diameter_mm']-per['1.0']['recess_top_edge_diameter_mm'])/2,per['1.0']['boss_top_edge_diameter_mm']/2,per['1.0']['boss_base_diameter_mm']/2,per['1.0']['boss_top_above_annular_face_mm'])))
json.dump(scale,open('scale.json','w'),indent=1)
# ---------------- scene.json
tips={str(b['index']):[b['tip']['u'],b['tip']['v']] for b in bl['blades'] if not b['removed']}
files=sorted(f for f in os.listdir('.') if f.endswith(('.json','.npz')) or f.startswith(('mask_','overlay_','strips_label')))
scene=dict(photo='05',image_size=dict(width=W,height=H),files=files,
 hub_ellipse_centre=dict(recess_floor_edge=[F['recess_floor_edge']['cx'],F['recess_floor_edge']['cy']],boss_top_edge=[F['boss_top_edge']['cx'],F['boss_top_edge']['cy']],wall_silhouette_far=[F['wall_silhouette_far']['cx'],F['wall_silhouette_far']['cy']],note='recess_floor_edge centre is used as "the" hub centre for tip distances'),
 approximate_tilt_deg=dict(angle_between_fan_axis_and_viewing_ray_at_hub=per['1.0']['angle_axis_to_viewing_ray_at_hub_deg'],range_over_f=[per['1.4']['angle_axis_to_viewing_ray_at_hub_deg'],per['0.7']['angle_axis_to_viewing_ray_at_hub_deg']],hub_plane_vs_image_plane=per['1.0']['hub_plane_tilt_vs_image_plane_deg'],naive_arccos_b_over_a_of_boss_top=round(float(np.rad2deg(np.arccos(F['boss_top_edge']['b']/F['boss_top_edge']['a']))),1)),
 projected_plusZ_axis_screen_direction=dict(angle_deg=per['1.0']['projected_plusZ_dir_deg'],unit_vector_uv=[round(float(np.cos(np.deg2rad(per['1.0']['projected_plusZ_dir_deg']))),3),round(float(np.sin(np.deg2rad(per['1.0']['projected_plusZ_dir_deg']))),3)],range_deg_over_f=[per['1.4']['projected_plusZ_dir_deg'],per['0.7']['projected_plusZ_dir_deg']],px_per_mm_height=per['1.0']['px_per_mm_of_height_at_hub'],note='up-left on screen; the visible outer wall is on the opposite (lower-right) side'),
 baseline_pose=hub['model_projected_ellipses']['fits']['f_1.0xH'] | {'ellipses':None},
 blade_tips=tips,removed_blade_positions=[2,3],blade_position_clock={'0':'11:30','1':'1:30','2':'3:30 (removed, marked blade -> strips)','3':'5:30 (removed, loose whole blade)','4':'7:30','5':'9:30'},
 bench_scale=dict(px_per_mm_at_strips=per['1.0']['bench_px_per_mm_at_strips'],px_per_mm_hub_top_face=per['1.0']['px_per_mm_hub_top_face'],uncertainty_fraction=0.05),
 notes=['Camera looks almost straight down; the fan is in the upper half of the frame, the strips (bottom-left) and the loose blade (bottom-right) in the lower half. Hub wall visible on the screen lower-right only.',
        'Recess: step DOWN toward the centre (drafted/rounded step wall), boss: truncated cone UP; bore opening D-like with the chord on the screen-lower side (ambiguous).',
        'Blade 1 (1:30): clockwise root corner detached from the hub by a saw kerf/gap and its adjacent lower edge is ragged; contour 850..977 unreliable (mask_ignore).',
        'Blade 3 stub: bright tapered band along the bottom-rim line from (624.5,572) to (550.8,630.6) plus a sliver to (529.3,649.6); blade 2 cut flush (2 px bump at (652.3,496.7)). Both in mask_ignore.',
        'Cast shadows: light from the screen top / upper-left; wide detached shadows right of blade 4 and below blade 5, hub shadow on the bench to the right of the hub. mask_fan excludes all shadows (checked at 4-28x).',
        'Shaded near-side wall (L 50-75) was segmented with a local L>50 threshold inside a hand-drawn ROI, then snapped to the gradient maximum; the small patch (477..491, 621..628) at the blade-4 ccw root corner was added by hand (shaded wall, moderate confidence).',
        'The loose blade appears to lie with the opposite face up compared with the strips (mirror-image outline).',
        'Strip-based absolute scale has a +-5 % systematic uncertainty (kerf/ink margin); ratios between hub features are good to ~1-2 %.',
        'Root-line geometry at the stub of blade 3 is not understood (band at the rim level also at its ccw end); do not use it to constrain the root height.'])
json.dump(scene,open('scene.json','w'),indent=1)
print(json.dumps(best,indent=0))
