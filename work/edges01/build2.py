# Part 2: distractors, edge map, overlays, edges.json  (reads poly.pkl written by build.py)
import sys, time; sys.path.insert(0,'/home/user/fan-cad/work/edges01')
from common import *
from trace import *
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
import pickle
img = load_img(); L = load_L(img); m = load_mask(); H,W = m.shape
er = cv2.erode((m>0).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))>0
C = np.array(json.load(open(SC+'/contour_fan.json')),float)
hub = json.load(open(SC+'/hub.json')); blades = json.load(open(SC+'/blades.json'))
hubpts = np.load(SC+'/hub_edges.npz')
POLY = pickle.load(open(OUT+'/poly.pkl','rb'))
cands = pickle.load(open(OUT+'/cands_kept.pkl','rb'))
Ls = ndi.gaussian_filter(L, 0.7)
hc = np.array(blades['hub_centre_used'])
GEO = ('hub_over_blade','blade_over_hub','root_line','blade_over_blade','rim_face','other')
geo_pts = np.vstack([P['_pts'] for P in POLY if P['class'] in GEO]); mk_pts = np.vstack([P['_pts'] for P in POLY if P['class']=='marker_line'])
tA = cKDTree(geo_pts); tM = cKDTree(mk_pts); tC = cKDTree(C)
def ell_full(E, n=720):
    t = np.linspace(0,2*np.pi,n,endpoint=False); th = np.deg2rad(E['theta_deg']); c,s = np.cos(th),np.sin(th)
    x = E['a']*np.cos(t); y = E['b']*np.sin(t); return np.stack([E['cx']+c*x-s*y, E['cy']+s*x+c*y],1)
FE = {f['name']:f for f in hub['features']}
hub_all = np.vstack([ell_full(FE[k]) for k in ('recess_top_edge','recess_floor_edge','boss_base','boss_top_edge','bore','shoulder_inner')] + [hubpts[k] for k in hubpts.files])
tH = cKDTree(hub_all)
EW = FE['wall_silhouette_far']
def in_hub(p):
    th = np.deg2rad(EW['theta_deg']); c,s = np.cos(th),np.sin(th); dx=p[:,0]-EW['cx']; dy=p[:,1]-EW['cy']
    x = c*dx+s*dy; y=-s*dx+c*dy; return (x/(EW['a']-3))**2+(y/(EW['b']-3))**2 < 1
tips = np.array([[b['tip']['u'],b['tip']['v']] for b in blades['blades']])
tipang = np.arctan2(tips[:,1]-hc[1], tips[:,0]-hc[0])
def blade_of(p):
    a = np.arctan2(p[1]-hc[1], p[0]-hc[0]); d = np.abs(np.angle(np.exp(1j*(a-tipang)))); return int(np.argmin(d))
mnL = ndi.minimum_filter(Ls, size=7)
BOX = [  # (kind, description, [u0,v0,u1,v1])
 ('handwriting','handwriting + scribbled-out mark on the near shoulder/top face', [460,662,553,701]),
 ('ink_scribble','stray marker scribble and dots on blade 2', [710,655,745,722]),
 ('ink_smear','marker smears along the right rim of blade 3 (between the line ends)', [520,742,558,832]),
 ('specular_highlight','broad specular highlight patch on blade 2 (reaches the rim near (780,700))', [690,672,795,716]),
 ('specular_highlight','specular highlights / bright shading on blade 4', [130,655,348,726]),
 ('cast_shadow','soft shadow of the hub on blade 1 beside the right limb, and shading of blade 1 above its low edge', [596,540,690,623]),
 ('cast_shadow','soft dark band on blade 2 beside its root line (shadow / corner shading)', [577,628,640,722]),
 ('dirt_or_shadow','dark speckled patch on blade 5 at its root', [318,535,352,590]),
]
DIS=[]
for kind,desc,bb in BOX: DIS.append(dict(kind=kind, description=desc, bbox_uv=bb, polyline=None, bbox_note='region containing the named non-geometric structure; accepted polylines may pass through it (only the handwriting and ink_scribble boxes are zeroed in edge_map.png)'))
DIS.append(dict(kind='specular_highlight', description='thin bright specular ridge along the near-side rounded shoulder of the hub (hub.json: shoulder_highlight_near); the lower boundary of the bright shoulder band against the darker wall is soft shading, not an edge',
                polyline=[[round(float(x),1),round(float(y),1)] for x,y in hubpts['shoulder_highlight_near']], bbox_uv=None))
for b in blades['blades']:
    hl = b.get('highlight_line')
    if hl: DIS.append(dict(kind='specular_highlight', description='bright highlight ridge on blade %d (blades.json highlight_line)'%b['index'], polyline=hl['polyline'], bbox_uv=None, blade=b['index']))
dots = [(hub['marks']['small_black_dot_on_wall'],'small black dot on the near wall'), ([497.5,740.0],'black ink dot on blade 3 just below its root line'), ([766.5,676.3],'black dot on blade 2 near its rim'), ([700.5,829.5],'black double dot on blade 2 near its tip')]
for p,d in dots: DIS.append(dict(kind='ink_dot', description=d, point_uv=[float(p[0]),float(p[1])], polyline=None, bbox_uv=None))
EX = pickle.load(open(OUT+'/extra.pkl','rb')); DIS += EX['EXTRA_DIS']
n_auto=0; n_dup=0; n_hub=0; known_hub=[]
for c in cands:
    p = c['pts']
    fA = (tA.query(p)[0]<=2.0).mean(); fM = (tM.query(p)[0]<=3.5).mean(); fH=(tH.query(p)[0]<=2.0).mean(); fC=(tC.query(p)[0]<=3.6).mean()
    if fA>0.5: n_dup+=1; continue
    mid = p[len(p)//2]
    kind=None; desc=''
    for k,d,bb in BOX:
        inb = ((p[:,0]>=bb[0])&(p[:,0]<=bb[2])&(p[:,1]>=bb[1])&(p[:,1]<=bb[3])).mean()
        if inb>0.5: kind=k; desc=d; break
    if kind is None:
        ink = (samp(mnL,p,order=0)<60).mean()
        if fM>0.5 or ink>0.4: kind='marker_ink'; desc='flank or smear of a marker line / ink on blade 3'
        elif fH>0.5 or (in_hub(p).mean()>0.5 and np.median(tH.query(p)[0])<=4.0): n_hub+=1; known_hub.append(c['cid']); continue      # on or next to a hub ring already in hub.json: geometric / soft hub feature, not re-measured here and NOT listed as distractor
        elif fC>0.6: kind='outline_halo'; desc='bright/dark line within 3.5 px of the silhouette (sharpening halo or rim highlight not accepted as a rim-face boundary)'
        elif in_hub(p).mean()>0.5:
            kind='hub_shading_or_mark'; desc='soft shading / surface mark on the hub top or wall'
        else: kind='blade_shading_or_highlight'; desc='soft shading gradient, highlight or shadow edge on blade %d'%blade_of(mid)
    n_auto+=1
    DIS.append(dict(kind=kind, description=desc, source='automatic candidate (%s, scale %.1f)'%(c['kind'],c['scale']), polyline=[[round(float(x),1),round(float(y),1)] for x,y in p], bbox_uv=None))
print('distractors:', len(DIS), 'auto', n_auto, 'duplicates of accepted', n_dup, 'hub.json features', n_hub)

# ---------------- edge map
def splat(E, pts, w, sig=0.8):
    # dense resample to 0.25 px
    d = np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
    if d[-1]>0:
        t = np.arange(0,d[-1]+1e-9,0.25); pts = np.stack([np.interp(t,d,pts[:,0]),np.interp(t,d,pts[:,1])],1)
    u0=int(max(0,np.floor(pts[:,0].min())-4)); u1=int(min(W-1,np.ceil(pts[:,0].max())+4)); v0=int(max(0,np.floor(pts[:,1].min())-4)); v1=int(min(H-1,np.ceil(pts[:,1].max())+4))
    uu,vv = np.meshgrid(np.arange(u0,u1+1),np.arange(v0,v1+1))
    dist = cKDTree(pts).query(np.stack([uu.ravel(),vv.ravel()],1), distance_upper_bound=4.0)[0].reshape(uu.shape)
    val = np.where(np.isfinite(dist), w*np.exp(-dist**2/(2*sig**2)), 0)
    E[v0:v1+1,u0:u1+1] = np.maximum(E[v0:v1+1,u0:u1+1], val)
def splat_pts(E, pts, w, sig=0.8):
    # unordered measured points (hub rings): order by angle about their centroid
    c = pts.mean(0); o = np.argsort(np.arctan2(pts[:,1]-c[1],pts[:,0]-c[0])); q = pts[o]
    # split where consecutive points are > 3 px apart
    gaps = np.where(np.linalg.norm(np.diff(q,axis=0),axis=1)>3.0)[0]
    s=0
    for g in list(gaps)+[len(q)-1]:
        if g+1-s>=2: splat(E, q[s:g+1], w, sig)
        s=g+1
E1 = np.zeros((H,W),np.float32)
for P in POLY:
    if P['class'] in GEO: splat(E1, P['_pts'], P['confidence'])
E2 = E1.copy()
HUBMAP = dict(recess_top_edge=FE['recess_top_edge']['confidence'], recess_floor_edge=FE['recess_floor_edge']['confidence'], boss_top_edge=FE['boss_top_edge']['confidence'], boss_base=FE['boss_base']['confidence'], bore=FE['bore']['confidence'], bore_flat=FE['bore']['confidence'])
for k,w in HUBMAP.items(): splat_pts(E2, hubpts[k], w)
excl = np.zeros((H,W),bool)
for kind,desc,bb in BOX:
    if kind in ('handwriting','ink_scribble'): excl[bb[1]:bb[3]+1, bb[0]:bb[2]+1]=True
for E,name in ((E2,'edge_map.png'),(E1,'edge_map_nohub.png')):
    E = np.where(er & ~excl, E, 0)
    tmp = OUT+'/tmp_'+name; cv2.imwrite(tmp, np.round(255*np.clip(E,0,1)).astype(np.uint8)); os.replace(tmp, OUT+'/'+name)

# ---------------- overlays
COL = dict(hub_over_blade=(60,60,255), blade_over_hub=(0,140,255), root_line=(0,235,255), blade_over_blade=(255,0,255), rim_face=(0,230,0), other=(255,220,0), marker_line=(255,90,60))
def overlay(u0,v0,w,h,s,path,labels=True,lo=110,hi=250):
    base = (255*np.clip((img[v0:v0+h,u0:u0+w].astype(np.float32)-lo)/(hi-lo),0,1)).astype(np.uint8)
    can = cv2.resize(base,(w*s,h*s),interpolation=cv2.INTER_LANCZOS4)
    draw_poly(can, C, u0,v0,s,(235,235,235),1,True)
    for D in DIS:
        if D.get('polyline'):
            p = np.array(D['polyline'],float)
            if ((p[:,0]>u0-2)&(p[:,0]<u0+w+2)&(p[:,1]>v0-2)&(p[:,1]<v0+h+2)).any(): draw_poly(can,p,u0,v0,s,(150,110,110),1)
        if D.get('bbox_uv'):
            bb=D['bbox_uv']; q = to_crop(np.array([[bb[0],bb[1]],[bb[2],bb[1]],[bb[2],bb[3]],[bb[0],bb[3]]],float),u0,v0,s).astype(np.int32)
            cv2.polylines(can,[q.reshape(-1,1,2)],True,(150,110,110),1,cv2.LINE_AA)
    for P in POLY:
        p = P['_pts']
        if not ((p[:,0]>u0-2)&(p[:,0]<u0+w+2)&(p[:,1]>v0-2)&(p[:,1]<v0+h+2)).any(): continue
        q = to_crop(p,u0,v0,s)
        if s>=4:
            for (x,y) in q: cv2.circle(can,(int(round(x)),int(round(y))),1,COL[P['class']],-1,cv2.LINE_AA)
        else: draw_poly(can,p,u0,v0,s,COL[P['class']],1)
        if labels:
            ins = (p[:,0]>u0+2)&(p[:,0]<u0+w-30)&(p[:,1]>v0+4)&(p[:,1]<v0+h-2)
            if ins.any():
                qq = q[ins][ins.sum()//2]; txt = P['name'].replace('rim_face_inner','rim').replace('hub_over_blade','hub>bl').replace('marker_line','mk').replace('root_line','root')
                cv2.putText(can,txt,(int(qq[0])+5,int(qq[1])-5),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,0),3,cv2.LINE_AA)
                cv2.putText(can,txt,(int(qq[0])+5,int(qq[1])-5),cv2.FONT_HERSHEY_SIMPLEX,0.4,COL[P['class']],1,cv2.LINE_AA)
    tk = 10 if s>=4 else 50
    for uu in range((u0//tk+1)*tk, u0+w, tk):
        x=int((uu-u0+0.5)*s-0.5); big=uu%50==0; cv2.line(can,(x,0),(x,10 if big else 4),(0,0,255),1)
        if big: cv2.putText(can,str(uu),(x+2,20),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,0,255),1,cv2.LINE_AA)
    for vv in range((v0//tk+1)*tk, v0+h, tk):
        y=int((vv-v0+0.5)*s-0.5); big=vv%50==0; cv2.line(can,(0,y),(10 if big else 4,y),(0,0,255),1)
        if big: cv2.putText(can,str(vv),(12,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.38,(0,0,255),1,cv2.LINE_AA)
    cv2.imwrite(path, can)
TILES=[]; k=0
for v0 in (310,475,640,805):
    for u0 in (125,300,475,650):
        if (m[v0:v0+180,u0:u0+190]>0).mean()>=0.02:
            overlay(u0,v0,190,180,5,OUT+'/overlay_tile_%d.png'%k); TILES.append(dict(k=k,file='overlay_tile_%d.png'%k,u0=u0,v0=v0,w=190,h=180,scale=5)); k+=1
overlay(110,290,720,680,2,OUT+'/overlay_full.png',labels=False)
pickle.dump(dict(DIS=DIS,TILES=TILES,known_hub=known_hub,n_auto=n_auto), open(OUT+'/part2.pkl','wb'))
print('tiles', len(TILES))

# ---------------- edges.json
EXi = pickle.load(open(OUT+'/extra.pkl','rb'))
def mt(p): 
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(os.path.getmtime(p)))
inputs = {k: dict(path=SC+'/'+k, mtime=mt(SC+'/'+k), size=os.path.getsize(SC+'/'+k)) for k in ('mask_fan.png','contour_fan.json','hub.json','hub_edges.npz','blades.json')}
inputs['verify_report_present'] = os.path.exists(SC+'/verify_report.json')
polys_out=[]
for P in POLY:
    Q = {k:v for k,v in P.items() if not k.startswith('_')}
    polys_out.append(Q)
J = {b['index']:b['junctions'] for b in blades['blades']}
def names(cls, b): return [P['name'] for P in POLY if P['class']==cls and (P['blade']==b or (isinstance(P['blade'],list) and b in P['blade']))]
per_blade = {}
desc = {
 0: dict(position='far side (top of image)', root_line='NOT measurable: hidden behind the hub top', hub_over_blade='measured (hub_over_blade_0, crisp, 127 px)', blade_over_hub='none', rim_face='ccw (left) rim: thin bright arris line ~7.3 px inside the silhouette for 125 px'),
 1: dict(position='far side (right)', root_line='NOT measurable: hidden behind the hub', hub_over_blade='measured in two parts: hub_over_blade_1_upper (15 px below the bench gap 0/1) and hub_over_blade_1_lower (68 px, sharp step lit hub / shadowed blade down to the high edge of blade 2); the 40 px between them (hub_over_blade_1_mid_interpolated) are interpolated with the outline ellipse because a dark line of changing nature runs along the outline there', blade_over_hub='none', rim_face='none visible on the ccw rim (seen edge-on); bright 2-3 px highlight along the tip rim listed as distractor', blade_over_blade='its low (cw) edge region is overlapped by the high edge of blade 2 for ~21 px beside the hub'),
 2: dict(position='near side (lower right)', root_line='measured (root_line_2, 99 px, thin dark crease + parallel bright streak); from the high-edge corner at the right limb (613.5,626) to the low-edge junction at the bottom rim', hub_over_blade='none (blade is in front)', blade_over_hub='none: its high edge meets the wall right at the right limb (613.5..614.8, 624..626); nothing of blade 2 is seen in front of the hub', rim_face='ccw (upper) rim: clear band, 5.5 px at the root widening to ~8 px, traced for ~190 px'),
 3: dict(position='near side (bottom, marked blade)', root_line='measured (root_line_3, 92 px, wall/blade tone boundary; left 25 px in a dirt/shadow crevice)', hub_over_blade='none', blade_over_hub='measured (blade3_high_edge_over_wall, 14.4 px): the high (right) edge climbs from the bottom-rim junction (536.6,734.6) to the root corner (532.5,720.5)', rim_face='ccw (right) rim and tip: band 7 px (mid-span) narrowing to ~4 px at the tip; several stretches lost to marker ink'),
 4: dict(position='near side (left)', root_line='measured with lower confidence (root_line_4, 57 px, thin bright streak; diffuse dark crease 1.5-3 px on the blade side); from the left limb junction (356.3,651.8) to the high-edge corner (396.3,703.8)', hub_over_blade='none', blade_over_hub='none measurable: the high (lower) edge meets the wall foot at (392..397, 704..708) without crossing in front of the wall', rim_face='ccw (lower) rim: clear band 6-7 px wide for 123 px from the root, weak continuation further out'),
 5: dict(position='far side (upper left)', root_line='NOT measurable: hidden behind the hub', hub_over_blade='measured (hub_over_blade_5, 85 px) along the TRUE occluding outline (weak contrast, guided by the outline ellipse, +-0.8 px)', blade_over_hub='none', rim_face='ccw (lower-left) rim: band 6-7 px, traced for ~175 px'),
}
for b in range(6):
    d = dict(desc[b]); d['polylines'] = [P['name'] for P in POLY if (P['blade']==b or (isinstance(P['blade'],list) and b in P['blade'])) and P['class']!='marker_line']
    per_blade[str(b)] = d
out = dict(
 photo='01', image_path=PHOTO, image_size=dict(width=W,height=H),
 generated=time.strftime('%Y-%m-%d %H:%M:%S'),
 inputs=inputs,
 conventions=dict(pixels='(u,v) = (column,row), origin at the centre of the top-left pixel, full-resolution photo pixels',
                  blade_index='scene01/blades.json indexing 0..5 clockwise on screen from the blade whose tip is nearest the image top; blade 3 is the marked blade',
                  normal='+n = polyline tangent (direction of the point list) rotated from +u toward +v, i.e. clockwise on screen',
                  nearer_side="'+n'/'-n' = side of the polyline on which the nearer (occluding) surface lies; null where both sides belong to connected surfaces (root lines, patch outlines, marker lines)",
                  contrast='CIE L* (0..100) differences', sigma_px='1-sigma lateral uncertainty of the polyline as a representation of the named physical edge (includes identification uncertainty, not only localisation noise)',
                  point_spacing_px=1.0),
 classes=['hub_over_blade','blade_over_hub','root_line','blade_over_blade','rim_face','other','marker_line'],
 scripts='common.py trace.py ellfit.py (helpers); detect.py -> cand_tiles.py (automatic candidates, cand/ tiles); build.py (guided sub-pixel traces of the accepted features -> poly.pkl) -> build2.py (distractors, edge_map, overlays, edges.json); verify_zoom.py, zoom*.py, strip.py, unroll*.py, rimprof.py, rimtest.py (inspection crops in verify/ and raw/)',
 verification_status='scene01/verify_report.json present at build time; mask_fan.png, contour_fan.json and blades.json were left unchanged by the verifier; hub.json and hub_edges.npz were replaced by the verifier (2026-12-02 19:49) and this file was built from the replaced versions',
 polylines=polys_out,
 distractors=DIS,
 per_blade=per_blade,
 root_corners=dict(note='points where the edge of a near-side blade top surface meets the hub wall',
     blade2=dict(high_edge_top_surface_corner=[613.5,626.0], rim_outer_line_at_wall=[614.8,623.8], low_edge_junction=[J[2]['cw_side']['u'],J[2]['cw_side']['v']], uncertainty_px=2.0),
     blade3=dict(high_edge_top_surface_corner=[532.5,720.5], silhouette_junction_at_bottom_rim=[J[3]['ccw_side']['u'],J[3]['ccw_side']['v']], low_edge_junction=[J[3]['cw_side']['u'],J[3]['cw_side']['v']], uncertainty_px=1.5),
     blade4=dict(high_edge_top_surface_corner=[396.3,703.8], rim_outer_corner_silhouette_junction=[J[4]['ccw_side']['u'],J[4]['ccw_side']['v']], low_edge_junction=[J[4]['cw_side']['u'],J[4]['cw_side']['v']], uncertainty_px=2.5)),
 patches=dict(description='tan-toned, thinly dark-outlined patch of the WALL at the wall foot, immediately beyond the high-edge root of each near-side blade (blade 3: quadrilateral ~13 x 16 px; blade 4: triangular/curved, ~28 px along the bottom rim). Its lower boundary is the wall bottom rim (fan silhouette). Interpretation: mould shut-off / insert witness beside the high edge of every blade (different surface finish, slight step); the one of blade 2 would lie behind the right limb. Not a blade surface.',
     blade3_corners=dict(at_blade_root_corner=[532.8,720.5], upper_right=[545.5,711.6], lower_right_on_bottom_rim=[550.0,727.5], lower_left_on_bottom_rim=[J[3]['ccw_side']['u'],J[3]['ccw_side']['v']], uncertainty_px=1.0),
     blade4_ends=dict(at_blade_root_corner=[397.3,703.9], on_bottom_rim=[417.8,728.8], uncertainty_px=1.5)),
 hub_outline_ellipse=dict(note='ellipse fitted here to points that are certainly on the occluding outline of the hub: hub-against-BENCH silhouette points of the fan contour (gaps 4/5 [v<625], 5/0, 0/1), the far outline against blade 0, and the sharp step edge on the right flank (v 553..613). Used as guide for the hub_over_blade polylines. On the LEFT flank it lies up to 5 px OUTSIDE hub.json wall_silhouette_far (which there follows the shading terminator of the shoulder); at the top and on the right flank the two agree within ~1 px. The outline is an envelope (shoulder torus + wall), not one circle.',
     cx=round(EXi['ES']['cx'],2), cy=round(EXi['ES']['cy'],2), a=round(EXi['ES']['a'],2), b=round(EXi['ES']['b'],2), theta_deg=round(EXi['ES']['theta_deg'],2), rms_px=round(EXi['ES_rms'],3), rms_px_by_group=EXi['ES_res'], n_points=EXi['n_sil'], valid_arc='left limb (v~625) over the top to the right limb (v~613)'),
 edge_map=dict(file='edge_map.png', variant_without_hub_rings='edge_map_nohub.png',
     definition='uint8, same size as the photo. value = 255 * confidence * exp(-d^2 / (2*0.8^2)), d = distance (px) to the nearest accepted GEOMETRIC polyline (classes hub_over_blade, blade_over_hub, root_line, blade_over_blade, rim_face, other); maximum over polylines. Zero outside the fan mask eroded by 2 px (5x5 ellipse) and inside the handwriting / ink-scribble boxes. Marker lines and all distractors are NOT in the map.',
     hub_rings_included_in_edge_map_png={k:v for k,v in HUBMAP.items()},
     hub_rings_note='edge_map.png additionally contains the hub ring edges exactly as measured in scene01/hub_edges.npz (not re-measured here), weighted with their hub.json confidence; edge_map_nohub.png contains only the polylines of this file'),
 overlays=dict(tiles=TILES, full='overlay_full.png', legend='dots: red hub_over_blade, orange blade_over_hub, yellow root_line, magenta blade_over_blade, green rim_face (inner boundary), cyan other (patch outlines), blue marker_line; thin grey-blue lines/boxes: distractors; white line: fan silhouette contour'),
 notes=[
  'Method: automatic sub-pixel candidates (Canny on L at sigma 1 and 2, Canny on locally contrast-normalised L, Steger-type dark/bright lines at sigma 1.2 and 2.2) inside the mask eroded by 2 px -> 407 de-duplicated chains, inspected on 15 tiles at 5x; accepted features were then re-traced from guide polylines by dynamic-programming snapping to the gradient maximum (edges) or to the 2nd-derivative extremum (thin lines) along the normals (0.25 px steps, parabolic refinement), and checked on 8-20x crops (verify/*.png).',
  'IMPORTANT (hub outline on the LEFT flank): beside blade 5 the hub carries a 2-5 px wide darker band (steep outer zone of the rounded shoulder, turned away from the light); the strongest luminance edge there (inner side of the band) is what hub.json wall_silhouette_far follows, but it is NOT the occluding outline. The outline measured against the bench just below (gap 4/5) is at u=345.4..345.5 for v 592..600, the hub.json ellipse gives 350.45; the 3D hub model in hub.json (shoulder_tangent_on_wall, left extreme 345.66) agrees with the outline given here. hub_over_blade_5 follows the true outline. At the top and on the right flank the luminance edge and the outline coincide (within 1 px).',
  'Lighting: from the front/right. The right flank of the hub is lit and seen against a deep shadow (cast by the raised high edge of blade 2 and the hub onto the low-edge region of blade 1 and the bench): sharp step edge. The left shoulder flank is self-shaded (dark band).',
  'Blade attitude confirmed: for every blade the ccw edge is the high edge. Near-side blades 2, 3, 4 show their top surface right up to the wall; each root line runs diagonally over the wall from the bottom rim at the low (cw) edge up to the high-edge corner. The high-edge corner is LOW on the wall: for blade 3 it lies only 14 px above the point where the same edge crosses the wall bottom rim (532.5,720.5 vs 536.6,734.6), for blade 4 about 9 px above the rim, for blade 2 it sits on the right limb at v~626. The roots do not reach the shoulder: the upper part of the wall above every root is bare.',
  'Root junctions show no wide fillet: transition band 2.5-4 px (about 0.7-1.2 mm at ~3.4 px/mm).',
  'Rim bands: a band 4-8 px wide runs along the ccw (high) rim of blades 0, 2, 3, 4, 5 (not blade 1), bounded inside by a thin bright arris line. On blades 2, 3, 4 the band is 3-5 L brighter than the top surface (edge face of the blade thickness, or a bevel/rounding of the high edge); on blades 0 and 5 only the arris line stands out. Width 5.5-8 px = 1.6-2.4 mm projected: either the blades are about 2 mm thick at the high edge or the high edge carries a bevel; the cross-section photos should decide. The polylines give the INNER boundary; band_width_px = distance to the silhouette.',
  'No blade overlaps a neighbour except blade 2 (high edge) over blade 1 (low edge) for ~21 px next to the hub. No parting line, step or lip on the wall other than the two outlined patches; no ribs visible through gaps; the wall bottom has no flange.',
  'Handwriting (11 mm / 1.1 mm): nothing measured here explains it directly; for reference the rim-band widths correspond to 1.6-2.4 mm and the patch of blade 3 is about 13 x 16 px (3.8 x 4.7 mm).',
 ])
save_json(OUT+'/edges.json', out)
print('edges.json written:', len(polys_out), 'polylines,', len(DIS), 'distractors', os.path.getsize(OUT+'/edges.json'), 'bytes')
