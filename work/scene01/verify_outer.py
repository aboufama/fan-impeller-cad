# Outer-step-aware independent edge estimate (linear light) + jitter statistics of a contour.
import sys
from verify_common import *
from scipy import ndimage as ndi
src=sys.argv[1] if len(sys.argv)>1 else 'contour_fan.json'
tag=sys.argv[2] if len(sys.argv)>2 else 'orig'
c=np.array(json.load(open(D+src))); N=len(c)
srgb=IM[...,::-1].astype(np.float64)/255.0
lin=np.where(srgb<=0.04045,srgb/12.92,((srgb+0.055)/1.055)**2.4)
gam=srgb
def normals(c,sig=3.0):
    cs=ndi.gaussian_filter1d(c,sig,axis=0,mode='wrap')
    t=np.roll(cs,-1,axis=0)-np.roll(cs,1,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)
    return np.c_[t[:,1],-t[:,0]]
n=normals(c)
area=0.5*np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1])
if area<0: n=-n     # clockwise on screen (area>0 in image coords) -> (t_v,-t_u) points outward
step=0.25; offs=np.arange(-10,10+1e-9,step)
P=c[:,None,:]+offs[None,:,None]*n[:,None,:]
def analyse(img):
    prof=np.stack([ndi.map_coordinates(img[...,k],[P[...,1],P[...,0]],order=3,mode='nearest') for k in range(3)],-1)
    prof=ndi.uniform_filter1d(prof,3,axis=0,mode='wrap')
    io=lambda a,b:(offs>=a)&(offs<=b)
    out=np.full((N,4),np.nan)   # d_outer, strength ratio, contrast, n_peaks
    for i in range(N):
        p=prof[i]; cin=p[io(-7,-4)].mean(0); cout=p[io(2.5,6)].mean(0)
        dv=cin-cout; nn=dv@dv
        if nn<1e-4: continue
        s=(p-cout)@dv/nn
        s=ndi.gaussian_filter1d(s,0.5/step)
        g=-np.gradient(s,step)
        w=np.nonzero(np.abs(offs)<=4.0)[0]
        gmax=g[w].max()
        # local maxima of g in window
        pk=[k for k in w[1:-1] if g[k]>=g[k-1] and g[k]>g[k+1] and g[k]>0.3*gmax]
        if not pk: continue
        # candidates: peaks beyond which the profile is background-like (s<0.25 at +1.5 px)
        cand=[k for k in pk if s[min(k+int(1.5/step),len(s)-1)]<0.25]
        if not cand: continue
        # choose the candidate nearest to the current contour (offset 0)
        k=min(cand,key=lambda k:abs(offs[k]))
        y0,y1,y2=g[k-1],g[k],g[k+1]; den=y0-2*y1+y2
        d=offs[k]+(0.5*(y0-y2)/den*step if den<0 else 0)
        out[i]=[d,g[k]/gmax,np.sqrt(nn),len(pk)]
    return out
ol=analyse(lin); og=analyse(gam)
np.save(D+'verify_outer_%s.npy'%tag,np.c_[ol,og])
ign=cv2.imread(D+'mask_ignore.png',0)>0
ig=ndi.map_coordinates(ign.astype(np.float32),[c[:,1],c[:,0]],order=0)>0
for nm,o in (('linear light',ol),('gamma (sRGB)',og)):
    ok=np.isfinite(o[:,0])&(o[:,2]>(0.12 if nm[0]=='l' else 0.15))&~ig
    d=o[ok,0]
    print('%-14s n=%d mean %+.3f median %+.3f std %.3f  robust std %.3f  |d|>0.5: %d  |d|>1: %d'%(nm,ok.sum(),d.mean(),np.median(d),d.std(),1.4826*np.median(np.abs(d-np.median(d))),(np.abs(d)>0.5).sum(),(np.abs(d)>1).sum()))
# jitter: contour minus smoothed contour along normal
cs=ndi.gaussian_filter1d(c,2.0,axis=0,mode='wrap'); jit=((c-cs)*n).sum(1)
print('contour jitter vs sigma=2 smoothing: rms %.3f px, p99 |.| %.2f'%(jit.std(),np.percentile(np.abs(jit),99)))
d=ol[:,0]; ok=np.isfinite(d)&~ig
bad=ok&(np.abs(d)>0.5)
lab,k=ndi.label(ndi.binary_dilation(bad,iterations=3))
print('runs with |d_outer(lin)|>0.5 px:')
for j in range(1,k+1):
    idx=np.nonzero((lab==j)&bad)[0]
    if len(idx)<3: continue
    print('  idx %4d..%4d n=%3d  mean d %+.2f  at (%.0f,%.0f)'%(idx[0],idx[-1],len(idx),d[idx].mean(),*c[idx].mean(0)))
