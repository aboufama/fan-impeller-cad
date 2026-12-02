# heights of outline points (rim of the thin shell) from the 02/05 pair, in the common bench frame, camera geometry A
# (centred pinholes, f = 1.0 x image height, relative pose from the bench homography).
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy import ndimage as ndi
from shapely.geometry import LineString
from data import *
from geom2 import load_geom
from heights import camera_geometry
PXMM=3.45
def stereo_heights(c2_px,c5_px,M2,M5,G,hmin=-10,hmax=45,min_sin=0.35):
    a=hom(M2,c2_px); b=hom(M5,c5_px); ring=LineString(np.r_[b,b[:1]])
    F2,d2,F5,d5=G['02']['F'],G['02']['d'],G['05']['F'],G['05']['d']
    def X5(X2,h):
        P=F2+(X2-F2)*(d2-h)/d2; return F5+(P-F5)*d5/(d5-h)
    n=len(a); h=np.full(n,np.nan); w=np.zeros(n)
    bt=np.gradient(b,axis=0); bt/=np.linalg.norm(bt,axis=1)[:,None]
    from scipy.spatial import cKDTree
    tree=cKDTree(b)
    for i in range(n):
        p0=X5(a[i],hmin); p1=X5(a[i],hmax); I=LineString([p0,p1]).intersection(ring)
        if I.is_empty: continue
        pts=[I] if I.geom_type=='Point' else [g for g in getattr(I,'geoms',[]) if g.geom_type=='Point']
        if not pts: continue
        e=(p1-p0)/np.linalg.norm(p1-p0); best=None
        for p in pts:
            q=np.array([p.x,p.y]); t=((q-p0)@e)/np.linalg.norm(p1-p0); hh=hmin+t*(hmax-hmin)
            _,j=tree.query(q); s=abs(e[0]*bt[j,1]-e[1]*bt[j,0])
            if best is None or abs(hh-5)<abs(best[0]-5): best=(hh,s)      # prefer the solution nearest a small positive height
        h[i],w[i]=best
    ok=np.isfinite(h)&(w>min_sin)
    return a,h,w,ok
def smooth_fill(h,ok,sig=10):
    n=len(h); idx=np.arange(n)
    if ok.sum()<10: return np.zeros(n)
    hf=np.interp(idx,idx[ok],h[ok],period=n)
    hf=ndi.median_filter(hf,15,mode='wrap'); return ndi.gaussian_filter1d(hf,sig,mode='wrap')
if __name__=='__main__':
    M2,M5,G=camera_geometry('A')
    g2=load_geom('02'); g5=load_geom('05')
    out={}
    fig,axs=plt.subplots(1,2,figsize=(20,9))
    for ax,nm in zip(axs,['union','loose']):
        a,h,w,ok=stereo_heights(g2[nm],g5[nm],M2,M5,G)
        hs=smooth_fill(h,ok)
        res=h[ok]-hs[ok]
        print(nm,'n',len(a),'measurable frac %.2f'%ok.mean(),'height mm: p5 %.1f median %.1f p95 %.1f max %.1f ; scatter about smooth (mm) %.2f'%(np.percentile(hs,5)/PXMM,np.median(hs)/PXMM,np.percentile(hs,95)/PXMM,hs.max()/PXMM,1.4826*np.median(np.abs(res-np.median(res)))/PXMM))
        np.save(f'stereoA_{nm}.npy',np.c_[a,hs,np.where(ok,h,np.nan),w])
        sc=ax.scatter(a[:,0],a[:,1],c=hs/PXMM,cmap='viridis',s=5,vmin=-1,vmax=9); plt.colorbar(sc,ax=ax,label='height above bench (mm)')
        ax.scatter(a[~ok,0],a[~ok,1],c='r',s=1); ax.set_aspect('equal'); ax.invert_yaxis(); ax.set_title(nm+': smoothed stereo height (red = interpolated)')
    plt.tight_layout(); plt.savefig('dbg_stereo_heights.png',dpi=60)
