"""Write the deliverables from the fitted solutions: hub_profile.json, hub_overlay_NN.png (+ _points), hub_section.png"""
import numpy as np, json, pickle, os, sys, time, cv2
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from shapely.geometry import LineString
from fitlib4 import *
import scale as SC, overlay as OV, check_scene_pts as CS
OUT = '/home/user/fan-cad/work/hub'
A = pickle.load(open(f'{OUT}/assemble_tmp.pkl', 'rb')); nom = pickle.load(open(f'{OUT}/sol_F_nominal.pkl', 'rb'))
g = nom['g']; cams = nom['cams']; s = A['s_nom']; nm = A['allmm']['nominal']; SIG = A['SIGS']; tags = A['tags']
def R3(x): return round(float(x), 3)
def sg(k): return R3(SIG[k][0])
dr = np.radians(g['draft_deg']); rho = g['rho'] * s
Ro, rb, zb = nm['R_out'], nm['r_bot'], nm['z_bot']
zt = -rho * (1 - np.sin(dr)); r_corner = Ro + zt * np.tan(dr)          # sharp-corner equivalent of the shoulder (top plane x wall line)
r_ann = nm['r_annulus_outer']; r_rt, r_rf, z_f, r_bb, r_bt, z_bt = nm['r_rt'], nm['r_rf'], nm['z_f'], nm['r_bb'], nm['r_bt'], nm['z_bt']
r_bore_fit = nm['r_bore']; r_bore_c = A['r_bore_c'] * s; r_bore = 0.5 * (r_bore_fit + r_bore_c); d_flat = A['d_flat'] * s
step_angle = float(np.degrees(np.arctan2(r_rt - r_rf, -z_f))); flank_angle = float(np.degrees(np.arctan2(r_bb - r_bt, z_bt - z_f)))
# ------------------------------------------------------------------ features
def feat(name, desc, r, z, sr, sz, step, conf, **kw):
    d = dict(name=name, description=desc, r_mm=R3(r), z_mm=R3(z), sigma_r_mm=R3(sr), sigma_z_mm=R3(sz), step_direction=step, confidence=conf); d.update(kw); return d
sz_face = 0.1
features = [
 feat('bore_rim', 'top rim of the D-shaped shaft bore at the boss top (round part)', r_bore, z_bt, 0.1, max(SIG['z_bt'][0], 0.35), 'hole DOWN (through bore assumed)', 0.7),
 feat('boss_top_edge', 'outer edge of the flat top face of the central boss (top of the conical flank)', r_bt, z_bt, SIG['r_bt'][0], max(SIG['z_bt'][0], 0.35), 'outward: DOWN the conical flank to the recess floor', 0.85),
 feat('boss_base', 'foot of the conical boss flank on the recess floor', r_bb, z_f, SIG['r_bb'][0], np.hypot(SIG['z_f'][0], 0.25), 'inward: UP the boss flank', 0.8, note='free fit puts the boss base 0.24 mm lower than the floor edge (small fillet / slightly dished floor); tied to z_f here'),
 feat('recess_floor_edge', 'outer edge of the flat recessed floor = foot of the recess step wall (thin dark dirt line all round)', r_rf, z_f, SIG['r_rf'][0], max(SIG['z_f'][0], 0.3), 'outward: UP the drafted step wall to the annular top face', 0.85),
 feat('recess_top_edge', 'inner edge of the flat annular top face = top of the recess step (soft, rounded corner: outer boundary of the shaded step band)', r_rt, 0.0, np.hypot(SIG['r_rt'][0], 0.3), sz_face, 'inward: DOWN into the recess', 0.5),
 feat('annulus_outer_edge', 'outer limit of the flat annular top face = start of the shoulder fillet (tangent circle, not a visible edge)', r_ann, 0.0, np.hypot(SIG['r_annulus_outer'][0], 0.4), sz_face, 'outward: shoulder fillet DOWN to the wall', 0.5),
 feat('wall_top_tangent', 'end of the shoulder fillet on the outer wall (tangent circle, not a visible edge); radius = hub outer radius at the top of the wall', Ro, zt, SIG['R_out'][0], SIG['rho'][0], 'DOWN the drafted outer wall', 0.8),
 feat('wall_bottom_rim', 'lower (open-end) edge of the outer wall', rb, zb, SIG['r_bot'][0], SIG['z_bot'][0], 'open end of the cup', 0.6),
]
# ------------------------------------------------------------------ dimples / landmarks
prep = nom['prep']
dimp = [prep[n] for n in ('dimple_0', 'dimple_120', 'dimple_240')]
daz = [d['az'] % 360 for d in dimp]; dsort = np.sort(daz); dsp = list(np.diff(np.concatenate([dsort, [dsort[0] + 360]])))
landmarks = {n: dict(xyz_mm=[R3(v * s) for v in prep[n]['X']], r_mm=R3(prep[n]['r'] * s), az_deg=R3(prep[n]['az']), z_mm=R3(prep[n]['z'] * s), on=prep[n]['surf'],
                     reprojection_error_px={p: [R3(e[0]), R3(e[1])] for p, e in prep[n]['err_px'].items()}, observed_px={p: list(POINTS[n]['uv'][p]) for p in POINTS[n]['uv']}) for n in prep}
# ------------------------------------------------------------------ cameras
def cam_json(sol, sc):
    out = {}
    for p, c in sol['cams'].items():
        C = c.centre() * sc; ray = c.R.T @ (c.t / np.linalg.norm(c.t))      # viewing ray to the fan origin, in fan frame
        out[p] = dict(f_px=R3(c.f), f_over_image_height=R3(c.f / PH[p]['size'][1]), image_size=list(PH[p]['size']), principal_point=[(PH[p]['size'][0] - 1) / 2, (PH[p]['size'][1] - 1) / 2],
                      R=[[round(float(v), 6) for v in row] for row in c.R], t_mm=[R3(v) for v in c.t * sc], camera_centre_fan_mm=[R3(v) for v in C],
                      angle_axis_to_view_ray_at_hub_deg=R3(np.degrees(np.arccos(abs(ray[2])))), camera_azimuth_in_fan_frame_deg=R3(np.degrees(np.arctan2(C[1], C[0]))),
                      projected_plusZ_screen_direction=[R3(v) for v in (lambda d: d / np.linalg.norm(d))(c.proj(np.array([[0, 0, 5.0]]))[0] - c.proj(np.array([[0, 0, 0.0]]))[0])])
    return out
cams_nom = cam_json(nom, s)
alt = {}
for t in tags:
    so = pickle.load(open(f'{OUT}/sol_F_{t}.pkl', 'rb')); sc4 = [SC.scale_from_rule(so['cams']['01'], so['g'], gp) for gp in (0, 4, 8, 12)]
    d = A['allmm'][t]
    alt[t] = dict(cost=R3(so['cost']), f_px={p: R3(c.f) for p, c in so['cams'].items()}, f_over_H={p: R3(c.f / PH[p]['size'][1]) for p, c in so['cams'].items()},
                  mm_per_model_unit_at_bench_gap_0_4_8_12mm=[round(float(v[0]), 4) for v in sc4], mm_per_model_unit_used=round(float(A['allscale'][t]), 4),
                  rule_width_mm=R3(sc4[0][2]['width_mm']), rule_axes_nonorthogonality_deg=R3(sc4[0][2]['nonorth_deg']), hub_axis_to_bench_normal_deg_photo01=R3(sc4[0][1]),
                  hub_OD_mm=R3(2 * d['R_out']), hub_OD_mm_at_bench_gap_0_4_8_12mm=[R3(2 * so['g']['R_out'] * v[0]) for v in sc4],
                  wall_height_mm=R3(-d['z_bot']), shoulder_fillet_r_mm=R3(d['rho']), draft_deg=R3(d['draft_deg']), recess_top_d_mm=R3(2 * d['r_rt']), recess_floor_d_mm=R3(2 * d['r_rf']),
                  recess_depth_mm=R3(-d['z_f']), boss_base_d_mm=R3(2 * d['r_bb']), boss_top_d_mm=R3(2 * d['r_bt']), boss_top_z_mm=R3(d['z_bt']), boss_height_above_floor_mm=R3(d['boss_height']),
                  point_feature_rms_px=R3(np.sqrt(np.mean([e ** 2 for v in so['prep'].values() for ee in v['err_px'].values() for e in ee]))))
sc4 = [SC.scale_from_rule(cams['01'], g, gp) for gp in (0, 4, 8, 12)]
# ------------------------------------------------------------------ residuals
resid = {p: {n: dict(n_points=v['n'], rms_px=R3(v['rms']), mean_px=R3(v['mean']), model_feature=v['kind'], sigma_assumed_px=[f['sigma'] for f in nom['obs'][p] if f['name'] == n][0]) for n, v in nom['rep'][p].items()} for p in nom['rep']}
resid_scene = CS.check(nom, verbose=False)
# ------------------------------------------------------------------ profile polyline (mm)
T_WALL, R_SLEEVE, Z_SLEEVE_BOT = 2.0, 0.15 * Ro, -14.0
top = [(R_SLEEVE, z_bt), (r_bt, z_bt), (r_bb, z_f), (r_rf, z_f), (r_rt, 0.0), (r_corner, 0.0), (rb, zb)]
off = LineString(top).offset_curve(-T_WALL, join_style=2, mitre_limit=5.0)        # right side = material side (below / inside)
offc = np.array(off.coords)
if offc[0][0] > offc[-1][0]: offc = offc[::-1]
offc[0] = (R_SLEEVE, z_bt - T_WALL)
# cut the inner wall at the rim plane z = zb
(x0, y0), (x1, y1) = offc[-2], offc[-1]; tt = (zb - y0) / (y1 - y0); offc[-1] = (x0 + tt * (x1 - x0), zb)
def V(name, r, z, fillet=0.0, assumed=False, note=None):
    d = dict(name=name, r_mm=R3(r), z_mm=R3(z), fillet_r_mm=R3(fillet), assumed=assumed)
    if note: d['note'] = note
    return d
poly = [V('bore_top', r_bore, z_bt, note='D-shaped bore: revolve gives the round part; cut the D-flat separately (see bore)'),
        V('boss_top_edge', r_bt, z_bt, 0.2, note='edge looks crisp; 0.2 mm moulding radius assumed'),
        V('boss_base', r_bb, z_f, 0.3, note='0.3 mm fillet assumed'),
        V('recess_floor_edge', r_rf, z_f, 0.3, note='0.3 mm fillet assumed (concave corner, holds dirt)'),
        V('recess_top_edge', r_rt, 0.0, 0.8, note='soft/rounded convex corner; radius ~0.8 mm estimated from the 4-5 px wide brightness ramp, not measured'),
        V('shoulder_corner', r_corner, 0.0, rho, note='sharp-corner equivalent of the outer shoulder; fillet radius measured (silhouette of the torus)'),
        V('wall_bottom_rim_outer', rb, zb, 0.0),
        V('wall_bottom_rim_inner', offc[-1][0], zb, 0.0, True)]
names_in = ['inner_boss_top', 'inner_boss_flank_top', 'inner_boss_base', 'inner_recess_floor_edge', 'inner_recess_top', 'inner_shoulder_corner']
inner = list(offc[:-1])[::-1]       # from the wall inwards
for (r, z), nme in zip(inner, names_in[::-1]):
    fl = max(rho - T_WALL, 0.5) if nme == 'inner_shoulder_corner' else 0.3
    poly.append(V(nme if nme != 'inner_boss_top' else 'sleeve_root_under_boss_top', r, z, fl if nme != 'inner_boss_top' else 0.5, True))
poly += [V('sleeve_bottom_outer', R_SLEEVE, Z_SLEEVE_BOT, 0.0, True), V('sleeve_bottom_bore', r_bore, Z_SLEEVE_BOT, 0.0, True)]
# ------------------------------------------------------------------ JSON
G = pickle.load(open(f'{OUT}/gauge_test.pkl', 'rb')) if os.path.exists(f'{OUT}/gauge_test.pkl') else None
sc_scene = json.load(open(f'{W}/scene01/scale.json')); sc2 = json.load(open(f'{W}/scene02/scale.json')); sc5 = json.load(open(f'{W}/scene05/scale.json'))
mt = {sc: {f: time.strftime('%H:%M:%S', time.gmtime(os.path.getmtime(f'{W}/{sc}/{f}'))) for f in ('hub.json', 'hub_edges.npz') } for sc in ('scene01', 'scene02', 'scene05')}
J = dict(
 photo_set=['01', '02', '05'], units='mm (fan frame: Z = axis, +Z out of the closed hub face, z = 0 on the flat annular top face); pixels full-resolution',
 scale_source=dict(
    primary='steel rule in photo 01: rule homography (scene01/ruler.json, 108 ticks, rms 0.29 px) decomposed with the jointly fitted focal length of photo 01 -> metric bench plane; hub scale from the height of the hub bottom-rim centre above the bench',
    mm_per_model_unit=round(float(s), 4), model_unit='boss_top_edge radius := 12.2 units (gauge of the joint fit)', nominal_bench_gap_below_hub_rim_mm=A['G_NOM'],
    mm_per_model_unit_at_bench_gap_0_4_8_12mm=[round(float(v[0]), 4) for v in sc4], hub_OD_mm_at_bench_gap_0_4_8_12mm=[R3(2 * g['R_out'] * v[0]) for v in sc4],
    sensitivity='-0.36 % of every length per extra mm of gap between hub bottom rim and bench',
    most_plausible_gap='4-8 mm: the video side views (v0077/v0086/v0094) show a shadow gap of about 0.15-0.25 hub heights (4-6.5 mm) under the bottom rim when the intact fan rests on its blades; in photo 01 the fan is additionally propped (blade 5 lies on the caliper jaws: hub axis %.1f deg off the bench normal), which lifts the rim centre by a further 1-3 mm. Nominal = mean of the 4 mm and 8 mm cases.' % sc4[0][1],
    relative_sigma=A['SIG_SCALE'], rule_width_mm_at_fitted_f=R3(sc4[0][2]['width_mm']), rule_axes_nonorthogonality_deg_at_fitted_f=R3(sc4[0][2]['nonorth_deg']),
    f_making_rule_axes_orthogonal_px=R3(SC.f_orthogonal()), assumed_rule_thickness_mm=SC.T_RULE),
 features=features,
 outer_wall=dict(r_top_mm=R3(Ro), d_top_mm=R3(2 * Ro), r_bottom_mm=R3(rb), d_bottom_mm=R3(2 * rb), height_mm=R3(-zb), draft_deg=R3(g['draft_deg']), shoulder_fillet_r_mm=R3(rho),
                 sigma_r_mm=sg('R_out'), sigma_height_mm=sg('z_bot'), sigma_draft_deg=sg('draft_deg'), sigma_fillet_mm=sg('rho'),
                 draft_note='radius grows toward the open end (positive draft); strongly correlated with focal length: +1.4 deg at f=0.8H, -0.1 deg at 1.0H, -1.6 deg at 1.3H (negative draft is implausible for a moulded cup, which argues for f < 1.0 H). A plain cylinder of r = %.2f mm reprojects within ~1 px.' % (0.5 * (Ro + rb)),
                 height_note='bottom-rim arcs disagree between photos by about +-1.5 px (photo 01 left arc -1.0 px, photo 05 bottom arc +1.7 px, photo 02 bottom arc -0.3 px): height good to about +-0.8 mm'),
 top_annulus=dict(z_mm=0.0, r_inner_mm=R3(r_rt), r_outer_flat_mm=R3(r_ann), r_outer_wall_mm=R3(Ro), flat_width_mm=R3(r_ann - r_rt), total_width_incl_shoulder_mm=R3(Ro - r_rt),
                  note='flat and featureless; carries the handwriting at azimuth -76..-59 deg, r = 32-33 mm. z = 0 gauge is defined by the ink strokes (multi-view points) together with the soft recess top edge and the top of the shoulder fillet.'),
 recess=dict(depth_mm=R3(-z_f), sigma_depth_mm=R3(max(SIG['z_f'][0], 0.3)), depth_range_mm=[2.1, 3.0], floor_z_mm=R3(z_f), r_top_mm=R3(r_rt), r_floor_mm=R3(r_rf), d_top_mm=R3(2 * r_rt), d_floor_mm=R3(2 * r_rf), wall_angle_from_axis_deg=R3(step_angle),
             floor_ring_radial_width_mm=R3(r_rf - r_bb), top_corner='rounded (soft edge), radius ~0.8 mm assumed', floor='flat; 3 small ring-like marks (dimples)',
             note='depth depends on the z gauge of the annular face: 2.9 mm with the consistent own edge traces (all f modes 2.8-3.0), but 2.1 mm if the scene recess_top/recess_floor point sets are used as they are; an independent triangulation of the ink strokes vs the floor (sharp circles + points only, f fixed 0.8-1.3 H) gives 2.7-2.8 mm, supporting the deep value'),
 boss=dict(r_mm=R3(r_bt), d_top_mm=R3(2 * r_bt), r_base_mm=R3(r_bb), d_base_mm=R3(2 * r_bb), height_above_floor_mm=R3(z_bt - z_f), sigma_height_above_floor_mm=R3(max(SIG['boss_height'][0], 0.35)), top_z_mm=R3(z_bt), sigma_top_z_mm=R3(max(SIG['z_bt'][0], 0.35)),
           flank_angle_from_axis_deg=R3(flank_angle), shape='truncated cone with flat top', top_z_range_over_variants_mm=[SIG['z_bt'][1]['min'], SIG['z_bt'][1]['max']],
           note='the boss top stands PROUD of the annular face by 0.7 mm (0.9 at f=0.8H, 1.0 at 1.0H, 1.2 at 1.3H; 1.6 with the scene step point sets); height above the recess floor (3.6-4.2 mm) is the better-determined number. One triangulated speck on the boss top lies ~0.9 mm above the fitted edge plane (single point, 2 sigma): a slightly domed top cannot be excluded.'),
 bore=dict(d_mm=R3(2 * r_bore), sigma_d_mm=0.2, shape='D-shaped (round bore with one flat)', flat_distance_from_axis_mm=R3(d_flat), sigma_flat_mm=0.15, across_flat_mm=R3(r_bore + d_flat), flat_outward_normal_azimuth_deg=R3(A['az_flat']),
           d_round_from_circle_fit_mm=R3(2 * r_bore_fit), d_round_from_half_level_contour_mm=R3(2 * r_bore_c), per_photo=A['bore'], nominal_suggestion='6.0 mm D-bore, 4.5 mm across the flat (standard 6 mm D-shaft)', through=True, through_assumed=True,
           notes='The opening contours of all three photos, back-projected onto the boss-top plane and overlaid in the common fan frame (bore_fanframe.png), coincide to ~0.1 mm although the cameras look from azimuths 80 deg apart: the flat is geometry, not lighting. A faint ring at r~3.8 mm around the bore (photo 02) may be a small chamfer or lip; not modelled.'),
 dimples=dict(count=3, radial_position_mm=R3(np.mean([d['r'] for d in dimp]) * s), radial_positions_mm=[R3(d['r'] * s) for d in dimp], sigma_radial_mm=0.4, diameter_mm=1.5, sigma_diameter_mm=0.3,
              azimuths_deg=[R3(d['az']) for d in dimp], azimuth_spacings_deg=[R3(v) for v in dsp], z_mm=[R3(d['z'] * s) for d in dimp], on='recess floor',
              description='small ring-shaped witness marks (dark ring ~1.5 mm with bright centre: ejector-pin or gate vestiges), 120 deg apart; triangulated 0.0-0.4 mm below the floor plane (shallow pits or just noise)',
              azimuth_reference='common fan frame of the cameras below; relative to the bore flat normal (%.1f deg) the dimples are at %s deg' % (A['az_flat'], [R3((d['az'] - A['az_flat']) % 360) for d in dimp])),
 bottom=dict(lip_or_flange=None, note='no flange or lip is visible at the open end in any photo; faint rectangular outlines (mould-insert witness lines, ~4 x 5 mm) on the wall next to the high-edge root of each blade; rim plane assumed perpendicular to the axis'),
 underside=dict(assumed=True, source='video frames f0583/v0606 (224x128 px), proportions only',
                wall_thickness_mm=dict(value=T_WALL, assumed=True, note='video: ~0.03 x OD (2.3 +- 1.2 mm)'),
                shaft_sleeve=dict(outer_d_mm=R3(2 * R_SLEEVE), bottom_z_mm=Z_SLEEVE_BOT, assumed=True, note='video: sleeve OD ~0.15 x OD; length not measurable (taken as about half the cup depth)'),
                boss_pocket=dict(assumed=True, note='boss modelled as a hollow shell; its underside edge (d ~%.0f mm) matches the "inner ring" seen in the video at 0.25 +- 0.05 x OD' % (2 * inner[-2][0])),
                radial_ribs=dict(count=6, spacing_deg=60, thickness_mm=1.2, height_below_floor_underside_mm=3.0, r_inner_mm=R3(R_SLEEVE), r_outer_mm=R3(0.76 * Ro), assumed=True, angular_phase_vs_blades=None, note='4 ribs clear + 2 faint in f0583; ribs are low; phase relative to the blades not determined'),
                posts=dict(count=6, radial_position_mm=R3(0.76 * Ro), diameter_mm=R3(0.035 * 2 * Ro), height_mm=8.0, assumed=True, note='one small round post at the outer end of each rib, standing clear of the wall (video: r = 0.76 +- 0.06 R, d = 0.035 +- 0.015 OD); height guessed (taller than the ribs)')),
 profile_polyline=dict(description='closed half cross-section in the (r, z) plane for a revolve about the Z axis, ordered: bore top -> over the visible top surface -> down the outer wall -> bottom rim -> assumed inner surface (uniform %.1f mm shell) -> assumed shaft sleeve -> back up the bore. Each vertex is a sharp corner to be rounded with fillet_r_mm. Ribs, posts, dimples and the bore D-flat are not axisymmetric and are listed separately.' % T_WALL,
                       vertices=poly),
 cameras=dict(convention='X_cam = R X_fan + t, u = f Xc/Zc + cx, v = f Yc/Zc + cy; all three cameras share ONE fan frame (rotation about Z fixed by multi-view point features; fan X = the in-plane direction that projects toward image +u in photo 01)', **cams_nom),
 residuals_px=dict(note='signed perpendicular distance of the supporting edge points to the projected model feature (+ = outside / larger radius); "fit_sets" are the sets the nominal fit used, "scene_hub_edges_npz" are ALL current scene point sets evaluated against the same model (independent check)',
                   fit_sets=resid, scene_hub_edges_npz=resid_scene,
                   point_features_rms_px=R3(np.sqrt(np.mean([e ** 2 for v in prep.values() for ee in v['err_px'].values() for e in ee])))),
 landmarks_mm=dict(note='multi-view point features triangulated in the common fan frame (ink strokes tied to z = 0); usable to fix the rotation about Z in other fits', points=landmarks),
 focal_length_study=dict(note='joint fit repeated with f free (nominal: weak prior f01 = 1060 px +- 7.5 % from the steel rule), f free without prior, f fixed to 0.8/1.0/1.3 x image height for all photos, and analysis variants (floor-edge definition, rim weight, point-feature weight, scene step point sets). Every row uses its own rule-based scale at the nominal bench gap.',
                         runs=alt, formal_sigma_ln_f=A['sig_f_formal'],
                         conclusion='cost rises monotonically with f (935 free, 988 at 0.8H, 1033 at 1.0H, 1133 at 1.3H); the rule in photo 01 is 19.04 mm (= 3/4 in) wide at the fitted f01 but 20.4 / 21.8 mm at 1.0H / 1.3H, the hub axis would be 10 / 15 deg off the bench normal and the wall draft negative: f ~ 0.63 H (01), 0.75 H (02), 0.83 H (05) preferred, 1.3 H disfavoured'),
 uncertainty_budget={k: dict(nominal=R3(nm[k]), sigma=R3(SIG[k][0]), **SIG[k][1]) for k in A['KEYS']},
 cross_checks=dict(
    strips_10mm_pitch_photos_02_05=dict(per_photo=A['strip'], rule_based_mm_per_unit=round(float(s), 4),
        note='cut centre-lines of the laid-out strips back-projected with the joint cameras onto a bench plane perpendicular to the fan axis 4 mm below the hub rim (strip edges 1.5 mm above the bench). If the strips were laid with their original 10 mm pitch the scale is 1.013 (02) / 0.989 (05) mm per unit, i.e. hub OD 79.9 / 78.0 mm; if they abut with 0.5 mm kerf loss per cut, 0.963 / 0.940 (OD 75.9 / 74.1). The rule-based value (%.4f, OD %.1f) lies inside this bracket; the 2.4 %% difference between 02 and 05 shows the accuracy of the transfer.' % (s, 2 * Ro)),
    bore_as_gauge='if the bore is a standard 6.00 mm D-bore the scale would be %.4f mm/unit (contour) .. %.4f (circle fit): consistent with the rule (%.4f)' % (3.0 / A['r_bore_c'], 3.0 / g['r_bore'], s),
    z_gauge_test=G, z_gauge_test_note='cameras from sharp circles (boss top/base, floor edge, bore) + points only, ink strokes free in 3D: height of the ink (annular face) above the recess floor / of the boss top above the ink, in model units',
    scene_reports=dict(photo01_rule=dict(hub_OD_mm=sc_scene['best_estimate']['hub_outer_diameter_mm'], wall_height_mm=sc_scene['best_estimate']['wall_height_top_face_to_bottom_rim_mm'], boss_top_above_face_mm=sc_scene['best_estimate']['boss_top_above_annular_top_face_mm']),
                       photo02_strips=dict(hub_OD_mm_f1p0=sc2['summary_spread_over_f']['hub_outer_diameter_mm']['f1p0']),
                       photo05_strips=dict(hub_OD_mm=sc5['best_estimate']['hub_outer_diameter_mm'], wall_height_mm=sc5['best_estimate']['wall_height_top_face_to_bottom_rim_mm'])),
    single_photo_analyses=dict(
        note='heights from the single-photo coaxial-ellipse analyses of the scene agents / verifiers (their z = 0 is the SOFT recess-top shading edge, which lies partway down the rounded step corner, so their recess is shallower and their boss prouder than in the ink/shoulder gauge used here)',
        photo01_verified=dict(recess_depth_mm=sc_scene['best_estimate'].get('recess_step_depth_mm'), boss_height_above_floor_mm=sc_scene['best_estimate'].get('boss_height_above_recess_floor_mm'), boss_top_above_face_mm=sc_scene['best_estimate'].get('boss_top_above_annular_top_face_mm'),
                              wall_height_mm=sc_scene['best_estimate'].get('wall_height_top_face_to_bottom_rim_mm'), hub_OD_mm=sc_scene['best_estimate'].get('hub_outer_diameter_mm'), bore_d_mm=sc_scene['best_estimate'].get('bore_diameter_round_part_mm'), bore_across_flat_mm=sc_scene['best_estimate'].get('bore_across_flat_mm')),
        photo02_f1p0=dict(recess_depth_mm=sc2['summary_spread_over_f']['recess_floor_depth_below_top_face_mm']['f1p0'], boss_top_above_face_mm=sc2['summary_spread_over_f']['boss_top_z_mm']['f1p0'], hub_OD_mm=sc2['summary_spread_over_f']['hub_outer_diameter_mm']['f1p0']),
        photo05=dict(recess_depth_mm=sc5['best_estimate']['recess_step_depth_mm'], boss_height_above_floor_mm=sc5['best_estimate']['boss_height_above_recess_floor_mm'], boss_top_above_face_mm=sc5['best_estimate']['boss_top_above_annular_top_face_mm'], hub_OD_mm=sc5['best_estimate']['hub_outer_diameter_mm']),
        this_joint_fit=dict(recess_depth_mm=R3(-z_f), boss_height_above_floor_mm=R3(z_bt - z_f), boss_top_above_face_mm=R3(z_bt), wall_height_mm=R3(-zb), hub_OD_mm=R3(2 * Ro))),
    video=dict(hub_height_over_diameter_video=0.36, hub_height_over_diameter_fit=R3(-zb / (2 * Ro)), note='video value includes the D sin(e) term of the low viewpoint: consistent')),
 handwriting_11mm=dict(reading='scribbled-out mark, then two digit-like strokes and "mm": most likely "11 mm"; "1.1 mm" cannot be excluded (see handwriting.png)',
    candidates_11mm={'radial width of the flat recessed floor (boss base to recess floor edge)': R3(r_rf - r_bb), 'radial width of the rim from the recess top edge to the outer wall (the band the note is written on)': R3(Ro - r_rt), 'boss top radius': R3(r_bt)},
    candidates_1p1mm={'boss top proud of the annular face': R3(z_bt), 'note': 'nominal 0.7 mm, 1.0-1.2 mm in the f = 1.0-1.3 H solutions; blade or wall thickness (not measurable here) are other candidates'}),
 assumptions=['ideal pinhole, principal point at the image centre, no distortion (the photos are crops: an off-centre principal point would bias tilt-dependent heights)',
              'hub is a body of revolution; outer body = flat top + circular shoulder fillet + straight drafted wall + sharp bottom rim',
              'floor edge = centre of the thin dark dirt line where it exists, else the gradient edge of the shaded step band (own polar traces, same definition in all photos)',
              'recess top edge = outer boundary of the shaded step band (soft); the boss base is tied to the floor height',
              'ink strokes of the handwriting lie on the annular face (z = 0)', 'rule graduated face 0.8 mm above the bench; bench plane = rule plane',
              'bench 6 mm (4..8) below the hub bottom-rim centre in photo 01', 'underside: every dimension assumed (uniform 2 mm shell, sleeve, ribs, posts)'],
 inputs_state=dict(scene_file_mtimes_utc=mt, verify_reports_present={sc: os.path.exists(f'{W}/{sc}/verify_report.json') for sc in ('scene01', 'scene02', 'scene05')},
                   note='all scene data loaded fresh by the scripts; the final run used the verifier-corrected scene01 hub_edges.npz (bore re-traced, recess/boss sets corrected)'),
 files=dict(overlays=['hub_overlay_01.png', 'hub_overlay_02.png', 'hub_overlay_05.png'], overlays_with_points=['hub_overlay_01_points.png', 'hub_overlay_02_points.png', 'hub_overlay_05_points.png'], section='hub_section.png',
            extra=['bore_fanframe.png', 'dimples_rect.png', 'handwriting.png', 'pb_step_ov.png', 'pb_boss_ov.png', 'pb_shoulder_ov.png'],
            scripts='fitlib.py fitlib2.py fitlib3.py fitlib4.py trace.py scale.py strips_scale.py run_all.py (A, B) bore.py gauge_test.py assemble.py finalize.py'))
tmp = f'{OUT}/hub_profile.json.tmp'
json.dump(J, open(tmp, 'w'), indent=1, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o)); os.replace(tmp, f'{OUT}/hub_profile.json')
# ------------------------------------------------------------------ overlays
CR = {'01': (325, 445, 645, 765), '02': (255, 225, 545, 525), '05': (335, 300, 680, 660)}
for p in cams:
    OV.CROP[p] = CR[p]
    c = OV.overlay(p, cams[p], g, nom['X'], S=4)
    cv2.imwrite(f'{OUT}/hub_overlay_{p}.tmp.png', c); os.replace(f'{OUT}/hub_overlay_{p}.tmp.png', f'{OUT}/hub_overlay_{p}.png')
    c = OV.overlay(p, cams[p], g, None, S=4, pts_obs=nom['obs'][p], names=False)
    cv2.imwrite(f'{OUT}/hub_overlay_{p}_points.tmp.png', c); os.replace(f'{OUT}/hub_overlay_{p}_points.tmp.png', f'{OUT}/hub_overlay_{p}_points.png')
# ------------------------------------------------------------------ section drawing
def rounded(vs):
    """polyline with circular fillets at the vertices of a closed polygon"""
    P = np.array([[v['r_mm'], v['z_mm']] for v in vs]); F = [v['fillet_r_mm'] for v in vs]; out = []
    n = len(P)
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; f = F[i]
        u1 = (a - b) / np.linalg.norm(a - b); u2 = (c - b) / np.linalg.norm(c - b)
        ang = np.arccos(np.clip(u1.dot(u2), -1, 1))
        if f <= 0 or ang > np.pi - 1e-3: out.append(b); continue
        d = min(f / np.tan(ang / 2), 0.45 * np.linalg.norm(a - b), 0.45 * np.linalg.norm(c - b)); f2 = d * np.tan(ang / 2)
        p1, p2 = b + u1 * d, b + u2 * d; bis = (u1 + u2) / np.linalg.norm(u1 + u2); cen = b + bis * (f2 / np.sin(ang / 2))
        a1 = np.arctan2(*(p1 - cen)[::-1]); a2 = np.arctan2(*(p2 - cen)[::-1]); da = (a2 - a1 + np.pi) % (2 * np.pi) - np.pi
        for t in np.linspace(0, 1, 12): out.append(cen + f2 * np.array([np.cos(a1 + t * da), np.sin(a1 + t * da)]))
    return np.array(out)
RP = rounded(poly)
fig, ax = plt.subplots(figsize=(15, 10.5))
ax.fill(RP[:, 0], RP[:, 1], color='#c9d6e8', ec='none'); ax.fill(-RP[:, 0], RP[:, 1], color='#e6ebf2', ec='none')
vis = rounded(poly)  # outline: measured part solid, assumed part dashed
k_meas = [i for i, v in enumerate(poly) if not v['assumed']]
meas = np.array([[v['r_mm'], v['z_mm']] for v in poly if not v['assumed']])
ax.plot(RP[:, 0], RP[:, 1], color='#7a8699', lw=0.8, ls='--'); ax.plot(-RP[:, 0], RP[:, 1], color='#b4bcc8', lw=0.6, ls='--')
# measured surface (rounded) = part of RP between bore_top and the outer rim
iend = np.argmin(np.hypot(RP[:, 0] - rb, RP[:, 1] - zb)); ax.plot(RP[:iend + 1, 0], RP[:iend + 1, 1], color='#1f3a5f', lw=2.0, label='measured (3 photos, joint fit)')
ax.plot([], [], color='#7a8699', lw=0.8, ls='--', label='assumed underside (video proportions)')
ax.axvline(0, color='k', lw=0.6, ls='-.')
def hd(r, z, txt, dy=3.0, col='#1f3a5f'):
    ax.annotate('', xy=(r, z), xytext=(0, z), arrowprops=dict(arrowstyle='<->', color=col, lw=0.8)); ax.text(r / 2, z + 0.25, txt, ha='center', va='bottom', fontsize=8, color=col)
lev = z_bt + 2.5
for r, lab, zz in [(Ro, 'OD top %.1f ± %.1f (r %.2f)' % (2 * Ro, 2 * SIG['R_out'][0], Ro), 14.5), (r_ann, 'flat face to Ø%.1f' % (2 * r_ann), 12.3), (r_rt, 'recess top Ø%.1f ± %.1f' % (2 * r_rt, 2 * np.hypot(SIG['r_rt'][0], 0.3)), 10.1),
                   (r_rf, 'recess floor Ø%.1f ± %.1f' % (2 * r_rf, 2 * SIG['r_rf'][0]), 7.9), (r_bb, 'boss base Ø%.1f ± %.1f' % (2 * r_bb, 2 * SIG['r_bb'][0]), 5.7), (r_bt, 'boss top Ø%.1f ± %.1f' % (2 * r_bt, 2 * SIG['r_bt'][0]), 3.5)]:
    hd(r, zz, lab); zf_ = {Ro: zt, r_ann: 0, r_rt: 0, r_rf: z_f, r_bb: z_f, r_bt: z_bt}[r]; ax.plot([r, r], [zf_, zz], color='#1f3a5f', lw=0.4, ls=':')
ax.annotate('bore Ø%.1f ± 0.2, D-flat %.2f from axis\n(≈ 6 mm D-shaft, 4.5 across flat)' % (2 * r_bore, d_flat), xy=(r_bore, z_bt), xytext=(-30, 6), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
ax.annotate('boss top z = +%.2f ± %.2f' % (z_bt, max(SIG['z_bt'][0], 0.3)), xy=(r_bt * 0.6, z_bt), xytext=(-37, 2.0), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
ax.annotate('recess floor z = %.2f ± %.2f\n(boss %.2f ± %.2f above floor)' % (z_f, SIG['z_f'][0], z_bt - z_f, SIG['boss_height'][0]), xy=(20, z_f), xytext=(-37, -7.5), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
ax.annotate('shoulder fillet R%.1f ± %.1f' % (rho, SIG['rho'][0]), xy=(Ro - 0.29 * rho, -0.29 * rho), xytext=(Ro + 3, 4), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
ax.annotate('', xy=(Ro + 7, 0), xytext=(Ro + 7, zb), arrowprops=dict(arrowstyle='<->', color='#1f3a5f', lw=0.8)); ax.text(Ro + 8.3, zb / 2, 'wall height %.1f ± %.1f' % (-zb, SIG['z_bot'][0]), rotation=90, va='center', fontsize=8, color='#1f3a5f')
ax.annotate('bottom rim Ø%.1f (draft %.1f° ± %.1f°)' % (2 * rb, g['draft_deg'], SIG['draft_deg'][0]), xy=(rb, zb), xytext=(Ro - 14, zb - 3.5), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
ax.annotate('step wall %.0f° from axis,\nrounded top corner' % step_angle, xy=(0.5 * (r_rt + r_rf), 0.5 * z_f), xytext=(Ro + 3, -9), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
ax.annotate('3 dimples Ø1.5 at r %.1f (120°)' % (np.mean([d['r'] for d in dimp]) * s), xy=(np.mean([d['r'] for d in dimp]) * s, z_f), xytext=(8, -9.5), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
ax.plot([np.mean([d['r'] for d in dimp]) * s], [z_f], 'v', color='#b03060', ms=5)
ax.text(-R_SLEEVE - 1, Z_SLEEVE_BOT - 1.5, 'assumed: shell %.1f mm, sleeve Ø%.1f to z = %.0f,\n6 radial ribs + 6 posts (Ø%.1f at r %.1f), not drawn' % (T_WALL, 2 * R_SLEEVE, Z_SLEEVE_BOT, 0.07 * Ro, 0.76 * Ro), fontsize=8, color='#7a8699', ha='right', va='top')
ax.set_aspect('equal'); ax.set_xlim(-45, 56); ax.set_ylim(zb - 7, 17); ax.set_xlabel('r (mm)'); ax.set_ylabel('z (mm), 0 = flat annular top face, +z out of the closed face'); ax.grid(alpha=0.25, lw=0.4)
ax.set_title('Fan hub half cross-section (right: dimensioned half; left: mirror) — joint 3-photo fit, scale from the steel rule in photo 01 (%.4f mm/unit, bench %.0f mm below rim; ±%.1f %%)' % (s, A['G_NOM'], 100 * A['SIG_SCALE']), fontsize=9)
ax.legend(loc='lower right', fontsize=8)
plt.tight_layout(); plt.savefig(f'{OUT}/hub_section.tmp.png', dpi=110); os.replace(f'{OUT}/hub_section.tmp.png', f'{OUT}/hub_section.png')
print('written. OD %.2f height %.2f rho %.2f recess %.2f boss_z %.2f bore %.2f' % (2 * Ro, -zb, rho, -z_f, z_bt, 2 * r_bore))
for v in poly: print('  ', v)
