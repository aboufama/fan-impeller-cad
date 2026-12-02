import cv2, numpy as np
from scipy import ndimage as ndi
from skimage import measure
from lib import *
im=load()
lab=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
L=lab[...,0]; C=np.hypot(lab[...,1],lab[...,2])
strict=(C<13.5)&(L>66)
loose=(C<13.5)&(L>45)
poly=np.array([(300,440),(505,300),(545,300),(548,362),(530,440),(505,470),(420,530),(395,515),(390,509),(345,509),(330,492),(300,472)],np.int32)
pm=np.zeros(L.shape,np.uint8); cv2.fillPoly(pm,[poly],1)
m=strict|(loose&(pm>0))
lb,n=ndi.label(m)
fan=lb==lb[400,392]
fan=ndi.binary_fill_holes(fan)
cv2.imwrite('m2_fan_raw.png',fan.astype(np.uint8)*255)
labs=cv2.GaussianBlur(lab,(0,0),0.6)
def refine_contour(mask,rng=2.5,smooth_mask=0.8,min_contrast=6):
    sm=cv2.GaussianBlur(mask.astype(np.float32),(0,0),smooth_mask)
    cs=measure.find_contours(sm,0.5)
    c=max(cs,key=len)[:, ::-1]
    c=resample_closed(c[:-1],1.0)
    nrm=normals_closed(c,k=3)
    offs=np.arange(-5,5.01,0.25)
    P=c[:,None,:]+offs[None,:,None]*nrm[:,None,:]
    prof=cubic(labs,P.reshape(-1,2)).reshape(len(c),len(offs),3)
    cin=prof[:,(offs<=-2.5)].mean(1); cout=prof[:,(offs>=2.5)].mean(1)
    d=cout-cin; dn=np.linalg.norm(d,axis=1)
    p=((prof-cin[:,None,:])*d[:,None,:]).sum(2)/np.maximum(dn,1e-6)[:,None]**2
    g=np.gradient(p,axis=1)
    sel=np.abs(offs)<=rng
    gi=np.where(sel[None,:],g,-1e9)
    k=np.clip(np.argmax(gi,1),1,len(offs)-2)
    idx=np.arange(len(c))
    y0,y1,y2=g[idx,k-1],g[idx,k],g[idx,k+1]
    den=y0-2*y1+y2
    sub=np.clip(np.where(np.abs(den)>1e-9,0.5*(y0-y2)/den,0),-1,1)
    disp=offs[k]+sub*0.25
    disp=np.where(dn<min_contrast,0,disp)
    def wrapmed(x,w):
        xx=np.r_[x[-w:],x,x[:w]]
        return ndi.median_filter(xx,size=w,mode='nearest')[w:-w]
    dm=wrapmed(disp,7)
    disp2=np.where(np.abs(disp-dm)>1.0,dm,disp)
    xx=np.r_[disp2[-10:],disp2,disp2[:10]]
    disp3=ndi.gaussian_filter1d(xx,1.0)[10:-10]
    return c,c+disp3[:,None]*nrm,dn,disp3
if __name__=='__main__':
    c,c2,dn,disp=refine_contour(fan)
    np.save('cont_fan_init.npy',c); np.save('cont_fan_ref.npy',c2); np.save('cont_fan_contrast.npy',dn)
    print(len(c),np.percentile(disp,[1,25,50,75,99]),(dn<6).sum())
