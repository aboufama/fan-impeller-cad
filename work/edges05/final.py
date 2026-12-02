# assemble edges.json, edge_map.png, overlays from edges_work.pkl (+ fresh scene data)
from snaplib import *
import json, pickle, time
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.optimize import least_squares
img,lab=load(); L=lab[...,0].astype(np.float64); H,W=L.shape
M=mask_fan(); Me=cv2.erode(M.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))>0
scene=json.load(open(SCENE+'scene.json')); hub=json.load(open(SCENE+'hub.json')); bl=json.load(open(SCENE+'blades.json')); stub=json.load(open(SCENE+'stub.json'))
C=np.array(json.load(open(SCENE+'contour_fan.json'))['points'],float); ctree=cKDTree(C)
EF={f['name']:f for f in hub['features']}
E=pickle.load(open('edges_work.pkl','rb'))
FLOOR={'hub_over_blade':0.5,'root_line':0.6,'cut_scar':0.6,'other':0.5,'blade_over_hub':0.5,'rim_face':0.8}
ILLUM={'patch_b4_top','patch_b4_right_end'}      # reclassified as illumination boundaries -> distractors
TRIM={'rim_band_blade1_300':(10,0)}
# ---------- derived wall coordinates (baseline pose f = 1.0 x H) ---------------------------------
bp=scene['baseline_pose']; Rm=np.array(bp['rotation_fan_to_camera']); tv=np.array(bp['translation_model_units']); f=bp['f_px']; mmu=bp['mm_per_model_unit']
ell=hub['model_projected_ellipses']['fits']['f_1.0xH']['ellipses']
Rout=ell['wall_silhouette_far(circle R_out at z_sil)']['radius_model_units']; zsil=ell['wall_silhouette_far(circle R_out at z_sil)']['z_model_units']
def proj(X):
    Xc=X@Rm.T+tv; return np.stack([f*Xc[:,0]/Xc[:,2]+(W-1)/2, f*Xc[:,1]/Xc[:,2]+(H-1)/2],1)
def wallcoords(P):
    out=[]
    for p in P:
        phi0=np.arctan2(-(p[1]-EF['wall_silhouette_far']['cy']),p[0]-EF['wall_silhouette_far']['cx'])
        fun=lambda x: (proj(np.array([[Rout*np.cos(x[0]),Rout*np.sin(x[0]),zsil-x[1]]]))[0]-p)
        r=least_squares(fun,[phi0,5.0])
        out.append([np.rad2deg(r.x[0])%360, r.x[1]*mmu, float(np.hypot(*r.fun))])
    return np.array(out)
polylines=[]; distract=[]
def pl_entry(e):
    P=e['P']
    a,b=TRIM.get(e['name'],(0,0)); sl=slice(a,len(P)-b if b else None)
    P=P[sl]; con=e['contrast'][sl]; rl=e['side_right_minus_left'][sl]
    d=dict(name=e['name'],**{'class':e['cls']},blade=e['blade'],points=np.round(P,2).tolist(),n_points=len(P),
           length_px=round(float(np.hypot(*np.diff(P,axis=0).T).sum()),1),
           end_points=[np.round(P[0],1).tolist(),np.round(P[-1],1).tolist()],
           method={'step':'gradient maximum of Gaussian-smoothed L along the normal','valley':'dark-line centre (max 2nd derivative of smoothed L along the normal)','ridge':'bright-line centre','fixed':'straight segment between two measured corners (not snapped)'}[e['mode']],
           edge_type=e['mode'],smoothing_sigma_px=e['sig'],
           contrast_L=round(float(np.median(np.abs(con))),2),
           L_right_minus_left_of_travel=round(float(np.median(rl)),2),
           scatter_px=round(float(e['sigma']),2),
           sigma_px=round(float(max(e['sigma'],FLOOR[e['cls']] if e['mode']!='fixed' else e['sigma'])),2),
           confidence=e['conf'],nearer_side=e.get('near'),description=e['desc'])
    if e.get('also'): d['also_class']=e['also']
    for k in ('polarity','offset_from_hub_json_ellipse_px_mean','grad_L_per_px_median'):
        if k in e: d[k]=(round(e[k],2) if isinstance(e[k],float) else e[k])
    if 'contour_range' in e: d['contour_index_range']=e['contour_range']
    return d,P
by={}
for e in E:
    d,P=pl_entry(e); by[e['name']]=(d,P)
    if e['name'] in ILLUM:
        d['label']='illumination boundary (not a geometric edge)'; distract.append(d); continue
    polylines.append(d)
# rim widths
for d in polylines:
    if d['class']=='rim_face':
        P=np.array(d['points']); w,_=ctree.query(P)
        d['band_width_px']=np.round(w,2).tolist(); d['band_width_px_median']=round(float(np.median(w)),2); d['band_width_px_range']=[round(float(w.min()),2),round(float(w.max()),2)]
        d['band_brightness_excess_L']=d['contrast_L']
        d['nearer_side']='same blade on both sides; the bright band lies on the LEFT of travel (toward the silhouette)'
# explicit near-side statements
by['blade4_edge_over_wall'][0]['nearer_side']='blade 4 (brighter side; on the RIGHT of the downward travel = screen left); the shaded lower hub wall is on the screen right'
by['stub3_band_inner'][0]['nearer_side']='the stub (remaining root of blade 3, bright, on the LEFT of travel = bench side) stands proud of the wall; the shaded hub wall is on the RIGHT of travel (toward the hub centre)'
by['stub3_square_end'][0]['nearer_side']='stub of blade 3 (bright, lower-left); wall patch on the upper-right'
by['root_line_blade4'][0]['nearer_side']='crease: hub wall on the LEFT of travel (above), blade 4 upper face on the RIGHT (below); neither occludes the other except near the cw end where the hub shoulder is in front'
# derived wall coordinates
for nm in ('root_line_blade4','stub3_band_inner','wall_tick_b3','wall_tick_right_of_b4','wall_line_right_of_b4'):
    d,P=by[nm]; Ps=(P[::4] if len(P)>12 else P); wc=wallcoords(Ps)
    ok=(wc[:,0]>240)&(wc[:,0]<350); d_pts=np.round(Ps,1).tolist()
    d['derived_wall_coords']=dict(note='ASSUMES the point lies on the cylinder of radius %.2f mm (R_out of the baseline 3D hub fit, f=1.0xH) : azimuth_fan_deg (ccw on screen, 0=+u), depth_below_top_of_wall_circle_mm (below the R_out circle at z=%.2f mm), every 4th point; model dependent, for orientation only'%(Rout*mmu,zsil*mmu),
        points_used=d_pts,azimuth_fan_deg=np.round(wc[:,0],1).tolist(),depth_below_top_of_wall_circle_mm=np.round(wc[:,1],2).tolist(),well_conditioned=ok.tolist(),reproj_resid_px_max=round(float(wc[:,2].max()),3),
        caveat='entries with well_conditioned=false lie within ~35 deg of the wall limb (az ~207) where azimuth and depth cannot be separated; ignore them')
# ---------- silhouette reference polylines (already part of the fan contour) -------------------------
def cref(name,cls,blade,i0,i1,desc,conf=0.6):
    idx=np.arange(i0,i1+1)
    return dict(name=name,**{'class':cls},blade=blade,on_silhouette=True,contour_index_range=[i0,i1],points=np.round(C[idx],2).tolist(),n_points=len(idx),
                end_points=[np.round(C[i0],1).tolist(),np.round(C[i1],1).tolist()],sigma_px=0.5,confidence=conf,contrast_L=None,nearer_side='fan (inside the contour); bench outside',
                description=desc+' Taken from scene05/contour_fan.json (not re-measured); NOT in edge_map.png because it is the outer outline.')
r3=stub['stubs'][0]['outer_contour_index_range']; r2=stub['stubs'][1]['cut_face_contour_index_range']; b1=stub['blade1_integrity']
sil=[cref('stub3_band_outer','cut_scar',3,r3[0],r3[1],'Outer (bench-side) outline of the blade-3 stub band = ragged sawn edge of the remaining blade root (saw burrs +-1.5 px).'),
     cref('stub3_sliver','cut_scar',3,r3[1]+1,1346,'Outline of the sliver of plastic hanging from the cw end of the blade-3 stub band (hand-traced polygon inside the box u 526..552, v 630..653, +-1 px).',0.5),
     cref('scar2_flush_cut_outline','cut_scar',2,r2[0],r2[1],'Right-flank silhouette of the hub where blade 2 was sawn off flush: wall / bottom-rim outline with ragged whitish saw burrs between v 452 and 500 and a 2 px bump at (652.3,496.7).',0.5),
     cref('kerf_wedge_hub_side','cut_scar',1,b1['hub_side_of_gap_contour_index_range'][0],b1['hub_side_of_gap_contour_index_range'][1],'Hub side of the kerf wedge at the cw root corner of blade 1: outline of the hub shoulder (bright, in front) against the dark wedge.'),
     cref('kerf_wedge_blade_side','cut_scar',1,b1['root_side_cut_edge']['contour_index_range'][0],b1['root_side_cut_edge']['contour_index_range'][1],'Blade side of the kerf wedge: straight root-side (sawn or torn) edge of blade 1 from its cw root corner to the wedge apex.'),
     cref('blade1_ragged_lower_edge','cut_scar',1,b1['ragged_lower_edge']['contour_index_range'][0],b1['ragged_lower_edge']['contour_index_range'][1],'Ragged, ink-specked lower edge of blade 1 next to its cw root corner (saw damage).',0.4)]
# ---------- distractors ------------------------------------------------------------------------------
mk=hub['marks']
hw=mk['handwriting']
distract.append(dict(label='handwriting (marker ink)',bbox_u0v0u1v1=[596,388,628,472],components=hw.get('ink_components_bbox_u0v0u1v1_npx'),note='scribble + "11 mm"/"1.1 mm" on the hub top face, from scene05/hub.json'))
for dct in mk.get('ink_dots',[]): distract.append(dict(label='ink dot',centre=[dct['u'],dct['v']],radius_px=5,note=dct.get('note','')))
for c in hub['dimples']['centres']: distract.append(dict(label='moulded dimple on the recess floor (in hub.json, geometric but tiny)',centre=[c['u'],c['v']],radius_px=5))
# dark specks inside the fan
def ell_dist(e,P):
    th=np.deg2rad(e['theta_deg']); ct,st=np.cos(th),np.sin(th); x=(P[:,0]-e['cx'])*ct+(P[:,1]-e['cy'])*st; y=-(P[:,0]-e['cx'])*st+(P[:,1]-e['cy'])*ct
    r=np.hypot(x/e['a'],y/e['b']); return (r-1)*0.5*(e['a']+e['b'])
_acc_tree=cKDTree(np.vstack([np.array(d['points']) for d in polylines]))
dd=L-ndi.median_filter(L,size=11)
sp=(dd<-5)&Me
lb,n=ndi.label(sp)
specks=[]
for i,slc in enumerate(ndi.find_objects(lb),1):
    a=int((lb[slc]==i).sum())
    if 3<=a<=80:
        cy,cx=ndi.center_of_mass(lb==i) if a<0 else (slc[0].start+ (np.nonzero(lb[slc]==i)[0].mean()), slc[1].start+(np.nonzero(lb[slc]==i)[1].mean()))
        if 596<=cx<=628 and 388<=cy<=472: continue
        hh=slc[0].stop-slc[0].start; ww=slc[1].stop-slc[1].start
        if max(hh,ww)>9 or a<0.35*hh*ww: continue           # elongated -> a line, not a speck
        pc=np.array([[cx,cy]])
        if min(abs(float(ell_dist(EF[k],pc)[0])) for k in ('recess_top_edge','recess_floor_edge','boss_base','boss_top_edge','bore'))<3.0: continue
        if _acc_tree.query(pc)[0][0]<2.5: continue
        specks.append(dict(label='dark speck / ink dot / dirt',centre=[round(float(cx),1),round(float(cy),1)],area_px=a,radius_px=round(float(np.sqrt(a/np.pi))+2,1)))
distract+=specks
distract.append(dict(label='stain (discoloured, matt patch) on the upper face of blade 4 next to its root',bbox_u0v0u1v1=[412,598,478,645],note='irregular grey-brown blotches; all chains inside are stain boundaries'))
distract.append(dict(label='scratch or pen stroke on blade 1',points=[[604.0,357.5],[613.0,348.0]],note='thin dark dash 13 px long'))
for b in bl['blades']:
    for h in b.get('highlight_lines',[]):
        distract.append(dict(label='specular highlight / bright rim line (from scene05/blades.json)',blade=b['index'],points=h['polyline']))
hubinfo=pickle.load(open('hubinfo.pkl','rb')); invisible=[]
for b,info in hubinfo.items():
    inv=~info['valid']; lb_,n_=ndi.label(inv)
    for q in range(1,n_+1):
        idx=np.nonzero(lb_==q)[0]
        if len(idx)<4: continue
        invisible.append(dict(blade=b,from_px=np.round(info['seed'][idx[0]],1).tolist(),to_px=np.round(info['seed'][idx[-1]],1).tolist(),length_px=int(len(idx)),
            note='hub outline over the blade has no reliably measurable step here (hub edge and blade equally bright, or contrast erratic over a few px); expected position = far-silhouette ellipse of hub.json (prediction, not a measurement)'))
distract.append(dict(label='soft limb-darkening ramp of the rounded hub shoulder, 2-5 px INSIDE the hub outline over blades 0, 1 and 5 (about 1 L/px over 4-6 px); its gradient maximum lies 2.5-3.8 px inside the true outline and must not be used as the hub edge',blades=[0,1,5]))
# candidate chains not explained by an accepted polyline
cands=pickle.load(open('cands.pkl','rb'))
acc=np.vstack([np.array(d['points']) for d in polylines]+[np.array(d['points']) for d in sil]); atree=cKDTree(acc)
far=EF['wall_silhouette_far']; rim=EF['wall_bottom_rim']
nauto=0; in_hub_json=[]
for c in cands:
    if c['src']=='N': continue
    P=c['P']; ln=float(np.hypot(*np.diff(P,axis=0).T).sum())
    if ln<10: continue
    da,_=atree.query(P)
    if np.median(da)<1.6: continue
    ringd=np.min(np.abs(np.stack([ell_dist(EF[k],P) for k in ('recess_top_edge','recess_floor_edge','boss_base','boss_top_edge','bore')])),axis=0)
    cen=P.mean(0); dfar=np.median(ell_dist(far,P)); dcont=np.median(ctree.query(P)[0])
    if np.median(ringd)<3.0: in_hub_json.append(c['id']); continue
    if dfar<-12:
        lab_='hub top face: soft shading / highlight / mark (not a hub ring)'
        if 590<=cen[0]<=632 and 384<=cen[1]<=476: lab_='handwriting (marker ink) outline'
    elif dfar<3 and np.median(ell_dist(rim,P))<3:
        lab_='soft shading on the rounded shoulder / shaded near-side wall (shading terminator, highlight on the shoulder), not a sharp geometric edge'
    elif 412<=cen[0]<=478 and 598<=cen[1]<=645: lab_='stain boundary on blade 4'
    elif dcont<4.0: lab_='bright rim line / edge halo within 4 px of the fan outline'
    elif dcont<10: lab_='highlight or shading line running parallel to a blade edge (inside the rim band)'
    else: lab_='specular highlight streak or soft shading on a blade face'
    distract.append(dict(label=lab_,source='auto chain %s%d'%(c['src'],c['id']),kind={'E':'step edge s1.0','S':'step edge s2.0','V':'dark line','R':'bright line'}[c['src']],points=np.round(P[::2],1).tolist(),length_px=round(ln,1))); nauto+=1
# ---------- edge map ---------------------------------------------------------------------------------
def splat(A,P,amp,sg=0.8):
    for p in P:
        x0,y0=int(np.floor(p[0])),int(np.floor(p[1]))
        for yy in range(y0-2,y0+4):
            for xx in range(x0-2,x0+4):
                if 0<=yy<H and 0<=xx<W:
                    A[yy,xx]=max(A[yy,xx],amp*np.exp(-((xx-p[0])**2+(yy-p[1])**2)/(2*sg*sg)))
own=np.zeros((H,W)); 
for d in polylines: splat(own,resample(np.array(d['points']),0.5),255*d['confidence'])
hubm=np.zeros((H,W)); HZ=np.load(SCENE+'hub_edges.npz')
for k in ('recess_top_edge','recess_floor_edge','boss_base','boss_top_edge','bore'):
    conf=EF[k]['confidence']*(1.0 if EF[k]['is_sharp_edge'] else 0.5)
    t=np.linspace(0,2*np.pi,int(2*np.pi*EF[k]['a']*2)); splat(hubm,ellipse_pts(EF[k],t),255*conf)
# distractor mask
dm=np.zeros((H,W),np.uint8)
for d in distract:
    if 'bbox_u0v0u1v1' in d and 'handwriting' in d['label']: u0,v0,u1,v1=d['bbox_u0v0u1v1']; dm[v0:v1+1,u0:u1+1]=1
    if 'centre' in d and 'dimple' not in d['label']: cv2.circle(dm,(int(round(d['centre'][0])),int(round(d['centre'][1]))),int(np.ceil(d.get('radius_px',4))),1,-1)
both=np.maximum(own,hubm)
for A,nm in ((both,'edge_map.png'),(own,'edge_map_no_hub_rings.png')):
    A=A.copy(); A[~Me]=0; A[dm>0]=0
    atomic_png(OUT+nm,np.clip(np.round(A),0,255).astype(np.uint8))
# ---------- summary + json ---------------------------------------------------------------------------
notes=dict(
 conventions='(u,v) full-resolution px, pixel centres at integers; points ~1 px apart; travel direction of a polyline is its point order; "right of travel" = tangent rotated +90 deg in (u,v) (clockwise on screen).',
 scene_inputs_loaded_fresh={k:time.ctime(os.path.getmtime(SCENE+k)) for k in ('mask_fan.png','contour_fan.json','hub.json','blades.json','stub.json','scene.json')},
 verify_report_present=os.path.exists(SCENE+'verify_report.json'),
 edge_map='edge_map.png = max over Gaussian splats (sigma 0.8 px) of 255*confidence along (a) all polylines of this file that are not on the silhouette and (b) the five hub rings of scene05/hub.json (recess_top_edge, recess_floor_edge, boss_base, boss_top_edge, bore; ellipse fits, weight 255*confidence, soft rings halved). Zero outside mask_fan eroded by 2 px, on the handwriting box and on specks. edge_map_no_hub_rings.png = (a) only.',
 candidates_matching_hub_rings='%d auto chains coincide with hub rings already in hub.json and were neither re-measured nor listed as distractors'%len(in_hub_json),
 blade_over_blade='none: no blade overlaps a neighbour anywhere in this view (gaps between all neighbouring blades at the hub).',
)
out=dict(photo='05',image_size=[W,H],polylines=polylines+sil,distractors=distract,hub_outline_invisible_parts=invisible,notes=notes)
pickle.dump(dict(polylines=polylines,sil=sil,distract=distract),open('final_work.pkl','wb'))
json.dump(out,open(OUT+'edges_core.tmp.json','w'))
os.replace(OUT+'edges_core.tmp.json',OUT+'edges_core.json')
print('polylines',len(polylines),'silhouette refs',len(sil),'distractors',len(distract),'(auto chains %d, specks %d)'%(nauto,len(specks)))
for d in polylines:
    print('%-26s %-15s b%s n=%3d len=%6.1f contrast=%5.2f sigma=%.2f conf=%.2f %s'%(d['name'],d['class'],d['blade'],d['n_points'],d['length_px'],d['contrast_L'],d['sigma_px'],d['confidence'],d.get('band_width_px_median','')))
    if 'derived_wall_coords' in d:
        w=d['derived_wall_coords']; print('     az',w['azimuth_fan_deg']); print('     depth',w['depth_below_top_of_wall_circle_mm']); print('     ok',[int(x) for x in w['well_conditioned']])
