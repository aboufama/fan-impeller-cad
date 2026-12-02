# Update scale.json / scene.json with the verified values (originals kept as *.orig). Idempotent (starts from .orig).
import shutil
from verify_common import *
import verify_scale as VS
for fn in ('scale.json','scene.json'):
    if not os.path.exists(D+fn+'.orig'): shutil.copy2(D+fn,D+fn+'.orig')
S=json.load(open(D+'scale.json.orig')); SC=json.load(open(D+'scene.json.orig')); Hj=json.load(open(D+'hub.json'))
G=json.load(open(D+'verify_scale_grid.json')); B=json.load(open(D+'blades.json')); c=np.array(json.load(open(D+'contour_fan.json')))
fa={f['name']:f for f in Hj['features']}
sel=[g for g in G if g['axis_free'] and g['f'] in (1000.0,1123.0)]
def st(k): v=np.array([g[k] for g in sel]); return dict(min=round(float(v.min()),2),max=round(float(v.max()),2),mean=round(float(v.mean()),2))
summ={k:st(k) for k in ('OD','Hw','rho','D_recess_top','D_recess_floor','recess_depth','D_boss_top','boss_top_z','tilt_from_bench_normal','view_angle_axis_to_ray','px_per_mm_at_hub','rms_all')}
selx=[g for g in G if not g['axis_free'] and g['f'] in (1000.0,1123.0)]
od_fixed=[g['OD'] for g in selx]
print(json.dumps(summ,indent=0))
# tip radii with the verifier model
tips=np.array([[b['tip']['u'],b['tip']['v']] for b in B['blades']])
tipres={}
for f in (1000.0,1123.0):
    for g in (0.0,5.0,10.0):
        o,(K,O,a,e1,e2,dims,hull)=VS.run(f,g,True)
        Kinv=np.linalg.inv(K)
        for z in (-5.0,-13.0,-21.0):
            rr=[]
            for b in B['blades']:
                lo,hi=b['contour_index_range']; idx=np.arange(lo,hi+1) if hi>=lo else np.r_[np.arange(lo,len(c)),np.arange(0,hi+1)]
                rays=(Kinv@np.c_[c[idx],np.ones(len(idx))].T).T
                s=((O+z*a)@a)/(rays@a); X=rays*s[:,None]; d=X-O; rad=np.linalg.norm(d-np.outer(d@a,a),axis=1); rr.append(rad.max())
            tipres[(f,g,z)]=rr
for z in (-5.0,-13.0,-21.0):
    allr=np.array([tipres[k] for k in tipres if k[2]==z]); print('tip circle dia at z=%d: per-blade mean over grid %s ; overall mean %.1f min %.1f max %.1f'%(z,np.round(2*allr.mean(0),1),2*allr.mean(),2*allr.min(),2*allr.max()))
tip13=np.array([tipres[k] for k in tipres if k[2]==-13.0]); tip5=np.array([tipres[k] for k in tipres if k[2]==-5.0]); tip21=np.array([tipres[k] for k in tipres if k[2]==-21.0])
pxmm=summ['px_per_mm_at_hub']['mean']
bore=fa['bore']; bb=fa['boss_base']
be=S['best_estimate']; old_be=dict(be)
be.update(hub_outer_diameter_mm=78.5,hub_outer_diameter_uncertainty_mm=2.0,
  wall_height_top_face_to_bottom_rim_mm=round(summ['Hw']['mean'],1),wall_height_uncertainty_mm=1.3,
  shoulder_fillet_radius_mm=round(summ['rho']['mean'],1),shoulder_fillet_radius_uncertainty_mm=1.5,
  recess_top_edge_diameter_mm=round(summ['D_recess_top']['mean'],1),recess_top_edge_diameter_uncertainty_mm=1.5,
  recess_step_depth_mm=round(summ['recess_depth']['mean'],2),recess_step_depth_uncertainty_mm=0.45,
  recess_floor_edge_diameter_mm=round(summ['D_recess_floor']['mean'],1),recess_floor_edge_diameter_uncertainty_mm=1.3,
  boss_top_edge_diameter_mm=round(summ['D_boss_top']['mean'],1),boss_top_edge_diameter_uncertainty_mm=0.7,
  boss_height_above_recess_floor_mm=round(summ['boss_top_z']['mean']+summ['recess_depth']['mean'],1),boss_height_uncertainty_mm=0.5,
  boss_top_above_annular_top_face_mm=round(summ['boss_top_z']['mean'],1),boss_top_above_annular_top_face_uncertainty_mm=0.45,
  boss_base_diameter_mm=round(2*bb['a']/pxmm,1),boss_base_diameter_uncertainty_mm=1.5,
  bore_diameter_round_part_mm=round(2*bore['a']/pxmm,1),bore_diameter_uncertainty_mm=0.35,
  bore_flat_depth_mm=round(bore['flat_depth_inside_ellipse_px']/pxmm,1),bore_across_flat_mm=round((2*bore['a']-bore['flat_depth_inside_ellipse_px'])/pxmm,1),
  tip_circle_diameter_mm=round(float(2*tip13.mean()),0),tip_circle_diameter_uncertainty_mm=9,
  camera_tilt_axis_to_viewing_ray_at_hub_deg=round(summ['view_angle_axis_to_ray']['mean'],1),camera_tilt_uncertainty_deg=1.5,
  basis='VERIFIED/UPDATED by the adversarial verifier: f = 1000-1123 px, bottom-rim lift g = 0-10 mm, hub axis free, independent coaxial-circle model fitted to re-traced edges with the corrected recess identification (verify_scale.py, verify_scale_grid.json; rms 0.7 px). OD rises ~+0.35 mm per +100 px of f and falls ~0.26 mm per mm of g; all lengths scale together with those two unknowns. Values before verification are in scale.json.orig and under verification.best_estimate_before.')
be['recess_wall_radial_run_mm']=round((summ['D_recess_top']['mean']-summ['D_recess_floor']['mean'])/2,2)
S['handwriting']['candidates']='UPDATED BY VERIFIER. ~1.1 mm candidates: (a) height of the boss top above the annular top face, %.1f +- 0.45 mm; (b) blade thickness (visible edge faces ~3 px ~ 1 mm, +-0.4 mm). ~11 mm candidates: (c) radial width of the flat recess-floor ring between boss base and recess floor edge, (%.1f-%.1f)/2 = %.1f mm; (d) width of the annular top band incl. shoulder, (OD-recess top)/2 = %.1f mm. Recess depth is %.1f mm and boss height above the floor %.1f mm (not 1.1). Not decidable from this photo.'%(be['boss_top_above_annular_top_face_mm'],be['recess_floor_edge_diameter_mm'],be['boss_base_diameter_mm'],(be['recess_floor_edge_diameter_mm']-be['boss_base_diameter_mm'])/2,(be['hub_outer_diameter_mm']-be['recess_top_edge_diameter_mm'])/2,be['recess_step_depth_mm'],be['boss_height_above_recess_floor_mm'])
S['tip_circle_diameter_mm']['verifier_recheck']=dict(note='per-blade maximum radius of the blade contour back-projected onto planes z below the top face, verifier model, f=1000/1123, g=0/5/10, axis free',
   z_5mm_below_top=dict(min=round(float(2*tip5.min()),1),max=round(float(2*tip5.max()),1),mean=round(float(2*tip5.mean()),1)),z_13mm_below_top=dict(min=round(float(2*tip13.min()),1),max=round(float(2*tip13.max()),1),mean=round(float(2*tip13.mean()),1)),z_21mm_below_top=dict(min=round(float(2*tip21.min()),1),max=round(float(2*tip21.max()),1),mean=round(float(2*tip21.mean()),1)),
   per_blade_mean_dia_at_z13=[round(float(x),1) for x in 2*tip13.mean(0)])
S['tip_circle_diameter_mm']['best_estimate_mm']=be['tip_circle_diameter_mm']
S['verification']=dict(by='verify_scale.py / verify_apply_scale.py (adversarial verifier)',
   summary='Rule homography, inch labelling and tick positions confirmed independently (see verify_report.json). Hub OD re-derived with an independent implementation: %.1f mm mean (%.1f-%.1f) for f=1000-1123, g=0-10, axis free; %.1f-%.1f with the axis fixed to the rule-plane normal. The original best estimate 78.5 mm is confirmed. CHANGED: recess depth (2.9 -> %.2f mm), recess diameters, boss height above floor, bore diameter (5.0 -> %.1f mm) because the recess/bore features had been mis-identified/mis-fitted (see hub.json verification). The keys grid and spread_* still hold the ORIGINAL model grid (old feature identification): do not take recess/boss/bore values from them.'%(summ['OD']['mean'],summ['OD']['min'],summ['OD']['max'],min(od_fixed),max(od_fixed),be['recess_step_depth_mm'],be['bore_diameter_round_part_mm']),
   verifier_grid_axis_free_f1000_1123=summ,best_estimate_before=old_be,sensitivity=dict(OD_mm_per_100px_f=0.35,OD_mm_per_mm_g=-0.26,note='f range 1000-1300; beyond f~1300 the axis tilt needed grows to 6-10 deg'))
S['rule_scale']['px_per_mm_at_hub_top_plane_perpendicular_to_view']=round(pxmm,3)
S['fan_not_parallel_to_bench']['verifier']='Confirmed with corrected features: axis fixed to the rule-plane normal leaves rms 1.7-1.9 px (f=1000-1123), free axis 0.7 px with a tilt of %.1f-%.1f deg; alternatively a principal-point offset of the cropped photo.'%(summ['tilt_from_bench_normal']['min'],summ['tilt_from_bench_normal']['max'])
atomic_json(S,D+'scale.json',indent=1)
# ---- scene.json
mp=Hj['model_projected_ellipses']
SC['hub_ellipse_centre']=dict(recess_top_edge=[fa['recess_top_edge']['cx'],fa['recess_top_edge']['cy']],recess_floor_edge=[fa['recess_floor_edge']['cx'],fa['recess_floor_edge']['cy']],boss_top_edge=[fa['boss_top_edge']['cx'],fa['boss_top_edge']['cy']],wall_silhouette_far=[fa['wall_silhouette_far']['cx'],fa['wall_silhouette_far']['cy']],bore=[bore['cx'],bore['cy']],
   projected_fan_origin_model=mp['projected_fan_origin_px'],
   note='UPDATED BY VERIFIER. Ellipse centres are NOT projections of circle centres (perspective moves them down-screen, more for larger circles). projected_fan_origin_model = projection of the fan-frame origin from the verifier hub model (f=1123, +-1.5 px). blades.json tip radii/angles still use the ORIGINAL centre [481.02, 588.89] (kept as reference point hub_centre_used).')
SC['approx_tilt_deg']=dict(angle_between_fan_axis_and_viewing_ray_at_hub=be['camera_tilt_axis_to_viewing_ray_at_hub_deg'],uncertainty=1.5,
   from_ellipse_axis_ratios_weak_perspective=dict(recess_top_edge=round(float(np.degrees(np.arccos(fa['recess_top_edge']['axis_ratio']))),1),recess_floor_edge=round(float(np.degrees(np.arccos(fa['recess_floor_edge']['axis_ratio']))),1),boss_top_edge=round(float(np.degrees(np.arccos(fa['boss_top_edge']['axis_ratio']))),1),wall_silhouette_far=round(float(np.degrees(np.arccos(fa['wall_silhouette_far']['axis_ratio']))),1)),
   optical_axis_to_bench_normal_at_f1000_to_1123=SC['approx_tilt_deg']['optical_axis_to_bench_normal_at_f1000_to_1123'],fan_axis_tilt_from_rule_plane_normal_deg=[summ['tilt_from_bench_normal']['min'],summ['tilt_from_bench_normal']['max']])
SC['projected_plusZ_screen_direction']['alternatives']['verifier_model_axis_free_f1123']=mp['projected_axis_direction_plusZ']
SC['projected_plusZ_screen_direction']['alternatives']['minor_axis_of_recess_floor_edge']=[round(float(np.sin(np.radians(fa['recess_floor_edge']['theta_deg']))),3),round(float(-np.cos(np.radians(fa['recess_floor_edge']['theta_deg']))),3)]
SC['projected_plusZ_screen_direction']['best']=[-0.11,-0.994]; SC['projected_plusZ_screen_direction']['uncertainty_deg']=6
SC['projected_plusZ_screen_direction']['note']+=' VERIFIER: best = mean of the verifier free-axis model (-0.133,-0.991) and the minor-axis direction of the full-circle floor-edge ellipse (-0.091,-0.996); the old minor-axis alternative of the mis-merged recess_top_edge (-0.164,-0.986) is obsolete.'
notes=SC['notes']
for i,nn in enumerate(notes):
    if nn.startswith('Hub:'):
        notes[i]='Hub (CORRECTED BY VERIFIER): recess goes DOWN about %.1f mm via a SLOPED wall (top-edge dia ~%.1f mm, floor-edge dia ~%.1f mm; the thin dark line visible all round is the floor edge), central boss goes UP about %.1f mm from the recess floor (about %.1f mm proud of the annular face) with a conical/filleted flank; D-shaped bore of about %.1f mm (rim), flat on the screen-left side, %.1f mm across the flat; 3 ejector-like dimples on the recess floor at 120 deg; handwriting on the near side of the annular face.'%(be['recess_step_depth_mm'],be['recess_top_edge_diameter_mm'],be['recess_floor_edge_diameter_mm'],be['boss_height_above_recess_floor_mm'],be['boss_top_above_annular_top_face_mm'],be['bore_diameter_round_part_mm'],be['bore_across_flat_mm'])
notes.append('VERIFICATION (see verify_report.json): mask_fan/contour_fan/mask_ignore, blades.json and ruler.json were audited and left UNCHANGED (contour vs independent sub-pixel edges: 0.00 +- 0.20 px in gamma space, -0.10 +- 0.24 px in linear light; no semantic errors). hub.json, hub_edges.npz, scale.json and this file were corrected (originals kept as *.orig): recess edges re-identified (sloped wall, 1.9 mm deep instead of 2.9 mm vertical), boss_base and bore re-fitted, model projections replaced, scale best estimates updated. Hub OD 78.5 mm confirmed.')
notes.append('Per-point contour reliability from the verifier is in verify_contour_quality.json (independent edge offsets; stretches where the outline is a two-step/soft edge, +-1 px).')
SC['files']=sorted(set(SC['files']+['verify_report.json','verify_contour_quality.json','verify_scale_grid.json','hub.json.orig','hub_edges.npz.orig','scale.json.orig','scene.json.orig']))
SC['scripts']+=' ; verifier: verify_common.py verify_tiles.py verify_edge.py verify_outer.py verify_ell.py verify_ell4.py verify_ell5.py verify_ell6.py verify_ell7.py verify_ruler.py verify_scale.py verify_apply_hub.py verify_apply_scale.py verify_finish.py'
atomic_json(SC,D+'scene.json',indent=1)
print(json.dumps({k:be[k] for k in be if k!='basis'},indent=0))
