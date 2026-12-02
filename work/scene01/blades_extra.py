import cv2, numpy as np, json
from scipy import ndimage as ndi
from skimage.feature import hessian_matrix, hessian_matrix_eigvals
from skimage.morphology import skeletonize
im=cv2.imread('/home/user/fan-cad/photos/01.png')
L=cv2.cvtColor(im,cv2.COLOR_BGR2LAB)[...,0].astype(np.float32)
mask=cv2.imread('mask_fan.png',0)>0
c=np.load('contour_final_tmp.npy'); N=len(c)
ctr=np.array([481.02,588.89])
# blade segments (contour index ranges, clockwise on screen); blade index -> (i_start, i_end) (may wrap)
SEG={3:(3247,313),4:(380,959),5:(1024,1510),0:(1567,2042),1:(2062,2611),2:(2611,3205)}
def seg_idx(a,b): return np.arange(a,b+1) if b>=a else np.r_[np.arange(a,N),np.arange(0,b+1)]
# ---- bright ridge (specular highlight / crease) per blade
Hm=hessian_matrix(L,sigma=2.0,order='rc',use_gaussian_derivatives=True)
ev=hessian_matrix_eigvals(Hm)        # ev[0]>=ev[1]
ridge=-ev[1]                          # large positive on bright ridges
er=ndi.binary_erosion(mask,iterations=7)
hubm=np.zeros_like(mask); cv2.ellipse(hubm.view(np.uint8),((482.9,591.7),(2*140,2*124),0.9),1,-1)
out={}
vis=im.copy()
for b,(a,e) in SEG.items():
    poly=np.vstack([c[seg_idx(a,e)],ctr[None]])
    bm=np.zeros(mask.shape,np.uint8); cv2.fillPoly(bm,[np.round(poly).astype(np.int32)],1)
    bm=(bm>0)&er&(~hubm.astype(bool))
    if b==3: 
        out[b]=None; continue      # marker lines dominate: no reliable highlight extraction
    r=np.where(bm,ridge,0)
    print(b,'ridge pct 50/90/97/99.5',np.percentile(r[bm],[50,90,97,99.5]).round(2))
    thr=max(np.percentile(r[bm],96),0.35)
    cand=(r>thr)
    lab,n=ndi.label(cand,structure=np.ones((3,3)))
    if n==0: out[b]=None; continue
    sizes=ndi.sum(cand,lab,range(1,n+1)); k=int(np.argmax(sizes))+1
    comp=lab==k
    sk=skeletonize(comp)
    ys,xs=np.nonzero(sk)
    rr=np.hypot(xs-ctr[0],ys-ctr[1]); o=np.argsort(rr)
    pts=np.c_[xs[o],ys[o]].astype(float)
    # smooth polyline: bin by radius every 6 px
    bins=np.arange(rr.min(),rr.max()+6,6); pl=[]
    for b0,b1 in zip(bins[:-1],bins[1:]):
        m=(rr[o]>=b0)&(rr[o]<b1)
        if m.sum()>=2: pl.append(pts[m].mean(0))
    pl=np.array(pl)
    out[b]=dict(polyline=pl.round(1).tolist(),n_px=int(sizes[k-1]),mean_ridge_strength=float(r[comp].mean()),r_range_px=[float(rr.min()),float(rr.max())])
    cv2.polylines(vis,[np.round(pl).astype(np.int32)],False,(0,0,255),1,cv2.LINE_AA)
    print(b,'ridge px',int(sizes[k-1]),'r range',rr.min().round(0),rr.max().round(0),'n poly',len(pl))
json.dump({str(k):v for k,v in out.items()},open('highlights_tmp.json','w'))
cv2.imwrite('dbg_highlights.png',cv2.resize(vis[300:980,100:850],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC))
# ---- right limb of the hub wall seen against blade 1 (internal edge)
Ls=cv2.GaussianBlur(L,(0,0),0.8); pts=[]
for v in range(588,625):
    row=Ls[v,604:624]; g=np.abs(np.gradient(row)); j=int(np.argmax(g))
    if 0<j<len(g)-1 and g[j]>1.0:
        y0,y1,y2=g[j-1],g[j],g[j+1]; den=y0-2*y1+y2; pts.append((604+j+(0.5*(y0-y2)/den if den<0 else 0),v,g[j]))
pts=np.array(pts); print('right limb edge pts',len(pts)); print(np.round(pts[::4],2).tolist())
np.save('right_limb_pts.npy',pts)
