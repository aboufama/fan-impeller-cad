import json, numpy as np, cv2
from scipy import ndimage as ndi
from matplotlib.path import Path
from verify_lib import *
from verify_edge import normals, edge_offsets
im=photo(); H,W=im.shape[:2]
d=json.load(open(D+'contour_fan.json')); c=np.array(d['points'])
m=cv2.imread(D+'mask_fan.png',0)>0
# 1. independent rasterisation (matplotlib Path, pixel centre inside polygon)
yy,xx=np.mgrid[0:H,0:W]
ins=Path(c).contains_points(np.stack([xx.ravel(),yy.ravel()],1)).reshape(H,W)
print('mask px',m.sum(),'raster px',ins.sum(),'xor',(m^ins).sum())
lab,n=ndi.label(m); print('components',n,[int((lab==i).sum()) for i in range(1,n+1)])
holes=ndi.binary_fill_holes(m)&~m; print('hole px',holes.sum())
area=0.5*np.sum(c[:,0]*np.roll(c[:,1],-1)-np.roll(c[:,0],-1)*c[:,1]); print('polygon area (signed; + = clockwise on screen)',area)
seg=np.linalg.norm(np.roll(c,-1,0)-c,axis=1); print('spacing min/mean/max',seg.min(),seg.mean(),seg.max())
# self-intersection check with shapely
from shapely.geometry import Polygon
P=Polygon(c); print('shapely valid',P.is_valid, 'area',P.area)
# 3. direction-dependent offsets (half-pixel convention check)
nrm=normals(c)
imf=im.astype(np.float32)
ign=cv2.imread(D+'mask_ignore.png',0)>0
inign=ign[np.clip(np.round(c[:,1]).astype(int),0,H-1),np.clip(np.round(c[:,0]).astype(int),0,W-1)]
def lin(x):
    x=x/255.0
    return np.where(x<=0.04045,x/12.92,((x+0.055)/1.055)**2.4)*255
res={}
for name,f in {'blue_gamma':imf[...,0],'gray_gamma':cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32),
               'blue_linear':lin(imf[...,0]).astype(np.float32),'gray_linear':(0.114*lin(imf[...,0])+0.587*lin(imf[...,1])+0.299*lin(imf[...,2])).astype(np.float32)}.items():
    for sig in (0.6,1.0):
        og,oh,con,gm,ab=edge_offsets(f,c,nrm,sig_px=sig)
        thr=40 if 'gamma' in name else 25
        good=(con>thr)&(~ab)&(~inign)
        A=np.stack([nrm[good,0],nrm[good,1],np.ones(good.sum())],1)
        sol=np.linalg.lstsq(A,og[good],rcond=None)[0]
        print(f'{name:12s} sig={sig}: n={good.sum()} grad-max off mean={og[good].mean():+.3f} med={np.median(og[good]):+.3f} std={og[good].std():.3f} MAD={1.4826*np.median(np.abs(og[good]-np.median(og[good]))):.3f} | half mean={np.nanmean(oh[good]):+.3f} | fit off=sx*nx+sy*ny+c: sx={sol[0]:+.3f} sy={sol[1]:+.3f} c={sol[2]:+.3f}')
        res[(name,sig)]=(og,oh,con,good)
# edge blur width estimate: 10-90 rise distance on good high-contrast points -> sigma
f=imf[...,0]
offs=np.arange(-6,6.01,0.2)
P_=c[:,None,:]+offs[None,:,None]*nrm[:,None,:]
prof=sample(f,P_)
good=res[('blue_gamma',0.6)][3]
pin=np.median(prof[:,offs<=-3.5],1); pout=np.median(prof[:,offs>=3.5],1)
nrmprof=(prof-pout[:,None])/(pin-pout)[:,None]
mp=np.median(nrmprof[good],0)
x10=np.interp(0.1,mp[::-1],offs[::-1]); x90=np.interp(0.9,mp[::-1],offs[::-1]); x50=np.interp(0.5,mp[::-1],offs[::-1])
print('median edge profile: 90% at',x90,'50% at',x50,'10% at',x10,'=> sigma ~',(x10-x90)/2.563)
np.save(D+'verify_median_profile.npy',np.stack([offs,mp]))
print('ignore fraction of contour',inign.mean(), 'n in ignore',inign.sum())
# runs of contour inside ignore
idx=np.where(inign)[0]; runs=np.split(idx,np.where(np.diff(idx)>1)[0]+1)
for r in runs: print('  ignore run',r[0],r[-1],c[r[0]].round(1),c[r[-1]].round(1))
