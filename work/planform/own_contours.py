# own outlines (saturation criterion, adaptive half-level sub-pixel refinement) of the strip-set union and the loose blade
import numpy as np, cv2
from skimage import measure
from scipy import ndimage as ndi
from data import *
from chroma_seg import seg, ROI
def refine(p,r,half=6.0,step=0.25,sm=0.8):
    """p: closed contour (px, full-res), counter-clockwise or clockwise; returns refined points, confidence"""
    s=r['s']; x0,y0=r['x0'],r['y0']
    p=resample(p,1.0,closed=True); n=len(p)
    t=np.roll(p,-2,axis=0)-np.roll(p,2,axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; nrm=np.c_[t[:,1],-t[:,0]]
    A,c=poly_area_centroid(p)
    if ((p-c)*nrm).sum(1).mean()<0: nrm=-nrm
    ts=np.arange(-half,half+1e-6,step)
    X=p[:,None,0]+ts[None,:]*nrm[:,None,0]-x0; Y=p[:,None,1]+ts[None,:]*nrm[:,None,1]-y0
    chans=[]
    Cimg=np.hypot(r['a'],r['b'])
    for ch in (r['L'],Cimg):
        pr=ndi.map_coordinates(ch,[Y,X],order=1,mode='nearest'); pr=ndi.gaussian_filter1d(pr,sm/step,axis=1)
        chans.append((np.roll(pr,1,axis=0)+pr+np.roll(pr,-1,axis=0))/3)
    Lp,Cp=chans
    from scipy.stats import norm
    sat=Cp/np.maximum(Lp,8.0)
    s_in=np.percentile(sat[:,(ts>=-5)&(ts<=-1.5)],20,axis=1); s_out=np.median(sat[:,(ts>=2)&(ts<=5)],axis=1)
    mid=(s_in+s_out)/2; off=np.zeros(n); conf=np.ones(n); bias=np.zeros(n)
    sel=np.where((ts>=-4)&(ts<=4))[0]
    for i in range(n):
        if s_out[i]-s_in[i]<0.08: conf[i]=0; continue
        f=sat[i,sel]-mid[i]; idx=np.where((f[:-1]<=0)&(f[1:]>0))[0]
        if len(idx)==0: conf[i]=0; continue
        j=idx[-1]; off[i]=ts[sel[j]]+step*(-f[j])/(f[j+1]-f[j])        # outermost upward crossing
        # analytic bias of the saturation half-level for a linear plastic/bench mix across a blurred edge
        wi=(ts>=off[i]-3.5)&(ts<=off[i]-1.5); wo=(ts>=off[i]+1.5)&(ts<=off[i]+3.5)
        if wi.sum()<3 or wo.sum()<3: continue
        Li,Ci,Lo,Co=np.median(Lp[i,wi]),np.median(Cp[i,wi]),np.median(Lp[i,wo]),np.median(Cp[i,wo])
        sm_=0.5*(Ci/max(Li,8)+Co/max(Lo,8)); den=(Co-Ci)-sm_*(Lo-Li)
        if abs(den)>1e-3:
            mstar=np.clip((sm_*Li-Ci)/den,0.05,0.95); bias[i]=np.clip(1.05*norm.ppf(mstar),-0.8,0.8)
    off=off-bias
    bad=conf==0
    if bad.any() and (~bad).any(): off[bad]=np.interp(np.where(bad)[0],np.where(~bad)[0],off[~bad],period=n)
    off=ndi.median_filter(off,5,mode='wrap')
    return p+off[:,None]*nrm, conf, off
def own(ph,level=0.3):
    r=seg(ph,0.8); cs=measure.find_contours(r['sg'],level); out=[]
    for c in cs:
        if len(c)<200: continue
        p=np.c_[c[:,1]+r['x0'],c[:,0]+r['y0']]
        if np.hypot(*(p[0]-p[-1]))>2: continue
        A,cen=poly_area_centroid(p)
        if abs(A)<8000: continue
        out.append((abs(A),cen,p))
    out.sort(key=lambda t:t[1][0])
    res=[]
    for A,cen,p in out:
        q,conf,off=refine(p,r); res.append(dict(raw=p,ref=q,conf=conf,off=off))
    return res,r
if __name__=='__main__':
    from strips_geom import strip_sides
    from scipy.spatial import cKDTree
    for ph in ['02','05']:
        res,r=own(ph); print(ph,r['info'],'n contours',len(res),[len(x['ref']) for x in res])
        assert len(res)==2
        np.save(f'own_strips_union_{ph}.npy',res[0]['ref']); np.save(f'own_loose_{ph}.npy',res[1]['ref'])
        print('   refine offsets (px): strips median %.2f p5 %.2f p95 %.2f ; loose median %.2f p5 %.2f p95 %.2f ; lowconf frac %.3f %.3f'%(
            np.median(res[0]['off']),*np.percentile(res[0]['off'],[5,95]),np.median(res[1]['off']),*np.percentile(res[1]['off'],[5,95]),(res[0]['conf']==0).mean(),(res[1]['conf']==0).mean()))
        # compare with scene loose blade contour
        L=load_loose(ph); sc=resample(L['contour'],0.25,closed=True); d,_=cKDTree(sc).query(res[1]['ref'])
        # signed (outside positive)
        A,c=poly_area_centroid(sc); 
        from shapely.geometry import Polygon, Point
        poly=Polygon(sc); sgn=np.array([1 if not poly.contains(Point(*q)) else -1 for q in res[1]['ref']])
        sd=d*sgn; print('   own loose vs scene loose: signed dist (own outside +) median %.2f mean %.2f p5 %.2f p95 %.2f max|.| %.2f'%(np.median(sd),sd.mean(),*np.percentile(sd,[5,95]),np.abs(sd).max()))
        S,_=strip_sides(ph)
        x0,y0,x1,y1=ROI[ph]
        tiles={'stripsR':(x0+150,y0+20,x0+260,y1-10),'stripsL':(x0+10,y0+10,x0+120,y1-10),'looseL':(x0+240,y0+10,x0+350,y1-10),'looseR':(x0+350,y0+10,x0+480,y1-10)} if ph=='02' else \
              {'stripsR':(x0+150,y0+20,x0+265,y1-10),'stripsL':(x0+10,y0+10,x0+120,y1-10),'looseL':(x0+250,y0+10,x0+370,y1-10),'looseR':(x0+370,y0+10,x0+505,y1-10)}
        for nm,(cx0,cy0,cx1,cy1) in tiles.items():
            k=5; can=crop_up(img(ph),cx0,cy0,cx1,cy1,k)
            if 'strips' in nm:
                for s_,d_ in S.items(): draw_poly(can,d_['contour'],cx0,cy0,k,(0,0,255),True,1)
                draw_poly(can,res[0]['ref'],cx0,cy0,k,(0,255,0),True,1)
            else:
                draw_poly(can,L['contour'],cx0,cy0,k,(0,0,255),True,1); draw_poly(can,res[1]['ref'],cx0,cy0,k,(0,255,0),True,1)
            cv2.imwrite(f'dbg_own_{nm}_{ph}.png',can)
