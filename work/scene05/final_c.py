import numpy as np, cv2, json
from scipy.spatial import cKDTree
from lib import *
from ell import *
from fit3d import rot, project, circles, NAMES, H_img, PP, R_FLOOR, circle_ellipse
from scale import backproject, analyse, local_scale
from azim import azimuth_of
im,L,C_=load(); H,W=L.shape
C=np.load('cont_fan_final.npy'); n=len(C)
R2=lambda a:[round(float(x),2) for x in np.ravel(a)]
feats=list(np.load('hub_feats_tmp.npy',allow_pickle=True)); F={f['name']:f for f in feats}
res=np.load('fit3d_results.npy',allow_pickle=True).item()
BASE=(1.0,True); G_UNITS=3.0
base=analyse(*BASE,G_UNITS); U=base['unit_mm']; Rm,tm,fm=base['R'],base['t'],base['f_px']; dm=base['d']; zb=base['zb']
bp=lambda P:backproject(np.asarray(P,float),zb,Rm,tm,fm)*U       # image px -> bench-plane mm (fan-frame XY axes, origin = foot of the fan axis)
def plen(P): return float(np.hypot(*np.diff(P,axis=0).T).sum())
# ---------------- scale table over f, rim model, clearance, kerf
grid=[]
for fmul in (0.7,1.0,1.4):
    for fr in (True,False):
        for g in (0.0,3.0,6.0):
            o=analyse(fmul,fr,g); d=o['d']; u=o['unit_mm']; sx,sy=local_scale((350,1070),o['zb'],o['R'],o['t'],o['f_px'])
            Rr=o['R']; nrm=Rr[:,2]; orig=project(np.zeros((1,3)),Rr,o['t'],o['f_px'])[0]; o1=project(np.array([[0,0,1.0]]),Rr,o['t'],o['f_px'])[0]
            ray=np.r_[(orig-PP)/o['f_px'],1]; ray/=np.linalg.norm(ray)
            grid.append(dict(f_px=round(o['f_px'],1),f_over_image_height=fmul,rim_radius_free=fr,hub_rim_clearance_above_bench_mm=round(g*u,2),mm_per_model_unit=round(u,4),
                 bench_px_per_mm_at_strips=round(0.5*(sx+sy)/u,3),bench_px_per_mm_at_strips_xy=[round(sx/u,3),round(sy/u,3)],
                 px_per_mm_hub_top_face=round(float(o['f_px']/np.linalg.norm(o['t'])/u),3),
                 hub_outer_diameter_mm=round(2*d['R_out']*u,2),wall_height_top_face_to_bottom_rim_mm=round(d['H_wall']*u,2),bottom_rim_diameter_mm=round(2*(d['R_rim'] if fr else d['R_out'])*u,2),
                 shoulder_silhouette_circle_below_top_face_mm=round(-d['z_sil']*u,2),recess_top_edge_diameter_mm=round(2*d['R_recesstop']*u,2),recess_floor_edge_diameter_mm=round(2*R_FLOOR*u,2),
                 recess_step_depth_mm=round(-d['z_floor']*u,2),boss_base_diameter_mm=round(2*d['R_bossbase']*u,2),boss_top_edge_diameter_mm=round(2*d['R_bosstop']*u,2),
                 boss_height_above_floor_mm=round((d['z_bosstop']-d['z_floor'])*u,2),boss_top_above_annular_face_mm=round(d['z_bosstop']*u,2),bore_round_diameter_mm=round(2*d['R_bore']*u,2),
                 camera_distance_to_hub_top_mm=round(float(np.linalg.norm(o['t'])*u),1),hub_plane_tilt_vs_image_plane_deg=round(float(np.rad2deg(np.arccos(-nrm[2]))),2),
                 angle_axis_to_viewing_ray_at_hub_deg=round(float(np.rad2deg(np.arccos(abs(ray@nrm)))),2),
                 projected_plusZ_dir_deg=round(float(np.rad2deg(np.arctan2(*(o1-orig)[::-1]))),1),px_per_mm_of_height_at_hub=round(float(np.hypot(*(o1-orig))/u),3),
                 plusZ_in_camera=[round(float(x),4) for x in nrm]))
keys=[k for k in grid[0] if isinstance(grid[0][k],(int,float)) and k not in('f_px','f_over_image_height','rim_radius_free')]
spread={k:dict(min=round(min(r[k] for r in grid),2),max=round(max(r[k] for r in grid),2),mean=round(float(np.mean([r[k] for r in grid])),2)) for k in keys}
per_f={str(fmul):{k:round(float(np.mean([r[k] for r in grid if r['f_over_image_height']==fmul])),2) for k in keys} for fmul in (0.7,1.0,1.4)}
# kerf / ink sensitivity at the baseline pose
sens=[]
for kerf in (0.5,1.0,1.5):
    for ink in (0.0,0.25,0.5):
        o=analyse(*BASE,G_UNITS,kerf_mm=kerf,ink_frac=ink); sens.append(dict(kerf_mm=kerf,ink_margin_fraction=ink,mm_per_model_unit=round(o['unit_mm'],4),hub_outer_diameter_mm=round(2*o['d']['R_out']*o['unit_mm'],2),
              bench_px_per_mm_at_strips=round(float(np.mean(local_scale((350,1070),o['zb'],o['R'],o['t'],o['f_px']))/o['unit_mm']),3)))
# ---------------- strips.json
SR=json.load(open('strips_raw.json')); S=SR['strips']; Bd=SR['bands']
conts=np.load('strip_conts.npy',allow_pickle=True).item()
E=np.load('strip_edges.npy',allow_pickle=True).item(); cen,upp,low=E['cen'],E['upp'],E['low']
strips_mm={}
def ndist(A,B):
    Bd_=resample_open(B,0.02); d,_=cKDTree(Bd_).query(A); return d
for k in range(1,8):
    s=S[str(k)]
    top=bp(s['edge_tipward']['polyline']); bot=bp(s['edge_rootward']['polyline'])
    A=resample_open(top,0.1); dA=ndist(A,bot); nA=len(dA)
    s['edge_tipward']['length_mm']=round(plen(top),2); s['edge_rootward']['length_mm']=round(plen(bot),2)
    s['edge_tipward']['chord_mm']=round(float(np.linalg.norm(top[-1]-top[0])),2); s['edge_rootward']['chord_mm']=round(float(np.linalg.norm(bot[-1]-bot[0])),2)
    s['width_centre_to_centre_mm']=dict(mean=round(float(dA[int(.1*nA):int(.9*nA)].mean()),2),std=round(float(dA[int(.1*nA):int(.9*nA)].std()),2),stations=[round(float(dA[int(f*(nA-1))]),2) for f in (0.1,0.3,0.5,0.7,0.9)])
    s['handwritten_label']=str(k); s['role']={1:'tip cap',7:'root piece'}.get(k,'middle strip')
    strips_mm[k]=dict(contour_mm=np.round(bp(conts[k]),3).tolist(),edge_tipward_mm=np.round(top,3).tolist(),edge_rootward_mm=np.round(bot,3).tolist())
wm={}
for k,(a,b) in {2:(12,23),3:(23,34),4:(34,45),5:(45,56),6:(56,67)}.items():
    A=resample_open(bp(upp[b]),0.1); dd=ndist(A,bp(low[a])); nn=len(dd); S[str(k)]['width_white_mm']=round(float(dd[int(.15*nn):int(.85*nn)].mean()),2); wm[k]=S[str(k)]['width_white_mm']
for b in Bd:
    A=resample_open(bp(upp[int(b)]),0.1); dd=ndist(A,bp(low[int(b)])); nn=len(dd); Bd[b]['dark_band_width_mm']=round(float(dd[int(.1*nn):int(.9*nn)].mean()),2)
    Bd[b]['between_strips']=[int(b[0]),int(b[1])]
cc_px=[S[str(k)]['width_centre_to_centre_px']['mean'] for k in range(2,7)]; wh_px=[S[str(k)]['width_white_px']['mean'] for k in range(2,7)]
bw_px=[Bd[b]['dark_band_width_px']['mean'] for b in sorted(Bd)]
scale_block=dict(
  nominal_cut_pitch_mm=10.0,
  strips_used='2..6 (both long edges sawn along marker lines)',
  width_centre_to_centre_px=cc_px,width_white_px=wh_px,dark_band_width_px=dict(zip(sorted(Bd),bw_px)),
  sum_centre_to_centre_px=round(sum(cc_px),2),sum_white_px=round(sum(wh_px),2),
  px_per_mm_naive=dict(centre_to_centre_over_10mm=round(sum(cc_px)/50,3),white_over_10mm=round(sum(wh_px)/50,3),
      note='image px per mm at the strips WITHOUT perspective rectification; centre-to-centre assumes the strips were laid with gaps equal to the saw kerf (pitch as laid = 10 mm), white/10 assumes zero kerf: they bracket the truth'),
  scatter=dict(centre_to_centre_px_mean=round(float(np.mean(cc_px)),2),centre_to_centre_px_std=round(float(np.std(cc_px,ddof=1)),2),relative_std=round(float(np.std(cc_px,ddof=1)/np.mean(cc_px)),3),
      note='strip-to-strip scatter 8 % (33.4 .. 42.2 px): the hand-drawn lines / hand-sawn cuts are not equally spaced. The same pattern (third interval smallest, last largest) is seen in the marker-line spacing of photo 01 (10.4, 9.2, 8.3, 9.8, 10.6 mm reported by the photo-01 analysis), so the scatter is real geometry, not measurement noise.'),
  kerf_inference=dict(dark_band_mean_px=round(float(np.mean(bw_px)),2),dark_band_mean_mm_baseline=round(float(np.mean([Bd[b]['dark_band_width_mm'] for b in Bd])),2),
      statement='Between neighbouring strips there is a 3.2-6.5 px (0.9-1.6 mm at the baseline scale) dark band = gap as laid + ink-stained ragged sawn edge. The upper boundary of every band (rootward edge of the upper strip) is crisp, the lower boundary (tipward edge of the lower strip) is ragged and inked. With the baseline scale the un-inked widths of strips 2..6 are %s mm (sum %.1f mm), i.e. 50 mm minus 5 x ~1.2 mm: saw-kerf loss (incl. ragged/inked margin) about 1.0 +- 0.4 mm per cut. The kerf cannot be separated from the laid gap in this top view, so the absolute scale from the strips alone carries a +-5 %% systematic uncertainty.'%(str([wm[k] for k in range(2,7)]),sum(wm.values()))),
  baseline_definition='plastic width of a strip = un-inked white width + 0.25 x dark band above it; sum over strips 2..6 = 5 x 10 mm - 5 x kerf with kerf = 1.0 mm; widths measured in the bench plane after pinhole rectification (pose from the 3D hub fit, f = 1.0 x image height, bench 3 model units below the hub rim)',
  bench_px_per_mm_at_strips_baseline=round(float(np.mean(local_scale((350,1070),zb,Rm,tm,fm))/U),3),
  bench_px_per_mm_at_strips_range=[round(min(s_['bench_px_per_mm_at_strips'] for s_ in sens),3),round(max(s_['bench_px_per_mm_at_strips'] for s_ in sens),3)],
  sensitivity_to_kerf_and_ink=sens)
json.dump(dict(photo='05',label_image='strips_label.png (values 1..7)',layout='tip cap (1) at the top of the stack, root piece (7) at the bottom; strips abut with thin dark bands between them and are staggered sideways by up to 20 px; long axis of the strips is rotated 6..10 deg clockwise from the image u axis',
               edge_definition='sawn long edges are taken at the CENTRE of the dark band between two strips (true plastic edge is within +-1.5 px of it); additional boundaries of each band (upper = crisp, lower = ragged) are given in "bands"',
               strips=[S[str(k)] for k in range(1,8)],bands=Bd,scale_from_strips=scale_block),open('strips.json','w'))
json.dump(dict(units='mm',frame='bench plane; axes = fan-frame X,Y of the baseline hub fit (X ~ image +u, Y ~ image -v), origin = foot of the fan axis on the bench',baseline=dict(f_px=fm,mm_per_model_unit=round(U,4),bench_below_hub_top_mm=round(-zb*U,2)),
               note='strips are thin cambered pieces lying on the bench; their upper surfaces are 1-6 mm above the bench plane, which inflates these outlines by up to ~1.5 %',strips={str(k):v for k,v in strips_mm.items()}),open('strips_outline_mm.json','w'))
# ---------------- loose blade rectified
Lc=np.load('cont_loose_ref.npy'); iBL,iBR,iT=np.load('loose_idx.npy')
Lm=bp(Lc); mid=0.5*(Lm[iBL]+Lm[iBR]); tipm=Lm[iT]
# blade axis: perpendicular to the root chord, through its midpoint, pointing to the tip side
ch=Lm[iBL]-Lm[iBR]; ex=ch/np.linalg.norm(ch); ey=np.array([-ex[1],ex[0]])
if (tipm-mid)@ey<0: ey=-ey
if ex[0]*ey[1]-ex[1]*ey[0]<0: ex=-ex
X=np.c_[(Lm-mid)@ex,(Lm-mid)@ey]
ymax=X[:,1].max(); itop=int(np.argmax(X[:,1]))
def width_at(y):
    # intersections of the outline with the line y'=y
    xs=[]
    for i in range(len(X)):
        a,b=X[i],X[(i+1)%len(X)]
        if (a[1]-y)*(b[1]-y)<=0 and a[1]!=b[1]: xs.append(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]))
    return (max(xs)-min(xs),min(xs),max(xs)) if len(xs)>=2 else (None,None,None)
stations=[]
for dtip in np.arange(10,ymax,10):
    w,x0,x1=width_at(ymax-dtip)
    if w: stations.append(dict(distance_from_tip_mm=float(dtip),width_mm=round(w,2),x_left_mm=round(x0,2),x_right_mm=round(x1,2)))
ws=[width_at(y)[0] for y in np.arange(2,ymax-1,0.5)]; ws=[w for w in ws if w]
loose_mm=dict(units='mm',frame='x along the root chord (from the screen-right root corner side toward... see sign: +x = %s), y perpendicular to the root chord toward the tip, origin = midpoint of the root chord'%('screen left' if ex@np.array([-1,0])>0 else 'screen right'),
   outline_mm=np.round(X,3).tolist(),tip_mm=R2(X[iT]),highest_point_mm=R2(X[itop]),root_corner_screen_left_mm=R2(X[iBL]),root_corner_screen_right_mm=R2(X[iBR]),
   root_chord_mm=round(float(np.linalg.norm(ch)),2),length_root_chord_to_farthest_point_mm=round(float(ymax),2),length_root_mid_to_tip_point_mm=round(float(np.linalg.norm(tipm-mid)),2),
   max_width_mm=round(float(max(ws)),2),width_at_10mm_stations_from_tip=stations,area_mm2=round(float(abs(signed_area(X))),1),
   face_note='outline as seen in the photo (believed to be the -Z face up: mirror x to compare with a planform seen from +Z)',
   baseline=dict(f_px=fm,mm_per_model_unit=round(U,4),bench_below_hub_top_mm=round(-zb*U,2)),
   caveat='the blade is cambered and twisted: it lies on the bench like a shallow shell, so this is the vertical projection of the curved blade onto the bench (chordwise extent is shortened by the camber, and parts of it are several mm above the bench, +1..2 % scale)')
json.dump(loose_mm,open('loose_blade_outline_mm.json','w'))
print('loose blade mm: root chord',loose_mm['root_chord_mm'],'length',loose_mm['length_root_chord_to_farthest_point_mm'],'max width',loose_mm['max_width_mm'],'stations',[(s['distance_from_tip_mm'],s['width_mm']) for s in stations])
# strips total stack length vs loose blade (kerf cross-check)
stack_px=None
# ---------------- tip circle
blj=json.load(open('blades.json'))
tips={b['index']:(b['tip']['u'],b['tip']['v']) for b in blj['blades'] if not b['removed']}
tc={}
for zmm in (-5.0,-15.0,-25.0):
    rr={}
    for b,pt in tips.items():
        Xf=backproject(np.array([pt]),zmm/U,Rm,tm,fm)[0]*U; rr[b]=float(np.hypot(*Xf))
    tc[f'z_{int(-zmm)}mm_below_top_face']=dict(radius_mm_per_blade={str(k):round(v,2) for k,v in rr.items()},diameter_mm_mean=round(2*float(np.mean(list(rr.values()))),2),diameter_mm_min=round(2*min(rr.values()),2),diameter_mm_max=round(2*max(rr.values()),2))
tc_f={}
for fmul in (0.7,1.0,1.4):
    o=analyse(fmul,True,G_UNITS); u=o['unit_mm']
    rr=[float(np.hypot(*(backproject(np.array([pt]),-15.0/u,o['R'],o['t'],o['f_px'])[0]*u))) for pt in tips.values()]
    tc_f[str(fmul)]=round(2*float(np.mean(rr)),2)
print('tip circle',tc,tc_f)
np.save('final_c_tmp.npy',dict(grid=grid,spread=spread,per_f=per_f,sens=sens,tc=tc,tc_f=tc_f,loose=loose_mm,scale_block=scale_block,strip_w_mm={k:S[str(k)]['width_centre_to_centre_mm'] for k in range(1,8)},
        strip_len_mm={k:(S[str(k)]['edge_tipward']['length_mm'],S[str(k)]['edge_rootward']['length_mm']) for k in range(1,8)},wm=wm,U=U,zb=zb),allow_pickle=True)
for k in range(1,8): print(k,'len tip/root mm',S[str(k)]['edge_tipward']['length_mm'],S[str(k)]['edge_rootward']['length_mm'],'W cc mm',S[str(k)]['width_centre_to_centre_mm'],'white',S[str(k)].get('width_white_mm'))
print(json.dumps(per_f,indent=0)[:3000])
