import cv2, numpy as np, json
from shapely.geometry import Polygon, LineString, Point
from lib import *
im=load()
seps=np.load('seps.npy',allow_pickle=True).item()
polys=np.load('strip_polys.npy',allow_pickle=True).item()
keys=['12','23','34','45','56','67']
def pl(p,spacing=1.0): return resample_open(np.asarray(p,float),spacing)
def dist_to_poly(pt,poly):
    return LineString(poly).distance(Point(pt))
def stations(A,B,fr=(0.1,0.3,0.5,0.7,0.9)):
    """width between polylines A and B at stations along their common mid-line; symmetric nearest distance"""
    A=pl(A,0.5); B=pl(B,0.5)
    la=np.r_[0,np.cumsum(np.hypot(*np.diff(A,axis=0).T))]
    out=[]
    # restrict to overlap: parameterise by projection on principal direction
    d=(A[-1]-A[0]); d/=np.hypot(*d)
    ta=A@d; tb=B@d
    lo,hi=max(ta.min(),tb.min()),min(ta.max(),tb.max())
    for f in fr:
        tt=lo+f*(hi-lo)
        pa=A[np.argmin(np.abs(ta-tt))]; 
        w1=dist_to_poly(pa,B)
        pb=B[np.argmin(np.abs(tb-tt))]
        w2=dist_to_poly(pb,A)
        mid=0.5*(pa+pb)
        out.append(dict(frac=f,width_px=round(0.5*(w1+w2),2),at=[round(float(mid[0]),1),round(float(mid[1]),1)]))
    return out
strips=[]
for k in range(1,8):
    poly=polys[k]
    P=Polygon(poly)
    ent=dict(label=k,role={1:'tip cap',7:'root piece'}.get(k,'interior strip'),area_px=round(P.area,1),
             centroid=[round(P.centroid.x,2),round(P.centroid.y,2)],
             contour=np.round(resample_closed(poly,1.0),2))
    up_key=f'{k-1}{k}' if k>1 else None; lo_key=f'{k}{k+1}' if k<7 else None
    if up_key:
        S=seps[up_key]
        ent['edge_tip_side']=dict(centreline=np.round(pl(S['cut']),2),length_px=round(polylen(S['cut']),2),
                                   white_face_limit=np.round(pl(S['lo']),2),white_face_limit_length_px=round(polylen(S['lo']),2),
                                   source=f'ink band between strips {k-1} and {k}; centreline = middle of the dark band (shared with the neighbour), white_face_limit = half-maximum transition on this strip\'s side')
    else:
        ent['edge_tip_side']=None
    if lo_key:
        S=seps[lo_key]
        ent['edge_root_side']=dict(centreline=np.round(pl(S['cut']),2),length_px=round(polylen(S['cut']),2),
                                   white_face_limit=np.round(pl(S['up']),2),white_face_limit_length_px=round(polylen(S['up']),2),
                                   source=f'ink band between strips {k} and {k+1}')
    else:
        ent['edge_root_side']=None
    strips.append(ent)
# strip 7 root edge: polygon boundary between bottom-left corner and bottom-right corner
p7=resample_closed(polys[7],0.5)
# corners: bottom-left = point minimizing (u - v) ... use explicit search: left-bottom corner near (120,990), right-bottom near (243,1022)
def nearest(poly,pt): return int(np.argmin(np.hypot(poly[:,0]-pt[0],poly[:,1]-pt[1])))
iBL=nearest(p7,(120.5,991)); iBR=nearest(p7,(242,1023))
# walk along boundary from BL to BR along the bottom (choose the direction that keeps v large)
def seg(poly,i,j):
    if i<=j: a=poly[i:j+1]
    else: a=np.vstack([poly[i:],poly[:j+1]])
    return a
s1=seg(p7,iBL,iBR); s2=seg(p7,iBR,iBL)[::-1]
root7=s1 if s1[:,1].mean()>s2[:,1].mean() else s2
strips[6]['edge_root_side']=dict(centreline=np.round(pl(root7),2),length_px=round(polylen(root7),2),white_face_limit=None,
    source='ragged sawn ROOT cut of the blade (where it was sawn off the hub); polygon boundary between the bottom-left and bottom-right corners; follows the white top face, a grey rough lip up to ~3 px lies below it',
    chord_length_px=round(float(np.hypot(*(root7[-1]-root7[0]))),2))
# corners
for k in range(1,8):
    e=strips[k-1]
    cor={}
    if e['edge_tip_side']: 
        c=e['edge_tip_side']['centreline']; cor['tip_side_left']=c[0].tolist(); cor['tip_side_right']=c[-1].tolist()
    if e['edge_root_side']:
        c=e['edge_root_side']['centreline']; cor['root_side_left']=c[0].tolist(); cor['root_side_right']=c[-1].tolist()
    if k==1:
        pc=np.asarray(e['contour']); cor['apex_topmost']=pc[np.argmin(pc[:,1])].tolist()
        cor['left_tip_of_cap']=pc[np.argmin(pc[:,0])].tolist()
    e['corners']=cor
    # widths
    if e['edge_tip_side'] and e['edge_root_side']:
        e['width_stations_centreline']=stations(e['edge_tip_side']['centreline'],e['edge_root_side']['centreline'])
        if e['edge_root_side']['white_face_limit'] is not None:
            e['width_stations_white_face']=stations(e['edge_tip_side']['white_face_limit'],e['edge_root_side']['white_face_limit'])
        e['width_centreline_mean_px']=round(float(np.mean([s['width_px'] for s in e['width_stations_centreline']])),2)
    elif k==1:
        # cap height: distance from apex to sep12 centreline, and max distance of contour from sep12
        pc=np.asarray(e['contour']); L12=LineString(e['edge_root_side']['centreline'])
        dmax=max(L12.distance(Point(p)) for p in pc)
        e['cap_height_px']=round(dmax,2)
        e['note']='tip cap: bounded by the moulded tip arc and the first cut; cap_height_px = largest distance of the moulded outline from the cut centreline'
    # ends
    pc=np.asarray(e['contour'])
    # principal axis
    m=pc.mean(0); u,s,vt=np.linalg.svd(pc-m); d=vt[0]
    if d[0]<0: d=-d
    t=(pc-m)@d
    e['axis_dir']=[round(float(d[0]),4),round(float(d[1]),4)]
    e['end_left']=pc[np.argmin(t)].tolist(); e['end_right']=pc[np.argmax(t)].tolist()
    e['extent_along_axis_px']=round(float(t.max()-t.min()),2)
    # gaps
    g={}
    if up_key: g['to_previous_dark_band_width_px']=dict(median=round(float(np.median(seps[up_key]['wid'])),2),p10=round(float(np.percentile(seps[up_key]['wid'],10)),2),p90=round(float(np.percentile(seps[up_key]['wid'],90)),2))
    if lo_key: g['to_next_dark_band_width_px']=dict(median=round(float(np.median(seps[lo_key]['wid'])),2),p10=round(float(np.percentile(seps[lo_key]['wid'],10)),2),p90=round(float(np.percentile(seps[lo_key]['wid'],90)),2))
    e['gaps']=g
# pitch between consecutive separators (centreline to centreline) = strip width + gap
pitch=[]
for a,b in zip(keys[:-1],keys[1:]):
    st=stations(seps[a]['cut'],seps[b]['cut'])
    pitch.append(dict(between=f'cut {a} -> cut {b}',strip=int(a[1]),stations=st,mean_px=round(float(np.mean([s['width_px'] for s in st])),2),sd_px=round(float(np.std([s['width_px'] for s in st])),2)))
    print(a,b,[s['width_px'] for s in st],pitch[-1]['mean_px'])
pm=np.array([p['mean_px'] for p in pitch])
print('pitch mean %.2f sd %.2f  -> px/mm (image, uncorrected) %.3f'%(pm.mean(),pm.std(ddof=1),pm.mean()/10))
for e in strips:
    print(e['label'],'area',e['area_px'],'len tip',e['edge_tip_side'] and e['edge_tip_side']['length_px'],'len root',e['edge_root_side'] and e['edge_root_side']['length_px'],'w',e.get('width_centreline_mean_px'),e.get('cap_height_px'),'ext',e['extent_along_axis_px'])
np.save('strips_tmp.npy',dict(strips=strips,pitch=pitch),allow_pickle=True)
