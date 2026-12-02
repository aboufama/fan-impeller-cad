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
for kind,desc,bb in BOX: DIS.append(dict(kind=kind, description=desc, bbox_uv=bb, polyline=None))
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
        elif fH>0.5: n_hub+=1; known_hub.append(c['cid']); continue      # hub ring / mark already in hub.json: geometric, not re-measured here
        elif fC>0.6: kind='outline_halo'; desc='bright/dark line within 3.5 px of the silhouette (sharpening halo or rim highlight not accepted as a rim-face boundary)'
        elif in_hub(p).mean()>0.5: kind='hub_shading_or_mark'; desc='soft shading / surface mark on the hub top or wall'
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
