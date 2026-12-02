import cv2, numpy as np, json
from scipy import ndimage as ndi
from shapely.geometry import LineString, Polygon
im=cv2.imread('/home/user/fan-cad/photos/01.png')
lab=cv2.cvtColor(im,cv2.COLOR_BGR2LAB).astype(np.float32)
L=lab[...,0]; a=lab[...,1]-128; b=lab[...,2]-128
lab_=np.load('ink_labels.npy')
c=np.load('contour_final_tmp.npy')
ids=[2,6,10,11,20,21]     # main components, hub -> tip
dark=np.clip(200-L,0,None)   # darkness weight
Ls=cv2.GaussianBlur(L,(0,0),0.7)
blade_poly=Polygon(c)
ring=LineString(np.vstack([c,c[:1]]))
lines=[]
for k,i in enumerate(ids):
    ys,xs=np.nonzero(lab_==i)
    # iterative: fit cubic v(u); collect ink pixels within 4 px of curve over extended u-range
    co=np.polyfit(xs,ys,3 if xs.max()-xs.min()>100 else 2)
    for it in range(3):
        u_lo,u_hi=345,585
        us=np.arange(u_lo,u_hi+1)
        pts=[]
        for u in us:
            vp=np.polyval(co,u)
            v0=int(np.floor(vp-4)); vv=np.arange(v0,v0+10)
            w=np.clip(175-Ls[vv,u],0,None)*(np.abs(vv-vp)<=4.5)
            if w.sum()>60 and blade_poly.contains(__import__('shapely').geometry.Point(u,vp)):
                pts.append((u,(w*vv).sum()/w.sum(),w.sum()))
        pts=np.array(pts)
        # keep the largest run + fragments (gaps allowed up to 16 px)
        co=np.polyfit(pts[:,0],pts[:,1],3,w=np.sqrt(pts[:,2]))
    # break into runs
    gaps=np.nonzero(np.diff(pts[:,0])>16)[0]
    if len(gaps):   # drop isolated far fragments that are shorter than 8 px
        segs=np.split(np.arange(len(pts)),gaps+1); keep=np.concatenate([s for s in segs if len(s)>=8]); pts=pts[keep]
    # trim spurious end samples: on/near the blade edge, isolated, or far from the fitted cubic
    from shapely.geometry import Point
    def bad(p): return ring.distance(Point(p[0],p[1]))<2.0 or abs(p[1]-np.polyval(co,p[0]))>1.6
    while len(pts)>10 and (bad(pts[0]) or pts[1,0]-pts[0,0]>4): pts=pts[1:]
    while len(pts)>10 and (bad(pts[-1]) or pts[-1,0]-pts[-2,0]>4): pts=pts[:-1]
    co=np.polyfit(pts[:,0],pts[:,1],3,w=np.sqrt(pts[:,2]))
    res=pts[:,1]-np.polyval(co,pts[:,0])
    # extrapolate cubic (linear continuation of the end tangent) to the contour
    def edge_hit(u_end,direction):
        u0=u_end; v0=np.polyval(co,u0); sl=np.polyval(np.polyder(co),u0)
        p0=np.array([u0-direction*3,v0-direction*3*sl]); p1=np.array([u0+direction*60,v0+direction*60*sl])
        inter=LineString([p0,p1]).intersection(ring)
        if inter.is_empty: return None
        cand=[np.array(g.coords[0]) for g in (inter.geoms if hasattr(inter,'geoms') else [inter])]
        return min(cand,key=lambda q: np.hypot(*(q-[u0,v0])))
    left_ink=pts[0,:2]; right_ink=pts[-1,:2]
    le=edge_hit(pts[0,0],-1); re=edge_hit(pts[-1,0],+1)
    poly=np.c_[pts[::2,0],pts[::2,1]]
    lines.append(dict(index=k+1,centre_line=poly.round(2).tolist(),cubic_v_of_u=co.tolist(),fit_rms_px=float(res.std()),
        left_ink_end=left_ink.round(2).tolist(),right_ink_end=right_ink.round(2).tolist(),
        left_edge_point=None if le is None else le.round(2).tolist(),right_edge_point=None if re is None else re.round(2).tolist(),
        left_gap_px=None if le is None else float(np.hypot(*(le-left_ink))),right_gap_px=None if re is None else float(np.hypot(*(re-right_ink))),
        n_columns=int(len(pts)),ink_covered_fraction=float(len(pts)/(pts[-1,0]-pts[0,0]+1))))
    print(k+1,'u',pts[0,0],pts[-1,0],'rms',res.std().round(2),'left ink',left_ink.round(1),'edge',None if le is None else le.round(1),'right ink',right_ink.round(1),'edge',None if re is None else re.round(1))
# spacings
def perp_dist(p,line):
    return LineString(line).distance(__import__('shapely').geometry.Point(p))
sp=[]
for A,B in zip(lines[:-1],lines[1:]):
    la=np.array(A['left_edge_point']); ra=np.array(A['right_edge_point']); lb=np.array(B['left_edge_point']); rb=np.array(B['right_edge_point'])
    ma=(la+ra)/2; mb=(lb+rb)/2
    # mid point on the actual curves: point of curve at u of the chord midpoint
    ma_c=np.array([ma[0],np.polyval(A['cubic_v_of_u'],ma[0])]); mb_c=np.array([mb[0],np.polyval(B['cubic_v_of_u'],mb[0])])
    def curve(Ld): 
        uu=np.linspace(Ld['left_edge_point'][0],Ld['right_edge_point'][0],60); return np.c_[uu,np.polyval(Ld['cubic_v_of_u'],uu)]
    sp.append(dict(between=[A['index'],B['index']],left_edge_px=float(np.hypot(*(lb-la))),right_edge_px=float(np.hypot(*(rb-ra))),
                   mid_to_mid_px=float(np.hypot(*(mb_c-ma_c))),mid_perpendicular_px=float(perp_dist(ma_c,curve(B))),
                   mid_points=[ma_c.round(2).tolist(),mb_c.round(2).tolist()]))
    print(sp[-1]['between'],'left %.1f right %.1f mid %.1f perp %.1f'%(sp[-1]['left_edge_px'],sp[-1]['right_edge_px'],sp[-1]['mid_to_mid_px'],sp[-1]['mid_perpendicular_px']))
json.dump(dict(lines=lines,spacing=sp),open('marker_lines_tmp.json','w'))
# overlay
S=5;u0,v0,u1,v1=340,730,590,960
big=cv2.resize(im[v0:v1,u0:u1],None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
T=lambda p: np.round(((np.asarray(p,float)-[u0,v0]+0.5)*S-0.5)*16).astype(np.int32)
cv2.polylines(big,[T(c)],True,(0,0,255),1,cv2.LINE_AA,shift=4)
for Ld in lines:
    cv2.polylines(big,[T(Ld['centre_line'])],False,(0,255,0),1,cv2.LINE_AA,shift=4)
    for key,col in (('left_edge_point',(255,0,255)),('right_edge_point',(255,0,255)),('left_ink_end',(0,255,255)),('right_ink_end',(0,255,255))):
        if Ld[key] is not None:
            q=T(Ld[key]); cv2.circle(big,(int(q[0]),int(q[1])),48,col,1,cv2.LINE_AA,shift=4)
cv2.imwrite('overlay_marker_lines_5x.png',big)
