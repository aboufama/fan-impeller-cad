import cv2, numpy as np
from lib import *
from ell import *
def strip(G,e,half=15,rs=6,dt=0.25,pts=None,out=None,lo=None,hi=None,marks=(),clahe=True,t0=0,t1=360):
    """straightened view along ellipse e: x = parameter t (deg), y = offset along outward normal (top = outside? no: top=-half (inside), bottom=+half (outside))"""
    t=np.deg2rad(np.arange(t0,t1,dt))
    P0=ell_pts(e,t); N=ell_normal(e,t)
    s=np.arange(-half,half+1e-9,1/rs)
    U=P0[:,0][None,:]+N[:,0][None,:]*s[:,None]; V=P0[:,1][None,:]+N[:,1][None,:]*s[:,None]
    S=cubic(G,U,V)
    lo=np.percentile(S,2) if lo is None else lo; hi=np.percentile(S,99.5) if hi is None else hi
    g=(np.clip((S-lo)/(hi-lo),0,1)*255).astype(np.uint8)
    if clahe: g=cv2.createCLAHE(clipLimit=3.0,tileGridSize=(2,12)).apply(g)
    vis=cv2.cvtColor(g,cv2.COLOR_GRAY2BGR)
    y0=int(half*rs)
    for x in range(0,vis.shape[1],8): vis[y0,x]=(0,0,255)
    for m,col in marks:
        y=int((m+half)*rs)
        for x in range(0,vis.shape[1],6): vis[y,x]=col
    if pts is not None:
        cols=[(0,255,0),(255,0,255),(0,200,255),(255,128,0)]
        for i,P in enumerate(pts):
            if len(P)==0: continue
            d,tt=ell_dist(e,np.asarray(P))
            x=((np.rad2deg(tt)-t0)%360)/dt; y=(d+half)*rs
            for xx,yy in zip(x,y):
                if 0<=xx<vis.shape[1] and 0<=yy<vis.shape[0]: cv2.circle(vis,(int(xx),int(yy)),1,cols[i%4],-1)
    for d in range(int(t0),int(t1),10):
        x=int((d-t0)/dt); cv2.line(vis,(x,0),(x,5 if d%30 else 12),(0,255,255),1)
        if d%30==0: cv2.putText(vis,str(d),(x+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,255,255),1)
    for o in range(-int(half),int(half)+1,5):
        y=int((o+half)*rs); cv2.line(vis,(0,y),(6,y),(0,255,255),1); cv2.putText(vis,str(o),(8,y+4),cv2.FONT_HERSHEY_SIMPLEX,0.35,(0,255,255),1)
    if out:
        w=vis.shape[1]//2
        cv2.imwrite(out+'_a.png',vis[:,:w]); cv2.imwrite(out+'_b.png',vis[:,w:])
    return vis
