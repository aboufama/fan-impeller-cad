# Applies the verifier's fixes to scene02 (atomic replaces, originals kept as <name>.orig).
# Inputs: outputs of the patched author pipeline (verify_scale2_patched.py = scale2.py with the bench-height / hub-diameter fix,
# run through final_scale.py in a scratch copy of this directory) passed as argv[1] = scratch dir.
import json, os, sys, shutil, pickle, numpy as np, cv2
from matplotlib.path import Path
from scipy import ndimage as ndi
from verify_lib import *
from verify_ell import ell_dist
SCR=sys.argv[1]
def backup(name):
    if not os.path.exists(D+name+'.orig'): shutil.copy2(D+name,D+name+'.orig')
def load(name): return json.load(open(D+name))
P=pickle.load(open(D+'verify_pose_out.pkl','rb')); S=pickle.load(open(D+'verify_sil_out.pkl','rb')); rim=pickle.load(open(D+'verify_rim_ell.pkl','rb'))
SC=pickle.load(open(D+'verify_scale_out.pkl','rb'))
allo=S['allo']; arcs=S['arcs']
# ---------------------------------------------------------------- A. mask_fan.png : exact pixel-centre raster of contour_fan.json
c=np.array(load('contour_fan.json')['points'])
old=cv2.imread(D+'mask_fan.png',0)>0; H,W=old.shape
yy,xx=np.mgrid[0:H,0:W]
new=Path(c).contains_points(np.stack([xx.ravel(),yy.ravel()],1)).reshape(H,W)
lab,n=ndi.label(new); assert n==1 and not (ndi.binary_fill_holes(new)&~new).any()
backup('mask_fan.png'); atomic_png(new.astype(np.uint8)*255,D+'mask_fan.png')
mask_change=dict(old_px=int(old.sum()),new_px=int(new.sum()),removed_px=int((old&~new).sum()),added_px=int((new&~old).sum()))
print('mask',mask_change)
# ---------------------------------------------------------------- B. hub.json
hub=load('hub.json'); backup('hub.json')
F={f['name']:f for f in hub['features']}
e=rim[(1.0,False)]; d,t=ell_dist(arcs['bottom_rim'],e)
f=F['wall_bottom_rim']; orig={k:f[k] for k in ('cx','cy','a','b','theta_deg','n_points','rms_px','arc_coverage_deg','confidence','fit_type')}
f.update(cx=round(e['cx'],3),cy=round(e['cy'],3),a=round(e['a'],3),b=round(e['b'],3),theta_deg=round(e['theta_deg'],3),n_points=int(len(d)),rms_px=round(float(np.sqrt((d**2).mean())),3),
         arc_coverage_deg=float(round(np.ptp(np.unwrap(np.deg2rad(t)))*180/np.pi,0)),confidence=0.5,
         fit_type='VERIFIER: projection of the rim circle of a surface-of-revolution outline model (cylinder radius Ro + rounded shoulder + rim at z=-h) fitted to the far silhouette arcs, the LEFT wall silhouette and the bottom arc with the pose of the coaxial top circles, f = 1.0 H (verify_sil_run.py)')
f['fit_author_orig']=orig
f['f_dependence']={f'{fr:.1f}':{k:round(v,3) for k,v in rim[(fr,False)].items()} for fr in (0.7,1.0,1.4)}
f['verify_note']=('Replaced by the verifier. The original constrained fit (kept in fit_author_orig) matched the visible bottom arc (u 368-419) but used the lower-right arc inside the blade-2 scar zone and was 5 % too small '
                  '(a=114.9 px; a rim circle of the hub radius must project to a~120.7 px): it lay 2-3 px inside the left wall foot and up to 13 px off on the hidden side, and its centre implied a wall height of 29.8 mm instead of 26.6 mm. '
                  'The new ellipse agrees with the old one to <0.5 px on the visible bottom arc. Wall height / hub radius = 0.664 (photo 01: 0.662).')
f['description']=f['description']+' [verifier: ellipse replaced, see verify_note]'
b=F['boss_top_edge']
b['verify']=dict(free_fit_290deg=dict(cx=393.75,cy=351.79,a=40.39,b=35.30,theta_deg=-17.95,rms_px=0.28),
                 joint_perspective_model_f1p0=dict(cx=393.56,cy=351.43,a=40.28,b=35.84,theta_deg=-18.31),
                 note='Independent ray/gradient edge points agree with this ellipse to +-0.2 px on the near/side arc (screen angles 330..210 deg). On the far side (270-330 deg) a weak edge (2-10 grey levels) lies 0.4-1.6 px INSIDE this ellipse: the far cone wall may be visible as a 1-2 px dark line rather than exactly hidden. Uncertainty of cy +-0.4 px and b +-0.5 px; boss-top height above the annular face 1.8-2.1 mm (f=1.0 H).')
r=F['recess_top_edge']
r['verify']=dict(free_fit_far_arc_180deg=dict(cx=395.69,cy=356.78,a=91.08,b=81.95,theta_deg=-16.62,rms_px=0.22),
                 joint_perspective_model_f1p0=dict(cx=395.14,cy=355.94,a=90.82,b=80.92,theta_deg=-18.28),
                 note='Far arc confirmed to 0.3 px. Near side (no edge): a faint highlight ridge peaks 0.5-1.5 px OUTSIDE this ellipse and brightness levels off 2-3 px outside, so the extrapolated near side is good to about -0.5/+1.5 px (b +-0.5 px, cy +-0.4 px).')
bo=F['bore']
bo['verify']=dict(round_arc_fit_half_level=dict(cx=393.53,cy=351.06,a=10.09,b=9.01),round_arc_fit_gradient_max=dict(cx=393.47,cy=350.46,a=10.09,b=9.02),
                  chord_distance_below_centre_over_b=[0.43,0.53],
                  note='Round arc confirmed (a = 10.0 +-0.15 px, cy 350.5-351.3). D-shape supported across photos: in photo 01 (fan turned by ~85 deg relative to the camera) the flat is on the screen-left side, i.e. it keeps its azimuth relative to the handwriting (flat normal ~100-110 deg clockwise from the handwriting, seen from +Z) and does not follow the camera: a real D-flat, not a viewing artefact. Flat position is NOT consistent: 0.43-0.53 R here, 0.43 R in photo 05, 0.76 R in photo 01.')
bo['confidence']=0.6
lw=arcs['left_wall']; m=lw.mean(0); u,s,vt=np.linalg.svd(lw-m); dv=vt[0]*(-1 if vt[0][1]>0 else 1)
hub['side_wall_tangent_lines']['left_verify']=dict(through=[round(float(m[0]),2),round(float(m[1]),2)],direction=[round(float(dv[0]),4),round(float(dv[1]),4)],angle_deg=round(float(np.degrees(np.arctan2(dv[1],dv[0]))),2),rms_px=round(float(np.sqrt((((lw-m)@vt[1])**2).mean())),3),n_points=int(len(lw)),
     note='verifier: total-least-squares line through contour points 1598-1648 (6/4 points trimmed at the junctions); 0.6 deg from the author line, <0.4 px apart over the segment')
hub['side_wall_tangent_lines']['verify_note']=('The right line lies in the blade-2 scar zone: against the outline model fitted without it (left wall + far arcs + bottom arc) the right silhouette is 0..2.5 px INSIDE the predicted intact wall for f = 1.0 H (about 0 on average for f = 0.7 H), i.e. the wall is more likely cut into than carrying a protruding stub. '
     'The convergence of the two lines therefore does not fix f: with the left wall alone a straight cylinder prefers f = 1.0-1.4 H (best 1.1-1.2), and 0.5-1 deg of mould draft would allow 0.8-0.9 H.')
hub['notes']=hub['notes']+' [Verified 02 Dec: all ellipses re-fitted independently (ray gradient maxima + robust geometric fit, and a joint perspective model of coaxial circles); recess_floor_edge, boss_base, recess_top_edge(far arc), bore arc and wall_silhouette_far agree to <=0.3 px; wall_bottom_rim was replaced; step directions (down into the recess, up the boss) and the D-shaped bore are confirmed.]'
atomic_json(hub,D+'hub.json')
# ---------------------------------------------------------------- C. scale.json + rectified outlines (patched author pipeline)
old=load('scale.json'); new=json.load(open(SCR+'/scale.json'))
assert set(old.keys())<=set(new.keys())
n10=new['per_focal_length']['1.0']['dims']
new['method']=new['method'].replace('(2) Bench plane = plane perpendicular to the fan axis at z = z(bottom rim): the hub is assumed to stand on its open rim and its top face to be parallel to the bench.',
   '(2) Bench plane = plane perpendicular to the fan axis at z = z(bottom rim): the hub is assumed to stand on its open rim and its top face to be parallel to the bench. [VERIFIER FIX: z(bottom rim) is now the wall height of the outline model (0.945-0.947 units for all f = 26.6 mm at f = 1.0 H) instead of the free bottom-rim circle fit (27.1/29.8/31.0 mm at f = 0.7/1.0/1.4 H), which was biased by scar-zone points.]')
assert 'VERIFIER FIX' in new['method']
new['focal_length_hint']['plausible_range_author_orig']=new['focal_length_hint']['plausible_range']
new['focal_length_hint']['plausible_range']=[0.8,1.4]
new['focal_length_hint']['note']=new['focal_length_hint']['note']+' [VERIFIER: range widened from 0.9-1.15 to 0.8-1.4. The right line is in the blade-2 scar zone (0..2.5 px inside the intact outline) and the wall may have draft; the left wall alone with a straight cylinder gives residual std 0.90/0.66/0.46/0.31/0.23/0.23/0.36 px for f = 0.7/0.8/0.9/1.0/1.1/1.2/1.4 H; the coaxial top circles do not constrain f (cost flat within 7 % over 0.6-1.6 H).]'
new['uncertainty']['components']=new['uncertainty']['components']+' [VERIFIER: an independent implementation (own edge points, pose fit, outline model and pitch sampling) gives mm_per_unit 28.38 instead of 28.14 at f = 1.0 H (+0.9 %, pitch-sampling noise) and hub OD 80.9 mm; bench 1 mm lower than the rim changes the hub OD by -0.24 mm.]'
new['uncertainty']['heights']=new['uncertainty']['heights'].replace('bottom rim z is poorly constrained (-26 to -30 mm) because only 60 deg of it is visible','bottom rim z from the outline model is -26.6 mm at f = 1.0 H (+-1 mm; photo 01 gives 26.0 +-1.2 mm); the free bottom-rim circle fit (-27 to -31 mm) is biased and no longer used')
fw=(n10['recess_floor_edge_diameter_mm']-n10['boss_base_diameter_mm'])/2; rw=(n10['hub_outer_diameter_mm']-n10['recess_top_edge_diameter_mm'])/2
new['handwriting_11mm']['note']=('No single hub feature measured here is 1.1 mm: recess depth 1.8 mm, boss top +2.1 mm, boss cone height ~4.1 mm, shoulder radius 3.5-4.2 mm, bore diameter ~6.1 mm, bore flat ~1.5 mm from the axis (low confidence), dimple circle radius ~21 mm. '
   'A value of 1.1 mm would be plausible for the blade thickness (not measurable in this photo). Candidates for 11 mm at f = 1.0 H: radial width of the recessed floor ring between boss base and floor edge = %.1f mm; '
   'radial width of the annular rim on which the note is written, from recess top edge to the outer wall = %.1f mm. Neither is certain. [numbers updated by the verifier]')%(fw,rw)
vs={}
for (fr,dr),v in SC.items():
    if dr: continue
    vs[f'{fr:.1f}']=dict(mm_per_unit=round(v['mm_per_unit'],3),hub_outer_diameter_mm=round(v['hub_OD_mm'],2),wall_height_mm=round(v['wall_height_mm'],2),shoulder_radius_mm=round(v['shoulder_radius_mm'],2),
                         recess_top_edge_diameter_mm=round(v['recess_top_D_mm'],2),recess_depth_mm=round(v['recess_depth_mm'],2),boss_top_z_mm=round(v['boss_top_z_mm'],2),strip_pitch_mm=[round(float(x),2) for x in v['pitch_mm']],
                         outline_model_units=dict(Ro=round(allo[(fr,False)]['Ro'],4),rho=round(allo[(fr,False)]['rho'],4),h=round(allo[(fr,False)]['h'],4)))
new['verification']=dict(
   by='adversarial verifier (independent implementation: verify_ell*.py, verify_pose*.py, verify_sil*.py, verify_scale.py)',
   changes_applied=['bench plane height = outline-model wall height (was free bottom-rim fit)','hub_outer_diameter_mm = cylinder-wall diameter of the outline model (was the far-silhouette circle, which sits on the shoulder roundover and is 0.7 % smaller; old quantity kept as far_silhouette_circle_diameter_mm)','all mm values, rectified outlines and strip/loose-blade dimensions regenerated with the new bench height (changes 0 % at f=0.7 H, +1.2 % at 1.0 H, +1.2 % at 1.4 H)'],
   author_orig_f1p0=dict(mm_per_unit=old['per_focal_length']['1.0']['mm_per_unit'],hub_outer_diameter_mm=old['per_focal_length']['1.0']['dims']['hub_outer_diameter_mm'],hub_top_height_above_bench_mm_assumed=old['per_focal_length']['1.0']['hub_top_height_above_bench_mm_assumed']),
   independent_rederivation_by_f=vs,
   assumptions='pinhole, principal point at image centre; hub stands on its open rim on the bench; strips lie 3 mm above the bench on average; regression slope of the 6 cut-centreline positions = 10 mm (gap between laid-out strips = saw kerf); straight cylindrical wall (no draft)',
   sensitivity=dict(hub_OD_mm_per_mm_bench_height=-0.242,hub_OD_mm_strip_height_0_vs_6mm=[80.20,81.62],hub_OD_mm_f_0p7_1p0_1p4=[vs['0.7']['hub_outer_diameter_mm'],vs['1.0']['hub_outer_diameter_mm'],vs['1.4']['hub_outer_diameter_mm']]),
   comparison='photo 01 (steel rule): hub OD 78.5 +-2.5 mm, wall height 26.0 +-1.2 mm; this photo after the fix: 80.2 mm (author pipeline) / 80.9 mm (verifier), +-2.5 mm (1 sigma, dominated by the 10 mm strip-pitch assumption)')
for name,obj in (('scale.json',new),('loose_blade_outline_mm.json',json.load(open(SCR+'/loose_blade_outline_mm.json'))),('strips_outline_mm.json',json.load(open(SCR+'/strips_outline_mm.json')))):
    o=load(name); assert set(o.keys())<=set(obj.keys()), name
    backup(name); atomic_json(obj,D+name)
# ---------------------------------------------------------------- D. stub.json
st=load('stub.json'); backup('stub.json')
st['removed_blades'][0]['protrusion_px']['verify_note']='verifier: relative to an outline model fitted without this zone the right silhouette (v 360-446) lies 0..2.5 px (mean 1.8 px at f = 1.0 H; ~0 at f = 0.7 H) INSIDE the intact wall: no protruding stub; the wall is more likely sawn slightly flat here (a lighter flat facet is visible at u 505-522, v 380-448).'
st['removed_blades'][1]['verify_note']='verifier: polylines checked on an 8x contrast-stretched crop, all within ~1 px. The outer edge of the sliver lies 1-3 px INSIDE the intact rim outline of the verifier model between u 430 and 505 (the saw also removed a little of the wall/rim there); the free tip hangs outside it.'
st['blade1_integrity']['verify_note']='verifier: confirmed. In photo 05 the gap between hub and blade 1 shows bench-coloured background, so the wedge is a real gap (kerf), not a shadow on an intact root; it lies entirely OUTSIDE the hub outline model. mask_fan still includes the wedge (as the author left it); it is covered by mask_ignore.'
atomic_json(st,D+'stub.json')
# ---------------------------------------------------------------- E. scene.json
sc=load('scene.json'); backup('scene.json')
nom=new['per_focal_length']['1.0']
sc['bench_scale_px_per_mm']['rectified_f1p0_u_v']=nom['px_per_mm_at_strips_bench_plane_u_v']; sc['bench_scale_px_per_mm']['hub_top_plane_f1p0_u_v']=nom['px_per_mm_at_hub_top_plane_u_v']
sc['key_dimensions_mm_f1p0']=dict(hub_outer_diameter=nom['dims']['hub_outer_diameter_mm'],fan_tip_diameter=2*nom['tip_circle_from_consistency']['tip_radius_mm'],loose_blade_length=nom['loose_blade']['length_rootchord_mid_to_tip_mm'],loose_blade_max_width=nom['loose_blade']['max_width_mm'])
sc['hub_ellipse_centre']['of']=sc['hub_ellipse_centre']['of'].replace('wall_silhouette_far (397.00,361.42)','wall_silhouette_far (397.00,361.42), wall_bottom_rim (%.2f,%.2f; verifier model)'%(e['cx'],e['cy']))
for i,nn in enumerate(sc['notes']):
    if nn.startswith('Hub outline ='): sc['notes'][i]=nn+' [verifier: only the left tangent is trustworthy; the right one is in the blade-2 scar zone and lies 0-2.5 px inside the intact outline; f is constrained only to about 0.8-1.4 x image height.]'
    if nn.startswith('Step directions'): sc['notes'][i]=nn+' [verifier: confirmed; boss top +1.8..2.1 mm; D-flat confirmed by its fixed azimuth relative to the handwriting in photo 01.]'
sc['notes']+=[
 'VERIFIED (adversarial pass): mask_fan/contour_fan checked on 26 tiles at 6x plus 12x junction zooms and against an independent gradient-maximum estimate along normals: signed bias -0.03 px (std 0.13 px; -0.14 px if the gradient is taken in linear light). No shadow leaks, no excluded shaded plastic, no holes. mask_fan.png was re-rasterised with the exact pixel-centre rule (114 boundary pixels removed, 0.05 px); contour_fan.json is unchanged.',
 'VERIFIED: hub ellipses re-fitted independently; all agree to <=0.3 px except wall_bottom_rim, which was replaced by a physically consistent rim ellipse (hub.json). scale.json and the rectified outlines were regenerated with the bench plane at the outline-model rim (26.6 mm below the top face instead of 29.8 mm): mm values grew by 1.2 % at f = 1.0 H; hub_outer_diameter is now the cylinder-wall diameter (80.2 mm; verifier re-derivation 80.9 mm; photo 01 says 78.5 +-2.5 mm).',
 'VERIFIED: the dark wedge beside blade 1 is a real gap (bench visible through it in photo 05) lying outside the hub outline; it is still inside mask_fan but covered by mask_ignore. Originals of every changed file are kept as <name>.orig; details in verify_report.json.']
sc['files']=sorted(set(sc['files'])|{'verify_report.json'})
atomic_json(sc,D+'scene.json')
pickle.dump(dict(mask_change=mask_change,rim_new=e,rim_old=orig,floor_ring_width=fw,rim_width=rw),open(D+'verify_apply_out.pkl','wb'))
print('applied')
