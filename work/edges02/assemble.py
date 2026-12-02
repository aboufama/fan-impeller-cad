"""Assemble edges.json, edge_map.png and overlays from the traced features (F.pkl). Scene data is loaded fresh from scene02."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from trace import *
from pose import load_pose, ray_cyl
import pickle, time
from scipy.spatial import cKDTree
from scipy.ndimage import uniform_filter1d
F=pickle.load(open('F.pkl','rb'))
img=load(); mask=load_mask(); H,W=mask.shape
er=cv2.erode(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
hub=json.load(open(SCENE+'/hub.json')); blades=json.load(open(SCENE+'/blades.json'))
cj=json.load(open(SCENE+'/contour_fan.json')); cont=np.array(cj['points']); ctree=cKDTree(cont)
hedges=np.load(SCENE+'/hub_edges.npz')
P=load_pose()
def sm(p,k=5):
    p=np.asarray(p,float)
    if len(p)<k+2: return p
    q=np.stack([uniform_filter1d(p[:,0],k,mode='nearest'),uniform_filter1d(p[:,1],k,mode='nearest')],1); q[0]=p[0]; q[-1]=p[-1]; return q
def wallmap(p):
    az,z,X,disc=ray_cyl(P,p)
    return [[round(float(a),1),round(float(zz),1)] if np.isfinite(a) else None for a,zz in zip(az,z)]
polylines=[]; aux=[]; distractors=[]
def emit(lst,name,cls,blade,pts,nearer,contrast,conf,sigma,note,measured=True,extra=None,kind='edge'):
    pts=np.asarray(pts,float)
    d={'name':name,'class':cls,'blade':blade,'kind':kind,'measured':measured,'n_points':int(len(pts)),
       'points':[[round(float(u),2),round(float(v),2)] for u,v in pts],
       'end_points':[[round(float(pts[0,0]),2),round(float(pts[0,1]),2)],[round(float(pts[-1,0]),2),round(float(pts[-1,1]),2)]],
       'nearer_side':nearer,'contrast_Lstar':None if contrast is None else round(float(contrast),2),'confidence':conf,'sigma_px':sigma,'note':note}
    if extra: d.update(extra)
    lst.append(d); return d
def f(name): return F[name]
# ---------------- hub outline against far-side blades ----------------
r=f('hub_over_blade_0_measured'); p=r['points'][4:]
emit(polylines,'hub_over_blade_0_measured','hub_over_blade',0,p,'right of travel (hub shoulder occludes blade 0)',np.mean(r['contrast'][4:]),0.7,0.6,
     'Far shoulder silhouette of the hub against the dark low (clockwise) edge zone of blade 0; hub brighter. Lies 0.2-0.8 px inside the hub.json wall_silhouette_far ellipse.')
r=f('hub_over_blade_0_inferred')
emit(polylines,'hub_over_blade_0_inferred','hub_over_blade',0,r['points'],'right of travel (hub shoulder occludes blade 0)',None,0.45,1.0,
     'NOT MEASURED: arc of the hub.json wall_silhouette_far ellipse between the blade-0 junction and the measured part. No photometric edge exists at the true silhouette here (hub limb and blade both L*~88.5). The ellipse fits the true silhouette with 0.0+-0.1 px offset in the bench arcs on both sides (t=210-237 and 288-318 deg). The only visible feature is a soft shading step 2-3.75 px INSIDE the ellipse (see distractor limb_shading_0): do not fit the silhouette to it.',measured=False)
r=f('crevice_1_centre'); p=r['points']
emit(polylines,'hub_over_blade_1','hub_over_blade',1,p,'right of travel (hub shoulder occludes blade 1)',np.mean(r['contrast']),0.75,0.6,
     'Centre line of the thin dark crevice line (valley of L*, depth ~4.5 L*, 1.5-2.5 px wide) that separates the hub shoulder from blade 1; the hub occluding edge lies within +-0.7 px of it. The line coincides with the hub.json far ellipse within +-0.5 px. On its hub side the shoulder shows a gradual limb-shading ramp (see auxiliary crevice_1_inner_flank, up to 2 px inside). The crevice widens downward into the kerf wedge: it is probably the saw kerf / gap between hub and blade 1 (dark specks along it), not a moulded junction. contrast_Lstar = line centre minus mean of both sides.',kind='dark_line')
r=f('hub_over_blade_1')
emit(aux,'crevice_1_inner_flank','hub_over_blade',1,r['points'],None,None,0.4,0.8,'Hub-side flank (maximum of the hub-to-dark gradient) of the crevice between hub and blade 1; 0.7 px inside the line centre in the upper part, up to 2 px inside in the lower part where the hub limb shading forms a ramp. Not the occluding edge.')
rl=f('hub_over_blade_5_lower'); ru=f('hub_over_blade_5_upper')
emit(polylines,'hub_over_blade_5_lower','hub_over_blade',5,rl['points'],'right of travel (hub occludes blade 5)',np.mean(rl['contrast']),0.6,0.7,
     'Hub left outline against blade 5, lower part (v 358-413): here the hub limb is DARKER than the blade behind it (limb shading), the edge is the outer flank of a faint dark line; within +-0.5 px of the hub.json far ellipse / left tangent. Negative contrast = hub side darker.')
emit(polylines,'hub_over_blade_5_upper','hub_over_blade',5,ru['points'],'right of travel (hub occludes blade 5)',np.mean(ru['contrast']),0.7,0.6,
     'Hub outline against the dark low (clockwise, upper) edge zone of blade 5 (v 343-356); hub brighter.')
# ---------------- kerf wedge ----------------
r=f('kerf_wedge_hub_side')
emit(polylines,'kerf_wedge_hub_side','cut_scar',1,r['points'],'right of travel (hub shoulder; it occludes the wedge interior)',np.mean(r['contrast']),0.8,0.5,
     'Left boundary of the dark kerf wedge beside the clockwise root corner of blade 1 = hub right outline (shoulder/top of wall) there. Bright side (right of travel) = hub; dark side = wedge interior.',extra={'blades_involved':[1,2],'also_class':'hub_over_blade'})
r=f('kerf_wedge_blade_side')
emit(polylines,'kerf_wedge_blade_side','cut_scar',1,r['points'],'left of travel (blade 1 sawn root-side edge, nearer than the wedge interior)',np.mean(r['contrast']),0.8,0.5,
     'Right boundary of the kerf wedge = straight sawn root-side edge of blade 1 running to its free lower root corner near (535,350-355). Bright side (left of travel) = blade 1 top face; dark side = wedge interior (grey, L* 46-60 = shaded hub side wall / cut faces seen through the gap; the brown bench appears only below v~350). The wedge bottom (opening toward the bench) is on the outer contour (contour indices ~719-736).',extra={'blades_involved':[1,2]})
r=f('b2_band_inner')
_seg=cont[730:830]   # right-hand hub outline below the wedge
_w=np.array([np.interp(v,_seg[:,1],_seg[:,0])-u for u,v in r['points']])   # horizontal width to the outer contour
emit(polylines,'b2_band_inner','cut_scar',2,r['points'],None,np.mean(r['contrast']),0.45,0.5,
     'Inner (hub-side) boundary of the uniform grey band (L* 58-62; horizontal width to the outline grows from ~2 px at v 364 to ~13 px at v 412) that runs along the right-hand outline of the hub from the bottom of the kerf wedge (v~363) to v~413; its outer boundary is the fan outer contour. The boundary is sharp here (80 -> 60 L* within 2-3 px) whereas the shoulder shading terminator further round the near side is gradual (5-8 px). Candidate reading A (confidence 0.45): edge of the flat sawn surface left where blade 2 was cut off flush (scene02 verifier: the outline here is 0-2.5 px INSIDE the intact hub outline, i.e. material was removed); the band itself would be sawn plastic in shade. Reading B: merely the shaded side wall seen at grazing incidence at the limb, the boundary being the shoulder/wall shading terminator. No stub, burr line or texture separates A from B in this photo; no protruding blade-2 stub exists. Bright side (right of travel) = lit hub shoulder.',
     extra={'band_width_horizontal_px':{'mean':round(float(_w.mean()),2),'at_v372':round(float(np.interp(372,r['points'][:,1],_w)),2),'at_v386':round(float(np.interp(386,r['points'][:,1],_w)),2),'at_v398':round(float(np.interp(398,r['points'][:,1],_w)),2),'at_v410':round(float(np.interp(410,r['points'][:,1],_w)),2)},'outer_outline':'fan outer contour (contour_fan.json indices ~737-800)','wall_coords_nominal_pose_az_deg_z_mm':wallmap(r['points'][::6]),'surface':'undetermined: sawn plastic (probable) or shaded wall'})
# ---------------- blade 4 ----------------
r=f('root_line_4')
emit(polylines,'root_line_4','root_line',4,r['points'],None,np.mean(r['contrast']),0.8,0.5,
     'Junction of the +Z (visible) face of blade 4 with the shaded near hub wall. Wall (above, L*~75) darker than blade (below, L*~85). First point = low (clockwise) end where the line disappears behind the hub left silhouette at the very bottom of the wall (the root continues hidden); last point = high (counter-clockwise) end where the blade edge leaves the wall. 10-90% transition width 2 px = image blur: NO fillet, pad or thickening wider than ~1.5 px (~0.5 mm) is visible. A 3-5 px wide band of grey dirt lies on the blade 2-5 px below the line (distractor).',
     extra={'low_end':[round(float(r['points'][0,0]),2),round(float(r['points'][0,1]),2)],'high_end':[round(float(r['points'][-1,0]),2),round(float(r['points'][-1,1]),2)],'fillet_width_px':{'value':None,'upper_bound':1.5},
            'wall_coords_nominal_pose_az_deg_z_mm':wallmap(r['points'][::6])})
r=f('blade_over_hub_4')
emit(polylines,'blade_over_hub_4','blade_over_hub',4,r['points'],'right of travel (blade 4, raised counter-clockwise edge in front of the lower hub wall)',np.mean(r['contrast']),0.9,0.4,
     'High (counter-clockwise) edge of blade 4 from its root end down to where it crosses the hub bottom rim (there it continues as the outer contour, junction_first of blade 4). Bright = blade, dark = shaded lower wall (pad region).')
r=f('pad_4_top')
emit(polylines,'pad_4_top','other',4,r['points'],None,np.mean(r['contrast']),0.6,0.5,
     'Thin bright horizontal line (1 px wide, with a dark line just below it) on the near wall, starting at the root end of the blade-4 high edge and running 11 px counter-clockwise at the same wall height: top edge of an outlined trapezoidal patch (mould shut-off / parting step under the blade edge). Nominal-pose wall coords az -103..-98 deg, z ~ -13 mm.',kind='bright_line',extra={'wall_coords_nominal_pose_az_deg_z_mm':wallmap(r['points'][::4])})
r=f('pad_4_side')
emit(polylines,'pad_4_side','other',4,r['points'],None,np.mean(r['contrast']),0.5,0.8,
     'Faint dotted dark line (with one white dot at (391.3,499.2)) running from the end of pad_4_top obliquely down to the bottom rim: counter-clockwise side of the patch. The wall inside the patch (toward blade 4) is ~3 L* darker than outside. Alternative reading: scar/saw mark of the low root end of removed blade 3, which ended here (see notes).',kind='dark_line',extra={'wall_coords_nominal_pose_az_deg_z_mm':wallmap(r['points'][::4])})
r=f('pad_3_side')
emit(polylines,'pad_3_side','other',3,r['points'],None,np.mean(r['contrast']),0.5,0.5,
     'Thin dark line (1-1.5 px wide, depth 6-15 L*, wider at the top) on the lower-right wall running from (503.4,433.5) down to a notch in the outline at (504.7,449.6), 5-11 px counter-clockwise of the squared end of the blade-3 stub. After a 60 deg rotation it coincides with pad_4_side (nominal pose: az -35.4 vs -37.7..-34.6 deg, z -15..-24 mm), so it is read as the same moulded patch edge at blade 3. Alternative: saw nick / scar of the low root end of removed blade 2.',kind='dark_line',extra={'wall_coords_nominal_pose_az_deg_z_mm':wallmap(r['points'][::4])})
# ---------------- blade 3 stub ----------------
r=f('sliver_upper')
emit(polylines,'sliver_upper','cut_scar',3,r['points'],'left of travel (top face of the blade-3 root stub, which stands proud of the wall)',np.mean(r['contrast']),0.85,0.4,
     'Upper (hub-side) outline of the blade-3 root stub: where its lit top (+Z) face meets the shaded hub wall = root line of blade 3 on the wall. First point = top corner of the squared upper end (the high, counter-clockwise end of the root, at about mid wall height); last point = where the stub crosses the hub bottom rim; beyond it the stub continues as a free hanging sliver (sliver_tip_upper, on the outer contour).',
     extra={'upper_end':[round(float(r['points'][0,0]),2),round(float(r['points'][0,1]),2)],'rim_crossing':[round(float(r['points'][-1,0]),2),round(float(r['points'][-1,1]),2)],'surface':'remaining blade stub (moulded top face), not sawn','wall_coords_nominal_pose_az_deg_z_mm':wallmap(r['points'][::8])})
r=f('sliver_lower'); pu=f('sliver_upper')['points']
w=cKDTree(pu).query(r['points'])[0]
emit(polylines,'sliver_lower','cut_scar',3,r['points'],'right of travel (stub top face); the other side is the sawn face turned outward/down',np.mean(r['contrast']),0.8,0.5,
     'Lower outline of the lit top face of the blade-3 stub = upper edge of the rough sawn face (dark grey lip with burrs, 2-4 px wide, whose outer outline is the fan outer contour). Top-face width between sliver_upper and sliver_lower is given in top_face_width_px.',
     extra={'top_face_width_px':{'mean':round(float(w.mean()),2),'min':round(float(w.min()),2),'max':round(float(w.max()),2),'at_upper_end':round(float(w[:8].mean()),2),'at_rim':round(float(w[-8:].mean()),2)},'surface':'boundary between moulded stub top face (bright) and sawn plastic surface (rough, dark)'})
r=f('sliver_end')
emit(polylines,'sliver_end','cut_scar',3,r['points'],'right of travel (stub)',np.mean(np.abs(r['contrast'])),0.7,0.6,
     'Squared upper end of the blade-3 stub (about 9.5 px long), read as the root end of the original high (counter-clockwise) blade edge, not a break: beyond it lies the lighter patch bounded by pad_3_side. Two black specks at (496.5,454.5) sit on the stub next to it.')
r=f('sliver_tip_upper')
emit(aux,'sliver_tip_upper','cut_scar',3,r['points'],'left of travel (hanging sliver)',np.mean(r['contrast']),0.8,0.5,
     'Upper-left edge of the free hanging tip of the blade-3 sliver beyond the hub rim, to the tip near (411,519.5); a detached bright speck lies at (409.5,521.5). This edge is part of the fan OUTER contour (exterior, not an interior edge) and is listed for completeness only.',extra={'coincides_with_outer_contour':True})
# ---------------- rim faces ----------------
SL=np.load('straight_L.npy'); dd=np.load('straight_d.npy')
for b,nm in ((0,'rim_face_0'),(1,'rim_face_1'),(4,'rim_face_4'),(5,'rim_face_5')):
    r=f(nm); p=sm(r['points'],7); n=normals(p)
    width,ci=ctree.query(p)
    Lin=samp(Lsm(0.7),p+3.0*n); Lband=np.array([samp(Lsm(0.7),p[i]-np.linspace(0.5,2.5,5)[:,None]*n[i]).max() for i in range(len(p))])
    c=Lband-Lin
    cs=uniform_filter1d(c,9,mode='nearest')
    good=cs>=1.3
    # longest run
    best=(0,0); i=0
    while i<len(good):
        if good[i]:
            j=i
            while j<len(good) and good[j]: j+=1
            if j-i>best[1]-best[0]: best=(i,j)
            i=j
        else: i+=1
    a,bq=best
    if bq-a<10: continue
    pp=p[a:bq]; ww=width[a:bq]
    emit(polylines,nm,'rim_face',b,pp,None,-float(np.mean(c[a:bq])),0.6,0.7,
         'Inner boundary of the narrow bright band along the high (counter-clockwise) edge of blade %d: the rim (edge face / rounded edge of the blade thickness) is turned toward the camera and catches light (band 2-4 L* brighter than the blade face, brightest 2.5-4.5 px inside the outline). Band lies between this polyline and the outer contour (left of travel); travel is clockwise along the contour. Negative contrast = blade face (right of travel) darker than band. Trimmed to where the band is >=1.3 L* brighter than the face; it fades toward the tip.'%b,
         extra={'band_width_px':[round(float(x),2) for x in ww],'band_width_stats_px':{'mean':round(float(ww.mean()),2),'min':round(float(ww.min()),2),'max':round(float(ww.max()),2),'first_third_mean':round(float(ww[:len(ww)//3].mean()),2),'last_third_mean':round(float(ww[-len(ww)//3:].mean()),2)},
                'contour_index_range':[int(ci[a]),int(ci[bq-1])],'band_side':'left of travel (toward outer contour)'})
    print(nm,'kept',a,bq,'of',len(p),'width mean %.2f min %.2f max %.2f'%(ww.mean(),ww.min(),ww.max()),'contrast %.2f'%np.mean(c[a:bq]))
# ---------------- distractors ----------------
def dis(name,typ,pts,note,blade=None,extra=None):
    d={'name':name,'type':typ,'blade':blade,'points':[[round(float(u),2),round(float(v),2)] for u,v in np.asarray(pts,float)],'note':note}
    if extra: d.update(extra)
    distractors.append(d)
r=f('limb_shading_0'); dis('limb_shading_0','soft_shading',sm(r['points'],7),'Soft brightness step (2.8 L*, sigma ~1.4 px) on the hub shoulder 2-3.75 px INSIDE the true far silhouette behind blade 0: limb shading of the rounded shoulder, not the occluding edge.',0)
r=f('limb_shading_5'); dis('limb_shading_5','soft_shading',sm(r['points'],7),'Same limb shading on the hub left shoulder next to blade 5, ~3 px inside the outline.',5)
r=f('shoulder_terminator'); p=r['points']; keep=(p[:,0]>=369)&~((p[:,0]>505)&(p[:,1]<414))
pt=p[keep]
dis('shoulder_terminator_near_side','soft_shading',sm(pt,7),'Boundary between the bright rounded shoulder and the shaded side wall on the camera side (contrast 15-30 L*, 10-90% width 3-6 px; sharpest at the right limb where the shaded wall is seen as a 5-7 px wide uniform grey band L*~60 along the outline, v 365-445). It is a shading terminator on the roundover, within ~1.5 px of the continuation of the hub.json far ellipse; useful as a soft cue for the top of the wall, NOT a sharp geometric edge. The grey band at the right limb is the shaded wall itself, not a resolvable blade-2 scar.')
hw=hub['other_marks']['handwriting']['bbox_uv']
dis('handwriting','marker_ink',[[hw[0]-3,hw[1]-3],[hw[2]+3,hw[1]-3],[hw[2]+3,hw[3]+3],[hw[0]-3,hw[3]+3],[hw[0]-3,hw[1]-3]],'Bounding polygon of the hand-written note on the annular top face ("11mm"/"1.1mm" after a scribble).')
auto_sp=json.load(open('specks_auto.json'))
def _ellp(e,n=1500):
    t=np.linspace(0,2*np.pi,n); th=np.deg2rad(e['theta_deg']); c,s=np.cos(th),np.sin(th); x=e['a']*np.cos(t); y=e['b']*np.sin(t)
    return np.stack([e['cx']+x*c-y*s,e['cy']+x*s+y*c],1)
_rings=cKDTree(np.vstack([_ellp(e) for e in hub['features'] if e.get('cx') is not None and e['name'] in('recess_top_edge','recess_floor_edge','boss_base','boss_top_edge','bore','bore_outer_ring')]+[hedges['bore_flat']]))
_dimples=np.array([[d['u'],d['v']] for d in hub['dimples']])
_acc=cKDTree(np.vstack([np.asarray(d['points']) for d in polylines if d['name'] in('pad_3_side','pad_4_side','pad_4_top')]))
specks=[]
for u,v,area,dep in auto_sp:
    if hw[0]-5<=u<=hw[2]+5 and hw[1]-5<=v<=hw[3]+5: continue
    if _rings.query([u,v])[0]<3.5: continue
    if np.min(np.hypot(_dimples[:,0]-u,_dimples[:,1]-v))<4.5: continue
    if _acc.query([u,v])[0]<1.5: continue
    specks.append([u,v])
for s_ in [[359.0,341.5],[496.5,454.5],[358.5,486.5],[363.5,487.0],[391.3,499.2]]:
    if min(np.hypot(a-s_[0],b-s_[1]) for a,b in specks)>2.5: specks.append(s_)
print('specks',len(specks))
for i,s in enumerate(specks): dis('speck_%d'%i,'dirt_or_ink_speck',[s],'dark (or bright) dirt/ink speck, radius ~2 px; automatic detection (L* more than 7 below the 11x11 median) plus manual readings')
dis('tick_mark','ink_or_scratch',[[495,279],[499,282.5]],'short dark tick crossing the hub/blade-1 crevice')
dis('dirt_band_blade4_root','dirt',[[316,479],[330,486],[350,491.5],[368,491.5],[366,496],[350,499],[330,494],[316,485],[316,479]],'grey speckled dirt band on the blade-4 top face along its root (closed polygon)',4)
for hl in sum([[(b['index'],h) for h in b.get('highlight_lines',[])] for b in blades['blades']],[]):
    dis('highlight_blade%d'%hl[0],'specular_or_shading_ridge',hl[1]['polyline'],'brightness ridge from scene02/blades.json (lighting dependent)',hl[0])
dis('highlight_streak_blade0','specular_or_shading_ridge',[[365,150],[365.5,180],[366,210],[366.5,235],[367,250]],'vertical bright streak on blade 0 that ends at the hub silhouette (candidate chains 4/177/183/326)',0)
for b,(i0,i1),wd in ((1,(505,740),'up to 6 px'),(4,(1420,1650),'up to 5 px'),(5,(2010,2125),'up to 4 px'),(0,(40,166),'broad gradient')):
    idx=np.arange(i0,i1,3)
    dis('low_edge_shading_blade%d'%b,'soft_shading',cont[idx],'Dark soft band along the low (clockwise) edge of blade %d where the surface curls down and away from the light (%s wide, no sharp inner edge): contour points of that stretch are listed, the band lies just inside them.'%(b,wd),b,{'contour_index_range':[i0,i1]})
dis('pad_region_shadow_blade4','cast_shadow_or_tone',[[370.5,489.5],[386.5,490],[393,503.5],[364.5,500],[370.5,489.5]],'Darker trapezoid of wall right of the blade-4 edge (inside pad_4_top/pad_4_side): partly cast shadow of blade 4; its outline is given as geometric (class other) but the tone difference itself is not.',4)
# leftover automatic candidates
cands=pickle.load(open('cands.pkl','rb'))
acc=np.vstack([np.asarray(d['points']) for d in polylines+aux]+[np.asarray(d['points']) for d in distractors if len(d['points'])>1])
ringpts=np.vstack([hedges[k] for k in hedges.files])
# dense hub ellipses from hub.json
def ellp(e,n=1500):
    t=np.linspace(0,2*np.pi,n); th=np.deg2rad(e['theta_deg']); c,s=np.cos(th),np.sin(th); x=e['a']*np.cos(t); y=e['b']*np.sin(t)
    return np.stack([e['cx']+x*c-y*s,e['cy']+x*s+y*c],1)
rings=np.vstack([ellp(e) for e in hub['features'] if e.get('cx') is not None]+[ringpts])
ta=cKDTree(acc); tr=cKDTree(rings)
left=[]
for c in cands:
    p=c['pts']
    if len(p)<10: continue
    da=np.median(ta.query(p)[0]); dr=np.median(tr.query(p)[0]); dc=np.median(ctree.query(p)[0])
    if da<=2.0 or dr<=2.5: continue
    m=p.mean(0)
    if hw[0]-4<=m[0]<=hw[2]+4 and hw[1]-4<=m[1]<=hw[3]+4: typ='marker_ink'
    elif dc<=6: typ='rim_highlight_or_low_edge_shading'
    elif ((m[0]-395.2)/128)**2+((m[1]-358)/115)**2<1: typ='hub_top_or_wall_shading_mark'
    else: typ='blade_shading_highlight_dirt_or_jpeg_block'
    left.append({'name':'auto_%d'%c['id'],'type':typ,'detector':c['kind']+'/'+c['src'],'mean_strength':round(float(np.mean(c['strength'])),2),'points':[[round(float(u),1),round(float(v),1)] for u,v in p[::2]]})
print('leftover automatic candidates:',len(left))
pickle.dump(dict(polylines=polylines,aux=aux,distractors=distractors,auto=left),open('assembled.pkl.tmp','wb')); os.replace('assembled.pkl.tmp','assembled.pkl')
for d in polylines: print('%-28s %-15s b=%s n=%3d c=%s conf=%.2f sig=%.1f'%(d['name'],d['class'],d['blade'],d['n_points'],d['contrast_Lstar'],d['confidence'],d['sigma_px']))
