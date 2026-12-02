"""pass 3: refined upper edge (robust spline), fuzz-free lower boundary of the solid body, body-thickness model.
All in the straightened frame of the seed line (station s [px], offset o [px], point = c(s) + o*n(s))."""
import sys; sys.path.insert(0,'/home/user/fan-cad/work/profiles')
from p10_p11_lib import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

CFG={'10':dict(vis=(48,452),      # stations with the full band thickness visible / sawn face present (refined below)
               lowc=[(172,262)],  # upper edge against a blurred WHITE background: low contrast -> constrained search
               chroma_bg=[(50,205),(366,388)],   # stations where the background on the + (burr) side is chromatic (bench/skin)
               knots=40),
     '11':dict(vis=(40,452), lowc=[], chroma_bg=[(40,112),(196,338)], knots=40)}

def rspline(x,y,knot_step,w0=None,iters=10,huber=1.5,k=3):
    ok=np.isfinite(y); x=x[ok]; y=y[ok]; base=np.ones(len(x)) if w0 is None else w0[ok]
    kn=np.arange(x[0]+knot_step,x[-1]-knot_step/2,knot_step)
    w=base.copy()
    for it in range(iters):
        spl=LSQUnivariateSpline(x,y,kn,w=w,k=k); r=y-spl(x)
        sig=max(1.4826*np.median(np.abs(r-np.median(r))),0.08)
        w=base/np.sqrt(np.maximum(1.0,(np.abs(r)/(huber*sig))**2))
    return spl,sig

def run(name):
    cfg=CFG[name]
    z=np.load(O+f'p{name}_straight1.npz'); c=z['c']; n=z['n']
    q=np.load(O+f'p{name}_straight1_lab.npz'); SL=q['SL']; SC=q['SC']; offs=q['offs']
    ns,no=SL.shape; dn=offs[1]-offs[0]; s=np.arange(ns)*0.5
    Ls=ndi.gaussian_filter(SL,(2.0,1.6)); Cs=ndi.gaussian_filter(SC,(2.0,1.6))
    gL=np.gradient(Ls,dn,axis=1); gC=np.gradient(Cs,dn,axis=1)
    score=np.clip(gL,0,None)+1.5*np.clip(-gC,0,None)
    e=np.load(O+f'p{name}_edges1.npz'); up0=e['up'].copy()
    v0,v1=cfg['vis']
    good=(s>=v0)&(s<=v1)
    for a,b in cfg['lowc']: good&=~((s>=a)&(s<=b))
    spl,sig=rspline(s[good],up0[good],cfg['knots'])
    up=up0.copy(); conf=np.where(good,1.0,0.0)
    # constrained search in the low-contrast stretches: sharper gradient, window +-2.5 px about the spline
    Lf=ndi.gaussian_filter(SL,(3.0,1.2)); gLf=np.gradient(Lf,dn,axis=1); g2=-np.gradient(gLf,dn,axis=1)
    for a,b in cfg['lowc']:
        idx=np.nonzero((s>=a)&(s<=b))[0]
        pred=spl(s[idx])
        sc=np.clip(gLf[idx],0,None)
        cost=-sc.copy()
        for k,i in enumerate(idx):
            cost[k,np.abs(offs-pred[k])>2.5]=1e3
        p=dp_path(cost,max_step=1,pen=0.3)
        up[idx]=offs[p]; conf[idx]=0.35
    w=np.where(conf>0.9,1.0,0.5)
    sel=(s>=v0)&(s<=v1)
    spl2,sig2=rspline(s[sel],up[sel],cfg['knots'],w0=w[sel])
    up_s=spl2(s)
    # ---- fuzz-free lower boundary of the solid body where the background is chromatic
    # material = neutral (C<14) pixels beyond the upper edge; outer extent per station; grey opening along the station
    Cb=e['Cb'].copy()
    low_raw=np.full(ns,np.nan)
    for a,b in cfg['chroma_bg']:
        m=(s>=a)&(s<=b); low_raw[m]=Cb[m]
    low_open=np.full(ns,np.nan)
    for a,b in cfg['chroma_bg']:
        m=np.nonzero((s>=a)&(s<=b))[0]
        y=low_raw[m]; 
        y=np.where(np.isfinite(y),y,np.nanmedian(y))
        W=int(8/0.5)       # 8 px structuring element along the strip: removes burr 'icicles' narrower than 8 px
        low_open[m]=ndi.grey_opening(y,size=W)
    # bright-body end (L half level between band white and 55) for comparison
    B=e['B']
    thick_open=low_open-up_s; thick_B=B-up_s
    np.savez(O+f'p{name}_edges2.npz',s=s,up=up,up_s=up_s,conf=conf,low_raw=low_raw,low_open=low_open,B=B,sig_up=sig2)
    print(name,'upper edge robust sigma',round(float(sig2),3),'px')
    for a,b in cfg['chroma_bg']:
        for a2 in range(a,b,30):
            m=(s>=a2)&(s<min(a2+30,b))
            print(f'  st {a2:3d}-{min(a2+30,b):3d}: open width p25/p50/p75 = {np.nanpercentile(thick_open[m],25):5.1f} {np.nanpercentile(thick_open[m],50):5.1f} {np.nanpercentile(thick_open[m],75):5.1f}   bright B p50 = {np.nanpercentile(thick_B[m],50):5.1f}   raw p50 = {np.nanpercentile((low_raw-up_s)[m],50):5.1f}')
    # picture
    bgr=cv2.imread(P+name+'.png')
    Simg,_=straighten(bgr.astype(np.float32),c,n,half=40,dn=0.25)
    S8=cv2.resize(np.clip(Simg,0,255).astype(np.uint8),None,fx=1,fy=2,interpolation=cv2.INTER_LINEAR)
    T=np.ascontiguousarray(np.transpose(S8,(1,0,2))); T=cv2.resize(T,None,fx=1.5,fy=1.5,interpolation=cv2.INTER_LINEAR)
    def dr(arr,col,th=1):
        ok=np.isfinite(arr); 
        idx=np.nonzero(ok)[0]
        # split at gaps
        br=np.nonzero(np.diff(idx)>1)[0]+1
        for seg in np.split(idx,br):
            pts=np.c_[(seg*0.5*6),((arr[seg]+40)*6)].astype(np.int32).reshape(-1,1,2)
            cv2.polylines(T,[pts],False,col,th,cv2.LINE_AA)
    dr(up,(0,200,255)); dr(up_s,(0,0,255)); dr(low_raw,(0,160,0)); dr(low_open,(255,0,255))
    for st in range(0,int(ns*0.5),20):
        cv2.putText(T,str(st),(st*6+2,12),cv2.FONT_HERSHEY_SIMPLEX,0.4,(0,0,255),1); cv2.line(T,(st*6,0),(st*6,6),(0,0,255),1)
    w_=T.shape[1]//3
    for k in range(3): cv2.imwrite(O+f'p{name}_edges2_{k}.png',T[:,max(0,k*w_-30):(k+1)*w_+30])
for nm in ['10','11']: run(nm)
