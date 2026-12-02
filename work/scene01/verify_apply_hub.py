# Apply the verified corrections to hub.json / hub_edges.npz (originals kept as *.orig).  Idempotent: always starts from the .orig files.
import shutil
from verify_common import *
from verify_ell import fit_robust, ell_dist, fit_direct
import verify_scale as VS
for fn in ('hub.json','hub_edges.npz'):
    if not os.path.exists(D+fn+'.orig'): shutil.copy2(D+fn,D+fn+'.orig')
Hj=json.load(open(D+'hub.json.orig')); Z=dict(np.load(D+'hub_edges.npz.orig'))
T4=np.load(D+'verify_ell_traces4.npy',allow_pickle=True).item(); TOP=np.load(D+'verify_ell_top.npy',allow_pickle=True).item(); FIN=np.load(D+'verify_ell_final.npy',allow_pickle=True).item()
fa={f['name']:f for f in Hj['features']}
r2=lambda x:round(float(x),2)
def setp(f,p,n,rms,cov,conf,src,desc=None,sharp=None):
    f.update(cx=r2(p[0]),cy=r2(p[1]),a=r2(p[2]),b=r2(p[3]),theta_deg=r2(p[4]),axis_ratio=round(float(p[3]/p[2]),3),n_points=int(n),rms_px=r2(rms),arc_coverage_deg=float(cov),confidence=conf,source=src)
    if desc: f['description']=desc
    if sharp is not None: f['is_sharp_edge']=sharp
before={k:[fa[k][q] for q in('cx','cy','a','b','theta_deg')] for k in fa}
# ---- recess floor edge = the thin dark line, ONE ellipse all round
pf=T4['pdark']; dk=T4['dark']
setp(fa['recess_floor_edge'],pf,dk['inl'].sum(),np.sqrt(np.mean(dk['d'][dk['inl']]**2)),354,0.9,'free ellipse fit (verifier: one dynamic-programming trace of the dark line over the full circle)',
     'CORRECTED BY VERIFIER. Bottom corner of the recess wall = outer edge of the recessed floor = the thin dark line that is visible ALL ROUND (354 deg): one single ellipse fits it to 0.26 px rms with no near/far offset (-0.03/+0.04 px). (Originally only its far half was assigned to this feature and its near half was taken for recess_top_edge.) Sharp, high-contrast: the best-defined hub circle after boss_top_edge.',True)
# ---- recess top edge = outer boundary of the grey wall band
pt=TOP['pcon']; inl=TOP['inl_con']
setp(fa['recess_top_edge'],pt,inl.sum(),np.sqrt(np.mean(TOP['d_con'][inl]**2)),240,0.6,'shape-constrained fit (ratio, theta from recess_floor_edge)',
     'CORRECTED BY VERIFIER. Inner edge of the flat annular top face = top of the recess wall = OUTER boundary of the grey wall band (gradient maximum, brighter outside), traced over 150..390 deg (far side and both lateral extremes) in the image straightened along the floor-edge ellipse. The band is 7-8 px wide on the far side, still ~5 px wide at BOTH lateral extremes (a vertical wall would have zero width there) and shrinks to ~2 px on the near side (not resolved there; a bright ridge 1.5-3 px outside the dark line marks it). Hence the recess wall is SLOPED (cone or large fillet): top-edge radius exceeds floor-edge radius by ~5.2 px (~1.4 mm), floor ~1.9 mm below the annular face. Free 5-parameter fit of the same points: cx=%.2f cy=%.2f a=%.2f b=%.2f theta=%.2f (b poorly constrained without near-side data). Soft edge: +-1 px (b, cy), +-0.5 px (a).'%tuple(TOP['pfree']),True)
# ---- boss top (confirmed), boss base (refit with common shape)
pbt=FIN['boss_top_edge']['p']; shape=((pf[3]/pf[2]+pbt[3]/pbt[2])/2,(pf[4]+pbt[4])/2)
pbb=FIN['boss_base']['p']
setp(fa['boss_base'],pbb,len(FIN['boss_base']['P']),FIN['boss_base']['rms'],175,0.4,'shape-constrained fit (ratio %.4f, theta %.2f = mean of recess_floor_edge and boss_top_edge)'%shape,
     fa['boss_base']['description']+' RE-FITTED BY VERIFIER with the corrected common ellipse shape (the original used ratio 0.910/theta -9.45 of the mis-merged recess ellipse).')
# ---- shoulder soft features: refit author points with the common shape
for nm in ('shoulder_inner','shoulder_highlight_near'):
    P=Z[nm]; p,d,inl_,sd=fit_robust(P,fix_shape=shape,fscale=1.0)
    f=fa[nm]; setp(f,p,inl_.sum(),np.sqrt(np.mean(d[inl_]**2)),f['arc_coverage_deg'],f['confidence'],'shape-constrained fit (ratio %.4f, theta %.2f; re-fitted by verifier to the original points)'%shape)
# ---- bore
pb=FIN['bore']['p']; fl=FIN['bore']['flat']
dfl,_=ell_dist(pb,fl)
fb=fa['bore']; setp(fb,pb,len(FIN['bore']['P']),FIN['bore']['rms'],200,0.6,'shape-constrained fit (common ratio/theta) to the round part of the half-level contour',
     'CORRECTED BY VERIFIER. Shaft hole at the top of the boss: D-shaped (confirmed on a contrast-stretched 20x crop; no circular rim is visible left of the flat). Ellipse = rim circle fitted with the common hub-ellipse shape to the round part (right side, top and bottom) of the half-level contour (level midway between hole interior 119 and boss top 228); the original near-circular fit (a=8.73,b=8.34,theta=-21.7) did not reach the top and bottom of the hole. The flat is on the screen-left side, nearly vertical on screen (direction (0.21,0.98)), and cuts up to %.2f px inside the ellipse. Interior neutral dark grey: one cannot see through to the bench. Rim slightly bevelled/blurred: +-0.5 px.'%(-dfl.min()))
fb['flat_depth_inside_ellipse_px']=r2(-dfl.min()); fb['flat_points']=[[r2(x),r2(y)] for x,y in fl[::3]]
fb['shape']='D-shaped (one flat, on the screen-left side)'; fb['see_through']=False
# ---- wall silhouette: confirmed (kept)
fw=fa['wall_silhouette_far']; fw['description']+=' VERIFIED: an independent polar/dynamic-programming trace (331 points) lies on this ellipse to 0.62 px rms (mean +0.03 px).'
# ---- 3D model projections (verifier model: f=1123, principal point at centre, axis free, g=0)
o,(K,O,a,e1,e2,dims,hull)=VS.run(1123.0,0.0,True)
Hw,Ro,rho,Rt,Rf,dep,Rb,zb=dims
def pe(Rr,z):
    P=VS.circle(K,O,a,e1,e2,Rr,z); p=fit_direct(P); return dict(cx=r2(p[0]),cy=r2(p[1]),a=r2(p[2]),b=r2(p[3]),theta_deg=r2(p[4]),radius_mm=r2(Rr),z_mm=r2(z))
# boss base radius: 1-D search so that the projected circle at z=-dep fits the traced boss-base points
Pbb=FIN['boss_base']['P']; cand=np.arange(12,18,0.02); err=[np.mean(VS.d_poly(Pbb[::3],VS.circle(K,O,a,e1,e2,rr,-dep))**2) for rr in cand]; Rbb=float(cand[int(np.argmin(err))])
mp=dict(recess_top_edge=pe(Rt,0.0),recess_floor_edge=pe(Rf,-dep),boss_base=pe(Rbb,-dep),boss_top_edge=pe(Rb,zb),outer_radius_at_top_face_plane=pe(Ro,0.0),shoulder_tangent_on_wall=pe(Ro,-rho),wall_bottom_rim=pe(Ro,-Hw))
old_mp=Hj['model_projected_ellipses']['ellipses']
Hj['model_projected_ellipses']=dict(note='REPLACED BY VERIFIER: projections of the circles of the verifier\'s coaxial hub model (pinhole f=1123 px, principal point at image centre, hub axis free (tilt %.1f deg from the rule-plane normal), bottom rim on the bench; rms %.2f px against the re-traced edges; see verify_scale_grid.json); for cross-checking only. projected_fan_origin_px = projection of the fan-frame origin (axis point in the top-face plane); it is NOT the centre of the recess_top_edge ellipse (perspective shifts ellipse centres down-screen by ~f R^2 sin cos / Z^2).'%(o['tilt_from_bench_normal'],o['rms_all']),
     ellipses=mp,projected_fan_origin_px=[r2(x) for x in VS.proj(K,O[None])[0]],projected_axis_direction_plusZ=[round(float(x),4) for x in (lambda v:v/np.linalg.norm(v))(VS.proj(K,(O+10*a)[None])[0]-VS.proj(K,O[None])[0])])
# wall_bottom_rim feature (a model projection): compare, replace by the verifier model projection
fr=fa['wall_bottom_rim']; rimpts=np.vstack([Z['wall_bottom_rim_left'],Z['wall_bottom_rim_right']])
d_old,_=ell_dist([fr['cx'],fr['cy'],fr['a'],fr['b'],fr['theta_deg']],rimpts); m=mp['wall_bottom_rim']; d_new,_=ell_dist([m['cx'],m['cy'],m['a'],m['b'],m['theta_deg']],rimpts)
print('wall_bottom_rim: author model ellipse',[fr[k] for k in('cx','cy','a','b','theta_deg')],'rms to rim arcs %.2f | verifier model'%np.sqrt(np.mean(d_old**2)),[m[k] for k in('cx','cy','a','b','theta_deg')],'rms %.2f'%np.sqrt(np.mean(d_new**2)))
rim_note=' VERIFIER: an independent model (corrected recess features) projects the bottom rim to cx=%.2f cy=%.2f a=%.2f b=%.2f theta=%.2f (rms %.2f px to the same 60 points); the difference between the two ellipses shows the real uncertainty of this extrapolated feature.'%(m['cx'],m['cy'],m['a'],m['b'],m['theta_deg'],np.sqrt(np.mean(d_new**2)))
fr['description']+=rim_note
Hj['omitted']['floor_line']='CORRECTED BY VERIFIER: the thin dark circular line seen all round is ONE circle (single-ellipse fit 0.26 px rms over 354 deg) = recess_floor_edge (bottom corner of a sloped recess wall). The recess top edge is the outer boundary of the grey band outside it (resolved on the far side and at both lateral extremes).'
Hj['step_directions']=dict(recess='DOWN toward the centre via a SLOPED wall (cone/large fillet, ~1.4 mm radial run): floor ~1.9 mm (1.6-2.3) below the annular top face; wall band exposed on the far side (7-8 px), ~5 px at the lateral extremes, ~2 px on the near side; floor-edge centre shifted down-screen',
                           boss='UP from the recess floor (~3.0 mm), top ~1.2 mm (0.75-1.5) above the annular face; shaded conical flank visible on the near side')
Hj['verification']=dict(by='verify_apply_hub.py (adversarial verifier)',changed=['recess_top_edge','recess_floor_edge','boss_base','shoulder_inner','shoulder_highlight_near','bore','model_projected_ellipses','omitted.floor_line','step_directions'],unchanged_confirmed=['boss_top_edge','wall_silhouette_far','dimples','marks','hub_wall_tangent_lines'],
     before={k:before[k] for k in ('recess_top_edge','recess_floor_edge','boss_base','shoulder_inner','shoulder_highlight_near','bore')},original_file='hub.json.orig',old_model_projected_ellipses=old_mp)
Hj['edge_point_file']+=' [verifier replaced the arrays recess_top_edge, recess_floor_edge, boss_base, bore, bore_flat with the re-traced points; originals in hub_edges.npz.orig]'
Z['recess_floor_edge']=dk['P'][dk['inl']]; Z['recess_top_edge']=TOP['P'][TOP['inl_con']]; Z['boss_base']=FIN['boss_base']['P']; Z['bore']=FIN['bore']['P']; Z['bore_flat']=fl
tmp=D+'hub_edges.tmp_verify.npz'; np.savez(tmp,**Z); os.replace(tmp,D+'hub_edges.npz')
atomic_json(Hj,D+'hub.json',indent=1)
np.save(D+'verify_model_f1123.npy',dict(o=o,dims=dims,Rbb=Rbb,mp=mp),allow_pickle=True)
print('model dims (f=1123,g=0,free): Hw %.2f Ro %.2f rho %.2f Rt %.2f Rf %.2f dep %.2f Rb %.2f zb %.2f Rbb %.2f'%(*dims,Rbb))
print('projected origin',Hj['model_projected_ellipses']['projected_fan_origin_px'],'axis dir',Hj['model_projected_ellipses']['projected_axis_direction_plusZ'])
for k in ('recess_top_edge','recess_floor_edge','boss_base','boss_top_edge','bore','shoulder_inner','shoulder_highlight_near','wall_silhouette_far'):
    f=fa[k]; print('%-24s before %s -> after %s  ratio %.3f'%(k,before[k],[f[q] for q in('cx','cy','a','b','theta_deg')],f['axis_ratio']))
for k,v in mp.items(): print('  model',k,v)
