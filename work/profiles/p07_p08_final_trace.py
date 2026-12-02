"""Assemble the final centre line / boundaries in image coordinates from the pass-2 fit (+ hand-anchored free-end zone),
re-check them in a frame straightened along the FINAL centre line, and write overlays + p0X_trace.npz."""
import sys, numpy as np, cv2
from scipy.interpolate import PchipInterpolator
from p07_p08_lib import *
from p07_p08_pass1 import CFG
from p07_p08_detect1 import overlay_chunks
# free-end zone, IMAGE coordinates: hand-measured vertical sections (u, v_upper_corner, v_lower_edge) read from 14x crops
# (p07_z_end.png / p08_z_end.png); the body fit is used up to u_cut, the sections beyond it; the last section is the trace end.
ENDZ={'07':dict(u_cut=1060.0, sec=[(1070,617.0,638.0),(1080,620.5,641.0),(1090,624.5,640.5),(1096.5,629.5,636.0)]),
      '08':dict(u_cut=1190.0, sec=[(1203,611.5,631.5),(1212,610.5,633.5)])}
def assemble(name):
    cfg=CFG[name]; d=np.load(O+f'p{name}_pass2.npz'); c=d['c']; s=d['s']; n=d['n']; U=d['U'].copy(); T=d['T'].copy()
    sa,sb=cfg['srange']
    Up=c+U[:,None]*n; Lo=c+(U+T)[:,None]*n; Ce=c+(U+T/2)[:,None]*n
    ez=ENDZ[name]
    body=(s>=sa)&(s<=sb)&np.isfinite(U)&(Ce[:,0]<=ez['u_cut'])
    Up=Up[body]; Lo=Lo[body]; Ce=Ce[body]; th=T[body]
    # end zone: PCHIP in u through the last body samples (every ~8 px over 40 px) and the hand sections
    sec=np.array(ez['sec'],float)
    kb=np.arange(len(Ce)-1,len(Ce)-82,-16)[::-1]
    def at_u(Pts,u):          # v of a body polyline at abscissa u (u monotone near the free end)
        return np.interp(u,Pts[:,0],Pts[:,1])
    ub=Ce[kb,0]
    uu=np.r_[ub,sec[:,0]]; vu=np.r_[at_u(Up,ub),sec[:,1]]; vl=np.r_[at_u(Lo,ub),sec[:,2]]
    pu=PchipInterpolator(uu,vu); pl=PchipInterpolator(uu,vl)
    ue=np.arange(ez['u_cut']+0.5,sec[-1,0]+1e-6,0.5)
    yu=pu(ue); yl=pl(ue); yc=(yu+yl)/2
    slope=np.gradient(yc,ue); the=(yl-yu)*np.cos(np.arctan(slope))
    Ce2=np.vstack([Ce,np.c_[ue,yc]]); th2=np.r_[th,the]; zone=np.r_[np.zeros(len(Ce),int),np.ones(len(ue),int)]
    return dict(C=Ce2,th=th2,zone=zone,body_upper=Up,body_lower=Lo,end_upper=np.c_[ue,yu],end_lower=np.c_[ue,yl])
def smooth_resample(P, step=2.0, sm=3.0, reverse=True):
    """light smoothing (sigma sm px) + uniform arclength resampling; reverse -> ordered free end -> fingers."""
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
    sf=np.arange(0,d[-1]+1e-9,0.5); Q=np.c_[np.interp(sf,d,P[:,0]),np.interp(sf,d,P[:,1])]
    Q=np.c_[gaussian_filter1d(Q[:,0],sm/0.5,mode='nearest'),gaussian_filter1d(Q[:,1],sm/0.5,mode='nearest')]
    Q[0]=P[0]; Q[-1]=P[-1]
    return Q
def run(name):
    A=assemble(name)
    # centre line, ordered free end -> fingers
    Cs=smooth_resample(A['C'])[::-1]
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(Cs,axis=0).T))]
    sv=np.arange(0,d[-1]+1e-9,2.0)
    if d[-1]-sv[-1]>0.7: sv=np.r_[sv,d[-1]]
    cen=np.c_[np.interp(sv,d,Cs[:,0]),np.interp(sv,d,Cs[:,1])]
    # thickness / zone as functions of arclength of the (unsmoothed, reversed) assembled centre line
    Cr=A['C'][::-1]; dr=np.r_[0,np.cumsum(np.hypot(*np.diff(Cr,axis=0).T))]; dr*=d[-1]/dr[-1]
    th=np.interp(sv,dr,gaussian_filter1d(A['th'][::-1],10,mode='nearest')); zone=np.interp(sv,dr,A['zone'][::-1].astype(float))>0.5   # thickness smoothed over ~5 px
    t=np.gradient(cen,axis=0); t=np.c_[gaussian_filter1d(t[:,0],2,mode='nearest'),gaussian_filter1d(t[:,1],2,mode='nearest')]; t/=np.linalg.norm(t,axis=1)[:,None]
    nrm=np.c_[-t[:,1],t[:,0]]
    if nrm[:,1].mean()>0: nrm=-nrm                       # make the normal point UP on screen (-v): "upper" boundary = toward image top
    upper=cen+nrm*(th/2)[:,None]; lower=cen-nrm*(th/2)[:,None]
    np.savez(O+f'p{name}_trace.npz',cen=cen,upper=upper,lower=lower,th=th,zone=zone,sv=sv,nrm=nrm)
    print(name,'points',len(cen),'arc %.1f px'%d[-1],'free end',np.round(cen[0],1),'finger end',np.round(cen[-1],1),'thickness %.2f..%.2f'%(th.min(),th.max()))
    # verification overlays: (1) straightened along the final centre line, (2) photo crop
    cf=cen[::-1]; dd=np.r_[0,np.cumsum(np.hypot(*np.diff(cf,axis=0).T))]; sf=np.arange(-15,dd[-1]+15,0.5)
    # extend linearly at both ends
    def ext(x): 
        return np.interp(sf,dd,x,left=np.nan,right=np.nan)
    X=ext(cf[:,0]); Y=ext(cf[:,1])
    k0=np.argmax(np.isfinite(X)); k1=len(X)-1-np.argmax(np.isfinite(X[::-1]))
    d0=cf[1]-cf[0]; d0/=np.linalg.norm(d0); d1=cf[-1]-cf[-2]; d1/=np.linalg.norm(d1)
    for k in range(k0): X[k]=cf[0,0]+(sf[k]-0)*d0[0]; Y[k]=cf[0,1]+(sf[k]-0)*d0[1]
    for k in range(k1+1,len(X)): X[k]=cf[-1,0]+(sf[k]-dd[-1])*d1[0]; Y[k]=cf[-1,1]+(sf[k]-dd[-1])*d1[1]
    cc=np.c_[X,Y]; tt,nn=tangents_normals(cc,sm=6)
    thf=np.interp(sf,dd,th[::-1],left=np.nan,right=np.nan)
    fn=overlay_chunks(name,cc,nn,sf,[(-thf/2,(0,160,0)),(thf/2,(200,0,200)),(0*thf,(0,200,255))],'final',half=26)
    print(fn)
    im=cv2.imread(P+name+'.png')
    x0=int(min(cen[:,0].min(),upper[:,0].min())-30); x1=int(cen[:,0].max()+30); y0=int(upper[:,1].min()-35); y1=int(lower[:,1].max()+35)
    for z,tag in [(3,'overlay'),(6,'overlay6x')]:
        crop=cv2.resize(im[y0:y1,x0:x1],None,fx=z,fy=z,interpolation=cv2.INTER_LANCZOS4)
        def pl(Pts,col,th_=1):
            q=((Pts-[x0,y0])*z+ (z-1)/2.0)
            cv2.polylines(crop,[np.round(q*16).astype(np.int32)],False,col,th_,cv2.LINE_AA,shift=4)
        pl(upper,(0,200,0)); pl(lower,(255,0,255)); pl(cen,(0,170,255))
        # tick marks every 50 px of arclength from the free end
        for sx in np.arange(0,sv[-1],50):
            k=np.argmin(np.abs(sv-sx)); p=(cen[k]-[x0,y0])*z+(z-1)/2.0; q=p+nrm[k]*z*18
            cv2.line(crop,tuple(np.round(p+nrm[k]*z*12).astype(int)),tuple(np.round(q).astype(int)),(0,0,255),1,cv2.LINE_AA)
            cv2.putText(crop,'%d'%sx,tuple(np.round(q+nrm[k]*4-[8,0]).astype(int)),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1,cv2.LINE_AA)
        cv2.rectangle(crop,(0,0),(crop.shape[1],20),(30,30,30),-1)
        cv2.putText(crop,f'photo {name}: sawn-face centre line (orange), upper corner (green), lower edge (magenta); ticks = px of arc from the free end; crop origin ({x0},{y0}), zoom {z}x',(6,14),cv2.FONT_HERSHEY_SIMPLEX,0.42,(255,255,255),1,cv2.LINE_AA)
        if z==3: cv2.imwrite(O+f'p{name}_overlay.png',crop)
        else:
            w=crop.shape[1]; cv2.imwrite(O+f'p{name}_overlay6x_a.png',crop[:,:w//2+60]); cv2.imwrite(O+f'p{name}_overlay6x_b.png',crop[:,w//2-60:])
if __name__=='__main__':
    for nm in sys.argv[1:]: run(nm)
