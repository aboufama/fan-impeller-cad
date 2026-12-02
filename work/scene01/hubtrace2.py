import cv2, numpy as np, json, sys
from scipy import ndimage as ndi, optimize as opt
from ell import *
from hubtrace import trace, arcs, g, im

def fit_constrained(pts,p0,ratio,theta,thr=1.5,iters=4):
    sel=np.ones(len(pts),bool); q=np.array([p0[0],p0[1],p0[2]],float)
    mk=lambda q:(q[0],q[1],q[2],q[2]*ratio,theta)
    for i in range(iters):
        r=opt.least_squares(lambda q: dist_to_ellipse(mk(q),pts[sel])[0],q,method='lm'); q=r.x
        d,_=dist_to_ellipse(mk(q),pts)
        s=max(1.4826*np.median(np.abs(d[sel])),0.15)
        sel=np.abs(d)<max(min(thr,3*s),0.4)
    d,t=dist_to_ellipse(mk(q),pts)
    return np.array(mk(q)),sel,d,t

def collect(p,specs,iters=3,shape=None,thr=1.5,name=''):
    """specs: list of (tdeg, win, mode, minstr). iteratively trace & fit."""
    p=np.array(p,float)
    for it in range(iters):
        P=[];Sg=[]
        for (tdeg,win,mode,minstr) in specs:
            w=win if it==0 else max(win*0.6,1.5)
            pts,strg,tt=trace(p,tdeg,w,mode,minstr=minstr)
            P.append(pts);Sg.append(strg)
        pts=np.vstack(P)
        if shape is None: p,sel,d,t=robust_fit(pts,p0=p,thr=thr)
        else: p,sel,d,t=fit_constrained(pts,p,shape[0],shape[1],thr=thr)
    rms=float(np.sqrt(np.mean(d[sel]**2))); cov=arc_coverage(t,sel)
    print(f"{name}: c=({p[0]:.2f},{p[1]:.2f}) a={p[2]:.2f} b={p[3]:.2f} th={p[4]:.2f} b/a={p[3]/p[2]:.4f} n={sel.sum()}/{len(pts)} rms={rms:.3f} cov={cov:.0f}")
    return dict(p=p,pts=pts,sel=sel,rms=rms,cov=cov,d=d)

def overlay(R,fn,S=5,box=(330,450,620,770),gain=6,sig=12,split=True,gray=None):
    u0,v0,u1,v1=box
    hp=g-cv2.GaussianBlur(g,(0,0),sig)
    cb=cv2.resize(hp[v0:v1,u0:u1],None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC)
    e=cv2.cvtColor(np.clip(128+cb*gain,0,255).astype(np.uint8),cv2.COLOR_GRAY2BGR)
    cols=[(0,0,255),(0,200,0),(255,0,0),(0,200,255),(255,0,255),(255,255,0),(0,128,255),(128,0,255),(0,255,128)]
    for k,(name,r) in enumerate(R.items()):
        if r is None: continue
        col=cols[k%len(cols)]
        tt=np.radians(np.arange(0,360,0.5))
        E=(ellipse_points(r['p'],tt)-[u0,v0]+0.5)*S-0.5
        cv2.polylines(e,[np.round(E*16).astype(np.int32)],True,col,1,cv2.LINE_AA,shift=4)
        if 'pts' in r:
            for q,s in zip(r['pts'],r['sel']):
                x,y=((q-[u0,v0]+0.5)*S-0.5)
                if 0<=x<e.shape[1] and 0<=y<e.shape[0]:
                    cv2.circle(e,(int(round(x)),int(round(y))),2,col if s else (128,128,128),-1)
    cv2.imwrite(fn+'.png',e)
    if split:
        h=e.shape[0]
        cv2.imwrite(fn+'_top.png',e[:h//2+60]); cv2.imwrite(fn+'_bot.png',e[h//2-60:])

if __name__=='__main__':
    R={}
    R['boss_top_edge']=collect((479.9,585.3,42.45,37.8,-4),[(arcs((0,360)),4,'grad-',0.8)],name='boss_top_edge')
    R['recess_top_edge']=collect((480,589.3,93,82.3,-4),[(arcs((20,160)),3,'dark',1.5),(arcs((200,340)),2.5,'grad',0.6)],name='recess_top_edge')
    sh=(R['recess_top_edge']['p'][3]/R['recess_top_edge']['p'][2],R['recess_top_edge']['p'][4])
    pt=R['recess_top_edge']['p']
    R['recess_floor_edge']=collect((pt[0],pt[1]+7.5,pt[2],pt[3],pt[4]),[(arcs((195,345)),3,'dark',1.5)],shape=sh,name='recess_floor_edge(shape fixed)')
    R['boss_base']=collect((479,591.3,51.6,45.7,-4),[(arcs((0,180)),4,'grad+',0.5)],shape=sh,name='boss_base(shape fixed)')
    np.save('hubtrace_tmp.npy',R,allow_pickle=True)
    overlay(R,'hubtrace_ov')
