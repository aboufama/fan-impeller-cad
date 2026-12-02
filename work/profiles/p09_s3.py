# photo 09, step 3: smooth spline through the clean-edge points; re-straighten about that curve
import cv2, numpy as np
cv2.setNumThreads(1)
from p06_p09_lib import *
from scipy.interpolate import LSQUnivariateSpline
bgr,L,a,b,C=load('09.png')
d=np.load(O+'p09_straight_seed.npz'); cl=d['cl']; s=d['s']; n=d['n']
edge=np.load(O+'p09_cleanedge_raw.npy')
idx=np.round(edge[:,0]/0.5).astype(int)
P=cl[idx]+n[idx]*edge[:,1:2]
kind=edge[:,2]
# parametrise by v (image row) -- the strip is monotonic in v
v=P[:,1]; u=P[:,0]
order=np.argsort(v); v=v[order]; u=u[order]; kind=kind[order]
keep=(v>476)&(v<764)
v=v[keep];u=u[keep];kind=kind[keep]
knots=np.linspace(v[0],v[-1],11)[1:-1]
w=np.ones_like(v)
for it in range(4):
    sp=LSQUnivariateSpline(v,u,knots,k=3,w=w)
    r=u-sp(v); sig=1.4826*np.median(np.abs(r-np.median(r)))+1e-3
    w=np.where(np.abs(r)<3*sig,1.0,1e-3)
print('clean edge: robust sigma %.3f px, rms(all) %.3f px, n=%d, outliers=%d'%(sig,np.sqrt(np.mean(r**2)),len(v),(w<1).sum()))
print(' rms kind0 (chroma, s<~240) %.3f ; kind1 (lightness, tongue zone) %.3f'%(np.sqrt(np.mean(r[kind==0]**2)),np.sqrt(np.mean(r[kind==1]**2))))
vv=np.arange(470,768,0.25)
def ufit(vq):
    vq=np.asarray(vq,float); vc=np.clip(vq,v[0],v[-1]); out=sp(vc)
    lo=vq<v[0]; hi=vq>v[-1]
    out[lo]+=sp.derivative()(v[0])*(vq[lo]-v[0]); out[hi]+=sp.derivative()(v[-1])*(vq[hi]-v[-1])
    return out
curve=np.c_[ufit(vv),vv]
ce,sc=resample_polyline(curve,0.5)
np.savez(O+'p09_cleanedge_fit.npz',ce=ce,s=sc,pts=np.c_[u,v],kind=kind,resid=r)
# straighten about clean edge; flip normal so +offset = into the strip (left, -u)
half=34
chan=[]
for ch in range(3):
    st,offs,nn=straighten(bgr[...,ch].astype(np.float32),ce,half,0.25,order=3); chan.append(st)
S=np.clip(np.stack(chan,-1),0,255).astype(np.uint8)
Ls,_,_=straighten(L,ce,half,0.25,order=1); Cs,_,_=straighten(C,ce,half,0.25,order=1)
print('normal at start',nn[0],'(+offset is toward', 'left/-u' if nn[0,0]<0 else 'right/+u',')')
np.savez(O+'p09_straight_ce.npz',S=S,L=Ls,C=Cs,offs=offs,ce=ce,s=sc,n=nn)
def show(img,name,zx=8):
    # rows=station(0.5px) cols=offset(0.25px): scale to zx px per px
    v_=cv2.resize(img,None,fx=zx*0.25,fy=zx*0.5,interpolation=cv2.INTER_CUBIC)
    v_=np.ascontiguousarray(np.rot90(v_,1))   # station -> x (left to right), +offset -> up
    h,w_=v_.shape[:2]
    for st_px in range(0,int(sc[-1]),10):
        X=int(st_px*zx); cv2.line(v_,(X,h-1),(X,h-(7 if st_px%50 else 16)),(0,0,255),1)
        if st_px%50==0: cv2.putText(v_,str(st_px),(X+2,h-20),cv2.FONT_HERSHEY_SIMPLEX,0.45,(0,0,255),1)
    for o in range(-30,31,10):
        Y=int((half-o)*zx); cv2.line(v_,(0,Y),(10,Y),(0,0,255),1); cv2.putText(v_,str(o),(12,Y+4),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1)
    k=3
    for i in range(k):
        cv2.imwrite(O+f'{name}_{i}.png',v_[:,i*w_//k:(i+1)*w_//k])
    print(name,v_.shape)
show(S[:, (offs>=-12)&(offs<=30)],'p09_st1')
