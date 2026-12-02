# split every strip into its sides (tip-side sawn edge, root-side sawn edge, left/right moulded ends) in px
import numpy as np
from data import *
def nearest_idx(c,p): return int(np.argmin(np.hypot(*(c-p).T)))
def seg(c,i,j,forward=True):
    n=len(c)
    if forward: idx=[(i+k)%n for k in range(((j-i)%n)+1)]
    else: idx=[(i-k)%n for k in range(((i-j)%n)+1)]
    return c[idx]
def shorter(c,i,j):
    a=seg(c,i,j,True); b=seg(c,i,j,False); return a if plen(a)<=plen(b) else b
def longer(c,i,j):
    a=seg(c,i,j,True); b=seg(c,i,j,False); return a if plen(a)>plen(b) else b
def strip_sides(ph):
    S,raw=load_strips(ph); out={}
    for k,o in S.items():
        c=resample(o['contour'],0.5,closed=True); cr=o['corners']; d={}
        if ph=='02':
            names=dict(tl='tip_side_left',tr='tip_side_right',rl='root_side_left',rr='root_side_right')
        else:
            names=dict(tl='tip_left',tr='tip_right',rl='root_left',rr='root_right')
        if k==1:
            rl=cr[names['rl']] if names['rl'] in cr else None; rr=cr[names['rr']] if names['rr'] in cr else None
            if rl is None:   # scene05 naming for the cap
                print('cap corners',ph,list(cr.keys()))
            i=nearest_idx(c,rl); j=nearest_idx(c,rr)
            # moulded arc = the part passing through the top-most point
            a=seg(c,i,j,True); b=seg(c,i,j,False)
            d['arc']=a if a[:,1].min()<b[:,1].min() else b
            d['root_edge']=b if a[:,1].min()<b[:,1].min() else a
            d['corners']=dict(rl=rl,rr=rr)
        else:
            tl,tr,rl,rr=[cr[names[x]] for x in ['tl','tr','rl','rr']]
            itl,itr,irl,irr=[nearest_idx(c,p) for p in [tl,tr,rl,rr]]
            d['end_left']=shorter(c,itl,irl); d['end_right']=shorter(c,itr,irr)
            d['tip_edge']=shorter(c,itl,itr); d['root_edge']=shorter(c,irl,irr)
            # orient: ends from tip side to root side; edges from left to right
            for nm in ['end_left','end_right']:
                if np.hypot(*(d[nm][0]-(tl if nm=='end_left' else tr)))>np.hypot(*(d[nm][-1]-(tl if nm=='end_left' else tr))): d[nm]=d[nm][::-1]
            for nm,p in [('tip_edge',tl),('root_edge',rl)]:
                if np.hypot(*(d[nm][0]-p))>np.hypot(*(d[nm][-1]-p)): d[nm]=d[nm][::-1]
            d['corners']=dict(tl=tl,tr=tr,rl=rl,rr=rr)
        d['contour']=c; d['tip_c']=o.get('tip_c'); d['root_c']=o.get('root_c'); d['tip_w']=o.get('tip_w'); d['root_w']=o.get('root_w')
        out[k]=d
    return out,raw
if __name__=='__main__':
    import cv2
    for ph,(x0,y0,x1,y1),k in [('02',(95,760,335,1040),5),('05',(225,930,480,1225),5)]:
        S,raw=strip_sides(ph); I=img(ph); can=crop_up(I,x0,y0,x1,y1,k)
        for s,d in S.items():
            print(ph,s,{nm:round(plen(v),1) for nm,v in d.items() if nm in('arc','end_left','end_right','tip_edge','root_edge')}, {a:np.round(b,1).tolist() for a,b in d['corners'].items()})
            for nm,col in [('arc',(0,0,255)),('end_left',(0,0,255)),('end_right',(0,200,255)),('tip_edge',(0,255,0)),('root_edge',(255,100,0))]:
                if nm in d: draw_poly(can,d[nm],x0,y0,k,col,False,1)
            for nm,col in [('tip_w',(255,0,255)),('root_w',(255,255,0))]:
                if d.get(nm) is not None: draw_poly(can,d[nm],x0,y0,k,col,False,1)
        cv2.imwrite(f'dbg_sides_{ph}.png',can)
