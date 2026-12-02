# hub.json, hub_edges.npz (final), ruler.json, scale.json, scene.json
import numpy as np, json, cv2
from ell import *
from scale_fit import project, circle_pts, Himg, Wimg, T_RULE
r3=lambda x: round(float(x),3); r2=lambda x: round(float(x),2)
F=np.load('hub_fits2d.npy',allow_pickle=True).item()
E=dict(np.load('hub_edges.npz'))
SI=np.load('shoulder_inner.npy',allow_pickle=True).item(); E['shoulder_inner']=SI['pts']
M=np.load('scale_models.npy',allow_pickle=True).item()
best=M[str((1123,5.0,True))]; bestfix=M[str((1123,5.0,False))]
c=np.load('contour_final_tmp.npy')
def model_ellipse(mdl,r,z):
    uv=project(mdl['K'],mdl['R'],mdl['t'],circle_pts(mdl['ctr'],mdl['ax'],r,z)); return fit_ellipse_direct(uv[:,0],uv[:,1])
def feat(name,desc,p,n,rms,cov,conf,sharp,source,**kw):
    d=dict(name=name,description=desc,cx=r2(p[0]),cy=r2(p[1]),a=r2(p[2]),b=r2(p[3]),theta_deg=r2(p[4]),axis_ratio=r3(p[3]/p[2]),n_points=int(n),rms_px=r2(rms),arc_coverage_deg=r2(cov),confidence=conf,is_sharp_edge=sharp,source=source); d.update(kw); return d
feats=[]
f_=F['wall_silhouette_far']
feats.append(feat('wall_silhouette_far','Occluding outline of the hub outer body (rounded shoulder + top of the wall) on the far side and both flanks, traced as the strongest luminance edge against blades 5/0/1 and the two bench gaps (ellipse parameter range 185..355 deg). It is the envelope of the shoulder torus and the wall, NOT the projection of a single circle; a free ellipse nevertheless fits to 0.63 px rms.',f_['p'],f_['n'],f_['rms'],f_['cov'],0.8,False,'free ellipse fit'))
q=best['q']; pm=model_ellipse(best,q[3],-q[2]); pmf=model_ellipse(bestfix,bestfix['q'][3],-bestfix['q'][2])
rim=np.vstack([E['wall_bottom_rim_left'],E['wall_bottom_rim_right']]); d,t=dist_to_ellipse(pm,rim)
feats.append(feat('wall_bottom_rim','Lower edge of the hub outer wall on the near side. Only two short arcs are visible as fan silhouette (contour indices 317..342 between blades 3 and 4, and 3209..3242 between blades 2 and 3), too short for a free ellipse fit: the ellipse given is the projection of the bottom-rim circle of the best 3D hub model (f=1123 px, axis free); rms is the distance of the 60 contour points to it. The fixed-axis (axis = bench normal) model gives cx=%.2f cy=%.2f a=%.2f b=%.2f theta=%.2f. Left of the kink at (418.4,728.1) the visible lower wall edge (contour 348..376) deviates outward/below this ellipse (blade-4 root pad / fillet, see marks).'%tuple(pmf),pm,len(rim),np.sqrt((d**2).mean()),arc_coverage(t,np.ones(len(t),bool)),0.5,True,'projection of fitted 3D model (not a free 2D fit)',also_on_rim_points=[[356.34,651.81],[573.53,716.23],[445.14,742.69]]))
feats.append(feat('shoulder_inner','Soft feature: where the rounded outer shoulder begins to shade (far side: darkening; near side: brightening toward the specular highlight). Points = first place, going outward from the flat annular face, where smoothed L departs by >3 grey levels from the face plateau; ellipse fitted with the axis ratio and orientation of recess_top_edge fixed. This is an UPPER bound for the outer radius of the flat annular face (the geometric tangent line of the fillet lies further in, a~112-120 px). Handwriting sector (48..102 deg) excluded.',SI['p'],SI['n'],SI['rms'],SI['cov'],0.25,False,'shape-constrained fit (ratio, theta from recess_top_edge)'))
f_=F['shoulder_highlight_near']
feats.append(feat('shoulder_highlight_near','Extra: thin bright specular ridge running along the rounded shoulder on the near side (15..165 deg). A highlight, not a geometric edge; it lies on the shoulder fillet between the flat face and the wall. Shape constrained to recess_top_edge.',f_['p'],f_['n'],f_['rms'],f_['cov'],0.3,False,'shape-constrained fit'))
f_=F['recess_top_edge']
feats.append(feat('recess_top_edge','Inner edge of the flat annular top face = top of the step into the central recess. The step goes DOWN toward the centre (recess ~3 mm deep): on the near side only ONE thin dark line is visible (the top edge occluding the step wall and floor edge; traced as an intensity minimum, 20..160 deg), on the far side the step wall is exposed as a ~7.6 px wide grey band whose upper/outer boundary is this edge (traced as a gradient maximum, 200..340 deg). Free 5-parameter fit of both arcs together. The far-side arc may be biased ~1-2 px (soft edge); axis ratio 0.910 vs 0.890 for boss_top_edge.',f_['p'],f_['n'],f_['rms'],f_['cov'],0.75,True,'free ellipse fit'))
f_=F['recess_floor_edge']
feats.append(feat('recess_floor_edge','Bottom of the step = outer edge of the recessed floor; visible only on the far side (195..345 deg) as a thin dark line at the foot of the exposed step wall; hidden behind the top edge on the near side. Fitted with axis ratio and orientation of recess_top_edge fixed. Its centre is displaced +7.65 px in v (down the screen, i.e. along projected -Z) from recess_top_edge: floor is BELOW the annular face.',f_['p'],f_['n'],f_['rms'],f_['cov'],0.65,True,'shape-constrained fit (ratio, theta from recess_top_edge)'))
f_=F['boss_base']
feats.append(feat('boss_base','Where the central boss rises (UP, toward the camera) from the recessed floor: outer boundary of the dark, shaded band that surrounds the boss top; traced on the near half only (0..180 deg, brighter floor outside), shape constrained. The band is ~9 px wide even at the left/right extremes, so the boss flank is conical or carries a large fillet/chamfer (base radius exceeds top radius by ~2.5 mm), not a vertical cylinder. Soft edge: +-1.5 px.',f_['p'],f_['n'],f_['rms'],f_['cov'],0.45,False,'shape-constrained fit (ratio, theta from recess_top_edge)'))
f_=F['boss_top_edge']
feats.append(feat('boss_top_edge','Outer edge of the top face of the central boss (bright rim on the near side, darker flank outside); traced all round as a gradient maximum (brighter inside). Its centre lies 11.2 px up-screen of the recess floor centre and 3.6 px up-screen of the annular-face centre: the boss top stands ~1 mm PROUD of the annular top face. No separate chamfer or inner step resolved on the boss top; faint irregular blotches on the top face are surface marks.',f_['p'],f_['n'],f_['rms'],f_['cov'],0.85,True,'free ellipse fit'))
B=np.load('bore_fit.npy',allow_pickle=True).item(); bp=B['p']; fl=E['bore_flat']
feats.append(feat('bore','Shaft hole at the top of the boss: D-shaped. Ellipse = fit to the round part of the half-level contour of the dark hole; a flat on the screen-left side cuts up to 2.07 px inside that ellipse (flat line through (%.2f,%.2f)-(%.2f,%.2f)). Interior is neutral dark grey (mean BGR 121,130,129), not bench-coloured, with a lighter band in its lower half (far wall of the hole): one cannot see through to the bench. Edge of the hole is slightly bevelled/blurred: +-0.5 px.'%(fl[:,0].min(),fl[fl[:,0].argmin(),1],fl[:,0].max(),fl[fl[:,0].argmax(),1]),bp,int(B['sel'].sum()),np.sqrt((B['d'][B['sel']]**2).mean()),arc_coverage(dist_to_ellipse(bp,B['pts'])[1],B['sel']),0.6,True,'free ellipse fit to round part',
     shape='D-shaped (one flat, on the screen-left side)',see_through=False,flat_depth_inside_ellipse_px=2.07,flat_points=[[r2(x),r2(y)] for x,y in fl]))
model_ell={}
for nm,(r,z) in dict(recess_top_edge=(q[5],0.0),recess_floor_edge=(q[7],-q[6]),boss_base=(q[10],-q[6]),boss_top_edge=(q[8],-q[6]+q[9]),outer_radius_at_top_face_plane=(q[3],0.0),shoulder_tangent_on_wall=(q[3],-q[4]),wall_bottom_rim=(q[3],-q[2])).items():
    p=model_ellipse(best,r,z); model_ell[nm]=dict(cx=r2(p[0]),cy=r2(p[1]),a=r2(p[2]),b=r2(p[3]),theta_deg=r2(p[4]),radius_mm=r2(r),z_mm=r2(z))
dm=json.load(open('dimples_tmp.json'))
dimples=[dict(u=420.84,v=557.51,confidence=0.9),dict(u=543.2,v=562.5,confidence=0.8,note='double dark spot (542.1,562.8)+(545.7,561.8)'),dict(u=475.06,v=656.94,confidence=0.9)]
hub=dict(photo='01',conventions='ellipse: a>=b semi-axes px, theta_deg = major-axis direction from +u toward +v in (-90,90]; full-resolution pixels',
  features=feats,
  omitted=dict(wall_bottom_lip='no flange or lip visible at the bottom of the wall in this photo',floor_line='no thin circular line distinct from the recess edges was found: the thin dark circular line seen all round is interpreted as recess_top_edge (near side) / recess_floor_edge (far side). Alternative reading (a seam on the floor running all round) would need a second edge on the near side between a=91 and a=120 px, and none exists.'),
  step_directions=dict(recess='DOWN toward the centre (floor ~3 mm below the annular top face): step wall exposed on the far side, hidden on the near side; floor-edge centre shifted down-screen',boss='UP from the recess floor (~4 mm), top ~1 mm above the annular face; shaded flank visible on the near side'),
  model_projected_ellipses=dict(note='projections of the circles of the best 3D hub model (pinhole f=1123 px, principal point at image centre, hub axis free, see scale.json); for cross-checking only',ellipses=model_ell),
  dimples=dict(description='3 small round dark dimples (ejector-pin-like marks) on the recessed floor at ~120 deg spacing (screen angles about the floor centre -146.8, -28.5, 95.2 deg), at ~0.75 of the floor radius',centres=dimples,rejected_candidates=[[530.99,555.49],[443.47,663.9]]),
  marks=dict(
    handwriting=dict(bbox_text=[468,679,523,696],bbox_scribble=[526,668,548,688],location='on the near-side rounded shoulder/top face between the recess and the wall, written upside-down relative to the image; reads as a scribbled-out mark followed by "1.1 mm" or "11 mm" (not resolvable at this resolution)'),
    small_black_dot_on_wall=[480.0,701.4],
    outline_patches_on_wall=[dict(near='blade 3 high (ccw) root, between blades 3 and 2',corners_px=[[534.2,717.5],[547.5,712.5],[550.0,730.0],[536.7,734.2]],uncertainty_px=2.0),
                             dict(near='blade 4 high (ccw) root, between blades 4 and 3',faint_line_px=[[400.0,705.0],[411.3,712.5],[417.5,728.8]],uncertainty_px=2.0,note='meets the bottom rim at the contour kink (418.4,728.1)')],
    note='the faint thin dark outlines enclose a roughly rectangular patch at the bottom of the wall next to the high-edge root of each near-side blade (mould insert witness / pad); only these two are visible'),
  hub_wall_tangent_lines=[dict(side='right limb (seen against the upper surface of blade 1)',points=[[615.53,588.0],[614.97,612.0]],n_points=25,rms_px=0.12,confidence=0.7),
                          dict(side='left limb (bench gap between blades 4 and 5, contour 963..1020)',points=[[r2(c[975,0]),r2(c[975,1])],[r2(c[1008,0]),r2(c[1008,1])]],confidence=0.5,note='this silhouette segment is gently curved over its whole length (sag 2.3 px over 56 px: shoulder above, bottom rim below); the pair is the chord of its central part; full point set in hub_edges.npz/wall_side_left_gap45')],
  edge_point_file='hub_edges.npz (arrays named by feature, Nx2 full-res px; extra arrays: wall_bottom_rim_left/right, wall_bottom_rim_left_beyond_kink, wall_side_left_gap45, silhouette_gap50_contour, silhouette_gap01_contour, bore_flat)')
np.savez('hub_edges.npz',**E); E['wall_bottom_rim']=rim; np.savez('hub_edges.npz',**E)
json.dump(hub,open('hub.json','w'),indent=1)
# ------------------------------------------------ ruler.json
Hr=np.load('ruler_H.npy'); obs=np.load('ruler_obs.npy',allow_pickle=True); ED=np.load('ruler_edges.npy',allow_pickle=True).item(); P1=np.load('ruler_1d.npy',allow_pickle=True).item()
ap=lambda x,fr: (lambda qv: [r2(qv[0]/qv[2]),r2(qv[1]/qv[2])])(Hr@np.array([x,fr,1.0]))
meas_top={1:327.83,2:422.83,3:515.87,4:608.09}; meas_bot={1:325.89,2:421.77,3:515.97,4:609.10,5:700.01}
inch=[dict(inch=k,top=ap(k,0.0),bottom=ap(k,1.0),directly_measured_line_u=dict(at_frac_0p285=meas_top.get(k),at_frac_0p74=meas_bot.get(k)),visible=True) for k in range(1,6)]
ends=[dict(inch=0,top=ap(0,0.0),bottom=ap(0,1.0),note='zero end = physical left end of the rule; its upper corner is visible at about (233,1019), the rest is under the thumb; position from the fitted map'),
      dict(inch=6,top=ap(6,0.0),bottom=ap(6,1.0),note='the right-hand end edge of the rule was localised on 60 rows and maps to 6.006 +- 0.003 in: the right end IS the 6.000 inch end (within 0.6 px)')]
fam_edge={'top32':'top','top16':'top','inch_top_deep':'top','bot10':'bottom','bot_inch':'bottom','inch_bot_deep':'bottom'}
ticks=[dict(value_in=r3(o[0]),u=r2(o[2]),v=r2(o[3]),edge=fam_edge[o[4]],family=o[4],frac_across=r3(o[1])) for o in obs]
res=np.array([ (Hr@np.array([o[0],o[1],1.0]))[0]/(Hr@np.array([o[0],o[1],1.0]))[2]-o[2] for o in obs])
kt,kb=ED['kt'],ED['kb']
def proj1(fr):
    # u = (p0 + p1 x)/(1 + p2 x) along the line frac=fr, from the homography
    a=Hr[0,1]*fr+Hr[0,2]; b=Hr[2,1]*fr+Hr[2,2]; return [r3(a/b),r3(Hr[0,0]/b),float(Hr[2,0]/b)]
ruler=dict(photo='01',description='General 6 inch stainless rule lying flat on the bench below the fan; rule coordinates: x = inches from the zero (left) end along the length, frac = 0 at the top (far) long edge, 1 at the bottom (near) long edge',
  inch_marks=inch,rule_ends=ends,
  homography_rule_to_image=dict(matrix=[[float(x) for x in row] for row in Hr],maps='(x_in, frac_across, 1) -> (u, v, w)',fit='least squares on %d graduation lines (u residual) + 964 edge points of the two long edges; tick rms %.3f px'%(len(obs),np.sqrt((res**2).mean()))),
  projective_maps_1d=dict(form='u = (p0 + p1*x_in)/(1 + p2*x_in)',top_edge=proj1(0.0),bottom_edge=proj1(1.0),independent_fit_top_at_frac_0p13=[float(x) for x in P1['p_top']],independent_fit_bottom_at_frac_0p87=[float(x) for x in P1['p_bot']]),
  edges=dict(top=dict(v_of_u=[float(kt[0]),float(kt[1])],form='v = k*u + c',n=531,rms_px=0.36),bottom=dict(v_of_u=[float(kb[0]),float(kb[1])],form='v = k*u + c',n=433,rms_px=0.38),note='edges located on the b* (yellow-blue) channel; a quadratic term (sag 0.5-0.85 px over 540 px) is present: slight lens distortion or JPEG softness'),
  width_px=[dict(u=u,width=r2((kb[0]-kt[0])*u+kb[1]-kt[1])) for u in (240,330,420,520,610,700,785)],
  graduation_layout=dict(top_edge='0-1 in: 32nds (label 32), resolved, 32 ticks used; 1-3 in: 64ths (label 64), NOT resolved (aliased to a ~3.1 px beat) and not used; 3-6 in: 16ths (label 16), 41 ticks used',
                         bottom_edge='0-1 in: 20ths (label 20), not used; 1-2 in: 50ths (label 50), partly resolved (1.95 px pitch), not used; 2-3 in: 100ths, not resolved; 3-6 in: 10ths (label 10), 24 ticks used',
                         inch_lines='the long whole-inch lines were also localised deeper inside the rule (frac 0.285 for 1-4 and 0.74 for 1-5)'),
  ticks=ticks,n_ticks=len(ticks),tick_residual_rms_px=r3(np.sqrt((res**2).mean())),
  px_per_inch=dict(at_inch_1=r2(ap(1.5,0.5)[0]-ap(0.5,0.5)[0]),at_inch_3=r2(ap(3.5,0.5)[0]-ap(2.5,0.5)[0]),at_inch_5=r2(ap(5.5,0.5)[0]-ap(4.5,0.5)[0])),
  physical_width=json.load(open('scale_rule_tmp.json')),
  physical_width_conclusion='Apparent width / inch pitch = 0.757 at mid-length (a lower bound of the true ratio). With a pinhole camera and principal point at the image centre the rule width comes out as 19.04 mm at f=1000 px, 19.23 mm at f=1100 px, 20.35 mm at f=1572 px, 22.27 mm at f=2201 px. 3/4 inch (19.05 mm) fits (exactly at f~1000 px, +1.2 % at the f=1123 px that makes the rule length and width directions orthogonal); 15/32 inch (11.9 mm) is excluded. If the rule is 3/4 inch wide this photo has f ~ 1000-1150 px (0.64-0.73 x image height), i.e. the low end of the stated plausible range.',
  assumed_rule_thickness_mm=T_RULE)
json.dump(ruler,open('ruler.json','w'),indent=1)
print('hub.json features:',[f['name'] for f in feats]); print('ruler ticks',len(ticks),'rms',np.sqrt((res**2).mean()))
for k in inch+ends: print(k['inch'],k['top'],k['bottom'])
