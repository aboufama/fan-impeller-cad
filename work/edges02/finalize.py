"""Write edges.json, edge_map.png (+ variant), overlay tiles and full overlay."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/edges02')
from trace import *
import pickle, time, datetime
A=pickle.load(open('assembled.pkl','rb'))
polylines,aux,distractors,auto=A['polylines'],A['aux'],A['distractors'],A['auto']
img=load(); mask=load_mask(); H,W=mask.shape
er=cv2.erode(mask,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
hub=json.load(open(SCENE+'/hub.json')); hedges=np.load(SCENE+'/hub_edges.npz')
cont=np.array(json.load(open(SCENE+'/contour_fan.json'))['points'])
# ---------------- edge map ----------------
def splat(Aimg,pts,amp,sigma=0.8):
    pts=np.asarray(pts,float); amp=np.broadcast_to(np.asarray(amp,float),(len(pts),))
    for (u,v),a in zip(pts,amp):
        iu,iv=int(round(u)),int(round(v))
        for y in range(iv-3,iv+4):
            if y<0 or y>=H: continue
            for x in range(iu-3,iu+4):
                if x<0 or x>=W: continue
                val=a*np.exp(-((x-u)**2+(y-v)**2)/(2*sigma*sigma))
                if val>Aimg[y,x]: Aimg[y,x]=val
def amp_of(c): return 255*np.minimum(1.0,(np.abs(c)/25.0)**0.5)
E=np.zeros((H,W),np.float32)
for d in polylines:
    if not d['measured']: continue
    p=resample(np.array(d['points']),0.25)
    splat(E,p,amp_of(d['contrast_Lstar']))
E_nohub=E.copy()
ring_names=['recess_top_edge','recess_floor_edge','boss_base','boss_top_edge','bore','bore_flat']
Ls=Lsm(1.0); gy,gx=np.gradient(Ls)
ring_info={}
for k in ring_names:
    p=hedges[k]
    g=np.hypot(samp(gx,p),samp(gy,p)); nx=samp(gx,p)/np.maximum(g,1e-6); ny=samp(gy,p)/np.maximum(g,1e-6)
    c=samp(Lsm(0.7),p+2.5*np.stack([nx,ny],1))-samp(Lsm(0.7),p-2.5*np.stack([nx,ny],1))
    ring_info[k]={'n_points':int(len(p)),'median_contrast_Lstar':round(float(np.median(np.abs(c))),2)}
    pd=resample(p,0.25) if np.all(np.hypot(*np.diff(p,axis=0).T)<3) else p
    cd=np.interp(np.linspace(0,1,len(pd)),np.linspace(0,1,len(p)),np.abs(c))
    splat(E,pd,amp_of(cd))
# distractor mask
D=np.zeros((H,W),np.uint8)
for d in distractors:
    p=np.array(d['points'],float)
    if d['type']=='marker_ink' and len(p)>=4: cv2.fillPoly(D,[np.round(p).astype(np.int32)],1)
    elif d['type'] in('dirt_or_ink_speck',): cv2.circle(D,(int(round(p[0,0])),int(round(p[0,1]))),3,1,-1)
    elif d['type']=='ink_or_scratch': cv2.line(D,tuple(np.round(p[0]).astype(int)),tuple(np.round(p[-1]).astype(int)),1,3)
for Em,name in ((E,'edge_map.png'),(E_nohub,'edge_map_no_hub_rings.png')):
    Em=Em.copy(); Em[er==0]=0; Em[D>0]=0
    atomic_imwrite(os.path.join(OUT,name),np.clip(np.round(Em),0,255).astype(np.uint8))
Efin=E.copy(); Efin[er==0]=0; Efin[D>0]=0
print('edge map nonzero px:',int((Efin>8).sum()))
# ---------------- overlays ----------------
CC={'hub_over_blade':(0,0,255),'blade_over_hub':(0,140,255),'root_line':(0,200,0),'rim_face':(255,200,0),'other':(0,230,230),'cut_scar':(255,0,255)}
def ellp(e,n=720):
    t=np.linspace(0,2*np.pi,n); th=np.deg2rad(e['theta_deg']); c,s=np.cos(th),np.sin(th); x=e['a']*np.cos(t); y=e['b']*np.sin(t)
    return np.stack([e['cx']+x*c-y*s,e['cy']+x*s+y*c],1)
def overlay(name,u0,v0,u1,v1,z,labels=True,gstep=10):
    c,org=crop_zoom(img,u0,v0,u1,v1,z); grid(c,org,z,gstep,(150,150,150))
    draw_poly(c,cont,org,z,(255,120,60),1,True)
    for e in hub['features']:
        if e.get('cx') is not None and e['name'] not in('wall_silhouette_far','wall_bottom_rim','bore_outer_ring'): draw_poly(c,ellp(e),org,z,(200,160,100),1,True)
    for d in distractors:
        p=np.array(d['points'],float)
        if len(p)==1:
            q=to_zoom(p,org,z)[0]
            if 0<=q[0]<c.shape[1] and 0<=q[1]<c.shape[0]: cv2.circle(c,(int(q[0]),int(q[1])),int(2.5*z),(128,128,128),1,cv2.LINE_AA)
        else: draw_poly(c,p,org,z,(128,128,128),1)
    for d in aux: draw_poly(c,np.array(d['points']),org,z,(160,60,160),1)
    for d in polylines:
        p=np.array(d['points'],float); col=CC[d['class']]
        if p[:,0].max()<u0 or p[:,0].min()>u1 or p[:,1].max()<v0 or p[:,1].min()>v1: continue
        if d['measured']: draw_poly(c,p,org,z,col,1)
        else:
            for q in to_zoom(p[::3],org,z): cv2.circle(c,(int(round(q[0])),int(round(q[1]))),1,col,-1)
        if labels:
            ins=(p[:,0]>=u0)&(p[:,0]<u1)&(p[:,1]>=v0)&(p[:,1]<v1)
            if ins.any():
                q=to_zoom(p[ins][ins.sum()//2],org,z)
                cv2.putText(c,d['name'],(int(q[0])+5,int(q[1])-5),cv2.FONT_HERSHEY_SIMPLEX,0.42,(0,0,0),3,cv2.LINE_AA)
                cv2.putText(c,d['name'],(int(q[0])+5,int(q[1])-5),cv2.FONT_HERSHEY_SIMPLEX,0.42,col,1,cv2.LINE_AA)
    atomic_imwrite(os.path.join(OUT,name),c)
tiles=[]; k=0
for v0 in (110,245,380,515):
    for u0 in (80,280,480):
        tiles.append((k,u0,v0,u0+200,v0+136,5)); k+=1
for (u0,v0,u1,v1) in ((265,225,405,345),(395,225,535,345),(265,335,405,455),(395,335,535,455),(265,425,405,545),(395,425,535,545)):
    tiles.append((k,u0,v0,u1,v1,8)); k+=1
for (k,u0,v0,u1,v1,z) in tiles: overlay('overlay_tile_%d.png'%k,u0,v0,u1,v1,z)
overlay('overlay_full.png',70,100,690,655,3,gstep=50)
pickle.dump(dict(tiles=tiles,ring_info=ring_info),open('tiles.pkl','wb'))
print('tiles',len(tiles))

# ---------------- edges.json ----------------
from pose import load_pose
Pz=load_pose()
def mt(fn):
    p=os.path.join(SCENE,fn)
    return datetime.datetime.fromtimestamp(os.path.getmtime(p),datetime.UTC).strftime('%Y-%m-%dT%H:%M:%SZ') if os.path.exists(p) else None
by={d['name']:d for d in polylines}
def ep(n,i): return by[n]['end_points'][i]
per_blade={
 '0':{'position':'11:30, far side, intact','root_line':'NOT measurable (hidden behind the hub)','hub_over_blade':'measured only for u 374-399 where the dark low-edge zone of the blade is behind the hub (hub_over_blade_0_measured); for u 301-373 hub limb and blade have the same brightness: arc of the hub.json far ellipse supplied as hub_over_blade_0_inferred (measured=false); a soft shading step 2-3.75 px inside it is a distractor','blade_over_hub':'none (blade is behind the hub)','rim_face':'bright band along the left (counter-clockwise, high) edge, rim_face_0'},
 '1':{'position':'1:30, far side, root sawn at least at its clockwise corner','root_line':'NOT measurable (hidden); instead of a moulded junction a thin dark crevice line follows the hub silhouette and opens into the kerf wedge','hub_over_blade':'measured: hub_over_blade_1 (centre of the crevice line, on the hub.json far ellipse within +-0.5 px)','blade_over_hub':'none','rim_face':'bright band along the upper (counter-clockwise, high) edge near the hub, rim_face_1','cut':'kerf wedge traced on both sides (kerf_wedge_hub_side, kerf_wedge_blade_side); apex near (517.5,317), 8-11 px wide at the open end v~350'},
 '2':{'position':'3:30, removed','cut_scar':'no stub and no scar outline can be separated from the wall; only candidate = b2_band_inner (sharp inner boundary of the uniform grey band along the right limb, v 364-413), which is either the edge of the flush sawn surface or the wall shading terminator'},
 '3':{'position':'5:30, removed','cut_scar':'root stub (sliver) fully traced: sliver_upper (root line on the wall, from the squared high end at mid wall height to the rim crossing), sliver_lower (edge between moulded top face and sawn face), sliver_end (squared high end), hanging tip in auxiliary; outer outline of the rough sawn lip = fan outer contour','patch':'pad_3_side (thin dark line counter-clockwise of the stub end)'},
 '4':{'position':'7:30, near side, intact','root_line':'measured: root_line_4, visible from the left hub silhouette (low end hidden beyond it) to the high end; no fillet resolved (<1.5 px)','blade_over_hub':'measured: blade_over_hub_4 (high edge in front of the lower wall, 12 px long)','hub_over_blade':'none (blade is in front)','rim_face':'bright band along the lower-right (counter-clockwise, high) edge, rim_face_4, 5.6-8 px wide','patch':'pad_4_top + pad_4_side outline a trapezoidal patch on the wall under the high edge'},
 '5':{'position':'9:30, far-left side, intact','root_line':'NOT measurable (hidden behind the left limb / far side)','hub_over_blade':'measured in two parts: hub_over_blade_5_lower (v 358-413, hub limb darker than blade) and hub_over_blade_5_upper (v 343-356, hub brighter)','blade_over_hub':'none','rim_face':'bright band along the lower (counter-clockwise, high) edge, rim_face_5'}}
notes=[
 'METHOD: candidates = Canny-type sub-pixel edges (L*, sigma 1.0 and 2.0 px; local-contrast-normalised L*, sigma 1.2) and Steger-type bright/dark lines (sigma 1.2) inside mask_fan eroded by 2 px (395 chains, cands.pkl, shown numbered in c_tile_*.png / c_hub*.png). Classification by inspection of 6-24x crops. Accepted features were re-traced from hand-placed seeds: 1 px resampling, Viterbi snap to the gradient maximum (or line centre) along the normals within +-1.3..3 px, parabolic sub-sample refinement (trace.py, features2.py); every trace was checked on 12-24x overlays (k_*.png) and on overlay_tile_0..17.png.',
 'CONVENTIONS: points are full-resolution (u,v), pixel-centre origin, ~1 px spacing, ordered along a direction of travel; "right/left of travel" is as seen on screen (v down): the right-hand normal of a segment (du,dv) is (-dv,du). contrast_Lstar = L*(2.5 px to the right of travel) - L*(2.5 px to the left) for edges; for kind dark_line/bright_line it is L*(centre) - mean of both sides. sigma_px = estimated 1-sigma localisation error across the edge (blur ~0.5-0.6 px in this photo; traces are smooth to 0.2-0.5 px rms).',
 'HUB SILHOUETTE BEHIND BLADES: the hub.json wall_silhouette_far ellipse sits exactly on the hub/bench edge in the bench arcs (offset 0.00 +-0.1 px, far_offsets.txt). Behind white blades the occluding edge is weak or invisible: behind blade 0 (u 301-373) nothing marks it; the visible soft step lies 2-3.75 px INSIDE the ellipse and is shading of the rounded shoulder near the limb (distractor limb_shading_0, same at blade 5). Where the blade is brighter than the hub limb (blade 5, v 358-413) or a dark crevice exists (blade 1) the edge is on the ellipse within +-0.5 px. Do not fit a model silhouette to the inner shading step.',
 'HOW THE BLADES MEET THE HUB (surprises): (1) the high (counter-clockwise) end of a blade root is at about MID wall height, not at the top: blade 4 high end at %s px, blade-3 stub squared-end top corner at %s px; with the nominal pose of scene02/scale.json (f = 1.0 H, wall radius %.1f mm, wall height %.1f mm) these map to azimuth/height (-105.9 deg, z -13.3 mm) and (-43.9 deg, z -11.7 mm): 62 deg apart (60 expected), i.e. 12.5 +-1.5 mm below the top face and ~14 mm above the open rim. (2) From there the root line descends clockwise (seen from +Z) at roughly 30 deg to the rim plane and both traces agree after a 60 deg rotation within ~1.5 mm / 3 deg: blade 4 reaches rim level ~31 deg from its high end (close to the left limb, where it leaves view), the blade-3 stub crosses the rim ~37 deg from its high end (wall_coords_nominal_pose_az_deg_z_mm on root_line_4 and sliver_upper; interpretation aid only, +-2 mm, unreliable near the limbs). (3) The attached part of the root is therefore only ~25-30 mm long, shorter than the ~38 mm root chord of the loose blade (scene02 loose_blade.json): the stub of blade 3 indeed continues 23 px (>= 7 mm) straight past the rim as a FREE strip (hanging tip). Strong hint that the low (clockwise) part of each blade root overhangs BELOW the open rim of the hub by roughly 8-13 mm of chord (4-6 mm axially) and is not attached there; check against the video side views. (4) No root fillet or pad is resolved at blade 4: the wall-to-blade transition is 2 px wide (= image blur), so any fillet is narrower than ~0.5 mm in this view.'%(ep('root_line_4',1),ep('sliver_upper',0),Pz['r_wall'],-Pz['z_rim']),
 'PATCH ON THE WALL UNDER EACH HIGH BLADE EDGE (class other): right of the blade-4 root a trapezoid is outlined on the near wall by a 1 px bright line at the height of the root end (pad_4_top, 11 px long) and a faint dotted dark line slanting down to the rim (pad_4_side); the wall inside is ~3 L* darker (partly blade shadow). At blade 3 the corresponding line is the thin dark line pad_3_side just counter-clockwise of the stub end (matches pad_4_side after 60 deg rotation within ~2 deg / 2 mm in the nominal pose); its top edge is not visible. Read as mould shut-off witness lines (the wall below a blade edge is formed by the other mould half). Alternative for both lines: saw marks at the low root ends of the removed neighbours (blade 3 ended at pad_4_side, blade 2 at pad_3_side) - both removed blades end exactly there, so this photo cannot decide; an intact-fan photo (01) can.',
 'BLADE 1 / KERF WEDGE: the dark wedge between hub and blade 1 (apex ~(517.5,317), widening to 8-11 px at v 350) is bounded on the left by the hub outline (kerf_wedge_hub_side, bright side = hub) and on the right by the straight sawn edge of blade 1 (kerf_wedge_blade_side, bright side = blade); its interior is grey shaded plastic/wall in the upper part and bench at the bottom (scene02 verifier: a real gap). The dark crevice line continues from the wedge apex along the whole visible hub/blade-1 boundary up to the blade-1 high-edge junction at (468.2,260.5) with dark specks beside it: blade 1 may be sawn along its whole root.',
 'BLADE 2: no protruding stub. The uniform grey band along the right-hand outline (v 364-445) is at least partly the shaded side wall; its sharp inner boundary for v 364-413 is delivered as b2_band_inner (cut_scar candidate, confidence 0.45), its gradual continuation round the near side is the shoulder shading terminator (distractor).',
 'RIM FACES: only the counter-clockwise (high) edges of blades 0, 1, 4, 5 show the blade thickness as a bright band (the edge face is turned up toward camera and light); the clockwise (low) edges show soft dark shading bands instead (surface curling down; distractors low_edge_shading_blade*). Band width (outer contour to inner boundary) 3.5-8 px: blade 0 mean 5.1, blade 1 mean 4.9, blade 4 mean 6.5, blade 5 mean 5.9 px; the brightest line of the band lies 2.5-4.5 px inside the outline. At ~3.2-3.5 px/mm this is 1.0-2.3 mm in projection (edge face plus edge rounding), an upper bound for the blade edge thickness seen obliquely.',
 'blade_over_blade: none exists in this view (all four blades are separated by bench in the image).',
 'HANDWRITING ("11 mm" / "1.1 mm"): measurements of this photo that would fit: (a) 11 mm = length of the unattached, overhanging part of the blade root (loose-blade root chord ~38 mm minus attached length 25-30 mm = 8-13 mm), or less well the axial position of the high root end (12.5 +-1.5 mm below the top face); (b) 1.1 mm = blade thickness: the rim-face bands are 3.5-8 px wide in projection (1.0-2.3 mm including edge rounding). None is conclusive.',
 'EDGE MAP: edge_map.png is synthetic, not a raw gradient image: every measured geometric polyline (inferred ones excluded) and the hub ring edge points of scene02/hub_edges.npz (recess_top_edge, recess_floor_edge, boss_base, boss_top_edge, bore, bore_flat) are rendered as a Gaussian ridge (sigma 0.8 px) of amplitude 255*min(1,sqrt(|contrast L*|/25)); zero outside mask_fan eroded by 2 px, on the handwriting box and on 3 px discs at dirt specks. edge_map_no_hub_rings.png omits the hub rings. Features lying on the outer contour (sliver lip outline, hanging tip, wedge bottom) are outside the eroded mask and therefore absent.',
 'SCENE DATA / RE-RUN: scene02 was changed by the adversarial verifier at 19:50 UTC while this task ran (mask_fan.png re-rasterised: 114 boundary pixels removed; hub.json: wall_bottom_rim ellipse replaced, notes added; scale.json: wall radius 39.36 -> 40.11 mm, wall height 26.64 mm; contour_fan.json, blades.json, hub_edges.npz and the far ellipse unchanged). All scripts load scene02 fresh; detection, tracing, assembly, edge map and overlays were re-run on the updated files. Pixel polylines did not change (their seeds depend only on unchanged data); only the eroded mask and the nominal-pose wall coordinates did.']
out={'photo':'02','source':PHOTO,'image_size':[W,H],'units':'full-resolution pixels (u,v), origin at the centre of the top-left pixel; L* = CIELAB lightness 0-100',
     'classes':{'hub_over_blade':'hub outline seen against a blade behind it','blade_over_hub':'blade edge seen in front of the hub wall','root_line':'junction of a blade face with the hub wall','blade_over_blade':'(none found)','rim_face':'inner boundary of the band where the blade edge face is visible','other':'moulded marks on the wall not in hub.json','cut_scar':'saw cuts / stubs of removed blades 2 and 3 and the kerf at blade 1'},
     'polylines':polylines,'auxiliary':aux,'distractors':distractors,'distractors_auto':auto,
     'distractors_auto_note':'Remaining automatic candidate chains (>=10 points) that are farther than 2 px from every accepted polyline and 2.5 px from the hub.json rings: shading gradients, highlight ridges, dirt, JPEG 8x8 block edges, ink. Coarse type by location only; points at 2 px spacing. Not geometric - never fit to them.',
     'per_blade':per_blade,'hub_rings_in_edge_map':pickle.load(open('tiles.pkl','rb'))['ring_info'] if False else ring_info,
     'files':{'edge_map':'edge_map.png','edge_map_no_hub_rings':'edge_map_no_hub_rings.png','overlay_full':'overlay_full.png','overlay_tiles':['overlay_tile_%d.png'%t[0] for t in tiles],
              'overlay_tile_windows_u0_v0_u1_v1_zoom':{'overlay_tile_%d.png'%t[0]:list(t[1:]) for t in tiles},'scripts':['lib.py','detect.py','tiles_cand.py','straighten.py','straighten2.py','specks.py','pose.py','trace.py','features2.py','assemble.py','finalize.py','show.py','chk.py']},
     'overlay_legend':{'red':'hub_over_blade (dotted = inferred)','orange':'blade_over_hub','green':'root_line','light blue':'rim_face','yellow':'other (patch outline)','magenta':'cut_scar','purple':'auxiliary','grey':'distractors (circles = specks)','blue outline':'contour_fan.json','thin steel-blue ellipses':'hub.json rings (reference only)'},
     'nominal_pose_used_for_wall_coords':{'source':'scene02/scale.json per_focal_length 1.0','f_px':Pz['f'],'wall_radius_mm':Pz['r_wall'],'rim_z_mm':Pz['z_rim'],'note':'ray / cylinder intersection; azimuth counter-clockwise seen from +Z, fan X projecting toward image +u; unreliable within ~15 deg of the limbs and for points standing off the wall'},
     'scene02_inputs_mtime_utc':{fn:mt(fn) for fn in ('mask_fan.png','contour_fan.json','hub.json','blades.json','scale.json','hub_edges.npz','verify_report.json')},
     'notes':notes}
atomic_write_json(os.path.join(OUT,'edges.json'),out)
print('edges.json written:',len(polylines),'polylines,',len(aux),'aux,',len(distractors),'distractors,',len(auto),'auto')
