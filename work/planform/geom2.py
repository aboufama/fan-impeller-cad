# geometry from OWN contours: per-strip moulded ends (from the strip-set union outline, split at the cut centrelines)
# and the loose-blade outline split into moulded part / sawn root edge
import numpy as np
from shapely.geometry import LineString, Polygon, Point
from data import *
from strips_geom import strip_sides, seg, shorter, nearest_idx
def extend(c,L=30.0,fit=15):
    c=np.asarray(c,float)
    d0=c[0]-c[min(fit,len(c)-1)]; d0/=np.linalg.norm(d0); d1=c[-1]-c[max(-fit-1,-len(c))]; d1/=np.linalg.norm(d1)
    return np.r_[[c[0]+d0*L],c,[c[-1]+d1*L]]
def cut_corners(c,union):
    """intersections of the extended cut centreline with the union outline nearest to its two ends"""
    ring=LineString(np.r_[union,union[:1]]); e=extend(c)
    out=[]
    for end,part in [(c[0],LineString(e[:12][::-1] if False else np.r_[[e[0]],c[:25]])),(c[-1],LineString(np.r_[c[-25:],[e[-1]]]))]:
        I=part.intersection(ring)
        pts=[] if I.is_empty else ([I] if I.geom_type=='Point' else [g for g in getattr(I,'geoms',[]) if g.geom_type=='Point'])
        if not pts:
            i=nearest_idx(union,end); out.append(union[i]); continue
        P=np.array([[p.x,p.y] for p in pts]); out.append(P[np.argmin(np.hypot(*(P-end).T))])
    return out
def load_geom(ph):
    S,raw=strip_sides(ph)
    U=resample(np.load(f'{OUT}/own_strips_union_{ph}.npy'),0.5,closed=True)
    Lc=resample(np.load(f'{OUT}/own_loose_{ph}.npy'),0.5,closed=True)
    L=load_loose(ph)
    iR=nearest_idx(Lc,L['cornerR']); iL=nearest_idx(Lc,L['cornerL'])
    a=seg(Lc,iR,iL,True); b=seg(Lc,iR,iL,False)
    root,mould=(a,b) if plen(a)<plen(b) else (b,a)
    # orient moulded from the left corner over the tip to the right corner; root from left to right
    if np.hypot(*(mould[0]-Lc[iL]))>1: mould=mould[::-1]
    if np.hypot(*(root[0]-Lc[iL]))>1: root=root[::-1]
    cuts={k:np.asarray(S[k]['root_c'],float) for k in range(1,7)}
    corners={k:cut_corners(cuts[k],U) for k in cuts}        # (left,right)
    # strip-7 root corners on the union outline
    c7=S[7]['corners']; r7L=U[nearest_idx(U,c7['rl'])]; r7R=U[nearest_idx(U,c7['rr'])]
    strips={}
    for k in range(1,8):
        d={}
        if k==1:
            i,j=nearest_idx(U,corners[1][0]),nearest_idx(U,corners[1][1]); a=seg(U,i,j,True); b=seg(U,i,j,False)
            d['arc']=a if a[:,1].min()<b[:,1].min() else b
        else:
            tl,tr=corners[k-1]; (bl,br)=corners[k] if k<7 else (r7L,r7R)
            d['end_left']=shorter(U,nearest_idx(U,tl),nearest_idx(U,bl)); d['end_right']=shorter(U,nearest_idx(U,tr),nearest_idx(U,br))
            if np.hypot(*(d['end_left'][0]-tl))>np.hypot(*(d['end_left'][-1]-tl)): d['end_left']=d['end_left'][::-1]
            if np.hypot(*(d['end_right'][0]-tr))>np.hypot(*(d['end_right'][-1]-tr)): d['end_right']=d['end_right'][::-1]
        if k==7:
            a=seg(U,nearest_idx(U,r7L),nearest_idx(U,r7R),True); b=seg(U,nearest_idx(U,r7L),nearest_idx(U,r7R),False)
            d['root_edge']=a if a[:,1].max()>b[:,1].max() else b
        d['tip_c']=cuts[k-1] if k>1 else None; d['root_c']=cuts[k] if k<7 else None
        d['tip_w']=S[k].get('tip_w'); d['root_w']=S[k].get('root_w')
        strips[k]=d
    return dict(union=U,loose=Lc,mould=mould,root=root,strips=strips,cuts=cuts,corners=corners,r7=(r7L,r7R),raw=raw)
if __name__=='__main__':
    import cv2
    for ph,(x0,y0,x1,y1),k in [('02',(95,760,560,1040),4),('05',(225,930,715,1225),4)]:
        G=load_geom(ph); can=crop_up(img(ph),x0,y0,x1,y1,k)
        for s,d in G['strips'].items():
            for nm,col in [('arc',(0,0,255)),('end_left',(0,0,255) if s%2 else (0,160,255)),('end_right',(0,0,255) if s%2 else (0,160,255)),('root_edge',(255,100,0))]:
                if nm in d: draw_poly(can,d[nm],x0,y0,k,col,False,1)
            if d['root_c'] is not None: draw_poly(can,d['root_c'],x0,y0,k,(0,255,0),False,1)
            print(ph,s,{nm:round(plen(v),1) for nm,v in d.items() if nm in('arc','end_left','end_right','root_edge')})
        for kk,(a,b) in G['corners'].items():
            for p in (a,b): cv2.circle(can,tuple(np.round(((p-[x0,y0]+0.5)*k-0.5)).astype(int)),4,(255,0,255),1,cv2.LINE_AA)
        draw_poly(can,G['mould'],x0,y0,k,(255,255,0),False,1); draw_poly(can,G['root'],x0,y0,k,(255,0,255),False,1)
        cv2.imwrite(f'dbg_geom2_{ph}.png',can)
