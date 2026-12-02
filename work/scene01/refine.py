import cv2, numpy as np, json
from scipy import ndimage as ndi
from skimage import measure, draw
im=cv2.imread('/home/user/fan-cad/photos/01.png')
H,W=im.shape[:2]
f=np.load('f.npy')
m=cv2.imread('mask2.png',0)>0
# initial sub-pixel contour from smoothed mask
ms=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.0)
cs=measure.find_contours(ms,0.5)
c=max(cs,key=len)[:, ::-1]   # (u,v)
if np.allclose(c[0],c[-1]): c=c[:-1]
def resample(c,step=1.0):
    d=np.hypot(*np.diff(np.vstack([c,c[:1]]),axis=0).T)
    s=np.concatenate([[0],np.cumsum(d)])
    n=int(round(s[-1]/step))
    t=np.linspace(0,s[-1],n,endpoint=False)
    cc=np.vstack([c,c[:1]])
    return np.c_[np.interp(t,s,cc[:,0]),np.interp(t,s,cc[:,1])]
c=resample(c,1.0)
def smooth_closed(x,sig):
    return ndi.gaussian_filter1d(x,sig,axis=0,mode='wrap')
def normals(c,sig=2.5):
    cs_=smooth_closed(c,sig)
    t=np.roll(cs_,-1,axis=0)-np.roll(cs_,1,axis=0)
    t/=np.linalg.norm(t,axis=1,keepdims=True)
    n=np.c_[t[:,1],-t[:,0]]
    return n,cs_
n,cs_=normals(c)
# orient normals outward: test with mask
test=c+3*n
inside=ndi.map_coordinates(m.astype(np.float32),[test[:,1],test[:,0]],order=1)
if inside.mean()>0.5: n=-n
fs=cv2.GaussianBlur(f,(0,0),0.6)
offs=np.arange(-6,6.01,0.25)
def refine(c,n,maxshift=3.0,min_contrast=30):
    P=c[:,None,:]+offs[None,:,None]*n[:,None,:]
    prof=ndi.map_coordinates(fs,[P[...,1],P[...,0]],order=1,mode='nearest')
    prof=ndi.gaussian_filter1d(prof,2.0,axis=1)   # 0.5 px
    g=-np.gradient(prof,0.25,axis=1)   # positive where f decreases outward
    d=np.zeros(len(c)); ok=np.zeros(len(c),bool); strength=np.zeros(len(c))
    sel=np.abs(offs)<=maxshift
    idx=np.nonzero(sel)[0]
    for i in range(len(c)):
        gi=g[i]
        j=idx[np.argmax(gi[idx])]
        if j<=idx[0] or j>=idx[-1]: continue
        y0,y1,y2=gi[j-1],gi[j],gi[j+1]
        den=y0-2*y1+y2
        sub=0.5*(y0-y2)/den if den<0 else 0
        d[i]=offs[j]+sub*0.25
        # contrast across the edge
        cin=prof[i,max(j-10,0):max(j-5,1)].mean(); cout=prof[i,j+5:j+11].mean() if j+5<len(offs) else prof[i,-1]
        strength[i]=cin-cout
        ok[i]=(y1>12)&(strength[i]>min_contrast)
    return d,ok,strength,prof
d,ok,strength,prof=refine(c,n)
print('valid',ok.mean(), 'median |d|',np.median(np.abs(d[ok])), 'p95',np.percentile(np.abs(d[ok]),95))
# interpolate invalid, median filter, light smoothing
N=len(c); ii=np.arange(N)
def fill(d,ok):
    x=np.concatenate([ii[ok]-N,ii[ok],ii[ok]+N]); y=np.tile(d[ok],3)
    return np.interp(ii,x,y)
d1=fill(d,ok)
d1=ndi.median_filter(d1,size=5,mode='wrap')
d1=ndi.gaussian_filter1d(d1,1.0,mode='wrap')
c1=c+d1[:,None]*n
# second pass
c1=resample(c1,1.0)
n1,_=normals(c1,2.0)
test=c1+3*n1
inside=ndi.map_coordinates(m.astype(np.float32),[test[:,1],test[:,0]],order=1)
if inside.mean()>0.5: n1=-n1
d2,ok2,str2,prof2=refine(c1,n1,maxshift=2.0)
N=len(c1); ii=np.arange(N)
d2f=fill(d2,ok2); d2f=ndi.median_filter(d2f,size=5,mode='wrap'); d2f=ndi.gaussian_filter1d(d2f,1.0,mode='wrap')
c2=c1+d2f[:,None]*n1
print('pass2 valid',ok2.mean(),'median |d|',np.median(np.abs(d2[ok2])),'p95',np.percentile(np.abs(d2[ok2]),95))
c2=resample(c2,1.0)
np.save('contour_refined.npy',c2)
np.save('contour_ok.npy',ok2)
np.save('contour_pass2pts.npy',c1)
mask=draw.polygon2mask((H,W),c2[:,::-1])
cv2.imwrite('mask3.png',(mask*255).astype(np.uint8))
# overlay at 4x for inspection
S=4
big=cv2.resize(im,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
pts=((c2+0.5)*S-0.5)
cv2.polylines(big,[np.round(pts*16).astype(np.int32)],True,(0,0,255),1,cv2.LINE_AA,shift=4)
# mark invalid points (pass 2) in yellow
for p in ((c1[~ok2]+0.5)*S-0.5): cv2.circle(big,(int(p[0]),int(p[1])),2,(0,255,255),-1)
cv2.imwrite('dbg_big_contour.png',big)
print(len(c2), mask.sum())
