import cv2, numpy as np
from scipy import ndimage as ndi
from skimage import measure
from lib import *
im=load()
lab=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
L=lab[...,0]; C=np.hypot(lab[...,1],lab[...,2])
s=np.minimum((14-C)/4,(L-45)/10)
m=s>0
lb,n=ndi.label(m)
def comp_at(x,y): return lb==lb[y,x]
comps={'fan':comp_at(392,400),'loose':comp_at(430,900),'strips':comp_at(200,900)}
labs=cv2.GaussianBlur(lab,(0,0),0.6)
def refine(mask,name,rng=3.0,open_r=1):
    mask=ndi.binary_fill_holes(mask)
    if open_r:
        mask=ndi.binary_opening(mask,np.ones((3,3)))
        lb2,n2=ndi.label(mask); sz=ndi.sum(mask,lb2,range(1,n2+1)); mask=lb2==(np.argmax(sz)+1)
    sm=cv2.GaussianBlur(mask.astype(np.float32),(0,0),0.8)
    cs=measure.find_contours(sm,0.5)
    c=max(cs,key=len)[:, ::-1]   # (u,v)
    c=resample_closed(c[:-1],1.0)
    nrm=normals_closed(c,k=3)
    offs=np.arange(-5,5.01,0.25)
    P=c[:,None,:]+offs[None,:,None]*nrm[:,None,:]
    prof=cubic(labs,P.reshape(-1,2)).reshape(len(c),len(offs),3)
    cin=prof[:,(offs<=-2.5)].mean(1); cout=prof[:,(offs>=2.5)].mean(1)
    d=cout-cin; dn=np.linalg.norm(d,axis=1)
    p=((prof-cin[:,None,:])*d[:,None,:]).sum(2)/np.maximum(dn,1e-6)[:,None]**2
    g=np.gradient(p,axis=1)
    # restrict search
    sel=np.abs(offs)<=rng
    gi=np.where(sel[None,:],g,-1e9)
    k=np.argmax(gi,1)
    # parabolic sub-sample
    k=np.clip(k,1,len(offs)-2)
    idx=np.arange(len(c))
    y0,y1,y2=g[idx,k-1],g[idx,k],g[idx,k+1]
    den=y0-2*y1+y2
    sub=np.where(np.abs(den)>1e-9,0.5*(y0-y2)/den,0)
    sub=np.clip(sub,-1,1)
    disp=offs[k]+sub*0.25
    conf=dn
    disp=np.where(dn<6,0,disp)
    # robust smoothing along contour (wrap)
    def wrapmed(x,w):
        xx=np.r_[x[-w:],x,x[:w]]
        return ndi.median_filter(xx,size=w,mode='nearest')[w:-w]
    dm=wrapmed(disp,7)
    disp2=np.where(np.abs(disp-dm)>1.0,dm,disp)
    xx=np.r_[disp2[-10:],disp2,disp2[:10]]
    disp3=ndi.gaussian_filter1d(xx,1.0)[10:-10]
    c2=c+disp3[:,None]*nrm
    np.save(f'cont_{name}_init.npy',c); np.save(f'cont_{name}_ref.npy',c2); np.save(f'cont_{name}_contrast.npy',dn)
    print(name,len(c),'disp stats',np.percentile(disp3,[1,25,50,75,99]),'low contrast n',(dn<6).sum())
    return c,c2
for k,v in comps.items():
    refine(v,k)
